"""The in-memory name index and SearchEngine.resolve() must give the answers the SQL and search() give."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from partscan.search.engine import SearchEngine, _expand, _part_number_keys

DB = Path("data/parts.db")
pytestmark = pytest.mark.skipif(not DB.exists(), reason="data/parts.db not built")

BOM = Path(__file__).parent / "fixtures" / "bom"
QUERIES = [
    "NE555", "LM2596", "IRF3205", "ATMEGA328P-PU", "Arduino Mega 2560", "arduino uno", "ESP32", "ESP32-WROOM-32",
    "resistor 10k", "مقاومت 10 کیلو", "خازن 100 نانو", "capacitor 100uF 25V", "1N4007", "BC547", "L7805CV", "relay module 1 channel",
    "heatsink TO-220", "breadboard 830", "xyzzy no such part", "ne555 timer", "LM358", "2N2222", "ردیف", "ماژول رله",
]


@pytest.fixture(scope="module")
def engine() -> SearchEngine:
    return SearchEngine(str(DB))


def corpus_queries() -> list[str]:
    from partscan.bom.spreadsheet import import_bom

    manifest = json.loads((BOM / "manifest.json").read_text(encoding="utf-8"))
    seen: list[str] = []
    for e in manifest["files"]:
        if e["file"] and e["lang"] in ("en", "fa") and str(e["file"]).endswith((".xlsx", ".csv")) and e["id"].startswith(("F-01", "H-0", "P-0", "D-0", "S-0")):
            try:
                out = import_bom((BOM / "files" / e["file"]).read_bytes())
            except Exception:
                continue
            seen += [ln["query"] for ln in out["lines"] if ln["query"]]
    return list(dict.fromkeys(seen))[:150]


def strip(hit: dict) -> dict:
    return {k: v for k, v in hit.items() if k != "variants"}


def test_resolve_equals_the_top_of_search(engine: SearchEngine) -> None:
    for q in QUERIES + corpus_queries():
        full = engine.search(q, limit=5)["results"]
        assert [strip(h) for h in engine.resolve(q, 5)] == [strip(h) for h in full], q


def test_name_index_matches_the_like_it_replaced(engine: SearchEngine) -> None:
    names = engine.names
    tokens = {fam for q in QUERIES + corpus_queries() for fam, _ in _part_number_keys(_expand(q)) if len(fam) >= 3}
    assert tokens
    for fam in sorted(tokens):
        sql = [r[0] for r in engine.conn.execute("SELECT part_key FROM part_stats WHERE alnum LIKE ? LIMIT 400", (f"%{fam}%",))]
        assert [r[0] for r in names.containing(fam, 400)] == sql, fam


def test_model_words_and_passive_prefix_match_sql(engine: SearchEngine) -> None:
    names = engine.names
    for words in (["ARDUINO", "UNO"], ["ESP32"], ["NANO"], ["MEGA"], ["RELAY"], ["NODEMCU"]):
        cond = " AND ".join("alnum LIKE ?" for _ in words)
        sql = [r[0] for r in engine.conn.execute(
            f"SELECT part_key FROM part_stats WHERE form IN ('board', 'module') AND {cond} LIMIT 200", [f"%{w}%" for w in words])]
        assert names.with_words(words, 200) == sql, words
    keys = [r[0] for r in engine.conn.execute("SELECT part_key FROM part_stats WHERE part_key LIKE 'passive:%' LIMIT 400")]
    for key in keys[:: max(1, len(keys) // 25)]:
        prefix = key if re.fullmatch(r"[^%_]*", key) else key.split("_")[0]
        sql = sorted(r[0] for r in engine.conn.execute("SELECT part_key FROM part_stats WHERE part_key LIKE ?", (prefix + "%",)))
        assert sorted(r[0] for r in names.passives_starting(prefix)) == sql, prefix


def test_part_without_extras_has_the_same_offers(engine: SearchEngine) -> None:
    key = engine.resolve("NE555", 1)[0]["part_key"]
    full, lean = engine.part(key), engine.part(key, extras=False)
    assert lean["offers"] == full["offers"] and "related" not in lean and "variants" not in lean
