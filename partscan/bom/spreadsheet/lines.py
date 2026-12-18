"""Turn the rows below the header into BOM lines (spec section 5, stages 6 to 9).

Rules in one place: which rows are skipped and why, how a quantity is read, how designators are counted, how the
search text (query) is built, and which flags the preview shows. A line is never changed silently: every inference
carries a flag.
"""

from __future__ import annotations

import datetime
import re
from dataclasses import dataclass, field
from typing import Any

from ..quantity import ascii_digits, parse_quantity
from .detect import Column, _PACKAGE, _VALUE, _VALUE_UNIT, cell_text
from .reader import Sheet

MAX_QUERY = 500
_TOTAL = {"total", "subtotal", "sub total", "grand total", "sum", "جمع", "جمع کل", "جمع جزء", "مجموع"}
_DNP_WORDS = {"dnp", "dni", "x", "yes", "y", "1", "true", "nc", "do not populate", "نصب نشود", "بله", "×"}
_NO_WORDS = {"", "no", "n", "0", "false", "-", "خیر", "نه"}
_DNP_TEXT = re.compile(r"\(\s*(?:dnp|dni|do not populate|نصب نشود)\s*\)", re.I)
_OPTIONAL = re.compile(r"\b(?:optional|alt|alternate)\b|اختیاری", re.I)
_PERSIAN = re.compile(r"[؀-ۿ]")
_PKG_CODE = re.compile(r"(?<!\d)(0201|0402|0603|0805|1206|1210|2010|2512)(?!\d)")
_TYPES = (  # (keyword, english word, persian word)
    (re.compile(r"resistor|مقاومت", re.I), "resistor", "مقاومت"),
    (re.compile(r"capacitor|خازن", re.I), "capacitor", "خازن"),
)
_PREFIX_TYPE = {"R": ("resistor", "مقاومت"), "C": ("capacitor", "خازن")}
_DES_TOKEN = re.compile(r"^([A-Za-z]{1,3})(\d+)$")
_RANGE = re.compile(r"^([A-Za-z]{1,3})(\d+)[-~]([A-Za-z]{1,3})?(\d+)$")
_MULTI = re.compile(r"\s/\s|;|\n|,\s")


@dataclass
class Extraction:
    lines: list[dict[str, Any]] = field(default_factory=list)
    skipped: dict[str, int] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def _count(d: dict[str, int], key: str, n: int = 1) -> None:
    d[key] = d.get(key, 0) + n


def expand_designators(text: str) -> list[str]:
    s = re.sub(r"\s*([-~])\s*", r"\1", ascii_digits(text))
    out: list[str] = []
    for tok in re.split(r"[,;\s]+", s):
        if not tok:
            continue
        m = _RANGE.match(tok)
        if m and (m.group(3) is None or m.group(3).upper() == m.group(1).upper()) and int(m.group(4)) >= int(m.group(2)) and int(m.group(4)) - int(m.group(2)) < 5000:
            out += [f"{m.group(1).upper()}{n}" for n in range(int(m.group(2)), int(m.group(4)) + 1)]
        else:
            out.append(tok.upper())
    return out


def _is_part_like(text: str) -> bool:
    t = ascii_digits(text).strip()
    return not (_VALUE.match(t) and (_VALUE_UNIT.search(t) or t.replace(".", "").isdigit())) and bool(re.search(r"[A-Za-z]", t)) and bool(re.search(r"\d", t))


def _type_word(desc: str, designators: list[str]) -> tuple[str, str] | None:
    for pattern, en, fa in _TYPES:
        m = pattern.search(desc)
        if m:
            return (fa, "fa") if _PERSIAN.search(m.group()) else (en, "en")
    if designators:
        mm = _DES_TOKEN.match(designators[0])
        if mm and mm.group(1).upper() in _PREFIX_TYPE:
            return _PREFIX_TYPE[mm.group(1).upper()][0], "en"
    return None


def _package_token(text: str) -> str:
    m = _PKG_CODE.search(text)
    return m.group(1) if m else text


def extract(sheet: Sheet, rows: list[list[Any]], header_row: int | None, columns: list[Column], *, boards: int = 1,
            include_hidden: bool = False, include_dnp: bool = False) -> Extraction:
    col = {}
    for c in columns:
        col.setdefault(c.role, c.index)
    out = Extraction()
    start = header_row or 0

    def cell(row: list[Any], role: str) -> Any:
        i = col.get(role)
        return row[i] if i is not None and i < len(row) else None

    # "Section2" is a group label when other rows have several cells; only a sheet that is one column throughout reads
    # its lone cells as parts.
    single_column = all(sum(1 for c in r if cell_text(c) != "") <= 1 for r in rows[start:])
    kinds: list[tuple[str, int]] = []  # (kind, index into rows)
    for idx in range(start, len(rows)):
        row, number = rows[idx], idx + 1
        nonempty = [c for c in row if cell_text(c) != ""]
        if not nonempty:
            kinds.append(("blank", idx))
            continue
        if number in sheet.hidden_rows and not include_hidden:
            kinds.append(("hidden", idx))
            continue
        texts = [cell_text(c) for c in nonempty]
        textual = [t for t in texts if not re.fullmatch(r"[\d.,\-]+", ascii_digits(t))]
        if len(nonempty) <= 3 and any(t.strip().lower() in _TOTAL or re.sub(r"\s+", " ", t.strip().lower()) in _TOTAL for t in textual):
            kinds.append(("subtotal", idx))
            continue
        # A lone cell is a group label ("Power"), unless it sits in the part-number column and is itself a part number
        # ("NE555P"): a sheet that is only a column of part numbers has one cell per row.
        lone_part = (single_column and len(nonempty) == 1 and col.get("mpn") is not None and cell_text(cell(row, "mpn")) != ""
                     and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9\-./+()]{2,39}", texts[0]) is not None and _is_part_like(texts[0]))
        if len(nonempty) == 1 and textual and not lone_part:
            kinds.append(("single", idx))
            continue
        has_id = any(cell_text(cell(row, r)) != "" for r in ("mpn", "value", "description")) or isinstance(cell(row, "mpn"), (int, float, datetime.date))
        kinds.append(("data" if has_id else "other", idx))

    last_data = max((i for i, (k, _) in enumerate(kinds) if k == "data"), default=-1)
    group = ""
    designator_rows: dict[str, list[int]] = {}
    for pos, (kind, idx) in enumerate(kinds):
        row, number = rows[idx], idx + 1
        if kind == "blank":
            if pos < last_data:
                _count(out.skipped, "blank")
        elif kind == "hidden":
            _count(out.skipped, "hidden")
        elif kind == "subtotal":
            _count(out.skipped, "subtotal")
        elif kind == "single":
            if pos < last_data:
                _count(out.skipped, "group_label")
                group = cell_text([c for c in row if cell_text(c) != ""][0])
            else:
                _count(out.skipped, "other")
        elif kind == "other":
            _count(out.skipped, "other")
        else:
            line = _line(sheet, row, number, col, group, out, include_dnp, boards)
            if line:
                out.lines.append(line)
                for d in line.pop("_designators", []):
                    designator_rows.setdefault(d, []).append(len(out.lines) - 1)
    for d, owners in designator_rows.items():
        if len(set(owners)) > 1:
            for i in set(owners):
                _flag(out.lines[i], "designator_duplicate")
    out.lines = _merge(out.lines)
    if out.skipped.get("hidden"):
        out.warnings.append("hidden_rows_skipped")
    if out.skipped.get("dnp"):
        out.warnings.append("dnp_skipped")
    return out


def _flag(line: dict[str, Any], flag: str) -> None:
    if flag not in line["flags"]:
        line["flags"].append(flag)


def _line(sheet: Sheet, row: list[Any], number: int, col: dict[str, int], group: str, out: Extraction, include_dnp: bool, boards: int) -> dict[str, Any] | None:
    def raw(role: str) -> Any:
        i = col.get(role)
        return row[i] if i is not None and i < len(row) else None

    def text(role: str) -> str:
        return cell_text(raw(role))

    flags: list[str] = []
    excluded = False
    # ---- do not populate
    dnp_value = text("dnp").strip().lower()
    dnp = bool(dnp_value) and dnp_value not in _NO_WORDS
    if not dnp and any(_DNP_TEXT.search(cell_text(c)) for c in row):
        dnp = True
    if dnp:
        if not include_dnp:
            _count(out.skipped, "dnp")
            return None
        flags.append("dnp")
    # ---- designators
    des_text = text("designators")
    designators = expand_designators(des_text) if des_text else []
    if designators and len({d[: len(_DES_TOKEN.match(d).group(1))] for d in designators if _DES_TOKEN.match(d)}) > 1:
        flags.append("designator_mixed_prefixes")
    # ---- quantity
    qty: int | None
    qcol = col.get("qty")
    qraw = raw("qty")
    err = {(number, i + 1) for i in range(len(row))} & sheet.error_cells
    if qcol is not None and (number, qcol + 1) in sheet.formulas_uncached:
        qty, excluded = None, True
        flags.append("qty_formula_not_calculated")
        if "formula_not_calculated" not in out.warnings:
            out.warnings.append("formula_not_calculated")
    elif qcol is not None and (number, qcol + 1) in sheet.error_cells:
        qty, excluded = None, True
        flags.append("cell_error")
    else:
        parsed = parse_quantity(qraw) if qcol is not None else parse_quantity(None)
        if parsed.kind == "zero":
            _count(out.skipped, "zero_qty")
            return None
        if parsed.kind == "invalid":
            qty, excluded = None, True
            flags += parsed.flags
        elif parsed.kind == "missing":
            if designators:
                qty = len(designators)
                flags.append("qty_from_designators")
            else:
                qty = 1
                flags.append("qty_missing")
        else:
            qty = parsed.value
            flags += parsed.flags
            if designators and qty != len(designators):
                flags.append("qty_designator_mismatch")
    if qcol is None and "qty_from_designators" not in flags and "qty_missing" not in flags and qty is not None and designators:
        pass
    if err and not any(f in flags for f in ("cell_error",)) and any(c != (qcol + 1 if qcol is not None else -1) for _, c in err):
        flags.append("cell_error")
        excluded = True
    # ---- the search text
    mpn_raw = raw("mpn")
    query: str | None
    if isinstance(mpn_raw, (datetime.date, datetime.datetime)):
        query, excluded = None, True
        flags.append("part_date_cell")
    elif isinstance(mpn_raw, (int, float)) and not isinstance(mpn_raw, bool):
        query, excluded = None, True
        flags.append("part_numeric_cell")
    else:
        mpn = re.sub(r"[ \t]+", " ", text("mpn")).strip()
        value, package, desc = re.sub(r"\s+", " ", text("value")), text("package"), re.sub(r"\s+", " ", text("description"))
        if mpn:
            if re.search(r"[۰-۹٠-٩]", mpn) and re.search(r"[A-Za-z]", mpn):
                mpn = ascii_digits(mpn)
                flags.append("digits_normalized")
            if _MULTI.search(mpn):
                flags.append("multi_part_cell")
            query = re.sub(r"\s*\n\s*", " ", mpn)
        elif value:
            if _is_part_like(value):
                query = value
            else:
                kind = _type_word(desc, designators)
                pkg = _package_token(package) if package else ""
                if kind and kind[1] == "fa":
                    query = " ".join(p for p in (kind[0], value, pkg) if p)
                elif kind:
                    query = " ".join(p for p in (value, pkg, kind[0]) if p)
                else:
                    query = " ".join(p for p in (value, pkg) if p)
        elif desc:
            query = desc
        else:
            query = text("package") or None
        if query and len(query) > MAX_QUERY:
            query = query[:MAX_QUERY]
            flags.append("cell_truncated")
        if not mpn and col.get("supplier") is not None and text("supplier") and "mpn" not in col and not value:
            flags.append("supplier_code_only")
    if _OPTIONAL.search(text("note")):
        flags.append("optional")
    if boards > 1 and qty is not None:
        qty *= boards
    return {"qty": qty, "query": query, "note": group[:MAX_QUERY] if isinstance(group, str) else group, "source_row": number, "flags": flags, "excluded": excluded, "_designators": designators}


def _key(line: dict[str, Any]) -> str | None:
    if line["query"] is None or line["excluded"] or line["qty"] is None:
        return None
    return re.sub(r"\s+", " ", line["query"]).casefold()


def _merge(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The same part on several rows becomes one line with the summed quantity (identical text only, ignoring case)."""
    first: dict[str, dict[str, Any]] = {}
    result: list[dict[str, Any]] = []
    for line in lines:
        k = _key(line)
        if k is None or k not in first:
            if k is not None:
                first[k] = line
            result.append(line)
            continue
        target = first[k]
        target["qty"] += line["qty"]
        _flag(target, "merged_rows")
        for f in line["flags"]:
            if f not in ("qty_from_designators",):
                _flag(target, f)
    return result
