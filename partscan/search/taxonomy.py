"""One category tree for every shop's parts, derived from the canonical part (family + form), not from the
shops' own category names, which disagree with each other."""

from __future__ import annotations

import re

# (slug, Persian name, rule). First match wins; order matters (specific before general).
CATEGORIES: list[tuple[str, str]] = [
    ("mcu", "میکروکنترلر"),
    ("power-ic", "رگولاتور و آی‌سی تغذیه"),
    ("analog", "تایمر، آپ‌امپ و آنالوگ"),
    ("logic", "آی‌سی منطقی"),
    ("driver", "درایور و آی‌سی واسط"),
    ("transistor", "ترانزیستور، ماسفت و تریاک"),
    ("diode", "دیود و پل دیود"),
    ("opto", "اپتوکوپلر"),
    ("sensor", "سنسور و ماژول سنسور"),
    ("power-module", "ماژول تغذیه و شارژ"),
    ("module", "سایر ماژول‌ها"),
    ("board", "برد توسعه"),
    ("resistor", "مقاومت"),
    ("capacitor", "خازن"),
    ("passive", "کریستال و سایر پسیوها"),
    ("ic", "سایر آی‌سی‌ها"),
    ("accessory", "لوازم جانبی"),
    ("other", "سایر"),
]
NAMES = dict(CATEGORIES)

_CHIP_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("mcu", re.compile(r"^(ATMEGA|ATTINY|ATXMEGA|AT89|STM32|STM8|PIC\d|DSPIC|ESP32|ESP8266|ESP-|RP2040|GD32|CH32)")),
    ("power-ic", re.compile(r"^(7[89]\d\d$|LM31[17]|LM337|AMS1117|LM1117|LD1117|LM25\d\d|LM2576|XL\d{4}|MP\d{4}|MT3608|TL431|TP4056|DW01|LM78|LM79|TPS|LT\d|LTC|TNY|TOP\d|VIPER|UC38|IR2\d{3})")),
    ("analog", re.compile(r"^(555|556|LM358|LM324|LM393|LM339|LM741|LM386|TL0[78]\d|NE553|OP0|OPA|LF35|TDA|TBA|PAM|LM4\d|AD\d|INA)")),
    ("logic", re.compile(r"^(74|4\d{3}$|CD4|HEF4)")),
    ("driver", re.compile(r"^(ULN|L29[38]|L6\d{3}|DRV|A49|MAX(232|485|3232|7219)|CH340|CP210|FT232|PCF85|DS1307|DS3231|24C|AT24|W25Q|SN75|TB6)")),
    ("transistor", re.compile(r"^(2N\d|2SA|2SC|2SD|BC\d|BD\d|TIP\d|MJE|IRF|IRL|IRG|BUZ|BS1|BT1|BTA|BTB|MAC97|FQP|STP|IXF|SS8|S90|A10|C18|D88)")),
    ("diode", re.compile(r"^(1N\d|UF\d|FR\d|SS\d|BZX|BZV|KBP|GBU|KBU|DB10|MB\d|SR\d|HER|BYV|MUR|1SMA|SMBJ|P6KE)")),
    ("opto", re.compile(r"^(PC8|MOC|TLP|6N1|EL8|LTV)")),
    ("sensor", re.compile(r"^(DHT|DS18B|LM35|BMP|BME|MPU|HC-SR|HCSR|MQ-?\d|ACS7|HX711|MAX3010|TCS|BH1750|VL53|ADXL|HMC)")),
]
_MODULE_SENSOR = re.compile(r"SENSOR|DHT|BMP|BME|MPU|HC-?SR|MQ-?\d|DS18B|ACS7|HX711|MAX3010|TCS|BH1750|VL53|ADXL|ULTRASONIC|PIR", re.I)
_MODULE_POWER = re.compile(r"BUCK|BOOST|CHARGER|LM25|XL\d|MP15|MT3608|TP4056|STEP", re.I)


def category(form: str, family: str, name: str) -> str:
    fam = (family or "").upper()
    if form == "board":
        return "board"
    if form == "module":
        if _MODULE_SENSOR.search(name) or _MODULE_SENSOR.search(fam):
            return "sensor"
        if _MODULE_POWER.search(name) or _MODULE_POWER.search(fam):
            return "power-module"
        return "module"
    if form == "passive":
        low = name.lower()
        if low.startswith("resistor"):
            return "resistor"
        if low.startswith("capacitor"):
            return "capacitor"
        return "passive"
    if form == "accessory":
        return "accessory"
    if form == "chip":
        for slug, rule in _CHIP_RULES:
            if rule.match(fam):
                return slug
        return "ic"
    return "other"
