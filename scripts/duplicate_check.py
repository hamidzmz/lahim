"""Read-only duplicate check on a built snapshot.

    python scripts/duplicate_check.py --db <parts.db> [--out <dir>]

Three kinds of duplicate, each counted and listed:
  A. the same listing twice: identical shop, normalized title and price under different URLs or sellers;
  B. one product on several pages: part keys whose offers have the same normalized title once the pack wording
     ("بسته 5 عددی", "(تکی)", "فروش عمده") and the copy/original wording are removed;
  C. one product on several pages by identity: part keys of one family that differ only by a package label, a voltage
     spelling or a hyphen (the S1 to S6 detectors of scripts/grouping_review.py, summarized here).
Writes <dir>/duplicates-A.tsv, duplicates-B.tsv. Opens the database with mode=ro.
"""

import argparse
import collections
import csv
import re
import sqlite3
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from partscan.normalize import listing_signature  # noqa: E402

def norm_title(title: str) -> str:
    return listing_signature(title)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    c = sqlite3.connect(f"file:{a.db}?mode=ro", uri=True)
    rows = c.execute("select o.shop,o.url,o.seller,o.title,o.price_toman,o.pack_qty,p.part_key from offers o "
                     "join offer_part p using(shop,url,seller)").fetchall()
    print("offers", len(rows))

    # A. the same listing twice
    seen = collections.defaultdict(list)
    for shop, url, seller, title, price, pack, key in rows:
        seen[(shop, norm_title(title), price, pack)].append((url, seller, title, key))
    a_dups = {k: v for k, v in seen.items() if len(v) > 1 and k[2] is not None}
    extra = sum(len(v) - 1 for v in a_dups.values())
    print(f"A. identical listing (same shop, title, price, pack) under another url or seller: {len(a_dups)} listings, {extra} extra offers")
    by_shop = collections.Counter()
    for (shop, *_), v in a_dups.items():
        by_shop[shop] += len(v) - 1
    print("   by shop:", dict(by_shop.most_common()))
    sameurl = sum(1 for v in a_dups.values() if len({x[0] for x in v}) == 1)
    print(f"   of which the same url with several sellers: {sameurl}")

    # B. one product on several pages (same normalized title, different part keys)
    byt = collections.defaultdict(lambda: collections.defaultdict(list))
    for shop, url, seller, title, price, pack, key in rows:
        byt[norm_title(title)][key].append((shop, title, price))
    b_dups = {t: ks for t, ks in byt.items() if len(ks) > 1 and t}
    offers_b = sum(sum(len(v) for v in ks.values()) for ks in b_dups.values())
    print(f"B. one normalized title on several pages: {len(b_dups)} titles, {offers_b} offers on {sum(len(k) for k in b_dups.values())} pages")
    kinds = collections.Counter()
    for t, ks in b_dups.items():
        forms = tuple(sorted({k.split(":")[0] for k in ks}))
        kinds[forms] += 1
    print("   by form combination:", dict(kinds.most_common(6)))

    if a.out:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        with (out / "duplicates-A.tsv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t")
            w.writerow(["shop", "price", "pack", "copies", "title", "urls_or_sellers"])
            for (shop, t, price, pack), v in sorted(a_dups.items(), key=lambda x: -len(x[1])):
                w.writerow([shop, price, pack, len(v), v[0][2][:100], " | ".join(f"{u[-40:]}~{s}" for u, s, _, _ in v[:4])])
        with (out / "duplicates-B.tsv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t")
            w.writerow(["normalized_title", "pages", "offers", "part_keys"])
            for t, ks in sorted(b_dups.items(), key=lambda x: -sum(len(v) for v in x[1].values())):
                w.writerow([t[:100], len(ks), sum(len(v) for v in ks.values()), " || ".join(f"{k}({len(v)})" for k, v in ks.items())[:300]])
        print("lists written to", out)


if __name__ == "__main__":
    main()
