"""Turn a pasted BOM into (qty, query) lines.

Accepts CSV with a header (qty/quantity/تعداد + part/name/قطعه [+ description]), or free text, one item
per line, in English or Persian:
    2x 10k resistor        10k resistor x2        NE555 * 3        دو تا مقاومت 10k        ۳ عدد LM7805
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass

from partscan.normalize import clean_text

_FA_NUMBERS = {"یک": 1, "یه": 1, "دو": 2, "سه": 3, "چهار": 4, "پنج": 5, "شش": 6, "شیش": 6, "هفت": 7,
               "هشت": 8, "نه": 9, "ده": 10, "دوازده": 12, "پانزده": 15, "بیست": 20, "سی": 30, "پنجاه": 50, "صد": 100}
_COUNT_WORDS = r"(?:x|×|\*|عدد|تا|تایی|pcs?|pieces?|qty)"


@dataclass
class BomLine:
    qty: int
    query: str
    note: str = ""
    raw: str = ""


def _split_qty(line: str) -> tuple[int, str]:
    text = clean_text(line).strip(" -•\t")
    # leading: "2x item", "2 x item", "3 عدد item", "2 item"
    m = re.match(rf"^(\d{{1,5}})\s*{_COUNT_WORDS}?\s+(.+)$", text, re.I)
    if m:
        return int(m.group(1)), m.group(2)
    # trailing: "item x2", "item * 3", "item (2)", "item 2 عدد"
    m = re.match(rf"^(.+?)\s*(?:{_COUNT_WORDS}\s*(\d{{1,5}})|\((\d{{1,5}})\)|(\d{{1,5}})\s*(?:عدد|تا|pcs?))$", text, re.I)
    if m:
        return int(next(g for g in m.groups()[1:] if g)), m.group(1)
    # Persian number words: "دو تا مقاومت 10k"
    m = re.match(r"^(\S+)\s+(?:تا|عدد)?\s*(.+)$", text)
    if m and m.group(1) in _FA_NUMBERS:
        return _FA_NUMBERS[m.group(1)], m.group(2)
    return 1, text


def parse_bom(text: str) -> list[BomLine]:
    text = text.strip().lstrip("﻿")
    if not text:
        return []
    first = text.splitlines()[0].lower()
    if "," in first and re.search(r"qty|quantity|تعداد", first) and re.search(r"part|name|قطعه|item", first):
        reader = csv.reader(io.StringIO(text))
        header = [h.strip().lower() for h in next(reader)]
        qty_i = next(i for i, h in enumerate(header) if re.search(r"qty|quantity|تعداد", h))
        part_i = next(i for i, h in enumerate(header) if re.search(r"part|name|قطعه|item", h))
        desc_i = next((i for i, h in enumerate(header) if re.search(r"desc|توضیح", h)), None)
        lines = []
        for row in reader:
            if len(row) <= max(qty_i, part_i) or not row[part_i].strip():
                continue
            # Unquoted commas in the last column (a description) split it: glue the rest back together.
            desc = ",".join(row[desc_i:]).strip() if desc_i is not None and desc_i < len(row) else ""
            qty = int(re.sub(r"\D", "", clean_text(row[qty_i])) or 1)
            lines.append(BomLine(qty, row[part_i].strip(), desc, raw=",".join(row)))
        return lines
    out = []
    for raw in text.splitlines():
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        qty, query = _split_qty(raw)
        out.append(BomLine(max(1, qty), query.strip(), raw=raw.strip()))
    return out
