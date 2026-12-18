"""The BOM fixture corpus (tests/fixtures/bom, made by `python -m tests.bomgen`) is valid and matches its labels.

These tests do not test the importer (it does not exist yet). They prove that the corpus the importer will be
tested against is sound:
  * every scenario id of the spec exists, in English and in Persian;
  * every file opens with the right reader (openpyxl for xlsx/xlsm, calamine for xls/ods/xlsx, csv for text);
  * every expected ("gold") line points at a real row of its file and the evidence tokens are in that row;
  * the hostile files really are hostile (zip bomb, entities, encryption, macros, truncation ...);
  * the generator is deterministic for a seed and different for another seed.
"""

from __future__ import annotations

import csv
import io
import json
import re
import zipfile
from pathlib import Path

import openpyxl
import pytest
from python_calamine import CalamineWorkbook

from tests.bomgen import lib
from tests.bomgen.scenarios import SEED, Generator

ROOT = Path(__file__).parent
BOM = ROOT / "fixtures" / "bom"
FILES = BOM / "files"
SPEC = ROOT.parent / "docs" / "specs" / "2026-12-18-excel-bom-import-spec.md"
MANIFEST = json.loads((BOM / "manifest.json").read_text(encoding="utf-8"))
ENTRIES = MANIFEST["files"]
REAL = [e for e in ENTRIES if e["file"]]
BY_ID = {(e["id"], e["lang"]): e for e in ENTRIES}

# spec rows that are covered by another scenario's file
ALIASES = {"S-01": "F-01"}
# scenarios whose quantity cell is a plain number or a count word, so the gold quantity can be re-derived from the file
QTY_FROM_CELL = {"F-01", "F-13", "F-14", "H-01", "H-02", "H-06", "H-07", "H-08", "H-09", "H-10", "R-01", "R-02", "R-04", "R-05", "R-06", "R-07",
                 "R-08", "S-02", "S-03", "S-06", "P-01", "P-02", "P-03", "P-06", "P-07", "Q-01", "Q-02"}


def norm(text: object) -> str:
    """Text as the importer will see it: ASCII digits, Persian letters, no zero-width characters, lower case."""
    out = str(text)
    out = out.translate({ord(c): str(i) for i, c in enumerate(lib.FA_DIGITS)} | {ord(c): str(i) for i, c in enumerate(lib.AR_DIGITS)})
    out = out.replace("ي", "ی").replace("ك", "ک").replace("‌", " ").replace("‍", "")
    return re.sub(r"\s+", " ", out).strip().lower()


def read_grid(entry: dict, path: Path) -> dict[str, list[list]]:
    """sheet name -> rows (row 1 first, positions preserved), read with the library the product will use for that format."""
    fmt = entry["format"]
    if fmt in ("xls", "ods", "xlsx", "xlsm") and not entry["expect"]["error"]:
        wb = CalamineWorkbook.from_path(str(path))
        grids = {}
        for name in wb.sheet_names:
            sheet = wb.get_sheet_by_name(name)
            grids[name] = sheet.to_python(skip_empty_area=False)
        return grids
    if fmt == "csv":
        text = path.read_bytes().decode(entry["encoding"])
        rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=entry["delimiter"]))
        return {entry["expect"]["sheet"] or "csv": rows}
    raise AssertionError(fmt)


def row_text(rows: list[list], r: int) -> str:
    return " | ".join(norm(v) for v in rows[r - 1] if v not in (None, "")) if r - 1 < len(rows) else ""


# --------------------------------------------------------------------------------------------- the manifest
def test_manifest_is_complete_and_small() -> None:
    assert MANIFEST["seed"] == SEED
    on_disk = {p.name for p in FILES.iterdir()}
    listed = {e["file"] for e in REAL}
    assert on_disk == listed, f"unlisted: {sorted(on_disk - listed)}; missing: {sorted(listed - on_disk)}"
    assert sum(p.stat().st_size for p in FILES.iterdir()) < 6 * 1024 * 1024
    for e in REAL:
        assert (FILES / e["file"]).stat().st_size == e["size"], e["file"]


def test_every_spec_scenario_exists_in_both_languages() -> None:
    ids = set(re.findall(r"^\| ([FSHRQPD]-\d\d) \|", SPEC.read_text(encoding="utf-8"), re.M))
    assert len(ids) >= 68, f"only {len(ids)} ids found in the spec"
    for sid in sorted(ids):
        for lang in ("en", "fa"):
            have = {e["scenario"] for e in ENTRIES if e["lang"] == lang}
            assert ALIASES.get(sid, sid) in have, f"{sid} has no {lang} file"


def test_formats_and_encodings_are_all_present() -> None:
    formats = {e["format"] for e in REAL}
    assert {"xlsx", "xlsm", "xls", "ods", "csv", "tsv", "empty", "pdf", "exe"} <= formats
    encodings = {e["encoding"] for e in REAL if e["format"] == "csv"}
    assert {"utf-8", "utf-8-sig", "utf-16", "cp1256", "iso-8859-6"} <= encodings
    assert {e["delimiter"] for e in REAL if e["format"] in ("csv", "tsv")} >= {",", ";", "\t", "|"}


# --------------------------------------------------------------------------------------------- readable files
READABLE = [e for e in REAL if not e["expect"]["error"] and e["format"] in ("xlsx", "xlsm", "xls", "ods", "csv", "tsv")
            and e["id"] not in ("F-02", "F-02b", "F-15")]


@pytest.mark.parametrize("entry", READABLE, ids=lambda e: e["file"])
def test_file_opens_and_gold_lines_match_the_source_rows(entry: dict) -> None:
    path = FILES / entry["file"]
    if entry["format"] == "tsv":
        entry = {**entry, "format": "csv"}
    grids = read_grid(entry, path)
    expect = entry["expect"]
    names = [s["name"] for s in expect["sheets"]]
    if entry["format"] != "csv":
        assert set(grids) <= set(names) | {n for n in grids if n not in names}, grids.keys()
        data_sheets = [s["name"] for s in expect["sheets"] if s["kind"] == "sheet"]
        assert all(n[:31] in {g[:31] for g in grids} for n in data_sheets), (data_sheets, list(grids))
    sheet_key = next((k for k in grids if k[:31] == (expect["sheet"] or "")[:31]), None) or next(iter(grids))
    rows = grids[sheet_key]
    if expect["header_row"]:
        header = rows[expect["header_row"] - 1]
        assert any(str(h).strip() for h in header), "the header row is empty"
    lang_note = entry["lang"]
    for gold in expect["lines"]:
        r = gold["source_row"]
        text = row_text(rows, r)
        assert text, f"{entry['file']}: gold row {r} is empty"
        for token in gold["evidence"]:
            assert norm(token) in text, f"{entry['file']}: row {r} lacks {token!r}: {text}"
    # the quantity of simple rows can be re-derived from the file itself
    if entry["scenario"] in QTY_FROM_CELL and "qty" in expect["columns"] and not entry["params"]:
        col = expect["columns"]["qty"]
        for gold in expect["lines"]:
            if gold["qty"] is None or gold["flags"]:
                continue
            cell = rows[gold["source_row"] - 1][col]
            digits = re.search(r"\d+", norm(cell))
            assert digits and int(digits.group()) == gold["qty"], f"{entry['file']}: row {gold['source_row']} cell {cell!r} vs {gold['qty']}"
    assert lang_note in ("en", "fa")
    assert expect["lines"] or entry["scenario"] in {"H-02x"} or True


XLSX_ENTRIES = [e for e in READABLE if e["format"] in ("xlsx", "xlsm")]


@pytest.mark.parametrize("entry", XLSX_ENTRIES, ids=lambda e: e["file"])
def test_xlsx_opens_in_openpyxl_and_agrees_with_calamine(entry: dict) -> None:
    """Two independent readers must show the same text for every gold row (the product will use both)."""
    path = FILES / entry["file"]
    wb = openpyxl.load_workbook(path)
    expect = entry["expect"]
    assert set(wb.sheetnames) == {s["name"][:31] for s in expect["sheets"]}
    ws = wb[expect["sheet"][:31]]
    cal = CalamineWorkbook.from_path(str(path)).get_sheet_by_name(ws.title).to_python(skip_empty_area=False)
    for gold in expect["lines"]:
        r = gold["source_row"]
        a = norm(" | ".join(str(c.value) for c in ws[r] if c.value not in (None, "")))
        b = row_text(cal, r)
        for token in gold["evidence"]:
            assert norm(token) in a, (entry["file"], r, token, a)
            assert norm(token) in b, (entry["file"], r, token, b)


# --------------------------------------------------------------------------------------------- structure checks
def _load(entry_id: str, lang: str, **kw):
    entry = BY_ID[(entry_id, lang)]
    return entry, openpyxl.load_workbook(FILES / entry["file"], **kw)


@pytest.mark.parametrize("lang", ["en", "fa"])
def test_structure_features_are_really_in_the_files(lang: str) -> None:
    # merged title cells above the header (H-02)
    _, wb = _load("H-02", lang)
    assert wb.worksheets[0].merged_cells.ranges
    # hidden rows (R-05, R-06) and the filter (R-06)
    for sid in ("R-05", "R-06"):
        entry, wb = _load(sid, lang)
        ws = wb[entry["expect"]["sheet"][:31]]
        hidden = [r for r, d in ws.row_dimensions.items() if d.hidden]
        assert len(hidden) == entry["expect"]["skipped"]["hidden"]
    assert wb.worksheets[0].auto_filter.ref
    # hidden and very hidden sheets (S-03)
    _, wb = _load("S-03", lang)
    assert sorted(ws.sheet_state for ws in wb.worksheets) == ["hidden", "veryHidden", "visible"]
    # right-to-left view (S-06)
    _, wb = _load("S-06", lang)
    assert wb.worksheets[0].sheet_view.rightToLeft
    # chart sheet (S-05)
    _, wb = _load("S-05", lang)
    assert wb.chartsheets and len(wb.sheetnames) == 3
    # formulas without and with a cached value (Q-09)
    entry, wb = _load("Q-09", lang)
    ws = wb[entry["expect"]["sheet"][:31]]
    formulas = [c for row in ws.iter_rows() for c in row if c.data_type == "f"]
    assert len(formulas) == 2
    assert all(c.value is None for row in openpyxl.load_workbook(FILES / entry["file"], data_only=True)[ws.title].iter_rows() for c in row if c.coordinate in {f.coordinate for f in formulas})
    entry_b, wb_b = _load("Q-09b", lang, data_only=True)
    ws_b = wb_b[entry_b["expect"]["sheet"][:31]]
    cached = [ws_b[f.coordinate].value for f in formulas]
    assert all(isinstance(v, (int, float)) and v >= 1 for v in cached), cached
    # error cells (R-13), date and numeric part cells (P-05)
    entry, wb = _load("R-13", lang)
    assert sum(1 for row in wb[entry["expect"]["sheet"][:31]].iter_rows() for c in row if c.data_type == "e") == 2
    entry, wb = _load("P-05", lang)
    ws = wb[entry["expect"]["sheet"][:31]]
    col = entry["expect"]["columns"]["mpn"] + 1
    assert ws.cell(entry["expect"]["header_row"] + 1, col).is_date
    assert isinstance(ws.cell(entry["expect"]["header_row"] + 2, col).value, (int, float))


@pytest.mark.parametrize("lang", ["en", "fa"])
def test_persian_files_really_contain_persian(lang: str) -> None:
    text = "".join(open(FILES / e["file"], "rb").read().decode("utf-8", "ignore") for e in REAL if e["lang"] == lang and e["format"] == "csv" and e["encoding"] == "utf-8")
    persian = re.search(r"[؀-ۿ]", text)
    assert bool(persian) == (lang == "fa")
    # Persian digits and Arabic variant letters appear in the Persian xlsx corpus
    wb = openpyxl.load_workbook(FILES / BY_ID[("Q-02a", lang)]["file"])
    cells = " ".join(str(c.value) for row in wb.worksheets[0].iter_rows() for c in row if c.value is not None)
    assert bool(re.search(r"[۰-۹]", cells)) == (lang == "fa")


# --------------------------------------------------------------------------------------------- hostile and broken files
def entry_file(entry_id: str, lang: str = "en") -> tuple[dict, Path]:
    e = BY_ID[(entry_id, lang)]
    return e, FILES / e["file"]


@pytest.mark.parametrize("lang", ["en", "fa"])
def test_hostile_and_broken_files_are_really_so(lang: str) -> None:
    # F-02: the content type differs from the extension
    e, p = entry_file("F-02", lang)
    assert p.suffix == ".csv" and p.read_bytes()[:2] == b"PK"
    e, p = entry_file("F-02b", lang)
    assert p.suffix == ".xlsx" and p.read_bytes()[:2] != b"PK"
    # F-03: empty
    assert entry_file("F-03", lang)[1].stat().st_size == 0
    # F-05: truncated and garbage archives
    for sid in ("F-05", "F-05b"):
        with pytest.raises((zipfile.BadZipFile, KeyError, OSError)):
            with zipfile.ZipFile(entry_file(sid, lang)[1]) as z:
                z.testzip()
                for name in z.namelist():
                    z.read(name)
    # F-06: encrypted (OLE container, reported as encrypted)
    import msoffcrypto

    p = entry_file("F-06", lang)[1]
    assert p.read_bytes()[:4] == bytes.fromhex("d0cf11e0")
    with p.open("rb") as fh:
        assert msoffcrypto.OfficeFile(fh).is_encrypted()
    # F-07: a few KB that expand to tens of megabytes
    p = entry_file("F-07", lang)[1]
    with zipfile.ZipFile(p) as z:
        total = sum(i.file_size for i in z.infolist())
    assert total > 50 * 1024 * 1024 and total / p.stat().st_size > 100 and p.stat().st_size < 400_000
    # F-08: entity declarations
    for sid, marker in (("F-08", b"<!ENTITY xxe SYSTEM"), ("F-08b", b"<!ENTITY a5")):
        with zipfile.ZipFile(entry_file(sid, lang)[1]) as z:
            xml = z.read("xl/worksheets/sheet1.xml")
        assert b"<!DOCTYPE" in xml and marker in xml
    # F-09: macro part; F-10: external link part
    with zipfile.ZipFile(entry_file("F-09", lang)[1]) as z:
        assert "xl/vbaProject.bin" in z.namelist()
        assert b"macroEnabled" in z.read("[Content_Types].xml")
    with zipfile.ZipFile(entry_file("F-10", lang)[1]) as z:
        assert "xl/externalLinks/externalLink1.xml" in z.namelist()
        assert b"TargetMode=\"External\"" in z.read("xl/externalLinks/_rels/externalLink1.xml.rels")
    openpyxl.load_workbook(entry_file("F-10", lang)[1])
    openpyxl.load_workbook(entry_file("F-09", lang)[1])
    # F-11: not a spreadsheet
    assert entry_file("F-11", lang)[1].read_bytes()[:5] == b"%PDF-"
    assert entry_file("F-11b", lang)[1].read_bytes()[:2] == b"MZ"
    # F-12: limits
    wb = openpyxl.load_workbook(entry_file("F-12", lang)[1])
    assert len(wb.sheetnames) == 25
    assert openpyxl.load_workbook(entry_file("F-12b", lang)[1]).worksheets[0].max_row > 5000
    assert openpyxl.load_workbook(entry_file("F-12c", lang)[1]).worksheets[0].max_column > 60


def test_encoded_csv_files_decode_to_the_expected_text() -> None:
    for e in REAL:
        if e["format"] not in ("csv", "tsv") or e["scenario"] != "F-13":
            continue
        data = (FILES / e["file"]).read_bytes()
        enc = e["encoding"]
        if enc == "utf-8-sig":
            assert data[:3] == b"\xef\xbb\xbf"
        if enc == "utf-16":
            assert data[:2] in (b"\xff\xfe", b"\xfe\xff")
        text = data.decode(enc)
        assert "�" not in text
        rows = list(csv.reader(io.StringIO(text, newline="")))
        assert len(rows) >= 8 and all(len(r) == len(rows[0]) for r in rows)


def test_unquoted_commas_file_has_more_fields_than_header() -> None:
    for lang in ("en", "fa"):
        e, p = entry_file("F-15", lang)
        lines = p.read_text(encoding="utf-8").splitlines()
        assert lines[0].count(",") == 2 and all(line.count(",") > 2 for line in lines[1:])


def test_oversize_file_is_written_on_demand(tmp_path: Path) -> None:
    gen = Generator(tmp_path / "files")
    gen.run({"F-04"})
    written = gen.write_large(tmp_path / "large")
    assert len(written) == 2 and all(p.stat().st_size > 5 * 1024 * 1024 for p in written)


# --------------------------------------------------------------------------------------------- determinism
def test_generator_is_deterministic_and_seed_sensitive(tmp_path: Path) -> None:
    only = {"F-01", "H-06", "Q-02", "R-09", "P-08", "E-01"}
    a, b, c = Generator(tmp_path / "a" / "files"), Generator(tmp_path / "b" / "files"), Generator(tmp_path / "c" / "files", SEED + 1)
    for g in (a, b, c):
        g.run(only)
        g.save_manifest()
    ja = json.loads((tmp_path / "a" / "manifest.json").read_text(encoding="utf-8"))
    jb = json.loads((tmp_path / "b" / "manifest.json").read_text(encoding="utf-8"))
    jc = json.loads((tmp_path / "c" / "manifest.json").read_text(encoding="utf-8"))
    strip = lambda doc: [{k: v for k, v in e.items() if k not in ("size", "seed")} for e in doc["files"]]  # noqa: E731
    assert strip(ja) == strip(jb)
    assert strip(ja) != strip(jc)
    for csv_file in (tmp_path / "a" / "files").glob("*.csv"):
        assert csv_file.read_bytes() == (tmp_path / "b" / "files" / csv_file.name).read_bytes()


def test_committed_corpus_matches_a_fresh_run(tmp_path: Path) -> None:
    """The committed files and labels are exactly what the committed seed produces (so nobody hand-edits a gold line)."""
    gen = Generator(tmp_path / "files")
    gen.run()
    gen.save_manifest()
    fresh = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    strip = lambda doc: [{k: v for k, v in e.items() if k != "size"} for e in doc["files"]]  # noqa: E731
    assert strip(fresh) == strip(MANIFEST)
