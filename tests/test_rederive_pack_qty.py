"""scripts/rederive_pack_qty.py: an offline correction of stored pack sizes (defect D6)."""

import importlib.util
import sqlite3
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("rederive_pack_qty", Path(__file__).resolve().parents[1] / "scripts" / "rederive_pack_qty.py")
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)

ROWS = [
    # shop, url, seller, title, price, unit, pack
    ("eca", "u1", "", "دیپ سوئیچ 10 تایی پیانویی تایوانی آبی (OXO) DPL-10", 14100, 1410, 10),
    ("roboeq", "u2", "", "ماژول ال ای دی RGB 5050 مربعی 16 تایی برنامه پذیر WS2812", 210000, 13125, 16),
    ("giga", "u3", "", "دیود 1N4007 پکیج DIP DO41 - بسته 1000 عددی", 2640000, 2640, 1000),
    ("volt", "u4", "", "باتری قلمی شارژی 2 عددی برند 4000mA – CFL", 1151913, 575956, 2),
    ("giga", "u5", "", "آی سی NE555 مدل پکیج DIP-8", 800000, 8000, 100),  # pack came from the variant name, not the title
    ("eca", "u6", "", "دیپ سوئیچ 4 تایی SMD", None, None, 4),
]


def make(tmp_path):
    db = tmp_path / "p.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE offers (shop TEXT, url TEXT, seller TEXT, title TEXT, price_toman INTEGER, "
                 "unit_price_toman INTEGER, pack_qty INTEGER, PRIMARY KEY (shop, url, seller))")
    conn.executemany("INSERT INTO offers VALUES (?,?,?,?,?,?,?)", ROWS)
    conn.commit()
    conn.close()
    return str(db)


def test_dry_run_lists_but_does_not_write(tmp_path):
    db = make(tmp_path)
    changes = mod.rederive(db, apply=False)
    assert {c[1] for c in changes} == {"u1", "u2", "u6"}
    conn = sqlite3.connect(db)
    assert conn.execute("SELECT pack_qty, unit_price_toman FROM offers WHERE url='u1'").fetchone() == (10, 1410)


def test_apply_fixes_only_position_counts(tmp_path):
    db = make(tmp_path)
    mod.rederive(db, apply=True, out=str(tmp_path / "c.tsv"))
    conn = sqlite3.connect(db)
    got = {u: conn.execute("SELECT pack_qty, unit_price_toman, price_toman FROM offers WHERE url=?", (u,)).fetchone()
           for u in ("u1", "u2", "u3", "u4", "u5", "u6")}
    assert got["u1"] == (1, 14100, 14100)
    assert got["u2"] == (1, 210000, 210000)
    assert got["u3"] == (1000, 2640, 2640000)  # a real pack is untouched
    assert got["u4"] == (2, 575956, 1151913)  # a real 2-pack is untouched
    assert got["u5"] == (100, 8000, 800000)  # a pack set from a variant name is untouched
    assert got["u6"][0] == 1  # no price: the pack size is still corrected, the price stays unknown
    assert (tmp_path / "c.tsv").read_text(encoding="utf-8").count("\n") == 4


def test_second_run_changes_nothing(tmp_path):
    db = make(tmp_path)
    mod.rederive(db, apply=True)
    assert mod.rederive(db, apply=True) == []
