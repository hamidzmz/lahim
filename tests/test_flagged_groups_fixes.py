"""Rules from the 2026-12-20 hand check of the still-mixed pages (docs/specs/2026-12-20-flagged-mixed-groups-spec.md).

The split cases are real listing titles read in docs/reports/2026-12-20-flagged-groups/. The guard cases that say nothing
about a real listing (an unrelated "ZX-1" connector, "solid electrolytic", "tantalum polymer", a jumper cable, a bare
KCD1-11) are written for this file and are marked as such. Titles only: no snapshot, no shop.
Each family has a split case and a guard: a title that states nothing, or states the same value in another spelling, stays
on the bare page (nothing is guessed).
"""

import pytest

from partscan.matching.canon import identify, resolve_packages


def keys(titles, mpn=""):
    idents = [identify(t, mpn, "", "") for t in titles]
    resolve_packages(idents)
    return [i.key for i in idents]


# --- 1. GT2 pulleys: the shaft bore and the smooth idler are different parts --------------------------------
def test_gt2_pulleys_of_different_shaft_bore_are_different_parts():
    k = keys(["پولی 20 دندانه GT2-20 مخصوص پرینتر سه بعدی با شفت 8 میلیمتری",
              "پولی 20 دندانه GT2-20 مخصوص پرینتر سه بعدی شفت 5 میلی متری",
              "پولی 20 دندانه GT2-20 شفت 6.35 میلی متر مخصوص پرینتر سه بعدی"])
    assert len(set(k)) == 3


def test_gt2_pulleys_of_one_bore_written_two_ways_are_one_part():
    k = keys(["پولی 36 دندانه GT2-36 شفت 5 میلی متر مخصوص پرینتر سه بعدی",
              "پولی 36 دندانه GT2-36 مخصوص پرینتر سه بعدی شفت 5 میلی متری"])
    assert k[0] == k[1]


def test_a_smooth_idler_is_not_the_toothed_pulley_of_the_same_bore():
    k = keys(["پولی 16 دندانه GT2-16 شفت 3 میلی متر مخصوص پرینتر سه بعدی",
              "پولی هرز گرد GT2-16 شفت 3 میلیمتری فاقد دندانه (مخصوص پرینتر سه بعدی)"])
    assert k[0] != k[1]


def test_a_gt2_title_without_a_bore_stays_on_the_bare_page():
    assert keys(["پولی 40 دندانه GT2-40 مخصوص پرینتر سه بعدی"]) == ["chip:GT2-40:"]


# --- 2. RS-365 motors: shaft length --------------------------------------------------------------------------
def test_rs365_motors_of_different_shaft_length_are_different_parts():
    k = keys(["موتور 5 ولت DC سایز RS-365 شفت 8mm", "موتور 5 ولت DC سایز RS-365 شفت 13mm",
              "موتور 5 ولت DC سایز RS-365 شفت 17mm"])
    assert len(set(k)) == 3


# --- 3. KCD rocker switches: diameter, size, current ---------------------------------------------------------
def test_round_rockers_of_different_diameter_are_different_parts():
    k = keys(["کلید راکر گرد دو حالته 3 پین چراغ دار قطر 23 میلی متر KCD1-2",
              "کلید راکر گرد دو حالته 3 پین چراغ دار قطر 16 میلی متر"], mpn="KCD1-2")
    assert k[0] != k[1]


def test_rockers_of_different_size_are_different_parts_and_a_silent_title_stays_bare():
    k = keys(["کلید راکر دو حالته 3 پین چراغ دار 13.5*30", "کلید راکر دو حالته 3 پین چراغ دار 13.5*16",
              "کلید راکر 2 حالته 3 پین چراغ دار"], mpn="KCD3")
    assert k[0] != k[1]
    assert k[2] not in (k[0], k[1])


def test_a_size_written_the_other_way_round_is_the_same_rocker_and_one_stated_value_does_not_split():
    k = keys(["کلید راکر دو حالته 3 پین 13.5*30 میلی متر", "کلید راکر سه حالته 30x13.5 میلی متر"], mpn="KCD3")
    assert k[0] == k[1]
    k = keys(["کلید راکر KCD1-11 250VAC/3A", "کلید راکر KCD1-11", "کلید راکر KCD1-11"], mpn="KCD1-11")
    assert len(set(k)) == 1


# Why the current counts for a rocker although a relay's contact current does not: the stated currents of one KCD4 page are
# 16 A and 30 A, and the 30 A switches cost 425,000 and 436,000 toman against 116,000 and 267,520 for the 16 A ones; the 30 A
# KCD4-102N costs 306,596 against 45,665 and 54,583 for the silent ones. Shops do not round 16 to 30.
def test_rockers_of_different_current_are_different_parts_but_one_current_in_two_spellings_is_one_part():
    k = keys(["کلید راکر دو حالته 4 پین چراغ دار 16 آمپری KCD4", "راکر 2حالته قرمز4پین KCD4(16آمپر)",
              "کلید راکر دو حالته 4 پین چراغ دار 30 آمپری"], mpn="KCD4")
    assert k[0] == k[1]
    assert k[0] != k[2]


# --- 4. RS16 and RS26 selector switches: positions and poles ---------------------------------------------------
def test_selector_switches_differ_by_positions_and_poles_in_digits_or_words():
    k = keys(["کلید سلکتور پلاستیکی 6 حالته 1 پل RS16", "کلید سلکتور پلاستیکی RS16 شش حالته 1 پل",
              "کلید سلکتور پلاستیکی 7 حالته 1 پل RS16", "کلید سلکتور پلاستیکی RS16 هفت حالته 1 پل",
              "کلید سلکتور پلاستیکی 4 حالته 2 پل RS16", "کلید سلکتور پلاستیکی 4 حالته 1 پل RS16"])
    assert k[0] == k[1]
    assert k[2] == k[3]
    assert len({k[0], k[2], k[4], k[5]}) == 4


def test_rs26_selector_switches_of_other_poles_differ():
    k = keys(["کلید سلکتور پلاستیکی RS26 شش حالته 2 پل", "کلید سلکتور پلاستیکی 12 حالته 1 پل RS26"])
    assert k[0] != k[1]


# --- 5. Fuses: current (and the voltage of a glass fuse) ---------------------------------------------------------
def test_resettable_fuses_of_different_hold_current_are_different_parts():
    k = keys(["فیوز قابل برگشت - ریستی 250 ولت 0.1 آمپر کد TRF250", "فیوز قابل برگشت - ریستی 250 ولت 0.5 آمپر کد TRF250",
              "فیوز قابل برگشت - ریستی 250 ولت 2 آمپر کد TRF250"])
    assert len(set(k)) == 3


def test_glass_fuses_61ts_differ_by_current_and_not_by_the_voltage_some_shops_omit():
    k = keys(["فیوز شیشه ای7A-125V سایز 6.35X31 سری 61TS", "فیوز شیشه ای 8A-250V سایز 6.35X31 سری 61TS",
              "فیوز شیشه ای 9A-125V سایز 6.35X31 سری 61TS", "فیوز شیشه ای 8A-125V سایز 6.35X31 سری 61TS"])
    assert len({k[0], k[1], k[2]}) == 3
    assert k[1] == k[3]


# --- 6. KSD thermoswitches beyond KSD-301 -----------------------------------------------------------------------
def test_ksd9700_thermoswitches_of_different_trip_temperature_are_different_parts():
    k = keys(["ترموسوئیچ حرارتی 70 درجه 5 آمپر NC کد KSD-9700", "ترموسوئیچ حرارتی 90 درجه 5 آمپر NC کد KSD-9700",
              "ترموسوئیچ حرارتی 90 درجه 5 آمپر NO کد KSD-9700"])
    assert len(set(k)) == 3


def test_a_temperature_written_as_a_number_and_c_counts():
    k = keys(["سوئیچ دمای ترموستات KSD9700 250V 10A 45C", "سوئیچ دمای ترموستات فلزی 5 آمپر 45 درجه سانتیگراد KSD9700 45C",
              "سوئیچ دمای ترموستات فلزی 5 آمپر 85 درجه سانتیگراد KSD9700 85C"])
    assert k[0] == k[1]
    assert k[0] != k[2]


def test_a_ksd_transistor_or_ssr_is_not_given_a_temperature():
    assert keys(["ترانزیستور KSD1616A"])[0].startswith("chip:KSD1616A")
    assert keys(["رله حالت جامد SSR مرغوب 250VAC-10A مارک KUAN HSI کد KSD210AC6"])[0].startswith("chip:KSD210AC6")


# --- 7. Servos: rotation of 90, 120 and 270 degrees; 180 is the plain part ----------------------------------------
def test_a_servo_of_90_or_120_degrees_is_not_the_plain_180_degree_one():
    k = keys(["سروو موتور MG995 با زاویه چرخش 180 درجه", "سروو موتور MG995 با زاویه چرخش 90 درجه",
              "سروو موتور MG995 180D", "سروو موتور MG995 METAL"])
    assert k[0] == k[2]
    assert k[0] != k[1]
    k = keys(["سروو موتور دیجیتال MG996R دنده پلاستیکی 180 درجه", "سرو موتور 120 درجه MG996R"])
    assert k[0] != k[1]


def test_the_servo_rotation_rule_keeps_360_and_metal_gears_as_before():
    k = keys(["سروو موتور MG995 با زاویه چرخش 360 درجه", "سرو موتور دنده فلزی 360 درجه MG995"])
    assert k[0] != k[1]


# --- 7b. Piezo plates PZT8 (as PZT4): size, written either way round ---------------------------------------------
def test_pzt8_plates_of_different_size_differ_and_a_reversed_size_is_the_same_plate():
    k = keys(["پیزوالکتریک PZT8 PIEZO PZT8 30*13*3 MM", "پیزوالکتریک PZT8 PIEZO PZT8 50*17*6.5MM",
              "پیزو الکتریک سرامیکی 6.5*17*50 PZT8", "PZT8"])
    assert k[0] != k[1]
    assert k[1] == k[2]
    assert k[3] == "chip:PZT8:"


# --- 8. Solder wire: diameter -----------------------------------------------------------------------------------
def test_solder_wires_of_different_diameter_are_different_parts():
    k = keys(["سیم لحیم 0.3mm 40gr مارک Mechanic مدل TY-V866", "سیم لحیم 0.6mm 40gr مارک Mechanic مدل TY-V866",
              "سیم لحیم 0.4 میلی متر 40 گرمی مدل TY-V866", "سیم لحیم MECHANIC TY-V866 (0.4MM)"])
    assert len({k[0], k[1], k[2]}) == 3
    assert k[2] == k[3]


def test_a_diameter_on_something_that_is_not_solder_wire_does_not_split():
    k = keys(["کانکتور ZX-1 قطر 3mm", "کانکتور ZX-1 قطر 5mm"])
    assert k[0] == k[1]


# --- 9. Capacitors: solid or polymer kind ---------------------------------------------------------
def test_a_solid_polymer_capacitor_is_not_the_plain_electrolytic_of_the_same_value():
    k = keys(["خازن جامد-پلیمری 1000uF/16V سایز 12*10 مدل DIP اورجینال", "خازن 1000 میکرو فاراد 16 ولت JWCO",
              "16V 1000UF 10X12 TAIWAN WANYU SOLID STATE IN-LINE CAPACITOR ULR SERIES",
              "خازن جامد - سالید 1000uF / 16V"])
    assert k[0] != k[1]
    assert k[0] == k[2] == k[3]


def test_a_capacitor_that_says_electrolytic_keeps_its_kind_even_when_it_says_solid():
    k = keys(["خازن الکترولیت جامد 1000uF 16V", "خازن الکترولیت 1000uF 16V"])
    assert k[0] == k[1]


def test_a_tantalum_polymer_capacitor_stays_tantalum():
    assert "tantalum" in keys(["خازن تانتالیوم پلیمری 100uF 10V"])[0]


def test_an_smd_electrolytic_stating_its_can_size_stays_on_the_page_of_the_same_value():
    # Not split on weak evidence: only some titles give a can size, and shops write it both ways round (8x10, 10*8).
    k = keys(["خازن SMD الکترولیت 47uF / 16V سایز 6.3x5.4", "خازن SMD الکترولیت 47uF / 16V سایز 5x5.4",
              "خازن الکترولیت 47 میکرو فاراد 16 ولت SMD"])
    assert len(set(k)) == 1


# --- 10. Connectors: a complete male-and-female set is not a single gender ----------------------------------------
def test_a_complete_set_is_not_the_single_female_part():
    k = keys(["سوکت رابط حسگر هوا YC8-6P (FEMALE)",
              "YC8-6P MINSOO Complete Set (نرو ماده) رو پنلی قفلی Push/Pull 6-pin"])
    assert k[0] != k[1]


def test_a_male_plug_and_a_complete_set_differ_and_two_complete_sets_do_not():
    k = keys(["LEMO FGG-0B-307 (نری) سر کابلی - قفلی 7 پایه Push/Pull",
              "LEMO FGG-0B-307 Complete Set (نرو ماده) رو پنلی قفلی 7 پایه Push/Pull",
              "LEMO FGG-0B-307 COMPLETE SET رو پنلی"])
    assert k[0] != k[1]
    assert k[1] == k[2]


def test_a_male_to_female_cable_is_not_read_as_a_set():
    k = keys(["کابل جامپر نر به ماده 20 سانتی متر", "کابل جامپر نر به ماده 20 سانتی متر"])
    assert k[0] == k[1]


# --- verifier run 1 (commit e1b9bf1): latent false splits, found with constructed titles ----------------------------
def test_a_solid_word_does_not_make_a_ceramic_mylar_or_film_capacitor_a_polymer_one():
    for title in ["خازن سرامیکی 100nF 50V جامد", "خازن سرامیکی پلیمر 100nF 50V", "خازن مایلار 100nF 63V جامد",
                  "خازن فیلم پلیمری 100nF 63V"]:
        assert "polymer" not in keys([title])[0]


def test_a_servo_temperature_range_or_speed_is_not_a_rotation_angle():
    plain = keys(["سروو موتور SG90 9g"])[0]
    for title in ["سروو موتور SG90 9g دمای کار تا 90 درجه سانتیگراد", "سروو SG90 -30 to 90°C",
                  "سروو موتور SG90 سرعت 90 درجه در ثانیه"]:
        assert keys([title])[0] == plain
    assert keys(["سروو موتور SG90 زاویه 90 درجه"])[0] != plain


def test_a_fuse_or_selector_that_leaves_out_one_of_two_values_is_not_split_from_its_siblings():
    k = keys(["فیوز شیشه ای 5A سایز 6.35X31 سری 61TS", "فیوز شیشه ای 5A-250V سایز 6.35X31 سری 61TS"])
    assert k[0] == k[1]
    # positions without poles stay on the bare page instead of opening a page of their own
    assert keys(["کلید سلکتور RS16 4 حالته"]) == keys(["کلید سلکتور RS16"]) == ["chip:RS16:"]


def test_a_rocker_with_a_dual_rating_is_not_split_by_the_current_it_happens_to_quote():
    k = keys(["کلید راکر KCD1-11 6A 250V", "کلید راکر KCD1-11 10A 125V", "کلید راکر KCD1-11 250VAC/3A"], mpn="KCD1-11")
    assert len(set(k)) == 1


def test_gt2_belts_and_the_word_pair_are_not_pulley_or_set_splits():
    assert keys(["تسمه GT2-6 دور شفت 3 میلیمتر"])[0] == keys(["تسمه GT2-6"])[0]
    k = keys(["کانکتور XH2.54 نری جفتی", "کانکتور XH2.54 نری"])
    assert k[0] == k[1]


def test_a_smooth_idler_is_not_the_toothed_idler_of_the_same_bore():
    k = keys(["پولی هرز گرد 16 دندانه GT2-16 شفت 3 میلی متر مخصوص پرینتر سه بعدی",
              "پولی هرز گرد GT2-16 شفت 3 میلیمتری فاقد دندانه (مخصوص پرینتر سه بعدی)"])
    assert k[0] != k[1]


# --- verifier run 2 (commit 5e1d21f) -----------------------------------------------------------------------------
def test_a_dash_before_the_angle_is_a_title_separator_not_a_range():
    plain = keys(["سروو موتور دنده فلزی MG995 توان 13 کیلو - 180 درجه"])[0]
    assert keys(["سروو موتور دنده فلزی MG995 توان 13 کیلو - 90 درجه"])[0] != plain
    assert keys(["سروو موتور دنده پلاستیکی MG996R - 120 درجه"])[0] != keys(["سروو موتور MG996R"])[0]
    # a real range is still not an angle
    assert keys(["سروو SG90 دمای کار 0-90 درجه"])[0] == keys(["سروو SG90"])[0]


def test_known_limit_a_rocker_title_that_quotes_a_voltage_is_not_split_by_its_current():
    # Pinned, not wanted: a dual rating (6A 250V, 10A 125V) cannot be told from "16A 250V" in one title, so the current is
    # ignored whenever a voltage is quoted. KCD4 titles in the snapshot state the current without a voltage.
    k = keys(["کلید راکر KCD4 16A 250V", "کلید راکر KCD4 30A 250V"], mpn="KCD4")
    assert k[0] == k[1]


# --- verifier run 3 (commit aa0950f) -----------------------------------------------------------------------------
def test_a_solder_wire_diameter_written_with_a_comma_or_a_slash_is_the_same_wire():
    k = keys(["سیم لحیم 0.8mm مدل TY-V866", "سیم لحیم 0,8 mm مدل TY-V866", "سیم لحیم 0/8 میلیمتر مدل TY-V866",
              "سیم لحیم 1.0mm مدل TY-V866"])
    assert k[0] == k[1] == k[2]
    assert k[0] != k[3]


def test_selector_poles_written_in_words_are_read_and_plastic_is_not_a_pole_count():
    k = keys(["کلید سلکتور پلاستیکی 4 حالته 2 پل RS16", "کلید سلکتور RS16 چهار حالته دو پل",
              "کلید سلکتور RS16 4 حالته تک پل", "کلید سلکتور RS16 4 حالته 1 پل"])
    assert k[0] == k[1]
    assert k[2] == k[3]
    assert k[0] != k[2]
    assert keys(["کلید سلکتور 12 پلاستیکی RS16"]) == ["chip:RS16:"]


def test_a_piezo_plate_size_with_units_or_a_pack_count_in_front_is_the_same_plate():
    k = keys(["پیزوالکتریک PZT8 PIEZO PZT8 50*17*6.5MM", "پیزوالکتریک PZT8 50mm*17mm*6.5mm",
              "پیزوالکتریک PZT8 بسته 10*20 عددی 50*17*6.5"])
    assert k[0] == k[1] == k[2]


# --- verifier run 4 (commit 438d3cc) -----------------------------------------------------------------------------
def test_a_decimal_comma_or_slash_is_read_as_a_decimal_in_pulleys_fuses_and_rockers():
    k = keys(["پولی 20 دندانه GT2-20 شفت 6.35 میلی متر", "پولی 20 دندانه GT2-20 شفت 6,35 میلی متر",
              "پولی 20 دندانه GT2-20 شفت 6٫35 میلی متر", "پولی 20 دندانه GT2-20 شفت 6 میلی متر"])
    assert k[0] == k[1] == k[2]
    assert k[0] != k[3]
    k = keys(["فیوز قابل برگشت 0.5 آمپر کد TRF250", "فیوز قابل برگشت 0,5 آمپر کد TRF250",
              "فیوز قابل برگشت 0/5 آمپر کد TRF250", "فیوز قابل برگشت 5 آمپر کد TRF250"])
    assert k[0] == k[1] == k[2]
    assert k[0] != k[3]
    k = keys(["کلید راکر دو حالته 3 پین 13.5*30", "کلید راکر دو حالته 3 پین 13,5*30", "کلید راکر دو حالته 3 پین 13.5*16"], mpn="KCD3")
    assert k[0] == k[1]
    assert k[0] != k[2]
