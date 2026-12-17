"""Build canonical parts from crawled offers.

    uv run python -m partscan.matching.build [--db data/parts.db]

Reads `offers` (never modified) and (re)writes `parts` and `offer_part`.
"""

from __future__ import annotations

import argparse
import collections
import json
import sqlite3

from partscan.matching.canon import identify, resolve_packages

# A chip without a stated package is assumed to be in its family's dominant package only when that
# package covers at least this share of the family's offers (e.g. hobby-shop "NE555" listings are DIP).
DOMINANT_SHARE = 0.85

SCHEMA = """
DROP TABLE IF EXISTS parts;
DROP TABLE IF EXISTS offer_part;
CREATE TABLE parts (
    part_key TEXT PRIMARY KEY,
    form TEXT, name TEXT, family TEXT, package TEXT,
    offers INTEGER, shops INTEGER
);
CREATE TABLE offer_part (
    shop TEXT, url TEXT, seller TEXT,
    part_key TEXT, confidence REAL, method TEXT, reason TEXT, attrs TEXT,
    PRIMARY KEY (shop, url, seller)
);
CREATE INDEX offer_part_key ON offer_part (part_key);
"""


def build(db: str) -> dict:
    conn = sqlite3.connect(db, timeout=60)
    rows = conn.execute("SELECT shop, url, seller, title, mpn, package, category FROM offers").fetchall()
    assigned = []
    for shop, url, seller, title, mpn, package, category in rows:
        ident = identify(title, mpn or "", package or "", category or "")
        assigned.append([shop, url, seller, ident])

    # Second pass: package-less chips join their family's package group when unambiguous.
    resolve_packages([item[3] for item in assigned], DOMINANT_SHARE)

    conn.executescript(SCHEMA)
    conn.executemany(
        "INSERT INTO offer_part VALUES (?,?,?,?,?,?,?,?)",
        [(s, u, sel, i.key, round(i.confidence, 2), "rules", i.reason, json.dumps(i.attrs, ensure_ascii=False))
         for s, u, sel, i in assigned],
    )
    first: dict[str, object] = {}
    for *_, ident in assigned:
        first.setdefault(ident.key, ident)
    conn.executemany(
        "INSERT INTO parts (part_key, form, name, family, package) VALUES (?,?,?,?,?)",
        [(k, i.form, i.name, i.family, i.package) for k, i in first.items()],
    )
    conn.execute("""UPDATE parts SET
        offers = (SELECT COUNT(*) FROM offer_part op WHERE op.part_key = parts.part_key),
        shops = (SELECT COUNT(DISTINCT shop) FROM offer_part op WHERE op.part_key = parts.part_key)""")
    conn.commit()

    forms = collections.Counter(i.form for *_, i in assigned)
    low = sum(1 for *_, i in assigned if i.confidence < 0.5)
    stats = {"offers": len(assigned), "parts": len(first), "forms": dict(forms), "low_confidence": low}
    conn.close()
    return stats


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="data/parts.db")
    print(json.dumps(build(parser.parse_args().db), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
