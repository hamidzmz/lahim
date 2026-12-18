"""Quantity cells: numbers, and text such as "2x", "x2", "2 pcs", "qty 2", "۲ عدد", "1,000".

One function for the spreadsheet importer (and anything else that reads a quantity out of a cell). It never guesses
silently: every non-trivial reading carries a flag the preview shows.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

_DIGITS = str.maketrans(
    {**{ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")}, **{ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}, ord("٫"): ".", ord("٬"): ",", ord("،"): ","}
)
_COUNT_WORDS = re.compile(r"(?:^|(?<=\d))\s*(?:x|×|\*|pcs?|pieces?|ea|each|units?|qty|quantity|عدد|تایی|تا|ست)\s*(?:(?=\d)|$)|^\s*(?:x|×|qty|quantity)\s*", re.I)
_NUMBER = re.compile(r"^-?\d[\d,]*(?:\.\d+)?$")
_FOOTPRINT_CODES = {"0201", "0402", "0603", "0805", "1206", "1210", "2010", "2512"}
MAX_PLAUSIBLE = 100_000


@dataclass
class Qty:
    kind: str  # "ok" | "missing" | "zero" | "invalid"
    value: int | None = None
    flags: list[str] = field(default_factory=list)


def ascii_digits(text: str) -> str:
    return text.translate(_DIGITS)


def parse_quantity(value: Any) -> Qty:
    if value is None or (isinstance(value, str) and not value.strip()):
        return Qty("missing")
    if isinstance(value, bool):
        return Qty("invalid", None, ["qty_invalid"])
    if isinstance(value, (int, float)):
        return _from_number(float(value))
    text = ascii_digits(str(value)).strip().lower().replace("‌", "").replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text)
    stripped = _COUNT_WORDS.sub("", text).strip()
    stripped = re.sub(r"\s+", "", stripped)
    if not _NUMBER.match(stripped):
        return Qty("invalid", None, ["qty_invalid"])
    flags: list[str] = []
    if "," in stripped:
        head, *tail = stripped.split(",")
        if all(len(t) == 3 or t.split(".")[0].__len__() == 3 for t in tail) and head.lstrip("-").isdigit() and 1 <= len(head.lstrip("-")) <= 3:
            stripped = stripped.replace(",", "")
        else:
            return Qty("invalid", None, ["qty_invalid"])
    elif re.fullmatch(r"\d{1,3}\.\d{3}", stripped):
        stripped = stripped.replace(".", "")
        flags.append("qty_ambiguous_separator")
    result = _from_number(float(stripped))
    result.flags = flags + result.flags
    return result


def _from_number(x: float) -> Qty:
    if math.isnan(x) or math.isinf(x) or x < 0:
        return Qty("invalid", None, ["qty_invalid"])
    if x == 0:
        return Qty("zero")
    flags = []
    if x != int(x):
        flags.append("qty_fractional")
    n = math.ceil(x)
    if n > MAX_PLAUSIBLE:
        flags.append("qty_large")
    return Qty("ok", n, flags)


def looks_like_quantity(value: Any) -> bool:
    """For column detection: a plausible quantity cell (and not a footprint code or a code with leading zeros)."""
    if isinstance(value, str):
        t = ascii_digits(value).strip()
        if t in _FOOTPRINT_CODES or (len(t) > 1 and t.isdigit() and t.startswith("0")):
            return False
    q = parse_quantity(value)
    return q.kind in ("ok", "zero") and (q.value or 0) <= MAX_PLAUSIBLE
