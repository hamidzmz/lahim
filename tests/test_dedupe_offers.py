"""scripts/dedupe_offers.py: exact duplicate listings are removed offline, nothing else."""

import importlib.util
import sqlite3
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("dedupe_offers", Path(__file__).resolve().parents[1] / "scripts" / "dedupe_offers.py")
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)

ROWS = [
    # shop, url, seller, title, price, pack
    ("giga", "u-variant", "", "هویه 60 وات چینی برند گات GOOT 60W - بسته 20 عددی", 11000000, 20),
    ("giga", "u-bulk", "", "هویه 60 وات چینی برند گات GOOT 60W فروش عمده (بسته 20 عددی)", 11000000, 20),
    ("giga", "u-other-price", "", "هویه 60 وات چینی برند گات GOOT 60W - بسته 10 عددی", 5500000, 10),
    ("roboeq", "u-r1", "seller-a", "ماژول سنسور DHT11", 200000, 1),
    ("roboeq", "u-r2", "seller-b", "ماژول سنسور DHT11", 200000, 1),
    ("roboeq", "u-r3", "seller-a", "ماژول سنسور DHT22", 200000, 1),
    ("eca", "u-e1", "", "مقاومت 10K", None, 1),
    ("eca", "u-e2", "", "مقاومت 10K", None, 1),
]


def make(tmp_path):
    db = tmp_path / "p.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE offers (shop TEXT, url TEXT, seller TEXT, title TEXT, price_toman INTEGER, pack_qty INTEGER, "
                 "authenticity TEXT DEFAULT 'unknown', PRIMARY KEY (shop, url, seller))")
    conn.executemany("INSERT INTO offers (shop, url, seller, title, price_toman, pack_qty) VALUES (?,?,?,?,?,?)", ROWS)
    conn.commit()
    conn.close()
    return str(db)


def test_dry_run_lists_the_wholesale_copy_only(tmp_path):
    db = make(tmp_path)
    removed = mod.dedupe(db, apply=False)
    assert [r[1] for r in removed] == ["u-bulk"]
    assert sqlite3.connect(db).execute("select count(*) from offers").fetchone()[0] == len(ROWS)


def test_apply_deletes_it_and_records_why(tmp_path):
    db = make(tmp_path)
    mod.dedupe(db, apply=True, out=str(tmp_path / "r.tsv"))
    conn = sqlite3.connect(db)
    left = {r[0] for r in conn.execute("select url from offers")}
    assert "u-bulk" not in left and {"u-variant", "u-other-price", "u-r1", "u-r2", "u-r3", "u-e1", "u-e2"} <= left
    assert conn.execute("select url, kept_url from offer_duplicates").fetchall() == [("u-bulk", "u-variant")]
    assert (tmp_path / "r.tsv").read_text(encoding="utf-8").count("\n") == 2


def test_different_sellers_and_unpriced_offers_are_never_merged(tmp_path):
    db = make(tmp_path)
    mod.dedupe(db, apply=True)
    left = {r[0] for r in sqlite3.connect(db).execute("select url from offers")}
    assert {"u-r1", "u-r2", "u-e1", "u-e2"} <= left


def test_a_second_run_removes_nothing(tmp_path):
    db = make(tmp_path)
    mod.dedupe(db, apply=True)
    assert mod.dedupe(db, apply=True) == []


def test_an_original_and_a_copy_of_the_same_price_are_never_duplicates(tmp_path):
    db = tmp_path / "auth.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE offers (shop TEXT, url TEXT, seller TEXT, title TEXT, price_toman INTEGER, pack_qty INTEGER, "
                 "authenticity TEXT, PRIMARY KEY (shop, url, seller))")
    conn.executemany("INSERT INTO offers VALUES (?,?,?,?,?,?,?)", [
        ("ickala", "u1", "", "IR2233J-copy", 900900, 1, "copy"),
        ("ickala", "u2", "", "IR2233J-original", 900900, 1, "original"),
    ])
    conn.commit()
    conn.close()
    assert mod.dedupe(str(db), apply=True) == []
    assert sqlite3.connect(db).execute("SELECT COUNT(*) FROM offers").fetchone()[0] == 2
