"""Offline removal of exact duplicate listings from a crawl database (read the plan: docs/specs/2026-12-19-grouping-fixes-spec.md).

    python scripts/dedupe_offers.py --db <parts.db> [--apply] [--out removed.tsv]

giga publishes every pack option twice: once as a variant of the product ("... - بسته 10 عددی") and once as a separate
wholesale product ("... فروش عمده (بسته 10 عددی)") with the same price and pack size, so a part page lists the same offer
twice. An offer is a duplicate of another when it has the same shop, the same seller, the same title once pack and
originality wording is removed (`partscan.normalize.listing_signature`), the same price and the same pack size. Different
sellers are never merged (roboeq is a marketplace). The row kept is the one without "فروش عمده" in its title, else the one
with the smaller url; the others are deleted from `offers` and listed in `offer_duplicates` (shop, url, seller, kept_url,
kept_seller, reason) so nothing disappears silently. Offers without a price are never treated as duplicates. Without
`--apply` nothing is written. Offline job (L6, L7): it writes only the database file it is given.
"""

import argparse
import collections
import csv
import sqlite3
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from partscan.normalize import listing_signature  # noqa: E402


def find_duplicates(conn: sqlite3.Connection) -> list[tuple]:
    rows = conn.execute("SELECT shop, url, seller, title, price_toman, pack_qty, authenticity FROM offers WHERE price_toman IS NOT NULL").fetchall()
    groups = collections.defaultdict(list)
    for shop, url, seller, title, price, pack, auth in rows:
        # The signature drops copy/original wording, so the stored class keeps an original and a copy apart (L2).
        groups[(shop, seller, listing_signature(title), price, pack, auth)].append((url, title))
    removed = []
    for (shop, seller, sig, price, pack, _auth), items in groups.items():
        if len(items) < 2 or not sig:
            continue
        items.sort(key=lambda x: ("فروش عمده" in x[1], x[0]))
        kept = items[0]
        for url, title in items[1:]:
            removed.append((shop, url, seller, title, kept[0], price, pack))
    return removed


def dedupe(db: str, apply: bool, out: str = "") -> list[tuple]:
    conn = sqlite3.connect(db, timeout=60)
    removed = find_duplicates(conn)
    if apply and removed:
        conn.execute("CREATE TABLE IF NOT EXISTS offer_duplicates (shop TEXT, url TEXT, seller TEXT, kept_url TEXT, kept_seller TEXT, "
                     "reason TEXT, PRIMARY KEY (shop, url, seller))")
        conn.executemany("INSERT OR REPLACE INTO offer_duplicates VALUES (?,?,?,?,?,?)",
                         [(s, u, se, ku, se, "same shop, seller, title, price and pack size") for s, u, se, _t, ku, _p, _k in removed])
        conn.executemany("DELETE FROM offers WHERE shop = ? AND url = ? AND seller = ?", [(s, u, se) for s, u, se, *_ in removed])
        conn.commit()
    conn.close()
    if out:
        with open(out, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t")
            w.writerow(["shop", "removed_url", "seller", "title", "kept_url", "price_toman", "pack_qty"])
            w.writerows(removed)
    return removed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--apply", action="store_true", help="delete the duplicates (default: dry run)")
    ap.add_argument("--out", default="", help="TSV of every removed offer")
    a = ap.parse_args()
    removed = dedupe(a.db, a.apply, a.out)
    print(f"{'removed' if a.apply else 'dry run'}: {len(removed)} duplicate offers", dict(collections.Counter(r[0] for r in removed)))
    for r in removed[:6]:
        print("  ", r[0], "|", r[3][:60], "| kept", r[4][-30:])


if __name__ == "__main__":
    main()
