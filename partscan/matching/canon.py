"""Rule-based canonical identity for component offers (see docs/MATCHING.md).

`identify(title, mpn, package, category)` returns an Identity: form, canonical key, display name and
a human-readable reason. Rules cover the common families exactly; everything else falls back to the
cleaned part number, flagged with lower confidence so the LLM pass can revisit it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from partscan.normalize import best_mpn, clean_text, is_spec_token, title_key_text
from partscan.normalize import package as detect_package


@dataclass
class Identity:
    form: str  # chip | module | board | passive | accessory | unknown
    key: str  # canonical key, e.g. "chip:ATMEGA328P:DIP"
    name: str  # display name, e.g. "ATMEGA328P · DIP"
    family: str  # family for search grouping, e.g. "ATMEGA328P"
    package: str
    confidence: float  # 0..1
    reason: str
    attrs: dict


# --- form --------------------------------------------------------------------------------------
# Strong accessory words: the product IS the accessory ("Uno proto shield", "case for Uno").
_ACCESSORY = re.compile(
    r"شیلد|shield|کیس|\bcase\b|جعبه|تستر|tester|هیت ?سینک|heatsink|heat sink"
    r"|پروگرامر|programmer|کیت آموزشی|مجموعه آموزشی|starter kit|کتاب|holder|براکت"
    r"|استنسیل|stencil|فیکسچر|fixture|\bjig\b",
    re.I,
)
# A kit ("کیت آمپلی فایر TDA7297") is sold as a bag of parts or a kit board, never as the chip it uses.
# "کیت توسعه" is a development board and stays a board; English "kit" is nearly always a dev kit; a title
# that starts with "ماژول" ("ماژول کیت شارژر TP4056") stays a module.
_KIT = re.compile(r"کیت(?!\s*توسعه)")
# A title that starts with a display ("نمایشگر LCD رنگی 3.2 اینچ آردوینو Mega") sells the display made for a
# board, not the board.
_STRONG_BOARD = re.compile(
    r"برد توسعه|dev ?kit|dev ?board|development board|arduino\s*(?:uno|nano|mega|pro|leonardo|due)"
    r"|آردوینو\s*(?:اونو|یونو|نانو|مگا|پرو|لئوناردو)"
    r"|(?:30|38)\s*(?:pin|پایه|پین)|node ?mcu|نود ?ام ?سی ?یو|wemos|ویموس|raspberry\s*pi\s*pico",
    re.I,
)
# A chip sold with a bootloader is the chip, wherever the word stands in the title.
_BOOTLOADER = re.compile(r"بوت ?لودر|bootloader", re.I)
_FITS = re.compile(r"مناسب|برای|سازگار|جهت|مخصوص|ویژه|استفاده|بوت ?لودر|\bfor\b|\bcompatible\b|bootloader", re.I)
# Tokens that name a board family rather than a part to buy on its own.
_PART_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9\-.+#]*[A-Za-z0-9]")
_BOARD_FAMILY_TOKEN = re.compile(r"^(ESP32|ESP8266|ESP32-?S[23]|ESP32-?C[36]|RP2040|STM32)$")
_DISPLAY_LEAD = re.compile(r"^\s*(?:ماژول\s*)?(?:نمایشگر|صفحه ?نمایش|ال ?سی ?دی|lcd|tft|oled|display)", re.I)
# Weak accessory words: only an accessory when nothing else is recognized ("Uno R3 + USB cable" is a board).
_ACCESSORY_WEAK = re.compile(r"کابل|cable|سوکت|socket|آداپتور|adapter", re.I)
_BOARD = re.compile(
    r"(?:^|\s)برد(?:\s|$)|بردآردوینو|آردوینو|آردیونو|arduino|\buno\b|devkit|dev ?kit|dev board|nodemcu|wemos|"
    r"raspberry|رزبری|\bpico\b|blue ?pill|black ?pill|esp32[- ]?(cam|s3|c3)? ?(dev|board)|برد توسعه"
    r"|هدر ?برد|header ?board|development board|digispark|lilypad"
    r"|esp32.{0,30}(30|38)\s*(pin|پایه|پین)|(30|38)\s*(pin|پایه|پین).{0,30}esp32",
    re.I,
)
# A charger / converter product is a module even when the title omits the word "ماژول".
_MODULE = re.compile(
    r"ماژول|\bmodule\b|بریک ?اوت|breakout|(?:^|\s)(شارژر|کاهنده|افزاینده|مبدل)(?:\s|$)|step[- ]?(down|up)|\bbuck\b|\bboost\b",
    re.I,
)
_USB_BRIDGE_WORD = re.compile(r"(?:^|\s)(?:و|با|دارای)\s*مبدل\s*(?:usb\s*(?:به|to)?\s*(?:سریال|serial|ttl)?\s*)?(?:ch340|cp210\d|ft232|ch9102)\w*", re.I)
_CHIP_WORDS = re.compile(r"آی ?سی|تراشه|\bIC\b|میکروکنترلر|ترانزیستور|ماسفت|دیود|رگولاتور", re.I)
_PASSIVE = re.compile(
    r"مقاومت|resistor|خازن|capacitor|سلف|inductor|\bLED\b|ال ای دی|کریستال|crystal|اسیلاتور|oscillator"
    r"|پتانسیومتر|ولوم|potentiometer|trimmer|وریستور|varistor|فیوز|fuse|ترمیستور|ntc|ptc",
    re.I,
)


def _first_part_number_at(text: str) -> int:
    """Position of the first token that is a part number of its own (not a board family, value or package)."""
    for m in _PART_TOKEN.finditer(text):
        token = m.group(0).upper()
        if (re.search(r"[A-Z]", token) and re.search(r"\d", token) and len(token) >= 4
                and not is_spec_token(token) and not _PKG_TOKEN.match(token)
                and not _BOARD_FAMILY_TOKEN.match(token) and not re.match(r"^(R\d|V\d(\.\d)?)$", token)):
            return m.start()
    return len(text)


# ickala writes resistors as "R10K 0805 5%" or "R47k-3W": the value is glued to an R, the size, tolerance or power follows.
_SHORT_RESISTOR = re.compile(r"^R(\d+(?:\.\d+)?)([KMR]?)(\d*)(?=[\s\-_/]|$)", re.I)
_SHORT_RESISTOR_MORE = re.compile(r"\b(?:0201|0402|0603|0805|1206|1210|2010|2512)\b|\bmelf\b|\d+(?:\.\d+)?\s*%|-\d+(?:\.\d+)?\s*W\b", re.I)


def short_resistor(text: str):
    """(value, multiplier, watt, size) for an "R10K 0805 5%" title, else None. A bare "R250-B" is not enough."""
    m = _SHORT_RESISTOR.match(text.strip())
    if not m or not _SHORT_RESISTOR_MORE.search(text):
        return None
    value = f"{m.group(1)}.{m.group(3)}" if m.group(3) else m.group(1)
    mult = {"K": "k", "M": "M", "R": ""}.get(m.group(2).upper(), "")
    watt = re.search(r"-(\d+(?:\.\d+)?)\s*W\b", text, re.I)
    size = re.search(r"\b(0201|0402|0603|0805|1206|1210|2010|2512|melf)\b", text, re.I)
    return value, mult, (watt.group(1) if watt else ""), (size.group(1).upper() if size else "")


def detect_form(title: str, category: str, package: str) -> tuple[str, str]:
    text = clean_text(title)
    cat = clean_text(category)
    if short_resistor(text):
        return "passive", "shorthand resistor title (R10K 0805 5%)"
    if _ACCESSORY.search(text):
        return "accessory", "title names an accessory (shield/case/tester/programmer/kit)"
    if _KIT.search(text) and not re.match(r"\s*(?:ماژول|module)", text, re.I):
        return "accessory", "title names a kit"
    if _DISPLAY_LEAD.match(text) and (package == "BOARD" or _BOARD.search(text)):
        return "accessory", "title sells a display made for a board"
    # A title that opens with a chip or passive word sells that part, even when it names the board it fits
    # ("آی سی CH340G Arduino Nano", "میکروکنترلر ATMEGA328P-PU با بوت لودر آردوینو"). The one exception: a
    # chip-word title whose explicit dev-board wording (`_STRONG_BOARD`) comes before (or is) the first part number of its
    # own (a board family such as ESP32 does not count), is not introduced by a fit word and does not mention a
    # bootloader ("میکروکنترلر ESP32 برد توسعه 30 پین CP2102", "میکروکنترلر آردوینو نانو Arduino Nano CH340").
    part_lead = bool(_PASSIVE.match(text) or _CHIP_WORDS.match(text))
    if _CHIP_WORDS.match(text) and not _PASSIVE.match(text):
        board = _STRONG_BOARD.search(text)
        if (board and board.start() <= _first_part_number_at(text) and not _FITS.search(text[:board.start()])
                and not _BOOTLOADER.search(text)):
            part_lead = False
    if (package == "BOARD" or _BOARD.search(text)) and not part_lead:
        return "board", "title names a dev board"
    if package == "MODULE" or (_MODULE.search(text) and not _CHIP_WORDS.match(text)):
        return "module", "title names a module"
    if _PASSIVE.search(text) or _PASSIVE.search(cat):
        return "passive", "title or category names a passive part"
    if _ACCESSORY_WEAK.search(text) and not best_mpn(text)[0]:
        return "accessory", "title names a cable/socket/adapter"
    return "chip", "default: discrete part or IC"


# --- chip part-number families ----------------------------------------------------------------
# Each rule: regex on the cleaned MPN -> (family, package implied by suffix or None).
_PKG_SUFFIX_AVR = {"PU": "DIP", "PI": "DIP", "PN": "DIP", "AU": "TQFP", "AN": "TQFP", "AI": "TQFP",
                   "MU": "QFN", "MN": "QFN", "MI": "QFN", "SU": "SOIC", "SH": "SOIC", "SSU": "SOIC"}
_PKG_SUFFIX_TI = {"N": "DIP", "P": "DIP", "BE": "DIP", "BCN": "DIP", "D": "SOIC", "DR": "SOIC",
                  "DT": "SOIC", "M": "SOIC", "PW": "TSSOP"}


def _volt(text: str) -> str:
    """-5, -5V and -5.0 are one version."""
    return "5.0" if text == "5" else text


def _avr(m: re.Match) -> tuple[str, str | None]:
    pkg = _PKG_SUFFIX_AVR.get(re.sub(r"^\d+", "", m.group(2) or ""))
    return m.group(1), pkg


def _regulator(m: re.Match) -> tuple[str, str | None]:
    # L7805CV, LM7805, MC7805CT, KA7805, 7805 -> "7805"; L7805CD2T / CDT are D2PAK/DPAK (SMD)
    suffix = m.group(3) or ""
    pkg = "TO-220" if suffix in ("CV", "CT", "ACV", "T", "ACT", "CP", "") else ("SMD" if "D" in suffix else None)
    return f"{m.group(2)}", pkg if suffix else None


def _logic(m: re.Match) -> tuple[str, str | None]:
    # SN74HC595N, 74HC595D, MM74HC14MX, CD74HC04E, 74LS47 -> "74HC595"
    pkg = {"N": "DIP", "E": "DIP", "P": "DIP", "D": "SOIC", "DR": "SOIC", "M": "SOIC", "MX": "SOIC",
           "PW": "TSSOP", "DW": "SOIC"}.get(m.group(3) or "")
    return f"74{m.group(2)}", pkg


def _cmos(m: re.Match) -> tuple[str, str | None]:
    # CD4017BE, HEF4017BP, CD4011 -> "4017"
    return f"4{m.group(1)}", {"BE": "DIP", "E": "DIP", "BCN": "DIP", "BP": "DIP", "N": "DIP", "BF": "DIP",
                              "BM": "SOIC", "D": "SOIC"}.get(m.group(2) or "")


def _ti_style(m: re.Match) -> tuple[str, str | None]:
    # NE555P, NA555, SE555, LM358N, LM358DR, LM324, TL072CP, NE5532P -> family without maker suffix
    return m.group(1) + m.group(2), _PKG_SUFFIX_TI.get(re.sub(r"^C", "", m.group(3) or "")) if m.group(3) else None


_CHIP_RULES: list[tuple[re.Pattern[str], callable]] = [
    (re.compile(r"^(AT(?:MEGA|TINY|XMEGA)\d+[A-Z]*?)(?:-(\d*[A-Z]{2,3}))?$"), _avr),
    (re.compile(r"^(L|LM|MC|KA|UA|LA)?(7[89]\d\d)(CV|CT|ACV|ACT|CD2T|CDT|DT|T|CP)?$"), _regulator),
    (re.compile(r"^(?:SN|MM|CD|HD|M)?74(HC|HCT|LS|AC|ACT|F|ALS|LVC)(\d{2,3}[A-Z]??)(N|E|P|D|DR|M|MX|PW|DW)?$"),
     lambda m: (f"74{m.group(1)}{m.group(2)}", {"N": "DIP", "E": "DIP", "P": "DIP", "D": "SOIC", "DR": "SOIC",
                                                "M": "SOIC", "MX": "SOIC", "PW": "TSSOP", "DW": "SOIC"}.get(m.group(3) or ""))),
    (re.compile(r"^(?:CD|HEF|MC1?)4(\d{3})(BE|BCN|BP|BM|BF|B|E|N|D)?$"), _cmos),
    (re.compile(r"^(NE|NA|SE|LM|TL|LF|OP|UA|MC|KA)(555|556|358|324|393|339|741|072|074|071|082|084|386|5532|5534|07|27)"
                r"(C?(?:N|P|D|DR|DT|M|PW))?$"),
     lambda m: ("555" if m.group(2) == "555" else m.group(1) + m.group(2),
                _PKG_SUFFIX_TI.get(re.sub(r"^C", "", m.group(3) or "")) if m.group(3) else None)),
    (re.compile(r"^(STM32[FGLH]\d{3}[A-Z]\d)([A-Z]\d)?$"),
     lambda m: (m.group(1), {"T6": "LQFP", "T7": "LQFP", "U6": "QFN", "H6": "BGA"}.get(m.group(2) or ""))),
    (re.compile(r"^(PIC\d{2}[A-Z]{1,2}\d{2,4}[A-Z]?)(?:-(I|E)/(P|SP|SO|ML|PT))?$"),
     lambda m: (m.group(1), {"P": "DIP", "SP": "DIP", "SO": "SOIC", "ML": "QFN", "PT": "TQFP"}.get(m.group(3) or ""))),
    (re.compile(r"^(IR[FL][A-Z]?\d{3,4}[A-Z]?)(PBF|SPBF|STRLPBF)?$"), lambda m: (m.group(1), None)),
    (re.compile(r"^(ULN200[34]|ULN280[34])(A|AN|AG|APG|AFWG|D)?$"),
     lambda m: (m.group(1), {"A": "DIP", "AN": "DIP", "APG": "DIP", "AG": "SOIC", "D": "SOIC", "AFWG": "SOIC"}.get(m.group(2) or ""))),
    (re.compile(r"^(1N\d{3,4}[A-Z]?)(-T|-TP|RLG|G)?$"), lambda m: (m.group(1), None)),
    (re.compile(r"^(2N\d{3,4}A?|BC\d{3}[A-C]?|BD\d{3}|TIP\d{2,3}[A-C]?|MJE\d{3,5}[A-Z]?)$"), lambda m: (m.group(1), None)),
    # Suffix T = TO-220, K = TO-3 metal can (LM317K, LM338K): a K part never joins the TO-220 or SMD group.
    (re.compile(r"^(LM317|LM337|LM338|LM350|LM1117|AMS1117)(T|K|-3\.3|-5\.0|-ADJ)?$"),
     lambda m: (m.group(1) + (m.group(2) if m.group(2) and m.group(2).startswith("-") else ""),
                {"T": "TO-220", "K": "TO-3"}.get(m.group(2) or ""))),
]

# Fixed-voltage versions are different parts: LM2576T-5.0 is not LM2576T-12 (spellings -5, -5V, -5.0 are one).
# Kept apart from _CHIP_RULES on purpose: `_pick_mpn` prefers a token a _CHIP_RULES entry recognizes, and a module
# titled "LM2596 buck converter HW-411" must keep its own model, as before.
_VOLTAGE_RULES: list[tuple[re.Pattern[str], callable]] = [
    (re.compile(r"^(LM25(?:75|76|96)(?:HV)?[ST]?)(?:-?(3\.3|5\.0|5|12|15|ADJ)V?)?$"),
     lambda m: (m.group(1) + (f"-{_volt(m.group(2))}" if m.group(2) else ""),
                {"T": "TO-220", "S": "TO-263"}.get(m.group(1)[-1]))),
    (re.compile(r"^((?:LM|AMS)1117(?:CD)?)(?:-?(1\.2|1\.5|1\.8|2\.5|2\.85|3\.3|5\.0|5|ADJ)V?)?$"),
     lambda m: (m.group(1) + (f"-{_volt(m.group(2))}" if m.group(2) else ""), None)),
]

_SPECIFIC_SMD_CASES = {"SOIC", "TQFP", "QFN", "TSSOP", "SOT-23", "SOT-223", "SOT-89", "TO-252", "TO-263"}
_PKG_ALIASES = {"PDIP": "DIP", "DIP": "DIP", "SOIC": "SOIC", "SMD": "SMD", "TQFP": "TQFP", "QFN": "QFN",
                "TO-220": "TO-220", "TO-92": "TO-92", "SOT-23": "SOT-23", "TO-247": "TO-247", "TO-252": "TO-252",
                "TO-3": "TO-3", "TO-126": "TO-126", "TO-263": "TO-263", "SOT-223": "SOT-223", "SOT-89": "SOT-89",
                "TO-3P": "TO-3P", "TO-39": "TO-39", "TO-251": "TO-251"}
# Package groups that are physically compatible for BOM purposes.
_SMD_FAMILY = {"SOIC", "TQFP", "QFN", "SOT-23", "TO-252", "TSSOP", "SMD"}


# Trailing noise after a part number: package words, makers, authenticity, packing.
_MPN_TAIL = re.compile(
    r"(-(DIP|SMD|SOIC|SOP|TQFP|QFN|TO220|TO-220|DIP8|DIP-8|PDIP|INFINEON|ST|STM|TI|ON|NXP|IR|FAIRCHILD|VISHAY"
    r"|MIC|HTC|CJ|BULK|TR|REEL)|(-?(COPY|ORIGINAL|ORGINAL|ORG|USED|NEW|CHINA)))+$"
)
# Common typos/spacings: "IN4007" (letter I), "1N 4007", "NE 555P".
_MPN_FIXES = [(re.compile(r"^IN(4\d{3}|5\d{3}|914|4148)"), r"1N\1"), (re.compile(r"^MOSFET(?=IRF)"), "")]


def _clean_mpn(mpn: str) -> str:
    mpn = mpn.upper().replace(" ", "")
    for _ in range(3):
        mpn = _MPN_TAIL.sub("", mpn).strip("-/.")
    for pattern, repl in _MPN_FIXES:
        mpn = pattern.sub(repl, mpn)
    return mpn


# A generic package word in the title ("SMD", "DIP" on a diode) is weaker than a specific package
# implied by the part-number suffix ("-AU" = TQFP).
_GENERIC_PACKAGES = {"SMD", ""}


# Regulators sold in fixed-voltage versions: the voltage is often only in the title ("رگولاتور 3.3 ولت AMS1117").
_BARE_VOLT_FAMILY = re.compile(r"^(?:LM25(?:75|76|96)(?:HV)?[ST]?|(?:LM|AMS)1117(?:CD)?)$")
_VOLT_WORD = re.compile(r"(\d+(?:\.\d+)?)\s*(?:ولت|v(?:dc)?)(?![a-z])", re.I)
_ADJ_WORD = re.compile(r"\badj\b|قابل ?تنظیم|متغیر", re.I)
_LM25_VERSIONS = {"3.3", "5.0", "12", "15"}
_LDO1117_VERSIONS = {"1.2", "1.5", "1.8", "2.5", "2.85", "3.3", "5.0"}


def title_voltage(title: str, versions: set[str]) -> str:
    """The output-voltage version a regulator title states, or ''. An input rating ("ورودی 12 ولت") is not the version."""
    text = clean_text(title)
    out = re.search(r"خروجی.{0,12}", text)
    for part in ([out.group(0)] if out else []) + [text]:
        if _ADJ_WORD.search(part):
            return "ADJ"
        for m in _VOLT_WORD.finditer(part):
            if m.start() > 0 and re.search(r"ورودی\s*$", part[max(0, m.start() - 12):m.start()]):
                continue
            if _volt(m.group(1)) in versions:
                return _volt(m.group(1))
    return ""


def chip_identity(mpn: str, title_package: str, title: str = "") -> tuple[str, str, float, str]:
    """-> (family, package, confidence, reason)"""
    clean = _clean_mpn(mpn)
    for pattern, rule in _VOLTAGE_RULES + _CHIP_RULES:
        m = pattern.match(clean)
        if m:
            family, suffix_pkg = rule(m)
            if title and _BARE_VOLT_FAMILY.match(family):
                volt = title_voltage(title, _LM25_VERSIONS if family.startswith("LM25") else _LDO1117_VERSIONS)
                if volt:
                    family = f"{family}-{volt}"
            if suffix_pkg in ("LQFP", "TQFP") and title_package in ("LQFP", "TQFP"):
                pkg = suffix_pkg  # the package regex reads both words as TQFP; the part number's suffix is the more exact one
            elif suffix_pkg and title_package in _GENERIC_PACKAGES:
                pkg = suffix_pkg
            else:
                pkg = title_package if title_package in _PKG_ALIASES else (suffix_pkg or "")
            reason = f"family rule: {clean} -> {family}"
            if suffix_pkg and title_package and title_package != suffix_pkg:
                reason += f" (title says {title_package}, suffix says {suffix_pkg}; title wins)"
            return family, pkg, (0.95 if pkg else 0.8), reason
    return clean, title_package if title_package in _PKG_ALIASES else "", 0.6, f"no family rule; exact part number {clean}"


# --- boards and modules -----------------------------------------------------------------------
# Persian "مگا" as the board name, not the prefix of مگاهرتز / مگابایت / مگاپیکسل.
_MEGA_FA = r"مگا(?![\u0600-\u06FF])(?!\s*(?:هرتز|بایت|پیکسل|اهم|وات|ولت|فاراد))"

# Control, relay and printer boards, helper boards, carriers, cases and remotes built around an ESP32.
# The bare word "کنترلر" is not used: it is inside "میکروکنترلر".
_ESP_SIDE_PRODUCT = re.compile(
    r"^(?=.*esp)(?=.*(?:برد کنترل|برد کمکی|کریر|(?<![؀-ۿ])قاب(?![؀-ۿ])|ریموت|\bmks\b)).*$",
    re.I | re.S)

_BOARD_MODELS: list[tuple[re.Pattern[str], str]] = [
    # Adapters, shields and cases named after a board are other products ("Arduino Nano به ترمینال پیچی",
    # "ARDUINO UNO R3 BOX"); a model of "" keeps the title apart.
    (re.compile(r"(?:\buno\b|\bnano\b|نانو|\bmega(?:\s*2560)?\b|مگا).{0,25}(?:به\s*ترمینال|screw\s*terminal|terminal\s*adapter"
                r"|\bshield\b|شیلد|\bbox\b|\bcase\b|کیس|جعبه)", re.I), ""),
    (re.compile(r"uno\s*r4\s*wifi", re.I), "Arduino Uno R4 WiFi"),
    (re.compile(r"uno\s*r4", re.I), "Arduino Uno R4 Minima"),
    (re.compile(r"uno.{0,15}(?:wi-?fi|esp8266)|atmega328p?\s*\+\s*esp8266", re.I), "Arduino Uno WiFi (ESP8266)"),
    (re.compile(r"\buno[- ]?q\b|(?:uno|اونو|یونو)\s*کیو", re.I), "Arduino Uno Q"),
    # An Uno sold together with another board ("UNO + FT800") is a bundle, not the board; a cable is fine.
    (re.compile(r"\buno\b[^+]{0,12}\+(?!\s*(?:cable|کابل|usb|یو ?اس ?بی))", re.I), ""),
    (re.compile(r"\buno\b|یونو", re.I), "Arduino Uno"),
    (re.compile(r"(?:\bnano\b|نانو).{0,20}every", re.I), "Arduino Nano Every"),
    # The Nano RP2040 Connect has another MCU (RP2040 + u-blox WiFi) and runs other sketches than the Nano.
    (re.compile(r"(?:\bnano\b|نانو).{0,20}rp\s*-?2040|rp\s*-?2040.{0,20}(?:\bnano\b|نانو)", re.I),
     "Arduino Nano RP2040 Connect"),
    (re.compile(r"(?:\bnano\b|نانو).{0,20}(esp32|33)", re.I), "Arduino Nano ESP32/33"),
    # Other makers' "nano" boards (RF-Nano, Bluno Nano) are their own products.
    (re.compile(r"rf-?\s*nano|bluno", re.I), ""),
    (re.compile(r"\bnano\b|(?:^|\s)نانو(?!\s*فاراد)(?:\s|$)", re.I), "Arduino Nano"),
    # Mega variants with another board, another MCU wiring or another size are different products; checked
    # before the plain Mega. "ATmega2560" in a description must not read as a Mega variant, hence (?<!at).
    (re.compile(r"(?<!at)(?:mega|"+_MEGA_FA+r").{0,25}\badk\b|\badk\b.{0,15}mega", re.I), "Arduino Mega ADK"),
    (re.compile(r"\bmwc\b|multi ?wii", re.I), "MultiWii MWC flight controller"),
    (re.compile(r"(?<!at)(?:mega|"+_MEGA_FA+r").{0,40}(?:wi-?fi|esp8266|وای ?فای)|(?:wi-?fi|esp8266).{0,40}(?<!at)mega"
                r"|atmega2560\s*\+\s*esp8266", re.I),
     "Arduino Mega 2560 + WiFi (ESP8266)"),
    (re.compile(r"pro\s*mega\s*128", re.I), "ProMega 128 (ATmega128)"),
    (re.compile(r"(?<!at)(?:mega|"+_MEGA_FA+r").{0,20}(?:\bpro\b|پرو)|\bpro\s*(?:mini\s*)?mega|مگا ?پرو", re.I), "Arduino Mega 2560 Pro Mini"),
    (re.compile(r"mega\s*2560|\bmega\b|مگا\s*2560|آردوینو\s*مگا", re.I), "Arduino Mega 2560"),
    (re.compile(r"lgt8f328p", re.I), "LGT8F328P Pro Mini EVB"),
    # Pro Mini 3.3 V (8 MHz) and 5 V (16 MHz) are different boards; the voltage is added in board_identity.
    (re.compile(r"pro\s*mini|پرو ?مینی", re.I), "Arduino Pro Mini"),
    (re.compile(r"pro\s*micro|پرو ?میکرو", re.I), "Arduino Pro Micro"),
    (re.compile(r"leonardo|لئوناردو", re.I), "Arduino Leonardo"),
    (re.compile(r"\bdue\b", re.I), "Arduino Due"),
    (re.compile(r"(?:arduino|آردوینو)\s*lilypad|lilypad\s*(?:arduino|328|usb|main)", re.I), "Arduino LilyPad"),
    (re.compile(r"digispark|دیجی ?اسپارک|attiny85.{0,25}usb", re.I), "Digispark ATtiny85"),
    # Control, relay and printer boards, carriers, cases and remotes built around an ESP32 are products of their
    # own, not generic ESP32 dev boards; a model of "" keeps the title apart.
    (_ESP_SIDE_PRODUCT, ""),
    (re.compile(r"esp32[- ]?pico", re.I), "ESP32-PICO-D4 SiP"),
    (re.compile(r"esp32[- ]?cam", re.I), "ESP32-CAM"),
    (re.compile(r"esp32[- ]?s3", re.I), "ESP32-S3 dev board"),
    (re.compile(r"esp32[- ]?c3", re.I), "ESP32-C3 dev board"),
    (re.compile(r"esp32[- ]?s2", re.I), "ESP32-S2 dev board"),
    # Different silicon is a different board (docs/MATCHING.md, "What splits", rule 3): ESP8684 is the ESP32-C2.
    (re.compile(r"esp32[- ]?c6", re.I), "ESP32-C6 dev board"),
    (re.compile(r"esp32[- ]?h2", re.I), "ESP32-H2 dev board"),
    (re.compile(r"esp32[- ]?c5", re.I), "ESP32-C5 dev board"),
    (re.compile(r"esp32[- ]?c2|esp8684", re.I), "ESP32-C2 dev board"),
    # Maker-named boards (TTGO, LILYGO, M5Stack) are many different products under one brand.
    (re.compile(r"t7\s*mini\s*32", re.I), "TTGO T7 Mini32 (ESP32)"),
    (re.compile(r"ttgo|lilygo|t-energy|m5\s*stack", re.I), ""),
    # Wemos D1 Mini boards built on ESP32 are another product than the ESP8266 D1 Mini.
    # The Uno-sized Wemos D1 built on ESP32 is sold as "D1 R32" or "WeMos D1 ... ESP32".
    (re.compile(r"d1\s*r32|wemos\s*d1(?!\s*mini).{0,40}esp-?(?:wroom-?)?32", re.I), "Wemos D1 R32 (ESP32)"),
    (re.compile(r"lolin[- ]?(?:d)?32", re.I), "Wemos Lolin32 (ESP32)"),
    (re.compile(r"(?:d1\s*mini|mini\s*d1).{0,40}esp-?(?:wroom-?)?32|esp-?(?:wroom-?)?32.{0,40}(?:d1\s*mini|mini\s*d1)", re.I), "Wemos D1 Mini ESP32"),
    # A display on the board is another product than the plain dev board (as for NodeMCU with OLED).
    (re.compile(r"esp-?32.{0,80}(?:oled|نمایشگر|display|lcd|tft)|(?:oled|نمایشگر|display|lcd|tft).{0,80}esp-?32", re.I), "ESP32 dev board with display"),
    (re.compile(r"esp-?32|esp-?wroom-?32", re.I), "ESP32 dev board"),
    (re.compile(r"(?:nodemcu|نود ?ام ?سی ?یو).{0,60}(?:oled|نمایشگر)", re.I), "NodeMCU ESP8266 with OLED"),
    (re.compile(r"nodemcu|نود ?ام ?سی ?یو|esp8266.{0,20}(board|برد)|esp-?12e.{0,10}(board|برد)", re.I), "NodeMCU ESP8266"),
    (re.compile(r"d1\s*mini\s*pro", re.I), "Wemos D1 Mini Pro"),
    (re.compile(r"d1\s*mini|mini\s*d1", re.I), "Wemos D1 Mini"),
    # The Uno-sized Wemos D1 (R2) is another board than the D1 Mini; a "Wemos" title naming neither is kept apart.
    (re.compile(r"(?:wemos|وموس|ویموس)\s*d1|\bd1\s*r2\b", re.I), "Wemos D1 R2 (ESP8266)"),
    (re.compile(r"wemos|ویموس|وموس", re.I), ""),
    (re.compile(r"(?:pico|پیکو)\s*2\s*(?:w\b|دبلیو)|rp2350.{0,25}\bw\b", re.I), "Raspberry Pi Pico 2 W"),
    (re.compile(r"(?:pico|پیکو)\s*2(?![\d.])|rp2350", re.I), "Raspberry Pi Pico 2"),
    (re.compile(r"pico\s*wh\b|پیکو\s*(?:wh\b|دبلیو\s*اچ)", re.I), "Raspberry Pi Pico WH"),
    (re.compile(r"pico\s*h\b|پیکو\s*(?:h\b|اچ(?![\u0600-\u06FF]))", re.I), "Raspberry Pi Pico H"),
    (re.compile(r"pico\s*w\b|پیکو(?![\u0600-\u06FF])\s*(?:w\b|دبلیو)", re.I), "Raspberry Pi Pico W"),
    (re.compile(r"rp2040[- ]?zero", re.I), "Waveshare RP2040-Zero"),
    (re.compile(r"\bpico\b|پیکو(?![\u0600-\u06FF])(?!\s*فاراد)", re.I), "Raspberry Pi Pico"),
    (re.compile(r"blue\s*pill|stm32f103c8.{0,20}(board|برد)", re.I), "STM32 Blue Pill"),
]


_ARDUINO_CLASSICS = {"Arduino Uno", "Arduino Nano", "Arduino Mega 2560"}
_ARDUINO_WORD = re.compile(
    r"arduino|ardino|ardiuno|آردوینو|آردینو|اردینو|آردیونو|اردوینو"
    r"|(?:nano|uno|mega|نانو|یونو|اونو)[\s-]*(?:ch340|ft232|16u2|(?:v3|r3)(?:\.0)?(?![.\d]))|mega\s*2560|مگا\s*2560", re.I)


def board_identity(title: str) -> tuple[str, dict, float, str]:
    text = clean_text(title)
    attrs: dict = {}
    for usb in ("CH340", "CP2102", "FT232", "16U2", "CH9102"):
        if usb.lower() in text.lower():
            attrs["usb_chip"] = usb
    if "usb_chip" not in attrs and re.search(r"\bftdi\b", text, re.I):
        attrs["usb_chip"] = "FT232"
    if re.search(r"type[- ]?c|تایپ ?سی", text, re.I):
        attrs["connector"] = "USB-C"
    if re.search(r"\bsmd\b", text, re.I):
        attrs["mcu_package"] = "SMD"
    elif re.search(r"\bdip\b", text, re.I):
        attrs["mcu_package"] = "DIP"
    pins = re.search(r"(30|32|36|38)\s*(?:pin|پایه|پین)", text, re.I)
    if not pins and re.search(r"devkit\s*-?c|devkitc|dev kit c|nodemcu-?(?:esp-?)?32s", text, re.I):
        pins = re.match(r"(38)", "38")  # Espressif DevKitC is the 38-pin layout
    for pattern, model in _BOARD_MODELS:
        if pattern.search(text):
            if not model:
                return "", attrs, 0.3, "board kept apart: another maker's board or a bundle"
            if model in _ARDUINO_CLASSICS and not _ARDUINO_WORD.search(text):
                # "Nano" and "Uno" alone also name NanoPi, Jetson Nano, Tang Nano, solder and SIM sockets.
                return "", attrs, 0.3, f"{model} named without Arduino"
            if model.startswith("Raspberry Pi Pico") and not re.search(r"raspberry|رزبری|rp20[45]0", text, re.I):
                return "", attrs, 0.3, "Pico named without Raspberry Pi"
            if model == "ESP32 dev board":
                if not pins:  # 30- vs 38-pin boards are not interchangeable; unknown pin count is unresolved
                    return f"{model} (pin count unknown)", attrs, 0.45, "ESP32 board without a pin count"
                model = f"ESP32 dev board {pins.group(1)}-pin"
            if model == "Arduino Pro Mini":
                volt = re.search(r"(?<![\d.])(3\.3|5)\s*(?:v\b|ولت)", text, re.I)
                if volt:
                    model = f"{model} {volt.group(1)}V"
            return model, attrs, 0.9, f"board model rule: {model}"
    return "", attrs, 0.3, "board model not recognized"


_MODULE_TYPES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"کاهنده|step[- ]?down|\bbuck\b", re.I), "buck converter"),
    (re.compile(r"افزاینده|step[- ]?up|\bboost\b", re.I), "boost converter"),
    (re.compile(r"شارژ|charger|charge", re.I), "charger"),
    (re.compile(r"رله|relay", re.I), "relay"),
    (re.compile(r"درایور|driver", re.I), "driver"),
    (re.compile(r"نمایشگر|display|oled|lcd", re.I), "display"),
    (re.compile(r"سنسور|sensor|حسگر", re.I), "sensor"),
]


# Chips that are sold as clones under other names, or written with package/variant letters that do not
# change the module ("LM2596S", "LM2596-ADJ" modules are the same adjustable buck board).
_MODULE_CORE_ALIASES = [
    (re.compile(r"^(TC|HX)?4056[A-Z]?$"), "TP4056"),
    (re.compile(r"^TP4056[A-Z]?$"), "TP4056"),
    (re.compile(r"^(LM25\d\d)(S)?(-ADJ)?$"), r"\1"),
    (re.compile(r"^(XL\d{4})(E1)?$"), r"\1"),
]
# Default module type for well-known module chips (titles often omit it).
_MODULE_CORE_TYPE = {"LM2596": "buck converter", "LM2577": "boost converter", "XL6009": "boost converter",
                     "MT3608": "boost converter", "XL4015": "buck converter", "MP1584": "buck converter",
                     "TP4056": "charger"}


def module_core(mpn: str) -> str:
    core = _clean_mpn(mpn)
    for pattern, repl in _MODULE_CORE_ALIASES:
        if pattern.match(core):
            return pattern.sub(repl, core)
    return core


def module_identity(title: str, mpn: str) -> tuple[str, float, str]:
    text = clean_text(title)
    core = module_core(mpn) if mpn else ""
    kind = next((name for pattern, name in _MODULE_TYPES if pattern.search(text)), "")
    channels = re.search(r"(\d)\s*(?:کانال|channel|ch)\b", text, re.I)
    if kind == "relay" and channels:
        kind = f"{channels.group(1)}-channel relay"
    if core:
        kind = _MODULE_CORE_TYPE.get(core, kind)
        return f"{core} {kind or 'module'}".strip(), (0.85 if kind else 0.75), f"module on {core}"
    if kind:
        return f"{kind} module (unspecified chip)", 0.4, "module type only, no chip named"
    return "", 0.2, "module not recognized"


# --- passives ---------------------------------------------------------------------------------
# A line/EMI filter is sold next to capacitors and carries a capacitance, but it is not a capacitor.
_FILTER = re.compile(r"فیلتر|filter|\bemi\b|نویز ?گیر|\bnfm\d|\bblm\d|فریت|ferrite|\bbead\b", re.I)
_CAP_KINDS = [
    (re.compile(r"feed ?through|فید ?ترو|3-?terminal"), "feedthrough"),
    (re.compile(r"ترمیمر|trimmer|متغیر|variable|\bpiston\b|پیستونی"), "trimmer"),
    (re.compile(r"\batc ?100|high[- ]?q\b|\brf capacitor|خازن rf"), "rf"),
    (re.compile(r"الکترولیت|electrolytic"), "electrolytic"),
    (re.compile(r"تانتال|tantal"), "tantalum"),
    (re.compile(r"مایلار|mylar"), "mylar"),
    (re.compile(r"پلی ?استر|polyester|\bmkt\b"), "polyester"),
    (re.compile(r"پلی ?پروپیلن|polypropylene|\bmkp\b"), "polypropylene"),
    (re.compile(r"سرامیک|عدسی|ceramic|mlcc|مولتی"), "ceramic"),
    (re.compile(r"film|فیلم|\becw-|\bmmk\b|\bc4aq"), "film"),
    # Last: a ceramic, film or electrolytic title that also says "solid" or "polymer" keeps the kind it names.
    (re.compile(r"جامد|پلیمر|polymer|solid|سالید"), "polymer"),
]
_OSCILLATOR = re.compile(r"اسیلاتور|oscillator|\bosc\b|tcxo|vcxo|ocxo|اسکیلاتور", re.I)
_RES = re.compile(r"(\d+(?:\.\d+)?)\s*(K|M|R|کیلو|مگا|اهم|Ω|OHM)?\s*(?:اهم|Ω|ohm)?", re.I)


# Not fixed resistors, whatever the title calls them: thermistors (their sizes, beads and probes differ, so they keep
# a title key), resistor arrays and networks, pots, light sensors, varistors and shunts. "اری" is matched as a whole word ("قاری" is not an array).
_NOT_A_RESISTOR = re.compile(
    r"حرارتی|\bntc\b|\bptc\b|ترمیستور|thermistor|متغیر|پتانسیومتر|ولوم|trim|(?<![\u0600-\u06FF])اری(?![\u0600-\u06FF])|\barray\b|شبکه|\bldr\b|نوری|فتو"
    r"|varistor|وریستور|ورایستور|شانت|shunt|ferrite|فریت|\bbead\b|\bblm\d|\bsip\b|\b(?:[3-9]|\d\d)\s*-?\s*(?:pin|پین)\b|network|multi ?turn|preset|\bpot\b", re.I)


_SLASH_DECIMAL = re.compile(r"(?<![\d/.])(\d)/(\d{1,2})\s*([kmr])(?![a-z])", re.I)
# A chip size can be glued to the maker's series letters (RC0805, RT0805BRD07330K, WR12X is not one).
_SMD_SIZE = re.compile(r"(?<!\d)(0201|0402|0603|0805|1206|1210|1812|2010|2512)(?!\d)")


def passive_identity(title: str, package: str) -> tuple[str, float, str]:
    text = clean_text(title)
    low = text.lower()
    short = short_resistor(text)
    if short:
        value, mult, watt, size = short
        pkg = package or ("SMD" if size else "THT")
        if pkg.upper() == "AXIAL":
            pkg = "THT"
        return (f"resistor {value}{mult}Ω {watt + 'W' if watt else ''} {size or pkg}".replace("  ", " "),
                0.8 if watt or size else 0.65, "shorthand resistor value parsed")
    if re.search(r"مقاومت|resistor", low) and not _NOT_A_RESISTOR.search(low):
        low = _SLASH_DECIMAL.sub(r"\1.\2\3", low)
        m = re.search(r"(\d+(?:\.\d+)?)\s*(k|m|r|کیلو|مگا)?\s*(?:اهم|ohm|Ω)", low) or re.search(
            r"\b(\d+(?:\.\d+)?)(k|m|r)\b", low)
        watt = re.search(r"(\d+/\d+|\d+(?:\.\d+)?)\s*(?:w|وات)", low)
        if m:
            mult = {"k": "k", "کیلو": "k", "m": "M", "مگا": "M", "r": "", None: ""}[m.group(2)]
            pkg = package or ("SMD" if re.search(r"smd", low) or _SMD_SIZE.search(low) else "THT")
            if pkg.upper() == "AXIAL":  # roboeq's own word for the through-hole resistor every other shop leaves unnamed
                pkg = "THT"
            size = _SMD_SIZE.search(low)
            return (f"resistor {m.group(1)}{mult}Ω {watt.group(1) + 'W' if watt else ''} {size.group(1) if size else pkg}".replace("  ", " "),
                    0.8 if watt or size else 0.65, "resistor value parsed")
    if re.search(r"خازن|capacitor", low):
        m = re.search(r"(\d+(?:\.\d+)?)\s*(uf|nf|pf|میکرو|نانو|پیکو)", low)
        # Kilovolt ratings first ("1KV", "2 کیلو ولت"): a 1 kV disc is not the 50 V part of the same value.
        kilo = re.search(r"(\d+(?:\.\d+)?)\s*(?:kv|کیلو ?ولت)", low)
        volt = None if kilo else re.search(r"(\d+(?:\.\d+)?)\s*(v(?:dc|ac)?|ولت)(?![a-z])", low)
        # An AC rating (X2 safety and film caps) is not the DC rating with the same number.
        rating = f"{kilo.group(1)}kV" if kilo else (
            volt.group(1) + ("VAC" if volt.group(2) == "vac" else "V") if volt else "")
        kind = next((name for pattern, name in _CAP_KINDS if pattern.search(low)), "")
        # A stated SMD size or the word SMD is part of the identity; a missing one is not guessed.
        size = re.search(r"(?<!\d)(0201|0402|0603|0805|1206|1210|1812)(?!\d)", low)  # also inside CC0603, GRM0805
        mount = size.group(1) if size else ("SMD" if re.search(r"\bsmd\b|اس ام دی", low) else "")
        case = re.search(r"(?:\bcase|سایز|پکیج|size)\s*[:\-]?\s*([a-e])\b", low)
        if kind == "tantalum" and case:
            mount = f"{mount} case {case.group(1).upper()}".strip()
        if kind == "electrolytic":
            if re.search(r"بدون پلاریته|non-?polar|\bnp\b|بی ?پلار", low):
                mount = f"{mount} non-polar".strip()
            if re.search(r"آکسیال|axial", low):
                mount = f"{mount} axial".strip()
        if kind in ("polyester", "polypropylene") and re.search(r"\bx2\b|کلاس ?x2", low):
            mount = f"{mount} X2".strip()
        if m:
            unit = {"uf": "µF", "میکرو": "µF", "nf": "nF", "نانو": "nF", "pf": "pF", "پیکو": "pF"}[m.group(2)]
            name = re.sub(r"\s+", " ", f"capacitor {kind} {m.group(1)}{unit} {rating} {mount}").strip()
            return name, 0.8 if kind and rating else 0.6, "capacitor value parsed"
    if re.search(r"کریستال|crystal", low):
        m = re.search(r"(\d+(?:\.\d+)?)\s*(mhz|مگا ?هرتز|khz|کیلو ?هرتز)", low)
        if m and float(m.group(1)) > 0:
            unit = "MHz" if m.group(2).startswith(("m", "م")) else "kHz"
            kind = "oscillator" if _OSCILLATOR.search(low) else "crystal"
            if re.search(r"\bsmd\b|اس ام دی|\busm\b|(?<!\d)(?:1610|2016|2520|3225|5032|7050|3215)(?!\d)", low) or package == "SMD":
                mount = "SMD"
            elif re.search(r"hc-?49[/ ]?(?:u|s|us|u/s)?(?![a-z])|\bdip\b|سوزنی|پایه دار|استوانه|\bcylinder\b", low) or package in ("DIP", "THT"):
                mount = "THT"
            else:
                mount = ""
            freq = m.group(1).rstrip("0").rstrip(".") if "." in m.group(1) else m.group(1)  # 8.000 is 8
            # The body size tells the parts apart: 3225, 5032, 7050 (also written 5x7), or a cylinder of 2x6 or 3x8 mm.
            code = re.search(r"(?<!\d)(1610|2016|2520|3225|5032|7050|3215)(?!\d)", low)
            dims = re.search(r"(?<![\d.])(\d(?:\.\d)?)\s*[*x×]\s*(\d(?:\.\d)?)(?![\d.])", low)
            if code:
                mount = f"{mount or 'SMD'} {code.group(1)}"
            elif dims:
                mount = f"{mount} {'x'.join(sorted((dims.group(1), dims.group(2)), key=float, reverse=True))}".strip()
            return f"{kind} {freq}{unit} {mount}".strip(), 0.75, "crystal frequency parsed"
    return "", 0.2, "passive not parsed"


# Well-known parts often written without any letters ("رگولاتور 5 ولت 7805").
_BARE_NUMERIC = re.compile(r"(?<![\d.])(78\d\d|79\d\d|555|556|4\d{3}|74\d{2,3})(?![\d.])")


# Part numbers split by a space in titles: "NE 555P", "1N 4007", "LM 7805".
_SPLIT_MPN = re.compile(r"\b(NE|LM|1N|IN|TL|IRF|L|BC|2N|TIP|UA|KA|MC|SN|CD)\s+(\d{3,4}[A-Z]{0,3})\b", re.I)
# Package/spec tokens that look like part numbers.
_PKG_TOKEN = re.compile(r"^(TO-?\d+[A-Z]*|DO-?\d+[A-Z]*|SOD-?\d+\w*|P?DIP-?\d*(PIN)?|SOP-?\d*|SMA|SMB|SMC|MELF|A-?405)$")


def _pick_mpn(title: str, given: str) -> str:
    """Best part-number candidate, preferring one a family rule recognizes."""
    text = _SPLIT_MPN.sub(lambda m: m.group(1) + m.group(2), clean_text(title))
    _, candidates = best_mpn(text)
    # A shop's own part-number field can hold a value or a size ("220VAC", "20X20MM", "150UH"): not a part.
    if given and is_spec_token(given):
        given = ""
    candidates = [c for c in ([given] if given else []) + candidates if c and not _PKG_TOKEN.match(c.upper())]
    for cand in candidates:
        clean = _clean_mpn(cand)
        if any(pattern.match(clean) for pattern, _ in _CHIP_RULES):
            return cand
    if candidates:
        return candidates[0]
    # Bare numbers ("7805", "555", "4017") only count when the title says it is a chip, so
    # "اینورتر 4000 وات" (a 4000 W inverter) is not CMOS chip 4000.
    bare = _BARE_NUMERIC.search(text) if _CHIP_WORDS.search(text) else None
    return bare.group(1) if bare else ""


def resolve_packages(idents: list[Identity], dominant_share: float = 0.85) -> None:
    """Give package-less chips their family's package when that is unambiguous (in place).

    One known package for the family -> use it. Several -> use the dominant one only when it covers at
    least `dominant_share` of the family's packaged offers (e.g. hobby-shop "NE555" listings are DIP),
    with lowered confidence. Otherwise leave it unresolved for the LLM pass.
    """
    import collections

    # "HC-05" and "HC05" are one module. Only when both spellings are in the build does the hyphenated one join the
    # other (renaming every hyphenated module page would break links for no merge).
    module_keys = {i.key for i in idents if i.form == "module"}
    for ident in idents:
        m = re.match(r"^module:([A-Z]{2,5})-(\d[^:]*)$", ident.key) if ident.form == "module" else None
        if m and f"module:{m.group(1)}{m.group(2)}" in module_keys:
            ident.key = f"module:{m.group(1)}{m.group(2)}"
            ident.reason += "; model spelled with a hyphen elsewhere, joined to the hyphenless spelling"

    # The packages the offers themselves state, counted before any generic "SMD" title moves: a package-less title is
    # guessed from these, never from a count that the SMD rule below has just inflated.
    by_family: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    specific: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for ident in idents:
        if ident.form == "chip" and ident.package:
            by_family[ident.family][ident.key] += 1
            if ident.package in _SPECIFIC_SMD_CASES:
                specific[ident.family][ident.package] += 1

    for ident in idents:
        if ident.form != "chip" or ident.package:
            continue
        groups = by_family.get(ident.family)
        if not groups:
            continue
        key, top = groups.most_common(1)[0]
        share = top / sum(groups.values())
        # Every stated package is one specific surface-mount case or the generic "SMD": nothing says otherwise, so a
        # package-less title takes that case (ADM485ARZ: one SOIC title and three "SMD" ones). A family that also has a
        # DIP or TO-220 title is not guessed (74HC574).
        stated = {k.rsplit(":", 1)[1] for k in groups}
        only = stated - {"SMD"}
        if "SMD" in stated and len(only) == 1 and next(iter(only)) in _SPECIFIC_SMD_CASES:
            key = next(k for k in groups if k.endswith(":" + next(iter(only))))
            share = 1.0
        if len(groups) == 1 or share >= dominant_share:
            ident.key = key
            ident.package = key.rsplit(":", 1)[1]
            ident.name = f"{ident.family} · {ident.package}"
            if len(groups) == 1:
                ident.reason += f"; package taken from the only known package of {ident.family}"
            else:
                ident.confidence = min(ident.confidence, 0.6)
                ident.reason += f"; package assumed {ident.package} ({share:.0%} of {ident.family} offers)"
        else:
            ident.confidence = min(ident.confidence, 0.35)
            ident.reason += f"; ambiguous: {ident.family} exists in {len(groups)} packages"

    # A generic "SMD" title joins the family's specific surface-mount package when that one dominates the
    # family's specifically packaged surface-mount offers ("NE555 SMD" next to NE555D in SOIC). A family that also
    # sells TO-252, TO-263, SOT-89 or SOT-223 parts counts them too, so "LM317 SMD" is not guessed to be SOIC.
    for ident in idents:
        if ident.form == "chip" and ident.package == "SMD" and specific.get(ident.family) and not ident.attrs.get("case_word"):
            top, count = specific[ident.family].most_common(1)[0]
            if top in ("SOIC", "TQFP", "QFN", "TSSOP") and count / sum(specific[ident.family].values()) >= dominant_share:
                ident.key, ident.package = f"chip:{ident.family}:{top}", top
                ident.name = f"{ident.family} · {top}"
                ident.reason += f"; generic SMD read as {top} (dominant SMD package of {ident.family})"
    _split_by_spec(idents)


# --- series whose spec decides the part ------------------------------------------------------------------
# (family pattern, spec extractor): a "ZGA12" gear motor of 100 RPM is not the 600 RPM one. A title that states
# no spec keeps the bare series key.
def _size_spec(text: str) -> str:
    for m in re.finditer(r"(\d+)\s*[*x×]\s*(\d+)", text, re.I):
        if (int(m.group(1)), int(m.group(2))) in {(5, 7), (5, 8), (5, 10), (8, 5), (7, 5), (10, 5)}:
            continue  # the character font, not the display size
        return "X".join(str(n) for n in sorted((int(m.group(1)), int(m.group(2)))))
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:اینچ|inch|\")", text, re.I)
    return f"{m.group(1)}IN" if m else ""


def _pin_spec(text: str) -> str:
    pins = re.search(r"(\d+)\s*(?:پین|pin|پایه)", text, re.I)
    pitch = re.search(r"(?<![\d.])(2\.54|3\.5|3\.81|5\.0|5\.08|5|7\.5|7\.62|10\.16)\s*mm\b", text, re.I)
    return (f"{pins.group(1)}PIN" if pins else "") + (f" {pitch.group(1)}MM" if pins and pitch else "")


def _temperature_spec(text: str) -> str:
    deg = re.search(r"(?<![\d.])(\d+)\s*(?:درجه|°|c(?![a-z]))", text, re.I)
    contact = re.search(r"\b(NC|NO)\b", text)
    return " ".join(x for x in ((f"{deg.group(1)}C" if deg else ""), (contact.group(1) if contact else "")) if x)


def _motor_spec(text: str) -> str:
    rpm = re.search(r"(\d+(?:\.\d+)?)\s*(?:rpm|دور)", text, re.I)
    volt = re.search(r"(\d+(?:\.\d+)?)\s*(?:vdc|vac|v|ولت)(?![a-z])", text, re.I)
    return " ".join(x for x in ((f"{volt.group(1)}V" if volt else ""), (f"{rpm.group(1)}RPM" if rpm else "")) if x)


def _servo_spec(text: str) -> str:
    """A servo's rotation and gear material decide the part: 180 and 360 degree, plastic and metal gears."""
    turn = "360" if re.search(r"360|continuous|چرخش کامل|مداوم|پیوسته", text, re.I) else ""
    gear = "METAL" if re.search(r"متال|فلزی|metal", text, re.I) else ""
    # 180 degrees is what a servo is when its title says nothing, so only the other angles name a different part.
    angle = None
    for m in re.finditer(r"(?<![\d.])(90|120|270)\s*(?:°|درجه|deg|d(?![a-z]))", text, re.I):
        # A temperature ("90 درجه سانتیگراد", "90°C", "تا 90 درجه") or a speed ("90 درجه در ثانیه") is not the rotation.
        if re.match(r"\s*(?:سانتی|c(?![a-z])|celsius|در ثانیه|/\s*s\b|per )", text[m.end():], re.I) or re.search(
                r"(?:تا|to|\d\s*[-~–])\s*$", text[:m.start()], re.I):  # "0-90", not the title dash of "13 کیلو - 90"
            continue
        angle = m
        break
    return " ".join(x for x in (turn, f"{angle.group(1)}D" if angle and not turn else "", gear) if x)


_INDUCTOR_VALUE = re.compile(r"(\d+(?:\.\d+)?)\s*(uh|µh|nh|mh|میکرو ?هانری|نانو ?هانری)", re.I)


def _inductor_spec(text: str) -> str:
    """The inductance and case size of an SMD inductor series (CD54, CDRH74R, IN10UH): the series name alone fits many."""
    value = _INDUCTOR_VALUE.search(text)
    unit = {"uh": "UH", "µh": "UH", "میکرو هانری": "UH", "nh": "NH", "نانو هانری": "NH", "mh": "MH"}
    size = re.search(r"(?<!\d)(0603|0805|1008|1206|1210|1812)(?!\d)", text)
    return " ".join(x for x in ((f"{value.group(1)}{unit.get(value.group(2).lower().replace(' ', ''), value.group(2).upper())}" if value else ""),
                                (size.group(1) if size else "")) if x)


_COIL_VOLTAGES = {"3", "5", "6", "9", "12", "18", "24", "48"}


def _coil_spec(text: str) -> str:
    """The relay coil voltage: the first voltage that is one a coil comes in. A contact rating (250VAC, 30VDC) is not."""
    for m in re.finditer(r"(\d+)\s*(?:vdc|vac|v|ولت)(?![a-z])", text, re.I):
        volts = m.group(1).lstrip("0")  # 05VDC is 5V
        if volts in _COIL_VOLTAGES:
            return f"{volts}V"
    return ""


def _dims_spec(text: str) -> str:
    # Units may sit between the numbers (50mm*17mm*6.5mm) and a pack count ("10*20") must not hide the three sides.
    num = r"(\d+(?:\.\d+)?)\s*(?:mm)?"
    m = re.search(rf"{num}\s*[*x×]\s*{num}\s*[*x×]\s*{num}", text, re.I) or re.search(rf"{num}\s*[*x×]\s*{num}", text, re.I)
    # Shops write the same plate both ways round (6.5*17*50 and 50*17*6.5): longest side first.
    return "X".join(f"{float(g):g}" for g in sorted((g for g in m.groups() if g), key=float, reverse=True)) if m else ""


_FA_COUNT_WORDS = {"یک": 1, "دو": 2, "سه": 3, "چهار": 4, "پنج": 5, "شش": 6, "هفت": 7, "هشت": 8, "نه": 9, "ده": 10, "یازده": 11,
                   "دوازده": 12}


def _decimals(text: str) -> str:
    """6,35 and 6٫35 are 6.35, and giga's 0/5 is 0.5 (a lone fraction like 1/4 is left alone)."""
    return re.sub(r"(?<![\d./])0/(?=\d)", "0.", re.sub(r"(?<=\d)[,٫](?=\d)", ".", text))


def _pulley_spec(text: str) -> str:
    """GT2 pulleys: the shaft bore and a smooth idler (no teeth) are different parts of one model code."""
    text = _decimals(text)
    bore = re.search(r"شفت\s*(\d+(?:\.\d+)?)", text)
    smooth = re.search(r"فاقد دندانه|بدون دندانه|smooth", text, re.I)
    idler = re.search(r"هرز ?گرد|idler", text, re.I)
    kind = "SMOOTH" if smooth else ("IDLER" if idler else "")
    return " ".join(x for x in ((f"{float(bore.group(1)):g}MM" if bore else ""), kind) if x)


def _shaft_spec(text: str) -> str:
    length = re.search(r"شفت\s*(\d+(?:\.\d+)?)\s*(?:mm|میلی)", text, re.I)
    coupling = re.search(r"کوپلینگ", text)
    return " ".join(x for x in ((f"{float(length.group(1)):g}MM" if length else ""), ("COUPLING" if coupling else "")) if x)


def _selector_spec(text: str) -> str:
    """RS16 and RS26 selector switches: positions (digits or Persian number words) and poles."""
    pos = re.search(r"(\d+)\s*حالته|(?<![؀-ۿ])(دوازده|یازده|یک|دو|سه|چهار|پنج|شش|هفت|هشت|نه|ده)\s*حالته", text)
    pole = re.search(r"(\d+)\s*پل(?![؀-ۿ])|(?<![؀-ۿ])(تک|یک|دو|سه|چهار)\s*پل(?![؀-ۿ])", text)
    n = (pos.group(1) or str(_FA_COUNT_WORDS[pos.group(2)])) if pos else ""
    poles = (pole.group(1) or str({"تک": 1, **_FA_COUNT_WORDS}[pole.group(2)])) if pole else ""
    # Both or nothing: a title that gives only the positions would split from siblings that also give the poles.
    return f"{n}POS {poles}POLE" if n and poles else ""


def _fuse_spec(text: str) -> str:
    """PTC and glass fuses: the current decides the part. The voltage rating is left out on purpose: shops that omit it
    would otherwise be split from the ones that state it (an 8 A 125 V and an 8 A 250 V fuse share a page)."""
    amp = re.search(r"(?<![\d.])(\d+(?:\.\d+)?)\s*(?:a(?![a-z])|amp|آمپر)", _decimals(text), re.I)
    return f"{float(amp.group(1)):g}A" if amp else ""


def _first(pattern: str, suffix: str):
    return lambda t: (lambda m: f"{m.group(1)}{suffix}" if m else "")(re.search(pattern, t, re.I))


def _relay_spec(text: str) -> str:
    return _coil_spec(text)


_SERIES_SPECS: list[tuple[re.Pattern[str], callable]] = [
    (re.compile(r"^(?:ZG[AB]\d+[A-Z]*|25GA|[A-Z]?\d+KTYZ)$"), _motor_spec),
    (re.compile(r"^KSD-?(?:301|302|9700|01F)$"), _temperature_spec),
    (re.compile(r"^GT2-(?:1\d|[2-9]\d)$"), _pulley_spec),
    (re.compile(r"^RS-365$"), _shaft_spec),
    (re.compile(r"^RS(?:16|26)$"), _selector_spec),
    (re.compile(r"^(?:TRF\d+|61TS)$"), _fuse_spec),
    (re.compile(r"^KF\d{3}R?$"), _pin_spec),
    (re.compile(r"^(?:(?:HJR|JQC|JZC|SRD|HLS6|G2R|G2RL|G5V|G5NB|G5LE|G5Q|G5SB)-[\w-]+|NT7[0-9]|TR5V)$"),
     _relay_spec),
    (re.compile(r"^(?:HD44780|ST7789V|ST7920)$"), _size_spec),
    (re.compile(r"^SCT013$"), _first(r"(\d+)\s*(?:a\b|آمپر)", "A")),  # current clamps of 10, 50 and 100 A
    (re.compile(r"^ER11-A$"), _first(r"(\d+(?:\.\d+)?)\s*(?:میلی|mm)", "MM")),  # collets of 3.175, 5, 6 and 8 mm
    (re.compile(r"^(?:SG90|MG90S?|MG9[0-9]{2}R?|MG995)$"), _servo_spec),
    (re.compile(r"^(?:CD(?:43|54|75|104R?|105)|CDRH(?:74R?|104R?)|IN\d+(?:UH|NH))$"), _inductor_spec),
    (re.compile(r"^PZT[48]$"), _dims_spec),  # piezo plates of different size
]


_RELAY_WORD = re.compile(r"(?<![\u0600-\u06FF])رله(?![\u0600-\u06FF])|\brelay\b", re.I)
_RELAY_NOT = re.compile(r"سوکت|socket|پایه رله|\bbase\b|ماژول|module|ریلی ?برد|\bkit\b", re.I)


def _series_spec(family: str, text: str) -> str | None:
    """The spec string for a known series ('' when the title states none), or None when the family is not a series."""
    for pattern, spec in _SERIES_SPECS:
        if pattern.match(family):
            out = spec(re.sub(re.escape(family), " ", text, flags=re.I))
            if not out and spec is _relay_spec:
                # The voltage may be only in the model's own suffix (HJR-4102-L-05V, G2R-1-24VDC).
                m = re.search(r"-(\d+)V(?:DC|AC)?$", family, re.I)
                out = _coil_spec(f"{m.group(1)}V") if m else ""
            return out
    return None


# --- entry point ------------------------------------------------------------------------------
# 1N4001-1N4007, 1N5819 and the like are axial through-hole diodes unless the title names a surface-mount case.
# A W, WS or HW suffix (1N4148W, 1N5819WS, 1N5819HW) is the SOD-123/323 surface-mount version: not matched here.
_AXIAL_DIODE = re.compile(r"^1N\d{3,4}[A-VX-Z]?$")
_SMD_DIODE = re.compile(
    r"\bSMD\b|\bSMT\b|\bSMA\b|\bSMB\b|DO-?214|\bSOD-?\d+|\bSOT-?23|\bM7\b|\bMELF\b|\bLL-?34\b|\b(?:0603|0805|1206)\b"
    r"|اس ام دی", re.I)


_SMD_TITLE = re.compile(r"\bsmd\b|\bsmt\b|اس ام دی|\b(?:SO|SOP|SOIC|SSOP|TSSOP|MSOP|QFN|TQFP|LQFP|SOT-?\d+|SMA|SMB|SMC)-?\d*\b|\bDO-?214", re.I)
_THT_TITLE = re.compile(r"\bdip-?\d*\b|\btht\b|\bto-?92\b|\bto-?220\b|\bdo-?41\b|\baxial\b|سوزنی|پایه دار", re.I)


def _identify_base(title: str, mpn: str, package: str, category: str = "") -> Identity:
    mpn = _pick_mpn(title, mpn)
    title_pkg = package or detect_package(title, mpn)
    if package in ("DIP", "THT", "TO-92", "TO-220", "AXIAL") and _SMD_TITLE.search(title) and not _THT_TITLE.search(title):
        # roboeq files "MAX232 SMD" under DIP; the title names the case the buyer gets.
        named = detect_package(title, mpn)
        title_pkg = named if named and named not in ("DIP", "THT") else "SMD"
    if package == "SMD":
        # A shop's generic "SMD" package field is weaker than a specific case named in the title ("پکیج SOT-223").
        named = detect_package(title, mpn)
        if named in _SPECIFIC_SMD_CASES:
            title_pkg = named
    form, form_reason = detect_form(title, category, title_pkg)

    if form == "board":
        model, attrs, conf, reason = board_identity(title)
        if model:
            return Identity("board", f"board:{model}", model, model, "", conf, f"{form_reason}; {reason}", attrs)
        # "مبدل CH340" on a dev board is its USB-serial bridge, not a converter board ("برد توسعه WEMOS ... و مبدل CH340").
        module_text = _USB_BRIDGE_WORD.sub(" ", clean_text(title))
        if _ESP_SIDE_PRODUCT.search(module_text):  # a helper or control board for an ESP32 module is not a module
            name = title_key_text(title)
            return Identity("board", f"board:{name.lower()}", name, "", "", 0.3,
                            f"{form_reason}; {reason}; product built around an ESP32, kept apart by title", attrs)
        if _MODULE.search(module_text) or re.search(r"شارژ|charger", module_text, re.I):
            # "برد کاهنده ولتاژ LM2596", "برد ماژول شارژ TP4056": a converter or charger board is a module
            form, form_reason = "module", "converter/charger board without a dev-board model"
        else:
            # A board whose model is not known never falls back to its chip's group ("برد توسعه STM32F103C8"
            # is not the STM32F103C8 chip). It keeps its own title key, like an unnamed module.
            name = title_key_text(title)
            return Identity("board", f"board:{name.lower()}", name, _clean_mpn(mpn) if mpn else "", "", 0.3,
                            f"{form_reason}; {reason}; kept apart by title", attrs)
    if form == "accessory":
        name = title_key_text(title)
        return Identity("accessory", f"accessory:{name.lower()}", name, "", "", 0.5, form_reason, {})
    if form == "module":
        name, conf, reason = module_identity(title, mpn)
        if name:
            key = f"module:{name.upper()}"
            if not mpn:  # no chip named: never merge with other unnamed modules of the same kind
                key += ":" + title_key_text(title).lower()
            return Identity("module", key, name, _clean_mpn(mpn) if mpn else "", "", conf,
                            f"{form_reason}; {reason}", {})
    if form == "passive" and _FILTER.search(clean_text(title)):
        name = title_key_text(title)
        return Identity("unknown", f"unknown:{name.lower()}", name, "", title_pkg, 0.3,
                        f"{form_reason}; a line/EMI filter, not a plain capacitor", {})
    if form == "passive":
        name, conf, reason = passive_identity(title, title_pkg)
        if name:
            return Identity("passive", f"passive:{name.lower()}", name, name.split(" ")[0], title_pkg, conf,
                            f"{form_reason}; {reason}", {})
    if mpn:
        family, pkg, conf, reason = chip_identity(mpn, title_pkg, title)
        series = _series_spec(family, clean_text(title))
        if series is None and _RELAY_WORD.search(title) and not _RELAY_NOT.search(title):
            coil = _coil_spec(re.sub(re.escape(family), " ", clean_text(title), flags=re.I))
            series = coil or None
        if series is not None:
            # A series whose spec decides the part (gear motor speed, thermoswitch temperature, terminal pin count):
            # the spec joins the family, and a package word ("قابلمه" = pot can) is not a semiconductor package.
            family, pkg, reason = (f"{family} {series}" if series else family), "", reason + "; series keyed with its spec"
        if _AXIAL_DIODE.match(family):
            # 1N4007 sold as "DIP", "DO-41" or with no package is one through-hole axial part; only an SMD
            # marker (M7, SMA, DO-214, SOD-123) makes it the surface-mount part.
            smd = pkg in _SMD_FAMILY or _SMD_DIODE.search(clean_text(title))
            pkg, reason = ("SMD" if smd else "THT"), reason + "; axial diode: through-hole unless the title says SMD"
        # TO-252 (DPAK) has its own footprint: AMS1117 in TO-252 is not the SOT-223 part.
        pkg_key = "SMD" if pkg in _SMD_FAMILY and pkg not in ("SOIC", "TQFP", "QFN", "TO-252") else pkg
        name = f"{family} · {pkg}" if pkg else family
        attrs = {"case_word": "SS"} if re.search(r"\b(?:[TVQ]?SSOP|MSOP|QSOP)\b|(?<![A-Za-z0-9])SS(?![A-Za-z0-9])", clean_text(title)) else {}
        return Identity("chip", f"chip:{family}:{pkg_key}", name, family, pkg, conf if pkg else conf - 0.15,
                        f"{form_reason}; {reason}", attrs)
    name = title_key_text(title)
    return Identity("unknown", f"unknown:{name.lower()}", name, "", title_pkg, 0.1, "no part number and no rule matched", {})


# --- a spec the title states and the key does not hold ------------------------------------------------------------
# Model codes (a relay "HF7520", a thermostat "XH-W3002", a gear motor "3L20", a receiver "RXB6") are shared by variants
# that differ in coil or supply voltage, speed, frequency, display size, current, channels or pin count. When the offers
# of one page state different single values of the same spec, the page is split by that spec; an offer that states
# none stays on the bare page (nothing is guessed). A range ("3-32V") or two values in one title count as not stated.
_SPEC_CLASSES = {
    "V": r"(\d+(?:\.\d+)?)\s*\+?\s*(?:vdc|vac|v|ولت)(?![a-z])",
    "RPM": r"(\d+(?:\.\d+)?)\s*(?:rpm|دور)",
    "MHZ": r"(\d+(?:\.\d+)?)\s*(?:mhz|مگا ?هرتز)",
    "IN": r"(\d+(?:\.\d+)?)\s*(?:inch|اینچ|\")",
    "A": r"(?<![\w.])(\d+(?:\.\d+)?)\s*(?:amp|آمپر|a)(?![a-z\d])",
    "KV": r"(\d+)\s*kv(?![a-z])",
    "CH": r"(?<![A-Za-z\d.])(\d+)\s*(?:channels?|کانال|ch)(?![a-z\d])",
    "PIN": r"(\d+)\s*(?:pins?|پین|پایه)(?![a-z])",
    "UH": r"(\d+(?:\.\d+)?)\s*(?:uh|µh)(?![a-z])",
    "ML": r"(\d+(?:\.\d+)?)\s*(?:ml|میلی ?لیتر)(?![a-z])",
    "PX": r"(?<![\w.])(\d+)\s*(?:pixels?|پیکسل|led|ال ?ای ?دی)(?![a-z])",
    # wire diameter, only on solder wire; giga writes 0.8 as 0/8, others as 0,8 or 0٫8
    "MM": r"(?<![\w.])(0/\d+|\d+(?:[.,٫]\d+)?)\s*(?:mm|میلی ?متر|میلیمتر)(?![a-z])",
}
_ROCKER = re.compile(r"راکر|rocker", re.I)
_SOLDER_WIRE = re.compile(r"سیم لحیم|solder wire|solder-wire", re.I)
_NUM_WORDS = {"یک": 1, "دو": 2, "سه": 3, "چهار": 4, "پنج": 5, "شش": 6, "هشت": 8}
_NUM_WORD_CHANNEL = re.compile(r"(?<![؀-ۿ])(یک|دو|سه|چهار|پنج|شش|هشت)\s*کانال(?:ه)?")
_LCD_SIZE = re.compile(r"(lcd|tft|oled|ips)\s*[“”\"']?\s*(\d(?:\.\d{1,2})?)(?![\d.]|\s*[x*×])", re.I)
_RATED_BY_PIXELS = re.compile(r"ws28\d\d|ws2811|neopixel|sk6812|رینگ|\bring\b", re.I)
_SPEC_COMPILED = {name: re.compile(pattern, re.I) for name, pattern in _SPEC_CLASSES.items()}
# Variant words: each class has two or more spellings that name different parts of one model code.
_WORD_CLASSES = {
    "MALE": [("MALE", r"(?<![a-z])male(?![a-z])|\bنر\b|نری|نرو"), ("FEMALE", r"female|مادگی|\bماده\b"),
             ("SET", r"complete ?set|compelete ?set|ست کامل")],  # a male-and-female pair is neither single gender
    "ANGLE": [("RIGHT-ANGLE", r"right[- ]?angle|خوابیده|زاویه ?دار|\bra\b"), ("STRAIGHT", r"straight|ایستاده|عمودی")],
    "SWITCH": [("MOMENTARY", r"momentary|لحظه ?ای|بدون قفل"), ("LATCHING", r"latching|self-?lock|قفل ?شو|قفل دار")],
    "TOUCH": [("TOUCH", r"(?<!non-)(?<!non )\btouch\b|لمسی"), ("NO-TOUCH", r"non-?touch|بدون ?تاچ|بدون لمسی")],
    "PORT": [("DUAL-PORT", r"dual ?port|double ?port|دو ?پورت|2 ?port")],
    "NOIR": [("NOIR", r"\bnoir\b")],
    "WIDE": [("WIDE", r"\bwide\b|واید")],
    "IFACE": [("I2C", r"\bi2c\b|\biic\b"), ("SPI", r"\bspi\b")],
    "SHAPE": [("RING", r"\bring\b|رینگ"), ("STRIP", r"\bstrip\b|نواری|استریپ"), ("MATRIX", r"matrix|ماتریس"),
              ("SQUARE", r"مربع|\bsquare\b")],
    "MSHAFT": [("1-SHAFT", r"تک ?شفت|single ?shaft|one ?shaft"), ("2-SHAFT", r"دو ?شفت|2 ?شفت|double ?shaft|dual ?shaft|two ?shaft")],
    "CONTACT": [("TOP", r"\bup\b|\btop\b"), ("BOTTOM", r"\bdown\b|\bbottom\b")],
    "CASE": [("SMA", r"\bsma\b|do-?214ac"), ("SMB", r"\bsmb\b|do-?214aa"), ("SMC", r"\bsmc\b|do-?214ab"),
             ("DO-15", r"\bdo-?15\b"), ("DO-201", r"do-?201"),
             ("METAL-CAN", r"\bto-?18\b|\bto-?39\b|metal can|(?:ترانزیستور|transistor|\b(?:2N|BC|BF|2SC|2SA)\d+).*فلزی|فلزی.*(?:ترانزیستور|transistor|\b(?:2N|BC|BF|2SC|2SA)\d+)")],
    "SHAFT": [("DUAL", r"دوبل|\bdual\b"),("SINGLE", r"(?<![؀-ۿ])تک(?![؀-ۿ])|\bsingle\b")],
}
_WORD_COMPILED = {cls: [(v, re.compile(p, re.I)) for v, p in opts] for cls, opts in _WORD_CLASSES.items()}
_HEADER_WORDS = re.compile(r"header|هدر|کانکتور|connector|terminal|ترمینال|pin ?header", re.I)
_CABLE_WORDS = re.compile(r"کابل|cable|\brail\b|ریل|سیم|\bwire\b|فلت|\bflat\b|\bcord\b", re.I)
_RATED_BY_OHMS = re.compile(r"پتانسیومتر|ولوم|potentiometer|ترمیستور|\bntc\b|\bptc\b|thermistor|\bpot\b", re.I)
_OHM_VALUE = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(k|m|کیلو|مگا)?\s*(?:ohm|اهم|Ω)|(?<![\w.])(\d+(?:\.\d+)?)\s*(k|m)(?![a-z\d])", re.I)


# A voltage or current is the defining spec of an actuator or appliance (relay coil, motor, thermostat supply), but for
# a diode, a regulator module or a charger it is a rating or a range of the same part.
_RATED_BY_VOLTS = re.compile(
    r"رله|\brelay\b|موتور|\bmotor\b|ترموستات|thermostat|پمپ|\bpump\b|(?<![؀-ۿ])فن(?![؀-ۿ])|\bfan\b"
    r"|آداپتور|adapter|adaptor|منبع تغذیه|power supply|سروو|servo|acs712|سنسور جریان|\bssr\b"
    r"|\b(?:JQX|JQC|JZC|SRD|HLS|HRM|HRS|HCP|HJQ|HJR|HF\d|NT\d|JRC|MAH|G\dR|G\dV|G\dNB|STC|XH-W|TF2|FA05)", re.I)
# A fixed-output regulator or reference chip is its output voltage; a regulator MODULE quotes input and output ranges.
_RATED_BY_VOLTS_CHIP = re.compile(r"رگولاتور|regulator|رفرنس|reference|\b(?:LD1117|LM336|LM2594|LM2576|LM2596|KA336)", re.I)


# A current is the spec of a sensor or a solid-state relay; for a relay or a motor it is a contact or load rating that shops
# round differently. A frequency is the spec of a radio part or an oscillator, not of a microcontroller board.
_RATED_BY_AMPS = re.compile(r"acs712|سنسور جریان|current sensor|\bssr\b|ماژول جریان", re.I)
_RATED_BY_FREQ = re.compile(
    r"گیرنده|فرستنده|ریموت|\bremote\b|receiver|transmitter|\brf\b|rfm\d|lora|sx127|cc1101|si4432|nrf|ev1527|wireless|بی ?سیم"
    r"|اسیلاتور|oscillator", re.I)


def _in_model_token(text: str, start: int) -> bool:
    """True when the match sits inside a hyphenated model code that starts with a letter (G5NB-1A-E): not a spec."""
    left = text.rfind(" ", 0, start) + 1
    right = text.find(" ", start)
    token = text[left: right if right >= 0 else len(text)]
    return bool(re.match(r"[A-Za-z][A-Za-z\d]*-", token))


def _spec_signature(text: str, form: str = "chip") -> dict:
    out = {}
    text = _LCD_SIZE.sub(r"\1 \2 inch", text)  # 'LCD 2.4' is a 2.4 inch panel
    text = _NUM_WORD_CHANNEL.sub(lambda m: f"{_NUM_WORDS[m.group(1)]} channel", text)
    for name, pattern in _SPEC_COMPILED.items():
        if name == "PX" and not _RATED_BY_PIXELS.search(text):
            continue
        if name == "MM" and not _SOLDER_WIRE.search(text):
            continue
        if name == "V" and not (_RATED_BY_VOLTS.search(text) or (form == "chip" and _RATED_BY_VOLTS_CHIP.search(text))):
            continue
        if name == "A" and not _RATED_BY_AMPS.search(text):
            continue
        if name == "MHZ" and not _RATED_BY_FREQ.search(text):
            continue
        values = set()
        ranged = False
        for m in pattern.finditer(text):
            if _in_model_token(text, m.start()) or text[max(0, m.start() - 1):m.start()] == "+":
                continue
            # A range is "12-24V" or "12V-24V", not "12V-2C-10A" (a voltage, a contact form and a current).
            if re.search(r"\d\s*[-~–/]\s*$", text[:m.start()]) or re.match(
                    r"\s*[-~–]\s*\d+(?:\.\d+)?\s*(?:vdc|vac|v|ولت|a|mhz|inch|اینچ)(?![a-z])", text[m.end():], re.I):
                ranged = True
            number = re.sub(r"\s+", "", m.group(1)).lower()
            if name == "MM":
                number = number.replace(",", ".").replace("٫", ".").replace("/", ".")
            try:
                number = f"{float(number):g}"
            except ValueError:  # 2x25 (a stereo pair)
                pass
            values.add(number)
        if len(values) == 1 and not ranged:
            out[name] = next(iter(values))
    if _HEADER_WORDS.search(text):
        pitch = {f"{float(m.group(1)):g}" for m in re.finditer(
            r"(?<![\d.])(1\.27|2\.54|3\.5|3\.81|5\.08|5\.0|7\.5|7\.62)\s*(?:mm|میلی)", text, re.I)}
        if len(pitch) == 1:
            out["PITCH"] = next(iter(pitch)) + "MM"
        matrix = {f"{m.group(1)}X{m.group(2)}" for m in re.finditer(r"(?<![\d.])([12])\s*[x*×]\s*(\d{1,2})(?![\d.])", text, re.I)}
        if len(matrix) == 1:
            out["MATRIX"] = next(iter(matrix))
    if _ROCKER.search(text):
        rtext = _decimals(text)  # local: the rest of the signature reads the title as written
        # Rocker switches (KCD series): round diameter, body size (written either way round) and current.
        found = {"RDIA": {f"D{float(m.group(1)):g}" for m in re.finditer(r"قطر\s*(\d+(?:\.\d+)?)", rtext)},
                 "RSIZE": {"X".join(f"{n:g}" for n in sorted((float(m.group(1)), float(m.group(2)))))
                           for m in re.finditer(r"(?<![\d.])(\d+(?:\.\d+)?)\s*[*x×]\s*(\d+(?:\.\d+)?)(?![\d.])", rtext, re.I)},
                 # A title that quotes a voltage gives a dual rating (6A 250V, 10A 125V), not the switch's one current.
                 "RAMP": {f"{float(m.group(1)):g}A"
                          for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(?:a(?![a-z])|amp|آمپر)", rtext, re.I)}
                 if not re.search(r"(?<![\w.])\d+(?:\.\d+)?\s*(?:vdc|vac|v|ولت)(?![a-z])", rtext, re.I) else set()}
        for name, values in found.items():
            if len(values) == 1:
                out[name] = next(iter(values))
    if _CABLE_WORDS.search(text):
        lengths = set()
        for m in re.finditer(r"(?<![\d.])(\d+(?:\.\d+)?)\s*(cm|سانتی ?متر|m|متر)(?![a-z])", text, re.I):
            factor = 1 if m.group(2).lower().startswith(("cm", "سانتی")) else 100
            lengths.add(f"{float(m.group(1)) * factor:g}")
        if len(lengths) == 1:
            out["LEN"] = next(iter(lengths)) + "CM"
    for cls, options in _WORD_COMPILED.items():
        if cls == "SHAFT" and not _RATED_BY_OHMS.search(text):  # single and dual are spec words for pots only
            continue
        hits = [value for value, pattern in options if pattern.search(text)]
        if "SET" in hits:  # "Complete Set (نرو ماده)" names both genders because it is the pair
            hits = ["SET"]
        if len(hits) == 1:
            out[cls] = hits[0]
    if _RATED_BY_OHMS.search(text):
        values = set()
        for m in _OHM_VALUE.finditer(text):
            number, unit = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
            unit = {"کیلو": "k", "مگا": "m"}.get((unit or "").lower(), (unit or "").lower())
            values.add(f"{float(number):g}{unit}")
        if len(values) == 1:
            out["OHM"] = next(iter(values))
    return out


def identify(title: str, mpn: str, package: str, category: str = "") -> Identity:
    ident = _identify_base(title, mpn, package, category)
    if ident.form in ("chip", "module", "board"):
        spec = _spec_signature(clean_text(title), ident.form)
        if spec:
            ident.attrs = {**ident.attrs, "spec": spec}
    return ident


_DEVIATIONS = {"DUAL", "2-SHAFT", "METAL-CAN", "RIGHT-ANGLE", "LATCHING", "DUAL-PORT", "NOIR", "WIDE", "RING", "MATRIX"}
_SPEC_WORD_KEYS = set(_WORD_CLASSES) | {"PITCH", "MATRIX", "LEN", "RDIA", "RSIZE", "RAMP"}


def _split_by_spec(idents: list[Identity]) -> None:
    import collections

    by_key: dict[str, list[Identity]] = collections.defaultdict(list)
    for ident in idents:
        if ident.form in ("chip", "module", "board"):
            by_key[ident.key].append(ident)
    for key, members in by_key.items():
        if len(members) < 2:
            continue
        splitting = []
        for name in list(_SPEC_CLASSES) + list(_WORD_CLASSES) + ["OHM", "PITCH", "MATRIX", "LEN", "RDIA", "RSIZE", "RAMP"]:
            values = {m.attrs["spec"][name] for m in members if name in m.attrs.get("spec", {})}
            if values & _DEVIATIONS and any(name not in m.attrs.get("spec", {}) for m in members):
                # Only some offers say METAL, DUAL, 2-SHAFT or TO-18: the others are the plain part.
                splitting.append(name)
                continue
            if name == "IN" and len(values) == 2:
                low, high = sorted(float(v) for v in values)
                if low == int(low) and high - low <= 0.25:  # "2 inch" is how some shops write 2.2
                    continue
            if len(values) >= 2:
                splitting.append(name)
        if not splitting:
            continue
        for m in members:
            spec = m.attrs.get("spec", {})
            suffix = " ".join((spec[name] if name in _SPEC_WORD_KEYS else f"{spec[name]}{name}") for name in splitting if name in spec)
            if not suffix:
                continue
            parts = m.key.split(":", 2)
            if len(parts) < 2:
                continue
            parts[1] = f"{parts[1]} {suffix}"
            m.key = ":".join(parts)
            m.name = f"{m.name} {suffix}"
            if m.family:
                m.family = f"{m.family} {suffix}"
            m.reason += f"; title states {suffix} while other offers of the page state another value"
