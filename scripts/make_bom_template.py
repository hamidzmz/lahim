"""Write the sample BOM files offered on the upload tab: web/public/bom-template.xlsx and .csv.

    uv run python scripts/make_bom_template.py

Persian headers, English part numbers, a few rows that show the usual shapes (a part number, a passive described by value
and package). tests/test_bom_import.py imports both files through the real importer so they can never rot.
"""

from __future__ import annotations

import csv
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

OUT = Path(__file__).resolve().parent.parent / "web" / "public"
HEADER = ["ردیف", "شماره قطعه", "توضیحات", "تعداد"]
ROWS = [
    [1, "NE555P", "آی‌سی تایمر", 2],
    [2, "LM7805", "رگولاتور ۵ ولت", 1],
    [3, "ATMEGA328P-PU", "میکروکنترلر", 1],
    [4, "IRF3205", "ماسفت", 4],
    [5, "BC547", "ترانزیستور", 10],
]


def main() -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "فهرست قطعات"
    ws.sheet_view.rightToLeft = True
    ws.append(HEADER)
    for row in ROWS:
        ws.append(row)
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="DDE6F5")
        cell.alignment = Alignment(horizontal="center")
    for col, width in zip("ABCD", (8, 24, 28, 10)):
        ws.column_dimensions[col].width = width
    wb.save(OUT / "bom-template.xlsx")
    with (OUT / "bom-template.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, lineterminator="\r\n")
        w.writerow(HEADER)
        w.writerows(ROWS)


if __name__ == "__main__":
    main()
