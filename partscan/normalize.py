"""Shop-independent cleanup of messy Persian/English component listings.

Everything here is deterministic and cheap. Ambiguous cases keep their raw text next to the
normalized value so a later (LLM) pass can revisit them.
"""

from __future__ import annotations

import html
import re

_FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def clean_text(text: str | None) -> str:
    """Unescape HTML, unify Persian/Arabic letters and digits, collapse whitespace."""
    if not text:
        return ""
    text = html.unescape(text).translate(_FA_DIGITS)
    text = text.replace("ي", "ی").replace("ك", "ک").replace("‌", " ").replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def parse_int(text: str | int | float | None) -> int | None:
    """'12,283,700 ریال' -> 12283700; None when no digits."""
    if text is None:
        return None
    if isinstance(text, (int, float)):
        return int(text)
    digits = re.sub(r"[^\d]", "", clean_text(text))
    return int(digits) if digits else None


def rial_to_toman(rial: int | None) -> int | None:
    return None if rial is None else round(rial / 10)


# --- authenticity -----------------------------------------------------------------------------
# Order matters: the most specific wording wins.
_AUTH_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("refurbished", re.compile(r"refurb|ریفر|بازسازی|استوک|کارکرده|دست ?دوم|\bused\b", re.I)),
    ("copy", re.compile(r"غیر ?اصل|غیراورجینال|not ?original|\bcopy\b|-copy\b|کپی|چینی|معمولی|\bclone\b", re.I)),
    ("genuine", re.compile(r"اصل ایتالیا|ساخت ایتالیا|made in italy|\bgenuine\b|arduino\.cc", re.I)),
    ("original", re.compile(r"اورجینال|اورجینا|ارجینال|\borg?inal\b|\boriginal\b|اصلی|\bاصل\b", re.I)),
]


def authenticity(*texts: str) -> tuple[str, str]:
    """Return (flag, matched wording) from title / slug / badge texts."""
    joined = " | ".join(clean_text(t) for t in texts if t)
    for flag, pattern in _AUTH_PATTERNS:
        match = pattern.search(joined)
        if match:
            return flag, match.group(0)
    return "unknown", ""


# --- pack size --------------------------------------------------------------------------------
_PACK = re.compile(
    r"(?:بسته|پک|pack(?:\s*of)?|بسته‌ی)\s*(\d{1,5})\s*(?:عددی|تایی|عدد|pcs?)?"
    r"|(\d{1,5})\s*(?:عددی|تایی)\b"
    r"|(\d{1,5})\s*pcs\b",
    re.I,
)


# "N تایی" next to these nouns counts positions or elements of one product (a 10-position DIP switch, an
# 8-LED ring, a 12-way breaker panel), not N pieces in a pack; the price is for one piece.
_COUNT_NOUNS = re.compile(
    r"دیپ ?سو[ئی]?یچ|پیانویی|(?:ماژول|module).{0,40}(?:\bled\b|ال ای دی)|(?:\bled\b|ال ای دی).{0,40}(?:حلقه|مربعی|خطی|نواری|ماژول)"
    r"|تابلو|ریسه",
    re.I,
)
_PACK_WORD = re.compile(r"بسته|پک|pack|عمده|رول|bulk", re.I)


# Pack and wholesale wording is a property of the listing, not of the product: giga lists every product once as a pack
# variant ("- بسته 10 عددی", "(تکی)") and once as a wholesale page ("فروش عمده (بسته 10 عددی)"). A title key leaves it out,
# so the pack variants of one product share a page; so does a trailing "کپی"/"copy" (authenticity is read from the offer).
_PACK_WORDS = re.compile(
    r"\s*[-–—]?\s*(?:فروش عمده\s*)?\(?\s*بسته\s*\d*\s*(?:عددی|تایی|عدد)?\s*\)?(?:\s*\(تکی\))?"
    r"|\s*\(تکی\)|\s*فروش عمده|\s*\bpack of \d+\b", re.I)
_TRAILING_COPY = re.compile(r"(?:\s+(?:کپی|copy))+\s*$", re.I)


def title_key_text(title: str, limit: int = 60) -> str:
    """The title as used in a part key when no part number names the product."""
    text = _PACK_WORDS.sub(" ", clean_text(title))
    text = _TRAILING_COPY.sub("", re.sub(r"\s+", " ", text).strip())
    return text[:limit].strip()


_ORIGINALITY_WORDS = re.compile(r"\b(?:copy|original|orginal|org|new|used)\b|کپی|اورجینال|اصل|بازسازی شده|استوک", re.I)


def listing_signature(title: str) -> str:
    """A title reduced to what identifies the product on a shop page: no pack or wholesale wording, no originality words."""
    text = _ORIGINALITY_WORDS.sub(" ", _PACK_WORDS.sub(" ", clean_text(title).lower()))
    return re.sub(r"\s+", " ", re.sub(r"[^\w.+*/%]+", " ", text)).strip()


def counts_positions(text: str) -> bool:
    """True when the title names a product whose "N تایی" is a count of positions or elements (DIP switch, LED ring)."""
    return bool(_COUNT_NOUNS.search(clean_text(text)))


def pack_qty(*texts: str) -> int:
    for text in texts:
        text = clean_text(text)
        bare = None
        for match in _PACK.finditer(text):
            qty = int(next(g for g in match.groups() if g))
            if not 1 < qty <= 10000:
                continue
            if match.group(2):  # the bare "N تایی" form: only a pack when the title does not count positions
                bare = bare or qty
                continue
            return qty
        if bare and (not _COUNT_NOUNS.search(text) or _PACK_WORD.search(text)):
            return bare
    return 1


# --- package ----------------------------------------------------------------------------------
_PACKAGES: list[tuple[str, re.Pattern[str]]] = [
    ("TQFP", re.compile(r"\bTQFP|\bLQFP|\bQFP", re.I)),
    ("QFN", re.compile(r"\bQFN|\bMLF|\bDFN", re.I)),
    ("SOIC", re.compile(r"\bSOIC|\bSOP\b|\bSOP-?\d|\bSO-?8\b|\bSO-?16\b", re.I)),
    ("SOT-23", re.compile(r"\bSOT-?23", re.I)),
    ("TO-220", re.compile(r"\bTO-?220", re.I)),
    ("TO-92", re.compile(r"\bTO-?92", re.I)),
    ("TO-247", re.compile(r"\bTO-?247", re.I)),
    ("TO-252", re.compile(r"\bTO-?252|\bDPAK", re.I)),
    ("TO-126", re.compile(r"\bTO-?126", re.I)),
    ("TO-263", re.compile(r"\bTO-?263|\bD2PAK", re.I)),
    ("SOT-223", re.compile(r"\bSOT-?223", re.I)),
    ("SOT-89", re.compile(r"\bSOT-?89", re.I)),
    ("TO-3P", re.compile(r"\bTO-?3PE?\b", re.I)),
    ("TO-39", re.compile(r"\bTO-?39\b", re.I)),
    ("TO-251", re.compile(r"\bTO-?251|\bIPAK", re.I)),
    # TO-3 metal can ("قابلمه"): a different footprint from TO-220, never the same part. TO-3P is plastic.
    ("TO-3", re.compile(r"\bTO-?3\b|قابلمه", re.I)),
    ("DIP", re.compile(r"\bP?DIP|دیپ", re.I)),
    ("SMD", re.compile(r"\bSMD\b|اس ام دی", re.I)),
]
# Checked before chip packages: "UNO R3 (DIP version)" is a board, not a DIP chip.
_BOARD_PACKAGES: list[tuple[str, re.Pattern[str]]] = [
    ("BOARD", re.compile(
        r"(?:^|\s)برد(?:\s|$)|\bboard\b|devkit|dev ?kit|\bkit\b|arduino (uno|nano|mega|pro|leonardo|due)"
        r"|آردوینو|nodemcu|wemos|raspberry|رزبری",
        re.I,
    )),
    ("MODULE", re.compile(r"ماژول|\bmodule\b", re.I)),
]

# Suffix rules for common part numbers when the title names no package.
_SUFFIX_PACKAGE = [
    (re.compile(r"^ATMEGA\w+-(PU|PI)$"), "DIP"),
    (re.compile(r"^ATMEGA\w+-(AU|AI|AN)$"), "TQFP"),
    (re.compile(r"^ATMEGA\w+-(MU|MI|MN)$"), "QFN"),
    (re.compile(r"^NE555P$|^NE555N$|^LM358P$|^LM358N$"), "DIP"),
    (re.compile(r"^(NE555|LM358)D(R)?$"), "SOIC"),
    (re.compile(r"^L?78\d\dCV$|^LM78\d\d(CT)?$"), "TO-220"),
]


def package(title: str, mpn: str = "") -> str:
    text = clean_text(title)
    for name, pattern in _BOARD_PACKAGES + _PACKAGES:
        if pattern.search(text):
            return name
    for pattern, name in _SUFFIX_PACKAGE:
        if mpn and pattern.match(mpn):
            return name
    return ""


# --- part numbers -----------------------------------------------------------------------------
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9\-.+#]{2,}[A-Za-z0-9]")
# Tokens that look like part numbers but are units, specs or marketing.
_NOT_MPN = re.compile(
    r"^(\d+(\.\d+)?(VAC|VDC|KV|UH|MH|NH|V|A|MA|W|MW|K|M|R|HZ|KHZ|MHZ|GHZ|UF|NF|PF|MM|CM|PIN|PCS|BIT|MB|KB|GB|RPM|DB|OHM|C|MAH)"
    r"(-\d+(\.\d+)?(V|A|W|K|MHZ)?)?"
    r"|USB|TYPE-C|MICRO|MINI|SMD|DIP|PDIP|TQFP|SOIC|SOP|QFN|ORIGINAL|ORGINAL|COPY|CHINA|MODULE|BOARD|ARDUINO"
    r"|WIFI|BLUETOOTH|HIGH|POWER|DC-DC|AC-DC|BUCK|BOOST|CONVERTER|DEVKIT|VERSION|SERIES|CODE|MODEL|NEW|PACK"
    r"|HTTPS?|WWW|HTML|PHP|ASPX|PNG|JPG|PDF|IR|COM"
    r"|P?DIP-?\d+|SOIC-?\d+|SOP-?\d+|SO-?\d+|T?QFP-?\d+|LQFP-?\d+|QFN-?\d+|TO-?\d+\w?|SOT-?\d+\w*|DPAK"
    r"|D2PAK|IPAK|TO-?3PE"
    r"|\d+(\.\d+)?-\d+(\.\d+)?V"
    r"|\d+(\.\d+)?KG\.?CM|\d+P\d+C"
    r"|\d+(?:\.\d+)?[KM]?R|DIP-W-\d+|SOIC-W-\d+|PLCC-?\d+|CDIP-?\d+|\d+K?M?OHM|SMD-SO\d+|DIN\d{3,5}|GX\d{2}|RG-?\d{2,3}|CAT\d[A-Z]?|UL\d{3,5}|\d+AWG|\d+-CONTACT|SMD\d{4}|\d+-TOW"
    r"|\d+(\.\d+)?(G|GR|KG|CC|ML|LM|PPM)|DB(9|15|25|37)|RJ(11|12|45)|AWG-?\d+[A-Z]?|OD\d+MM|NEMA(8|11|14|17|23|34)"
    r"|USB\d(\.\d)?|\d+-(SEGMENT|PIN|LIGHT)"
    r"|\d+/\d+W?|R\d|\d+(\.\d+)?X\d+(\.\d+)?(X\d+(\.\d+)?)?(MM|CM|M)?|\d+(\.\d+)?(INCH|IN)|HC-?49\w*)$",
    re.I,
)


_UNIT_PREFIX = re.compile(r"^\d+(\.\d+)?(MHZ|KHZ|GHZ|V|A|W)-")
_SUFFIX_NOISE = re.compile(r"[-_ ]?(COPY|ORIGINAL|ORGINAL|ORG|CHINA|NEW|USED)$")


def is_spec_token(token: str) -> bool:
    """True for a unit, value, dimension or marketing word that is never a part number ("220VAC", "20X20MM")."""
    return bool(_NOT_MPN.match(token.strip().upper()))


def mpn_candidates(*texts: str) -> list[str]:
    """Part-number-like tokens, best first: must mix letters and digits, not be a unit/spec."""
    seen: dict[str, int] = {}
    for weight, text in enumerate(texts):
        for token in _TOKEN.findall(clean_text(text)):
            token = _SUFFIX_NOISE.sub("", token.upper()).strip("-./")
            token = _UNIT_PREFIX.sub("", token)
            if len(token) < 4 or _NOT_MPN.match(token):
                continue
            if not (re.search(r"[A-Z]", token) and re.search(r"\d", token)):
                continue
            score = len(token) + (3 if "-" in token else 0) - weight * 8
            seen[token] = max(seen.get(token, -99), score)
    return sorted(seen, key=lambda t: -seen[t])


def best_mpn(*texts: str) -> tuple[str, list[str]]:
    candidates = mpn_candidates(*texts)
    return (candidates[0] if candidates else ""), candidates


def unit_price(price_toman: int | None, pack: int) -> int | None:
    if price_toman is None:
        return None
    return round(price_toman / max(pack, 1))
