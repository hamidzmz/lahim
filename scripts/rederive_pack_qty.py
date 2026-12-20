"""Offline correction of stored pack sizes (spec docs/specs/2026-12-19-grouping-fixes-spec.md, defect D6).

    python scripts/rederive_pack_qty.py --db <parts.db> [--apply] [--out changes.tsv]

Before 2026-12-19 `partscan.normalize.pack_qty` read "10 تایی" in "دیپ سوئیچ 10 تایی" (a 10-position DIP switch) as a pack
of 10, so `offers.unit_price_toman` was price/10. This job re-reads the stored title: only an offer whose pack size is
above 1, whose title names a count of positions or elements, and for which the corrected `pack_qty` is 1, is changed.
Its pack size becomes 1 and its unit price the listed price. `price_toman` is never altered. Without `--apply` nothing is
written (dry run). Offline job (L6, L7): it writes the `offers` table of the given file and is never run on a request path.
"""

import argparse
import csv
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from partscan.normalize import counts_positions, pack_qty, unit_price

MIN_UNIT_PRICE = 100
MAX_UNIT_PRICE = 500_000_000  # the same plausibility window as partscan/pipelines.py


def rederive(db: str, apply: bool, out: str = "") -> list[tuple]:
    conn = sqlite3.connect(db, timeout=60)
    rows = conn.execute(
        "SELECT shop, url, seller, title, price_toman, unit_price_toman, pack_qty FROM offers WHERE pack_qty > 1").fetchall()
    changes = []
    for shop, url, seller, title, price, old_unit, old_pack in rows:
        if not counts_positions(title) or pack_qty(title) != 1:
            continue
        new_unit = unit_price(price, 1)
        if new_unit is not None and not MIN_UNIT_PRICE <= new_unit <= MAX_UNIT_PRICE:
            continue  # the pipeline would have dropped this price; leave the row as it is
        changes.append((shop, url, seller, title, old_pack, old_unit, price, new_unit))
    if apply and changes:
        conn.executemany("UPDATE offers SET pack_qty = 1, unit_price_toman = ? WHERE shop = ? AND url = ? AND seller = ?",
                         [(c[7], c[0], c[1], c[2]) for c in changes])
        conn.commit()
    conn.close()
    if out:
        with open(out, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t")
            w.writerow(["shop", "url", "seller", "title", "old_pack_qty", "old_unit_price", "price_toman", "new_unit_price"])
            w.writerows(changes)
    return changes


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--apply", action="store_true", help="write the corrections (default: dry run)")
    ap.add_argument("--out", default="", help="TSV of every changed offer")
    a = ap.parse_args()
    changes = rederive(a.db, a.apply, a.out)
    print(f"{'applied' if a.apply else 'dry run'}: {len(changes)} offers with a position count read as a pack")
    for c in changes[:10]:
        print("  ", c[0], "pack", c[4], "unit", c[5], "->", c[7], "|", c[3][:60])


if __name__ == "__main__":
    main()
