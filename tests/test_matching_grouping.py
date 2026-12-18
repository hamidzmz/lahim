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
    "برد آردوینو مگا Arduino MEGA2560 CH340G",
    "برد آردوینو مدل Mega 2560 R3",
    "ماژول آردوينو مگا ARDUINO MEGA2560 R3",
    "برد آردوینو مگا 2560 مدل CH340 با کانکتور USB Type-C",  # was chip:CH340 (Persian "مگا" not read)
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
