# Matching rubric: when are two offers "the same product"?

Written **before** labeling or measuring anything, so the Torob comparison uses rules chosen in
advance, not rules picked to make Torob look bad.

## Identity

Every offer maps to exactly one **canonical part**. A canonical part is what an engineer would accept
as interchangeable on a BOM line without re-checking the design.

| Form | Identity key | Example |
|---|---|---|
| `chip` (IC, transistor, diode, regulator…) | normalized **base part number** + **package** | `ATMEGA328P · DIP-28`, `7805 · TO-220`, `NE555 · DIP-8` |
| `module` (breakout / small PCB with one main function) | main chip or model + module type | `LM2596 buck module (adj)`, `HC-SR04 module` |
| `board` (dev board) | board model + revision | `Arduino Uno R3`, `ESP32 DevKit 30-pin` |
| `passive` (R, C, L, LED, crystal) | type + value + rating + package | `resistor 10k 1/4W THT`, `capacitor ceramic 100nF` |
| `accessory` (shield, case, tester, cable, kit) | own model | `Uno proto shield` (never merged with the Uno) |

### What splits (different canonical parts)

1. **Form** always splits. A chip, a module built on it, and a board carrying it are three parts:
   `LM2596S` (chip) ≠ `LM2596 buck module`; `ATMEGA328P` ≠ `Arduino Uno`.
2. **Package** splits: `ATMEGA328P-PU` (DIP-28) ≠ `ATMEGA328P-AU` (TQFP-32).
3. **Different silicon** splits, even when names are close: `ATMEGA328P` ≠ `ATMEGA328` ≠ `ATMEGA328PB`;
   `NE555` ≠ `NE556`; `IRF540N` ≠ `IRF540` ≠ `IRF3205`; `LM2596` ≠ `LM2596HV` (different voltage rating).
4. **Board variants that change wiring or pinout** split: ESP32 30-pin ≠ 38-pin; Arduino Uno R3 ≠ Uno R4.

### What does NOT split (attributes of one part)

- **Manufacturer prefix/suffix that only names the maker or ordering code**: `L7805CV` = `LM7805` = `7805`
  (TO-220); `NE555P` = `NE555N` = `NE555` (DIP-8); `SN74HC595N` = `74HC595N`.
- **USB chip on a dev board** (CH340 vs CP2102 vs 16U2), **connector** (micro-USB vs Type-C): attribute,
  shown as a filter, because the board is a drop-in replacement for the same sketch.
- **Pack size**: a 10-pack and a single piece are the same part; prices are compared per piece.
- **Authenticity** (original / copy / refurbished / unknown): an attribute of the **offer**, not the
  part. Copies are a real market and buyers want to compare them. But it drives two rules:
  - a headline "from" price is **never** computed across mixed authenticity: originals and copies get
    separate "from" prices;
  - the BOM optimizer has an "original only" switch.

## Errors we measure (same definitions for Torob and for us)

- **Wrong merge**: one product group contains offers for two or more different canonical parts.
  Counted per offer: an offer is wrongly merged if its canonical part differs from the group's majority part.
- **Split**: one canonical part appears as two or more separate product groups in the same search results.
- **Misleading headline price** (reported separately, not as a merge error): the group's "from" price
  comes from a pack priced per piece wrongly, a placeholder/implausible price, or a copy while the
  group is presented as one product with originals.

## Evaluation data

- **Torob**: only the pages saved during research (9 component queries: search results plus the full
  offer list of the top group per query). No new Torob requests (it serves a bot captcha).
  Reported with its real size ("N groups, M offers"), not as a broad statistic.
- **Apples to apples**: our matcher is also run on Torob's own offer titles, so the comparison is not
  "Torob's 373 shops vs our 7".
- **Our data**: a stratified sample of our offers, weighted toward hard cases (boards, modules, copies,
  packs, passives).
- Labels are fixed before the matcher is tuned; a held-out part is never used for tuning; the user
  spot-checks labels.

## Grouping rules added 2026-12-18 (audit fix)

Source of evidence: `docs/reports/2026-12-18-grouping-audit.md` (six defect kinds, found on the owner's
snapshot) and the labelled titles in `data/eval/`. Each rule below is pinned by a title in
`tests/test_matching_grouping.py`.

| Kind | Rule (in `partscan/matching/canon.py` unless named) |
|---|---|
| Mega 2560 variants | Mega ADK, MultiWii MWC, Mega 2560 + WiFi (ESP8266) and Mega 2560 Pro Mini have their own board keys, checked before the plain Mega. Persian `مگا 2560` / `آردوینو مگا` is read as Mega. A bare "ARDUINO MEGA" stays with the Mega 2560 (the only Mega in production). |
| Board families | Persian model names (`یونو`, `نانو`, `پرو مینی`, `پرو میکرو`, `لئوناردو`, `دیجی اسپارک`) are read; new models Pro Micro, Due, LilyPad, Digispark, LGT8F328P Pro Mini; Pro Mini 3.3 V and 5 V split when the title states it; `ATmega328P+ESP8266` is the Uno WiFi. |
| 1. Board or kit in a chip group | A board whose model is not recognized never falls back to its chip's key; it keeps a title key, like an unnamed module. `هدربرد`, `development board`, Digispark and LilyPad mark a board. `کیت` (not `کیت توسعه`) marks an accessory kit. A charger board is a module. A title that starts with a display (`نمایشگر`, `LCD`, `TFT`, `OLED`) and names a board is an accessory. |
| 2. Mixed packages | `TO-3` and `قابلمه` are a package (`partscan/normalize.py`); suffix K on LM317/LM338/LM350 means TO-3; TO-252 (DPAK) keeps its own key instead of joining `SMD`. |
| 3. Passives | Capacitor keys carry the dielectric when stated (mylar, polyester/MKT, polypropylene/MKP, ceramic, electrolytic, tantalum), kV ratings (`1KV`), and the SMD size or the word SMD when stated. A line/EMI filter is not a capacitor. |
| 4a. Non-part keys | `is_spec_token` (`partscan/normalize.py`) rejects values and sizes such as `220VAC`, `12VDC`, `150UH`, `20X20MM` as part numbers, including in a shop's own part-number field. |
| 4b. Outlier flags | `partscan/search/index.py`: when fewer than 4 offers of a part are in stock, the outlier median is taken over all priced offers instead of skipping the part. Thresholds unchanged (below median/4, above median*6). |

Not decided (reported to the owner): whether CH340 clone boards and original R3 boards stay one Arduino
group. The rules above do not change that, and authenticity values are untouched.

### Measured effect (titles only, `python -m partscan.matching.evaluate`)

The snapshot `data/parts.db` and the audit CSVs were not available in the cloud session, so the numbers
below are from the labelled titles, scored with the new `our_data_from_titles` section (package
resolution runs inside the sample only). Re-run the audit and the snapshot score after the next build.

| Measure | Before | After |
|---|---|---|
| Our sample, dev (314 labelled): wrong merges | 17 | 15 |
| Our sample, dev: B-cubed precision / recall | 0.932 / 0.922 | 0.940 / 0.926 |
| Our sample, heldout (125 labelled) | 2 wrong; 0.984 / 0.976 | unchanged |
| Our matcher on Torob titles (668 labelled) | 10 wrong; 0.971 / 0.920 | unchanged |
| Titles keyed `board:Arduino Mega 2560` (all eval files) | 10, of 5 different gold parts | 6, all Mega 2560 R3 |
| Board or accessory titles given a `chip:` key (all eval files) | 16 | 4 |
