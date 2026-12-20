"""Read-only worklist of part pages that are probably still wrong merges (docs/reports/2026-12-20-flagged-mixed-groups.md).

    python scripts/flagged_groups.py rank --db <parts.db> --out <worklist.tsv> [--min-score 3]
    python scripts/flagged_groups.py dump --db <parts.db> --keys <worklist.tsv or key list> [--from N --to M]

`rank` scores every page of 2 or more offers by the suspicion classes named in docs/reports/2026-12-19-final-snapshot-check.md
(word-only variants of one model code, capacitors whose titles state no package or kind, accessories filed under a chip
name, chip keys sitting in non-semiconductor shop categories, wide price spread) and writes one row per page, most suspicious
first. `dump` prints the offers of the listed pages (shop, unit price, pack size, authenticity, flag, title) for hand reading.
The score is a reading order, not a verdict. Opens the snapshot with mode=ro; never writes to data/ and never calls the network.
"""

import argparse
import collections
import csv
import re
import sqlite3
import statistics
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from partscan.matching import canon  # noqa: E402  (word classes are shared with the grouping rules)

# Non-semiconductor shop categories (same list as scripts/grouping_review.py detect).
BAD_CATEGORY = re.compile(r"ابزار|کانکتور|الکترومکانیکال|سیم و کابل|رباتیک|موتور|روشنایی|نمایشگر|مکانیک|کیت و منابع|لحیم|خمیر|"
                          r"مواد|تجهیزات جانبی|سوکت|ترمینال|کلید|ال سی دی|LED|لوازم|اتصالات", re.I)

# Variant facts that titles state in words or units and that the key does not hold. One class per family named in the report.
EXTRA_CLASSES = {
    "TEMP": re.compile(r"(?<![\w.])(\d{2,3})\s*(?:°\s*c?|درجه|deg)(?![a-z])", re.I),            # KSD thermoswitch trip temperature
    "CONTACT-FORM": re.compile(r"(?<![a-z\d])(1\s?[abc]|2\s?[abc]|spdt|dpdt|spst|dpst|3pdt)(?![a-z\d])", re.I),   # relay, switch
    "POSITION": re.compile(r"(\d{1,2})\s*(?:position|pos\b|پوزیشن|حالته|حالت\b|طبقه)", re.I),    # selector positions
    "POLE": re.compile(r"(\d{1,2})\s*(?:pole|poles|قطب|pst\b)", re.I),
    "MM": re.compile(r"(?<![\w.])(\d{1,3}(?:\.\d+)?)\s*(?:mm|میلی ?متر)(?![a-z])", re.I),
    "RATING-A": re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(?:a|amp|آمپر)(?![a-z\d])", re.I),
    "OHM": canon._OHM_VALUE,
    "CAP": re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(pf|nf|uf|µf|میکرو ?فاراد|پیکو ?فاراد|نانو ?فاراد)(?![a-z])", re.I),
    "CAP-V": re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s*v(?:dc)?\b", re.I),
}
KIND_WORDS = {
    "ceramic": re.compile(r"ceramic|سرامیک|mlcc", re.I), "tantalum": re.compile(r"tantalum|تانتالیوم|تانتال", re.I),
    "film": re.compile(r"film|فیلم|mkt|mkp|پلی ?استر|پلی ?پروپیلن", re.I),
    "electrolytic": re.compile(r"electrolytic|الکترولیت", re.I), "smd": re.compile(r"smd|0402|0603|0805|1206|1210", re.I),
    "tht": re.compile(r"tht|dip|axial|radial|through", re.I),
}
ACCESSORY = re.compile(r"کابل|cable|\bcover\b|کاور|قاب|جعبه|\bcase\b|adapter|adaptor|آداپتور|مبدل|\bbox\b|بسته ?بندی|"
                       r"پایه نگهدار|holder|\bbracket\b|\bstand\b|غلاف|سرکابل|کفی|نگهدارنده|فیوز ?خور|\bclip\b|باتری ?خور", re.I)


def connect(db: str) -> sqlite3.Connection:
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


def values(pattern: re.Pattern, text: str) -> frozenset:
    """Every distinct stated value of one class in one title (the first group, or the whole match)."""
    out = set()
    for m in pattern.finditer(text):
        g = [x for x in m.groups() if x]
        out.add("".join(g).lower().replace(" ", ""))
    return frozenset(out)


def load(c: sqlite3.Connection) -> dict:
    pages = collections.defaultdict(list)
    for r in c.execute(
            "select s.part_key,s.shop,s.title,s.unit_price_toman u,s.pack_qty pk,s.authenticity a,s.price_flag f,s.offer_package pkg,"
            "o.category cat from search_offers s join offers o using(shop,url,seller) "
            "where s.part_key in (select part_key from part_stats where offers>=2)"):
        pages[r["part_key"]].append(dict(r))
    return pages


def features(key: str, offers: list[dict]) -> dict:
    """Suspicion tags for one page. Each tag is a fact about the titles; none is a verdict."""
    form = key.split(":", 1)[0]
    tags: dict[str, str] = {}
    titles = [o["title"] or "" for o in offers]
    n = len(offers)

    # word-only variants (male/female, momentary/latching, touch, ...): a class with two or more distinct values
    for cls, opts in canon._WORD_COMPILED.items():
        seen = {v for v, p in opts if any(p.search(t) for t in titles)}
        per_offer = [{v for v, p in opts if p.search(t)} for t in titles]
        stated = {v for s in per_offer for v in s}
        if len(stated) >= 2 or (len(stated) == 1 and any(not s for s in per_offer) and cls in ("MALE", "SWITCH", "TOUCH", "ANGLE")):
            tags[f"W:{cls}"] = "/".join(sorted(stated))
    # unit-valued variants: two or more distinct single values of one class across offers
    for cls, pat in {**EXTRA_CLASSES, **{k: v for k, v in canon._SPEC_COMPILED.items() if k in ("V", "A", "MHZ", "IN", "CH", "PIN")}}.items():
        if form == "passive" and cls in ("OHM", "CAP", "CAP-V", "V", "A") and "capacitor" not in key and "resistor" not in key:
            continue
        per = [values(pat, t) for t in titles]
        singles = {next(iter(s)) for s in per if len(s) == 1}
        if len(singles) >= 2 and cls not in ("CAP-V", "V"):
            tags[f"U:{cls}"] = "/".join(sorted(singles)[:4])
        elif cls == "V" and len(singles) >= 2 and re.search(canon._RATED_BY_VOLTS.pattern, " ".join(titles), re.I):
            tags["U:V"] = "/".join(sorted(singles)[:4])
    # capacitors: kind or package states are absent or disagree
    if "capacitor" in key:
        kinds = [frozenset(k for k, p in KIND_WORDS.items() if p.search(t)) for t in titles]
        union = set().union(*kinds)
        if len(union) >= 2 or (union and any(not k for k in kinds)):
            tags["CAP-KIND"] = "/".join(sorted(union))
        elif not union and n >= 2:
            tags["CAP-NOKIND"] = "none stated"
    # accessories under a chip or module key
    if form in ("chip", "module", "unknown"):
        acc = [bool(ACCESSORY.search(t)) for t in titles]
        if any(acc) and not all(acc):
            tags["ACC-MIX"] = f"{sum(acc)}/{n}"
        elif all(acc):
            tags["ACC-ALL"] = f"{n}/{n}"
    # chip key whose offers sit in non-semiconductor categories
    if form == "chip":
        share = sum(bool(BAD_CATEGORY.search(o["cat"] or "")) for o in offers) / n
        if share >= 0.8:
            tags["CAT-NONSEMI"] = f"{share:.0%}"
    # price spread across non-flagged offers (per piece)
    prices = [o["u"] for o in offers if o["u"] and not o["f"]]
    if len(prices) >= 2 and min(prices) > 0:
        ratio = max(prices) / min(prices)
        if ratio >= 5:
            tags["PRICE-SPREAD"] = f"x{ratio:.1f}"
    # key is a bare model code (no package segment) with 3+ shops' worth of differently worded titles
    return tags


WEIGHTS = {"W": 3, "U": 2, "CAP-KIND": 3, "CAP-NOKIND": 1, "ACC-MIX": 3, "ACC-ALL": 2, "CAT-NONSEMI": 3, "PRICE-SPREAD": 1}


def score(tags: dict[str, str], n: int) -> float:
    s = sum(WEIGHTS.get(t.split(":")[0], 1) for t in tags)
    return s * (1 + min(n, 12) / 12)


def cmd_rank(a) -> None:
    c = connect(a.db)
    pages = load(c)
    rows = []
    for key, offers in pages.items():
        tags = features(key, offers)
        if not tags:
            continue
        rows.append((score(tags, len(offers)), key, len(offers), tags))
    rows.sort(key=lambda r: (-r[0], r[1]))
    rows = [r for r in rows if r[0] >= a.min_score]
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["rank", "part_key", "offers", "score", "tags"])
        for i, (s, key, n, tags) in enumerate(rows, 1):
            w.writerow([i, key, n, f"{s:.1f}", "; ".join(f"{k}={v}" for k, v in tags.items())])
    cls = collections.Counter(t.split(":")[0] for _, _, _, tags in rows for t in tags)
    print("pages with 2+ offers:", len(pages), "| ranked (score >=", a.min_score, "):", len(rows), "->", a.out)
    print("tag counts among ranked:", dict(cls.most_common()))


def read_keys(path: str) -> list[str]:
    p = Path(path)
    if p.suffix == ".tsv":
        with p.open(encoding="utf-8") as f:
            return [r["part_key"] for r in csv.DictReader(f, delimiter="\t")]
    return [ln.strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]


def cmd_dump(a) -> None:
    c = connect(a.db)
    keys = read_keys(a.keys)[a.start:a.end]
    for key in keys:
        p = c.execute("select form,offers,shops from part_stats where part_key=?", (key,)).fetchone()
        if not p:
            continue
        print(f"### {key} | {p['form']} n={p['offers']} shops={p['shops']}")
        rows = c.execute("select shop,title,unit_price_toman u,pack_qty pk,authenticity a,price_flag f from search_offers "
                         "where part_key=? order by unit_price_toman", (key,)).fetchall()
        if len(rows) > a.max_offers:  # keep both price ends, say how many were left out
            half = a.max_offers // 2
            print(f"   ({len(rows) - 2 * half} middle offers not shown)")
            rows = rows[:half] + rows[-half:]
        for o in rows:
            print(f"{o['shop'][:4]}|{o['u']}|pk{o['pk']}|{(o['a'] or '')[:4]}|{o['f'] or ''}|{(o['title'] or '')[:a.width]}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("rank")
    r.add_argument("--db", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--min-score", type=float, default=3.0)
    d = sub.add_parser("dump")
    d.add_argument("--db", required=True)
    d.add_argument("--keys", required=True)
    d.add_argument("--from", dest="start", type=int, default=0)
    d.add_argument("--to", dest="end", type=int, default=None)
    d.add_argument("--width", type=int, default=90)
    d.add_argument("--max-offers", type=int, default=14)
    a = ap.parse_args()
    {"rank": cmd_rank, "dump": cmd_dump}[a.cmd](a)


if __name__ == "__main__":
    main()
