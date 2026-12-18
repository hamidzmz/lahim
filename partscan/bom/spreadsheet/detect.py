"""Find the header row and the role of every column (spec section 5, stages 4 and 5).

Deterministic: alias tables for headers (Persian and English) plus a content check on the cells below. A header that
says "Part" over a column of R1, R2, U3 is a designator column; a column of ascending 1..n is a row counter, never a
quantity. Scores are internal; the preview only shows the chosen role and the alternatives.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from ..quantity import ascii_digits, looks_like_quantity

PRIMARY = ("row", "mpn", "manufacturer", "description", "value", "package", "qty", "designators", "dnp")
REPEATABLE = ("note", "supplier", "price", "url")
ROLES = PRIMARY + REPEATABLE
IDENTIFYING = ("mpn", "value", "description")
NEEDS_HEADER = ("mpn", "value", "package", "description", "manufacturer")

_ALIASES: dict[str, list[str]] = {
    "row": ["no", "item", "line", "index", "ردیف", "شماره"],
    "mpn": ["mpn", "manufacturer part number", "mfr part number", "mfr no", "part number", "part no", "part", "pn", "p n", "model", "partnumber",
            "شماره قطعه", "نام قطعه", "مدل", "کد قطعه", "پارت نامبر", "شماره قطعه سازنده", "قطعه"],
    "manufacturer": ["manufacturer", "mfr", "brand", "maker", "سازنده", "برند", "شرکت"],
    "description": ["description", "desc", "details", "توضیحات", "شرح", "مشخصات",
                    # a bare name column can hold "Resistor" as well as a part number: it never outranks a value or part column
                    "نام", "نام کالا", "کالا", "name", "part name", "item name", "component", "components"],
    "value": ["value", "comment", "val", "ظرفیت", "مشخصه", "مقدار قطعه"],
    "package": ["footprint", "package", "case", "پکیج", "پکیج قطعه", "فوت پرینت"],
    "qty": ["qty", "quantity", "qnty", "count", "pcs", "order qty", "amount", "تعداد", "تعداد کل", "مقدار"],
    "designators": ["reference", "references", "designator", "refdes", "ref", "reference s", "شماره مرجع"],
    "dnp": ["dnp", "dni", "do not populate", "nc", "fitted", "نصب نشود"],
    "note": ["notes", "note", "remark", "remarks", "libref", "libpart", "device", "customer reference", "available", "backorder", "ملاحظات", "یادداشت"],
    "supplier": ["lcsc part", "supplier part", "supplier part number", "jlcpcb part", "mouser no", "mouser part", "digikey part number", "کد تامین کننده"],
    "price": ["unit price", "price", "price usd", "ext usd", "extended price", "cost", "total price", "قیمت", "فی"],
    "url": ["url", "link", "datasheet", "لینک"],
}
_WEAK = {"نام", "name", "no", "item", "line", "index", "part", "model", "count", "case", "ref", "amount", "val", "pn", "شماره", "مقدار", "مدل", "شرکت", "device", "price", "قطعه"}
ALIAS: dict[str, tuple[str, float]] = {}
for _role, _names in _ALIASES.items():
    for _name in _names:
        ALIAS[_name] = (_role, 0.7 if _name in _WEAK else 1.0)


def norm_header(text: Any) -> str:
    s = ascii_digits(str(text if text is not None else "")).strip().lower()
    if s == "#":
        return "no"
    s = s.replace("ي", "ی").replace("ك", "ک").replace("‌", " ").replace("‍", "")
    s = re.sub(r"[_/\\()\[\]:.#*,،;\-~\n\t\xa0]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def header_candidates(text: Any) -> dict[str, float]:
    n = norm_header(text)
    if not n or len(n) > 60:
        return {}
    if n in ALIAS:
        role, strength = ALIAS[n]
        return {role: strength}
    out: dict[str, float] = {}
    tokens = set(n.split())
    for alias, (role, strength) in ALIAS.items():
        if len(alias) < 3:
            continue
        if alias in _WEAK and len(tokens) > 4:
            continue  # a weak word like "part" inside a long sentence says nothing
        a_tokens = alias.split()
        if all(t in tokens for t in a_tokens):
            out[role] = max(out.get(role, 0), 0.5 + 0.1 * (len(a_tokens) - 1))
    return out


def find_header(rows: list[list[Any]], limit: int = 30) -> int | None:
    """1-based row number of the header row, or None when no row looks like one."""
    best, best_n = None, 1
    for i, row in enumerate(rows[:limit]):
        roles: set[str] = set()
        for cell in row:
            for role, strength in header_candidates(cell).items():
                if strength >= 0.7:
                    roles.add(role)
        if len(roles) > best_n and any(r in roles for r in IDENTIFYING + ("qty", "designators")):
            best, best_n = i + 1, len(roles)
    return best


# ------------------------------------------------------------------------------------------------ content scores
_DES = re.compile(r"^[A-Za-z]{1,3}\d+(?:\s*[-~]\s*[A-Za-z]{1,3}\d+)?(?:[\s,;]+[A-Za-z]{1,3}\d+(?:\s*[-~]\s*[A-Za-z]{1,3}\d+)?)*$")
_VALUE = re.compile(r"^\d+(?:\.\d+)?\s?(?:[kKmMuUnNpPrRgG]|meg)?\s?(?:[fFhH]|ohm|Ω|v|a|w)?$")
_VALUE_UNIT = re.compile(r"\d\s?(?:[kKuUnNpPrRgG]|M|meg|[fFhH]\b|ohm|Ω)")
_PACKAGE = re.compile(r"^(?:0201|0402|0603|0805|1206|1210|2010|2512|SOT-?\d+\w*|SOIC-?\d+|TSSOP-?\d+|LQFP-?\d+|QFP-?\d+|QFN-?\d+|TO-?\d+\w*|DIP-?\d+|DO-?\d+\w*|SMD|SMT|Module|ماژول)(?:[-_]\d+)*$", re.I)
_DES_PREFIXES = set("ABCDEFGHJKLMNPQRSTUVWXYZ") | {"IC", "SW", "TP", "LD", "RN", "RV", "VR", "FB", "ZD", "CN", "JP", "BT", "BZ", "LS", "DS", "CR", "FL", "TH", "TR", "TX", "RL", "LED", "RLY", "CON", "NTC", "PTC"}
_DES_ONE = re.compile(r"^([A-Za-z]{1,3})(\d{1,3})$")


def is_designator_cell(text: str) -> bool:
    """R1, C12, "R1, R2", "R1-R4": a designator list. A lone token must carry a known prefix (so BC547, LM358 and DHT22 are parts)."""
    t = ascii_digits(text).strip()
    if not _DES.match(t):
        return False
    tokens = [x for x in re.split(r"[\s,;]+", re.sub(r"\s*([-~])\s*", r"", t)) if x]
    if len(tokens) == 1 and "-" not in tokens[0] and "~" not in tokens[0]:
        m = _DES_ONE.match(tokens[0])
        return bool(m) and m.group(1).upper() in _DES_PREFIXES
    return True
_PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9\-./+]{2,39}$")


def cell_text(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v == int(v):
        return str(int(v))
    return str(v).strip()


def _ascending(values: list[Any]) -> bool:
    nums = []
    for v in values:
        t = ascii_digits(cell_text(v))
        if not t.isdigit():
            return False
        nums.append(int(t))
    if len(nums) < 3:
        return False
    steps = sum(1 for a, b in zip(nums, nums[1:]) if b == a + 1)
    return steps / (len(nums) - 1) >= 0.8 and nums[0] in (0, 1)


def content_scores(values: list[Any]) -> dict[str, float]:
    vals = [v for v in values if cell_text(v)]
    if not vals:
        return {}
    n = len(vals)
    texts = [cell_text(v) for v in vals]

    def ratio(pred) -> float:
        return sum(1 for t, v in zip(texts, vals) if pred(t, v)) / n

    scores: dict[str, float] = {}
    asc = _ascending(vals)
    if asc:
        scores["row"], scores["qty"] = 1.0, -0.6
    else:
        r = ratio(lambda t, v: looks_like_quantity(v))
        scores["qty"] = 1.0 if r >= 0.9 else (0.5 * r if r >= 0.5 else -0.2)
    d = ratio(lambda t, v: is_designator_cell(t) and not isinstance(v, (int, float)))
    scores["designators"] = 1.0 if d >= 0.6 else 0.0
    unit = ratio(lambda t, v: bool(_VALUE.match(ascii_digits(t))) and bool(_VALUE_UNIT.search(ascii_digits(t))))
    plain = ratio(lambda t, v: bool(_VALUE.match(ascii_digits(t))))
    scores["value"] = 1.0 if unit >= 0.4 else (0.4 * plain if plain >= 0.6 else 0.0)
    scores["package"] = 1.0 if ratio(lambda t, v: bool(_PACKAGE.match(t))) >= 0.6 else 0.0
    part = ratio(lambda t, v: bool(_PART.match(t)) and any(c.isalpha() for c in t) and any(c.isdigit() for c in t)
                 and not is_designator_cell(t) and not _PACKAGE.match(t) and not _VALUE.match(ascii_digits(t)) and not isinstance(v, (int, float)))
    scores["mpn"] = part if part >= 0.5 else 0.0
    if d >= 0.6:
        scores["mpn"] = -0.8
    scores["description"] = 0.4 * ratio(lambda t, v: " " in t and any(c.isalpha() for c in t))
    return scores


@dataclass
class Column:
    index: int
    header: str
    role: str
    alternatives: list[str] = field(default_factory=list)
    samples: list[str] = field(default_factory=list)


def classify(rows: list[list[Any]], header_row: int | None, overrides: dict[int, str] | None = None) -> list[Column]:
    start = header_row if header_row else 0
    data = rows[start:start + 400]
    width = max((len(r) for r in rows[: start + 400]), default=0)
    headers = [cell_text(rows[header_row - 1][c]) if header_row and c < len(rows[header_row - 1]) else "" for c in range(width)]
    scored: list[tuple[float, int, str]] = []
    per_col: dict[int, dict[str, float]] = {}
    for c in range(width):
        values = [row[c] for row in data if c < len(row)]
        content = content_scores(values)
        header = header_candidates(headers[c])
        strong = {r for r, s in header.items() if s >= 1.0}
        has_header = bool(headers[c].strip())
        totals: dict[str, float] = {}
        for role in ROLES:
            h = header.get(role, 0.0)
            k = content.get(role, 0.0)
            if strong and role not in header:
                total = 0.0  # the header clearly names another role: content that merely looks like this one does not count
            elif has_header and role in NEEDS_HEADER and not h:
                total = 0.0  # a labelled column becomes a part, value, package or description only when its label says so
            else:
                total = (h + max(k, 0.0) if h >= 1.0 else h + k) if (h or k > 0) else 0.0  # a clear header outweighs content that only looks like a counter
            if role == "mpn" and h and re.search(r"manufacturer|mfr|mpn|سازنده", norm_header(headers[c])):
                total += 0.3  # the maker's part number beats a distributor's own number
            totals[role] = total
            if total >= (0.7 if header_row else 0.8):
                scored.append((total, c, role))
        per_col[c] = totals
    assigned: dict[int, str] = {}
    taken: set[str] = set()
    for total, c, role in sorted(scored, key=lambda t: (-t[0], t[1])):
        if c in assigned:
            continue
        if role in PRIMARY and role in taken:
            continue
        assigned[c] = role
        taken.add(role)
    # "Item" over a column of part numbers is the part column, not a row counter ("Item", "Qty", "Notes" sheets)
    if not any(r in assigned.values() for r in ("mpn", "description", "value")):
        for c in range(width):
            if assigned.get(c) == "row" and content_scores([row[c] for row in data if c < len(row)]).get("mpn", 0.0) >= 0.5 \
                    and "mpn" not in assigned.values():
                assigned[c] = "mpn"
    # "مقدار" is both "quantity" and "value" in Persian: over cells like 10k or 100nF it is the value column
    if "value" not in assigned.values():
        for c in range(width):
            if norm_header(headers[c]) == "مقدار" and assigned.get(c, "ignore") in ("ignore", "qty") and                     content_scores([row[c] for row in data if c < len(row)]).get("value", 0.0) >= 1.0:  # units (k, nF, uF), not a plain number
                assigned[c] = "value"
                break
    # a second column that looks like a part-number column (a distributor's own number) is the supplier code
    for c in range(width):
        if c not in assigned and header_candidates(headers[c]).get("mpn", 0) >= 0.7:
            assigned[c] = "supplier"
    if overrides:
        for c, role in overrides.items():
            if role in ROLES or role == "ignore":
                assigned[c] = role
    columns = []
    for c in range(width):
        totals = per_col[c]
        alts = [r for r, t in sorted(totals.items(), key=lambda kv: -kv[1]) if t >= 0.4 and r != assigned.get(c)][:3]
        samples = [cell_text(row[c]) for row in data if c < len(row) and cell_text(row[c])][:3]
        columns.append(Column(c, headers[c], assigned.get(c, "ignore"), alts, samples))
    return columns
