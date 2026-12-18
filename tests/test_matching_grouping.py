"""Grouping rules that keep different products out of one part page.

Each title below is a real listing title (or the exact wording quoted in
docs/reports/2026-12-18-grouping-audit.md) for one kind of defect found in the audit. The tests run the
matcher on titles only; no snapshot or shop is needed.
"""

import pytest

from partscan.matching.canon import identify, resolve_packages
from partscan.matching.evaluate import our_sample_titles
from partscan.normalize import is_spec_token
from partscan.search.index import outlier_flags


def key(title: str, mpn: str = "", package: str = "", category: str = "") -> str:
    return identify(title, mpn, package, category).key


# --- Arduino Mega 2560: variants that are other products -----------------------------------------
MEGA = "board:Arduino Mega 2560"


@pytest.mark.parametrize("title", [
    "برد آردوینو Arduino MEGA2560 R3",
    "برد آردوینو مدل Mega 2560 R3",
    "ماژول آردوينو مگا ARDUINO MEGA2560 R3",
    "ARDUINO MEGA",  # bare listing: the only Mega in production is the 2560
])
def test_genuine_mega_2560_stays_one_part(title):
    assert key(title) == MEGA


@pytest.mark.parametrize("title, expected", [
    ("ARDUINO MEGA 2560 ADK", "board:Arduino Mega ADK"),
    ("برد آردوینو Arduino MWC MEGA2560", "board:MultiWii MWC flight controller"),
    ("برد آردوینو مدل MEGA2560+WIFI R3", "board:Arduino Mega 2560 + WiFi (ESP8266)"),
    ("برد آردوینو Mega 2560 WIFI با پردازنده ATmega2560 و ESP8266", "board:Arduino Mega 2560 + WiFi (ESP8266)"),
    ("برد آردوینو Mega 2560 Pro Mini", "board:Arduino Mega 2560 Pro Mini"),
    ("برد آردوینو Mega 2560 Pro Mini - بسته 5 عددی", "board:Arduino Mega 2560 Pro Mini"),
])
def test_mega_variants_get_their_own_part(title, expected):
    assert key(title) == expected


@pytest.mark.parametrize("title", [
    "نمایشگر LCD رنگی 3.2 اینچ آردوینو Mega",
    "نمایشگر لمسی 3.5 اینج مناسب آردینو 3.5INCH TFT FOR ARDUINO UNO",
    "شیلد نمایشگر رنگی آردوینو Mega سایز ۳٫۲ اینچ با تاچ",
])
def test_display_made_for_a_board_is_not_the_board(title):
    assert identify(title, "", "", "").form == "accessory"


# --- Other board families ------------------------------------------------------------------------
@pytest.mark.parametrize("title, expected", [
    ("Arduino WiFi R3 ATmega328P+ESP8266", "board:Arduino Uno WiFi (ESP8266)"),
    ("برد آردوینو نانو مدل V3.0 با رابط USB Type-C", "board:Arduino Nano"),
    ("برد آردوینو نانو ESP32", "board:Arduino Nano ESP32/33"),
    ("ARDUINO Pro Mini-5v", "board:Arduino Pro Mini 5V"),
    ("برد آردوینو پرومینی مدل 3.3 ولت", "board:Arduino Pro Mini 3.3V"),
    ("آردوینو پرو میکرو مدل Type-C", "board:Arduino Pro Micro"),
    ("آردوینو پرو مینی LGT8F328P MINI EVB", "board:LGT8F328P Pro Mini EVB"),
    ("برد آردوینو لئوناردو مدل R3 با کابل", "board:Arduino Leonardo"),
    ("برد آردوینو مدل Due R3", "board:Arduino Due"),
    ("برد آردوینو مدل LilyPad 328 با پردازنده Atmega328P", "board:Arduino LilyPad"),
    ("برد دیجی اسپارک Digispark USB", "board:Digispark ATtiny85"),
    ("برد آردوینو ATTINY85 با پورت میکرو USB", "board:Digispark ATtiny85"),
])
def test_board_models(title, expected):
    assert key(title) == expected


# --- Kind 1: boards, modules and kits never land in a chip group ---------------------------------
@pytest.mark.parametrize("title, chip_key", [
    ("برد توسعه STM32F103C8", "chip:STM32F103C8:"),
    ("هدربرد STM32F103C8T6", "chip:STM32F103C8:LQFP"),
    ("برد توسعه STM32F405RGT6", "chip:STM32F405RGT6:"),
    ("برد SIM800C", "chip:SIM800C:"),
    ("برد آردوینو مدل LilyPad 328 با پردازنده Atmega328P", "chip:ATMEGA328P:"),
    ("کیت آمپلی فایر TDA7297", "chip:TDA7297:"),
    ("کیت ربات AT89S51", "chip:AT89S51:DIP"),
    ("برد پری آمپلی فایر حرفه ای NE5532", "chip:NE5532:"),
])
def test_board_or_kit_never_takes_a_chip_key(title, chip_key):
    ident = identify(title, "", "", "")
    assert ident.form in ("board", "accessory", "module")
    assert not ident.key.startswith("chip:"), ident.key


def test_unrecognized_boards_do_not_merge_with_each_other():
    a = key("برد توسعه STM32F103C8 مدل BlueWave")
    b = key("برد توسعه STM32F103C8 مدل BLUEMCU")
    assert a.startswith("board:") and b.startswith("board:") and a != b


def test_dev_kit_is_still_a_board_and_chip_still_a_chip():
    assert identify("برد ESP WROOM 32 ا ESP-WROOM-32 Development Kit", "", "", "").form == "board"
    assert key("میکروکنترلر STM32F103C8T6") == "chip:STM32F103C8:LQFP"
    assert key("ATTINY85-20PU") == "chip:ATTINY85:DIP"


def test_charger_board_is_a_module():
    assert key("برد ماژل شارژ TP4056") == "module:TP4056 CHARGER"


# --- Kind 2: package families --------------------------------------------------------------------
def test_to3_metal_can_regulator_is_not_to220():
    assert key("رگولاتور 7805 قابلمه ای") == "chip:7805:TO-3"
    assert key("رگولاتور قابلمه ای 5 ولت 7805K") == "chip:7805:TO-3"
    assert key("رگولاتور L7805CV TO-220") == "chip:7805:TO-220"
    assert key("L7805CV") == "chip:7805:TO-220"


def test_lm317k_is_to3_and_to252_is_its_own_footprint():
    assert key("رگولاتور LM317K") == "chip:LM317:TO-3"
    assert key("LM317K پکیج TO-252") == "chip:LM317:TO-252"
    assert key("LM317T") == "chip:LM317:TO-220"
    assert key("AMS1117-3.3 پکیج TO-252") == "chip:AMS1117-3.3:TO-252"
    assert key("رگولاتور AMS1117-3.3 SMD") == "chip:AMS1117-3.3:SMD"
    assert key("ترانزیستور BC847 SOT-23") == "chip:BC847:SMD"  # other SMD packages keep one group


def test_to3_package_word_does_not_hit_to3p_or_to39():
    from partscan.normalize import package
    assert package("ترانزیستور 2SC5200 TO-3P") != "TO-3"
    assert package("LM118H TO-39") != "TO-3"


def test_package_less_metal_can_does_not_take_the_smd_package():
    idents = [identify(t, "", "", "") for t in ("LM317K پکیج TO-252", "رگولاتور LM317K", "LM317K")]
    resolve_packages(idents)
    assert [i.key for i in idents] == ["chip:LM317:TO-252", "chip:LM317:TO-3", "chip:LM317:TO-3"]


# --- Kind 3: passives keep type, rating and mount ------------------------------------------------
def test_capacitor_voltage_class_dielectric_and_mount_split():
    keys = {
        key("خازن عدسی 10nF 1KV"),
        key("خازن 10 نانو فاراد SMD 0805"),
        key("خازن مایلار 10nF 100V"),
        key("خازن پلی استر 10nF 100V"),
        key("خازن 10nF 50V"),
    }
    assert keys == {
        "passive:capacitor ceramic 10nf 1kv",
        "passive:capacitor 10nf 0805",
        "passive:capacitor mylar 10nf 100v",
        "passive:capacitor polyester 10nf 100v",
        "passive:capacitor 10nf 50v",
    }


def test_same_capacitor_written_two_ways_is_one_part():
    assert key("خازن سرامیکی 100nF 50V") == key("خازن عدسی 100 نانو فاراد 50 ولت")


def test_emi_filter_is_not_a_capacitor():
    ident = identify("فیلتر EMI خازنی 10nF", "", "", "")
    assert not ident.key.startswith("passive:capacitor")


# --- Kind 4a: values and sizes are never part numbers --------------------------------------------
@pytest.mark.parametrize("token", ["220VAC", "20X20MM", "30X30MM", "7X5MM", "150UH", "12VDC", "1KV"])
def test_spec_tokens_are_not_part_numbers(token):
    assert is_spec_token(token)
    assert not key(f"محصول {token}", mpn=token).startswith(f"chip:{token}:")


@pytest.mark.parametrize("token", ["LM7805", "NE555P", "ATMEGA328P-PU", "IRF540N", "555"])
def test_real_part_numbers_are_not_spec_tokens(token):
    assert not is_spec_token(token)


# --- Kind 4b: outlier flag basis -----------------------------------------------------------------
def test_outliers_flagged_when_few_offers_are_in_stock():
    # Six listings, one in stock: the median of all priced offers is the basis.
    items = [(1, 30_000, 1), (2, 25_300, 0), (3, 40_000, 0), (4, 95_000, 0), (5, 387_000, 0), (6, 562_000, 0)]
    assert outlier_flags(items) == [("too_high", 6)]  # median 67,500: 562,000 > 6x, 387,000 is not


def test_outlier_basis_is_in_stock_when_there_are_enough():
    items = [(1, 100, 1), (2, 110, 1), (3, 120, 1), (4, 130, 1), (5, 2_000, 0), (6, 10, 0)]
    assert outlier_flags(items) == [("too_high", 5), ("too_low", 6)]


def test_too_few_offers_are_never_flagged():
    assert outlier_flags([(1, 100, 1), (2, 100_000, 0), (3, 50, 0)]) == []


# --- No regression on the labelled sample --------------------------------------------------------
def test_labelled_sample_not_worse_than_before_the_rule_change():
    # Baseline on 2026-12-18 before this change: dev precision 0.932, recall 0.922, 17 wrong merges;
    # heldout precision 0.984, recall 0.976, 2 wrong merges (titles-only scoring).
    result = our_sample_titles()
    assert result["dev"]["bcubed_precision"] >= 0.932
    assert result["dev"]["bcubed_recall"] >= 0.922
    assert result["dev"]["wrong_merges"] <= 17
    assert result["heldout"]["bcubed_precision"] >= 0.984
    assert result["heldout"]["bcubed_recall"] >= 0.976
    assert result["heldout"]["wrong_merges"] <= 2


# --- Regressions found by the independent verifier (run 1) ---------------------------------------
@pytest.mark.parametrize("title, expected", [
    ("خازن الکترولیت 100 میکرو فاراد 50VDC", "passive:capacitor electrolytic 100µf 50v"),
    ("خازن 100uF 16Vdc", "passive:capacitor 100µf 16v"),
    ("خازن 100nF 400VAC X2", "passive:capacitor 100nf 400vac"),
])
def test_capacitor_rating_written_as_vdc_or_vac_is_kept(title, expected):
    assert key(title) == expected


@pytest.mark.parametrize("title, expected", [
    ("برد آردوینو پرو مینی 16 مگاهرتز Pro Mini 5V", "board:Arduino Pro Mini 5V"),
    ("برد توسعه NodeMCU حافظه 4 مگابایت وای فای ESP8266", "board:NodeMCU ESP8266"),
    ("برد آردوینو مگا 2560 وای فای", "board:Arduino Mega 2560 + WiFi (ESP8266)"),
    ("برد آردوینو Pro Mini ورودی 15V", "board:Arduino Pro Mini"),
])
def test_persian_mega_and_voltage_words_are_not_misread(title, expected):
    assert key(title) == expected


@pytest.mark.parametrize("title, expected", [
    ("میکروکنترلر ATMEGA328P-PU با بوت لودر آردوینو", "chip:ATMEGA328P:DIP"),
    ("آی سی MAX232 برد", "chip:MAX232:"),
    ("آی سی CH340G مناسب برد آردوینو نانو", "chip:CH340G:"),
    ("کریستال 16MHz مناسب برد آردوینو", "passive:crystal 16mhz"),
    ("ماژول کیت شارژر TP4056", "module:TP4056 CHARGER"),
])
def test_part_named_with_the_board_it_fits_stays_that_part(title, expected):
    assert key(title) == expected


# --- Regressions found by the independent verifier (run 2) ---------------------------------------
@pytest.mark.parametrize("title, expected", [
    ("میکروکنترلر ESP32 برد توسعه 30 پین", "board:ESP32 dev board 30-pin"),
    ("میکروکنترلر آردوینو اونو Arduino UNO R3", "board:Arduino Uno"),
    ("میکروکنترلر ATMEGA328P-PU مناسب Arduino Uno", "chip:ATMEGA328P:DIP"),
    ("برد آردوینو مگا پرو مینی", "board:Arduino Mega 2560 Pro Mini"),
    ("آردوینو مگاپرو", "board:Arduino Mega 2560 Pro Mini"),
])
def test_dev_board_named_outright_after_a_chip_word_is_a_board(title, expected):
    assert key(title) == expected


def test_ac_rated_capacitor_is_not_the_dc_rated_one():
    assert key("خازن 100nF 400VAC X2") != key("خازن 100nF 400V")


# --- Regressions found by the independent verifier (run 3) ---------------------------------------
@pytest.mark.parametrize("title, expected", [
    ("میکروکنترلر ATMEGA328P-PU با بوت لودر Arduino UNO", "chip:ATMEGA328P:DIP"),
    ("میکروکنترلر ATMEGA328P-PU جهت Arduino Uno", "chip:ATMEGA328P:DIP"),
    ("میکروکنترلر ATMEGA328P-PU قابل استفاده در Arduino Uno", "chip:ATMEGA328P:DIP"),
    ("آی سی CH340G Arduino Nano", "chip:CH340G:"),
    ("آی سی CH340C مبدل USB به سریال (Arduino Nano)", "chip:CH340C:"),
    ("آی سی CP2102 Arduino Pro Mini", "chip:CP2102:"),
    ("میکروکنترلر ESP32-WROOM-32D مخصوص برد توسعه 38 پین", "chip:ESP32-WROOM-32D:"),
    ("آی سی CH340G جهت برد توسعه", "chip:CH340G:"),
])
def test_chip_title_naming_a_board_stays_a_chip(title, expected):
    assert key(title) == expected


@pytest.mark.parametrize("title", [
    "رگولاتور AMS1117 3.3V مخصوص برد توسعه ESP32",
    "میکروکنترلر ATMEGA16U2-MU مخصوص برد توسعه آردوینو",
])
def test_chip_for_a_dev_board_is_not_a_board(title):
    assert identify(title, "", "", "").form == "chip"


@pytest.mark.parametrize("title", [
    "مقاومت 220 اهم Arduino Uno", "کریستال 16MHz برد توسعه", "خازن 100nF dev board", "خازن 22pF جهت برد توسعه",
])
def test_passive_title_naming_a_board_stays_a_passive(title):
    assert identify(title, "", "", "").form == "passive"


# --- Regressions found by the independent verifier (run 4) ---------------------------------------
@pytest.mark.parametrize("title, expected", [
    ("میکروکنترلر آردوینو نانو Arduino Nano CH340", "board:Arduino Nano"),
    ("میکروکنترلر Arduino Uno R3 DIP CH340", "board:Arduino Uno"),
    ("میکروکنترلر آردوینو مگا Arduino Mega 2560 CH340", "board:Arduino Mega 2560"),
    ("میکروکنترلر ESP32 برد توسعه 30 پین CP2102", "board:ESP32 dev board 30-pin"),
    ("میکروکنترلر آردوینو اونو Arduino Uno R3 ATMEGA328P", "board:Arduino Uno"),
    ("میکروکنترلر ESP32 برد توسعه 30 پین جهت پروژه های IoT", "board:ESP32 dev board 30-pin"),
])
def test_chip_word_title_that_sells_a_board_is_a_board(title, expected):
    assert key(title) == expected


# --- Regressions found by the independent verifier (run 5) ---------------------------------------
@pytest.mark.parametrize("title, expected", [
    ("میکروکنترلر RP2040 رزبری پای", "chip:RP2040:"),
    ("آی سی RP2040 رزبری پای پیکو", "chip:RP2040:"),
    ("میکروکنترلر آردوینو ATMEGA328P-PU با بوت لودر", "chip:ATMEGA328P:DIP"),
    ("میکروکنترلر Arduino ATmega328P-PU (بوت لودر شده)", "chip:ATMEGA328P:DIP"),
    ("آی سی آردوینو ATMEGA328P-AU", "chip:ATMEGA328P:TQFP"),
    ("میکروکنترلر آردوینو نانو CH340", "board:Arduino Nano"),
])
def test_chip_word_titles_read_as_the_part_unless_a_board_is_named_outright(title, expected):
    assert key(title) == expected


# --- Regressions found by the independent verifier (run 6) ---------------------------------------
@pytest.mark.parametrize("title, expected", [
    ("میکروکنترلر ESP32-S3 DevKitC-1 N16R8", "board:ESP32-S3 dev board"),
    ("میکروکنترلر NodeMCU ESP8266 CH340", "board:NodeMCU ESP8266"),
    ("میکروکنترلر Wemos D1 Mini ESP8266", "board:Wemos D1 Mini"),
    ("میکروکنترلر Raspberry Pi Pico W", "board:Raspberry Pi Pico W"),
    ("میکروکنترلر Raspberry Pi Pico H", "board:Raspberry Pi Pico H"),
    ("برد رزبری پای پیکو 2", "board:Raspberry Pi Pico 2"),
    ("برد رزبری پای پیکو 2W", "board:Raspberry Pi Pico 2 W"),
    ("برد رزبری پای پیکو 2 RP2350", "board:Raspberry Pi Pico 2"),
    ("برد رزبری پای پیکو اچ", "board:Raspberry Pi Pico H"),
    ("برد Raspberry Pi Pico 2 W", "board:Raspberry Pi Pico 2 W"),
    ("برد رزبری پای پیکو", "board:Raspberry Pi Pico"),
    ("میکروکنترلر RP2040 برد توسعه", "board:میکروکنترلر rp2040 برد توسعه"),
    ("میکروکنترلر RP2040 Dev Board", "board:میکروکنترلر rp2040 dev board"),
    ("آی سی RP2040 رزبری پای پیکو", "chip:RP2040:"),
    ("آی سی ESP8266EX مناسب NodeMCU", "chip:ESP8266EX:"),
])
def test_chip_word_titles_that_name_a_known_dev_board_first(title, expected):
    assert key(title) == expected


# --- Decision 2026-12-18 (owner): the USB bridge is an attribute, not part of the board key ---
@pytest.mark.parametrize("title, expected, bridge", [
    ("برد آردوینو مگا Arduino MEGA2560 CH340G", "board:Arduino Mega 2560", "CH340"),
    ("برد آردوینو مگا 2560 مدل CH340 با کانکتور USB Type-C", "board:Arduino Mega 2560", "CH340"),
    ("بردآردوینو SMD Arduino UNO CH340G", "board:Arduino Uno", "CH340"),
    ("برد آردوینو SMD Arduino UNO FTDI", "board:Arduino Uno", "FT232"),
    ("آردوینو نانو Arduino Nano V3.0 با تراشه FT232", "board:Arduino Nano", "FT232"),
    ("ARDUINO NANO (CH340)", "board:Arduino Nano", "CH340"),
    ("برد آردوینو Arduino UNO R3 اصل ایتالیا", "board:Arduino Uno", None),
    ("برد آردوینو Uno R3 با پردازنده ATmega328P", "board:Arduino Uno", None),
    ("ARDUINO UNO R3 16U2", "board:Arduino Uno", "16U2"),
    ("برد توسعه آردینو ARDUINO MEGA2560 R3 CH340", "board:Arduino Mega 2560", "CH340"),
    ("برد آردوینو Arduino MEGA2560 R3", "board:Arduino Mega 2560", None),
])
def test_usb_bridge_is_an_attribute_and_does_not_split_the_classic_arduino_boards(title, expected, bridge):
    ident = identify(title, "", "", "")
    assert ident.key == expected
    assert ident.attrs.get("usb_chip") == bridge


# --- Found on the real snapshot (2026-12-18): other products under classic board names -----------
@pytest.mark.parametrize("title", [
    "برد چهار هسته ای نانو پای NanoPi NEO با رم 512MB",
    "برد هسته پردازشی NVIDIA Jetson Nano B01",
    "برد توسعه Tang Nano 9K FPGA با تراشه GW1NR-LV9",
    "برد کنترلر پرینتر سه بعدی MKS Robin Nano V3.1 به همراه نمایشگر لمسی TS35 V2",
    "برد لیچی پای نانو LicheePi Nano",
    "برد آردوینو Arduino Bluno Nano با پورت Micro USB",
    "برد آردوینو نانو Arduino RF-Nano مدل CH340G+NRF24L01",
    "برد آردوینو UNO + FT800",
])
def test_other_nano_and_uno_products_leave_the_arduino_groups(title):
    assert not key(title).startswith(("board:Arduino Nano", "board:Arduino Uno"))


@pytest.mark.parametrize("title, expected", [
    ("برد آردوینو کیو Arduino UNO Q 2GB", "board:Arduino Uno Q"),
    ("ARDUINO UNO WITH ESP8266 32MB", "board:Arduino Uno WiFi (ESP8266)"),
    ("برد آردوینو Arduino UNO R3 + کابل USB با پردازنده ATmega328P", "board:Arduino Uno"),
    ("برد توسعه ESP32 S2 Mini دارای حافظه فلش 4MB", "board:ESP32-S2 dev board"),
    ("ESP-32 DEVKITV1. Module Micro-USB Port CP2102", "board:ESP32 dev board (pin count unknown)"),
    ("برد WeMos mini D1 با هسته ESP-WROOM-32 دارای بلوتوث", "board:Wemos D1 Mini ESP32"),
    ("برد آردوینو WeMos D1 R32 با هسته ESP-WROOM-32", "board:Wemos D1 R32 (ESP32)"),
    ("برد رزبری پای پیکو RP2040-Zero برند Waveshare", "board:Waveshare RP2040-Zero"),
    ("برد آردوینو ProMega 128 با پورت Micro USB", "board:ProMega 128 (ATmega128)"),
    ("برد آردوینو Arduino LilyPad 328", "board:Arduino LilyPad"),
])
def test_board_models_found_on_the_real_snapshot(title, expected):
    assert key(title) == expected


@pytest.mark.parametrize("title", [
    "DWA-121 Wireless N150 Pico USB Adapter DLink",
    "ماژول SMD Buzzer بازر پسیو LilyPad",
])
def test_names_shared_with_boards_do_not_pull_other_products_in(title):
    assert not key(title).startswith(("board:Raspberry Pi Pico", "board:Arduino LilyPad"))


@pytest.mark.parametrize("title, expected", [
    ("برد Wemos D1 Mini Pro با درایور CP2104 و 16Mb حافظه داخلی", "board:Wemos D1 Mini Pro"),
    ("برد توسعه WeMos D1 دارای هسته ESP8266 WiFi", "board:Wemos D1 R2 (ESP8266)"),
    ("برد توسعه WeMos D1 Mini دارای هسته ESP8266 WiFi", "board:Wemos D1 Mini"),
    ("برد توسعه NodeMCU با نمایشگر OLED دارای هسته وایفای ESP-12F و مبدل CP2102", "board:NodeMCU ESP8266 with OLED"),
    ("برد توسعه NodeMcu دارای هسته ESP8266 و مبدل CH340G", "board:NodeMCU ESP8266"),
])
def test_wemos_and_nodemcu_variants_found_on_the_real_snapshot(title, expected):
    assert key(title) == expected


@pytest.mark.parametrize("title", [
    "Arduino Nano RP2040 Connect",
    "برد آردوینو نانو Arduino Nano RP2040 Connect با وای فای و بلوتوث",
    "Arduino Nano RP2040 Connect 133MHz",  # "33" inside 133MHz must not read as a Nano 33
])
def test_nano_rp2040_connect_is_not_the_plain_nano(title):
    # Another MCU (RP2040 + u-blox WiFi) and other sketches: a part of its own, not "Arduino Nano".
    assert key(title) == "board:Arduino Nano RP2040 Connect"


def test_dev_board_with_a_usb_bridge_converter_is_not_a_converter_module():
    # Real roboeq title: "مبدل CH340" is the board's USB-serial bridge. The title names no Wemos model,
    # so it keeps its own title key instead of joining the mixed "module:ESP8266 MODULE" group.
    title = "برد توسعه WEMOS دارای هسته وای فای ESP8266 و مبدل CH340"
    assert key(title).startswith("board:")
    assert key(title) != key("برد توسعه WeMos D1 Mini دارای هسته ESP8266 WiFi")
    # A converter board sold as such is still a module.
    assert key("برد مبدل CH340").startswith("module:")


@pytest.mark.parametrize("title", [
    "برد توسعه Arduino Nano به ترمینال پیچی",
    "ARDUINO UNO R3 BOX",
    "ARDUINO MEGA2560 R3 BOX",
    "پک کامل خازن پیکو",
])
def test_adapters_cases_and_packs_named_after_a_board_are_kept_apart(title):
    assert not key(title).startswith(("board:Arduino", "board:Raspberry Pi Pico"))


def test_genuine_board_is_not_flagged_too_high_against_its_clones():
    items = [(1, 900_000, 1, "unknown"), (2, 950_000, 1, "unknown"), (3, 1_100_000, 1, "original"),
             (4, 1_200_000, 1, "unknown"), (5, 13_200_000, 1, "genuine"), (6, 99_000_000, 1, "unknown")]
    flags = dict((rowid, flag) for flag, rowid in outlier_flags(items))
    assert 5 not in flags          # genuine, made in Italy: its premium is real
    assert flags.get(6) == "too_high"  # a non-genuine offer at that price is still flagged


def test_genuine_board_at_a_clone_price_can_still_be_flagged_too_low():
    items = [(1, 13_000_000, 1, "unknown"), (2, 14_000_000, 1, "unknown"), (3, 15_000_000, 1, "unknown"),
             (4, 16_000_000, 1, "unknown"), (5, 17_000_000, 1, "genuine"), (6, 1_000_000, 1, "genuine")]
    flags = dict((rowid, flag) for flag, rowid in outlier_flags(items))
    assert flags.get(6) == "too_low"


@pytest.mark.parametrize("title, expected", [
    ("برد نانو V3 با تراشه CH340G", "board:Arduino Nano"),
    ("برد یونو R3 DIP", "board:Arduino Uno"),
    ("LilyPad Arduino 328 Main Board", "board:Arduino LilyPad"),
])
def test_persian_model_names_with_a_version_hint_still_name_the_arduino_board(title, expected):
    assert key(title) == expected


# --- Showcase searches (2026-12-18): axial diodes and the ESP32 "pin count unknown" bucket ---------
@pytest.mark.parametrize("title, package", [
    ("دیود 1N4007", "DO-41"),
    ("1N4007", ""),
    ("1N4007 Axial", ""),
    ("دیود 1N4007 برند MIC", "DO-41"),
    ("دیود 1N4007ضخامت 0.5mm پکیج DIP", "DIP"),
    ("دیود 1N4007 پکیج DIP DO41 اورجینال - بسته 1 عددی (تکی)", "DIP"),
    ("یکسوکننده 1N4007", "DO-41"),
])
def test_axial_diode_is_one_through_hole_part_whatever_the_shop_calls_the_package(title, package):
    assert key(title, package=package) == "chip:1N4007:THT"


@pytest.mark.parametrize("title, package", [
    ("دیود 1N4007 SMD M7 رول - بسته 2000 تایی", "SMD"),
    ("دیود 1N4007 SMD پکیج M7 DO-214AC", "SMD"),
    ("دیود 1N4007 SMD پکیج SOD-123", "SMD"),
    ("یکسوکننده 1N4007 (M7)", "DO-214AC"),
    ("1N4007 SMA-Package", ""),
])
def test_axial_diode_with_a_surface_mount_marker_is_the_smd_part(title, package):
    assert key(title, package=package) == "chip:1N4007:SMD"


def test_other_1n_diodes_follow_the_same_through_hole_rule():
    assert key("1N5819") == "chip:1N5819:THT"
    assert key("1N5819 SMD") == "chip:1N5819:SMD"


@pytest.mark.parametrize("title, expected", [
    ("برد توسعه ESP32-C6 با نمایشگر LCD 1.47 inch و چراغ RGB", "board:ESP32-C6 dev board"),
    ("برد توسعه ESP32-C6-N16 دارای کانکتور USB Type-C", "board:ESP32-C6 dev board"),
    ("برد توسعه ESP32-H2 Super Mini پروتکل Thread/Zigbee و بلوتوث", "board:ESP32-H2 dev board"),
    ("برد توسعه ESP32-C5 Mini V1.0 با Wi-Fi 6 و بلوتوث", "board:ESP32-C5 dev board"),
    ("برد توسعه NodeMCU ESP32 C2 با هسته ESP8684 دارای کانکتور USB Type-C", "board:ESP32-C2 dev board"),
    ("ESP32-PICO-D4", "board:ESP32-PICO-D4 SiP"),
    ("پردازنده ESP32 با Wi-Fi و بلوتوث مدل ESP32-PICO-D4", "board:ESP32-PICO-D4 SiP"),
    ("برد توسعه T7 Mini32 V1.5 با هسته ESP32-WROVER-E دارای بلوتوث", "board:TTGO T7 Mini32 (ESP32)"),
    ("برد توسعه وای فای و بلوتوث LOLIN-D32 مبتنی بر ماژول ESP32-WROOM-32", "board:Wemos Lolin32 (ESP32)"),
    ("برد توسعه ESP32 با مبدل CP2102 و نمایشگر 0.96 اینچ", "board:ESP32 dev board with display"),
    ("ماژول WIFI NODEMCU-ESP-32S-KIT", "board:ESP32 dev board 38-pin"),
])
def test_esp32_silicon_and_named_variants_are_not_the_generic_dev_board(title, expected):
    assert key(title) == expected


@pytest.mark.parametrize("title", [
    "برد کنترل 4 رله IoT ایرانیک مبتنی بر ESP32 با WiFi و Bluetooth و تغذیه 12V",
    "برد کنترل آفلاین CNC و دستگاه لیزر MKS DLC32 V2.1 با پشتیبانی از ESP32",
    "برد کنترلر پرینتر سه بعدی MKS TinyBee V1.0 مبتنی بر ESP32 مارک Makerbase",
    "برد کمکی ماژول ESP32-WROOM",
    "کریر برد نسل دو ESP32 پرومیک",
    "قاب محافظ برد ESP32 چاپ سه بعدی",
    "ریموت کنترل مادون قرمز به همراه گیرنده دیجیتال مناسب آردوینو و ESP32",
    "برد توسعه TTGO ESP32 با نمایشگر 1.14 اینچ TFT",
    "برد توسعه M5STACK مخصوص پروژه های IOT به همراه نمایشگر و هسته ESP32",
])
def test_products_built_around_an_esp32_are_kept_apart_from_the_dev_boards(title):
    assert key(title) not in {"board:ESP32 dev board (pin count unknown)", "board:ESP32 dev board 30-pin",
                               "board:ESP32 dev board 38-pin"}


@pytest.mark.parametrize("title, expected", [
    ("برد توسعه ESP32 WROOM-32D دارای وای فای و بلوتوث با مبدل CP2102", "board:ESP32 dev board (pin count unknown)"),
    ("برد توسعه Wroom ESP32 با مبدل CH340 دارای بلوتوث و WIFI", "board:ESP32 dev board (pin count unknown)"),
    ("برد ESP-WROOM-32 با مبدل TTL به CH340 USB", "board:ESP32 dev board (pin count unknown)"),
    ("برد توسعه ESP32 مدل DEVKIT V1 با Wi-Fi و بلوتوث و درگاه Micro USB", "board:ESP32 dev board (pin count unknown)"),
    ("برد توسعه ESP32 DevKitC 38 پین", "board:ESP32 dev board 38-pin"),
    ("برد توسعه ESP32 30 پین CP2102 قابل برنامه ریزی", "board:ESP32 dev board 30-pin"),
])
def test_plain_esp32_dev_boards_stay_together_and_keep_their_pin_count(title, expected):
    assert key(title) == expected


# --- Regressions found by the independent verifier (run 12) --------------------------------------
@pytest.mark.parametrize("title", ["1N4148W", "دیود 1N4148W", "1N5819W (S4)", "دیود 1N5819WS SMD پکیج SOD-323"])
def test_w_suffix_diodes_are_not_filed_as_through_hole(title):
    assert not key(title).endswith(":THT")


@pytest.mark.parametrize("title, package", [
    ("دیود 1N4148 SOT-23", ""),
    ("دیود 1N4148", "SOT-23"),
    ("دیود 1N4148 0805", ""),
    ("دیود 1N4148 LL-34", ""),
    ("دیود 1N4007 SMT", ""),
])
def test_axial_diode_with_another_surface_mount_package_is_smd(title, package):
    assert key(title, package=package).endswith(":SMD")


@pytest.mark.parametrize("title", [
    "برد کمکی ماژول ESP32 مناسب ماژول های ESP32-WROOM-32 , ESP32-S3-WROOM",
    "برد کمکی ماژول ESP32-WROOM",
])
def test_helper_board_for_an_esp32_module_is_not_filed_with_the_modules(title):
    ident = identify(title, "", "", "")
    assert ident.form == "board" and ident.key.startswith("board:")
