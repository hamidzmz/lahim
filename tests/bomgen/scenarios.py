"""The scenario catalogue of docs/specs/2026-12-18-excel-bom-import-spec.md section 4, as generated files.

Every scenario runs once per language ("en", "fa"). Each file gets an entry in manifest.json with the result
the importer is expected to produce (the "gold" lines, skipped-row counts and warning codes). The data is random
but seeded: the same seed always writes the same bytes.
"""

from __future__ import annotations

import datetime
import io
import json
import random
import zipfile
from pathlib import Path
from typing import Any, Callable

from . import lib
from .lib import Dt, Err, Item, Layout, Num, Sheet, fa, ar, arabic_letters

SEED = 20261218
REGISTRY: list[tuple[str, str, str, Callable[["Case"], None]]] = []

STD = ["row", "mpn", "manufacturer", "description", "value", "package", "qty"]
CORE = ["row", "mpn", "description", "qty"]


def scenario(sid: str, slug: str, title: str):
    def deco(fn: Callable[["Case"], None]) -> Callable[["Case"], None]:
        REGISTRY.append((sid, slug, title, fn))
        return fn

    return deco


class Case:
    def __init__(self, gen: "Generator", sid: str, slug: str, title: str, lang: str, variant: str = "") -> None:
        self.gen, self.sid, self.slug, self.title, self.lang, self.variant = gen, sid, slug, title, lang, variant
        self.rng = random.Random(f"{gen.seed}:{sid}{variant}:{lang}")
        self.gold: list[dict[str, Any]] = []
        self.skipped: dict[str, int] = {}
        self.warnings: list[str] = []
        self.params: dict[str, Any] = {}
        self.error: Any = None
        self.sheet_name: str | None = None
        self.header_row: int | None = None
        self.columns: dict[str, int] = {}
        self.note = ""
        self._counter = 0

    # ---- helpers
    def t(self, en: str, fa_text: str) -> str:
        return en if self.lang == "en" else fa_text

    def variant_case(self, name: str, title: str = "") -> "Case":
        return Case(self.gen, self.sid, self.slug, title or self.title, self.lang, name)

    def items(self, n: int, passive_share: float = 0.4) -> list[Item]:
        return lib.make_items(self.rng, n, passive_share)

    def layout(self, roles: list[str], **kw: Any) -> Layout:
        return lib.make_layout(self.rng, self.lang, roles, **kw)

    def titles(self, n: int) -> list[str]:
        pool = [
            self.t("Project: 12V power supply", "پروژه: منبع تغذیه ۱۲ ولت"),
            self.t("Prepared by: Electronics workshop", "تهیه‌کننده: کارگاه الکترونیک"),
            self.t("Date: 2026-12-18", "تاریخ: ۱۴۰۵/۰۹/۲۷"),
            self.t("Revision: B", "نسخه: ب"),
            self.t("Customer: Example Co.", "مشتری: شرکت نمونه"),
        ]
        return [pool[i % len(pool)] + ("" if i < len(pool) else f" ({i})") for i in range(n)]

    def sheet_default_name(self) -> str:
        return self.t("BOM", "فهرست قطعات")

    def new_sheet(self, lay: Layout, *, title_rows: int = 0, header: bool = True, name: str | None = None, rtl: bool = False,
                  merge_title: bool = True) -> Sheet:
        sh = Sheet(name or self.sheet_default_name(), rtl=rtl, font="Tahoma" if self.lang == "fa" else "")
        for i, text in enumerate(self.titles(title_rows)):
            sh.add([text])
        if title_rows and merge_title:
            sh.merges.append(f"A1:{_col(len(lay.roles))}1")
        if header:
            self.header_row = sh.add(lay.headers)
        self.sheet_name = sh.name
        self.columns = lay.columns()
        return sh

    def line(self, sh: Sheet, lay: Layout, item: Item, *, qty_mode: str = "int", use_mpn: bool = True, value_ic: bool = False,
             flags: list[str] | tuple[str, ...] = (), qty: Any = "auto", query: str | None = None, evidence: list[str] | None = None,
             excluded: bool = False, gold: bool = True, overrides: dict[str, Any] | None = None, note: str = "") -> int:
        self._counter += 1
        row = []
        for role in lay.roles:
            if role == "value" and item.kind == "ic":
                v = item.mpn if value_ic else ""
            else:
                v = lib.render(item, role, self.lang, self._counter, self.rng, qty_mode=qty_mode, use_mpn=use_mpn)
            if overrides and role in overrides:
                v = overrides[role]
            row.append(v)
        r = sh.add(row)
        if gold:
            self.gold.append({
                "source_row": r,
                "qty": item.qty if qty == "auto" else qty,
                "query": (None if query == "__none__" else lib.query_of(item, self.lang, use_mpn=use_mpn) if query is None else query),
                "flags": list(flags),
                "excluded": excluded,
                "evidence": lib.evidence_of(item, use_mpn=use_mpn) if evidence is None else evidence,
                "note": note,
            })
        return r

    def skip(self, kind: str, n: int = 1) -> None:
        self.skipped[kind] = self.skipped.get(kind, 0) + n

    def warn(self, code: str) -> None:
        if code not in self.warnings:
            self.warnings.append(code)

    # ---- writers
    def _path(self, ext: str) -> Path:
        return self.gen.out / f"{self.sid}{self.variant}_{self.slug}_{self.lang}.{ext}"

    def _register(self, path: Path, fmt: str, sheets: list[Sheet] | None, extra: dict[str, Any] | None = None) -> None:
        entry = {
            "id": f"{self.sid}{self.variant}",
            "scenario": self.sid,
            "file": path.name,
            "format": fmt,
            "lang": self.lang,
            "title": self.title if not self.variant else f"{self.title} ({self.variant})",
            "note": self.note,
            "seed": f"{self.gen.seed}:{self.sid}{self.variant}:{self.lang}",
            "size": path.stat().st_size,
            "params": self.params,
            "expect": {
                "error": self.error,
                "sheet": self.sheet_name,
                "header_row": self.header_row,
                "columns": self.columns,
                "lines": self.gold,
                "skipped": self.skipped,
                "warnings": self.warnings,
                "sheets": [{"name": s.name, "state": s.state, "kind": s.kind, "rows": len(s.rows)} for s in (sheets or [])],
            },
        }
        if extra:
            entry.update(extra)
        self.gen.entries.append(entry)

    def xlsx(self, sheets: list[Sheet], *, macro: bool = False, ext: str = "xlsx", post: Callable[[Path], None] | None = None) -> Path:
        path = self._path(ext)
        hdr = {self.sheet_name: self.header_row} if self.header_row and self.sheet_name else None
        lib.write_xlsx(path, sheets, header_rows=hdr, macro=macro)
        if post:
            post(path)
        self._register(path, ext, sheets)
        return path

    def xls(self, sheets: list[Sheet]) -> Path:
        path = self._path("xls")
        lib.write_xls(path, sheets)
        self._register(path, "xls", sheets)
        return path

    def ods(self, sheets: list[Sheet]) -> Path:
        path = self._path("ods")
        lib.write_ods(path, sheets)
        self._register(path, "ods", sheets)
        return path

    def csv(self, sheet: Sheet, *, encoding: str = "utf-8", delimiter: str = ",", ext: str = "csv") -> Path:
        path = self._path(ext)
        rows = sheet.rows
        if encoding.lower().replace("_", "-") in ("cp1256", "windows-1256", "iso-8859-6"):
            rows = [[_ascii_digits(v).replace("ی", "ي") if isinstance(v, str) else v for v in r] for r in sheet.rows]
        lib.write_csv(path, rows, encoding=encoding, delimiter=delimiter)
        self._register(path, "csv" if ext == "csv" else ext, None, {"encoding": encoding, "delimiter": delimiter})
        return path

    def raw(self, data: bytes, ext: str, fmt: str) -> Path:
        path = self._path(ext)
        path.write_bytes(data)
        self._register(path, fmt, None)
        return path


def _ascii_digits(text: str) -> str:
    table = {ord(c): str(i) for i, c in enumerate(lib.FA_DIGITS)} | {ord(c): str(i) for i, c in enumerate(lib.AR_DIGITS)}
    table |= {ord("٫"): ".", ord("٬"): ",", ord("×"): "x"}
    return text.translate(table)


def _col(n: int) -> str:
    from openpyxl.utils import get_column_letter

    return get_column_letter(n)


def std(c: Case, n: int = 12, roles: list[str] | None = None, *, title_rows: int = 0, passive_share: float = 0.4, **kw: Any):
    items = c.items(n, passive_share)
    lay = c.layout(roles or STD, shuffle=kw.pop("shuffle", True), **{k: kw.pop(k) for k in ("noisy", "headers") if k in kw})
    sh = c.new_sheet(lay, title_rows=title_rows, **kw)
    return items, lay, sh


def fill(c: Case, sh: Sheet, lay: Layout, items: list[Item], **kw: Any) -> None:
    for it in items:
        c.line(sh, lay, it, **kw)


# =============================================================================================== F: file level
@scenario("F-01", "plain", "Valid xlsx, one sheet, header in row 1")
def f01(c: Case) -> None:
    items, lay, sh = std(c, 14)
    fill(c, sh, lay, items)
    c.xlsx([sh])
    # the same plain BOM in the legacy and OpenDocument formats (reader choice is a phase 2 decision)
    for name, writer in (("x", "xls"), ("o", "ods")):
        k = c.variant_case(name, "Same plain BOM")
        i2, l2, s2 = std(k, 10, passive_share=0.3)
        fill(k, s2, l2, i2)
        getattr(k, writer)([s2])


@scenario("F-02", "wrong-extension", "Content type differs from the file extension")
def f02(c: Case) -> None:
    items, lay, sh = std(c, 8)
    fill(c, sh, lay, items)
    p = c.xlsx([sh], ext="csv")  # an xlsx named .csv
    c.gen.entries[-1]["format"] = "xlsx"
    c.gen.entries[-1]["note"] = "xlsx bytes with a .csv name: the format is decided from the bytes"
    k = c.variant_case("b", "CSV bytes with an .xlsx name")
    i2, l2, s2 = std(k, 8)
    fill(k, s2, l2, i2)
    k.csv(s2, ext="xlsx")
    k.gen.entries[-1]["format"] = "csv"
    k.gen.entries[-1]["note"] = "csv bytes with a .xlsx name"


@scenario("F-03", "empty-file", "Empty file, zero bytes")
def f03(c: Case) -> None:
    c.error = "import_empty_file"
    c.raw(b"", "xlsx", "empty")


@scenario("F-04", "oversize", "Over 5 MB (written on demand, not committed)")
def f04(c: Case) -> None:
    c.error = "import_file_too_large"
    c.gen.large_cases.append(c)
    c.gen.entries.append({"id": "F-04", "scenario": "F-04", "file": None, "format": "csv", "lang": c.lang, "title": c.title, "note": "written on demand by write_large(); about 5.3 MB",
                          "on_demand": True, "seed": f"{c.gen.seed}:F-04:{c.lang}", "size": None, "params": {},
                          "expect": {"error": "import_file_too_large", "sheet": None, "header_row": None, "columns": {}, "lines": [], "skipped": {}, "warnings": [], "sheets": []}})


@scenario("F-05", "corrupt", "Truncated or corrupt archive")
def f05(c: Case) -> None:
    c.error = "import_corrupt"
    items, lay, sh = std(c, 10)
    fill(c, sh, lay, items)
    c.gold = []
    path = c.xlsx([sh])
    data = path.read_bytes()
    path.write_bytes(data[: int(len(data) * 0.6)])
    c.gen.entries[-1]["size"] = path.stat().st_size
    c.gen.entries[-1]["note"] = "an xlsx cut at 60% of its length"
    k = c.variant_case("b", "Garbage inside a valid ZIP header")
    k.error = "import_corrupt"
    k.raw(b"PK\x03\x04" + bytes(k.rng.getrandbits(8) for _ in range(900)), "xlsx", "xlsx")


@scenario("F-06", "encrypted", "Password-protected workbook")
def f06(c: Case) -> None:
    from msoffcrypto.format.ooxml import OOXMLFile

    c.error = "import_encrypted"
    items, lay, sh = std(c, 8)
    fill(c, sh, lay, items)
    c.gold = []
    path = c.xlsx([sh])
    with path.open("rb") as src:
        office = OOXMLFile(src)
        out = io.BytesIO()
        office.encrypt("lahim-test-password", out)
    path.write_bytes(out.getvalue())
    c.gen.entries[-1]["size"] = path.stat().st_size
    c.gen.entries[-1]["note"] = "encrypted with the password 'lahim-test-password'"


@scenario("F-07", "zip-bomb", "Small file that expands to a huge size")
def f07(c: Case) -> None:
    c.error = ["import_unsafe", "import_file_too_large"]
    items, lay, sh = std(c, 6)
    fill(c, sh, lay, items)
    c.gold = []

    def edit(name: str | None, data: bytes | None) -> Any:
        if name is None:
            return None
        if name == "xl/worksheets/sheet1.xml":
            filler = b"<!--" + b"A" * (60 * 1024 * 1024) + b"-->"
            return data.replace(b"</worksheet>", filler + b"</worksheet>")
        return data

    path = c.xlsx([sh], post=lambda p: lib.rewrite_zip(p, edit))
    c.gen.entries[-1]["size"] = path.stat().st_size
    c.gen.entries[-1]["note"] = "about 60 MB of comment inside sheet1.xml, compressed to a few dozen KB"


@scenario("F-08", "xml-entities", "XML with an external entity, and with nested entities")
def f08(c: Case) -> None:
    c.error = "import_unsafe"
    items, lay, sh = std(c, 6)
    fill(c, sh, lay, items)
    c.gold = []

    def xxe(name: str | None, data: bytes | None) -> Any:
        if name is None:
            return None
        if name == "xl/worksheets/sheet1.xml":
            text = data.decode("utf-8")
            decl_end = text.index("?>") + 2 if text.startswith("<?xml") else 0
            doctype = '<!DOCTYPE worksheet [<!ENTITY xxe SYSTEM "file:///lahim-xxe-test-does-not-exist">]>'
            text = text[:decl_end] + doctype + text[decl_end:]
            text = text.replace("<t>", "<t>&xxe;", 1)
            return text.encode("utf-8")
        return data

    c.xlsx([sh], post=lambda p: lib.rewrite_zip(p, xxe))
    c.gen.entries[-1]["note"] = "sheet1.xml declares an external entity (a path that does not exist) and uses it"

    k = c.variant_case("b", "Nested entity expansion")
    k.error = "import_unsafe"
    i2, l2, s2 = std(k, 6)
    fill(k, s2, l2, i2)
    k.gold = []

    def laughs(name: str | None, data: bytes | None) -> Any:
        if name is None:
            return None
        if name == "xl/worksheets/sheet1.xml":
            text = data.decode("utf-8")
            decl_end = text.index("?>") + 2 if text.startswith("<?xml") else 0
            ents = '<!ENTITY a0 "LAHIM">' + "".join(f'<!ENTITY a{i} "&a{i-1};&a{i-1};&a{i-1};&a{i-1};&a{i-1};&a{i-1};&a{i-1};&a{i-1};&a{i-1};&a{i-1};">' for i in range(1, 6))
            text = text[:decl_end] + f"<!DOCTYPE worksheet [{ents}]>" + text[decl_end:]
            text = text.replace("<t>", "<t>&a5;", 1)
            return text.encode("utf-8")
        return data

    k.xlsx([s2], post=lambda p: lib.rewrite_zip(p, laughs))
    k.gen.entries[-1]["note"] = "five levels of nested entities (about 100,000 copies of one word if expanded)"


@scenario("F-09", "macro-workbook", "xlsm with a macro part")
def f09(c: Case) -> None:
    c.warn("macro_ignored")
    items, lay, sh = std(c, 10)
    fill(c, sh, lay, items)
    c.xlsx([sh], macro=True, ext="xlsm")
    c.gen.entries[-1]["note"] = "contains xl/vbaProject.bin (a dummy, not real VBA); data must be read, macro never run"


@scenario("F-10", "external-link", "Workbook with an external link")
def f10(c: Case) -> None:
    c.warn("external_links_ignored")
    items, lay, sh = std(c, 10)
    fill(c, sh, lay, items)
    c.xlsx([sh], post=lib.add_external_link)
    c.gen.entries[-1]["note"] = "externalLink part pointing at file:///lahim-test-other-workbook.xlsx; must never be followed"


@scenario("F-11", "not-a-spreadsheet", "A PDF and an executable named .xlsx")
def f11(c: Case) -> None:
    c.error = "import_unsupported_type"
    c.raw(b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog >>\nendobj\n" + b"%" * 200 + b"\n%%EOF\n", "xlsx", "pdf")
    k = c.variant_case("b", "Executable header")
    k.error = "import_unsupported_type"
    k.raw(b"MZ" + bytes(k.rng.getrandbits(8) for _ in range(600)), "xlsx", "exe")


@scenario("F-12", "limits", "More than 20 sheets, more than 5,000 rows, more than 60 columns")
def f12(c: Case) -> None:
    sheets = []
    items, lay, bom = std(c, 6)
    fill(c, bom, lay, items)
    sheets.append(bom)
    for i in range(24):
        s = Sheet(f"{c.t('Sheet', 'برگه')} {i + 2}")
        s.add([c.t("empty", "خالی")])
        sheets.append(s)
    c.warn("sheets_truncated")
    c.xlsx(sheets)
    c.gen.entries[-1]["note"] = "25 sheets: only the first 20 are listed"

    k = c.variant_case("b", "5,200 rows")
    k.error = "import_too_many_rows"
    i2, l2, s2 = std(k, 8, ["row", "mpn", "qty"], passive_share=0)
    s2.rows += [[n, f"PART{n:05d}", 1] for n in range(9, 5200)]
    k.gold = []
    k.xlsx([s2])

    k3 = c.variant_case("c", "70 columns")
    k3.error = "import_too_many_rows"
    s3 = Sheet(k3.sheet_default_name())
    k3.header_row = s3.add([f"col{i}" for i in range(70)])
    for r in range(10):
        s3.add([f"x{r}-{i}" for i in range(70)])
    k3.columns = {}
    k3.sheet_name = s3.name
    k3.xlsx([s3])
    k3.gen.entries[-1]["note"] = "wider than the 60-column cap"


@scenario("F-13", "csv-encodings", "CSV in UTF-8 BOM, UTF-16, windows-1256 and ISO-8859-6")
def f13(c: Case) -> None:
    for tag, enc in (("a", "utf-8-sig"), ("b", "utf-16"), ("c", "cp1256"), ("d", "iso-8859-6")):
        if enc == "iso-8859-6" and c.lang == "fa":
            continue  # ISO-8859-6 has no Persian letters (پ چ ژ گ), so a Persian file cannot exist in it
        k = c.variant_case(tag, f"CSV, {enc}")
        items, lay, sh = std(k, 10)
        fill(k, sh, lay, items)
        if enc in ("cp1256", "iso-8859-6"):
            k.note = "Persian digits are written as ASCII digits and Persian yeh as Arabic yeh: these code pages have no Persian digits or U+06CC"
        k.csv(sh, encoding=enc)


@scenario("F-14", "csv-delimiters", "CSV with semicolon, tab and pipe, and a quoted multi-line cell")
def f14(c: Case) -> None:
    for tag, delim in (("a", ";"), ("b", "\t"), ("c", "|")):
        k = c.variant_case(tag, f"CSV delimiter {delim!r}")
        items, lay, sh = std(k, 10)
        fill(k, sh, lay, items)
        k.csv(sh, delimiter=delim, ext="csv" if delim != "\t" else "tsv")
    k = c.variant_case("d", "Quoted multi-line cell")
    items, lay, sh = std(k, 6, ["row", "mpn", "description", "qty"], passive_share=0)
    for it in items:
        k.line(sh, lay, it, overrides={"description": it.desc(k.lang) + "\n" + k.t("second line of the note", "خط دوم توضیح")})
    k.csv(sh)


@scenario("F-15", "csv-unquoted-commas", "Unquoted commas inside the description column")
def f15(c: Case) -> None:
    items, lay, sh = std(c, 8, ["qty", "mpn", "description"], passive_share=0, shuffle=False, headers={"qty": "qty", "mpn": "part", "description": "description"})
    for it in items:
        c.line(sh, lay, it, overrides={"description": it.desc(c.lang) + c.t(", 5 V, 1 A", "، ۵ ولت، ۱ آمپر").replace("،", ",")})
    # the writer must not quote: build the file by hand
    path = c._path("csv")
    text = "\r\n".join(",".join(str(v) for v in row) for row in sh.rows) + "\r\n"
    path.write_bytes(text.encode("utf-8"))
    c._register(path, "csv", None, {"encoding": "utf-8", "delimiter": ","})


# =============================================================================================== S: sheets
@scenario("S-02", "multi-sheet", "Cover, revision history and notes around the BOM sheet")
def s02(c: Case) -> None:
    items, lay, bom = std(c, 12)
    fill(c, bom, lay, items)
    cover = Sheet(c.t("Cover", "جلد"))
    cover.add([c.t("Bill of materials", "فهرست قطعات")])
    cover.add([c.t("Project: 12V power supply", "پروژه: منبع تغذیه ۱۲ ولت")])
    rev = Sheet(c.t("Revision history", "تاریخچه تغییرات"))
    rev.add([c.t("Revision", "نسخه"), c.t("Date", "تاریخ"), c.t("Change", "تغییر")])
    rev.add(["A", "2026-01-10", c.t("First release", "انتشار اول")])
    rev.add(["B", "2026-02-02", c.t("Replaced U2", "تعویض U2")])
    notes = Sheet(c.t("Notes", "یادداشت‌ها"))
    notes.add([c.t("Order extra 10% of passives.", "۱۰ درصد قطعات پسیو اضافه سفارش داده شود.")])
    sheets = [cover, rev, bom, notes] if c.rng.random() < 0.5 else [bom, cover, rev, notes]
    c.xlsx(sheets)


@scenario("S-03", "hidden-sheets", "Visible BOM plus a hidden and a very hidden sheet")
def s03(c: Case) -> None:
    c.warn("hidden_sheets")
    items, lay, bom = std(c, 10)
    fill(c, bom, lay, items)
    decoy = Sheet(c.t("BOM old", "فهرست قدیمی"), state="hidden")
    decoy.add(["OLD1234", 99])
    calc = Sheet("Calc", state="veryHidden")
    calc.add(["=1+1"])
    c.xlsx([bom, decoy, calc])


@scenario("S-04", "two-bom-sheets", "One BOM sheet per board")
def s04(c: Case) -> None:
    items, lay, a = std(c, 10, name=c.t("Board A", "برد الف"))
    fill(c, a, lay, items)
    k_header, k_cols = c.header_row, c.columns
    other = Sheet(c.t("Board B", "برد ب"))
    items_b = c.items(8)
    other.add(lay.headers)
    for i, it in enumerate(items_b, 1):
        other.add([lib.render(it, role, c.lang, i, c.rng) if not (role == "value" and it.kind == "ic") else "" for role in lay.roles])
    c.note = "v1 reads the first BOM sheet only; 'combine all sheets' is phase 2"
    c.xlsx([a, other])


@scenario("S-05", "chart-and-empty-sheets", "A chart sheet and an empty sheet next to the BOM")
def s05(c: Case) -> None:
    items, lay, bom = std(c, 10)
    fill(c, bom, lay, items)
    empty = Sheet(c.t("Empty", "خالی"))
    chart = Sheet(c.t("Chart", "نمودار"), kind="chart")
    c.xlsx([empty, bom, chart])


@scenario("S-06", "rtl-sheet", "Sheet with the right-to-left view switched on")
def s06(c: Case) -> None:
    items, lay, sh = std(c, 12)
    sh.rtl = True
    fill(c, sh, lay, items)
    c.xlsx([sh])


# =============================================================================================== H: headers
@scenario("H-01", "header-row-1", "Header in row 1, columns in random order")
def h01(c: Case) -> None:
    items, lay, sh = std(c, 12, STD)
    fill(c, sh, lay, items)
    c.xlsx([sh])


@scenario("H-02", "title-rows", "Title rows (with a merged title) above the header")
def h02(c: Case) -> None:
    for tag, n in (("", c.rng.randint(2, 4)), ("b", c.rng.randint(8, 25))):
        k = c if not tag else c.variant_case(tag, "Many rows above the header")
        items, lay, sh = std(k, 12, title_rows=n)
        fill(k, sh, lay, items)
        k.xlsx([sh])
    k = c.variant_case("x", "Title rows, legacy xls")
    items, lay, sh = std(k, 8, title_rows=3)
    fill(k, sh, lay, items)
    k.xls([sh])


@scenario("H-03", "no-header", "Data only, no header row")
def h03(c: Case) -> None:
    items, lay, sh = std(c, 12, ["row", "mpn", "qty"], passive_share=0, header=False, shuffle=False)
    c.header_row = None
    fill(c, sh, lay, items)
    c.xlsx([sh])


@scenario("H-04", "two-row-header", "A group row above the header row")
def h04(c: Case) -> None:
    items = c.items(10, 0)
    lay = c.layout(["row", "mpn", "description", "qty"], shuffle=False)
    sh = Sheet(c.sheet_default_name())
    sh.add([c.t("Component", "قطعه"), "", "", c.t("Order", "سفارش")])
    sh.merges.append("B1:C1")
    c.header_row = sh.add(lay.headers)
    c.sheet_name, c.columns = sh.name, lay.columns()
    fill(c, sh, lay, items)
    c.xlsx([sh])


@scenario("H-05", "merged-header", "One header cell merged across two columns")
def h05(c: Case) -> None:
    items = c.items(10, 0)
    lay = c.layout(["row", "mpn", "description", "qty"], shuffle=False, headers={"mpn": c.t("Part / Description", "قطعه / توضیحات"), "description": ""})
    sh = Sheet(c.sheet_default_name())
    c.header_row = sh.add(lay.headers)
    sh.merges.append("B1:C1")
    c.sheet_name = sh.name
    c.columns = {"row": 0, "mpn": 1, "qty": 3}
    fill(c, sh, lay, items)
    c.xlsx([sh])


@scenario("H-06", "messy-headers", "Headers with line breaks, spaces, underscores, case, Arabic letters, ZWNJ")
def h06(c: Case) -> None:
    for tag in ("", "b", "c"):
        k = c if not tag else c.variant_case(tag, "Another random noise draw")
        items, lay, sh = std(k, 10, CORE, noisy=True, passive_share=0)
        fill(k, sh, lay, items)
        k.xlsx([sh])


@scenario("H-07", "alias-variants", "Different header names for the same roles")
def h07(c: Case) -> None:
    for tag in ("a", "b", "c", "d"):
        k = c.variant_case(tag, "A different alias draw")
        items, lay, sh = std(k, 10, STD)
        fill(k, sh, lay, items)
        k.xlsx([sh])


@scenario("H-08", "two-part-columns", "Manufacturer part number next to a supplier part number")
def h08(c: Case) -> None:
    items, lay, sh = std(c, 10, ["row", "mpn", "supplier", "description", "qty"], passive_share=0, shuffle=False,
                         headers={"mpn": c.t("Manufacturer Part Number", "شماره قطعه سازنده"), "supplier": c.t("Supplier Part #", "کد تامین‌کننده")})
    fill(c, sh, lay, items)
    c.xlsx([sh])


@scenario("H-09", "row-number-column", "A counter column that must not be read as the quantity")
def h09(c: Case) -> None:
    items, lay, sh = std(c, 14, ["row", "mpn", "qty"], passive_share=0, shuffle=False)
    for it in items:
        it.qty = c.rng.randint(1, 4)
    fill(c, sh, lay, items)
    c.xlsx([sh])


@scenario("H-10", "extra-columns", "Price, link, stock and status columns that must be ignored")
def h10(c: Case) -> None:
    items, lay, sh = std(c, 12, STD + ["price", "url", "note", "supplier"])
    fill(c, sh, lay, items)
    c.xlsx([sh])


# =============================================================================================== R: rows
@scenario("R-01", "blank-rows", "Blank rows between lines")
def r01(c: Case) -> None:
    items, lay, sh = std(c, 12)
    for it in items:
        if c.rng.random() < 0.3 or it is items[3]:
            sh.add([])
            c.skip("blank")
        c.line(sh, lay, it)
    c.xlsx([sh])


@scenario("R-02", "section-rows", "Section rows such as 'Resistors' between groups")
def r02(c: Case) -> None:
    items, lay, sh = std(c, 12, passive_share=0.5)
    groups = [
        (c.t("Resistors", "مقاومت‌ها"), [i for i in items if i.type_en == "resistor"]),
        (c.t("Capacitors", "خازن‌ها"), [i for i in items if i.type_en == "capacitor"]),
        (c.t("ICs and modules", "آی‌سی‌ها و ماژول‌ها"), [i for i in items if i.kind == "ic"]),
    ]
    for label, members in groups:
        if not members:
            continue
        sh.add([label])
        c.skip("group_label")
        for it in members:
            c.line(sh, lay, it, note=label)
    c.xlsx([sh])


@scenario("R-03", "subtotal-rows", "Subtotal and total rows")
def r03(c: Case) -> None:
    items, lay, sh = std(c, 12)
    total = 0
    for i, it in enumerate(items, 1):
        c.line(sh, lay, it)
        total += it.qty
        if i % 5 == 0:
            row = [""] * len(lay.roles)
            row[lay.col("description")] = c.t("Subtotal", "جمع جزء")
            row[lay.col("qty")] = total
            sh.add(row)
            c.skip("subtotal")
    row = [""] * len(lay.roles)
    row[lay.col("description")] = c.t("Total", "جمع کل")
    row[lay.col("qty")] = total
    sh.add(row)
    c.skip("subtotal")
    c.xlsx([sh])


@scenario("R-04", "trailing-notes", "Notes, signature and date below the data")
def r04(c: Case) -> None:
    items, lay, sh = std(c, 10)
    fill(c, sh, lay, items)
    sh.add([])
    for text in (c.t("Prepared by: A. Workshop", "تهیه‌کننده: کارگاه نمونه"), c.t("Signature: ______", "امضا: ______"), c.t("Approved: ______", "تایید: ______")):
        sh.add([text])
        c.skip("other")
    c.xlsx([sh])


@scenario("R-05", "hidden-rows", "Hidden rows between visible ones")
def r05(c: Case) -> None:
    c.warn("hidden_rows_skipped")
    items, lay, sh = std(c, 14)
    for n, it in enumerate(items):
        hide = c.rng.random() < 0.25 or n == 2
        r = c.line(sh, lay, it, gold=not hide)
        if hide:
            sh.hidden_rows.add(r)
            c.skip("hidden")
    c.xlsx([sh])
    k = c.variant_case("x", "Hidden rows, legacy xls")
    i2, l2, s2 = std(k, 10)
    for it in i2:
        hide = k.rng.random() < 0.3
        r = k.line(s2, l2, it, gold=not hide)
        if hide:
            s2.hidden_rows.add(r)
            k.skip("hidden")
    k.warn("hidden_rows_skipped")
    k.xls([s2])
    k = c.variant_case("o", "Hidden rows, ods")
    i2, l2, s2 = std(k, 10)
    for it in i2:
        hide = k.rng.random() < 0.3
        r = k.line(s2, l2, it, gold=not hide)
        if hide:
            s2.hidden_rows.add(r)
            k.skip("hidden")
    k.warn("hidden_rows_skipped")
    k.ods([s2])


@scenario("R-06", "filtered-rows", "An active filter that hides rows")
def r06(c: Case) -> None:
    c.warn("hidden_rows_skipped")
    items, lay, sh = std(c, 14, STD + ["note"])
    for n, it in enumerate(items):
        hide = (it.kind == "passive" and c.rng.random() < 0.6) or n == 3
        r = c.line(sh, lay, it, gold=not hide)
        if hide:
            sh.hidden_rows.add(r)
            c.skip("hidden")
    sh.autofilter = f"A{c.header_row}:{_col(len(lay.roles))}{len(sh.rows)}"
    c.xlsx([sh])


@scenario("R-07", "do-not-populate", "Rows marked do-not-populate (a column and a word in the description)")
def r07(c: Case) -> None:
    c.warn("dnp_skipped")
    items, lay, sh = std(c, 14, STD + ["dnp"])
    yes = c.t("DNP", "نصب نشود")
    for n, it in enumerate(items):
        dnp = c.rng.random() < 0.25 or n == 2
        c.line(sh, lay, it, gold=not dnp, overrides={"dnp": yes if dnp else ""})
        if dnp:
            c.skip("dnp")
    extra = c.items(3, 1.0)[0]
    extra.value, extra.package = "3.3k", "0603"
    c.line(sh, lay, extra, gold=False, overrides={"description": c.t("Resistor 3.3k (DNP)", "مقاومت 3.3k (نصب نشود)")})
    c.skip("dnp")
    c.xlsx([sh])


@scenario("R-08", "optional-parts", "Optional and alternate parts")
def r08(c: Case) -> None:
    items, lay, sh = std(c, 10, STD + ["note"])
    word = c.t("optional", "اختیاری")
    for n, it in enumerate(items):
        opt = c.rng.random() < 0.3 or n == 1
        c.line(sh, lay, it, flags=["optional"] if opt else [], overrides={"note": word} if opt else None)
    c.xlsx([sh])


@scenario("R-09", "duplicate-rows", "The same part on several rows")
def r09(c: Case) -> None:
    items, lay, sh = std(c, 8, STD)
    for it in items:
        parts = c.rng.randint(1, 3)
        if parts == 1 or it.qty < 2:
            c.line(sh, lay, it)
            continue
        cuts = sorted(c.rng.sample(range(1, it.qty), parts - 1)) if it.qty > parts else [1]
        pieces = [b - a for a, b in zip([0] + cuts, cuts + [it.qty])]
        first = None
        for p in pieces:
            clone = Item(**{**it.__dict__, "qty": p})
            r = c.line(sh, lay, clone, gold=False)
            first = first or r
        c.gold.append({"source_row": first, "qty": it.qty, "query": lib.query_of(it, c.lang), "flags": ["merged_rows"] if len(pieces) > 1 else [],
                       "excluded": False, "evidence": lib.evidence_of(it), "note": ""})
    c.xlsx([sh])


@scenario("R-10", "near-duplicates", "Same part in different case and with a space: only identical keys merge")
def r10(c: Case) -> None:
    items, lay, sh = std(c, 4, CORE, passive_share=0, shuffle=False)
    base = items[0]
    base.mpn, base.qty = "NE555P", 2
    for n, other in enumerate(items[1:]):
        if other.mpn.upper().startswith("NE555"):
            other.mpn = f"XY{100 + n}"  # keep the random draw from colliding with the part this scenario repeats on purpose
    r1 = c.line(sh, lay, base, gold=False)
    same = Item(**{**base.__dict__, "mpn": "ne555p", "qty": 1})
    c.line(sh, lay, same, gold=False)
    c.gold.append({"source_row": r1, "qty": 3, "query": "NE555P", "flags": ["merged_rows"], "excluded": False, "evidence": ["NE555P"], "note": ""})
    spaced = Item(**{**base.__dict__, "mpn": "NE555 P", "qty": 1})
    c.line(sh, lay, spaced, evidence=["NE555 P"])
    for it in items[1:]:
        c.line(sh, lay, it)
    c.xlsx([sh])


@scenario("R-11", "multi-part-cell", "Two part numbers in one cell")
def r11(c: Case) -> None:
    items, lay, sh = std(c, 6, CORE, passive_share=0, shuffle=False)
    items[0].mpn = "LM358 / LM393"
    items[1].mpn = "NE555P; NE556N"
    for it in items:
        multi = "/" in it.mpn or ";" in it.mpn
        c.line(sh, lay, it, flags=["multi_part_cell"] if multi else [], evidence=[it.mpn])
    c.xlsx([sh])


@scenario("R-12", "long-cell", "A cell longer than 500 characters")
def r12(c: Case) -> None:
    items, lay, sh = std(c, 5, ["row", "description", "qty"], passive_share=0, shuffle=False)
    long = (c.t("General purpose part, see the attached datasheet. ", "قطعه عمومی، دیتاشیت پیوست را ببینید. ") * 14).strip()
    for i, it in enumerate(items):
        if i == 2:
            c.line(sh, lay, it, overrides={"description": long}, query=long[:500], flags=["cell_truncated"], evidence=[long[:20]])
        else:
            c.line(sh, lay, it, query=it.desc(c.lang), evidence=[it.desc(c.lang)])
    c.xlsx([sh])


@scenario("R-13", "error-cells", "A cell that shows #N/A")
def r13(c: Case) -> None:
    items, lay, sh = std(c, 10)
    for i, it in enumerate(items):
        if i in (3, 7):
            c.line(sh, lay, it, qty=None, flags=["cell_error"], excluded=True, overrides={"qty": Err("#N/A")})
        else:
            c.line(sh, lay, it)
    c.xlsx([sh])


# =============================================================================================== Q: quantities
@scenario("Q-01", "numeric-qty", "Quantities as integers and as 2.0")
def q01(c: Case) -> None:
    for tag, mode in (("a", "int"), ("b", "float")):
        k = c.variant_case(tag, f"Quantity as {mode}")
        items, lay, sh = std(k, 10)
        fill(k, sh, lay, items, qty_mode=mode)
        k.xlsx([sh])


@scenario("Q-02", "text-qty", "Quantities written as text: 2x, x2, 2 pcs, ۲ عدد, Persian digits")
def q02(c: Case) -> None:
    for tag in ("a", "b", "c"):
        k = c.variant_case(tag, "Another random text form per row")
        items, lay, sh = std(k, 12)
        fill(k, sh, lay, items, qty_mode="mixed")
        k.xlsx([sh])
    k = c.variant_case("x", "Text quantities, legacy xls")
    items, lay, sh = std(k, 8)
    fill(k, sh, lay, items, qty_mode="mixed")
    k.xls([sh])
    k = c.variant_case("o", "Text quantities, ods")
    items, lay, sh = std(k, 8)
    fill(k, sh, lay, items, qty_mode="mixed")
    k.ods([sh])


@scenario("Q-03", "thousands-separators", "1,000  ۱٬۰۰۰  1.000")
def q03(c: Case) -> None:
    items, lay, sh = std(c, 6, ["row", "mpn", "qty"], passive_share=0, shuffle=False)
    forms = [("1,000", []), (lib.fa("1٬000").replace("0", "۰"), []), ("1.000", ["qty_ambiguous_separator"]), ("2,500", []), ("12,000", []), ("1000", [])]
    values = [1000, 1000, 1000, 2500, 12000, 1000]
    for it, (text, flags), val in zip(items, forms, values):
        it.qty = val
        c.line(sh, lay, it, flags=flags, overrides={"qty": text})
    c.xlsx([sh])


@scenario("Q-04", "fractional-qty", "Quantities such as 0.5 and 1.5")
def q04(c: Case) -> None:
    items, lay, sh = std(c, 6, ["row", "mpn", "qty"], passive_share=0, shuffle=False)
    for it, (cell, want) in zip(items, [(0.5, 1), (1.5, 2), (2.0, 2), (2.25, 3), (3, 3), (0.1, 1)]):
        flags = ["qty_fractional"] if isinstance(cell, float) and cell != int(cell) else []
        c.line(sh, lay, it, qty=want, flags=flags, overrides={"qty": cell})
    c.xlsx([sh])


@scenario("Q-05", "bad-qty", "Empty, zero, negative and junk quantities")
def q05(c: Case) -> None:
    items, lay, sh = std(c, 8, ["row", "mpn", "qty"], passive_share=0, shuffle=False)
    cases = [("", 1, ["qty_missing"], False, True), (0, None, [], True, False), ("0", None, [], True, False),
             (-3, None, ["qty_invalid"], True, True), ("many", None, ["qty_invalid"], True, True), ("TBD", None, ["qty_invalid"], True, True),
             (4, 4, [], False, True), (2, 2, [], False, True)]
    for it, (cell, qty, flags, excluded, keep) in zip(items, cases):
        if not keep:
            c.line(sh, lay, it, gold=False, overrides={"qty": cell})
            c.skip("zero_qty")
        else:
            c.line(sh, lay, it, qty=qty, flags=flags, excluded=excluded, overrides={"qty": cell})
    c.xlsx([sh])


@scenario("Q-06", "boards-multiplier", "Quantity per board times a number of boards")
def q06(c: Case) -> None:
    c.params = {"boards": 3}
    items, lay, sh = std(c, 10)
    for it in items:
        c.line(sh, lay, it, qty=it.qty * 3)
    c.note = "the importer is called with boards=3; every gold quantity is already multiplied"
    c.xlsx([sh])


@scenario("Q-07", "qty-designator-mismatch", "Quantity differs from the number of designators")
def q07(c: Case) -> None:
    items, lay, sh = std(c, 10, STD + ["designators"], passive_share=0.7)
    for i, it in enumerate(items):
        if i in (2, 5) and len(it.desig) > 1:
            c.line(sh, lay, it, flags=["qty_designator_mismatch"], overrides={"designators": ", ".join(it.desig[:-1])})
        else:
            c.line(sh, lay, it)
    c.xlsx([sh])


@scenario("Q-08", "designators-only", "No quantity column: the quantity is the number of designators")
def q08(c: Case) -> None:
    items, lay, sh = std(c, 10, ["row", "value", "package", "description", "designators"], passive_share=1.0)
    fill(c, sh, lay, items, flags=["qty_from_designators"], use_mpn=False)
    c.xlsx([sh])


@scenario("Q-09", "formula-qty", "Quantity cells that are formulas (with and without a cached value)")
def q09(c: Case) -> None:
    c.warn("formula_not_calculated")
    items, lay, sh = std(c, 8, ["row", "mpn", "qty"], passive_share=0, shuffle=False)
    for i, it in enumerate(items):
        if i in (2, 5):
            c.line(sh, lay, it, qty=None, flags=["qty_formula_not_calculated"], excluded=True, overrides={"qty": f"={it.qty}*1"})
        else:
            c.line(sh, lay, it)
    c.note = "formula cells written by openpyxl carry no cached value (a file never opened in Excel)"
    c.xlsx([sh])
    k = c.variant_case("b", "Formulas with a cached value")
    items, lay, sh = std(k, 8, ["row", "mpn", "qty"], passive_share=0, shuffle=False)
    for i, it in enumerate(items):
        if i in (2, 5):
            r = k.line(sh, lay, it, overrides={"qty": f"={it.qty}*1"})
            sh.cached[(r, lay.col("qty") + 1)] = it.qty
        else:
            k.line(sh, lay, it)
    k.note = "the cached value is patched into the sheet XML as Excel would save it"
    k.xlsx([sh])


@scenario("Q-10", "huge-qty", "A quantity above 100,000")
def q10(c: Case) -> None:
    items, lay, sh = std(c, 8, ["row", "mpn", "qty"], passive_share=0, shuffle=False)
    for i, it in enumerate(items):
        if i == 3:
            it.qty = 250000
            c.line(sh, lay, it, flags=["qty_large"])
        else:
            c.line(sh, lay, it)
    c.xlsx([sh])


# =============================================================================================== P: parts
@scenario("P-01", "mpn-and-manufacturer", "Manufacturer part number with manufacturer")
def p01(c: Case) -> None:
    items, lay, sh = std(c, 12, ["row", "mpn", "manufacturer", "description", "package", "qty"], passive_share=0)
    fill(c, sh, lay, items)
    c.xlsx([sh])


@scenario("P-02", "value-footprint-no-mpn", "Passives described by value, footprint and description only")
def p02(c: Case) -> None:
    items, lay, sh = std(c, 12, ["row", "value", "package", "description", "qty"], passive_share=1.0)
    fill(c, sh, lay, items, use_mpn=False)
    c.xlsx([sh])


@scenario("P-03", "comment-column", "Altium-style headers: Comment, Description, Designator, Footprint, LibRef, Quantity")
def p03(c: Case) -> None:
    items = c.items(12)
    roles = ["value", "description", "designators", "package", "note", "qty"]
    heads = {"value": "Comment", "description": "Description", "designators": "Designator", "package": "Footprint", "note": "LibRef", "qty": "Quantity"}
    lay = c.layout(roles, shuffle=False, headers=heads)
    sh = c.new_sheet(lay)
    for it in items:
        c.line(sh, lay, it, value_ic=True, use_mpn=True)
    c.note = "the part number sits in Comment (the value column) for ICs; passives use value, footprint and description"
    c.xlsx([sh])


@scenario("P-04", "distributor-code-only", "Only a distributor part number (C25804)")
def p04(c: Case) -> None:
    items, lay, sh = std(c, 8, ["row", "supplier", "description", "qty"], passive_share=0, shuffle=False, headers={"supplier": "LCSC Part #"})
    for it in items:
        c.line(sh, lay, it, query=it.desc(c.lang), flags=["supplier_code_only"], evidence=[it.desc(c.lang)])
    c.xlsx([sh])


@scenario("P-05", "damaged-part-cells", "Part numbers Excel turned into dates and numbers")
def p05(c: Case) -> None:
    items, lay, sh = std(c, 6, ["row", "mpn", "qty"], passive_share=0, shuffle=False)
    c.line(sh, lay, items[0], qty=items[0].qty, query="__none__", flags=["part_date_cell"], excluded=True, evidence=[],
           overrides={"mpn": Dt(datetime.date(2026, 3, 4))})
    c.line(sh, lay, items[1], flags=["part_numeric_cell"], excluded=True, query="__none__", evidence=[], overrides={"mpn": Num(100000, "General")})
    c.line(sh, lay, items[2], flags=["part_numeric_cell"], excluded=True, query="__none__", evidence=[], overrides={"mpn": Num(74, "0")})
    for it in items[3:]:
        c.line(sh, lay, it)
    c.xlsx([sh])


@scenario("P-06", "suffixes-kept", "Prefixes and packaging suffixes stay exactly as written")
def p06(c: Case) -> None:
    items, lay, sh = std(c, 6, CORE, passive_share=0, shuffle=False)
    for it, mpn in zip(items, ["ATMEGA328P-PU-TR", "ST-L7805CV", "NE555P/NOPB", "LM358DR2G", "IRF3205PBF", "STM32F103C8T6TR"]):
        it.mpn = mpn
        c.line(sh, lay, it)
    c.xlsx([sh])


@scenario("P-07", "description-only", "Only a free-text description")
def p07(c: Case) -> None:
    items, lay, sh = std(c, 8, ["row", "description", "qty"], passive_share=0, shuffle=False)
    texts = (["10k ohm 1/4 W resistor", "100nF 50V ceramic capacitor", "5 V 3 A buck module", "16x2 LCD with I2C backpack", "NE555 timer IC DIP-8",
              "BC547 NPN transistor", "1N4007 diode", "USB-C connector"] if c.lang == "en" else
             ["مقاومت ده کیلو ۱/۴ وات", "خازن سرامیکی ۱۰۰ نانو ۵۰ ولت", "ماژول کاهنده ۵ ولت ۳ آمپر", "نمایشگر ۱۶×۲ همراه I2C", "آی‌سی تایمر ۵۵۵",
              "ترانزیستور BC547", "دیود 1N4007", "کانکتور USB-C"])
    for it, text in zip(items, texts):
        c.line(sh, lay, it, query=text, evidence=[text], overrides={"description": text})
    c.xlsx([sh])


@scenario("P-08", "digit-variants-in-parts", "Persian and Arabic-Indic digits inside part numbers")
def p08(c: Case) -> None:
    items, lay, sh = std(c, 6, CORE, passive_share=0, shuffle=False)
    pairs = [("ATMEGA۳۲۸P-PU", "ATMEGA328P-PU"), ("LM۷۸۰۵", "LM7805"), ("NE٥٥٥P", "NE555P"), ("IRF۳۲۰۵", "IRF3205"), ("BC۵۴۷", "BC547"), ("LM358", "LM358")]
    for it, (cell, want) in zip(items, pairs):
        it.mpn = want
        c.line(sh, lay, it, query=want, evidence=[want], overrides={"mpn": cell}, flags=["digits_normalized"] if cell != want else [])
    c.xlsx([sh])


@scenario("P-09", "mpn-inside-description", "The part number appears only inside a sentence")
def p09(c: Case) -> None:
    items, lay, sh = std(c, 6, ["row", "description", "qty"], passive_share=0, shuffle=False)
    for it in items:
        text = c.t(f"{it.desc_en} {it.mpn} {it.package} {it.mfr}", f"{it.desc_fa} {it.mpn} {it.package} {it.mfr}")
        c.line(sh, lay, it, query=text, evidence=[it.mpn], overrides={"description": text})
    c.note = "no extraction in v1: the whole text is the query and the person can edit it"
    c.xlsx([sh])


@scenario("P-10", "duplicate-designators", "The same designator on two rows")
def p10(c: Case) -> None:
    items, lay, sh = std(c, 8, STD + ["designators"], passive_share=0.8)
    for i, it in enumerate(items):
        if i in (1, 4) and items[0].desig:
            it.desig = it.desig[:-1] + items[0].desig[:1]
            prefixes = {d[0] for d in it.desig}
            c.line(sh, lay, it, flags=["designator_duplicate"] + (["designator_mixed_prefixes"] if len(prefixes) > 1 else []))
        else:
            c.line(sh, lay, it)
    c.gold[0]["flags"] = ["designator_duplicate"]
    c.xlsx([sh])


# =============================================================================================== D: designators
@scenario("D-01", "designator-separators", "R1, R2 | R1 R2 | R1;R2 | one per line")
def d01(c: Case) -> None:
    items, lay, sh = std(c, 10, ["row", "value", "package", "description", "designators", "qty"], passive_share=1.0)
    seps = [", ", " ", ";", "\n", ",", "; "]
    for it in items:
        c.line(sh, lay, it, use_mpn=False, overrides={"designators": c.rng.choice(seps).join(it.desig)})
    c.xlsx([sh])


@scenario("D-02", "designator-ranges", "R1-R4 and C10~C12 ranges")
def d02(c: Case) -> None:
    items, lay, sh = std(c, 8, ["row", "value", "package", "description", "designators", "qty"], passive_share=1.0)
    for it in items:
        nums = [int(d[1:]) for d in it.desig]
        prefix = it.desig[0][0]
        text = f"{prefix}{nums[0]}{c.rng.choice(['-', '~'])}{prefix}{nums[-1]}" if len(nums) > 2 else ", ".join(it.desig)
        c.line(sh, lay, it, use_mpn=False, overrides={"designators": text})
    c.xlsx([sh])


@scenario("D-03", "mixed-prefixes", "One cell mixing R, C and U designators")
def d03(c: Case) -> None:
    items, lay, sh = std(c, 6, ["row", "value", "package", "description", "designators", "qty"], passive_share=1.0)
    for i, it in enumerate(items):
        if i == 2:
            it.desig = ["R901", "C902", "U903"][: max(2, len(it.desig))] + [f"R{904 + n}" for n in range(max(0, len(it.desig) - 3))]
            it.qty = len(it.desig)
            c.line(sh, lay, it, use_mpn=False, flags=["designator_mixed_prefixes"])
        else:
            c.line(sh, lay, it, use_mpn=False)
    c.xlsx([sh])


@scenario("D-04", "long-designator-list", "More than 200 designators in one cell")
def d04(c: Case) -> None:
    items, lay, sh = std(c, 4, ["row", "value", "package", "description", "designators", "qty"], passive_share=1.0)
    big = items[0]
    big.qty = 210
    big.desig = [f"R{i}" for i in range(1000, 1210)]
    for it in items:
        c.line(sh, lay, it, use_mpn=False)
    c.xlsx([sh])


# =============================================================================================== E: real export shapes
def _eda_items(c: Case, n: int = 12) -> list[Item]:
    return c.items(n, 0.5)


@scenario("E-01", "kicad-default-csv", "KiCad default CSV: Reference, Qty, Value, Footprint, Datasheet, Description")
def e01(c: Case) -> None:
    items = _eda_items(c)
    lay = lib.Layout(["designators", "qty", "value", "package", "note", "description"], ["Reference", "Qty", "Value", "Footprint", "Datasheet", "Description"])
    sh = c.new_sheet(lay, name="kicad")
    for it in items:
        foot = f"Package_DIP:{it.package}" if it.kind == "ic" else f"Resistor_SMD:R_{it.package}" if it.type_en == "resistor" else f"Capacitor_SMD:C_{it.package}"
        c.line(sh, lay, it, value_ic=True, overrides={"package": foot, "note": "~", "description": (it.type_en.capitalize() if c.lang == "en" else it.type_fa) if it.kind == "passive" else it.desc(c.lang)})
    c.gen.fix_footprints(c.gold)
    c.csv(sh)


@scenario("E-02", "kicad-grouped-csv", "Older KiCad grouped export: Item, Qty, Reference(s), Value, LibPart, Footprint, Datasheet")
def e02(c: Case) -> None:
    items = _eda_items(c)
    lay = lib.Layout(["row", "qty", "designators", "value", "note", "package", "url"], ["Item", "Qty", "Reference(s)", "Value", "LibPart", "Footprint", "Datasheet"])
    sh = c.new_sheet(lay, name="bom")
    for it in items:
        c.line(sh, lay, it, value_ic=True, query=lib.query_of(it, "en"), overrides={"note": "Device:" + (it.mpn or it.type_en), "url": ""})
    c.csv(sh)


@scenario("E-03", "altium-xlsx", "Altium-style workbook with title rows")
def e03(c: Case) -> None:
    items = _eda_items(c)
    lay = lib.Layout(["value", "description", "designators", "package", "note", "qty"], ["Comment", "Description", "Designator", "Footprint", "LibRef", "Quantity"])
    sh = c.new_sheet(lay, title_rows=4)
    for it in items:
        c.line(sh, lay, it, value_ic=True)
    c.xlsx([sh])


@scenario("E-04", "jlcpcb-bom", "JLCPCB/EasyEDA: Comment, Designator, Footprint, JLCPCB Part #")
def e04(c: Case) -> None:
    items = _eda_items(c)
    lay = lib.Layout(["value", "designators", "package", "supplier"], ["Comment", "Designator", "Footprint", "JLCPCB Part #"])
    sh = c.new_sheet(lay, name="BOM")
    for it in items:
        c.line(sh, lay, it, value_ic=True, flags=["qty_from_designators"], query=lib.query_of(it, "en"))
    c.xlsx([sh])
    k = c.variant_case("c", "Same as CSV")
    i2 = _eda_items(k)
    l2 = lib.Layout(["value", "designators", "package", "supplier"], ["Comment", "Designator", "Footprint", "JLCPCB Part #"])
    s2 = k.new_sheet(l2, name="BOM")
    for it in i2:
        k.line(s2, l2, it, value_ic=True, flags=["qty_from_designators"], query=lib.query_of(it, "en"))
    k.csv(s2)


@scenario("E-05", "eagle-csv", "Eagle: one part per row, semicolon separated")
def e05(c: Case) -> None:
    items = _eda_items(c, 8)
    lay = lib.Layout(["designators", "value", "note", "package", "description"], ["Part", "Value", "Device", "Package", "Description"])
    sh = c.new_sheet(lay, name="eagle")
    groups: dict[str, list[int]] = {}
    for it in items:
        key = it.mpn or f"{it.value}|{it.package}"
        rows = []
        for d in it.desig:
            one = Item(**{**it.__dict__, "qty": 1, "desig": [d]})
            rows.append(c.line(sh, lay, one, value_ic=True, gold=False, overrides={"note": it.package + "-DEVICE"}))
        groups[key] = rows
        c.gold.append({"source_row": rows[0], "qty": it.qty, "query": lib.query_of(it, c.lang), "flags": ["qty_from_designators"] + (["merged_rows"] if it.qty > 1 else []),
                       "excluded": False, "evidence": lib.evidence_of(it), "note": ""})
    c.csv(sh, delimiter=";")


@scenario("E-06", "digikey-cart", "Distributor cart export (Digi-Key style headers, approximate)")
def e06(c: Case) -> None:
    items = c.items(10, 0)
    lay = lib.Layout(["row", "qty", "supplier", "mpn", "description", "note", "note", "price", "price"],
                     ["Index", "Quantity", "Part Number", "Manufacturer Part Number", "Description", "Customer Reference", "Available", "Unit Price", "Extended Price"])
    sh = c.new_sheet(lay, name="cart")
    for it in items:
        c.line(sh, lay, it, overrides={"supplier": f"{it.mpn}-ND", "note": ""})
    c.columns = {"row": 0, "qty": 1, "supplier": 2, "mpn": 3, "description": 4, "price": 7}
    c.note = "header layout written from memory of the public format; verify against a real export before relying on it"
    c.csv(sh)


@scenario("E-07", "mouser-cart", "Distributor cart export (Mouser style headers, approximate)")
def e07(c: Case) -> None:
    items = c.items(10, 0)
    lay = lib.Layout(["supplier", "mpn", "manufacturer", "description", "qty", "price", "price"],
                     ["Mouser No", "Mfr. No", "Manufacturer", "Description", "Order Qty.", "Price (USD)", "Ext.: (USD)"])
    sh = c.new_sheet(lay, name="cart")
    for it in items:
        c.line(sh, lay, it, overrides={"supplier": f"595-{it.mpn}"})
    c.columns = {"supplier": 0, "mpn": 1, "manufacturer": 2, "description": 3, "qty": 4, "price": 5}
    c.note = "header layout written from memory of the public format; verify against a real export before relying on it"
    c.xlsx([sh])


# =============================================================================================== generator
class Generator:
    def __init__(self, out: Path, seed: int = SEED) -> None:
        self.out, self.seed = out, seed
        self.entries: list[dict[str, Any]] = []
        self.large_cases: list[Case] = []
        out.mkdir(parents=True, exist_ok=True)

    def fix_footprints(self, gold: list[dict[str, Any]]) -> None:
        """KiCad footprints carry a library prefix; the gold query uses the plain package token already."""

    def run(self, only: set[str] | None = None) -> None:
        for sid, slug, title, fn in REGISTRY:
            if only and sid not in only:
                continue
            for lang in ("en", "fa"):
                fn(Case(self, sid, slug, title, lang))

    def write_large(self, directory: Path) -> list[Path]:
        """Files above the size cap, built on demand so the repository stays small."""
        written = []
        for c in self.large_cases:
            rows = max(1, int(6 * 1024 * 1024 / 60))
            sh = Sheet("BOM")
            sh.add(["No.", "MPN", "Qty", "Note"])
            for i in range(rows):
                sh.add([i + 1, f"P{c.rng.getrandbits(48):012x}", 1, "".join(c.rng.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(40))])
            directory.mkdir(parents=True, exist_ok=True)
            path = directory / f"{c.sid}_{c.slug}_{c.lang}.csv"
            lib.write_csv(path, sh.rows)
            written.append(path)
        return written

    def save_manifest(self) -> Path:
        path = self.out.parent / "manifest.json"
        doc = {
            "generator": "tests/bomgen (python -m tests.bomgen)",
            "seed": self.seed,
            "gold_notes": {
                "qty": "integer, or null when the line is flagged for review",
                "query": "the text the importer must send to the matcher (spec section 5.2); null when it cannot be known",
                "flags": "provisional warning codes; the importer may rename them, the tests will follow",
                "excluded": "true when the line is shown in the preview but not sent to the optimizer until fixed",
                "evidence": "tokens that must appear in the source row (proves the gold line matches the file)",
            },
            "files": sorted(self.entries, key=lambda e: (e["id"], e["lang"])),
        }
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        self._write_index(path.parent / "INDEX.md")
        return path

    def _write_index(self, path: Path) -> None:
        by: dict[str, list[dict[str, Any]]] = {}
        for e in self.entries:
            by.setdefault(e["scenario"], []).append(e)
        lines = ["# BOM fixture corpus: index", "", "Generated by `python -m tests.bomgen`. Do not edit by hand.", "",
                 "| Scenario | What it tests | Files (en / fa) | Formats | Expected |", "|---|---|---|---|---|"]
        for sid in sorted(by):
            es = by[sid]
            en = sum(1 for e in es if e["lang"] == "en")
            fa_n = sum(1 for e in es if e["lang"] == "fa")
            fmts = ", ".join(sorted({e["format"] for e in es}))
            errs = sorted({str(e["expect"]["error"]) for e in es if e["expect"]["error"]})
            expected = ("error " + " / ".join(errs)) if errs else f"{sum(len(e['expect']['lines']) for e in es)} lines"
            lines.append(f"| {sid} | {es[0]['title'].replace('|', '/')} | {en} / {fa_n} | {fmts} | {expected} |")
        lines += ["", f"Total: {len(self.entries)} manifest entries, {sum(1 for e in self.entries if e['file'])} files."]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
