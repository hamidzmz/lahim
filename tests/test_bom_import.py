"""The spreadsheet importer against the fixture corpus (tests/fixtures/bom): every file must produce the labelled result.

xlsx, xlsm, xls, ods and CSV/TSV/TXT.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from partscan.bom.spreadsheet import ImportProblem, import_bom

BOM = Path(__file__).parent / "fixtures" / "bom"
MANIFEST = json.loads((BOM / "manifest.json").read_text(encoding="utf-8"))
ENTRIES = [e for e in MANIFEST["files"] if e["file"]]
PRIMARY = {"row", "mpn", "manufacturer", "description", "value", "package", "qty", "designators", "supplier", "dnp"}


def run(entry: dict):
    data = (BOM / "files" / entry["file"]).read_bytes()
    p = entry["params"]
    return import_bom(data, boards=p.get("boards", 1))


def diff(entry: dict) -> list[str]:
    """Human readable differences between the importer's result and the labels of one file (empty list means equal)."""
    exp = entry["expect"]
    out: list[str] = []
    if exp["error"]:
        want = exp["error"] if isinstance(exp["error"], list) else [exp["error"]]
        try:
            run(entry)
        except ImportProblem as exc:
            return [] if exc.code in want else [f"expected {want}, got {exc.code} ({exc.message})"]
        return [f"expected an error {want}, got a result"]
    try:
        got = run(entry)
    except ImportProblem as exc:
        return [f"unexpected {exc.code}: {exc.message}"]
    if entry["format"] in ("xls", "ods"):
        # xls and ods carry no readable row visibility (spec, formats table): the file gets the warning
        # hidden_rows_unchecked, and rows hidden in the sheet are read like the others. Every labelled line must
        # still be there; the surplus lines are exactly the hidden rows and are not compared.
        if exp["skipped"].get("hidden"):
            keep = {x["source_row"] for x in exp["lines"]}
            if not keep <= {ln["source_row"] for ln in got["lines"]}:
                out.append("a labelled line is missing from the xls/ods result")
            got = {**got, "lines": [ln for ln in got["lines"] if ln["source_row"] in keep],
                   "skipped": {**got["skipped"], "hidden": exp["skipped"]["hidden"]}}
            exp = {**exp, "warnings": [w for w in exp["warnings"] if w != "hidden_rows_skipped"]}
            got = {**got, "warnings": [w for w in got["warnings"] if w["code"] != "hidden_rows_unchecked"]}
        else:
            got = {**got, "warnings": [w for w in got["warnings"] if w["code"] != "hidden_rows_unchecked"]}
    if got["header_row"] != exp["header_row"]:
        out.append(f"header_row {got['header_row']} != {exp['header_row']}")
    roles = {c["role"]: c["index"] for c in got["columns"] if c["role"] != "ignore"}
    for role, idx in exp["columns"].items():
        if role in PRIMARY and roles.get(role) != idx:
            out.append(f"column {role}: {roles.get(role)} != {idx}")
    want = {ln["source_row"]: ln for ln in exp["lines"]}
    have = {ln["source_row"]: ln for ln in got["lines"]}
    for r in sorted(set(want) - set(have)):
        out.append(f"row {r} missing (want qty={want[r]['qty']} query={want[r]['query']!r})")
    for r in sorted(set(have) - set(want)):
        out.append(f"row {r} unexpected (got qty={have[r]['qty']} query={have[r]['query']!r} flags={have[r]['flags']})")
    for r in sorted(set(want) & set(have)):
        w, h = want[r], have[r]
        for key in ("qty", "query", "excluded", "note"):
            if w[key] != h[key]:
                out.append(f"row {r} {key}: {h[key]!r} != {w[key]!r}")
        if set(w["flags"]) != set(h["flags"]):
            out.append(f"row {r} flags: {sorted(h['flags'])} != {sorted(w['flags'])}")
    skipped = {k: v for k, v in got["skipped"].items() if v}
    if skipped != {k: v for k, v in exp["skipped"].items() if v}:
        out.append(f"skipped {skipped} != {exp['skipped']}")
    if {w["code"] for w in got["warnings"]} != set(exp["warnings"]):
        out.append(f"warnings {sorted(w['code'] for w in got['warnings'])} != {sorted(exp['warnings'])}")
    return out


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda e: e["file"])
def test_corpus_file(entry: dict) -> None:
    problems = diff(entry)
    assert not problems, "\n" + "\n".join(problems[:12])


def _fresh_entries(tmp_path: Path, seed: int) -> list[dict]:
    from tests.bomgen.scenarios import Generator

    gen = Generator(tmp_path / f"s{seed}" / "files", seed)
    gen.run()
    gen.save_manifest()
    return [dict(e, _dir=str(tmp_path / f"s{seed}" / "files")) for e in gen.entries if e["file"]]


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5, 6, 7, 8])
def test_random_corpora_match_their_labels(tmp_path: Path, seed: int) -> None:
    """Property test: a fresh random draw of every scenario (new column orders, headers, quantities, values) is
    still read exactly as labelled. The labels come from the generator, never from the importer."""
    failures = []
    for entry in _fresh_entries(tmp_path, seed):
        folder = Path(entry.pop("_dir"))

        def run_here(e=entry, d=folder):
            return import_bom((d / e["file"]).read_bytes(), boards=e["params"].get("boards", 1))

        globals_run = run
        try:
            globals()["run"] = lambda e, d=folder: import_bom((d / e["file"]).read_bytes(), boards=e["params"].get("boards", 1))
            problems = diff(entry)
        finally:
            globals()["run"] = globals_run
        if problems:
            failures.append(f"{entry['file']}: {problems[0]}")
    assert not failures, f"{len(failures)} files differ for seed {seed}:\n" + "\n".join(failures[:15])


def test_a_sheet_without_a_part_column_returns_the_columns_to_choose_from() -> None:
    data = b"alpha,beta,gamma\r\nfoo,bar,baz\r\n"
    got = import_bom(data)
    assert got["lines"] == [] and [w["code"] for w in got["warnings"]] == ["no_identifying_column"]
    assert len(got["columns"]) == 3
    fixed = import_bom(data, mapping={0: "mpn", 1: "qty"}, header_row=1)
    assert [ln["query"] for ln in fixed["lines"]] == ["foo"] and fixed["lines"][0]["flags"] == ["qty_invalid"]


@pytest.mark.parametrize("name", ["bom-template.xlsx", "bom-template.csv"])
def test_the_downloadable_templates_import_cleanly(name: str) -> None:
    got = import_bom((Path(__file__).parent.parent / "web" / "public" / name).read_bytes())
    assert [(ln["qty"], ln["query"], ln["flags"]) for ln in got["lines"]] == [
        (2, "NE555P", []), (1, "LM7805", []), (1, "ATMEGA328P-PU", []), (4, "IRF3205", []), (10, "BC547", [])]
    assert {c["role"] for c in got["columns"]} == {"row", "mpn", "description", "qty"} and got["warnings"] == []


@pytest.mark.parametrize("entry", [e for e in ENTRIES if e["format"] in ("xls", "ods") and not e["expect"]["error"]],
                         ids=lambda e: e["file"])
def test_xls_and_ods_say_that_hidden_rows_cannot_be_checked(entry: dict) -> None:
    assert "hidden_rows_unchecked" in [w["code"] for w in run(entry)["warnings"]]


def test_an_xls_file_is_read_through_the_api() -> None:
    from fastapi.testclient import TestClient

    from partscan.api.app import app

    path = BOM / "files" / "F-01x_plain_en.xls"
    with TestClient(app) as client:
        r = client.post("/api/bom/import", files={"file": (path.name, path.read_bytes(), "application/vnd.ms-excel")})
    assert r.status_code == 200 and r.json()["file"]["kind"] == "xls" and r.json()["lines"]
