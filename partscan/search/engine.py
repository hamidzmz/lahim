"""Search over canonical parts.

Three routes, merged by best score per part:
1. part number: query tokens like "atmega328p-pu", "L7805CV", "555" are resolved to family + package with
   the same rules the matcher uses, then matched exactly (100), by prefix (80) or substring (60);
2. passive values: "مقاومت 10 کیلو", "خازن 100 نانو" parsed to a passive key (95);
3. full text (FTS5/bm25) over part names and every offer title, Persian and English (≤ 50).
Ties break on how many shops have the part in stock.
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
from bisect import bisect_right
from dataclasses import dataclass, field

from partscan.matching.canon import _CHIP_RULES, _PKG_TOKEN, _clean_mpn, chip_identity, passive_identity
from partscan.normalize import clean_text
from partscan.normalize import package as detect_package
from partscan.search.taxonomy import CATEGORIES
from partscan.search.taxonomy import NAMES as CATEGORY_NAMES

_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9\-./+]*")
_VALUE_TOKEN = re.compile(r"^\d+(\.\d+)?(K|M|R|Ω|OHM|UF|NF|PF|V|W|A|MA|MHZ|KHZ|HZ|MM)$", re.I)
_STAT_COLS = ("part_key, form, name, family, package, offers, shops, in_stock_offers, in_stock_shops, "
              "from_original, from_copy, from_unknown, from_any, flagged_offers, confidence, image_url, category")


@dataclass
class Filters:
    form: str = ""  # chip | module | board | passive | accessory
    package: str = ""
    in_stock: bool = False
    original_only: bool = False
    shop: str = ""
    category: str = ""


@dataclass
class Hit:
    part: dict
    score: float
    matched_by: str
    variants: list[dict] = field(default_factory=list)


def _alnum(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def _part_number_keys(query: str) -> list[tuple[str, str]]:
    """Query tokens that look like part numbers -> [(family alnum, package or "")]."""
    keys = []
    for token in _TOKEN.findall(clean_text(query)):
        if not re.search(r"\d", token) or len(token) < 3 or _PKG_TOKEN.match(token.upper()):
            continue  # "TO-220" in "heatsink TO-220" is a package, not a part to look up
        if _VALUE_TOKEN.match(token):
            continue  # "10k", "100nF", "25V", "16MHz" are values, handled by the passive route
        clean = _clean_mpn(token)
        if any(p.match(clean) for p, _ in _CHIP_RULES):
            family, pkg, _, _ = chip_identity(clean, detect_package(query, clean))
            keys.append((_alnum(family), pkg))
        keys.append((_alnum(clean), ""))
    return keys


def _passive_key(query: str) -> str:
    text = clean_text(query)
    # "مقاومت 10 کیلو" usually omits "اهم"; add it so the value parser sees a resistance.
    text = re.sub(r"(\d)\s*(کیلو|مگا)(?!\s*اهم)", r"\1 \2 اهم", text)
    name, conf, _ = passive_identity(text, "")
    return f"passive:{name.lower()}" if name and conf >= 0.6 else ""


# Persian words users type for English model names.
_SYNONYMS = {"آردوینو": "arduino", "اردوینو": "arduino", "آردیونو": "arduino", "رزبری": "raspberry",
             "نانو": "nano", "مگا": "mega", "یونو": "uno", "اونو": "uno",
             "breadboard": "برد بورد", "bread board": "برد بورد", "resistor": "مقاومت", "capacitor": "خازن",
             "electrolytic": "الکترولیت", "ceramic": "سرامیکی", "crystal": "کریستال", "diode": "دیود",
             "relay": "رله", "channel": "کانال", "heatsink": "هیت سینک", "heat sink": "هیت سینک",
             "module": "ماژول", "sensor": "سنسور"}


def _expand(query: str) -> str:
    text = clean_text(query)
    for word, alias in _SYNONYMS.items():
        if word in text.lower() and alias not in text.lower():
            text += f" {alias}"
    return text


def _model_words(query: str) -> list[str]:
    """Latin words without digits ("uno", "nano", "nodemcu") for the board/module model route."""
    stop = {"arduino", "module", "board", "ic", "smd", "dip"}
    return [w.upper() for w in re.findall(r"[A-Za-z]{3,}", query) if w.lower() not in stop]


def _popularity(part: dict) -> float:
    """Up to +25: parts many shops stock outrank one-shop oddities with a similar match quality."""
    return min(25.0, 3.0 * (part["in_stock_shops"] or 0) + 1.0 * (part["shops"] or 0))


def _fts_query(query: str) -> str:
    words = [w for w in re.split(r"[\s|,]+", clean_text(query)) if w]
    return " ".join('"' + w.replace('"', "") + '"*' for w in words[:8])


class _NameIndex:
    """The part-number text of every part, held in memory for substring and prefix lookups.

    `alnum LIKE '%X%'` scans the whole table (about 9 ms). The snapshot is read-only for the life of the
    process, so the same answer is found in well under a millisecond with str.find over one joined string.
    Results come back in table order and are capped like the SQL they replace.
    """

    def __init__(self, rows: list[tuple[str, str, str, str, int]]):
        self.rows = rows  # (part_key, alnum, package, form, in_stock_offers) in table order
        self.starts: list[int] = []
        pieces: list[str] = []
        pos = 0
        for _, alnum, *_ in rows:
            self.starts.append(pos)
            pieces.append(alnum)
            pos += len(alnum) + 1
        self.blob = "\n".join(pieces)
        self.models = [r for r in rows if r[3] in ("board", "module")]
        self.passives = sorted((r for r in rows if r[0].startswith("passive:")), key=lambda r: r[0])
        self.passive_keys = [r[0] for r in self.passives]

    def containing(self, text: str, limit: int) -> list[tuple[str, str, str, str, int]]:
        out, pos = [], 0
        while len(out) < limit:
            hit = self.blob.find(text, pos)
            if hit < 0:
                break
            i = bisect_right(self.starts, hit) - 1
            out.append(self.rows[i])
            pos = self.starts[i + 1] if i + 1 < len(self.starts) else len(self.blob) + 1
        return out

    def with_words(self, words: list[str], limit: int) -> list[str]:
        return [r[0] for r in self.models if all(w in r[1] for w in words)][:limit]

    def passives_starting(self, prefix: str) -> list[tuple[str, str, str, str, int]]:
        from bisect import bisect_left

        lo = bisect_left(self.passive_keys, prefix)
        out = []
        for r in self.passives[lo:]:
            if not r[0].startswith(prefix):
                break
            out.append(r)
        return out


class SearchEngine:
    def __init__(self, db: str = "data/parts.db"):
        self.conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._names: _NameIndex | None = None
        self._names_lock = threading.Lock()

    @property
    def names(self) -> _NameIndex:
        if self._names is None:
            with self._names_lock:
                if self._names is None:
                    rows = self.conn.execute(
                        "SELECT part_key, COALESCE(alnum, ''), COALESCE(package, ''), COALESCE(form, ''), COALESCE(in_stock_offers, 0) "
                        "FROM part_stats ORDER BY rowid").fetchall()
                    self._names = _NameIndex([tuple(r) for r in rows])
        return self._names

    # -- search -----------------------------------------------------------------------------
    def search(self, query: str, filters: Filters | None = None, limit: int = 30, offset: int = 0,
               sort: str = "relevance") -> dict:
        filters = filters or Filters()
        query = _expand(query.strip())
        if not query:
            return self.browse(filters, limit, offset, sort)
        hits = self._hits(query)
        if hits is None:
            return {"query": query, "total": 0, "offset": offset, "results": [], "facets": {},
                    "category_names": CATEGORY_NAMES}
        return self._finish(query, hits, filters, limit, offset, sort)

    def resolve(self, query: str, limit: int = 5) -> list[dict]:
        """The first `limit` results of search(query) with no filters, without facets, variants or paging.

        Same scores, same order, same fields as search()["results"][:limit] (a test holds them equal); the BOM
        optimizer needs only these, and skipping the page extras is most of the saving.
        """
        query = _expand(query.strip())
        if not query:
            return []
        hits = self._hits(query) or []
        hits.sort(key=lambda h: (-h.score, -(h.part["in_stock_shops"] or 0), -(h.part["offers"] or 0)))
        return [{**h.part, "score": round(h.score, 1), "matched_by": h.matched_by, "variants": []} for h in hits[:limit]]

    def _hits(self, query: str) -> list[Hit] | None:
        """Scored parts for an expanded query; None when nothing matched at all."""
        scores: dict[str, tuple[float, str]] = {}

        def add(key: str, score: float, how: str) -> None:
            if score > scores.get(key, (0, ""))[0]:
                scores[key] = (score, how)

        for fam, pkg in _part_number_keys(query):
            if len(fam) < 3:
                continue
            for part_key, alnum, package, form, _ in self.names.containing(fam, 400):
                if alnum != fam and not re.search(r"[A-Z]", fam):
                    continue  # bare numbers ("830" in "breadboard 830") only match exactly, never inside IRF830
                if alnum == fam:
                    base = 100
                elif form == "board" and alnum.startswith(fam):
                    base = 95  # "esp32" -> "ESP32 dev board 30-pin": the board is what most people mean
                elif alnum.startswith(fam):
                    base = 80 - min(10, len(alnum) - len(fam))
                else:
                    base = 60
                if pkg and package == pkg:
                    base += 5
                add(part_key, base, "part number")

        words = _model_words(query)
        channels = re.search(r"(\d+)\s*(?:channel|ch\b|کانال)", query, re.I)
        if channels:  # "relay module 1 channel" must not return the 2-channel board
            words = [w for w in words if w != "CHANNEL"] + [f"{channels.group(1)}CHANNEL"]
        if words:
            # Boards/modules by model name: every model word must appear ("arduino uno" -> ARDUINOUNO...).
            for part_key in self.names.with_words(words, 200):
                add(part_key, 75, "model")

        passive = _passive_key(query)
        if passive:
            for row in self.names.passives_starting(passive):
                add(row[0], 95 if row[0] == passive else 85, "value")

        fts = _fts_query(query)
        if fts:
            try:
                rows = self.conn.execute(
                    "SELECT part_key, bm25(part_fts, 0, 5.0, 3.0, 1.0) AS r FROM part_fts WHERE part_fts MATCH ? "
                    "ORDER BY r LIMIT 200", (fts,)).fetchall()
            except sqlite3.OperationalError:
                rows = []
            for rank, row in enumerate(rows):
                add(row["part_key"], 50 - rank * 0.2, "text")

        if not scores:
            return None

        # When the query clearly names a part (a part-number/value/model match), loose text matches that are
        # not even recognized components ("fan 5V 5*5" for "ne555") only add noise.
        if any(how != "text" and s >= 90 for s, how in scores.values()):
            weak = [k for k, (_, how) in scores.items() if how == "text"]
            for key, form in self.conn.execute(
                f"SELECT part_key, form FROM part_stats WHERE part_key IN ({','.join('?' * len(weak))})", weak
            ).fetchall() if weak else []:
                if form in ("unknown", "accessory"):
                    scores.pop(key, None)

        hits = []
        for part in self._stats(list(scores)):
            score, how = scores[part["part_key"]]
            score += _popularity(part)
            if part["form"] in ("unknown", "accessory"):
                score *= 0.5  # unrecognized listings and accessories rank below real parts
            hits.append(Hit(part, score, how))
        return hits

    def browse(self, filters: Filters, limit: int = 30, offset: int = 0, sort: str = "shops") -> dict:
        """No query: a category (or everything) listed by how many shops have it in stock."""
        where, args = ["form <> 'unknown'"], []
        if filters.category:
            where.append("category = ?")
            args.append(filters.category)
        rows = self.conn.execute(
            f"SELECT part_key FROM part_stats WHERE {' AND '.join(where)} "
            "ORDER BY in_stock_shops DESC, offers DESC LIMIT 3000", args).fetchall()
        hits = [Hit(p, _popularity(p), "browse") for p in self._stats([r[0] for r in rows])]
        return self._finish("", hits, filters, limit, offset, "shops" if sort == "relevance" else sort)

    def _finish(self, query: str, hits: list[Hit], filters: Filters, limit: int, offset: int, sort: str) -> dict:
        """Count each facet with every other filter applied but its own (a chosen value never hides its
        siblings), then filter, sort and page."""
        def keep(h: Hit, skip: str = "") -> bool:
            f = filters
            if skip:
                f = Filters(**{**filters.__dict__, skip: False if skip == "in_stock" else ""})
            return self._passes(h.part, f)

        facets = {
            "category": _count(h.part["category"] for h in hits if keep(h, "category")),
            "form": _count(h.part["form"] for h in hits if keep(h, "form")),
            "package": _count(h.part["package"] for h in hits if h.part["package"] and keep(h, "package")),
        }
        results = [h for h in hits if keep(h)]
        facets["shop"] = self._shop_facet([h.part["part_key"] for h in hits if keep(h, "shop")])
        if sort == "price":
            results.sort(key=lambda h: (h.part["from_any"] is None, h.part["from_any"] or 0))
        elif sort == "shops":
            results.sort(key=lambda h: (-(h.part["in_stock_shops"] or 0), -(h.part["offers"] or 0)))
        else:
            results.sort(key=lambda h: (-h.score, -(h.part["in_stock_shops"] or 0), -(h.part["offers"] or 0)))
        page = results[offset:offset + limit]
        for hit in page:
            hit.variants = self._variants(hit.part)
        return {
            "query": query,
            "total": len(results),
            "offset": offset,
            "results": [{**h.part, "score": round(h.score, 1), "matched_by": h.matched_by, "variants": h.variants}
                        for h in page],
            "facets": facets,
            "category_names": CATEGORY_NAMES,
        }

    def _shop_facet(self, keys: list[str]) -> dict:
        counts: dict[str, int] = {}
        for i in range(0, len(keys), 500):
            chunk = keys[i:i + 500]
            for shop, n in self.conn.execute(
                "SELECT shop, COUNT(DISTINCT part_key) FROM search_offers WHERE in_stock = 1 AND part_key IN "
                f"({','.join('?' * len(chunk))}) GROUP BY shop", chunk):
                counts[shop] = counts.get(shop, 0) + n
        return dict(sorted(counts.items(), key=lambda kv: -kv[1]))

    # -- discovery ----------------------------------------------------------------------------
    def suggest(self, query: str, limit: int = 8) -> dict:
        """As-you-type: part-number prefix matches first, then the full search, plus matching categories."""
        q = clean_text(query).strip()
        if len(q) < 2:
            return {"parts": [], "categories": []}
        key = _alnum(q)
        keys: list[str] = []
        if len(key) >= 2:
            keys += [r[0] for r in self.conn.execute(
                "SELECT part_key FROM part_stats WHERE alnum LIKE ? AND form <> 'unknown' "
                "ORDER BY (alnum = ?) DESC, in_stock_shops DESC, offers DESC LIMIT ?", (key + "%", key, limit))]
        if len(keys) < limit:
            for hit in self.search(q, limit=limit)["results"]:
                if hit["part_key"] not in keys:
                    keys.append(hit["part_key"])
        parts = {p["part_key"]: p for p in self._stats(keys[:limit])}
        cats = [{"slug": s, "name": n} for s, n in CATEGORIES if q in n][:3]
        return {"parts": [parts[k] for k in keys[:limit] if k in parts], "categories": cats}

    def categories(self) -> list[dict]:
        out = []
        for slug, name in CATEGORIES:
            row = self.conn.execute(
                "SELECT COUNT(*), SUM(in_stock_offers > 0) FROM part_stats WHERE category = ?", (slug,)).fetchone()
            if not row[0]:
                continue
            top = self.conn.execute(
                "SELECT part_key, name, form, image_url FROM part_stats WHERE category = ? AND image_url <> '' "
                "ORDER BY in_stock_shops DESC, offers DESC LIMIT 4", (slug,)).fetchall()
            out.append({"slug": slug, "name": name, "parts": row[0], "in_stock": row[1] or 0,
                        "top": [dict(r) for r in top]})
        return out

    def popular(self, limit: int = 12, category: str = "") -> list[dict]:
        where = "form IN ('chip', 'module', 'board') AND image_url <> ''" + (" AND category = ?" if category else "")
        rows = self.conn.execute(
            f"SELECT part_key FROM part_stats WHERE {where} ORDER BY in_stock_shops DESC, offers DESC LIMIT ?",
            ([category] if category else []) + [limit]).fetchall()
        order = [r[0] for r in rows]
        found = {p["part_key"]: p for p in self._stats(order)}
        return [found[k] for k in order if k in found]

    def related(self, part: dict, limit: int = 8) -> list[dict]:
        rows = self.conn.execute(
            "SELECT part_key FROM part_stats WHERE category = ? AND part_key <> ? AND family <> ? "
            "AND in_stock_shops > 0 AND image_url <> '' ORDER BY in_stock_shops DESC, offers DESC LIMIT ?",
            (part["category"], part["part_key"], part["family"] or "", limit)).fetchall()
        order = [r[0] for r in rows]
        found = {p["part_key"]: p for p in self._stats(order)}
        return [found[k] for k in order if k in found]

    def shops(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT shop, COUNT(*) AS offers, SUM(in_stock = 1) AS in_stock, COUNT(DISTINCT part_key) AS parts, "
            "SUM(authenticity IN ('original', 'genuine')) AS original, SUM(authenticity = 'copy') AS copy, "
            "MAX(fetched_at) AS last_crawl FROM search_offers GROUP BY shop ORDER BY offers DESC").fetchall()
        return [dict(r) for r in rows]

    def _stats(self, keys: list[str]) -> list[dict]:
        out = []
        for i in range(0, len(keys), 500):
            chunk = keys[i:i + 500]
            marks = ",".join("?" * len(chunk))
            out += [dict(r) for r in self.conn.execute(
                f"SELECT {_STAT_COLS} FROM part_stats WHERE part_key IN ({marks})", chunk)]
        return out

    def _passes(self, part: dict, f: Filters) -> bool:
        if f.form and part["form"] != f.form:
            return False
        if f.package and part["package"] != f.package:
            return False
        if f.in_stock and not part["in_stock_offers"]:
            return False
        if f.original_only and part["from_original"] is None:
            return False
        if f.category and part.get("category") != f.category:
            return False
        if f.shop and not self.conn.execute(
                "SELECT 1 FROM search_offers WHERE part_key=? AND shop=? LIMIT 1", (part["part_key"], f.shop)).fetchone():
            return False
        return True

    def _variants(self, part: dict) -> list[dict]:
        """Same family, different package/variant: "did you mean the DIP version?"."""
        if part["form"] != "chip" or not part["family"]:
            return []
        rows = self.conn.execute(
            "SELECT part_key, package, shops, from_any FROM part_stats WHERE family = ? AND part_key <> ? "
            "AND form = 'chip' ORDER BY shops DESC LIMIT 5", (part["family"], part["part_key"])).fetchall()
        return [dict(r) for r in rows]

    # -- coverage ---------------------------------------------------------------------------
    def stats(self) -> dict:
        row = self.conn.execute(
            "SELECT COUNT(*) AS offers, COUNT(DISTINCT shop) AS shops, MAX(fetched_at) AS last_crawl, "
            "MIN(fetched_at) AS first_crawl FROM search_offers").fetchone()
        parts = self.conn.execute("SELECT COUNT(*) FROM part_stats WHERE form <> 'unknown'").fetchone()[0]
        multi = self.conn.execute("SELECT COUNT(*) FROM part_stats WHERE shops >= 3").fetchone()[0]
        return {**dict(row), "parts": parts, "parts_in_3plus_shops": multi}

    # -- part page --------------------------------------------------------------------------
    def part(self, key: str, extras: bool = True) -> dict | None:
        """One part with its offers. `extras=False` skips the page-only variants and related parts."""
        stats = self._stats([key])
        if not stats:
            return None
        offers = []
        for r in self.conn.execute(
            "SELECT shop, seller, title, url, price_toman, unit_price_toman, pack_qty, in_stock, stock_qty, min_qty, "
            "price_breaks, authenticity, authenticity_raw, datasheet_url, image_url, price_flag, confidence, reason, fetched_at, "
            "attrs FROM search_offers WHERE part_key = ? "
            "ORDER BY (in_stock = 1) DESC, (price_flag = '') DESC, unit_price_toman IS NULL, unit_price_toman", (key,)
        ):
            row = dict(r)
            row["price_breaks"] = json.loads(row["price_breaks"] or "[]")
            row["attrs"] = json.loads(row["attrs"] or "{}")
            offers.append(row)
        if not extras:
            return {**stats[0], "offers": offers}
        return {**stats[0], "variants": self._variants(stats[0]), "related": self.related(stats[0]),
                "category_name": CATEGORY_NAMES.get(stats[0]["category"], ""), "offers": offers}


def _count(values) -> dict:
    out: dict[str, int] = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))
