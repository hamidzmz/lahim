"""Import a BOM from a spreadsheet or CSV file: bytes in, a preview out (docs/specs/2026-12-18-excel-bom-import-spec.md).

    preview = import_bom(data, sheet=None, header_row=None, mapping=None, boards=1, include_hidden=False, include_dnp=False)

Stateless: nothing is stored. Raises ImportProblem with a stable code for anything it refuses.
"""

from __future__ import annotations

from typing import Any

from .detect import IDENTIFYING, ROLES, Column, cell_text, classify, find_header
from .guard import MAX_FILE, ImportProblem, sniff
from .lines import Extraction, extract
from .reader import Book, Sheet, fill_merges, load_rows, read
from ..quantity import looks_like_quantity

__all__ = ["ImportProblem", "MAX_FILE", "ORDER_LINES", "import_bom"]

MAX_LINES = 300  # lines a preview may hold
ORDER_LINES = 300  # lines one order may hold (optimizer: about 0.5 s per 100 lines after the name index, docs/reports/2026-12-18-bom-optimizer-speed.md)


def _score(rows: list[list[Any]]) -> float:
    header = find_header(rows)
    start = header or 0
    good = 0
    for row in rows[start:start + 400]:
        has_text = any(isinstance(c, str) and any(ch.isalpha() for ch in c) and any(ch.isdigit() for ch in c) for c in row)
        has_qty = any(looks_like_quantity(c) for c in row)
        good += 1 if has_text and has_qty else 0
    return (10 if header else 0) + good


def _choose(book: Book, forced: str | None) -> Sheet:
    visible = [s for s in book.sheets if s.visible]
    if forced:
        for s in book.sheets:
            if s.name == forced:
                load_rows(s)
                return s
        raise ImportProblem("import_no_sheets", field="sheet", message=f"no sheet named {forced!r}")
    if not visible:
        raise ImportProblem("import_no_sheets")
    best, best_score, failure = None, -1.0, None
    for s in visible:
        try:
            rows = load_rows(s)
        except ImportProblem as exc:
            failure = failure or exc
            continue
        fill_merges(rows, s.merges)
        sc = _score(rows)
        if sc > best_score:
            best, best_score = s, sc
    if best is None or (failure and best_score <= 0):
        raise failure or ImportProblem("import_no_rows")
    return best


def import_bom(data: bytes, *, sheet: str | None = None, header_row: int | None = None, mapping: dict[int, str] | None = None, boards: int = 1,
               include_hidden: bool = False, include_dnp: bool = False) -> dict[str, Any]:
    kind = sniff(data)
    book = read(data, kind)
    chosen = _choose(book, sheet)
    rows = load_rows(chosen)
    fill_merges(rows, chosen.merges)  # idempotent
    if not any(cell_text(c) for r in rows for c in r):
        raise ImportProblem("import_no_rows")
    header = header_row if header_row else find_header(rows)
    columns = classify(rows, header, mapping)
    boards = max(1, min(int(boards or 1), 1000))
    warnings = list(book.warnings)
    if any(c.role in IDENTIFYING for c in columns):
        ex = extract(chosen, rows, header, columns, boards=boards, include_hidden=include_hidden, include_dnp=include_dnp)
    else:
        # No column says what the part is. Return the columns anyway (the person picks one), not an error that hides them.
        ex = Extraction()
        warnings.append("no_identifying_column")
    for w in ex.warnings:
        if w not in warnings:
            warnings.append(w)
    if len(ex.lines) > MAX_LINES:
        raise ImportProblem("import_too_many_lines", field="file", message=f"{len(ex.lines)} lines")
    return {
        "file": {"kind": kind, "size": len(data)},
        "sheets": [{"name": s.name, "rows": s.row_count, "visible": s.visible, "chosen": s is chosen} for s in book.sheets],
        "header_row": header,
        "columns": [{"index": c.index, "header": c.header, "role": c.role, "alternatives": c.alternatives, "samples": c.samples} for c in columns],
        "lines": ex.lines,
        "skipped": ex.skipped,
        "warnings": [{"code": w} for w in warnings],
        "limits": {"max_lines": ORDER_LINES, "max_import_lines": MAX_LINES, "max_rows": 5000, "max_bytes": MAX_FILE},
        "params": {"boards": boards, "include_hidden": include_hidden, "include_dnp": include_dnp},
    }

