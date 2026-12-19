"""Shard databases fold into one file, idempotently."""

import importlib.util
import sqlite3
import sys
from pathlib import Path

from partscan.pipelines import SCHEMA

SPEC = importlib.util.spec_from_file_location("merge_crawl_dbs", Path(__file__).resolve().parents[1] / "scripts" / "merge_crawl_dbs.py")
merge_mod = importlib.util.module_from_spec(SPEC)
sys.modules["merge_crawl_dbs"] = merge_mod
SPEC.loader.exec_module(merge_mod)


def make_db(path: Path, rows: list[tuple[str, str, str, int]]) -> Path:
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    for shop, url, title, price in rows:
        conn.execute("INSERT INTO offers (shop, url, seller, title, price_toman) VALUES (?, ?, '', ?, ?)", (shop, url, title, price))
    conn.commit()
    conn.close()
    return path


def test_merge_combines_shards_and_is_idempotent(tmp_path):
    a = make_db(tmp_path / "a.db", [("ickala", "https://x/1", "one", 100), ("ickala", "https://x/2", "two", 200)])
    b = make_db(tmp_path / "b.db", [("skytech", "https://y/1", "three", 300), ("ickala", "https://x/2", "two", 250)])
    target = tmp_path / "merged.db"
    first = merge_mod.merge(target, [a, b])
    assert first == {"ickala": 2, "skytech": 1}
    again = merge_mod.merge(target, [a, b])
    assert again == first  # running it twice changes nothing
    row = sqlite3.connect(target).execute("SELECT price_toman FROM offers WHERE url = 'https://x/2'").fetchone()
    assert row == (250,)  # a later shard file wins for the same offer


def test_merge_keeps_rows_already_in_the_target(tmp_path):
    target = make_db(tmp_path / "base.db", [("eca", "https://e/1", "old", 10)])
    shard = make_db(tmp_path / "s.db", [("roboeq", "https://r/1", "new", 20)])
    assert merge_mod.merge(target, [shard]) == {"eca": 1, "roboeq": 1}
