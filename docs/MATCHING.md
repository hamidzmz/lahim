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

- **Torob**: only the pages saved during research in `data/torob_baseline/` (No new Torob requests: it
  serves a bot captcha; `d_4b.json` is that captcha page, not data). The nine searches are `ATMEGA328P`,
  `LM2596`, `ESP32`, `NE555`, `IRF540N`, `آردوینو`, `ماژول`, `1N4007` and `مقاومت 10k` (the query text is stored in
  each `s_*_p0.json`); of each, the first three result pages (26 cards a page; Torob reported 595 to 920
  results per query) are saved. The nine product pages `d_0` to `d_8` are the second result of each search,
  except `d_4` (IRF3205PBF), which is result 18 of the `IRF540N` search; each page's full offer list is
  saved (798 offers). Reported with its real size ("N groups, M offers"), not as a broad statistic.
  Every number in this file and on the site is recounted from the raw JSON by `scripts/verify_torob_numbers.py`.
- **What is counted**: of the 798 offers, 668 carry a hand label (`gold_key`); the 130 with a blank or `?`
  label (for example an ESP32 board whose title gives no pin count) are not counted either way.
- **Apples to apples**: our matcher is also run on Torob's own offer titles, so the comparison is not
  "Torob's shops vs our 7" (coverage is not measured; the nine saved product pages list 315 different shops).
  The matcher's rules were tuned while looking at these titles, so its result on them is not a held-out result;
  only the 125-offer held-out split of our own data was never used for tuning.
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

The CH340 question is decided below ("Decision: the USB bridge stays an attribute"). Authenticity
values are untouched.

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

### Decision: the USB bridge stays an attribute (2026-12-18, owner)

The first version of this work split the Uno, Nano and Mega 2560 by the USB-to-serial chip named in the
title (`Arduino Uno (CH340)`, `Arduino Nano (FT232)`, ...). The owner reviewed it and chose **one group**:
a CH340 board and an original-design R3 board are the same part, as the rubric above says ("USB chip on a
dev board ... attribute"). The split and its relabelled gold rows were removed. What stays true:

- `partscan/matching/canon.py` `board_identity` records the bridge in `attrs["usb_chip"]` (CH340, CP2102,
  FT232, 16U2, CH9102) for filters; it is not part of `part_key`.
- `data/eval/our_sample.tsv` and `data/eval/torob_search_cards.tsv` carry their original gold labels again
  (24 rows edited by the first version were restored from before that change). Labels are never edited to fit
  a rule.
- Authenticity (original, copy, unknown) is a per-offer fact from the shop's own label. Some shops call a
  CH340 board "اصل" and skytech prices its CH340 copy (4,418,280) above another shop's original
  (3,400,000), so a group's original "from" price can be lower than its copy "from" price. That is the
  shops' pricing and labelling, not a grouping error, and the page keeps the classes separate (L2).
- Arguments for the split that the owner weighed and did not adopt: Arduino's Uno Rev3 uses an ATmega16U2
  bridge, so a CH340 board needs another driver; Torob lists CH340 boards as separate cards. Revisit only
  with the owner (it changes the rubric).

A genuine board (authenticity `genuine`: made in Italy, arduino.cc) is no longer part of the outlier basis
and is never flagged too high, because its price is many times its clones' by nature; it can still be
flagged too low (`partscan/search/index.py`).

### Rules found on the real snapshot (2026-12-18)

| Defect seen in `data/parts.db` | Rule |
|---|---|
| NanoPi, Jetson Nano, Tang Nano, MKS Robin Nano, LicheePi Nano, Nano SIM sockets and Nano Solder in `Arduino Nano` | The Uno, Nano and Mega 2560 models need an Arduino word (`arduino`, `آردوینو`, `آردینو`, `اردینو` ...) or a board-version hint (`Nano CH340`, `Uno R3`, `Mega 2560`); otherwise the title is kept apart. RF-Nano and Bluno Nano are kept apart. |
| UNO Q, "UNO + FT800", "UNO WITH ESP8266" in `Arduino Uno` | Uno Q is its own model; an Uno sold with another board ("+ X", except a cable) is kept apart; Uno with ESP8266 is the Uno WiFi. |
| Screw-terminal adapter, "R3 BOX" cases in board groups | A title that names Uno, Nano or Mega followed by a terminal adapter, shield, box or case is kept apart. |
| ESP32 boards in `NodeMCU ESP8266` and `Wemos D1 Mini` (written `ESP-32`, `ESP-WROOM-32`) | `esp-32` is read as ESP32; Wemos D1 R32, Lolin32 and D1 Mini ESP32 are their own models. |
| Wemos D1 (R2, Uno size), D1 Mini Pro and battery boards in `Wemos D1 Mini` | D1 Mini Pro and D1 R2 are their own models; a Wemos title naming neither D1 Mini nor D1 is kept apart. |
| NodeMCU with OLED (1.4 to 2.4 million toman) in `NodeMCU ESP8266` (0.6 to 1 million) | Own model `NodeMCU ESP8266 with OLED`. |
| D-Link "Pico USB Adapter", RP2040-Zero and "خازن پیکو" packs in `Raspberry Pi Pico` | Pico models need Raspberry Pi or RP2040/RP2350 in the title; RP2040-Zero is its own model. |
| "ماژول ... Buzzer ... LilyPad" in `Arduino LilyPad`; ProMega 128 in `Mega 2560 Pro Mini` | LilyPad needs "Arduino LilyPad" or "LilyPad 328/USB/Main"; ProMega 128 (ATmega128) is its own model. |
| ESP32-S2 boards in the generic ESP32 bucket | Own model `ESP32-S2 dev board`; NodeMCU-32S is read as the 38-pin layout. |

### Showcase grouping: ESP32 and axial diodes (2026-12-18)

Found by searching `ESP32` and `1N4007` on the owner's snapshot after the grouping fix. Pinned in `tests/test_matching_grouping.py`.

| Defect seen in `data/parts.db` | Rule |
|---|---|
| ESP32-C6, H2, C5 and C2 (ESP8684) boards in the generic ESP32 bucket | Different silicon is a different board: each has its own model (`ESP32-C6 dev board`, ...), as S3, C3 and S2 already had. |
| Relay and robot control boards, MKS CNC and printer controllers, helper and carrier boards, cases, IR remotes built around an ESP32 | Kept apart by title (`برد کنترل`, `برد کمکی`, `کریر`, `قاب`, `ریموت`, `MKS`). The bare word `کنترلر` is not used: it is inside `میکروکنترلر`. |
| TTGO, LILYGO, T-Energy and M5Stack boards | Kept apart by title (many unrelated products under one brand); `T7 Mini32` is its own model. LOLIN-D32 joins `Wemos Lolin32`. |
| ESP32 boards with an OLED, LCD or TFT | `ESP32 dev board with display`, as `NodeMCU ESP8266 with OLED`. |
| ESP32-PICO-D4 (a system-in-package chip) in the dev-board bucket | `ESP32-PICO-D4 SiP`. |
| `1N4007` as `chip:1N4007:` (no package), `:DIP` (a shop's word for DO-41) and `:SMD` with M7 or SMA in the title only | Axial `1N` diodes are `THT` unless the title says SMD, SMA, SMB, DO-214, SOD-xx, M7 or MELF; then `SMD`. Applies to every `1N` diode (1N5819, 1N4148 ...). |

Verifier run 12 findings, fixed: a `W`, `WS` or `HW` suffix (1N4148W, 1N5819WS) is the surface-mount part and is not treated as axial; SOT-23, SMT, 0603, 0805, 1206 and LL-34 count as surface-mount markers, and so does any package the shop's own field names from the SMD family; a helper board for an ESP32 module is kept apart as a board instead of falling into the module groups.

Known gaps from the same run, not fixed (no real offer is affected): a negated display ("بدون نمایشگر") still reads as a board with display; the token `M7` or `SMA` in an unrelated title would mark a `1N` diode as SMD; LOLIN D32 Pro joins `Wemos Lolin32`; ESP32 PICO V3 and PICO KIT join `ESP32-PICO-D4 SiP`; a piece count such as "1206 تایی" is read as the 1206 size and `Minimelf` (one word) is not matched by `MELF`; a title with the word `esp` and a side-product word is kept apart even when it is an ESP8266 board.

Not changed, left as a known gap: plain ESP32 dev boards whose title gives no pin count (DevKit V1, WROOM-32 boards) stay in `ESP32 dev board (pin count unknown)`; the same unresolved-package pattern exists for other families (MOC3021, TLP521, 2N2222, 74HC573).

Measured on the owner's snapshot, rebuilt twice to scratch copies (before = `6b4d4e9`, after = this branch), `data/parts.db` untouched:

| | Before | After |
|---|---|---|
| `ESP32` search: largest group | 52 offers ("pin count unknown") | 13 offers, plain dev boards only |
| `1N4007` groups | 4 (27 / 17 / 8 / 1 offers) | 2: `THT` 33 offers, `SMD` 19 offers |
| `1N5819` groups | no package 17, SMD 2, DIP 1, ... | `THT` 17, `SMD` 3, ... |
| Our sample, dev (314 labelled): wrong merges | 12 | 7 |
| Our sample, dev: precision / recall | 0.953 / 0.936 | 0.972 / 0.959 |
| Our sample, heldout (125 labelled) | 1 wrong; 0.992 / 0.976 | 1 wrong; 0.992 / 0.989 |
| Our matcher on Torob titles (668 labelled) | 10 wrong; 0.971 / 0.920 | unchanged |
| Audit kinds 1 to 5 | 0 / 4 / 0 / 1 / 5 groups (kinds 1, 2, 3, 4, 5) | unchanged |
| "Arduino Nano RP2040 Connect" read as `Arduino Nano` (found by the verifier, not in the snapshot) | Own model `Arduino Nano RP2040 Connect` (RP2040 + WiFi, other sketches). |
| roboeq "برد توسعه WEMOS ... ESP8266 و مبدل CH340" in the mixed `module:ESP8266 MODULE` group | "و / با / دارای مبدل CH340 (CP210x, FT232, CH9102)" on a dev board is its USB bridge, not a converter board, so the title is no longer read as a module; it names no Wemos model and keeps its own title key. "برد مبدل CH340" is still a converter module. On the snapshot this moves exactly that one offer. |

### Measured effect on the real snapshot

`data/parts.db` from the owner's machine (Git LFS, 51,115 offers), copied to a temporary path and rebuilt
twice: with the code before this work (`4488830`) and with this branch (`partscan.matching.build`, then
`partscan.search.index`). The repository's `data/parts.db` was not changed.

| Audit kind (`scripts/audit_grouping.py --db <copy>`) | Before | After |
|---|---|---|
| 1. Board or module inside a chip or passive group | 14 | 0 |
| 2. Chip group mixing package families | 11 | 4 (3 are TO-252 titles that also say "SMD", which is the same package; 1 is MAX232 where roboeq's package field says DIP and its title says SMD) |
| 3. Passive mixing type or rating | 26 | 0 |
| 4. Unflagged price outlier | 10 | 1 (the two genuine Italian Uno boards, by design) |
| 5. Copy dearer than original by more than 15% | 6 | 5 (Arduino Uno and Mega 2560, which are one group again by the owner's CH340 decision, plus IRF640N, C945 SMD and 470 µF 10 V: one shop's copy priced above another shop's original; real pricing and shop labels, not grouping) |
| 6. Pack sizes mixed in one group | 227 | 224 (not a grouping defect; pack prices are normalized per piece) |

| Evaluation (`python -m partscan.matching.evaluate`, original gold labels, run on the rebuilt copies) | Before | After |
|---|---|---|
| Our sample, dev (314 labelled): wrong merges | 18 | 12 |
| Our sample, dev: B-cubed precision / recall | 0.927 / 0.926 | 0.953 / 0.936 |
| Our sample, heldout (125 labelled) | 2 wrong; 0.984 / 0.976 | 1 wrong; 0.992 / 0.976 |
| Our matcher on Torob titles (668 labelled) | 10 wrong; 0.971 / 0.920 | unchanged |

Arduino Mega 2560 group (`part_stats`; before = rebuild at `1b45f5c`, after = this branch, both from the owner's snapshot):

| | Before | After |
|---|---|---|
| `board:Arduino Mega 2560` offers / shops | 34 / 6 | 21 / 5 |
| from_original | 3,400,000 | 3,400,000 |
| from_copy | 4,418,280 | 4,418,280 (skytech CH340 clone; the shop's own label) |
| from_unknown | 1,980,000 | 1,980,000 (ickala "ARDUINO MEGA", model not stated in the title or the product page slug) |
| flagged offers | 2 | 0 |
| Split out | | `Mega 2560 + WiFi (ESP8266)` 5 offers; `Mega 2560 Pro Mini` 3; `Mega ADK` 2; MultiWii MWC 1; the LCD shield is an accessory; the "R3 BOX" listing (about a fifth of a board's price, so a case) is kept apart |

The bare "ARDUINO MEGA" listing stays in the group because its title and url name no other model;
that is a known gap, not a claim that it is a Mega 2560.

Parts in total went from 30,915 to 32,001; flagged offers from 699 to 582.

### Grouping rules added 2026-12-19 (review fixes)

Source: `docs/reports/2026-12-19-grouping-review.md`; spec `docs/specs/2026-12-19-grouping-fixes-spec.md`; pinned by `tests/test_matching_review_fixes.py` (162 tests) and `tests/test_rederive_pack_qty.py`. Owner approval: "Yes, fix them" (2026-12-19). Matcher changes only; gold labels in `data/eval` untouched.

| Defect | Rule (`partscan/normalize.py` unless named) |
|---|---|
| D5 unknown packages | `TO-126`, `TO-263` (`D2PAK`), `SOT-223`, `SOT-89`, `TO-3P` (`TO-3PE`), `TO-39`, `TO-251` (`IPAK`) are packages (also `_PKG_ALIASES` in `canon.py`); each keeps its own key, none joins the generic `SMD` key. A specific case named in the title beats a shop package field of generic `SMD`. The `S` suffix of `LM2575/76/96` means TO-263, `T` means TO-220. |
| D4 resistor class | Thermistors (`حرارتی`, NTC, PTC, `ترمیستور`), resistor arrays and networks (`اری`, `شبکه`, array), pots, light sensors (`LDR`, `نوری`), varistors and shunts are not resistors and keep a title key (`canon.passive_identity`). Thermistors get no shared page: sizes, beads and waterproof probes differ, and a new English-named page would reach the interface. |
| D6 pack price | "N تایی" counts as a pack only when the title does not name a count of positions or elements (DIP switch, piano switch, LED module or ring, breaker panel, LED string) or also says `بسته`, `پک`, `عمده`, `رول`, `pack`. An explicit "بسته N عددی" always wins. `scripts/rederive_pack_qty.py` corrects stored `pack_qty` and `unit_price_toman` offline (the stored value came from the crawl); `price_toman` is never changed. |
| D2a resistor package | Through-hole resistors are `THT`: roboeq's own `AXIAL` package word and the default are one key. |
| D2b generic SMD | In `resolve_packages`, a generic `SMD` offer joins the family's dominant specific SMD package (SOIC, TQFP, QFN, TSSOP; share at least 0.85 of all the family's specific SMD cases, TO-252, TO-263, SOT-89 and SOT-223 included, so "LM317 SMD" is not guessed to be SOIC); `LQFP` and `TQFP` titles of one STM32 are one key (the part-number suffix wins). |
| D2e module hyphen | `HC-05` joins `HC05` only when both spellings are in the same build (`resolve_packages`); a hyphenated module alone keeps its key. |
| D3 voltage versions | `LM2575/76/96` (`S`, `T`, `HV`) and `LM1117`/`AMS1117` (rules in `_VOLTAGE_RULES`, not in `_CHIP_RULES`, so a module titled "LM2596 … HW411" keeps its own model; each family accepts only its own versions) get the version in the family (`-3.3`, `-5.0`, `-12`, `-ADJ`; `-5`, `-5V` and `-5.0` are one); a title that states the output voltage in words adds it; an input rating is not a version; a title without a voltage keeps the bare family. |
| D1A non-part tokens | Weights and volumes (`100G`, `10CC`, `500ML`), connector series (`DB9/15/25/37`, `RJ11/12/45`, `USB3.0`), wire gauges (`AWG28`), `80LM`, `20PPM`, `OD19MM`, `NEMA17`, `7-SEGMENT`, `5-PIN` are not part numbers, including in a shop's own part-number field. |
| D1B series with a spec | Gear motors (`ZGA12`, `ZGB25`, `25GA`, `60KTYZ`: RPM with decimals, and the voltage when the title states it), thermoswitch `KSD-301` (temperature and NO/NC), terminal blocks `KF…` (pin count and pitch), relays `HLS6-23F` and `G5V-1` (coil voltage), displays on `HD44780`/`ST7789V`/`ST7920` (size) carry the spec in the key; a title with no spec keeps the bare series key; `قابلمه` is not a package for these. |

Decisions taken from the owner's "Yes, fix them" (the six open decisions were not answered separately): LM2596 module variants and ESP32 board models unchanged; D1 Option A with B; SOT-223, SOT-89, TO-263 own keys; position counts stay one piece; pack sizes re-derived offline; no rebuild or commit of `data/parts.db` yet.

Measured on a scratch copy of the committed snapshot (51,115 offers, crawl 2026-12-17), rebuilt with `scripts/rederive_pack_qty.py --apply`, `partscan.matching.build`, `partscan.search.index`. Before = the committed snapshot (built by `9c56825`). Evidence: `docs/reports/2026-12-19-grouping-fixes/`.

| Measure | Before | After |
|---|---|---|
| Parts | 32,032 | 32,294 |
| Our sample, dev (314 labelled): wrong merges, precision / recall | 7, 0.972 / 0.959 | 4, 0.981 / 0.970 |
| Our sample, held-out (125): wrong merges, precision / recall | 1, 0.992 / 0.989 | 1, 0.992 / 0.989 |
| Lahim on Torob titles (668): wrong merges, precision / recall | 10, 0.971 / 0.920 | 10, 0.971 / 0.923 |
| Torob search cards (513 part cards): Lahim extra pages / merged into another gold part / recall | 23 / 48 / 0.919 | 22 / 45 / 0.929 |
| Audit: copy dearer than original / mixed package / unflagged outlier / pack sizes mixed | 5 / 4 / 1 / 225 | 6 / 4 / 1 / 258 |
| Chip groups of 3+ offers in non-semiconductor categories (80%+ of offers): groups / offers | 273 / 1,604 | 212 / 963 |
| Resistor keys holding a thermistor, array, pot or shunt word: offers | 249 | 14 (all "پایه خم", bent-lead resistors: not defects) |
| Titles naming TO-126, TO-263, SOT-223, SOT-89, TO-3P, TO-39, TO-251 whose key says another package: | 191 | 2 |
| Resistor value+power keyed both `tht` and `axial`: pairs / offers on the smaller side | 307 / 463 | 0 / 0 |
| Chip families split between `SMD` and `SOIC`/`SOP` labels: families / offers | 82 / 144 | 9 / 23 |
| Voltage-suffix spelled variants: families / offers | 14 / 67 | 2 / 5 |
| Offers with pack size above 1 and no pack word in the title | 206 | 125 |
| Offers whose pack size and unit price the offline step corrected | | 85 |

Offers whose part key changed: 3,701, in 1,327 old keys (1,271 old keys no longer exist, 1,533 new keys): D2a resistor `axial` to `tht` 1,693 offers (698 keys, a rename for consistency; 307 pairs merged), D1A non-part tokens 458 (110 keys into 385 title keys), D5 435 (200), D1B 277 (45 into 198), D4 235 (103 into 190 title keys), D3 201 (39 into 74), D2b 141 (63 into 63), D2e 39 (14), other 222. The full list of old keys with their destinations is `docs/reports/2026-12-19-grouping-fixes/moved-groups.tsv`; saved links to those keys stop resolving after the next offline build, as after the 2026-12-18 fixes.

Of the 20 groups the review marked as wrong merges, 15 are coherent after the rules (the 7-segment, solder, flux, DB15, LM2576T, KSD-301, ZGA12, KF terminals, resistor 10k thermistors and others); 5 are not addressed by any rule here: `module:WS2812 MODULE` (rings, strips and single LEDs together), `module:ST7789V DRIVER` (displays of different size), `chip:P120` (potentiometers of different resistance), `module:XH-M543 MODULE` (two different amplifier chips) and `passive:crystal 25.000mhz` (crystals with oscillators). Known remaining gaps: roboeq's own package field (TO-220 for some BD140 copies) still wins over the part's true case; relays, motors and power supplies still carry the form label `chip`; D1B covers only the models listed (`25GA-370`, `KSD-9700`, `HLS6-4100H` and similar siblings are not in the series table); `ATMEGA328P-U` (2 offers) stays package-less; word-order variants of `unknown:` keys are not merged (263 groups, 464 offers).

## Rules added 2026-12-20 (hand check of the still-mixed pages)

Spec: `docs/specs/2026-12-20-flagged-mixed-groups-spec.md`; evidence: `docs/reports/2026-12-20-flagged-mixed-groups.md`. Each rule keys a
family by a fact that its titles state; a title that states nothing stays on the bare page.

- GT2 pulleys by shaft bore and smooth idler; `RS-365` motors by shaft length; `RS16` and `RS26` selector switches by positions and poles;
  `TRF` and `61TS` fuses by current (the voltage is not keyed); `KSD-9700`, `KSD-302` and `KSD-01F` by trip temperature; `PZT4` and `PZT8` plates by size.
- Servos of 90, 120 or 270 degrees are not the plain 180 degree part. Solder wire is keyed by its diameter.
- Rocker switches (words `راکر`, `rocker`): round diameter, size and current split a page only when the page states two different values.
- Capacitors that say solid or polymer are their own kind (after electrolytic and tantalum). A complete male-and-female set is not a single gender.
- Tried and removed: the SMD can size of electrolytic capacitors (shops write it both ways round and only one shop states it).
