"""Read-only audit of part groups that mix different products (docs/reports/2026-12-18-grouping-audit.md).

    python scripts/audit_grouping.py [--db data/parts.db] [--out artifacts/qa/<date>]
    # writes <out>/grouping-audit-<kind>.csv
"""

import argparse, csv, datetime, os, re, sqlite3, statistics
from collections import defaultdict, Counter

ap = argparse.ArgumentParser()
ap.add_argument("--db", default="data/parts.db")
ap.add_argument("--out", default=os.path.join("artifacts", "qa", datetime.date.today().isoformat()))
args = ap.parse_args()
c = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
c.row_factory = sqlite3.Row
parts = {r["part_key"]: dict(r) for r in c.execute("select * from part_stats")}
offers = defaultdict(list)
for r in c.execute("select part_key,shop,title,unit_price_toman p,price_toman,pack_qty,in_stock,authenticity a,price_flag f from search_offers"):
    offers[r["part_key"]].append(dict(r))

BOARD = re.compile(r"هدربرد|برد توسعه|\bboard\b|dev ?board|development|ماژول|module|\bkit\b|کیت|shield|شیلد|پروگرامر|programmer|breakout", re.I)
PKG = {
    "TO-3/can": re.compile(r"قابلمه|\bTO-?3\b|metal can", re.I),
    "TO-220": re.compile(r"TO-?220", re.I), "TO-92": re.compile(r"TO-?92", re.I), "TO-252": re.compile(r"TO-?252|DPAK", re.I),
    "DIP": re.compile(r"\bDIP\b|DIP-?\d+", re.I), "SMD": re.compile(r"\bSMD\b|SOIC|SOP-?\d|SOT-?\d|TQFP|LQFP|QFN|0603|0805|1206|0402", re.I),
}
KIND_WORD = re.compile(r"مایلار|mylar|پلی ?استر|polyester|سرامیک|ceramic|الکترولیت|electrolytic|تانتالیوم|tantalum|فیلتر|filter|EMI|smd|\d+\s?kv|کیلو ?ولت", re.I)
OUT = args.out
os.makedirs(OUT, exist_ok=True)

found = defaultdict(list)
for key, p in parts.items():
    offs = offers[key]
    if len(offs) < 3 or p["form"] == "accessory":
        continue
    priced = [o for o in offs if o["p"] and not o["f"]]
    # 1. a board/module/kit sold under a chip or passive group
    if p["form"] in ("chip", "passive"):
        hits = [o for o in offs if BOARD.search(o["title"] or "")]
        if hits and len(hits) < len(offs):
            found["board_or_module_inside_chip_or_passive"].append((key, len(hits), len(offs), hits[0]["title"][:70]))
    # 2. chip group whose offers name different package families
    if p["form"] == "chip":
        fam = Counter()
        for o in offs:
            for name, rx in PKG.items():
                if rx.search(o["title"] or ""):
                    fam[name] += 1
        if len(fam) >= 2 and sum(1 for v in fam.values() if v >= 2) >= 2:
            found["mixed_package_in_chip_group"].append((key, dict(fam), len(offs), ""))
    # 3. passives mixing dielectric/type/rating words
    if p["form"] == "passive" and len(offs) >= 6:
        words = Counter()
        for o in offs:
            for m in set(x.lower() for x in KIND_WORD.findall(o["title"] or "")):
                words[m] += 1
        mixed = {w: n for w, n in words.items() if 2 <= n <= len(offs) - 2}
        if len(mixed) >= 2:
            found["passive_mixes_type_or_rating"].append((key, mixed, len(offs), ""))
    # 4. unflagged price outliers
    if len(priced) >= 5:
        med = statistics.median(o["p"] for o in priced)
        high = [o for o in priced if o["p"] > med * 8]
        low = [o for o in priced if o["p"] < med / 8]
        if high or low:
            found["unflagged_price_outlier"].append((key, f"{len(high)} high / {len(low)} low vs median {int(med)}", len(offs), ""))
    # 5. copy dearer than original by >15% (both in stock, unflagged)
    if p["from_original"] and p["from_copy"] and p["from_copy"] > p["from_original"] * 1.15:
        found["copy_dearer_than_original"].append((key, f"orig {p['from_original']} copy {p['from_copy']}", len(offs), ""))
    # 6. one pack size mixed with single pieces where the single-piece price looks like a pack price
    sizes = {o["pack_qty"] for o in offs if o["pack_qty"]}
    if len(sizes) > 1:
        found["pack_sizes_mixed"].append((key, sorted(sizes)[:5], len(offs), ""))

print("parts total", len(parts), "with >=3 offers", sum(1 for k in parts if len(offers[k]) >= 3))
for k, v in found.items():
    print(f"{k}: {len(v)} groups")
    with open(os.path.join(OUT, f"grouping-audit-{k}.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["part_key", "detail", "offers", "example"])
        for key, detail, n, ex in sorted(v, key=lambda t: -t[2]):
            w.writerow([key, detail, n, ex])
    for key, detail, n, ex in sorted(v, key=lambda t: -t[2])[:8]:
        print("   ", key[:46].ljust(46), n, str(detail)[:70], ex[:40])
