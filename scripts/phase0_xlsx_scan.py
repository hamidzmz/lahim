"""Phase 0 prototype: the facts about an .xlsx that the fast reader (calamine) does not expose.

Reads the ZIP parts directly with defusedxml, streaming, with a size guard first:
  - guard: entry count, total uncompressed size, compression ratio, DOCTYPE/ENTITY in any XML part
  - per sheet: hidden rows, hidden columns, error cells, formula cells (with and without a cached value), merged ranges
  - workbook: sheet states, macro part, external links

Prototype only. If Phase 0 is accepted the product version lives in partscan/bom/spreadsheet/.
"""

from __future__ import annotations

import io
import posixpath
import re
import zipfile
from dataclasses import dataclass, field
from typing import Any

from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException

MAX_ENTRIES = 2000
MAX_UNCOMPRESSED = 50 * 1024 * 1024
MAX_RATIO = 100
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


class Unsafe(Exception):
    def __init__(self, code: str, detail: str = "") -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


@dataclass
class SheetFacts:
    name: str
    state: str
    path: str
    hidden_rows: list[int] = field(default_factory=list)
    hidden_cols: list[int] = field(default_factory=list)
    error_cells: list[str] = field(default_factory=list)
    formulas_uncached: list[str] = field(default_factory=list)
    formulas_cached: list[str] = field(default_factory=list)
    merges: list[str] = field(default_factory=list)


@dataclass
class WorkbookFacts:
    sheets: list[SheetFacts]
    has_macro: bool
    external_links: bool


def guard(data: bytes) -> zipfile.ZipFile:
    """Cheap checks before any XML is parsed. Raises Unsafe with a stable code."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise Unsafe("import_corrupt", str(exc)) from None
    infos = z.infolist()
    if len(infos) > MAX_ENTRIES:
        raise Unsafe("import_unsafe", f"{len(infos)} entries")
    total = sum(i.file_size for i in infos)
    if total > MAX_UNCOMPRESSED:
        raise Unsafe("import_unsafe", f"{total} bytes uncompressed")
    if total / max(1, len(data)) > MAX_RATIO and total > 5 * 1024 * 1024:
        raise Unsafe("import_unsafe", f"ratio {total / len(data):.0f}")
    for info in infos:
        if info.filename.endswith((".xml", ".rels")) and info.file_size < 2 * 1024 * 1024:
            head = z.read(info.filename)[:4096]
            if b"<!DOCTYPE" in head or b"<!ENTITY" in head:
                raise Unsafe("import_unsafe", f"DOCTYPE in {info.filename}")
    return z


def _col_index(ref: str) -> int:
    letters = re.match(r"[A-Z]+", ref).group()
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def scan(data: bytes) -> WorkbookFacts:
    z = guard(data)
    names = set(z.namelist())
    try:
        wb = SafeET.fromstring(z.read("xl/workbook.xml"))
        rels = SafeET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    except (DefusedXmlException, KeyError) as exc:
        raise Unsafe("import_corrupt", str(exc)) from None
    targets = {r.get("Id"): r.get("Target") for r in rels}
    sheets = []
    for s in wb.find(f"{NS}sheets"):
        target = targets.get(s.get(f"{RNS}id"), "")
        path = posixpath.normpath(posixpath.join("xl", target)) if not target.startswith("/") else target.lstrip("/")
        sheets.append(SheetFacts(s.get("name"), s.get("state", "visible"), path))
    for sheet in sheets:
        if sheet.path not in names:
            continue  # chart sheets and the like
        with z.open(sheet.path) as fh:
            for _, el in SafeET.iterparse(fh, events=("end",)):
                tag = el.tag.removeprefix(NS)
                if tag == "row":
                    if el.get("hidden") in ("1", "true"):
                        sheet.hidden_rows.append(int(el.get("r")))
                    el.clear()
                elif tag == "c":
                    ref = el.get("r")
                    if el.get("t") == "e":
                        sheet.error_cells.append(ref)
                    f = el.find(f"{NS}f")
                    if f is not None:
                        v = el.find(f"{NS}v")
                        (sheet.formulas_cached if v is not None and (v.text or "") != "" else sheet.formulas_uncached).append(ref)
                elif tag == "col" and el.get("hidden") in ("1", "true"):
                    sheet.hidden_cols.extend(range(int(el.get("min")), int(el.get("max")) + 1))
                elif tag == "mergeCell":
                    sheet.merges.append(el.get("ref"))
    return WorkbookFacts(sheets, any(n.endswith("vbaProject.bin") for n in names), any(n.startswith("xl/externalLinks/") for n in names))
