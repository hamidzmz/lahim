"""Build the search index from matched offers.

    uv run python -m partscan.search.index [--db data/parts.db]

Creates (and replaces):
- `search_offers`: one denormalized row per offer with its part, per-piece price and a `price_flag`
  ("" = trusted, "too_low" / "too_high" = outlier vs. the part's median, excluded from "from" prices).
- `part_stats`: per part, shop/offer/stock counts and separate "from" prices per authenticity class.
- `part_fts`: FTS5 full-text index over part names, families and all offer titles (Persian + English).
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import statistics

from partscan.normalize import clean_text
from partscan.search.taxonomy import category

# An offer whose per-piece price is below median/LOW or above median*HIGH (among in-stock offers of the
# same part) is a placeholder, a mis-parsed pack, or a different product: flag it, don't hide it.
LOW, HIGH, MIN_FOR_OUTLIERS = 4.0, 6.0, 4

SCHEMA = """
DROP TABLE IF EXISTS search_offers;
DROP TABLE IF EXISTS part_stats;
DROP TABLE IF EXISTS part_fts;
CREATE TABLE search_offers AS
SELECT o.shop, o.url, o.seller, o.title, o.price_toman, o.unit_price_toman, o.pack_qty, o.in_stock,
       o.stock_qty, o.min_qty, o.price_breaks, o.authenticity, o.authenticity_raw, o.datasheet_url,
       o.image_url, o.fetched_at, o.package AS offer_package, op.part_key, op.confidence, op.reason, op.attrs,
       '' AS price_flag
FROM offers o JOIN offer_part op USING (shop, url, seller);
CREATE INDEX search_offers_part ON search_offers (part_key);
CREATE TABLE part_stats (
    part_key TEXT PRIMARY KEY, form TEXT, name TEXT, family TEXT, package TEXT, alnum TEXT,
    offers INTEGER, shops INTEGER, in_stock_offers INTEGER, in_stock_shops INTEGER,
    from_original INTEGER, from_copy INTEGER, from_unknown INTEGER, from_any INTEGER,
    flagged_offers INTEGER, confidence REAL
);
CREATE VIRTUAL TABLE part_fts USING fts5(part_key UNINDEXED, name, family, titles,
                                          tokenize = "unicode61 remove_diacritics 2");
"""


_REAL_IMAGE = ("s.image_url <> '' AND s.image_url NOT LIKE '%.svg%' AND s.image_url NOT LIKE '%lazy%' "
               "AND s.image_url NOT LIKE '%placeholder%' AND s.image_url NOT LIKE '%no-image%'")
_SHOP_IMAGE_RANK = ("CASE s.shop WHEN 'ickala' THEN 0 WHEN 'roboeq' THEN 1 WHEN 'voltatech' THEN 2 WHEN 'eca' THEN 3 "
                    "WHEN 'electrohertz' THEN 4 WHEN 'skytech' THEN 5 ELSE 6 END")


def alnum(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", clean_text(text).upper())


def outlier_flags(items: list[tuple]) -> list[tuple[str, int]]:
    """(flag, rowid) for the outlier prices among one part's offers, given as (rowid, unit price, in stock)
    or (rowid, unit price, in stock, authenticity)."""
    # A board the shop sells as genuine (made in Italy, arduino.cc) costs many times its clones by nature,
    # so it is neither part of the basis nor flagged as too high; it can still be flagged too low.
    genuine = {it[0] for it in items if len(it) > 3 and it[3] == "genuine"}
    rest = [it[:3] for it in items if it[0] not in genuine]
    items = [it[:3] for it in items]
    # In-stock offers are the basis when there are enough of them; otherwise all priced offers, so a part
    # with many listings but few in stock still gets its placeholder and per-lot prices flagged.
    basis = [p for _, p, s in rest if s]
    if len(basis) < MIN_FOR_OUTLIERS:
        basis = [p for _, p, _ in rest]
    if len(basis) < MIN_FOR_OUTLIERS:
        return []
    median = statistics.median(basis)
    flags = []
    for rowid, price, _ in items:
        if price < median / LOW:
            flags.append(("too_low", rowid))
        elif price > median * HIGH and rowid not in genuine:
            flags.append(("too_high", rowid))
    return flags


def build(db: str) -> dict:
    conn = sqlite3.connect(db, timeout=60)
    conn.executescript(SCHEMA)

    # Flag price outliers per part.
    rows = conn.execute("SELECT rowid, part_key, unit_price_toman, in_stock, authenticity FROM search_offers "
                        "WHERE unit_price_toman IS NOT NULL").fetchall()
    by_part: dict[str, list[tuple]] = {}
    for rowid, key, price, stock, auth in rows:
        by_part.setdefault(key, []).append((rowid, price, stock, auth))
    flags = [flag for items in by_part.values() for flag in outlier_flags(items)]
    conn.executemany("UPDATE search_offers SET price_flag = ? WHERE rowid = ?", flags)

    # Per-part stats; "from" prices use trusted, in-stock offers only, never mixing authenticity.
    conn.execute("""
        INSERT INTO part_stats
        SELECT p.part_key, p.form, p.name, p.family, p.package, '',
               COUNT(*), COUNT(DISTINCT s.shop),
               SUM(s.in_stock = 1), COUNT(DISTINCT CASE WHEN s.in_stock = 1 THEN s.shop END),
               MIN(CASE WHEN s.in_stock = 1 AND s.price_flag = '' AND s.authenticity IN ('original', 'genuine')
                        THEN s.unit_price_toman END),
               MIN(CASE WHEN s.in_stock = 1 AND s.price_flag = '' AND s.authenticity = 'copy'
                        THEN s.unit_price_toman END),
               MIN(CASE WHEN s.in_stock = 1 AND s.price_flag = '' AND s.authenticity IN ('unknown', 'refurbished')
                        THEN s.unit_price_toman END),
               MIN(CASE WHEN s.in_stock = 1 AND s.price_flag = '' THEN s.unit_price_toman END),
               SUM(s.price_flag <> ''), AVG(s.confidence)
        FROM parts p JOIN search_offers s USING (part_key)
        GROUP BY p.part_key
    """)
    for key, name, family, form in conn.execute("SELECT part_key, name, family, form FROM part_stats").fetchall():
        # Unrecognized listings have no part number; stripping a Persian title down to its digits would turn
        # "fan 5V 5*5" into "555". They stay findable through full text only.
        key_text = "" if form in ("unknown", "accessory") else (family or name)
        conn.execute("UPDATE part_stats SET alnum = ? WHERE part_key = ?", (alnum(key_text), key))
    conn.execute("CREATE INDEX part_stats_alnum ON part_stats (alnum)")

    # Category from the canonical part (one tree for all shops).
    conn.execute("ALTER TABLE part_stats ADD COLUMN category TEXT DEFAULT 'other'")
    rows = conn.execute("SELECT part_key, form, family, name FROM part_stats").fetchall()
    conn.executemany("UPDATE part_stats SET category = ? WHERE part_key = ?",
                     [(category(form, family or "", name or ""), key) for key, form, family, name in rows])
    conn.execute("CREATE INDEX part_stats_category ON part_stats (category, in_stock_shops)")

    # One representative product photo per part: in-stock first, shops with clean product shots first,
    # never a lazy-load placeholder or an svg.
    conn.execute("ALTER TABLE part_stats ADD COLUMN image_url TEXT DEFAULT ''")
    conn.execute(f"""
        UPDATE part_stats SET image_url = COALESCE((
            SELECT s.image_url FROM search_offers s
            WHERE s.part_key = part_stats.part_key AND {_REAL_IMAGE}
            ORDER BY (s.in_stock = 1) DESC, {_SHOP_IMAGE_RANK}
            LIMIT 1), '')
    """)

    # Full-text index: one document per part, with every offer title (normalized) as searchable text.
    docs = conn.execute("""
        SELECT ps.part_key, ps.name, ps.family, GROUP_CONCAT(so.title, ' | ')
        FROM part_stats ps JOIN search_offers so USING (part_key)
        WHERE ps.form <> 'unknown' OR ps.offers > 0
        GROUP BY ps.part_key
    """).fetchall()
    conn.executemany("INSERT INTO part_fts VALUES (?,?,?,?)",
                     [(k, clean_text(n), clean_text(f), clean_text(t)[:4000]) for k, n, f, t in docs])
    conn.commit()
    stats = {
        "offers": conn.execute("SELECT COUNT(*) FROM search_offers").fetchone()[0],
        "parts": conn.execute("SELECT COUNT(*) FROM part_stats").fetchone()[0],
        "flagged_offers": len(flags),
        "parts_in_3plus_shops": conn.execute("SELECT COUNT(*) FROM part_stats WHERE shops >= 3").fetchone()[0],
    }
    conn.close()
    return stats


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="data/parts.db")
    print(json.dumps(build(parser.parse_args().db), indent=1))


if __name__ == "__main__":
    main()
