"""Phase 0 probe for the Excel BOM import (docs/specs/2026-12-18-excel-bom-import-spec.md section 11).

Measures what each candidate reader can and cannot do on the fixture corpus (tests/fixtures/bom), how fast and
how much memory it needs, and how it behaves on hostile files. Run from the repository root:

    uv run --with xlrd --with psutil python scripts/phase0_excel_probe.py

Prototype code, not product code: nothing here is imported by the application.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import openpyxl
import psutil
from python_calamine import CalamineWorkbook

ROOT = Path(__file__).resolve().parent.parent
FILES = ROOT / "tests" / "fixtures" / "bom" / "files"
MANIFEST = json.loads((ROOT / "tests" / "fixtures" / "bom" / "manifest.json").read_text(encoding="utf-8"))
BY_ID = {(e["id"], e["lang"]): e for e in MANIFEST["files"] if e["file"]}


def path(entry_id: str, lang: str = "en") -> Path:
    return FILES / BY_ID[(entry_id, lang)]["file"]


def rss_mb() -> float:
    return psutil.Process().memory_info().rss / 1024 / 1024


def title(text: str) -> None:
    print(f"\n=== {text}")


# ------------------------------------------------------------------------------------------------ A: capabilities
def capabilities() -> None:
    title("A. What each reader exposes (hidden rows, merged cells, sheet visibility)")
    rows = []
    # merged cells (H-02 has a merged title row)
    p = path("H-02")
    ws = openpyxl.load_workbook(p).worksheets[0]
    cal = CalamineWorkbook.from_path(str(p)).get_sheet_by_index(0)
    rows.append(("merged cells, xlsx", f"openpyxl {sorted(str(r) for r in ws.merged_cells.ranges)}", f"calamine {cal.merged_cell_ranges}"))
    # hidden rows (R-05 xlsx / xls / ods)
    entry = BY_ID[("R-05", "en")]
    expect_hidden = entry["expect"]["skipped"]["hidden"]
    ws = openpyxl.load_workbook(path("R-05")).worksheets[0]
    opx = sorted(r for r, d in ws.row_dimensions.items() if d.hidden)
    cal = CalamineWorkbook.from_path(str(path("R-05"))).get_sheet_by_index(0)
    rows.append((f"hidden rows, xlsx (expected {expect_hidden})", f"openpyxl {len(opx)} found", f"calamine has row-visibility API: {hasattr(cal, 'row_visibility')}"))
    import xlrd

    book = xlrd.open_workbook(path("R-05x"), formatting_info=True)
    sh = book.sheet_by_index(0)
    hidden_xls = sorted(r + 1 for r, info in sh.rowinfo_map.items() if info.hidden)
    xlrd_merge = xlrd.open_workbook(path("H-02x"), formatting_info=True).sheet_by_index(0).merged_cells
    rows.append((f"hidden rows, xls (expected {BY_ID[('R-05x', 'en')]['expect']['skipped']['hidden']})", f"xlrd {len(hidden_xls)} found", "calamine: no API"))
    rows.append(("merged cells, xls", f"xlrd {xlrd_merge}", f"calamine {CalamineWorkbook.from_path(str(path('H-02x'))).get_sheet_by_index(0).merged_cell_ranges}"))
    # ods hidden rows: read the XML directly (odfpy is a heavy way to do the same)
    with zipfile.ZipFile(path("R-05o")) as z:
        xml = z.read("content.xml").decode("utf-8")
    ods_hidden = xml.count('table:visibility="collapse"')
    rows.append((f"hidden rows, ods (expected {BY_ID[('R-05o', 'en')]['expect']['skipped']['hidden']})", f"content.xml has {ods_hidden} collapsed rows", "calamine: no API"))
    # sheet visibility (S-03)
    wb = openpyxl.load_workbook(path("S-03"))
    cal_meta = [(m.name, str(m.visible)) for m in CalamineWorkbook.from_path(str(path("S-03"))).sheets_metadata]
    rows.append(("sheet visibility, xlsx", f"openpyxl {[(w.title, w.sheet_state) for w in wb.worksheets]}", f"calamine {cal_meta}"))
    for r in rows:
        print(f"- {r[0]}\n    {r[1]}\n    {r[2]}")


# ------------------------------------------------------------------------------------------------ B: value typing
def typing() -> None:
    title("B. How values come back (numbers, dates, errors, formulas)")
    for entry_id, what in (("Q-01b", "float quantity 2.0"), ("P-05", "date / numeric part cells"), ("R-13", "#N/A cells"), ("Q-09", "formula, no cached value"), ("Q-09b", "formula, cached value")):
        e = BY_ID[(entry_id, "en")]
        p = FILES / e["file"]
        r0 = e["expect"]["lines"][0]["source_row"]
        cols = e["expect"]["columns"]
        target = max(e["expect"]["lines"], key=lambda ln: len(ln["flags"]), default=e["expect"]["lines"][0])["source_row"]
        wb_f = openpyxl.load_workbook(p)
        wb_v = openpyxl.load_workbook(p, data_only=True)
        name = wb_f.sheetnames[0]
        col = (cols.get("mpn") if entry_id == "P-05" else cols.get("qty", 0)) + 1
        a = wb_f[name].cell(target, col)
        b = wb_v[name].cell(target, col)
        c = CalamineWorkbook.from_path(str(p)).get_sheet_by_index(0).to_python(skip_empty_area=False)[target - 1][col - 1]
        print(f"- {what}: openpyxl formulas-mode {a.value!r} ({a.data_type}); data_only {b.value!r} ({b.data_type}); calamine {c!r} ({type(c).__name__})")
    ws = openpyxl.load_workbook(path("Q-01a")).worksheets[0]
    print("- ints: openpyxl", [c.value for c in ws["B"][1:4]], "calamine", [r[1] for r in CalamineWorkbook.from_path(str(path('Q-01a'))).get_sheet_by_index(0).to_python()[1:4]])


# ------------------------------------------------------------------------------------------------ C: time and memory
def make_big(rows: int, cols: int, target: Path) -> None:
    wb = openpyxl.Workbook(write_only=True)
    ws = wb.create_sheet("BOM")
    ws.append([f"col{i}" for i in range(cols)])
    for r in range(rows):
        ws.append([r + 1, f"PART{r:05d}-X", 3, "Resistor 10k 0603 text cell"] + [f"v{r}-{c}" for c in range(cols - 4)])
    wb.save(target)


def worker(kind: str, file: str) -> None:
    """Run in a child process so memory numbers are clean."""
    before = rss_mb()
    start = time.perf_counter()
    n = 0
    if kind == "openpyxl-normal":
        ws = openpyxl.load_workbook(file).worksheets[0]
        n = sum(1 for _ in ws.iter_rows(values_only=True))
    elif kind == "openpyxl-readonly":
        wb = openpyxl.load_workbook(file, read_only=True, data_only=True)
        n = sum(1 for _ in wb.worksheets[0].iter_rows(values_only=True))
        wb.close()
    elif kind == "calamine":
        n = len(CalamineWorkbook.from_path(file).get_sheet_by_index(0).to_python(skip_empty_area=False))
    print(json.dumps({"rows": n, "seconds": round(time.perf_counter() - start, 3), "rss_delta_mb": round(rss_mb() - before, 1)}))


def performance() -> None:
    title("C. Speed and memory (child process per run; the cap is 5,000 rows x 60 columns, 5 MB)")
    with tempfile.TemporaryDirectory() as tmp:
        for rows, cols in ((5000, 10), (5000, 60)):
            f = Path(tmp) / f"big_{rows}x{cols}.xlsx"
            make_big(rows, cols, f)
            print(f"- {rows} rows x {cols} cols, file {f.stat().st_size / 1024:.0f} KB")
            for kind in ("openpyxl-normal", "openpyxl-readonly", "calamine"):
                out = subprocess.run([sys.executable, __file__, "--worker", kind, str(f)], capture_output=True, text=True, timeout=120)
                print(f"    {kind:18s} {out.stdout.strip() or out.stderr.strip()[-200:]}")


# ------------------------------------------------------------------------------------------------ D: hostile files
def hostile_worker(kind: str, file: str) -> None:
    start = time.perf_counter()
    before = rss_mb()
    peak = before
    result = "read ok"
    try:
        if kind == "openpyxl":
            wb = openpyxl.load_workbook(file, read_only=False)
            result = f"read ok, sheets {wb.sheetnames[:3]}, rows {wb.worksheets[0].max_row}"
        elif kind == "calamine":
            wb = CalamineWorkbook.from_path(file)
            result = f"read ok, sheets {wb.sheet_names[:3]}, rows {len(wb.get_sheet_by_index(0).to_python())}"
    except BaseException as exc:  # noqa: BLE001 - the point is to see every kind of failure
        result = f"{type(exc).__module__}.{type(exc).__name__}: {str(exc)[:90]}"
    peak = max(peak, rss_mb())
    print(json.dumps({"result": result, "seconds": round(time.perf_counter() - start, 3), "rss_delta_mb": round(peak - before, 1)}, ensure_ascii=False))


def hostile() -> None:
    title("D. Hostile and broken files: what each reader does (exception type, time, memory)")
    for entry_id, what in (("F-05", "truncated xlsx"), ("F-05b", "garbage in a ZIP header"), ("F-06", "encrypted"), ("F-07", "zip bomb (60 MB inside)"), ("F-08", "external entity"),
                           ("F-08b", "nested entities"), ("F-09", "xlsm macro"), ("F-10", "external link"), ("F-11", "PDF named xlsx"), ("F-03", "empty file")):
        p = path(entry_id)
        print(f"- {entry_id} {what} ({p.stat().st_size} bytes)")
        for kind in ("openpyxl", "calamine"):
            out = subprocess.run([sys.executable, __file__, "--hostile", kind, str(p)], capture_output=True, text=True, timeout=180)
            line = out.stdout.strip().splitlines()[-1] if out.stdout.strip() else out.stderr.strip()[-160:]
            print(f"    {kind:9s} {line}")
    # does the lxml/defusedxml setup of this environment make openpyxl safe?
    import openpyxl.xml as ox

    print(f"- openpyxl XML backend here: LXML={ox.LXML}, DEFUSEDXML={ox.DEFUSEDXML}")


# ------------------------------------------------------------------------------------------------ E: whole corpus
def corpus() -> None:
    title("E. Whole corpus: do both readers open every readable file, and do they agree?")
    ok = bad = disagree = 0
    problems = []
    for e in MANIFEST["files"]:
        if not e["file"] or e["expect"]["error"] or e["format"] not in ("xlsx", "xlsm", "xls", "ods"):
            continue
        p = FILES / e["file"]
        data = p.read_bytes()
        try:
            cal = CalamineWorkbook.from_filelike(io.BytesIO(data))
            grids = {n: cal.get_sheet_by_name(n).to_python(skip_empty_area=False) for n in cal.sheet_names}
        except Exception as exc:  # noqa: BLE001
            bad += 1
            problems.append((e["file"], "calamine", repr(exc)[:80]))
            continue
        ok += 1
        if e["format"] in ("xlsx", "xlsm"):
            wb = openpyxl.load_workbook(io.BytesIO(data))
            for ws in wb.worksheets:
                a = [[("" if c is None else str(c)) for c in row] for row in ws.iter_rows(values_only=True)]
                b = [[("" if c in (None, "") else str(c)) for c in row] for row in grids.get(ws.title, [])]
                # compare non-empty text cells only (numbers print differently: 2 vs 2.0)
                sa = {(i, j, str(v)) for i, row in enumerate(a) for j, v in enumerate(row) if v and not v.replace(".", "").isdigit()}
                sb = {(i, j, str(v)) for i, row in enumerate(b) for j, v in enumerate(row) if v and not v.replace(".", "").isdigit()}
                if sa != sb:
                    disagree += 1
                    problems.append((e["file"], ws.title, f"{len(sa ^ sb)} text cells differ, e.g. {sorted(sa ^ sb)[:2]}"))
    # F-02: an xlsx named .csv, and csv bytes named .xlsx
    f2 = path("F-02")
    try:
        openpyxl.load_workbook(f2)
        by_ext = "opened"
    except Exception as exc:  # noqa: BLE001
        by_ext = f"refused ({type(exc).__name__}: decides by the file extension)"
    try:
        CalamineWorkbook.from_path(str(f2))
        cal_ext = "opened"
    except Exception as exc:  # noqa: BLE001
        cal_ext = f"refused ({type(exc).__name__})"
    print(f"- F-02 xlsx bytes named .csv: openpyxl by path {by_ext}; calamine by path {cal_ext}; both open from bytes: {bool(openpyxl.load_workbook(io.BytesIO(f2.read_bytes())))}")
    print(f"- calamine opened {ok} files, failed {bad}; xlsx where openpyxl and calamine text differ: {disagree}")
    for pr in problems[:8]:
        print("   ", pr)


def extras() -> None:
    title("F. Prototype scanner (defusedxml) for what calamine cannot see, checked against the corpus labels")
    sys.path.insert(0, str(Path(__file__).parent))
    import phase0_xlsx_scan as scan

    checks = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append(ok)
        print(f"- {'PASS' if ok else 'FAIL'} {name} {detail}")

    for lang in ("en", "fa"):
        for sid in ("R-05", "R-06"):
            e = BY_ID[(sid, lang)]
            facts = scan.scan(path(sid, lang).read_bytes())
            want = e["expect"]["skipped"]["hidden"]
            got = len(facts.sheets[0].hidden_rows)
            check(f"{sid} {lang} hidden rows", got == want, f"(found {got}, expected {want})")
        facts = scan.scan(path("R-13", lang).read_bytes())
        check(f"R-13 {lang} error cells", len(facts.sheets[0].error_cells) == 2, f"({facts.sheets[0].error_cells})")
        a_, b_ = scan.scan(path("Q-09", lang).read_bytes()), scan.scan(path("Q-09b", lang).read_bytes())
        check(f"Q-09 {lang} formulas without / with cached value", (len(a_.sheets[0].formulas_uncached), len(b_.sheets[0].formulas_cached)) == (2, 2),
              f"({len(a_.sheets[0].formulas_uncached)} uncached, {len(b_.sheets[0].formulas_cached)} cached)")
        check(f"F-09 {lang} macro part", scan.scan(path("F-09", lang).read_bytes()).has_macro)
        check(f"F-10 {lang} external link", scan.scan(path("F-10", lang).read_bytes()).external_links)
        check(f"H-02 {lang} merged range", bool(scan.scan(path("H-02", lang).read_bytes()).sheets[0].merges))
        states = [sh.state for sh in scan.scan(path("S-03", lang).read_bytes()).sheets]
        check(f"S-03 {lang} sheet states", sorted(states) == ["hidden", "veryHidden", "visible"], str(states))
        for sid, code in (("F-07", "import_unsafe"), ("F-08", "import_unsafe"), ("F-08b", "import_unsafe"), ("F-05", "import_corrupt"), ("F-05b", "import_corrupt")):
            try:
                scan.scan(path(sid, lang).read_bytes())
                check(f"{sid} {lang} rejected", False, "not rejected")
            except scan.Unsafe as exc:
                check(f"{sid} {lang} rejected as {code}", exc.code == code, f"(got {exc.code}: {exc.detail[:50]})")
    ok = sum(1 for e in MANIFEST["files"] if e["file"] and e["format"] in ("xlsx", "xlsm") and not e["expect"]["error"])
    passed = 0
    for e in MANIFEST["files"]:
        if e["file"] and e["format"] in ("xlsx", "xlsm") and not e["expect"]["error"]:
            try:
                scan.scan((FILES / e["file"]).read_bytes())
                passed += 1
            except Exception as exc:  # noqa: BLE001
                print("   scan failed:", e["file"], repr(exc)[:100])
    check(f"scanner reads every readable xlsx/xlsm in the corpus", passed == ok, f"({passed}/{ok})")
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "big.xlsx"
        make_big(5000, 60, f)
        data = f.read_bytes()
        start = time.perf_counter()
        before = rss_mb()
        facts = scan.scan(data)
        print(f"- scanner on 5000 x 60: {time.perf_counter() - start:.3f} s, rss +{rss_mb() - before:.1f} MB, sheets {len(facts.sheets)}")
    print(f"- scanner checks: {sum(checks)}/{len(checks)} pass")


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--worker":
        worker(sys.argv[2], sys.argv[3])
        return
    if len(sys.argv) > 1 and sys.argv[1] == "--hostile":
        hostile_worker(sys.argv[2], sys.argv[3])
        return
    sys.stdout.reconfigure(encoding="utf-8")
    import openpyxl as ox
    import python_calamine as pc

    print(f"python {sys.version.split()[0]}, openpyxl {ox.__version__}, python-calamine {getattr(pc, '__version__', '?')}")
    capabilities()
    typing()
    corpus()
    performance()
    hostile()
    extras()


if __name__ == "__main__":
    main()
