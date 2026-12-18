"""Building blocks for the seeded BOM fixture generator (see tests/bomgen/scenarios.py).

Everything here is deterministic for a given random.Random, writes only into the directory it is given, and
needs no network. The files it makes are test data: part numbers and names come from a small public pool.
"""

from __future__ import annotations

import csv
import datetime
import io
import random
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
AR_DIGITS = "٠١٢٣٤٥٦٧٨٩"


def fa(value: Any) -> str:
    """ASCII digits to Persian digits."""
    return "".join(FA_DIGITS[int(c)] if c.isdigit() else c for c in str(value))


def ar(value: Any) -> str:
    """ASCII digits to Arabic-Indic digits."""
    return "".join(AR_DIGITS[int(c)] if c.isdigit() else c for c in str(value))


def arabic_letters(text: str) -> str:
    """Persian yeh and kaf replaced by the Arabic forms many keyboards and old files use."""
    return text.replace("ی", "ي").replace("ک", "ك")


# --------------------------------------------------------------------------------------------------- data pool
# (mpn, manufacturer, description en, description fa, package)
ICS = [
    ("NE555P", "Texas Instruments", "Timer IC", "آی‌سی تایمر", "DIP-8"),
    ("LM7805", "ST", "5V linear regulator", "رگولاتور ۵ ولت", "TO-220"),
    ("LM2596S-ADJ", "Texas Instruments", "Buck regulator", "رگولاتور سوئیچینگ", "TO-263-5"),
    ("ATMEGA328P-PU", "Microchip", "8-bit microcontroller", "میکروکنترلر هشت بیتی", "DIP-28"),
    ("ESP32-WROOM-32", "Espressif", "WiFi and Bluetooth module", "ماژول وای‌فای و بلوتوث", "SMD"),
    ("IRF3205", "Infineon", "N-channel MOSFET", "ماسفت کانال N", "TO-220"),
    ("LM358", "Texas Instruments", "Dual op-amp", "آپ‌امپ دوتایی", "DIP-8"),
    ("1N4007", "Diodes Inc", "Rectifier diode", "دیود یکسوساز", "DO-41"),
    ("BC547", "ON Semiconductor", "NPN transistor", "ترانزیستور NPN", "TO-92"),
    ("STM32F103C8T6", "ST", "ARM microcontroller", "میکروکنترلر آرم", "LQFP-48"),
    ("ULN2003A", "Texas Instruments", "Darlington driver array", "آرایه درایور", "DIP-16"),
    ("L298N", "ST", "Dual motor driver", "درایور موتور دوتایی", "Module"),
    ("DHT22", "Aosong", "Humidity sensor", "سنسور رطوبت", "Module"),
    ("BMP280", "Bosch", "Pressure sensor", "سنسور فشار", "Module"),
    ("MCP2551", "Microchip", "CAN transceiver", "فرستنده گیرنده کن", "DIP-8"),
    ("AMS1117-3.3", "AMS", "3.3V regulator", "رگولاتور ۳٫۳ ولت", "SOT-223"),
]
# (type en, type fa, designator prefix, values)
PASSIVE_KINDS = [
    ("resistor", "مقاومت", "R", ["100", "220", "470", "1k", "2.2k", "4.7k", "10k", "47k", "100k", "1M"]),
    ("capacitor", "خازن", "C", ["22pF", "100pF", "10nF", "100nF", "1uF", "10uF", "100uF", "470uF"]),
]
PACKAGES = ["0402", "0603", "0805", "1206"]
IC_PREFIX = {"TO-92": "Q", "DO-41": "D", "Module": "M"}


@dataclass
class Item:
    kind: str  # "ic" or "passive"
    mpn: str
    mfr: str
    desc_en: str
    desc_fa: str
    value: str
    package: str
    type_en: str
    type_fa: str
    qty: int
    desig: list[str]

    def desc(self, lang: str) -> str:
        return self.desc_en if lang == "en" else self.desc_fa


def make_items(rng: random.Random, n: int, passive_share: float = 0.4) -> list[Item]:
    """n distinct items, passives and ICs mixed, each with designators whose count equals the quantity."""
    counters: dict[str, int] = {}
    items: list[Item] = []
    seen: set[str] = set()
    ics = ICS[:]
    rng.shuffle(ics)
    while len(items) < n:
        if rng.random() < passive_share or not ics:
            type_en, type_fa, prefix, values = rng.choice(PASSIVE_KINDS)
            value, package = rng.choice(values), rng.choice(PACKAGES)
            key = f"{type_en}|{value}|{package}"
            if key in seen:
                continue
            seen.add(key)
            qty = rng.randint(1, 12)
            start = counters.get(prefix, 0)
            desig = [f"{prefix}{start + i + 1}" for i in range(qty)]
            counters[prefix] = start + qty
            items.append(Item("passive", "", "", type_en.capitalize(), type_fa, value, package, type_en, type_fa, qty, desig))
        else:
            mpn, mfr, d_en, d_fa, package = ics.pop()
            qty = rng.randint(1, 4)
            prefix = IC_PREFIX.get(package, "U")
            start = counters.get(prefix, 0)
            desig = [f"{prefix}{start + i + 1}" for i in range(qty)]
            counters[prefix] = start + qty
            items.append(Item("ic", mpn, mfr, d_en, d_fa, "", package, d_en.lower(), d_fa, qty, desig))
    return items


def query_of(item: Item, lang: str, *, use_mpn: bool = True) -> str:
    """The query the importer is expected to build (spec section 5.2)."""
    if item.kind == "ic" and use_mpn:
        return item.mpn
    if item.kind == "passive":
        if lang == "en":
            return f"{item.value} {item.package} {item.type_en}"
        return f"{item.type_fa} {item.value} {item.package}"
    return item.desc(lang)


def evidence_of(item: Item, *, use_mpn: bool = True) -> list[str]:
    """Tokens that must be visible in the source row for this line."""
    if item.kind == "ic" and use_mpn:
        return [item.mpn]
    if item.kind == "passive":
        return [item.value, item.package]
    return [item.desc_en, item.desc_fa]


# --------------------------------------------------------------------------------------------------- aliases
ALIASES = {
    "en": {
        "row": ["No.", "Item", "#", "Line", "No"],
        "mpn": ["MPN", "Manufacturer Part Number", "Part Number", "Part No", "P/N", "Part", "Model"],
        "manufacturer": ["Manufacturer", "Mfr", "Brand"],
        "description": ["Description", "Desc", "Details"],
        "value": ["Value", "Comment"],
        "package": ["Footprint", "Package", "Case"],
        "qty": ["Qty", "Quantity", "Count", "Pcs"],
        "designators": ["Reference", "Designator", "RefDes", "References"],
        "dnp": ["DNP", "Do Not Populate"],
        "note": ["Notes", "Remark"],
        "supplier": ["LCSC Part #", "Supplier Part #"],
        "price": ["Unit Price", "Price"],
        "url": ["URL", "Link"],
    },
    "fa": {
        "row": ["ردیف", "شماره"],
        "mpn": ["شماره قطعه", "نام قطعه", "مدل", "کد قطعه", "پارت نامبر", "شماره قطعه سازنده"],
        "manufacturer": ["سازنده", "برند"],
        "description": ["توضیحات", "شرح", "مشخصات"],
        "value": ["ظرفیت", "مشخصه", "مقدار قطعه"],
        "package": ["پکیج", "پکیج قطعه"],
        "qty": ["تعداد", "تعداد کل", "مقدار"],
        "designators": ["شماره مرجع"],
        "dnp": ["نصب نشود"],
        "note": ["ملاحظات", "یادداشت"],
        "supplier": ["کد تامین‌کننده"],
        "price": ["قیمت", "فی"],
        "url": ["لینک"],
    },
}


def noisy_header(rng: random.Random, text: str, lang: str) -> str:
    """Header text as people really type it: case, spaces, underscores, line breaks, Persian letter variants."""
    out = text
    if lang == "en":
        out = rng.choice([out, out.upper(), out.lower(), out.replace(" ", "_"), out.replace(" ", "\n"), f" {out} ", out.title()])
    else:
        out = rng.choice([out, arabic_letters(out), out + " ", out.replace(" ", "‌"), out.replace(" ", "\n"), f" {out}"])
    return out


@dataclass
class Layout:
    roles: list[str]
    headers: list[str]

    def col(self, role: str) -> int:
        return self.roles.index(role)

    def columns(self) -> dict[str, int]:
        return {role: i for i, role in enumerate(self.roles)}


def make_layout(rng: random.Random, lang: str, roles: list[str], *, shuffle: bool = False, headers: dict[str, str] | None = None,
                noisy: bool = False) -> Layout:
    roles = roles[:]
    if shuffle:
        head = [r for r in roles if r == "row"]
        rest = [r for r in roles if r != "row"]
        rng.shuffle(rest)
        roles = head + rest
    texts = []
    for role in roles:
        if headers and role in headers:
            text = headers[role]
        else:
            text = rng.choice(ALIASES[lang][role])
        texts.append(noisy_header(rng, text, lang) if noisy else text)
    return Layout(roles, texts)


# --------------------------------------------------------------------------------------------------- cells
@dataclass
class Err:
    text: str = "#N/A"


@dataclass
class Dt:
    value: datetime.date
    fmt: str = "d-mmm"


@dataclass
class Num:
    value: float
    fmt: str = "General"


def qty_cell(qty: int, mode: str, lang: str, rng: random.Random) -> Any:
    if mode == "int":
        return qty
    if mode == "float":
        return float(qty)
    if mode == "text":
        return str(qty)
    if mode == "fa":
        return fa(qty)
    if mode == "mixed":
        forms = ["{q}", "{q}x", "x{q}", "{q} pcs", "{q} ea", "qty {q}", "{q} pc"] if lang == "en" else ["{q}", "{q} عدد", "{q} تا", "{q}"]
        text = rng.choice(forms).format(q=qty)
        return fa(text) if lang == "fa" and rng.random() < 0.6 else (ar(text) if rng.random() < 0.1 else text)
    raise ValueError(mode)


def render(item: Item, role: str, lang: str, index: int, rng: random.Random, *, qty_mode: str = "int", use_mpn: bool = True) -> Any:
    if role == "row":
        return index
    if role == "mpn":
        return item.mpn if (item.kind == "ic" and use_mpn) else ""
    if role == "manufacturer":
        return item.mfr
    if role == "description":
        if item.kind == "passive":
            return f"{item.type_fa} {item.value}" if lang == "fa" else f"{item.type_en.capitalize()} {item.value} {item.package}"
        return item.desc(lang)
    if role == "value":
        return item.value if item.kind == "passive" else (item.mpn if item.kind == "ic" else "")
    if role == "package":
        return item.package
    if role == "qty":
        return qty_cell(item.qty, qty_mode, lang, rng)
    if role == "designators":
        return ", ".join(item.desig)
    if role == "dnp":
        return ""
    if role == "note":
        return ""
    if role == "supplier":
        return f"C{rng.randint(10000, 999999)}"
    if role == "price":
        return round(rng.uniform(0.01, 12), 2)
    if role == "url":
        return f"https://example.com/part/{rng.randint(1000, 9999)}"
    raise ValueError(role)


# --------------------------------------------------------------------------------------------------- sheets
@dataclass
class Sheet:
    name: str
    rows: list[list[Any]] = field(default_factory=list)
    merges: list[str] = field(default_factory=list)
    hidden_rows: set[int] = field(default_factory=set)
    hidden_cols: set[int] = field(default_factory=set)
    state: str = "visible"
    rtl: bool = False
    autofilter: str = ""
    kind: str = "sheet"  # "sheet" or "chart"
    cached: dict[tuple[int, int], Any] = field(default_factory=dict)
    font: str = ""

    def add(self, row: list[Any]) -> int:
        self.rows.append(list(row))
        return len(self.rows)  # 1-based sheet row number


def _apply(ws: Any, sheet: Sheet) -> None:
    for r, row in enumerate(sheet.rows, 1):
        for c, value in enumerate(row, 1):
            if value is None or value == "":
                continue
            cell = ws.cell(r, c)
            if isinstance(value, Err):
                cell.value = value.text
                cell.data_type = "e"
            elif isinstance(value, Dt):
                cell.value = value.value
                cell.number_format = value.fmt
            elif isinstance(value, Num):
                cell.value = value.value
                cell.number_format = value.fmt
            else:
                cell.value = value
            if sheet.font:
                cell.font = Font(name=sheet.font)
    for ref in sheet.merges:
        ws.merge_cells(ref)
        ws[ref.split(":")[0]].alignment = Alignment(horizontal="center")
    for r in sheet.hidden_rows:
        ws.row_dimensions[r].hidden = True
    for c in sheet.hidden_cols:
        ws.column_dimensions[openpyxl.utils.get_column_letter(c)].hidden = True
    ws.sheet_state = sheet.state
    if sheet.rtl:
        ws.sheet_view.rightToLeft = True
    if sheet.autofilter:
        ws.auto_filter.ref = sheet.autofilter
    for col in range(1, 8):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 22


def style_header(ws: Any, row: int, width: int) -> None:
    for c in range(1, width + 1):
        cell = ws.cell(row, c)
        if cell.value is not None:
            cell.font = Font(bold=True, name=cell.font.name)
            cell.fill = PatternFill("solid", fgColor="DDE6F5")


def write_xlsx(path: Path, sheets: list[Sheet], *, header_rows: dict[str, int] | None = None, macro: bool = False) -> None:
    from openpyxl.chart import BarChart, Reference

    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    first_data_sheet: Any = None
    for sheet in sheets:
        if sheet.kind == "chart":
            cs = wb.create_chartsheet(sheet.name[:31])
            chart = BarChart()
            if first_data_sheet is not None:
                chart.add_data(Reference(first_data_sheet, min_col=2, min_row=1, max_row=min(first_data_sheet.max_row, 10)))
            cs.add_chart(chart)
            continue
        ws = wb.create_sheet(sheet.name[:31])
        first_data_sheet = first_data_sheet or ws
        _apply(ws, sheet)
        if header_rows and sheet.name in header_rows:
            style_header(ws, header_rows[sheet.name], max((len(r) for r in sheet.rows), default=1))
    wb.save(path)
    cached = {(i, k): v for i, sheet in enumerate([s for s in sheets if s.kind == "sheet"], 1) for k, v in sheet.cached.items()}
    if cached:
        _patch_cached(path, cached)
    if macro:
        _make_macro(path)


def rewrite_zip(path: Path, edit: Any) -> None:
    """edit(name, data) -> bytes | None (None drops the entry). Extra entries can be added through edit(None, None)."""
    with zipfile.ZipFile(path) as src:
        entries = [(i, src.read(i.filename)) for i in src.infolist()]
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as dst:
        for info, data in entries:
            new = edit(info.filename, data)
            if new is not None:
                dst.writestr(info.filename, new)
        for name, data in edit(None, None) or []:
            dst.writestr(name, data)
    path.write_bytes(out.getvalue())


def _patch_cached(path: Path, cached: dict[tuple[int, tuple[int, int]], Any]) -> None:
    from openpyxl.utils import get_column_letter

    def edit(name: str | None, data: bytes | None) -> Any:
        if name is None:
            return None
        m = re.fullmatch(r"xl/worksheets/sheet(\d+)\.xml", name)
        if not m:
            return data
        text = data.decode("utf-8")
        for (sheet_no, (row, col)), value in cached.items():
            if sheet_no != int(m.group(1)):
                continue
            ref = f"{get_column_letter(col)}{row}"
            text, n = re.subn(rf'(<c r="{ref}"[^>]*>)(<f>[^<]*</f>)<v\s*/>', rf"\1\2<v>{value}</v>", text)
            if n == 0:
                text = re.sub(rf'(<c r="{ref}"[^>]*>)(<f>[^<]*</f>)<v></v>', rf"\1\2<v>{value}</v>", text)
        return text.encode("utf-8")

    rewrite_zip(path, edit)


def _make_macro(path: Path) -> None:
    """Turn the workbook into a macro-enabled one by adding a (dummy) vbaProject part and the matching content types."""

    def edit(name: str | None, data: bytes | None) -> Any:
        if name is None:
            return [("xl/vbaProject.bin", b"\xd0\xcf\x11\xe0" + b"LAHIM-TEST-NOT-REAL-VBA" * 40)]
        if name == "[Content_Types].xml":
            text = data.decode("utf-8")
            text = text.replace("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml",
                                "application/vnd.ms-excel.sheet.macroEnabled.main+xml")
            text = text.replace("</Types>", '<Default Extension="bin" ContentType="application/vnd.ms-office.vbaProject"/></Types>')
            return text.encode("utf-8")
        if name == "xl/_rels/workbook.xml.rels":
            text = data.decode("utf-8")
            text = text.replace(
                "</Relationships>",
                '<Relationship Id="rIdVba" Type="http://schemas.microsoft.com/office/2006/relationships/vbaProject" '
                'Target="vbaProject.bin"/></Relationships>')
            return text.encode("utf-8")
        return data

    rewrite_zip(path, edit)


def add_external_link(path: Path) -> None:
    """Add an externalLink part pointing at another workbook (never followed by a safe reader)."""

    def edit(name: str | None, data: bytes | None) -> Any:
        if name is None:
            return [
                ("xl/externalLinks/externalLink1.xml",
                 '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<externalLink xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                 '<externalBook xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="rId1">'
                 '<sheetNames><sheetName val="Sheet1"/></sheetNames></externalBook></externalLink>'),
                ("xl/externalLinks/_rels/externalLink1.xml.rels",
                 '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/externalLinkPath" '
                 'Target="file:///lahim-test-other-workbook.xlsx" TargetMode="External"/></Relationships>'),
            ]
        if name == "[Content_Types].xml":
            return data.decode("utf-8").replace(
                "</Types>",
                '<Override PartName="/xl/externalLinks/externalLink1.xml" '
                'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.externalLink+xml"/></Types>').encode("utf-8")
        if name == "xl/_rels/workbook.xml.rels":
            return data.decode("utf-8").replace(
                "</Relationships>",
                '<Relationship Id="rIdExt1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/externalLink" '
                'Target="externalLinks/externalLink1.xml"/></Relationships>').encode("utf-8")
        if name == "xl/workbook.xml":
            text = data.decode("utf-8")
            if "<externalReferences>" not in text:
                text = text.replace("<sheets>", "<sheets>", 1)
                text = re.sub(r"(</sheets>)", r'\1<externalReferences><externalReference xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="rIdExt1"/></externalReferences>', text, 1)
            return text.encode("utf-8")
        return data

    rewrite_zip(path, edit)


def write_xls(path: Path, sheets: list[Sheet]) -> None:
    import xlwt

    wb = xlwt.Workbook(encoding="utf-8")
    for sheet in sheets:
        ws = wb.add_sheet(sheet.name[:31])
        merged_tops = {(_cell(ref.split(":")[0])[1], _cell(ref.split(":")[0])[0]) for ref in sheet.merges}
        for r, row in enumerate(sheet.rows):
            for c, value in enumerate(row):
                if value is None or value == "" or isinstance(value, (Err, Dt, Num)) or (r, c) in merged_tops:
                    continue
                ws.write(r, c, value)
        for ref in sheet.merges:
            a, b = ref.split(":")
            (c1, r1), (c2, r2) = _cell(a), _cell(b)
            ws.write_merge(r1, r2, c1, c2, sheet.rows[r1][c1])
        for r in sheet.hidden_rows:
            ws.row(r - 1).hidden = True
    wb.save(str(path))


def _cell(ref: str) -> tuple[int, int]:
    from openpyxl.utils import column_index_from_string

    m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
    return column_index_from_string(m.group(1)) - 1, int(m.group(2)) - 1


def write_ods(path: Path, sheets: list[Sheet]) -> None:
    from odf.opendocument import OpenDocumentSpreadsheet
    from odf.table import Table, TableCell, TableRow
    from odf.text import P

    doc = OpenDocumentSpreadsheet()
    for sheet in sheets:
        table = Table(name=sheet.name)
        for r, row in enumerate(sheet.rows, 1):
            tr = TableRow(visibility="collapse") if r in sheet.hidden_rows else TableRow()
            for value in row:
                if value is None or value == "" or isinstance(value, (Err, Dt, Num)):
                    tr.addElement(TableCell())
                elif isinstance(value, (int, float)) and not isinstance(value, bool):
                    tr.addElement(TableCell(valuetype="float", value=value))
                else:
                    cell = TableCell(valuetype="string")
                    cell.addElement(P(text=str(value)))
                    tr.addElement(cell)
            table.addElement(tr)
        doc.spreadsheet.addElement(table)
    doc.save(str(path))


def write_csv(path: Path, rows: list[list[Any]], *, encoding: str = "utf-8", delimiter: str = ",") -> None:
    buf = io.StringIO(newline="")
    csv.writer(buf, delimiter=delimiter, lineterminator="\r\n").writerows(rows)
    path.write_bytes(buf.getvalue().encode(encoding))
