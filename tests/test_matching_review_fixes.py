"""Grouping fixes from docs/reports/2026-12-19-grouping-review.md (spec: docs/specs/2026-12-19-grouping-fixes-spec.md).

Every title is a real listing title quoted in that report or in its evidence folder. Titles only: no snapshot or shop.
"""

import pytest

from partscan.matching.canon import identify, resolve_packages
from partscan.normalize import is_spec_token, pack_qty


def key(title: str, mpn: str = "", package: str = "", category: str = "") -> str:
    return identify(title, mpn, package, category).key


def pkg(title: str) -> str:
    return identify(title, "", "", "").package


# --- D5: package words the matcher did not know ---------------------------------------------------
@pytest.mark.parametrize("title", [
    "ترانزیستور BD139 نوع NPN پکیج TO-126",
    "ترانزیستور BD139 پکیج TO126 - بسته 200 عددی",
])
def test_to126_is_a_package(title):
    assert key(title) == "chip:BD139:TO-126"


def test_bd140_is_to126_not_to220():
    assert key("ترانزیستور BD140 پکیج TO-126 - بسته 1 عددی (تکی)") == "chip:BD140:TO-126"


@pytest.mark.parametrize("title, expected", [
    ("ترانزیستور ماسفت FQA28N50 پکیج TO-3P", "TO-3P"),
    ("ماسفت قدرت FMV23N60ES نوع N-Channel ژاپنی مارک FUJI پکیج TO-3P", "TO-3P"),
    ("ترانزیستور قدرت BU2520DF نوع NPN تایوانی پکیج TO-3PE", "TO-3P"),
    ("رگولاتور LM1117 پکیج TO-263", "TO-263"),
    ("ماسفت IRF3205S پکیج D2PAK", "TO-263"),
    ("رگولاتور 3.3 ولت AMS1117 SMD پکیج SOT-223", "SOT-223"),
    ("رگولاتور 5 ولت AMS1117 SMD پکیج SOT-89 کپی", "SOT-89"),
    ("ترانزیستور 2N2219 پکیج TO-39", "TO-39"),
    ("ترانزیستور MJD122 پکیج TO-251", "TO-251"),
])
def test_package_words_are_read(title, expected):
    assert pkg(title) == expected


def test_new_packages_do_not_hide_old_ones():
    assert pkg("ترانزیستور TIP122 پکیج TO-220") == "TO-220"
    assert pkg("ترانزیستور BC547 پکیج TO-92") == "TO-92"
    assert pkg("ترانزیستور 2N3055 قابلمه ای TO-3") == "TO-3"


def test_sot223_sot89_and_to263_keep_their_own_keys():
    keys = {key("رگولاتور 3.3 ولت AMS1117 SMD پکیج SOT-223"), key("رگولاتور 3.3 ولت AMS1117 SMD پکیج SOT-89"),
            key("رگولاتور 3.3 ولت AMS1117 SMD پکیج TO-263")}
    assert len(keys) == 3


@pytest.mark.parametrize("token", ["TO-126", "TO126", "TO-263", "D2PAK", "IPAK", "TO-3P", "TO-3PE", "SOT-223", "SOT-89"])
def test_package_words_are_not_part_numbers(token):
    assert is_spec_token(token)


# --- D4: thermistors, arrays, pots, LDR and shunts are not resistors -----------------------------
@pytest.mark.parametrize("title", [
    "مقاومت حرارتی 10 کیلو اهم 5 درصد NTC",
    "NTC مقاومت حرارتی 10K",
    "مقاومت حرارتی ( ترمیستور ) 100 کیلو اهم مناسب برای پرینتر های 3 بعدی",
    "مقاومت اری 10K اهم 9 پایه",
    "مقاومت اری 10K اهم 7 پایه",
    "مقاومت اری 5 پین 4.7 کیلو اهم",
    "مقاومت نوری LDR 5mm",
    "مقاومت شانت 0.1 اهم 5 وات",
])
def test_thermistors_arrays_ldr_and_shunts_are_not_resistor_pages(title):
    assert not key(title).startswith("passive:resistor")


def test_thermistors_keep_a_title_key_not_a_shared_page():
    # Sizes, beads and waterproof probes differ; a shared "thermistor 10k" page would merge them (verifier F3), and a
    # new English-named page would reach the interface (F2).
    a = key("مقاومت حرارتی 10 کیلو اهم 5 درصد NTC")
    assert a.startswith("unknown:") or a.startswith("chip:")
    assert a != key("NTC مقاومت حرارتی 10K")
    assert not key("سنسور حرارتی ضد آب NTC 10K").startswith("passive:")


def test_array_widths_do_not_merge():
    assert key("مقاومت اری 10K اهم 9 پایه") != key("مقاومت اری 10K اهم 7 پایه")


@pytest.mark.parametrize("title", [
    "مقاومت 10 کیلو اهم 1/4 وات 5 درصد",
    "مقاومت 10K اهم 1/4W",
    "مقاومت 330K اهم پکیج 1206 SMD رول 5000 عددی",
    "مقاومت 22 اهم 1 وات",
])
def test_plain_resistors_stay_resistors(title):
    assert key(title).startswith("passive:resistor")


def test_a_word_that_only_contains_ari_is_not_an_array():
    assert key("مقاومت 10 کیلو اهم 1/4 وات قاری").startswith("passive:resistor")


# --- D6: "N تایی" next to a count of positions or elements is not a pack --------------------------
@pytest.mark.parametrize("title", [
    "دیپ سوئیچ 10 تایی پیانویی تایوانی آبی (OXO) DPL-10",
    "دیپ سوئیچ 4 تایی SMD",
    "دیپ سوئیچ 12 تایی DIP",
    "دیپ سوئیچ 3 تایی DS-03",
    "ماژول ال ای دی RGB 5050 مربعی 16 تایی برنامه پذیر WS2812",
    "ماژول LED RGB حلقه ای 8 تایی WS2812",
    "تابلو کلید مینیاتوری جعبه توکار 12 تایی IREAL",
    "ریسه ال ای دی 100 تایی 4 رنگ",
])
def test_position_and_element_counts_are_one_piece(title):
    assert pack_qty(title) == 1


@pytest.mark.parametrize("title, expected", [
    ("دیود 1N4007 میک کد Silvana-D03 بسته 50 عددی", 50),
    ("ماژول سنسور دما و رطوبت DHT11 - بسته 10 عددی", 10),
    ("باتری قلمی شارژی 2 عددی برند 4000mA – CFL", 2),
    ("دیود 1N4007 بسته 1000 عددی", 1000),
    ("دیپ سوئیچ 10 تایی بسته 5 عددی", 5),
    ("آی سی NE555 پکیج DIP-8 - بسته 100 عددی", 100),
    ("pack of 20 LED", 20),
    ("ولوم 5 تایی هولدر دار مدل P120", 5),  # nouns not seen to count positions are not guarded
    ("ترمینال بلندگو 4 تایی ردیفی صاف کوچک", 4),
])
def test_real_packs_are_still_packs(title, expected):
    assert pack_qty(title) == expected


# --- D2: splits of one part -----------------------------------------------------------------------
def test_axial_and_tht_resistors_are_one_part():
    plain = key("مقاومت 10K اهم 1/4W")
    assert key("مقاومت 10 کیلو اهم 1/4 وات 5 درصد", package="AXIAL") == plain
    assert key("مقاومت 10 کیلو اهم 1/4 وات 5 درصد", package="THT") == plain


def test_resistor_sizes_and_sip_stay_apart():
    assert key("مقاومت 10K اهم SMD 0805") != key("مقاومت 10K اهم SMD 1206")
    assert key("مقاومت 10K اهم 1/4W") != key("مقاومت 10K اهم 1/2W")


def test_generic_smd_joins_the_families_specific_package():
    titles = ["تراشه تایمر NE555 پکیج SO-8", "آیسی تایمر NE555D/SMD-copy", "آی سی تایمر SMD NE555", "NE555DR",
              "NE555 SOIC-8 STM", "تراشه تایمر NE555DR", "NE555 پکیج DIP-8"]
    idents = [identify(t, "", "", "") for t in titles]
    resolve_packages(idents)
    keys = [i.key for i in idents]
    assert keys[2] == keys[0] == "chip:555:SOIC"
    assert keys[6] == "chip:555:DIP"


def test_generic_smd_stays_when_the_family_has_no_dominant_smd_package():
    titles = ["رگولاتور 3.3 ولت AMS1117 SMD پکیج SOT-223", "رگولاتور 5 ولت AMS1117 SMD پکیج SOT-89", "رگولاتور AMS1117 SMD"]
    idents = [identify(t, "", "", "") for t in titles]
    resolve_packages(idents)
    assert idents[2].package == "SMD"


def test_lqfp_and_tqfp_titles_of_one_stm32_are_one_part():
    assert key("میکروکنترلر STM32F103C8T6 پکیج TQFP-48") == key("میکروکنترلر STM32F103C8T6")
    assert key("میکروکنترلر STM32F103C8T6 پکیج LQFP-48") == key("میکروکنترلر STM32F103C8T6")


@pytest.mark.parametrize("a, b", [
    ("ماژول بلوتوث HC-05 اورجینال بدون برد کمکی", "ماژول بلوتوث HC05 همراه با برد کمکی"),
    ("ماژول بلوتوث HC-06", "ماژول بلوتوث HC06"),
    ("ماژول MB-102 بردبورد", "ماژول MB102 بردبورد"),
])
def test_module_model_spelled_both_ways_in_one_build_is_one_module(a, b):
    idents = [identify(a, "", "", ""), identify(b, "", "", "")]
    resolve_packages(idents)
    assert idents[0].key == idents[1].key


def test_a_hyphenated_module_alone_keeps_its_key():
    idents = [identify("ماژول سنسور گاز MQ-2", "", "", "")]
    before = idents[0].key
    resolve_packages(idents)
    assert idents[0].key == before and "MQ-2" in before


def test_hyphen_rule_does_not_merge_different_models():
    idents = [identify("ماژول بلوتوث HC-05", "", "", ""), identify("ماژول بلوتوث HC06", "", "", "")]
    resolve_packages(idents)
    assert idents[0].key != idents[1].key


def test_lm25xx_s_suffix_is_the_to263_package():
    a = key("LM2596S-ADJ")
    assert a == key("رگولاتور LM2596S-ADJ 3A پکیج TO-263-5") == key("رگولاتور سوئیچینگ قابل تنظیم SMD LM2596S-ADJ")
    assert a.endswith(":TO-263")


# --- D3: voltage versions are different parts ------------------------------------------------------
def test_lm2576t_voltage_versions_are_four_parts():
    keys = {key("رگولاتور 3.3 ولت LM2576T کپی"), key("رگولاتور 5 ولت LM2576T کپی"),
            key("رگولاتور 12 ولت LM2576T کپی"), key("رگولاتور LM2576T ADJ کپی")}
    assert len(keys) == 4


@pytest.mark.parametrize("a, b", [
    ("LM2596S-5V", "LM2596S-5.0"),
    ("LM2596T-5", "LM2596T-5.0"),
    ("LM2576T-12", "LM2576T-12V"),
    ("AMS1117-3.3", "AMS1117-3.3V"),
    ("AMS1117-5.0", "AMS1117-5"),
])
def test_voltage_spellings_are_one_part(a, b):
    assert key(a) == key(b)


def test_voltage_in_words_joins_the_part_number_spelling():
    assert key("رگولاتور 5 ولت LM2576T کپی") == key("LM2576T-5.0")
    assert key("رگولاتور 3.3 ولت AMS1117 SMD پکیج SOT-223").split(":")[1] == key("AMS1117-3.3 SOT-223").split(":")[1]


def test_ams1117_versions_are_separate():
    keys = {key("رگولاتور 3.3 ولت AMS1117 SMD پکیج SOT-223"), key("رگولاتور 5 ولت AMS1117 SMD پکیج SOT-223"),
            key("رگولاتور 1.8 ولت SMD AMS1117")}
    assert len(keys) == 3


def test_a_title_without_a_voltage_keeps_the_bare_family():
    assert key("رگولاتور AMS1117 SMD پکیج SOT-223").split(":")[1] == "AMS1117"


def test_input_voltage_is_not_the_version():
    k = key("رگولاتور AMS1117 ورودی 12 ولت خروجی 3.3 ولت")
    assert "3.3" in k and "12" not in k.split(":")[1]


def test_existing_voltage_rules_are_unchanged():
    assert key("AMS1117-3.3 پکیج TO-252") == "chip:AMS1117-3.3:TO-252"
    assert key("رگولاتور AMS1117-3.3 SMD") == "chip:AMS1117-3.3:SMD"
    assert key("رگولاتور LM317T") == "chip:LM317:TO-220"


# --- D1: weights, volumes, connector series and similar are not part numbers (Option A) ------------
@pytest.mark.parametrize("token", ["100G", "250G", "500G", "10CC", "120CC", "2.5CC", "200ML", "DB15", "DB25", "RJ45", "RJ11",
                                   "AWG28", "AWG-26A", "80LM", "20PPM", "OD19MM", "OD9MM", "NEMA17", "7-SEGMENT",
                                   "10-SEGMENT", "4-LIGHT", "5-PIN", "USB3.0"])
def test_weights_volumes_series_and_counts_are_spec_tokens(token):
    assert is_spec_token(token)


@pytest.mark.parametrize("token", ["IRF3205", "LM2596", "ATMEGA328P", "1N4007", "SG90", "MG995", "NE555", "ZGA12", "KSD-301",
                                   "KF350", "HLS6-23F", "HD44780", "ST7789V", "TP4056", "DS18B20", "ESP32"])
def test_real_part_and_series_numbers_are_not_spec_tokens(token):
    assert not is_spec_token(token)


@pytest.mark.parametrize("a, b", [
    ("سیم لحیم 0.8 میلی متر 100 گرم طرح ASAHI", "پودر اسید فریک کلراید مدار چاپی 100 گرمی"),
    ("خمیر فلاکس 10cc سرنگی AMTECH", "رنگ محافظ مدار چاپی UV آبی 10CC"),
    ("سیم لحیم 0.8 میلی متر 250 گرم", "چکش 250 گرمی دوشاخ دسته فایبر"),
])
def test_unrelated_products_with_the_same_weight_or_volume_do_not_share_a_page(a, b):
    assert key(a) != key(b)


def test_vga_socket_does_not_become_a_chip_family():
    assert not key("سوکت کامپیوتری 15 پین صاف مادگی DB15").startswith("chip:DB15")


def test_led_by_lumen_value_is_not_a_part_family():
    assert not key("ال ای دی آفتابی 2835 smd با شار نوری 80LM").startswith("chip:80LM")


# --- D1 Option B: series whose spec decides the part -----------------------------------------------
def test_gear_motors_of_different_speed_are_different_parts():
    a = key("موتور گیربکس ZGA12 100RPM")
    assert a != key("موتور گیربکس ZGA12 600RPM")
    assert key("موتور گیربکس 6 ولت 100 دور مینی ZGA12") == key("موتور گیربکس 6V 100RPM ZGA12")  # same spec, other wording


def test_thermoswitches_differ_by_temperature_and_contact():
    a = key("ترموسوئیچ حرارتی قابلمه ای 80 درجه 10 آمپر NC کد KSD-301")
    assert a != key("ترموسوئیچ حرارتی قابلمه ای 45 درجه 10 آمپر NO کد KSD-301")
    assert a != key("ترموسوئیچ حرارتی قابلمه ای 80 درجه 10 آمپر NO کد KSD-301")
    assert "TO-3" not in a


def test_terminal_blocks_differ_by_pin_count():
    assert key("ترمینال پیچی 2 پین KF350") != key("ترمینال پیچی 3 پین KF350")
    assert key("ترمینال پیچی 2 پین KF350") == key("ترمینال پیچی 2 پین KF350 سبز")


def test_relays_differ_by_coil_voltage():
    assert key("HLS6-23F 5VDC") != key("HLS6-23F 24VDC")


def test_character_displays_differ_by_size():
    assert key("نمایشگر کاراکتری سبز 2*16 LCD با درایور HD44780") != key("نمایشگر کاراکتری سبز 20*4 LCD با درایور HD44780")


def test_a_series_title_with_no_spec_keeps_the_bare_series_key():
    assert key("ترمینال پیچی KF350") == "chip:KF350:"


def test_servo_models_are_unchanged():
    assert key("سروو موتور SG90 اورجینال") == key("سروو موتور SG90")
    assert key("سروو موتور MG995 با زاویه چرخش 180 درجه").startswith("chip:MG995")


@pytest.mark.parametrize("title, mpn", [
    ("سیم لحیم 0.8 میلی متر 100 گرمی فیلیپس", "100G"),
    ("چکش 250 گرمی دوشاخ دسته فایبر", "250G"),
    ("خمیر فلاکس سرنگی 10cc", "10CC"),
    ("سوکت کامپیوتری 15 پین صاف نری DB15", "DB15"),
    ("سون سگمنت تکی کاتد مشترک 2013 قرمز", "7-SEGMENT"),
    ("کابل سنسوری AWG28 5*28", "AWG28"),
])
def test_a_shops_own_part_number_field_holding_a_weight_or_series_is_ignored(title, mpn):
    assert not key(title, mpn=mpn).startswith("chip:")


def test_a_specific_case_in_the_title_beats_a_generic_smd_package_field():
    assert key("رگولاتور 5 ولت AMS1117 SMD پکیج SOT-89", package="SMD").endswith(":SOT-89")
    assert key("رگولاتور LM2576T-5V 3A SMD پکیج TO-263-5", package="SMD").endswith(":TO-263")
    assert key("رگولاتور AMS1117-3.3 SMD", package="SMD") == "chip:AMS1117-3.3:SMD"  # no specific case named: unchanged


def test_motor_rpm_keeps_its_decimals():
    assert key("موتور گیربکس 12 ولت 7.5 دور نامی ZGA25") != key("موتور گیربکس 12 ولت 5 دور ZGA25")
    assert key("موتور گیربکس 12 ولت 7.5 دور نامی ZGA25") != key("موتور گیربکس 12 ولت 2.5 دور ZGA25")


def test_motors_of_one_speed_and_another_voltage_are_different_parts():
    assert key("موتور گیربکس 12 ولت 300 دور ZGA25") != key("موتور گیربکس 6 ولت 300 دور ZGA25")
    assert key("موتور 220 ولت 1 دور 60KTYZ AC") != key("موتور 24 ولت 1 دور 60KTYZ")


def test_relay_series_g5v1_differs_by_coil_voltage():
    assert key('Relay 12V/1C 6-pin "G5V-1"') != key('Relay 5V/1C 6-pin "G5V-1"')


@pytest.mark.parametrize("token", ["4KG.CM", "6P4C"])
def test_stepper_torque_and_telephone_plug_codes_are_spec_tokens(token):
    assert is_spec_token(token)


def test_a_module_keeps_its_own_model_when_the_title_also_names_an_lm25xx_chip():
    # verifier F4: the LM25xx voltage rules must not make LM2596 outrank the module's own model name
    a = key("ماژول مبدل کاهنده HW411 LM2596 BUCK CONVERTER DC-DC", mpn="HW411")  # the shop's own model field
    assert "HW411" in a


def test_generic_smd_is_not_guessed_soic_when_the_family_sells_other_smd_cases():
    titles = ["رگولاتور LM317 SMD", "رگولاتور LM317 SMD", "LM317 پکیج TO-252", "LM317 پکیج TO-252", "LM317 پکیج TO-263",
              "LM317 پکیج TO-252", "LM317M پکیج SOIC"]
    idents = [identify(t, "", "", "") for t in titles]
    resolve_packages(idents)
    assert not idents[0].key.endswith(":SOIC")


# --- verifier run 2 -------------------------------------------------------------------------------------
@pytest.mark.parametrize("a, b", [
    ("رله G5V-1 12VDC", "رله G5V-1 5VDC"),
    ("رله امرن G5V-1 24 ولت", "رله امرن G5V-1 12 ولت"),
    ("رله HLS6-23F 12VDC", "رله HLS6-23F 24VDC"),
    ("HLS6-23F 5VDC", "رله 12 ولت HLS6-23F"),
])
def test_a_model_name_is_not_the_coil_voltage_whatever_the_word_order(a, b):
    assert key(a) != key(b)


def test_model_first_and_voltage_first_spellings_of_one_relay_are_one_part():
    assert key("رله G5V-1 12VDC") == key('Relay 12V/1C 6-pin "G5V-1"')


def test_a_voltage_that_is_not_a_version_of_the_family_is_ignored():
    assert key("رگولاتور AMS1117 12V").split(":")[1] == "AMS1117"
    assert key("رگولاتور 12 ولت LM2576T").split(":")[1] == "LM2576T-12"
    assert key("رگولاتور 1.8 ولت LM2576T").split(":")[1] == "LM2576T"  # 1.8 V is a 1117 version, not an LM2576 one


def test_a_package_less_title_is_not_guessed_from_a_count_the_smd_rule_inflated():
    titles = ["آی سی 74HC574N DIP", "74HC574D", "74HC574D", "74HC574D", "74HC574D", "آی سی 74HC574 SMD",
              "آی سی 74HC574 SMD", "آی سی 74HC574 SMD", "74HC574"]
    idents = [identify(t, "", "", "") for t in titles]
    resolve_packages(idents)
    assert idents[5].key == idents[1].key  # a generic SMD title still joins the specific package
    assert not idents[8].key.endswith(":SOIC")  # the bare title is not forced into SOIC


# --- verifier run 3 -----------------------------------------------------------------------------------
@pytest.mark.parametrize("title, other", [
    ("رله HLS6-23F 10A 250VAC 12VDC", "رله HLS6-23F 10A 250VAC 24VDC"),
    ("رله G5V-1 1A 30VDC کویل 5VDC", "رله G5V-1 1A 30VDC کویل 12VDC"),
])
def test_a_contact_rating_is_not_the_coil_voltage(title, other):
    assert key(title) != key(other)
    assert key(title) == key(title.replace("250VAC", "125VAC").replace("30VDC", "28VDC"))


def test_the_relay_coil_voltage_is_found_in_either_word_order():
    assert key("رله HLS6-23F 10A 250VAC 12VDC") == key("رله 12 ولت HLS6-23F 10A")


def test_a_display_font_is_not_the_display_size():
    assert key("HD44780 فونت 5x8 16x2") == key("نمایشگر 16*2 HD44780")
    assert key("HD44780 فونت 5x8 16x2") != key("HD44780 فونت 5x8 20x4")


def test_a_terminal_height_is_not_its_pitch():
    assert key("KF301 ارتفاع 10mm 2 پین 5.08mm") == key("ترمینال پیچی 2 پین KF301 5.08mm")


def test_a_voltage_range_is_not_a_part_number():
    assert is_spec_token("6-12V")


def test_a_title_that_says_ss_is_not_moved_into_soic():
    titles = ["میکروکنترلر PIC16F1829-I/SO", "میکروکنترلر PIC16F1829-I/SO", "میکروکنترلر SMD PIC16F1829 SS",
              "میکروکنترلر SMD PIC16F1829"]
    idents = [identify(t, "PIC16F1829-I/SO" if "I/SO" in t else "", "SMD" if "SMD" in t else "", "") for t in titles]
    resolve_packages(idents)
    assert idents[0].key.endswith(":SOIC")  # the shop's part-number field carries the /SO suffix
    assert idents[3].key.endswith(":SOIC")
    assert not idents[2].key.endswith(":SOIC")


# --- verifier run 4 -----------------------------------------------------------------------------------
def test_a_pitch_is_not_the_tail_of_a_longer_number():
    assert key("KF301 2 پین ارتفاع 15mm") == key("ترمینال پیچی 2 پین KF301")  # 15mm is not 5mm
    assert key("KF301 2 پین 5mm") != key("KF301 2 پین 7.5mm")


@pytest.mark.parametrize("word", ["MSOP-8", "VSSOP-8", "QSOP-16", "SSOP-20", "TSSOP-14"])
def test_other_small_outline_cases_are_not_moved_into_soic(word):
    titles = ["LM358D", "LM358D", "LM358D", "LM358D", f"LM358 SMD {word}"]
    idents = [identify(t, "", "SMD" if "SMD" in t else "", "") for t in titles]
    resolve_packages(idents)
    assert idents[0].key.endswith(":SOIC")
    assert not idents[4].key.endswith(":SOIC")


# --- the 2026-12-19 crawl brought ickala's whole catalog: shorthand passives, standards and cable types ---------------
@pytest.mark.parametrize("a, b", [
    ("R10K 0402 5%", "R10K 0805 5%"),
    ("R10K 0805 5%", "R4.7K 0805 5%"),
    ("R100 0805 5%", "R100 1206 5%"),
    ("R47k-3W", "R47k-2W"),
])
def test_shorthand_resistors_differ_by_value_size_and_power(a, b):
    assert key(a) != key(b)


def test_shorthand_resistors_of_one_value_and_size_are_one_part_whatever_the_tolerance():
    assert key("R10K 0805 5%") == key("R10k 0805 1%") == key("مقاومت 10 کیلو اهم SMD 0805")
    assert key("R10K 0805 5%").startswith("passive:resistor 10kω")


def test_a_bare_r_token_is_not_a_resistor():
    assert not key("R250-B").startswith("passive:")


@pytest.mark.parametrize("token", ["DIN41612", "GX16", "GX12", "RG58", "RG-174", "CAT6", "CAT6A", "UL1332", "24AWG", "16AWG",
                                   "2-CONTACT", "SMD5050", "SMD3528", "3000-TOW"])
def test_connector_standards_cable_types_and_strip_codes_are_spec_tokens(token):
    assert is_spec_token(token)


@pytest.mark.parametrize("token", ["CAT24C256", "CAT809", "GX1234", "RG2", "DIN74HC"])
def test_real_part_numbers_that_look_like_those_are_not(token):
    assert not is_spec_token(token)


def test_a60ktyz_motors_are_keyed_by_speed():
    assert key("موتور گیربکس A60KTYZ 220V 15 RPM") != key("موتور گیربکس A60KTYZ 220V 50 RPM")
    assert key("موتور گیربکس A60KTYZ 220V 15 RPM") == key("موتور گیربکس 220 ولت 15RPM مدل A60KTYZ")


def test_relays_of_more_models_differ_by_coil_voltage():
    assert key("HJR-3FF-S-Z 12V") != key("HJR-3FF-S-Z 24V")
    assert key("JQC-3FP 12V T73") != key("JQC-3FP 5V T73")


@pytest.mark.parametrize("token", ["DIP-W-24", "DIP-W-40", "100KOHM", "10MOHM", "SMD-SO14", "SMD-SO16"])
def test_more_package_and_value_words_are_spec_tokens(token):
    assert is_spec_token(token)


def test_unrelated_chips_that_share_a_package_word_do_not_share_a_page():
    assert key("D3636-1 Intel Ceramic DIP-W-24") != key("SN74181N DIP-W-24")
    assert key("آی سی گیت منطقی 4001 پکیج SMD-SO14") != key("آی سی گیت منطقی 7400 پکیج SMD-SO14")
    assert key("TRIMPOT 100KOHM TOP ADJUST") != key("ولوم یکدور فلزی B104M RV12YN 100Kohm")


def test_g2rl_relays_differ_by_coil_voltage():
    assert key("G2RL-1-E 24V") != key("G2RL-1-E 12VDC")


# --- duplicates: pack and wholesale wording is not part of a title key -----------------------------------------------
@pytest.mark.parametrize("a, b", [
    ("ال ای دی 3 میلی متر قرمز - بسته 1 عددی (تکی)", "ال ای دی 3 میلی متر قرمز فروش عمده (بسته 1000 عددی)"),
    ("چیپ لاینر - بسته 10 عددی", "چیپ لاینر"),
    ("هویه 60 وات چینی برند گات GOOT 60W - بسته 20 عددی", "هویه 60 وات چینی برند گات GOOT 60W فروش عمده (بسته 20 عددی)"),
    ("فیوز شیشه ای 2 آمپر 5x20 کپی", "فیوز شیشه ای 2 آمپر 5x20"),
])
def test_pack_and_copy_wording_do_not_split_a_title_keyed_product(a, b):
    assert key(a) == key(b)


def test_title_keys_of_different_products_stay_different():
    assert key("ال ای دی 3 میلی متر قرمز - بسته 1 عددی (تکی)") != key("ال ای دی 3 میلی متر زرد - بسته 1 عددی (تکی)")
    assert key("فیوز شیشه ای 2 آمپر 5x20") != key("فیوز شیشه ای 0.5 آمپر 5x20")


def test_the_pack_size_is_still_read_from_the_title():
    from partscan.normalize import pack_qty
    assert pack_qty("چیپ لاینر - بسته 10 عددی") == 10


def test_a_package_less_title_takes_the_one_smd_case_when_the_other_titles_only_say_smd():
    titles = ["ADM485ARZ SOIC-8", "آی سی ADM485ARZ SMD", "آی سی ADM485ARZ SMD", "ADM485ARZ", "ADM485ARZ"]
    idents = [identify(t, "", "SMD" if "SMD" in t else "", "") for t in titles]
    resolve_packages(idents)
    assert {i.key for i in idents} == {"chip:ADM485ARZ:SOIC"}


def test_a_package_less_title_is_still_not_guessed_when_a_through_hole_package_is_stated():
    titles = ["74HC574N DIP", "74HC574D", "آی سی 74HC574 SMD", "74HC574"]
    idents = [identify(t, "", "SMD" if "SMD" in t else "", "") for t in titles]
    resolve_packages(idents)
    assert idents[3].package == ""


# --- final hand check of the new build ---------------------------------------------------------------------------
@pytest.mark.parametrize("a, b", [
    ("سنسور جریان کلمپی 100A مدل SCT013", "سنسور جریان کلمپی 10A مدل SCT013"),
    ("کولت اسپیندل 5 میلی متر مدل ER11-A", "کولت اسپیندل 8 میلی متر مدل ER11-A"),
    ("پیزوالکتریک PZT4 PIEZO PZT4 15*6*4 MM", "پیزوالکتریک PZT4 PIEZO PZT4 35*15*5 MM"),
    ("رله میلیون NEC NT73 5V-1C-10A", "رله میلیون NEC NT73 12V-1C-10A"),
    ("رله بچه میلیون NEC NT78 24V-1C-20A", "رله بچه میلیون NEC NT78 5V-1C-20A"),
])
def test_more_series_differ_by_their_spec(a, b):
    assert key(a) != key(b)


def test_series_of_one_spec_stay_one_part():
    assert key("سنسور جریان کلمپی 100A مدل SCT013") == key("SCT013 100 آمپر")
    assert key("کولت اسپیندل 5 میلی متر مدل ER11-A") == key("ER11-A collet 5mm")


@pytest.mark.parametrize("token", ["SOIC-W-14", "SOIC-W-16", "PLCC-44", "PLCC44", "CDIP-24"])
def test_wide_and_ceramic_package_words_are_spec_tokens(token):
    assert is_spec_token(token)


def test_chips_that_share_a_wide_package_word_do_not_share_a_page():
    assert key("SN75107A Texas Instrument SOIC-W-14") != key("SN74S00D Texas Instrument SOIC-W-14")


def test_melf_shorthand_resistors_are_not_through_hole():
    assert key("R100-5%-melf") != key("R100-W0.25-5%")
    assert key("R100-5%-melf") == key("R100-1%-melf")


@pytest.mark.parametrize("a, b", [
    ("رله 5V-10A پایه میلون T73 مارک TIANBO کد HJR-21FF-S-Z", "رله 12V-10A پایه میلون T73 مارک TIANBO کد HJR-21FF-S-Z"),
    ("رله 12V G2R-1-E", "رله 24V G2R-1-E"),
    ("SRD-12VDC-SL-C رله 12V", "SRD-05VDC-SL-C رله 5V"),
])
def test_relay_families_differ_by_coil_voltage(a, b):
    assert key(a) != key(b)


@pytest.mark.parametrize("token", ["250KR", "10R", "4.7KR", "1MR"])
def test_resistance_codes_are_spec_tokens(token):
    assert is_spec_token(token)


def test_a_pot_and_a_high_voltage_resistor_that_share_a_resistance_code_do_not_share_a_page():
    assert key("ولوم 250KR - بسته 1 عددی (تکی)") != key("High Voltage Resistor 250KR 50W 12KV")


@pytest.mark.parametrize("a, b", [
    ("HJR-4102-L-05V", "رله 5V-3A HJR-4102-L-05V"),
    ("G2R-1-24VDC", "رله 24 ولت G2R-1-24VDC"),
    ("JQC-3F-12VDC", "رله 12V-10A JQC-3F-12VDC"),
    ("TR5V L-S-Z 05VDC", "TR5V L-S-Z 5V"),
    ("G5V-1 05VDC", "G5V-1 5V"),
])
def test_a_relay_voltage_in_the_model_suffix_or_written_with_a_zero_is_the_same_coil(a, b):
    assert key(a) == key(b)


def test_relay_models_whose_suffix_voltage_differs_stay_apart():
    assert key("HJR-4102-L-05V") != key("HJR-4102-L-12V")
    assert key("G5V-1") != key("G5V-1 12V")


# --- full hand check of every multi-offer group (2026-12-19) -----------------------------------------------------
@pytest.mark.parametrize("a, b", [
    ("مقاومت RES 3/9K 1206 SMD فروش عمده (بسته 5000 عددی)", "مقاومت RES 4/7K 1206 SMD فروش عمده (بسته 5000 عددی)"),
    ("مقاومت 1/5K 1/4W", "مقاومت 1/2K 1/4W"),
    ("مقاومت 1/8R 1/4W", "مقاومت 2/7R 1/4W"),
])
def test_giga_slash_decimals_keep_the_whole_value(a, b):
    assert key(a) != key(b)


def test_slash_decimal_is_the_decimal_value_and_a_power_fraction_is_untouched():
    assert key("مقاومت RES 2/4K 1206 SMD") == key("مقاومت 2.4K 1206 SMD")
    assert key("مقاومت 1/5K 1/4W") == key("مقاومت 1.5K 1/4W")


def test_a_chip_size_inside_the_makers_code_counts():
    assert key("Resistor RC0805 10K SMD") == key("مقاومت 10K 0805 SMD")
    assert key("Resistor RC0805 10K SMD") != key("مقاومت 10K 1206 SMD")


def test_crystals_oscillators_and_mounts_are_apart():
    assert key("کریستال 8MHz HC-49 دیپ") != key("کریستال 8MHz SMD 3225")
    assert key("کریستال 8MHz SMD 3225") != key("اسیلاتور 8MHz SMD 3225")
    assert key("کریستال 8MHz HC-49 دیپ") == key("کریستال 8.000MHz HC-49 دیپ")


def test_tantalum_case_letters_and_electrolytic_polarity_split_pages():
    assert key("خازن تانتال 10uF 16V SMD سایز A") != key("خازن تانتال 10uF 16V SMD سایز B")
    assert key("خازن الکترولیتی 100uF 25V") != key("خازن الکترولیتی بدون پلاریته 100uF 25V")
    assert key("خازن الکترولیتی 100uF 25V") != key("خازن الکترولیتی آکسیال 100uF 25V")


@pytest.mark.parametrize("a, b", [
    ("رله JQX-13FF-2CA 12VDC", "رله JQX-13FF-2CA 24VDC"),
    ("رله HLS-T91 5V", "رله HLS-T91 12V"),
    ("رله G6RN-1 12VDC", "رله G6RN-1 24VDC"),
])
def test_any_relay_model_is_keyed_with_its_coil_voltage(a, b):
    assert key(a) != key(b)


def test_a_relay_socket_is_not_keyed_with_a_coil_voltage():
    assert key("سوکت رله HLS-T91 12V") == key("سوکت رله HLS-T91 24V")


def test_a_stencil_or_fixture_is_not_the_chip_it_is_made_for():
    assert key("استنسیل تکی 75میلیمتر STENCIL T1388A/T1388B 75MM").startswith("accessory:")
    assert key("فیکسچر بیس XC7Z010 BGA") .startswith("accessory:")
    assert key("XC7Z010-1CLG400C").startswith("chip:")


@pytest.mark.parametrize("a, b", [
    ("سروو موتور MG996R 180 درجه", "سروو موتور MG996R 360 درجه چرخش کامل"),
    ("سروو موتور MG90S دنده پلاستیکی", "سروو موتور MG90S دنده فلزی"),
])
def test_servos_differ_by_rotation_and_gear(a, b):
    assert key(a) != key(b)


@pytest.mark.parametrize("a, b", [
    ("سلف SMD CD54 10uH", "سلف SMD CD54 100uH"),
    ("سلف IN10UH 1206", "سلف IN10UH 1812"),
])
def test_inductor_series_differ_by_value_and_case(a, b):
    assert key(a) != key(b)


def _resolved(titles):
    idents = [identify(t, "", "", "") for t in titles]
    resolve_packages(idents)
    return [i.key for i in idents]


def test_a_page_whose_offers_state_different_single_specs_is_split_by_that_spec():
    keys = _resolved(["ماژول گیرنده RXB6 433MHz", "ماژول گیرنده RXB6 315MHz", "گیرنده RXB6"])
    assert keys[0] != keys[1]
    assert "433" in keys[0] and "315" in keys[1] and "433" not in keys[2] and "315" not in keys[2]


def test_offers_that_state_the_same_spec_or_one_that_states_none_stay_together():
    assert len(set(_resolved(["ترموستات XH-W3002 12V", "ترموستات XH-W3002 12 ولت", "ترموستات XH-W3002 دیجیتال"]))) == 1


def test_a_voltage_range_is_not_a_stated_spec():
    keys = _resolved(["تقویت کننده LM358 3-32V", "تقویت کننده LM358 5V", "تقویت کننده LM358 5V"])
    assert keys[0] == keys[1] or keys[1] == keys[2]
    assert not any(" 32V" in k for k in keys)


def test_other_pages_are_not_touched_by_the_spec_pass():
    keys = _resolved(["IRF3205 TO-220", "IRF3205 TO-220 55V", "IRF3205 TO-220 55 ولت"])
    assert len(set(keys)) == 1


def test_crystals_of_one_frequency_but_another_body_size_are_apart():
    assert key("کریستال 16MHz SMD 3225") != key("کریستال 16MHz SMD 5032")
    assert key("کریستال 32.768KHz 2*6") != key("کریستال 32.768KHz 3*8")


def test_hc49_through_hole_crystals_are_not_the_smd_hc49_ones():
    assert key("کریستال 8MHz HC-49S") == key("کریستال 8MHz HC-49U")
    assert key("کریستال 8MHz HC-49S") != key("کریستال 8MHz HC-49SMD")
    assert key("کریستال 8MHz HC-49S") != key("کریستال 8MHz HC-49USM")


def test_a_usb_chip_name_next_to_a_model_number_is_not_a_channel_count():
    keys = _resolved(["برد آردوینو مگا مدل MEGA2560 CH340 - بسته 1 عددی", "برد توسعه آردینو ARDUINO MEGA2560 R3 CH340",
                      "برد آردوینو مگا 2560 R3"])
    assert len(set(keys)) == 1


def test_a_current_inside_a_model_code_and_contact_ratings_do_not_split_a_relay():
    keys = _resolved(["رله مینیاتوری OMRON G5NB-1A-E 12V DC", "رله G5NB-1A-E 12V 5 آمپر", "رله G5NB-1A-E 12V 8A"])
    assert len(set(keys)) == 1


def test_a_pin_count_written_with_a_plus_is_not_a_pin_count():
    keys = _resolved(["کانکتور سیم کارت MUP-C792 6+1PIN", "سوکت سیم کارت 7 پین MUP-C792", "سوکت سیم کارت MUP-C792"])
    assert len(set(keys)) == 1


def test_a_round_inch_size_is_the_same_panel_as_its_decimal():
    keys = _resolved(["نمایشگر ILI9225 2 اینچ", "نمایشگر ILI9225 2.2 اینچ"])
    assert keys[0] == keys[1]
    keys = _resolved(["نمایشگر ILI9341 2.4 اینچ", "نمایشگر ILI9341 2.8 اینچ"])
    assert keys[0] != keys[1]


def test_a_microcontroller_frequency_is_not_a_spec_but_a_radio_modules_is():
    assert len(set(_resolved(["میکروکنترلر ATMEGA328P 16MHz", "میکروکنترلر ATMEGA328P 20MHz"]))) == 1
    assert len(set(_resolved(["ماژول گیرنده RXB6 433MHz", "ماژول گیرنده RXB6 315MHz"]))) == 2


def test_the_spec_pass_never_raises_on_a_key_without_a_colon():
    from partscan.matching.canon import Identity, _split_by_spec
    a = Identity("module", "module", "x", "", "", 0.5, "", {"spec": {"RPM": "1"}})
    b = Identity("module", "module", "x", "", "", 0.5, "", {"spec": {"RPM": "2"}})
    _split_by_spec([a, b])


@pytest.mark.parametrize("a, b", [
    ("خازن 10pF ترمیمر", "خازن 10pF SMD 0603"),
    ("خازن feedthrough 100nF 1206", "خازن 100nF 1206 SMD"),
    ("خازن 22pF ATC 100B RF 1206", "خازن 22pF 0603 SMD"),
    ("خازن فیلم 100nF 63V", "خازن 100nF 63V"),
])
def test_special_capacitors_are_not_the_plain_part_of_the_same_value(a, b):
    assert key(a) != key(b)


def test_a_ferrite_bead_or_an_emi_filter_or_a_resistor_array_is_not_a_resistor_or_a_capacitor():
    assert not key("Murata BLM18BD182SN1D مقاومت 1.8K 0603").startswith("passive:resistor")
    assert not key("خازن NFM21 100nF").startswith("passive:capacitor")
    assert not key("مقاومت 100K آرایه 9 پین SIP").startswith("passive:resistor")
    assert not key("مقاومت 470 اهم Multiturn Potentiometer Preset").startswith("passive:resistor")


def test_a_title_naming_smd_beats_a_through_hole_shop_field():
    assert identify("آی سی MAX232 SMD", "", "DIP", "").package != "DIP"
    assert identify("آی سی MAX232 DIP", "", "DIP", "").package == "DIP"
    assert identify("آی سی MAX232", "", "DIP", "").package == "DIP"


def test_variant_words_split_a_page_but_only_where_offers_disagree():
    keys = _resolved(["کانکتور L6.2 نری", "کانکتور L6.2 مادگی", "کانکتور L6.2"])
    assert keys[0] != keys[1]
    keys = _resolved(["سوئیچ KCD4 لحظه ای", "سوئیچ KCD4 قفل شو"])
    assert keys[0] != keys[1]
    keys = _resolved(["ولوم B103 دوبل", "ولوم B103 تک", "ولوم B103 دوبل"])
    assert keys[0] != keys[1] and keys[0] == keys[2]
    assert len(set(_resolved(["سوئیچ KCD4 لحظه ای", "سوئیچ KCD4 لحظه ای"]))) == 1


def test_pots_of_one_code_but_another_resistance_are_apart():
    keys = _resolved(["ولوم RV24 10K", "ولوم RV24 100K"])
    assert keys[0] != keys[1]


def test_a_voltage_followed_by_contact_form_and_current_is_not_a_range():
    keys = _resolved(["رله (طرح ایزومی سوکتی ) NEC JQX-13FF-2CA 12V-2C-10A", "رله (طرح ایزومی سوکتی ) NEC JQX-13FF-2CA 24V-2C-10A"])
    assert keys[0] != keys[1]
    assert len(set(_resolved(["رله NEC NT90 12V-1C-40A", "رله NEC NT90 12V-1C-40A"]))) == 1


def test_a_relay_named_only_by_its_model_is_split_by_coil_voltage():
    keys = _resolved(["HLS-T90(15F)-C DC12V", "HLS-T90(15F)-C DC24V"])
    assert keys[0] != keys[1]


def test_regulators_of_one_code_but_another_output_voltage_are_apart():
    keys = _resolved(["رگولاتور 5+ولت LM2596T پکیج TO-220-5", "رگولاتور 3.3+ ولت LM2596T پکیج TO-220-5"])
    assert keys[0] != keys[1]


def test_gear_motors_of_one_model_differ_by_shaft_count():
    keys = _resolved(["موتور گیربکس 3 ولت 120 دور تک شفت مدل 3L120", "موتور گیربکس 3 ولت 120 دور 2 شفت مدل 3L120"])
    assert keys[0] != keys[1]


def test_fpc_connectors_differ_by_contact_side():
    keys = _resolved(["کانکتور FPC (10 پین) FPC CONNECTOR 0.5MM-10P-PULL UP-TOP CONTACT",
                      "کانکتور FPC (10 پین) FPC CONNECTOR 0.5MM-10P-PULL DOWN-BOTTOM CONTACT"])
    assert keys[0] != keys[1]


def test_diodes_of_one_code_in_different_cases_are_apart():
    keys = _resolved(["دیود شاتکی SS34 SMA", "دیود شاتکی SS34 SMB", "دیود شاتکی SS34 SMC"])
    assert len(set(keys)) == 3


def test_a_metal_can_transistor_is_not_the_plastic_one():
    keys = _resolved(["ترانزیستور BC108 فلزی", "ترانزیستور BC108 TO-92", "ترانزیستور BC108"])
    assert keys[0] != keys[1]


def test_headers_of_one_code_differ_by_pitch_and_pin_matrix():
    keys = _resolved(["پین هدر مادگی SMD 2x40 2.54mm", "پین هدر مادگی SMD 2x40 1.27mm"])
    assert keys[0] != keys[1]
    keys = _resolved(["پین هدر مادگی SMD 2x20", "پین هدر مادگی SMD 2x30"])
    assert keys[0] != keys[1]


def test_cables_of_one_code_differ_by_length():
    keys = _resolved(["کابل فلت 64-WIRE 15 سانتی متر", "کابل فلت 64-WIRE 1 متر"])
    assert keys[0] != keys[1]


def test_a_display_size_written_as_lcd_then_the_number_is_a_size():
    keys = _resolved(['ماژول نمایشگر "LCD 2.2 درایور ILI9341 ارتباط SPI', 'ماژول نمایشگر "LCD 2.8 درایور ILI9341 ارتباط SPI'])
    assert keys[0] != keys[1]


def test_a_channel_count_written_as_a_persian_word_counts():
    keys = _resolved(["ماژول درایور موتور دو کانال L9110S", "ماژول درایور موتور چهار کانال L9110S"])
    assert keys[0] != keys[1]
    assert len(set(_resolved(["ماژول درایور موتور دو کانال L9110S", "ماژول درایور 2 کانال L9110S"]))) == 1


def test_a_dual_port_charger_module_is_not_the_single_port_one():
    keys = _resolved(["ماژول فست شارژ SW3518 100W با خروجی USB Type-C", "ماژول فست شارژ SW3518 100W دو پورت با خروجی USB Type-C"])
    assert keys[0] != keys[1]


def test_a_noir_or_wide_camera_is_not_the_standard_one():
    assert len(set(_resolved(["دوربین رزبری پای IMX708 Camera Module 3", "دوربین رزبری پای IMX708 Camera Module 3 NoIR",
                              "دوربین رزبری پای IMX708 Camera Module 3 Wide"]))) == 3


def test_a_ring_or_matrix_of_leds_is_not_the_single_led():
    keys = _resolved(["ماژول WS2812B تک LED", "ماژول WS2812B رینگ 8 ال ای دی", "ماژول WS2812B رینگ 12 ال ای دی"])
    assert len(set(keys)) == 3


def test_metal_is_a_metal_can_only_for_transistors():
    keys = _resolved(["ترانزیستور BC108 فلزی", "ترانزیستور BC108 TO-92"])
    assert keys[0] != keys[1]
    keys = _resolved(["پوش باتن فلزی KCD1 قرمز", "پوش باتن KCD1 قرمز"])
    assert keys[0] == keys[1]
    assert len(set(_resolved(["مبدل RJ45 فلزی مدل HR911105A", "مبدل RJ45 مدل HR911105A"]))) == 1


def test_a_capacitor_size_inside_the_makers_code_counts():
    assert key("خازن CC0603KRX7R9BB104 100nF") != key("خازن CC1206KRX7R9BB104 100nF")


def test_two_position_is_not_latching_and_both_genders_is_neither():
    keys = _resolved(["کلید راکر دو حالته 2 پین مدل KCD7-101", "کلید راکر 2 حالته 2 پین مدل KCD7-101", "کلید راکر KCD7-101"])
    assert len(set(keys)) == 1
    keys = _resolved(["LEMO FGG-0B-307 Complete Set (نرو ماده)", "LEMO FGG-0B-307 نر", "LEMO FGG-0B-307 مادگی"])
    assert len(set(keys)) == 3 or keys[1] != keys[2]


def test_a_rotation_angle_is_not_a_right_angle_and_a_two_pin_resistor_is_still_a_resistor():
    keys = _resolved(["سروو MG995 زاویه چرخش 90 درجه", "سروو MG995 زاویه چرخش 180 درجه"])
    assert not any("RIGHT-ANGLE" in k for k in keys)
    assert key("مقاومت 100K 2 پین").startswith("passive:resistor")
    assert not key("مقاومت 100K 9 پین").startswith("passive:resistor")
