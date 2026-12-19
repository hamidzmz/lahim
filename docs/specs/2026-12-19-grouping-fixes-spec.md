# Technical Specification: Grouping fixes from the 2026-12-19 review

- **Document ID**: SPEC-20261219-GROUPING-FIXES
- **Date**: 2026-12-19
- **Author**: Claude (side session)
- **Status**: Approved for implementation by "Yes, fix them" (owner, chat of 2026-12-19); section 9 records the defaults taken
- **Target Branch**: `fix/grouping-review-defects` (created at implementation)
- **Intent Reference**: `docs/intent/2026-12-19-grouping-fixes.md`
- **Evidence**: `docs/reports/2026-12-19-grouping-review.md` and `docs/reports/2026-12-19-grouping-review/` (dumps, verdict TSVs, detector output). Counts below are from that report on the snapshot of 2026-12-17 (51,115 offers, 32,032 parts).

---

## 1. Summary and Scope

- **Summary**: six rule changes in the offline matcher (`partscan/normalize.py`, `partscan/matching/canon.py`), each pinned by real listing titles, that stop unlike products sharing a page, join pages that hold the same part, and stop a count of positions being read as a pack size.
- **Goals**: reduce the detector counts of the six defect families; keep the evaluation no worse; leave every price, flag and authenticity value as the crawl recorded it.
- **Non-goals**: price-flag changes (report defect 8); LM2596 module variants, ESP32 board models and the CH340 boards (owner decisions, section 9); word-order normalization of `unknown:` keys; any UI, API, schema or design change; any edit to `data/eval`; any shop contact; committing a rebuilt `data/parts.db`.
- **Order of work** (smallest, safest first): D5 packages, D4 thermistors and arrays, D6 pack price, D2 splits, D3 voltage versions, D1 non-part keys. Each defect is one commit with its tests, so a verifier FAIL reverts one rule.

---

## 2. Design and Data Flow

```text
shop crawl (done)  ->  data/parts.db offers
partscan.matching.build  ->  identify()  ->  part_key per offer      <- every rule below lives here
partscan.search.index    ->  part_stats, flags, FTS                  <- read only by this change
                                  |  read-only
                                  v
                      FastAPI -> web (unchanged)
```

- **Data flow**: `identify(title, mpn, package, category)` in `partscan/matching/canon.py` picks a part number (`_pick_mpn`), a package (`partscan.normalize.package`), a form (`detect_form`), and then builds the key. `resolve_packages` runs after all offers are identified and fills missing packages from the family. `pack_qty` in `partscan/normalize.py` runs in the crawl pipeline and the unit price is `price / pack`.
- **Plane isolation (L6)**: only `partscan.matching.build` and `partscan.search.index` write the database, offline. Validation uses scratch rebuilds of a copy; the API stays read-only.
- **Timing (L7)**: the build already runs offline; the new rules are regex and table lookups per offer, no extra pass over the database except one in `resolve_packages` (section 4, D2).

---

## 3. Contracts

### 3.1 Storage and data
- No table, column or index changes. Part keys change for the affected offers; `part_stats`, `part_fts` and `offer_part` are rebuilt by the normal jobs.
- **Snapshot compatibility**: the web and API need no change. A rebuilt snapshot is a separate release step (owner decision 6).
- `pack_qty` (D6) is written by the crawl pipeline (`partscan/pipelines.py`) into `offers.pack_qty` and `unit_price_toman`. Because the existing snapshot holds the old values, the fix reaches users only after either a fresh crawl or a re-derivation step. Implementation must state which (see D6, "How it reaches the data").

### 3.2 API
- No endpoint, model, bound or error `code` changes (L1, L7, L8 unaffected).

### 3.3 Web
- None. Persian labels for the new thermistor key, if it shows a name, come from the existing form label catalog; check `web/src/lib/labels.ts` for the `passive` family before adding a name that would reach the UI (L4).

---

## 4. Rules, tests and expected effect

Each defect gives: the rule, the files, pinning titles (real listings quoted in the report), expected effect, risk. Titles are tested in `tests/test_matching_grouping.py` with the file's `key(title, mpn, package, category)` helper. Tests assert **properties** (two titles share or do not share a key; a key has or has no package) and, where stated, the exact key; exact key spelling is the implementer's choice unless noted.

### D5. Unknown package words (report K5; 191 titles) — do first

- **Rule**: add `TO-126`, `TO-263` (with `D2PAK`), `SOT-223`, `SOT-89`, `TO-3P` (with `TO-3PE`), `TO-39` and `TO-251` (with `IPAK`) to `_PACKAGES` in `partscan/normalize.py` (before `TO-3`, so `TO-3P` is not read as `TO-3`; the existing `\bTO-?3\b` already needs a word boundary) and to `_PKG_ALIASES` in `partscan/matching/canon.py`. Decision (owner question 4): each gets its own key; none joins `_SMD_FAMILY` except as already true for `SOT-23`. A package named in the title wins over the suffix guess, as today.
- **Tests**:
  - "ترانزیستور BD139 نوع NPN پکیج TO-126" and "ترانزیستور BD139 پکیج TO126 - بسته 200 عددی" both key to `chip:BD139:TO-126` (today `chip:BD139:DIP`).
  - "ترانزیستور BD140 پکیج TO-126 - بسته 1 عددی (تکی)" keys to `chip:BD140:TO-126` (today `chip:BD140:TO-220`).
  - "ترانزیستور ماسفت FQA28N50 پکیج TO-3P" has package `TO-3P`; "ماسفت قدرت FMV23N60ES نوع N-Channel ژاپنی مارک FUJI پکیج TO-3P" the same.
  - "رگولاتور 3.3 ولت AMS1117 SMD پکیج SOT-223" and "رگولاتور 5 ولت AMS1117 SMD پکیج SOT-89 کپی" key to different packages (SOT-223 vs SOT-89).
  - A title naming TO-220 is unchanged (regression guard).
- **Expected effect**: `python scripts/grouping_review.py detect` section K5 shows 0 titles whose key package is DIP, none or another package; `chip:BD139:DIP` and `chip:BD140:TO-220` disappear in favour of TO-126 keys (52 offers).
- **Risk**: families whose only known package was a wrong one now get several packages, so `resolve_packages` may leave more package-less titles unresolved (share below 0.85). Measure the change in "no-package chip offers" (10,823 today) and accept a small rise only if it is wrong packages leaving.

### D4. Thermistors, arrays, pots, LDR, varistors and shunts filed as resistors (K4; 249 offers, 117 groups)

- **Rule**: in `passive_identity` (`partscan/matching/canon.py`), extend the resistor exclusion `متغیر|پتانسیومتر|ولوم|trim` with `حرارتی|ntc|ptc|ترمیستور|thermistor|اری|array|شبکه|ldr|نوری|فتو|varistor|وریستور|ورایستور|شانت|shunt`. A thermistor (`ntc`/`ptc`/`حرارتی`/`ترمیستور`) gets `thermistor <ntc|ptc> <value>Ω` as its key (new, small branch); the others fall through to a title key (`unknown:`) exactly as `ولوم` does today. Keep `sip`-package resistor networks that state a pin count as their own key only if a test title in the data supports it; otherwise title key.
- **Tests**:
  - "مقاومت حرارتی 10 کیلو اهم 5 درصد NTC" and "NTC مقاومت حرارتی 10K" do not key to any `passive:resistor …` key, and share one thermistor key with each other.
  - "مقاومت اری 10K اهم 9 پایه" and "مقاومت اری 10K اهم 7 پایه" do not key to a `passive:resistor …` key.
  - "مقاومت 10 کیلو اهم 1/4 وات 5 درصد" still keys to `passive:resistor 10kω 1/4w axial` or its D2 successor (guard).
  - "مقاومت 330 اهم SMD 1210" and "مقاومت اری 330 اهم 0603x4" do not share a key.
- **Expected effect**: `passive:resistor 10kω tht` (21 offers, all thermistors and arrays) disappears; detector K4: 249 offers in 117 groups falls to under 10 offers; the first result for `resistor 10k` is a plain resistor page.
- **Risk**: "اری" is also a substring of other Persian words. Match whole words only (`(?<![؀-ۿ])اری(?![؀-ۿ])`) and add a test with a title containing "ماری" or "قاری" if one exists in the snapshot (check with the detector before merging). A true resistor title that says "ضد حرارتی" would be lost to the thermistor branch; run the detector and read all 249 hits' reverse (resistor titles now filtered) in a seeded sample of 40.

### D6. "N تایی" read as a pack of N (K7; 206 offers without a pack word, about 100 to 130 wrong, all 54 DIP switches)

- **Rule**: in `pack_qty` (`partscan/normalize.py`) the second alternative `(\d{1,5})\s*(?:عددی|تایی)\b` counts as a pack only when the title has a pack word (`بسته|پک|pack|عمده|رول|bulk`) **or** the title does not contain a position/element noun. Guard nouns (a constant `_COUNT_NOUNS`): `دیپ ?سوئ?یچ|پیانویی|ماژول[^|]{0,40}(?:led|ال ای دی)|ال ای دی[^|]{0,40}(?:حلقه|حلقه‌ای|مربعی|خطی|نواری)|تابلو|ریسه|ترمینال|پین ?هدر|ولوم|کانکتور`. The first alternative (an explicit "بسته N عددی", "پک N", "pack of N") is unchanged, so "دیود 1N4007 میک کد Silvana-D03 بسته 50 عددی" stays 50.
- **Tests** (`pack_qty` returns):
  - "دیپ سوئیچ 10 تایی پیانویی تایوانی آبی (OXO) DPL-10" → 1 (today 10, unit price 1,410 instead of 14,100).
  - "دیپ سوئیچ 4 تایی SMD" → 1; "دیپ سوئیچ 12 تایی DIP" → 1.
  - "ماژول ال ای دی RGB 5050 مربعی 16 تایی برنامه پذیر WS2812" → 1; "ماژول LED RGB حلقه ای 8 تایی WS2812" → 1.
  - "تابلو کلید مینیاتوری جعبه توکار 12 تایی IREAL" → 1.
  - "دیود 1N4007 میک کد Silvana-D03 بسته 50 عددی" → 50; "ماژول سنسور دما و رطوبت DHT11 - بسته 10 عددی" → 10; "باتری قلمی شارژی 2 عددی برند 4000mA – CFL" → 2 (no guard noun: a real 2-pack, unchanged).
- **Expected effect**: of 1,465 offers with pack size above 1, the 54 DIP-switch and 19 LED-module offers fall to 1, and the detector's "no pack word" count drops from 206 to the true packs only (batteries, sets); unit prices for those 73 offers rise by the factor N, which is the intended correction.
- **How it reaches the data (L2)**: `pack_qty` and `unit_price_toman` are stored per offer by the crawl pipeline, so a rebuild of matching and index alone will not change them. Implementation must pick one and record it in the plan entry: (a) re-derive `pack_qty` and `unit_price_toman` for all offers in an offline step from the stored `title` and `price_toman` (the inputs are in the `offers` table), or (b) wait for the 2026-12-19 crawl. The crawl in progress already uses the old `pack_qty`, so (a) is recommended. This is an offline job (L6, L7) and must not run on a request path. A price changed by this step is a correction to a recorded derivation, not a new price; the original `price_toman` is never altered.
- **Risk**: a guard noun that blocks a genuine pack ("ترمینال بلندگو 4 تایی" is possibly a 4-pack). Both readings exist in the sample; the rule errs toward one piece, because a pack misread as one piece shows a *higher* price (safe), while a position count read as a pack shows a *lower*, flattering price (the failure the report found). Owner question 5 covers sets.

### D2. Splits of one part (about 1,450 offers)

Six sub-rules, each its own commit and test group.

- **D2a. Resistor `tht` and `axial`** (307 value-and-power pairs, 463 offers on the smaller side). Cause (verified): roboeq's own package field says `AXIAL` and the matcher uses it as the package; every other offer gets the default `THT`. Rule: in `passive_identity`, map the packages `AXIAL`, `THT` and empty to `THT` for resistors (keep `SIP`, `DIP`, sizes). Tests: "مقاومت 10 کیلو اهم 1/4 وات 5 درصد" with package `AXIAL` and "مقاومت 10K اهم 1/4W" with package `""` give one key. Effect: `passive:resistor 10kω 1/4w axial` (11) and `… tht` (2) merge; detector S6 pairs fall from 307 to 0.
- **D2b. `SMD` against a specific SMD package** (82 families, 144 offers). Rule: in `resolve_packages`, an offer whose package is the generic `SMD` is moved to the family's dominant **specific** SMD-family package when that package covers at least 85% of the family's specifically packaged offers (the same share as the existing rule, counted among `SOIC`, `TQFP`, `QFN`, `SOT-23`, `TSSOP` only). Also map `LQFP` to the `TQFP` key (the STM32 suffix table returns `LQFP` for `T6`, the title regex returns `TQFP` for both words). Tests: "آی سی تایمر SMD NE555" and "NE555DR" with the `555` family sharing `SOIC`; "STM32F103C8T6" with an LQFP suffix and a title saying TQFP share a key. Effect: `chip:555:SMD` (2) joins `chip:555:SOIC`; `chip:STM32F103C8:LQFP` (8) joins `:TQFP` (11). Risk: a family that really sells both SOIC and a generic SMD part, which the 85% share protects.
- **D2c. No-package keys with a packaged sibling** (108 families, 302 offers, for example `chip:555:` 10 offers, `chip:ATMEGA328P-U:` 2). Rule: the existing 85% dominance rule is kept; do not lower it. `ATMEGA328P-U` (2 identical icka offers, 1,455,300 toman) is not an official Atmel code (`-PU` is the DIP one), so mapping it to DIP is a guess; it is left as a known gap unless the owner confirms the shop's meaning, in which case `U` joins `_PKG_SUFFIX_AVR` as `DIP` with a test. No test is written for it in this change. The 555 offers titled only "NE555" stay a package-less group because `555` has three real packages (DIP 30, SOIC 18, none); that is honest, and the report keeps it as a known gap.
- **D2d. Voltage suffix spelling** (14 families, 67 offers). Covered with D3 (one table normalizes `-5V`, `-5.0`, `-5`).
- **D2e. Module model with or without hyphen** (9 families, 21 offers: `HC-05` 11 and `HC05` 12, `HC-06`, `MB-102`, `BT-5.0`, `HW-685`, `APDS-9960`). Rule: in `module_core`, remove a hyphen between a 2 to 5 letter prefix and the digits when building the key (the displayed name may keep the first spelling seen). Tests: "ماژول بلوتوث HC-05 اورجینال بدون برد کمکی" and "ماژول بلوتوث HC05" share a key; "ESP-12E" keeps its meaning (existing tests guard). Risk: models where the hyphen separates two different families (`LM-317` is not in this branch). Run the key-movement audit.
- **D2f. Word order in `unknown:` keys** (257 groups, 454 offers): **not implemented** (see the intent's non-goals). The detector output stays as a known gap.
- **Expected effect (D2 total)**: detector S1 to S6 sum falls from about 1,450 to under 400 offers (D2f stays); no chip or resistor page loses an offer to a different part.

### D3. Different voltage versions on one page (K6; 160 offers in 14 groups)

- **Rule**: new chip rules in `_CHIP_RULES` for `LM2575`, `LM2576` and `LM2596` with `S`/`T`/`HV` forms, and a wider voltage table for `LM1117` and `AMS1117`: `^(LM25(?:75|76|96)(?:HV)?)([ST])?(?:-?(3\.3|5\.0?|12|15|ADJ)V?)?$` and `(1\.2|1\.5|1\.8|2\.5|2\.85|3\.3|5\.0?|ADJ)`. The family becomes `<base><S|T>-<voltage>` with `5`, `5.0`, `5V` all normalized to `5.0`, `3.3V` to `3.3`, `12V` to `12`. `chip_identity` takes an optional `title` argument; when the part number carries no voltage and the title states one in words or digits ("رگولاتور 3.3 ولت AMS1117", "رگولاتور 12 ولت LM2576T کپی", "ADJ", "قابل تنظیم", "متغیر") the voltage is appended; a title with no voltage keeps the bare family (a bare `AMS1117` page is honest: version not stated). `identify` passes the title. The existing `LM317` family is unchanged.
- **Tests**:
  - "رگولاتور 3.3 ولت LM2576T کپی", "رگولاتور 5 ولت LM2576T کپی", "رگولاتور 12 ولت LM2576T کپی" and "رگولاتور LM2576T ADJ کپی" give four different keys.
  - "LM2596S-5V" and "LM2596S-5.0" give one key; "LM2596T-5" and "LM2596T-5.0" give one key.
  - "رگولاتور 3.3 ولت AMS1117 SMD پکیج SOT-223" and "رگولاتور 5 ولت AMS1117 SMD پکیج SOT-89 کپی" give different keys; "AMS1117-3.3" and "AMS1117-3.3V" give one.
  - `LM1117` and `LM317T` behaviour is unchanged (guard tests).
- **Expected effect**: detector "groups whose titles state two or more voltage versions" falls from 14 groups and 160 offers to 0 or 1; S1 falls from 14 families to 0; `chip:LM2576T:TO-220` (31 offers) splits into one page per voltage, with the largest page the 5 V part.
- **Risk**: a title that names two voltages ("5V 3A"), where the number is the *current or input* rating. Use the voltage only from the set above and only when it appears next to `ولت` or `V`; test "ماژول رگولاتور AMS1117 ورودی 12 ولت خروجی 3.3 ولت" (if it exists) and decide the output voltage from the word `خروجی`. The cost of a miss is a bare-family page, never a wrong merge. The family `AMS1117` already lists `-3.3|-5.0|-ADJ` in one rule; the new rule replaces it, so the old key spellings must be covered by tests.

### D1. Non-part keys (K1/K2; 1,604 offers in 273 candidate groups, about 700 in wrong merges)

- **Rule A (certain)**: extend `_NOT_MPN` in `partscan/normalize.py` so these never become part numbers: weights and volumes `\d+(\.\d+)?(G|GR|KG|CC|ML|L)`, connector series `DB\d{1,2}|RJ\d{1,2}|USB\d(\.\d)?|HDMI|VGA|KF\d{3}R?|XH|JST|PH2?`, wire gauges `AWG-?\d+[A-Z]?`, lumens `\d+LM`, tolerances `\d+PPM`, shaft and diameter codes `OD\d+MM`, `\d+-?(SEGMENT|PIN|LIGHT)`, and `NEMA\d{2}`. After the change these titles fall to a title key (`unknown:`) or to the next candidate part number, never `chip:100G:`.
- **Rule B (owner decision 3, recommended)**: a short table of series whose part number is a **family** and whose spec decides the part: motor gear boxes (`ZGA12`, `ZGA25`, `ZGA37`, `25GA`, `ZGB25`: add RPM and voltage), thermoswitches (`KSD-301`: trip temperature and NO/NC), terminal blocks (`KF128`, `KF300`, `KF301`, `KF350`: pin count and pitch), relays (`HLS6-23F`: coil voltage), displays on a driver chip (`HD44780`, `ST7789V`, `ST7920`: size). The key becomes `chip:<series>:<spec>` using the spec regexes already used elsewhere (`(\d+)\s*(RPM|دور)`, `(\d+)\s*(پین|PIN)`, `(\d+(?:\.\d+)?)\s*(درجه|°)`, `(\d+(?:\.\d+)?)\s*(ولت|V)`, `(\d(?:\.\d+)?)\s*(اینچ|inch)`), and an offer that states no spec keeps the bare series key.
- **Rule C (not recommended)**: a generic spec signature for any chip-keyed offer in a non-semiconductor shop category. In the 30-group sample 17 groups are coherent today (servo models `SG90` and `MG995`, rocker switches, relays) and would be cut by colour or brand words.
- **Tests (A)**: `is_spec_token` is true for `100G`, `250G`, `10CC`, `120CC`, `DB15`, `DB25`, `RJ45`, `AWG28`, `80LM`, `20PPM`, `OD19MM`; "سیم لحیم 0.8 میلی متر 100 گرم طرح ASAHI" and "پودر اسید فریک کلراید مدار چاپی 100 گرمی" do not share a key; "خمیر فلاکس 10cc سرنگی AMTECH" and "رنگ محافظ مدار چاپی UV آبی 10CC" do not share a key; "سوکت کامپیوتری 15 پین صاف مادگی DB15" has no `chip:` key. Guard: `IRF3205`, `LM2596`, `ATMEGA328P`, `1N4007`, `SG90`, `MG995` unchanged.
- **Tests (B)**: "موتور گیربکس ZGA12 100RPM" and "موتور گیربکس ZGA12 600RPM" differ; "ترموسوئیچ حرارتی قابلمه ای 80 درجه 10 آمپر NC کد KSD-301" and "… 45 درجه 10 آمپر NO کد KSD-301" differ; "ترمینال پیچی 2 پین KF350" and "ترمینال پیچی 3 پین KF350" differ; "رله 12 ولت … HLS6-23F" and "HLS6-23F 5VDC" differ; two titles of the same spec share a key.
- **Expected effect**: of the top-40 groups, `chip:100G:SMD`, `chip:250G:`, `chip:10CC:`, `chip:DB15:`, `chip:7-SEGMENT:` (A, plus B or an anode/cathode word for 7-segment, owner decision), `chip:ZGA12:` and `chip:KSD-301:TO-3` are gone or split into coherent pages. K1 and K2 detector candidates fall from 273 groups to under 100, and the estimated wrong-merge offers from about 700 to under 150.
- **Risk**: a series table is data to maintain; A alone cannot split `ZGA12`. The `TO-3` label on `KSD-301` comes from the word `قابلمه` (pot-shaped), which is not a semiconductor package; with Rule B the key no longer carries `TO-3`. Splitting too finely (colour, brand) is what Rule C does and what A and B avoid.

---

## 5. Invariant and Governance Impact

### 5.1 Product invariants
- **L1, L3, L4, L9, L10, L11**: not applicable (no API, URL, UI, input, accessibility or observability change).
- **L2**: no price is created or altered. D6 corrects a derived per-piece price from its recorded inputs and shows the pack size as before. Flags, `from_original/copy/unknown`, flagged-never-cheapest and class separation are unchanged and guarded by existing tests. Moving offers between pages changes the "from" values of the pages concerned; this is recorded per defect in the plan's verification section.
- **L5**: no shop contact.
- **L6, L7**: offline build only; scratch rebuilds, not the committed file; the API stays read-only.
- **L8**: no query change.
- **L12**: section 6.

### 5.2 SDLC governance
- **S1**: nothing is sent to a shop or third party. **S2**: no protected path read or written. **S3**: no test removed, deselected or loosened; `data/eval` untouched and a `git diff -- data/eval` of zero lines is part of the acceptance. **S4**: the snapshot release is separate and follows the Docker/LFS procedure of the 2026-12-18 release. **S5**: this chain.

---

## 6. Verification and Test Matrix

| Level | Scope | Command or check | Acceptance criterion |
|---|---|---|---|
| Python | The rules above | `.venv/Scripts/python -m pytest tests/test_matching_grouping.py -q` | all existing 217 pass; every title in section 4 has a passing test; counts reported |
| Python | Whole suite | `.venv/Scripts/python -m pytest` | all pass; against a rebuilt scratch snapshot copy placed as `data/parts.db` only temporarily (as in verifier run 13), restored afterwards |
| Evaluation | Gold labels, read-only | `python -m partscan.matching.evaluate --db <scratch copy> --report <scratch>/report.json` | dev wrong merges at most 7 and precision at least 0.972; held-out wrong merges at most 1; Torob titles wrong merges at most 10, precision at least 0.971, recall at least 0.920; `git diff -- data/eval` empty |
| Audit | Heuristics | `python scripts/audit_grouping.py --db <scratch copy> --out <scratch>/audit` | copy dearer 5 or fewer, mixed package 4 or fewer, outlier 1 or fewer |
| Detectors | The six families | `python scripts/grouping_review.py detect --db <scratch copy>` | K1 candidates, K4, K5, S1 to S6, K7 counts at or below the targets in section 4; no detector rises |
| Torob cards | Merge and split on saved cards | `python scripts/grouping_review.py torob` | wrong merges on the 668 offers at most 10; merged cards of the 513 not above 48 unless owner decisions 1 and 2 change them; Lahim extra pages not above 23 |
| Hand verdicts | Same 40 + 100 + 20 groups | re-read `top40-keys.json`, `random100-keys.json`, `eval9-keys.json` on the scratch copy; update the verdict TSVs in a new folder; `python scripts/grouping_review.py tally --dir <new folder>` | fewer `WRONG_MERGE` and `WRONG_LABEL` groups than 9 + 10 and 2 + 6; no group that was `OK` becomes worse |
| Key movement | Every offer whose key moved | script over parent vs HEAD on all 51,115 titles, seeded sample of 150 moves read by hand | 0 wrong moves; list of all moved offers kept as evidence |
| Independent | Verifier agent | `.claude/agents/verifier.md` | PASS with recorded evidence in the plan entry |
| Web | lint, types, build, browser | not applicable | state "no web change" in `REVIEW.md` |

Failure taxonomy as in `.claude/rules/agent-independent-verification.md`. A flaky run is repeated once and recorded twice. Do not run scratch rebuilds while the 2026-12-19 crawl is using the CPU unless they are single-process and low priority; record the start and end times.

---

## 7. Rollout

1. Owner answers section 9; the plan entry gets `Authorized-By` and the quoted chat evidence.
2. One branch, one commit per defect, tests first. Verifier after each of D5, D4, D6, then D2, D3, D1.
3. Scratch rebuild and the matrix above; numbers go into `docs/MATCHING.md` (a "Rules added 2026-12-19" section in the style of the 12-18 tables) and the plan entry's Verification Gate.
4. Merge only on the owner's instruction. Then the owner decides the snapshot release (D6 re-derivation included).

---

## 8. Risks (summary)

| Risk | Defect | Guard |
|---|---|---|
| A real part loses its page because a spec word looks like a series token | D1 | guard titles in tests; detector run; key-movement audit |
| Thermistor branch swallows a plain resistor | D4 | whole-word match; reverse sample of 40 |
| Pack misread the other way (a real pack read as one piece) | D6 | rule errs toward higher price; owner question 5 |
| Old saved links to changed keys stop working | all | known and accepted in the 2026-12-18 fixes; mention in the release note |
| Re-derived pack prices disagree with the crawl in progress | D6 | the re-derivation reads stored inputs only and is recorded in the plan |
| Splitting by voltage reduces a page's offer count and so its apparent popularity | D3 | none needed; the 5 V and 3.3 V parts are different parts |

---

## 9. Owner Decisions (defaults taken from "Yes, fix them")

The owner approved fixing the defects but gave no separate answer to these. Defaults used: 1 and 2 unchanged (not touched), 3 = D1 Option A with B, 4 = own keys for SOT-223, SOT-89 and TO-263, 5 = one piece, 6 = re-derive `pack_qty` offline but do not rebuild or commit `data/parts.db`, push or merge yet (a fresh full crawl is running; the new snapshot is built from it after these rule changes).

1. LM2596 modules: keep display, current-limit, HV and fixed-12 V versions together (today) or split them. Not changed by this spec unless answered.
2. ESP32 boards: one page per chip (today) or one per board model. Not changed unless answered.
3. D1: Option A only, A with B (recommended), or C.
4. D5: own keys for SOT-223, SOT-89 and TO-263 (recommended) or fold into the `SMD` key.
5. D6: for sets and position counts ("سیم برد بوردی 65 تایی", "دیپ سوئیچ 10 تایی"), keep one piece (recommended) or divide.
6. Whether to rebuild and commit a new `data/parts.db` (Git LFS) after the merge, and whether D6 re-derives `pack_qty` offline (recommended) or waits for the next crawl.

---

## 10. Implementation notes (deviations from sections 4 and 9, found while measuring)

Recorded so the spec matches the code at the implementing commit.

- **D6 guard nouns narrowed.** The first version also guarded `ترمینال`, `پین هدر`, `ولوم` and `کانکتور`. The offline re-derivation list showed those hits are mostly real packs ("ولوم 5 تایی هولدر دار مدل P120" at 35,600 is a 5-pack; "ترمینال بلندگو 4 تایی" is probably a 4-pack), so only nouns seen to count positions or elements stay: DIP and piano switch, LED module or ring, breaker panel, LED string. 85 offers are corrected (54 DIP switches, the LED modules and rings, the breaker panels), against about 100 to 130 estimated in the report.
- **D2e module hyphen is corpus-aware.** A blanket hyphen strip renamed 296 module keys (582 offers) to merge about ten. It now runs in `resolve_packages` and joins `HC-05` to `HC05` only when both spellings are in the build.
- **Generic SMD package field.** A shop's own package field of `SMD` is weaker than a specific case in the title (`SOT-223`, `SOT-89`, `TO-263`, `SOIC`, ...): 16 SOT-223 and 11 SOT-89 titles were still keyed `SMD` after D5 for this reason.
- **`S` suffix.** `LM2575/76/96` ending in `S` is TO-263 (`T` is TO-220). Without it, after TO-263 became a package the bare `LM2596S-ADJ` titles dropped from 16 offers in one page to 7 package-less ones, because the family no longer had one dominant package.
- **`LQFP` and `TQFP`.** The title regex reads both words as `TQFP`, the STM32 suffix table returns `LQFP`; when both appear the part-number suffix wins, which keeps the existing test for `chip:STM32F103C8:LQFP` unchanged (no existing test was edited).
- **`AMS1117CD`.** The voltage rule keeps the `CD` (TO-252) family separate from `AMS1117`, as the old data did.
- **D1 Option B scope.** The series table covers `ZG[AB]nn`, `25GA`, `nnKTYZ` (RPM), `KSD-301` (temperature, NO/NC), `KFnnn` (pins, pitch), `HLS6-23F` (coil voltage), `HD44780`, `ST7789V`, `ST7920` (size). The gear motors are keyed by RPM and, when the title states it, the voltage (a voltage-less title and a voltage-stated one of the same RPM are two keys; this was chosen over merging 12 V and 24 V motors).
- **Not done (as specified):** word-order normalization of `unknown:` keys; the `ATMEGA328P-U` suffix; Option C; the LM2596 and ESP32 variant questions.
- **Residual groups** the review called wrong merges that no rule here addresses: `module:WS2812 MODULE`, `module:ST7789V DRIVER`, `chip:P120`, `module:XH-M543 MODULE`, `passive:crystal 25.000mhz`. They are candidates for a follow-up intent.

### Changes after verifier run 1 (FAIL on `f7ee10c`, findings F1 to F9)

- **D4 thermistors**: no shared `passive:thermistor …` page. The key mixed SMD, bead, axial and waterproof-probe thermistors (F3) and its English name had no Persian label (F2, `web/src/lib/labels.ts` `PASSIVE_FA`). Thermistors now keep a title key like arrays and pots, so the spec's "own key" sentence in D4 is withdrawn. No web change.
- **D3 rules** live in `_VOLTAGE_RULES`, consulted by `chip_identity` only. `_pick_mpn` once preferred `LM2596` over a module's own model (`HW411`) because a rule recognised it (F4).
- **D2b denominator** counts TO-252, TO-263, SOT-89 and SOT-223 as specific SMD cases, so "LM317 SMD" is no longer guessed to be SOIC (F5).
- **D1B motors**: RPM keeps decimals (7.5 is not 5; F1) and the voltage joins the key when the title states it (F6); `G5V-1` joins the relay series; `4KG.CM` and `6P4C` are spec tokens (F9).
- **Spec section 6 thresholds not met, for the owner to waive or set again (F7)**: audit "copy dearer than original" is 6 against 5 (the new group is `module:HC05 MODULE`, a 535k original against a 600k copy from the shops' own labels, after `HC-05` and `HC05` merged); the non-part chip candidates fell from 273 to 212 groups, not under 100 (the rest are mostly coherent model-number groups such as servos and switches, which Option C would cut); S5 word-order variants of `unknown:` keys rose from 257 to 263 groups because arrays and thermistors now have title keys; the spec's hand-verdict re-read was done only for the 20 groups that were wrong merges (15 coherent now), not for all 160.

### Changes after verifier run 2 (FAIL on `0da0335`, findings V2-1 to V2-5)

- **V2-1** the series spec regex searched the whole title, so the `5V` inside the relay model `G5V-1` was read as a coil voltage when the title put the model first ("رله G5V-1 12VDC"). The family token is now removed from the title before any spec regex runs. Tests pin both word orders.
- **V2-2** the voltage version table was shared: "AMS1117 12V" became `AMS1117-12`. Each family now accepts only its own versions (LM2575/76/96: 3.3, 5.0, 12, 15, ADJ; LM1117/AMS1117: 1.2, 1.5, 1.8, 2.5, 2.85, 3.3, 5.0, ADJ).
- **V2-4** a package-less title was guessed from package counts that the generic-`SMD` rule had just inflated (`74HC574`, `HCPL3120`). Package counts are now taken before any generic `SMD` title moves, and the `SMD` move runs last.
- **V2-3, known gap, not a waiver of a rule**: `chip:BD140:TO-220` keeps 7 roboeq copy offers because roboeq's own package field says `TO-220`; a shop's stated package field still wins over the part's true case. BD140 sits on four pages (TO-126, TO-220, none, DIP).
- **V2-5** `scripts/grouping_keymove.py` labels two kinds of move with the wrong cause (KSD-301 as D3, "2.4G" as D2e). The moves are right; the labels are heuristics.

### Changes after verifier run 3 (FAIL on `1b4aad0`, findings V3-1 to V3-6)

- **V3-1** the relay coil voltage is the first voltage that is a coil voltage (3, 5, 6, 9, 12, 18, 24, 48); a contact rating (250VAC, 30VDC) printed first is not read as the coil.
- **V3-2** a title that says SS, SSOP, MSOP or TSSOP is never moved into SOIC by the generic-`SMD` rule (`attrs["case_word"]`; one live offer, a PIC16F1829 `SS`, was merged into SOIC before).
- **V3-3** a display font (5x8, 5x10, 5x7) is not the display size, and a terminal's height is not its pitch (pitch must be one of 2.54, 3.5, 3.81, 5, 5.08, 7.5, 7.62, 10.16 mm). **V3-4** a voltage range such as `6-12V` is a spec token.
- **V3-5** stale statements in `docs/MATCHING.md` and this spec corrected.
- **Not done, known gaps** (same defect class as F6 and F9, siblings of models the table covers): `25GA-370`, `KSD-9700`, `KSD-01F`, `HLS6-4100H` keep one page per model across speeds, temperatures or coil voltages. They were wrong before this change and the spec's series table lists only the models it names; widening the table is a follow-up.

### Changes after verifier run 4 (FAIL, narrow, latent only, on `7ccc13d`)

- **V4-1** the SSOP guard also covers MSOP, VSSOP, QSOP and TSSOP (it said so in section 10 but the regex did not). **V4-2** the terminal pitch needs a left boundary (`15mm` is not `5mm`). Both are pinned by tests; neither changes any offer in the snapshot (the rebuild is identical before and after).
- **Left open, all with 0 real offers affected by this change, for the owner to waive or to take in a follow-up intent**: V4-4 Latin unit words in new key names (`ZGA25 12V 7.5RPM`, `KF301 3PIN`) reach the part heading; V4-5 an input-to-output voltage title ("AMS1117 5V به 3.3V"); V4-6 `7805G` read as a weight, `SOT-2230` read as SOT-223, `MF52` thermistor as a chip; V4-7 `تابلو` guards a "10 تایی" terminal board; V4-8 "led 8 تایی 5 عددی" gives pack 1. Pre-existing, real offers, not caused by this change: `chip:KF128L:` (3 offers), `25GA` motors with and without encoder (4 offers), `chip:YZC-133:` load cells of 1 to 20 kg (4 offers), `HT66F018 SSOP-20` under SOIC, four kit titles with a stored pack of 40.

### Changes after the new crawl (2026-12-19, provisional build; no verifier run yet)

The full ickala, giga and skytech catalogs showed more defect families. Added: resistor shorthand titles ("R10K 0805 5%", "R47k-3W") become resistor keys with value, size and power; more spec tokens (`DIN\d+`, `GX\d\d`, `RG\d+`, `CAT\d`, `UL\d+`, `\d+AWG`, `\d+-CONTACT`, `SMD\d{4}`, `\d+-TOW`, `DIP-W-\d+`, `SMD-SO\d+`, `\d+K?M?OHM`); `A60KTYZ`-style motors join the speed series; more relay models join the coil-voltage series (`G2RL-1-E`, `G5NB-1A-E`, `JQC-3FP`, `HJR-3FF-S-Z`, `HJR-78F-S-Z`, `JZC-22F`, `TR5V`). Tests: `tests/test_matching_review_fixes.py`, last blocks. Details and numbers: `docs/reports/2026-12-19-new-crawl-grouping-check.md`.

### Changes after the final hand check (2026-12-19, commits `f26633d` and `5d0072c`; verifier run 5 pending)

- Title keys use `title_key_text` (pack, wholesale and trailing copy wording removed) and `listing_signature` identifies identical listings; `scripts/dedupe_offers.py` removes exact duplicates offline (1,404 rows, audit table `offer_duplicates`), `scripts/duplicate_check.py` reports what is left.
- `resolve_packages`: when every stated package of a family is the generic `SMD` or one specific SMD case, a package-less title takes that case; a family that also states a through-hole package is not guessed.
- Spec tokens: `SOIC-W-n`, `PLCC-n`, `CDIP-n`, `n[K|M]R` resistance codes. Series keyed with a spec: SCT013 (amps), ER11-A (mm), PZT4 (size), relays of the common families by coil voltage (NT73, NT78, G2R, G5V and others). MELF shorthand resistors.
- ickala parser: title falls back to the page heading when the JSON-LD name is empty (about 1 in 600 pages, about 470 dropped offers across the crawl; they stay missing from this snapshot).
- Results and residuals: `docs/reports/2026-12-19-final-snapshot-check.md`.
