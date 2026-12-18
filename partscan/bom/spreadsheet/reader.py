"""Read a file into plain grids: one Sheet per visible worksheet, rows as lists of Python values.

xlsx/xlsm go through calamine (values, merged ranges, sheet visibility) plus the scanner (hidden rows, error cells,
formula state). CSV/TSV/TXT are decoded (UTF-8 with or without BOM, UTF-16, windows-1256) and split on a detected delimiter.
xls and ods use the same reader without the XML scanner (no hidden-row or error-cell facts).
"""

from __future__ import annotations

import csv
import io
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from python_calamine import CalamineWorkbook, PasswordError, SheetTypeEnum, SheetVisibleEnum, XmlError, ZipError
from python_calamine import CalamineError

from . import scanner
from .guard import ImportProblem, open_zip

MAX_SHEETS = 20
MAX_ROWS = 5000
MAX_COLS = 60


@dataclass
class Sheet:
    name: str
    rows: list[list[Any]]
    visible: bool = True
    merges: list[tuple[int, int, int, int]] = field(default_factory=list)  # zero-based r1, c1, r2, c2 inclusive
    hidden_rows: set[int] = field(default_factory=set)  # 1-based sheet rows
    error_cells: set[tuple[int, int]] = field(default_factory=set)  # 1-based (row, col)
    formulas_uncached: set[tuple[int, int]] = field(default_factory=set)
    row_count: int = 0
    loader: Callable[[], list[list[Any]]] | None = None  # reads the rows on demand: only the chosen sheet is read in full
    loaded: bool = False


@dataclass
class Book:
    kind: str
    sheets: list[Sheet]
    warnings: list[str] = field(default_factory=list)
    hidden_sheets: int = 0
    sheets_truncated: bool = False


def read(data: bytes, kind: str) -> Book:
    if kind == "text":
        return _read_text(data)
    if kind == "xls" and "EncryptedPackage".encode("utf-16-le") in data[:200_000]:
        # An OLE container is also how an encrypted OOXML workbook looks: tell the person about the password first.
        raise ImportProblem("import_encrypted")
    return _read_xlsx(data, kind)


_MAX_CLAIMED_CELLS = 10_000_000  # a sheet that claims more cells than this is refused before calamine allocates it
_XLSX_DIMENSION = re.compile(rb'<dimension ref="[A-Z]+\d+(?::([A-Z]+)(\d+))?"')
_ODS_REPEAT = re.compile(rb'number-rows-repeated="(\d{4,})"')


def _column_number(letters: bytes) -> int:
    n = 0
    for ch in letters:
        n = n * 26 + ch - 64
    return n


def _sparse_guard(z: Any, kind: str) -> None:
    """A tiny file can claim a huge sheet (one cell at BG1048576, or a data row repeated a million times); calamine would
    try to allocate all of it and a memory failure ends the process. Read only the claim and refuse it first."""
    if kind == "xlsx":
        for info in z.infolist():
            if info.filename.startswith("xl/worksheets/") and info.filename.endswith(".xml"):
                m = _XLSX_DIMENSION.search(z.open(info.filename).read(4096))
                if m and m.group(1) and _column_number(m.group(1)) * int(m.group(2)) > _MAX_CLAIMED_CELLS:
                    raise ImportProblem("import_too_many_rows", message="the sheet claims more cells than the limit")
    elif kind == "ods" and "content.xml" in z.namelist():
        content = z.read("content.xml")
        for m in _ODS_REPEAT.finditer(content):
            if int(m.group(1)) > MAX_ROWS:
                row = content[m.end(): m.end() + 4000]
                row = row[: row.find(b"</table:table-row>")] if b"</table:table-row>" in row else row
                if b"<text:p" in row or b"office:value" in row:  # an empty trailing repeat is how LibreOffice pads a sheet
                    raise ImportProblem("import_too_many_rows", message="a data row is repeated more often than the limit")


def _read_xlsx(data: bytes, kind: str = "xlsx") -> Book:
    """xlsx, xlsm, xls and ods through calamine. Only xlsx has the XML scanner (hidden rows, error cells, formulas);
    xls and ods give values, merged ranges and sheet visibility, which is what the importer needs."""
    if kind != "xls":
        _sparse_guard(open_zip(data), kind)  # guard (entry count, size, ratio, entities, claimed sheet size) before any parser
    facts = scanner.scan(data) if kind == "xlsx" else scanner.Facts({}, False, False)
    try:
        wb = CalamineWorkbook.from_filelike(io.BytesIO(data))
        meta = wb.sheets_metadata
    except PasswordError:
        raise ImportProblem("import_encrypted") from None
    except XmlError as exc:
        raise ImportProblem("import_unsafe", message=str(exc)) from None
    except (ZipError, CalamineError, OSError, ValueError) as exc:
        raise ImportProblem("import_corrupt", message=str(exc)) from None
    book = Book(kind, [])
    if kind in ("xls", "ods"):
        book.warnings.append("hidden_rows_unchecked")  # calamine gives no row visibility for these formats
    if facts.has_macro:
        book.warnings.append("macro_ignored")
    if facts.external_links:
        book.warnings.append("external_links_ignored")
    worksheets = [m for m in meta if m.typ == SheetTypeEnum.WorkSheet]
    if not worksheets:
        raise ImportProblem("import_no_sheets")
    book.hidden_sheets = sum(1 for m in worksheets if m.visible != SheetVisibleEnum.Visible)
    if book.hidden_sheets:
        book.warnings.append("hidden_sheets")
    for m in worksheets[:MAX_SHEETS]:
        try:
            sheet = wb.get_sheet_by_name(m.name)
        except CalamineError as exc:  # "Cell limit exceeded": a sparse sheet that claims a huge range
            raise ImportProblem("import_too_many_rows", message=str(exc)) from None
        start = sheet.start or (0, 0)
        total_rows, total_cols = start[0] + sheet.height, start[1] + sheet.width
        s = Sheet(m.name, [], visible=m.visible == SheetVisibleEnum.Visible, row_count=total_rows)
        s.merges = [(a[0], a[1], b[0], b[1]) for a, b in (sheet.merged_cell_ranges or [])]
        sf = facts.sheets.get(m.name)
        if sf:
            s.hidden_rows, s.error_cells, s.formulas_uncached = sf.hidden_rows, sf.error_cells, sf.formulas_uncached
        s.loader = lambda sh=sheet, name=m.name, r=total_rows, c=total_cols: _to_rows(sh, name, r, c)
        book.sheets.append(s)
    if len(worksheets) > MAX_SHEETS:
        book.sheets_truncated = True
        book.warnings.append("sheets_truncated")
    return book


def _to_rows(sheet: Any, name: str, total_rows: int, total_cols: int) -> list[list[Any]]:
    if total_rows > MAX_ROWS or total_cols > MAX_COLS:
        raise ImportProblem("import_too_many_rows", message=f"{total_rows} rows x {total_cols} columns in {name!r}")
    try:
        return sheet.to_python(skip_empty_area=False)
    except CalamineError as exc:
        raise ImportProblem("import_too_many_rows", message=str(exc)) from None


# ------------------------------------------------------------------------------------------------ text files
_ENCODINGS = ("utf-8", "cp1256")


def decode(data: bytes) -> str:
    if data[:3] == b"\xef\xbb\xbf":
        return data[3:].decode("utf-8")
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16")
    for enc in _ENCODINGS:
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ImportProblem("import_unsupported_type")


def _delimiter(text: str) -> str:
    lines = [ln for ln in text.splitlines() if ln.strip()][:25]
    best, best_score = ",", 0
    for d in (",", ";", "\t", "|"):
        counts = [ln.count(d) for ln in lines]
        if not counts or counts[0] == 0:
            continue
        agree = sum(1 for c in counts if c >= counts[0])
        score = counts[0] * 100 + agree
        if score > best_score:
            best, best_score = d, score
    return best


def _read_text(data: bytes) -> Book:
    text = decode(data)
    if not text.strip():
        raise ImportProblem("import_no_rows")
    rows = [list(r) for r in csv.reader(io.StringIO(text, newline=""), delimiter=_delimiter(text))]
    if len(rows) > MAX_ROWS or max((len(r) for r in rows), default=0) > MAX_COLS:
        raise ImportProblem("import_too_many_rows")
    sheet = Sheet("csv", rows, row_count=len(rows), loaded=True)
    return Book("text", [sheet])


def load_rows(sheet: Sheet) -> list[list[Any]]:
    """Read the rows of the chosen sheet (the others are never read in full)."""
    if not sheet.loaded and sheet.loader:
        sheet.rows = sheet.loader()
        sheet.loaded = True
    return sheet.rows


def fill_merges(rows: list[list[Any]], merges: list[tuple[int, int, int, int]]) -> list[list[Any]]:
    """A merged range holds its value in the top-left cell only; copy it into the whole area."""
    for r1, c1, r2, c2 in merges:
        if r1 >= len(rows):
            continue
        value = rows[r1][c1] if c1 < len(rows[r1]) else None
        for r in range(r1, min(r2, len(rows) - 1) + 1):
            row = rows[r]
            if len(row) <= c2:
                row.extend([""] * (c2 + 1 - len(row)))
            for c in range(c1, c2 + 1):
                if (r, c) != (r1, c1):
                    row[c] = value
    return rows
