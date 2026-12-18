"""Facts about an .xlsx that the fast reader (calamine) does not expose: hidden rows and columns, error cells, formulas
with and without a cached value, macro and external-link parts. Streaming, hardened (defusedxml), after the guard.
Phase 0 prototype: scripts/phase0_xlsx_scan.py; report docs/reports/2026-12-18-excel-import-phase0.md.
"""

from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass, field

from defusedxml import ElementTree as SafeET
from defusedxml.common import DefusedXmlException

from .guard import ImportProblem, open_zip

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_REF = re.compile(r"([A-Z]+)(\d+)")


@dataclass
class SheetFacts:
    name: str
    hidden_rows: set[int] = field(default_factory=set)  # 1-based
    error_cells: set[tuple[int, int]] = field(default_factory=set)  # (row, col), 1-based
    formulas_uncached: set[tuple[int, int]] = field(default_factory=set)


@dataclass
class Facts:
    sheets: dict[str, SheetFacts]
    has_macro: bool
    external_links: bool


def _rc(ref: str) -> tuple[int, int]:
    m = _REF.fullmatch(ref)
    col = 0
    for ch in m.group(1):
        col = col * 26 + ord(ch) - 64
    return int(m.group(2)), col


def scan(data: bytes) -> Facts:
    z = open_zip(data)
    names = set(z.namelist())
    try:
        wb = SafeET.fromstring(z.read("xl/workbook.xml"))
        rels = SafeET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    except (DefusedXmlException, KeyError, SafeET.ParseError) as exc:
        raise ImportProblem("import_corrupt", message=str(exc)) from None
    targets = {r.get("Id"): r.get("Target") for r in rels}
    sheets: dict[str, SheetFacts] = {}
    for s in wb.find(f"{NS}sheets"):
        target = targets.get(s.get(f"{RNS}id"), "")
        path = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join("xl", target))
        facts = SheetFacts(s.get("name"))
        sheets[facts.name] = facts
        if path not in names:
            continue
        try:
            with z.open(path) as fh:
                for _, el in SafeET.iterparse(fh, events=("end",)):
                    tag = el.tag
                    if tag == f"{NS}row":
                        if el.get("hidden") in ("1", "true"):
                            facts.hidden_rows.add(int(el.get("r")))
                        el.clear()
                    elif tag == f"{NS}c":
                        ref = el.get("r")
                        if el.get("t") == "e":
                            facts.error_cells.add(_rc(ref))
                        f = el.find(f"{NS}f")
                        if f is not None:
                            v = el.find(f"{NS}v")
                            if v is None or (v.text or "") == "":
                                facts.formulas_uncached.add(_rc(ref))
        except (DefusedXmlException, SafeET.ParseError) as exc:
            raise ImportProblem("import_corrupt", message=str(exc)) from None
    return Facts(sheets, any(n.endswith("vbaProject.bin") for n in names), any(n.startswith("xl/externalLinks/") for n in names))
