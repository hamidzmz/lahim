"""Independent style test of the BOM import: files written by hand here, NOT by tests/bomgen.

Each case: (file name, bytes, expected [(qty, substring that must be in the query)], note).
Runs import_bom and prints a table of OK / DIFF. Writes the files so they can be uploaded in the browser too.
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font

from partscan.bom.spreadsheet import ImportProblem, import_bom

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
cases = []


def wb_bytes(wb) -> bytes:
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def add(name, data, expected, note, **kw):
    (OUT / name).write_bytes(data)
    cases.append((name, data, expected, note, kw))


# 1. Persian invoice style: merged title, header on row 3, Persian digits, totals row, RTL sheet
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "لیست خرید"; ws.sheet_view.rightToLeft = True
ws.merge_cells("A1:F1"); ws["A1"] = "لیست خرید قطعات پروژه چراغ چشمک‌زن"; ws["A1"].font = Font(bold=True)
ws.append([]); ws.append(["ردیف", "شرح کالا", "تعداد", "واحد", "قیمت واحد", "مبلغ"])
rows = [(1, "آی سی NE555P", "۱۰", "عدد"), (2, "ترانزیستور 2N2222 TO-92", "۲۰", "عدد"), (3, "مقاومت 10 کیلو اهم 1/4 وات", "۱۰۰", "عدد"),
        (4, "خازن الکترولیت 100uF 25V", "۱۰", "عدد"), (5, "دیود 1N4007", "۵۰", "عدد"), (6, "رگولاتور LM7805", "۵", "عدد")]
for r in rows: ws.append([r[0], r[1], r[2], r[3], "", ""])
ws.append(["", "جمع کل", "", "", "", ""])
add("01_fa_invoice.xlsx", wb_bytes(wb), [(10, "NE555P"), (20, "2N2222"), (100, "10"), (10, "100uF"), (50, "1N4007"), (5, "7805")],
    "Persian invoice: merged title, header row 3, Persian-digit quantities, totals row")

# 2. English hobby BOM with quantity written as text: 10pcs, x5, 5x, "2 ea"
wb = openpyxl.Workbook(); ws = wb.active; ws.append(["Part", "Quantity"])
for p, q in [("ATMEGA328P-PU", "1"), ("LM358N", "x5"), ("IRF3205", "5x"), ("BC547", "10pcs"), ("1N4148", "2 ea"), ("LM2596", "3")]:
    ws.append([p, q])
add("02_en_qty_text.xlsx", wb_bytes(wb), [(1, "ATMEGA328P"), (5, "LM358"), (5, "IRF3205"), (10, "BC547"), (2, "1N4148"), (3, "LM2596")],
    "English, quantity as text: x5, 5x, 10pcs, 2 ea")

# 3. Altium-like: Comment / Designator / Footprint / Quantity; designators list
wb = openpyxl.Workbook(); ws = wb.active; ws.append(["Comment", "Description", "Designator", "Footprint", "LibRef", "Quantity"])
for r in [("100nF", "Capacitor", "C1, C2, C3, C4", "0805", "CAP", 4), ("10k", "Resistor", "R1, R2, R3", "0805", "RES", 3),
          ("ATMEGA328P-AU", "MCU", "U1", "TQFP-32", "MCU", 1), ("LM1117-3.3", "LDO", "U2", "SOT-223", "LDO", 1),
          ("LED red", "LED", "D1, D2", "0603", "LED", 2)]:
    ws.append(list(r))
add("03_altium.xlsx", wb_bytes(wb), [(4, "100nF"), (3, "10k"), (1, "ATMEGA328P"), (1, "LM1117"), (2, "LED")], "Altium-style export")

# 4. One column of part numbers, no header, no quantities
wb = openpyxl.Workbook(); ws = wb.active
for p in ["NE555P", "LM7805", "IRF540N", "BC337", "ESP32-WROOM-32", "ULN2003A"]: ws.append([p])
add("04_single_column.xlsx", wb_bytes(wb), [(1, "NE555P"), (1, "7805"), (1, "IRF540N"), (1, "BC337"), (1, "ESP32"), (1, "ULN2003")],
    "single column, no header, no quantity")

# 5. Logo/notes rows above the header (header on row 7), notes below
wb = openpyxl.Workbook(); ws = wb.active
for t in ["شرکت آزمایشی", "پروژه: کنترلر دما", "تاریخ: 1405/09/27", "", "", ""]: ws.append([t])
ws.append(["No.", "Mfr. Part No.", "Description", "Qty.", "Unit"])
for i, (p, d, q) in enumerate([("LM35DZ", "temperature sensor", 2), ("PIC16F877A-I/P", "microcontroller", 1), ("L293D", "motor driver", 2), ("1N5819", "schottky diode", 4)], 1):
    ws.append([i, p, d, q, "pcs"])
ws.append([]); ws.append(["Note: prices not included"])
add("05_header_row7.xlsx", wb_bytes(wb), [(2, "LM35DZ"), (1, "PIC16F877A"), (2, "L293D"), (4, "1N5819")], "header on row 7, notes above and below")

# 6. Cover sheet first, BOM on the second sheet
wb = openpyxl.Workbook(); cover = wb.active; cover.title = "Cover"; cover.append(["Project X"]); cover.append(["Rev 2"])
ws = wb.create_sheet("BOM"); ws.append(["Item", "MPN", "Qty"])
for i, (p, q) in enumerate([("TL072CP", 2), ("NE5532P", 2), ("LM317T", 1), ("2N3055", 2)], 1): ws.append([i, p, q])
add("06_two_sheets.xlsx", wb_bytes(wb), [(2, "TL072"), (2, "NE5532"), (1, "LM317"), (2, "2N3055")], "cover sheet first, BOM on sheet 2")

# 7. DNP / do not populate rows and a header with DNP column
wb = openpyxl.Workbook(); ws = wb.active; ws.append(["Reference", "Value", "Qty", "DNP"])
for r in [("R1", "10k 0603", 1, ""), ("R2", "4.7k 0603", 1, ""), ("C1", "100nF 0603", 1, "DNP"), ("U1", "LM358D", 1, "")]: ws.append(list(r))
add("07_dnp.xlsx", wb_bytes(wb), [(1, "10k"), (1, "4.7k"), (1, "LM358")], "DNP column: C1 must be excluded by default")

# 8. Values only (no MPN) with footprints, Persian
wb = openpyxl.Workbook(); ws = wb.active; ws.append(["مقدار", "پکیج", "تعداد"])
for r in [("10k", "0805", 20), ("100nF", "0805", 30), ("1uF", "1206", 10), ("22pF", "0603", 4)]: ws.append(list(r))
add("08_values_fa.xlsx", wb_bytes(wb), [(20, "10k"), (30, "100nF"), (10, "1uF"), (4, "22pF")], "values and footprints, no MPN, Persian headers")

# 9. Numbers stored as numbers/floats, quantity float 2.0, header in caps with dots
wb = openpyxl.Workbook(); ws = wb.active; ws.append(["P/N", "QTY.", "REF DES"])
for r in [("STM32F103C8T6", 1.0, "U1"), ("AMS1117-3.3", 2.0, "U2,U3"), ("SS14", 4, "D1-D4"), ("HC-SR04", 1, "M1")]: ws.append(list(r))
add("09_caps_floats.xlsx", wb_bytes(wb), [(1, "STM32F103C8"), (2, "AMS1117"), (4, "SS14"), (1, "HC-SR04")], "caps headers, float quantities")

# 10. CSV in Windows-1256 (Persian Excel 'CSV' on an Iranian PC), semicolon
txt = "ردیف;نام قطعه;تعداد\r\n1;NE555P;10\r\n2;LM358N;4\r\n3;مقاومت 1k;50\r\n4;ترانزیستور BC547;20\r\n"
add("10_cp1256.csv", txt.replace("ی", "ي").encode("cp1256", errors="replace"), [(10, "NE555P"), (4, "LM358"), (50, "1k"), (20, "BC547")], "Windows-1256 CSV, semicolons")

# 11. UTF-8 with BOM, comma, quoted descriptions containing commas
txt = '﻿Part Number,Description,Quantity\r\nIRF3205,"MOSFET, N-channel, 55V",5\r\nLM2596S-ADJ,"Buck regulator, adjustable",2\r\n'
add("11_utf8_bom.csv", txt.encode("utf-8"), [(5, "IRF3205"), (2, "LM2596")], "UTF-8 BOM CSV with quoted commas")

# 12. Tab separated text pasted from a web page
add("12_tsv.txt", "Qty\tPart\n10\tNE555P\n5\tLM7805\n2\tIRF3205\n".encode(), [(10, "NE555P"), (5, "7805"), (2, "IRF3205")], "tab-separated text")

# 13. Quantity column before part, extra empty columns and blank rows in the middle
wb = openpyxl.Workbook(); ws = wb.active; ws.append(["", "Qty", "", "Item", "", "Notes"])
ws.append(["", 3, "", "ATTINY85-20PU", "", ""]); ws.append([]); ws.append(["", 2, "", "LM393N", "", "optional"]); ws.append(["", 1, "", "CD4017BE", "", ""])
add("13_gaps.xlsx", wb_bytes(wb), [(3, "ATTINY85"), (2, "LM393"), (1, "CD4017")], "blank columns, blank row in the middle")

# 14. Part number plus 'or equivalent' text, copy/original markers
wb = openpyxl.Workbook(); ws = wb.active; ws.append(["Part", "Qty", "Remark"])
for r in [("NE555 (original)", 2, ""), ("LM358 or equivalent", 3, ""), ("IRF3205 copy ok", 4, "china ok"), ("7805 TO-220", 2, "")]: ws.append(list(r))
add("14_remarks.xlsx", wb_bytes(wb), [(2, "NE555"), (3, "LM358"), (4, "IRF3205"), (2, "7805")], "remarks inside the part cell")

# 15. Wide sheet: 40 columns, the BOM columns far to the right
wb = openpyxl.Workbook(); ws = wb.active
hdr = [f"col{i}" for i in range(1, 36)] + ["Manufacturer Part Number", "Qty", "Supplier"]
ws.append(hdr)
for p, q in [("ESP32-WROOM-32", 2), ("MCP2515", 1), ("SN74HC595N", 3)]:
    ws.append([""] * 35 + [p, q, "x"])
add("15_wide.xlsx", wb_bytes(wb), [(2, "ESP32"), (1, "MCP2515"), (3, "74HC595")], "40 columns, data far right")

# 16. Merged part cells (group header repeated) and bold header; Excel table style
wb = openpyxl.Workbook(); ws = wb.active; ws.append(["Group", "Part", "Qty"])
ws.append(["Power", "LM2596S-ADJ", 1]); ws.append(["", "1N5822", 2]); ws.append(["", "47uH inductor", 1])
ws.append(["Logic", "SN74HC595N", 2]); ws.append(["", "CD4017BE", 1]); ws.merge_cells("A2:A4"); ws.merge_cells("A5:A6")
add("16_grouped.xlsx", wb_bytes(wb), [(1, "LM2596"), (2, "1N5822"), (1, "47uH"), (2, "74HC595"), (1, "CD4017")], "merged group column")

# 17. Hidden row and hidden column
wb = openpyxl.Workbook(); ws = wb.active; ws.append(["Part", "Qty", "Internal"])
for p, q in [("LM7805", 1), ("LM7812", 1), ("LM7905", 1)]: ws.append([p, q, "x"])
ws.row_dimensions[3].hidden = True; ws.column_dimensions["C"].hidden = True
add("17_hidden.xlsx", wb_bytes(wb), [(1, "7805"), (1, "7905")], "hidden row 3 (LM7812) must be skipped")

# 18. Quantities with thousands separators / Persian-Arabic digits in text form
wb = openpyxl.Workbook(); ws = wb.active; ws.append(["نام", "تعداد"])
for p, q in [("آی سی L293D", "۱٬۰۰۰"), ("خازن 100nF", "٥٠"), ("LM358", "3,000")]: ws.append([p, q])
add("18_digits.xlsx", wb_bytes(wb), [(1000, "L293D"), (50, "100nF"), (3000, "LM358")], "Persian thousands separator, Arabic-Indic digits")

(OUT / "expected.json").write_text(json.dumps([{"file": c[0], "note": c[3], "expected": [list(e) for e in c[2]]} for c in cases], ensure_ascii=False, indent=1), encoding="utf-8")
ok = 0
report = []
for name, data, expected, note, kw in cases:
    try:
        res = import_bom(data, **kw)
    except ImportProblem as e:
        report.append((name, "ERROR", f"{e.code}: {e.message}", note)); continue
    lines = [ln for ln in res["lines"] if not ln["excluded"]]
    got = [(ln["qty"], ln["query"]) for ln in lines]
    problems = []
    if len(got) != len(expected):
        problems.append(f"{len(got)} lines, expected {len(expected)}")
    for (q, sub), (gq, gs) in zip(expected, got):
        if gq != q or sub.lower() not in gs.lower():
            problems.append(f"want {q}x ~{sub!r} got {gq}x {gs!r}")
    status = "OK" if not problems else "DIFF"
    ok += status == "OK"
    extra = f"header_row={res['header_row']} warns={[w['code'] for w in res['warnings']]} skipped={ {k: v for k, v in res['skipped'].items() if v} }"
    report.append((name, status, "; ".join(problems) or extra, note))
for r in report:
    print(f"[{r[1]:5}] {r[0]:24} {r[3]}\n        {r[2]}")
print(f"\n{ok}/{len(cases)} files read exactly as expected")
