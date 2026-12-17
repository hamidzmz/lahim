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
from dataclasses import dataclass, field

from partscan.matching.canon import _CHIP_RULES, _PKG_TOKEN, _clean_mpn, chip_identity, passive_identity
from partscan.normalize import clean_text
from partscan.normalize import package as detect_package

_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9\-./+]*")
_VALUE_TOKEN = re.compile(r"^\d+(\.\d+)?(K|M|R|Ω|OHM|UF|NF|PF|V|W|A|MA|MHZ|KHZ|HZ|MM)$", re.I)
_STAT_COLS = ("part_key, form, name, family, package, offers, shops, in_stock_offers, in_stock_shops, "
              "from_original, from_copy, from_unknown, from_any, flagged_offers, confidence, image_url")


@dataclass
class Filters:
    form: str = ""  # chip | module | board | passive | accessory
    package: str = ""
    in_stock: bool = False
    original_only: bool = False
    shop: str = ""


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


class SearchEngine:
    def __init__(self, db: str = "data/parts.db"):
        self.conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row

    # -- search -----------------------------------------------------------------------------
    def search(self, query: str, filters: Filters | None = None, limit: int = 30) -> dict:
        filters = filters or Filters()
        query = _expand(query)
        scores: dict[str, tuple[float, str]] = {}

        def add(key: str, score: float, how: str) -> None:
            if score > scores.get(key, (0, ""))[0]:
                scores[key] = (score, how)

        for fam, pkg in _part_number_keys(query):
            if len(fam) < 3:
                continue
            for row in self.conn.execute(
                "SELECT part_key, alnum, package, form FROM part_stats WHERE alnum LIKE ? LIMIT 400", (f"%{fam}%",)
            ):
                if row["alnum"] != fam and not re.search(r"[A-Z]", fam):
                    continue  # bare numbers ("830" in "breadboard 830") only match exactly, never inside IRF830
                if row["alnum"] == fam:
                    base = 100
                elif row["form"] == "board" and row["alnum"].startswith(fam):
                    base = 95  # "esp32" -> "ESP32 dev board 30-pin": the board is what most people mean
                elif row["alnum"].startswith(fam):
                    base = 80 - min(10, len(row["alnum"]) - len(fam))
                else:
                    base = 60
                if pkg and row["package"] == pkg:
                    base += 5
                add(row["part_key"], base, "part number")

        words = _model_words(query)
        channels = re.search(r"(\d+)\s*(?:channel|ch\b|کانال)", query, re.I)
        if channels:  # "relay module 1 channel" must not return the 2-channel board
            words = [w for w in words if w != "CHANNEL"] + [f"{channels.group(1)}CHANNEL"]
        if words:
            # Boards/modules by model name: every model word must appear ("arduino uno" -> ARDUINOUNO...).
            cond = " AND ".join("alnum LIKE ?" for _ in words)
            for row in self.conn.execute(
                f"SELECT part_key FROM part_stats WHERE form IN ('board', 'module') AND {cond} LIMIT 200",
                [f"%{w}%" for w in words],
            ):
                add(row["part_key"], 75, "model")

        passive = _passive_key(query)
        if passive:
            for row in self.conn.execute("SELECT part_key FROM part_stats WHERE part_key LIKE ?", (passive + "%",)):
                add(row["part_key"], 95 if row["part_key"] == passive else 85, "value")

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
            return {"query": query, "total": 0, "results": [], "facets": {}}

        # When the query clearly names a part (a part-number/value/model match), loose text matches that are
        # not even recognized components ("fan 5V 5*5" for "ne555") only add noise.
        if any(how != "text" and s >= 90 for s, how in scores.values()):
            weak = [k for k, (_, how) in scores.items() if how == "text"]
            for key, form in self.conn.execute(
                f"SELECT part_key, form FROM part_stats WHERE part_key IN ({','.join('?' * len(weak))})", weak
            ).fetchall() if weak else []:
                if form in ("unknown", "accessory"):
                    scores.pop(key, None)

        parts = self._stats(list(scores))
        results = []
        for part in parts:
            if not self._passes(part, filters):
                continue
            score, how = scores[part["part_key"]]
            score += _popularity(part)
            if part["form"] in ("unknown", "accessory"):
                score *= 0.5  # unrecognized listings and accessories rank below real parts
            results.append(Hit(part, score, how))
        results.sort(key=lambda h: (-h.score, -(h.part["in_stock_shops"] or 0), -(h.part["offers"] or 0)))
        facets = {
            "form": _count(h.part["form"] for h in results),
            "package": _count(h.part["package"] for h in results if h.part["package"]),
        }
        top = results[:limit]
        for hit in top:
            hit.variants = self._variants(hit.part)
        return {
            "query": query,
            "total": len(results),
            "results": [{**h.part, "score": round(h.score, 1), "matched_by": h.matched_by, "variants": h.variants}
                        for h in top],
            "facets": facets,
        }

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
    def part(self, key: str) -> dict | None:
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
        return {**stats[0], "variants": self._variants(stats[0]), "offers": offers}


def _count(values) -> dict:
    out: dict[str, int] = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))
