"""Hand-written real-world styles of BOM files (tests/fixtures/bom/styles), independent of the tests/bomgen corpus.

`make_styles.py` there writes the files and `expected.json`: for every file the quantity and a part-number fragment of each
line the importer must return (excluded lines left out), in order.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from partscan.bom.spreadsheet import import_bom

STYLES = Path(__file__).parent / "fixtures" / "bom" / "styles"
CASES = json.loads((STYLES / "expected.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["file"])
def test_style_is_read_as_the_person_meant_it(case: dict) -> None:
    result = import_bom((STYLES / case["file"]).read_bytes())
    got = [(ln["qty"], ln["query"]) for ln in result["lines"] if not ln["excluded"]]
    assert len(got) == len(case["expected"]), (case["note"], got)
    for (qty, fragment), (g_qty, g_query) in zip(case["expected"], got):
        assert g_qty == qty and fragment.lower() in g_query.lower(), (case["note"], got)
