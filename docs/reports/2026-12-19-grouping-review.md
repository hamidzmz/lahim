# Grouping review: is Lahim's part grouping correct, and is it better than Torob?

Date: 2026-12-19. Reviewer: Claude (analysis only; no matching rule, label or snapshot was changed).
Snapshot reviewed: `M:\Torob-AI Product Engineer\data\parts.db` (main checkout), crawl of 2026-12-17, 51,115 offers, **32,032 parts** (the brief said 21,655; the measured count is 32,032, which fits the 32,001 recorded in `docs/MATCHING.md` before the ESP32 fix). Its SHA-256 `5bef05fb…bdcd` equals the Git LFS pointer's oid in this worktree, so it is the committed snapshot. Opened with `mode=ro`.
Code reviewed: commit `5d38f95` (branch `claude/determined-visvesvaraya-0e4319`, tree clean at the start).
Evidence folder: `docs/reports/2026-12-19-grouping-review/` (dumps, verdict TSVs, command outputs). Script: `scripts/grouping_review.py`.

## 1. Answer in plain words

1. **On the popular parts Torob was measured on, Lahim groups better, with a clear lead only on repeated cards.** On the same 668 labelled offers, Lahim wrongly merges 10 (1.5%) and Torob 30 (4.5%); the gap is concentrated in two clusters (ESP32: 14 against 0; ATmega328P-AU: 3 against 0). Without the ESP32 cluster it is 1.6% against 2.5%, a modest gap. On the same 513 search-result cards for 231 real parts, Torob shows 282 repeated cards (257 with the same pack size) while Lahim's matcher would show 23 extra pages. That is not a free win: the same matcher merges 48 of those 513 cards (9.4%) into a page whose majority is a different gold part (precision 0.881, recall 0.919; Torob on the same cards: precision 1.00 by construction, recall 0.44). 22 of the 48 are LM2596 module variants (display and current-limit versions, which the rubric keeps together on purpose, plus HV, fixed 12 V, LM2577 two-chip and USB-charger boards, which look like different parts); 13 are ESP32 boards (S3, C3, C6 and display boards share one page per chip); 4 are NTC thermistors in a resistor page, a real defect; 4 are 1N4007 SMD case variants; 3 are NE555 module variants. So Lahim trades some distinctions for far fewer repeated pages; the evidence supports "fewer duplicate pages, similar or fewer wrong merges on popular parts", not "more accurate everywhere".
2. **"The grouping is correct" is not supported for the whole catalogue.** The 0.9–1.5% figure comes from titles of popular parts. When I opened groups the way a technician would, **9 of the 40 largest groups and 10 of 100 random groups of 3+ offers are wrong merges** (95% interval for the random figure: about 5.5% to 17.4%), and another 16 of the 40 and 19 of the 100 have a smaller defect or a wrong label. The evaluation cannot see most of these, because they sit in shop categories (tools, connectors, motors, solder, thermistors) that its 487-offer sample barely covers.
3. **No regression against the last recorded numbers; one small recall drop against `report.json`.** The evaluation on the current snapshot reproduces exactly the "after" numbers in `docs/MATCHING.md` (dev 7 wrong merges, held-out 1, Torob titles 10). Against the committed `data/eval/report.json` (2026-12-17, written before the two grouping fixes) everything is unchanged or better except B-cubed recall on Torob titles, 0.928 to 0.920, caused by 3 TP4056 charger titles and traceable to commit `a0b3a86`; that drop was never recorded before (details in section 2).
4. **Where Torob is better or the sample says nothing:** Torob has far more shops and offers per product (373 shops vs 7); that is coverage, not grouping, and is not measured here. Per labelled cluster Lahim has clearly fewer wrong merges on d_0 (3 against 0) and d_2 (14 against 0), is within one offer on d_1, d_6 and d_7, and ties on d_3, d_4, d_5 and d_8. Each cluster has between 10 and 173 labelled offers and the gold labels were written with the Lahim matcher's vocabulary in view; only the 125-offer held-out split is clean. Do not quote the 1.5% as a catalogue-wide error rate.
5. **The defects are fixable and mostly cheap:** the ranked list is in section 6. The two that a technician is most likely to hit are "resistor 10k" returning thermistors as its first result, and AMS1117/LM2576 voltage versions sharing one page. The Torob card check shows the other side: Lahim's coarser variants (display or current-limit LM2596, ESP32 board models) are a product choice worth confirming with the owner.

## 2. Evaluation and audit against the current snapshot

Commands (from the worktree root, project venv, `PYTHONUTF8=1`):

```text
python -m partscan.matching.evaluate --db "M:/Torob-AI Product Engineer/data/parts.db" --report <scratch>/report-new.json
python scripts/audit_grouping.py     --db "M:/Torob-AI Product Engineer/data/parts.db" --out <scratch>/audit
python -m pytest tests/test_matching_grouping.py -q          # 217 passed in 0.51s
```

`--report` pointed to a scratch file; `data/eval/report.json` was not overwritten.

| Measure | Current snapshot (this run) | `MATCHING.md` "after" | `data/eval/report.json` (2026-12-17, stale) |
|---|---|---|---|
| Our sample, dev (314 labelled), wrong merges | **7** | 7 | 18 |
| dev B-cubed precision / recall | **0.972 / 0.959** | 0.972 / 0.959 | 0.927 / 0.926 |
| Our sample, held-out (125 labelled), wrong merges | **1** | 1 | 2 |
| held-out precision / recall | **0.992 / 0.989** | 0.992 / 0.989 | 0.984 / 0.976 |
| Lahim on Torob titles (668 labelled), wrong merges | **10 (1.5%)**; lenient 6 (0.9%) | 10 | 10 |
| precision / recall | **0.971 / 0.920** | 0.971 / 0.920 | 0.971 / **0.928** |
| Torob itself, wrong merges | 30 (4.5%); lenient 26 (3.9%); precision 0.928 | same | same |
| Torob search cards: repeated / same-pack repeated | 282 / 257 of 548 | same | same |

Regression check, recall on Torob titles 0.928 → 0.920: bisected with `git archive` copies of the old code. The only difference in the 668 keys is the TP4056 charger cluster: three titles that name the chip as "4056" or "TP 4056" (for example "ماژول شارژر باتری لیتیوم 4056 تایپ سی (C) سه چیپ …") now key to `module:CHARGER MODULE (UNSPECIFIED CHIP)` instead of `module:TP4056 CHARGER`. The count of d_6 titles that name 4056 but key outside `module:TP4056 CHARGER` rose from 20 (`93485e3`) to 26 (`a0b3a86`) and is 25 at HEAD. Classification: **PRODUCT_FAILURE, minor** (3 offers in a titles-only run; I did not check whether those three titles exist in the snapshot). `MATCHING.md` already shows 0.920 as the "before" value, so it predates the 12-18 fixes. The other differences are renames (`1N4007:DIP` → `:THT`) and one Uno title that is still unmerged.

Audit (`scripts/audit_grouping.py`, 32,032 parts, 3,669 with 3+ offers): copy dearer than original 5 groups; unflagged outlier 1 (the genuine Uno, by design); mixed package 4; pack sizes mixed 225 (informational). These equal the "after" table in `MATCHING.md` (one more pack-size group, 225 against 224). The audit is only a heuristic over groups of 3+ offers; it found none of the defects in section 4 below.

Failure taxonomy for this run: `INFRA_FAILURE` none (the worktree's `data/parts.db` is an LFS pointer, so the main checkout's file was used); `TOOLING_ARTIFACT` two (a `json.load` without `encoding="utf-8"` crashed under cp1252; one shell heredoc quoting error); `HARNESS_FAILURE` none; `TEST_FAILURE` none; `PRODUCT_FAILURE` the defects below.

## 3. Hand review of the groups

Method: `python scripts/grouping_review.py sample --db <snapshot> --out docs/reports/2026-12-19-grouping-review` writes the dumps (key, shop, unit price, pack size, authenticity, flag, title). Samples: the 40 groups with the most offers; the 20 groups behind the 9 evaluation topics; 100 groups of 3+ offers drawn with seed 20261219 from the 3,669 candidates. I read titles and prices and recorded one verdict per group in `top40-verdicts.tsv`, `random100-verdicts.tsv`, `eval9-verdicts.tsv`. Reading depth: the 40 largest and the evaluation groups were read as a price-ordered spread of 9 to 14 titles per group (not every row); the random groups with 6 or fewer offers were read in full; the 26 random groups with more than 6 offers were first read as a spread and then re-read in full (identical titles collapsed) after a review of this report, which changed 5 verdicts (KF350, the 80 lm LEDs, and three smaller mixes). Groups of 3 to 6 offers whose verdict is `OK` were read in full and found coherent, but a small variant inside them (tolerance, a plain vs a cased version) can still have been missed. Counts below come from `python scripts/grouping_review.py tally` (output in `tally-output.txt`).

Verdicts: `OK` (differences are attributes: brand, colour, pack size, connector, authenticity); `MINOR_MIX` (a minority of offers is a different product, package or rating); `WRONG_MERGE` (about half or more of the offers are different parts, or the key is not a part identity); `WRONG_LABEL` (coherent group, but the package or form label is wrong).

| Sample | Groups | OK | MINOR_MIX | WRONG_LABEL | WRONG_MERGE | Offers in WRONG_MERGE groups |
|---|---|---|---|---|---|---|
| 40 largest | 40 | 15 | 14 | 2 | **9** | 290 of 1,169 |
| 100 random (3+ offers) | 100 | 71 | 13 | 6 | **10** | 44 of 573 |
| 20 groups of the 9 evaluation topics | 20 | 13 | 6 | 0 | **1** | 21 of 319 |

The random sample is the best estimate for "a group a user might open": 10% wrong merges (Wilson 95% interval 5.5%–17.4%), 29% with any problem (a floor: small variants inside groups read as `OK` may be missed). Because the sample is by group, not by offer, it is not directly comparable with the offer-level 1.5%.

Defect kinds (K = wrong merge or label, S = wrong split, P = price), with groups per sample from the tally:

| Kind | Meaning | top 40 | random 100 |
|---|---|---|---|
| K1 | Series, size, weight or volume token keyed as a chip (not a part identity) | 6 | 14 |
| K2 | Variants with different rating, size or value lumped | 6 | 8 |
| K3 | Another product type inside (probe, adapter, cable, car charger, kit) | 8 | 5 |
| K4 | Passive class mix (thermistor or array as resistor; oscillator as crystal) | 2 | 4 |
| K5 | Wrong or missing package label | 4 | 2 |
| K6 | Different voltage version or silicon lumped | 1 | 1 |
| K7 | Per-piece price wrong (N-in-one read as a pack) | 1 | 0 |
| K8 | Unflagged price outlier | 2 | 3 |

### Three concrete examples per defect kind

**K1: junk and series keys.** Seven of the 40 largest groups are not a single part (six are K1 keys; `chip:KSD-301:TO-3` is K2).
- `chip:100G:SMD` (40 offers) — "سیم لحیم 0.8 میلی متر 100 گرم طرح ASAHI" (1,420,000), "پودر اسید فریک کلراید مدار چاپی 100 گرمی" (555,000), "روغن لحیم 100 گرمی BEST" (615,000); six are flagged `too_low`; the "SMD" is a word in one solder-wire title.
- `chip:7-SEGMENT:` (64 offers) — "سون سگمنت تکی کاتد مشترک 2013 قرمز" next to "سون سگمنت تکی آند مشترک 2013 قرمز" (common cathode vs common anode are different parts) and 4-digit "ساعتی" displays.
- `chip:DB15:` (31) — "سوکت کامپیوتری 15 پین صاف مادگی DB15" (31,600) with "… رایت نری DB15 VGA" (180,000). Also `chip:250G:` (31), `chip:10CC:` (22: UV paint in six colours with flux syringes), `chip:ZGA12:` (22 gear motors, 10 to 1000 RPM, 606,000 to 2,700,000).
- Whole snapshot (script `detect`): 273 chip-keyed groups of 3+ offers have at least 80% of their offers in non-semiconductor shop categories (tools, connectors, motors, displays); they hold 1,604 offers. A seeded sample of 30 (`junk30-keys.json`, verdicts in `junk30-verdicts.tsv`) found 13 clear wrong merges (couplings of different shaft size in `chip:OD19MM:`, "کوپلینگ فلکسی بل قطر 19 شفت 10*6" with "کوپلینگ دیسک کلمپ قطر 19 شفت 5*5" at 2,500,000; HD44780 displays of 2x16 and 4x20; HLS6-23F relays of 5, 12 and 24 V) and 17 coherent groups that merely carry the wrong form label (relays, servo motors, rocker switches). Estimate: about 43% of 273, so roughly **115 groups and 700 offers**, with a wide interval (13 of 30).

**K2/K6: variants lumped.**
- `chip:LM2576T:TO-220` (31) — "رگولاتور 12 ولت LM2576T کپی" (50,800), "رگولاتور 3.3 ولت LM2576T کپی" (50,600), "رگولاتور 5 ولت …" (48,500), "رگولاتور سوئیچینگ قابل تنظیم LM2576T" (250,000): four different parts.
- `chip:AMS1117:SMD` (17) — "رگولاتور 3.3 ولت AMS1117 SMD پکیج SOT-223" (7,890), "رگولاتور 5 ولت AMS1117 SMD پکیج SOT-89 کپی" (17,000), "رگولاتور 1.8 ولت SMD AMS1117" (8,690). A scan of the LM2575/76/96 and AMS1117/LM1117 families found 14 groups, 160 offers whose titles state two or more voltage versions.
- `module:WS2812 MODULE` (26) — LED rings of 8, 12, 16 and 24, a linear strip of 8, a single LED and a 7-LED module under one page; `chip:KSD-301:TO-3` (23) — thermoswitches of 45 to 300 °C, NO and NC; `module:XH-M543` — a 40 W CS8673 board and a 120 W TPA3116D2 board.

**K3: another product inside a chip or module group.**
- `chip:DS18B20:TO-92` (39) — about 14 offers are probes or accessories, among them "کاور استیل مناسب برای سنسور دمای DS18B20 و PT100" (90,100), which is the page's lowest *original* price; the bare chip's offers are 73,200 (copy) and up.
- `module:NRF24L01 MODULE` — "ماژول تبدیل NRF24L01 به USB" (968,000), a PA+LNA antenna board (535,000).
- `module:CP2102 MODULE` — "کابل مبدل USB به TTL با تراشه CP2102" (726,000).

**K4: passive class mix.**
- `passive:resistor 10kω tht` (21 offers) — **all 21** are NTC thermistors ("مقاومت حرارتی 10 کیلو اهم 5 درصد NTC") and resistor arrays ("مقاومت اری 10K اهم 9 پایه"). This is the first result of a Lahim search for "resistor 10k"; the plain ¼ W resistors are on other pages.
- Whole snapshot: 249 of 4,755 offers keyed as resistors name a thermistor, array, pot, LDR, varistor or shunt, in 117 groups (100 of them at least half such).
- `passive:crystal 8mhz` — four SMD 7x5 oscillators (134,000 to 380,000) among 12,000 to 27,000 crystals.

**K5: package label wrong.**
- `chip:BD139:DIP` (28) and `chip:BD140:TO-220` (24): the titles say TO-126. "TO-126" is not in the package list (`partscan/normalize.py`), so the family took a shop's package field (DIP) or a neighbour's (TO-220).
- The same gap for TO-126 (29 titles), TO-263 (44), SOT-223 (37), SOT-89 (27), TO-3P (23), TO-39 (19), TO-251 (12): 191 chip titles whose package word the matcher does not know; key shows DIP, SMD, another package or none.
- `chip:ULN2003:DIP` contains "ULN2003A - SMD"; `chip:1N5822:THT` contains "1N5822 (SS34) SMC-Package".

**K7: per-piece price.** Of 1,465 offers with pack size above 1, 206 have no pack word ("بسته", "عمده", "رول") in the title. In a seeded 25 of them, about 11 are wrong: "دیپ سوئیچ 10 تایی … DPL-10" (14,100 shown as 1,410 per piece, but it is one 10-position switch), "ماژول ال ای دی RGB 5050 مربعی 16 تایی … WS2812" (210,000 shown as 13,125), "تابلو کلید مینیاتوری … 12 تایی" (1,260,000 shown as 105,000). All 54 DIP-switch offers with pack size above 1 have this defect. Legitimate packs such as "باتری قلمی … 2 عددی" are right.

**K8: unflagged price outliers.** 52 unflagged offers cost more than 8 times, or less than one eighth of, their group's median: "مقاومت 270 کیلو اهم 1/2 وات 5 درصد" at 216,000 (median 1,740), "ترانزیستور MMBT3906 SMD" at 47,100 (median 1,660), ULN2803APG at 446,000 and 562,000 (median about 95,000). The reverse also happens: `chip:1N4148:THT` "بسته6250 تایی" at 546 per piece is flagged `too_low` although it is a reel price.

### Splits (the same part on several pages)

Whole-snapshot counts from `scripts/grouping_review.py detect` (lower bounds; detectors are conservative):

| Kind | Example | Groups / offers |
|---|---|---|
| S6 resistor keyed both `tht` and `axial` | `passive:resistor 10kω 1/4w axial` (11) and `… 1/4w tht` (2) | 307 value+power pairs, 463 offers on the smaller side |
| S2 chip family with a no-package key and a packaged key | `chip:555:` (10) beside `chip:555:DIP` (30); `chip:ATMEGA328P-U:` (2) beside `:DIP` | 108 families, 302 offers |
| S3 same part under `SMD` and `SOIC` (or `LQFP` and `TQFP`) | `chip:555:SMD` (2) and `chip:555:SOIC` (18); `chip:STM32F103C8:LQFP` (8) and `:TQFP` (11) | 82 families, 144 offers |
| S1 voltage suffix spelled differently | `chip:LM2596S-5.0` (6) and `chip:LM2596S-5V` (2) | 14 families, 67 offers |
| S5 unknown-form keys differing only in word order | "پین هدر 40*1 نری …" style duplicates | 257 groups, 454 offers |
| Module name with and without hyphen | `module:HC-05 MODULE` (11) and `module:HC05 MODULE` (12); also HC-06, MB-102 | 9 families, 21 offers beyond the largest key |

Recall for the 12,747 offers (25%) in `unknown` groups (inductors, connectors, switches, pots, tools) is not measured: they are matched only by identical normalized title. A near-duplicate search over them (same numbers, 60% word overlap) found 2,612 candidate pairs in 1,910 groups; a seeded 30 of those pairs contained about 3 true duplicates, so the candidate list is mostly different products and I do not claim a number for it. 71% of offers (36,434) sit in a one-shop group, which is partly real (roboeq lists 25,744 of the 51,115 offers and carries many items no other shop has).

### Original, copy and unknown

The part pages and search rows keep the three classes separate: `from_any` is exposed in the API (`PartSummary`, `Variant`) but no component of `web/src` reads it (graft: 3 hits, all type definitions). 814 groups have two or more classes priced; in 5 the copy "from" price is more than 15% above the original one (Uno and Mega 2560 by the owner's CH340 decision, IRF640N, C945 SMD, a 470 µF capacitor) and in 67 it is below it. The class itself is the shop's wording: roboeq labels CH340 clone boards "اصل". Two grouping defects leak into the "original from" price: the DS18B20 steel cover above, and any wrong merge that holds an expensive original (the 17.1M genuine Uno is correctly excluded as an outlier, the 9.8M "اورجینال" listing is flagged `too_high`).

## 4. The nine evaluation topics in the snapshot (what a user sees)

`python scripts/grouping_review.py search --db <snapshot>` runs `SearchEngine(<snapshot>).search(q)` read-only for nine queries chosen to match the Torob topics (the saved Torob files do not store the query text, so the queries are my reconstruction from the card titles: `ATMEGA328P`, `LM2596`, `ESP32 WROOM 32`, `NE555`, `IRF3205`, `arduino uno r3`, `TP4056`, `1N4007`, `resistor 10k`; output in `lahim-9queries.txt`). Only the top 14 pages of each query were read.
- `ATMEGA328P`: TQFP 12, DIP 8, QFN 2, and `ATMEGA328P-U:` 2 offers that should join DIP. Good.
- `LM2596`: the module page plus chip pages `LM2596S-ADJ`, `-12`, `-3.3`, `T-5`, `T-5.0`, `SX-5`, `S-5V` and `S-5.0`. Different voltages are rightly separate, but the S-package 5 V part is on two pages (`S-5V`, `S-5.0`) and the T-package 5 V part on two (`T-5`, `T-5.0`): S1.
- `ESP32 WROOM 32`: pin-count-unknown bucket 13, 38-pin 11, S3/C3/S2 boards separate, TTGO and LILYGO apart. The unknown-pin bucket still holds two WEMOS S2 mini boards.
- `NE555`: `555:DIP` 30, `555:SOIC` 18, `555:` 10 and `555:SMD` 2 (S2, S3). The `NE555 module` and `NE555 relay` are their own pages. Good.
- `IRF3205`: one 22-offer TO-220 page; IRF3205Z, IRF3205S separate. Good.
- `arduino uno r3`: Uno 35 (CH340 and original together by decision), Uno WiFi, R4 WiFi, R4 Minima, Uno Q separate. Good.
- `TP4056`: module 38 and the bare SOP-8 chip 7 on separate pages. Good.
- `1N4007`: THT 33, SMD 19, plus `1N4007WS` and a MiniMELF version. Defensible.
- `resistor 10k`: 14 pages. The first is the thermistor page (K4); the plain ¼ W resistor is split `axial`/`tht` (S6). Sizes 0402 to 1206 are rightly separate.

## 5. Comparison with Torob (saved data only; Torob was not requested again)

Everything here uses `data/eval/torob_cluster_offers.tsv` (798 offers in 9 Torob product pages, 668 labelled) and `torob_search_cards.tsv` (639 unique cards; 548 are labelled, of which 513 are parts and the rest accessories or other). Run: `python scripts/grouping_review.py torob` (output `torob-output.txt`).

**Wrong merges per Torob product page** (labelled offers; Lahim = our matcher run on the same titles):

| Cluster | Labelled | Torob wrong | Lahim wrong |
|---|---|---|---|
| d_0 ATMEGA328P-AU | 32 | 3 | 0 |
| d_1 LM2596 module | 145 | 6 | 5 (4 are CC-CV boards, 1 is a guide article) |
| d_2 ESP32 WROOM-32 | 28 (31 more are "pin count unknown", unscored) | 14 | 0 |
| d_3 NE555P | 70 | 0 | 0 |
| d_4 IRF3205PBF | 89 | 1 | 1 (an STP80NF55 whose title has no part number) |
| d_5 Arduino Uno R3 | 123 | 0 | 0 |
| d_6 lithium charger | 100 | 5 | 4 (TP4056 without protection merged with protected) |
| d_7 1N4007 | 71 | 1 | 0 |
| d_8 resistor 10k | 10 | 0 | 0 |
| **Total** | **668** | **30 (4.5%)** | **10 (1.5%)** |
| Without d_2 | 640 | 16 (2.5%) | 10 (1.6%) |

Lahim is never worse than Torob on a cluster, but the differences are small except two: clear wins on d_0 (3 against 0) and d_2 (14 against 0); within one offer on d_1 (6 against 5), d_6 (5 against 4) and d_7 (1 against 0); ties on d_3, d_4, d_5, d_8. Without d_2 the 16 against 10 gap is d_0's 3 plus three single-offer differences. Caveats stated plainly: nine clusters, each the *largest* page of one query (the noisiest kind of page); gold labels were written by an AI reviewer, fixed before tuning but rules were later tuned while looking at these same titles, so only the 125-offer held-out split (1 wrong merge) is untouched; d_2's 14 Torob errors are 30-pin against 38-pin boards, which Lahim avoids partly by putting unknown-pin boards in a coarse bucket (not scored).

**Repeated cards for one part** (`torob_splits` in `evaluate.py`, plus Lahim's matcher on the same card titles):

| | Cards (labelled parts) | Real parts | Repeated cards | Same part and same pack |
|---|---|---|---|---|
| Torob | 513 | 231 | **282** | **257** |
| Lahim matcher on those titles | 513 | 231 | 23 extra pages (and 48 cards merged into a different gold part) | n/a (pack size is not a split) |

Merge check on the same cards (`cmd_torob`, deduplicated by query, title and price, part cards only): **Lahim wrong merges 48 of 513 (9.4%); B-cubed precision 0.881, recall 0.919, F1 0.900. Torob on the same cards: precision 1.000 (each card is its own page), recall 0.441, F1 0.612.** Breakdown of Lahim's 48: LM2596 module variants 22, ESP32 boards 13, 1N4007 SMD case variants (MELF, SOD-123, SOD-123FL against SMA) 4, resistor and NTC page 4, NE555 module variants 3, other 2 (the full list is at the end of `torob-output.txt`). Many are by design (coarser than the card-level gold), but they are the price of the low repeated-card count and must be reported with it. The cluster numbers above (1.5%) and this number (9.4%) measure different things: the first compares offers inside Torob's biggest pages, the second compares one card per listing against a finer gold.

Per query the extra Lahim pages (same gold part on several Lahim pages) are: q0 1, q1 (LM2596) 8, q2 2, q3 2, q4 3, q5 0, q6 0, q7 3, q8 4 (the causes were not hand-classified). Caution: the matcher alone resolves packages only within these 513 titles; inside the snapshot the S2 to S6 splits in section 3 add more, so 23 is a floor for a full search.

**Placeholder and per-pack prices.**
- Torob: 2 of 798 cluster offers are placeholders by the gold notes (498 toman for an ATmega328P-AU, 111 toman for an IRF3205); 190 of 798 are saved with price 0 (no price shown). Torob card prices are per listing: 57 of 639 unique cards state a pack above 1 ("دیود 1N4007 میک کد Silvana-D03 بسته 50 عددی" at 135,000), and nothing divides them.
- Lahim: prices come from the crawl; 573 offers are flagged (196 `too_low`, 377 `too_high`) and never used for "from" prices; 5,510 offers (10.8%) have no price and are not shown as cheapest; pack prices are divided by the parsed pack size (1,465 offers). Its own errors are in K7 and K8 above: roughly 100 to 130 offers with a wrong per-piece price and 52 unflagged outliers. So Lahim handles placeholders and packs better than Torob, but not perfectly.

**Where the sample is too small to claim anything:** per-cluster results for d_8 (10 offers) and d_0 (32); any statement about shops outside these nine topics; Torob's behaviour for non-IC goods (not saved); Torob recall (the offers were sampled inside its pages).

## 6. Defects ranked by offers and searches affected

Each proposal is a suggestion: **no rule was changed and no label touched.** Any matching rule change needs the S5 chain and the owner's approval first.

| # | Defect | Offers affected | Searches that show it | Proposed fix (not applied) |
|---|---|---|---|---|
| 1 | Non-component or series tokens keyed as `chip:` (K1/K2): weights, volumes, connector series, motor and relay series | 1,604 in candidate groups, about 700 in wrong merges | solder wire, flux, UV paint, VGA/DB sockets, gear motors, 7-segment, couplings, terminal blocks | Extend `is_spec_token` (`partscan/normalize.py`) to `\d+(G|GR|CC|ML)`, `DB\d+`, `RJ\d+`, `KF\d+`, `AWG\d+`, `\d+LM`, `\d+PPM`; when the shop category is a non-semiconductor root (tools, connectors, motors, displays), never fall back to a `chip:` key; add the distinguishing spec (RPM, temperature, pin count, pitch, coil voltage) to the key of motor, thermoswitch and relay series. |
| 2 | Splits: `tht`/`axial` resistors (463), no-package keys (302), SMD vs SOIC (144), voltage spelling (67), word order (454), hyphen (21) | about 1,450 (overlap possible) | `resistor 10k` family, `555`, `LM2596`, `HC-05`, any resistor value | Treat `tht` and `axial` as one resistor package; in `resistor` keys drop `tht` when `axial` exists for the same value and power; map `SMD`→`SOIC` when the family's other offers say SOIC; normalize `-5V`/`-5.0`/`-5` in the family string; compare unknown-form keys by sorted tokens; strip hyphens in module model names. |
| 3 | Different voltage versions in one chip page (K6) | 160 in 14 groups | `AMS1117`, `LM2576`, `LM2596`, `LM1117` | When the title states 1.2/1.8/2.5/3.3/5/12 V or ADJ for these families, append it to the family (as `LM2596S-5.0` already is). |
| 4 | Thermistors, arrays, pots, LDR, varistors keyed as resistors (K4) | 249 in 117 groups | `resistor 10k` (first result), `resistor 100k`, `4.7k` | In `_passive_key`, route `حرارتی`, `NTC`, `PTC`, `ترمیستور`, `اری`, `شبکه`, `LDR`, `نوری`, `ولوم`, `وریستور`, `شانت` to their own passive types (`thermistor`, `resistor array`) instead of `resistor`. |
| 5 | Package words unknown (K5): TO-126, TO-263, SOT-223, SOT-89, TO-3P, TO-39, TO-251 | 191 titles | `BD139`, `BD140`, `AMS1117`, power transistors in TO-126/TO-3P | Add these packages to the table in `partscan/normalize.py` (the TO-220 and TO-92 entries show the pattern). |
| 6 | Per-piece price: "N تایی" read as a pack when it is N positions or N LEDs | 206 without a pack word, about 100 to 130 wrong; all 54 DIP switches | `دیپ سوئیچ`, LED rings and strips, breaker panels | Parse `pack_qty` only from "بسته", "عمده", "رول", "پک", "pack"; never from "N تایی" next to a multi-position noun (`دیپ سوئیچ`, `ماژول … LED`, `تابلو`). |
| 7 | Probes, adapters, cables, kits and car chargers inside chip or module pages (K3) | 7 of the 40 largest groups carry a minority of them; whole-snapshot count not measured | `DS18B20`, `NRF24L01`, `CP2102`, `PAM8403`, `QC3.0` | Keep `ضد آب`, `سیمدار`, `کاور`, `کابل`, `آداپتور`, `تبدیل` titles apart from the bare chip or module, as the existing rules do for boards. |
| 8 | Price flags: 52 unflagged outliers; reel and bulk prices flagged `too_low` | 52 + unmeasured | any cheap passive | Lower the minimum group size for the 8× rule to 3 priced offers; stop flagging offers whose pack size is above 1000 as `too_low`. |
| 9 | Variants lumped by design (display or current-limit versions, `SOIC` vs `SOP`) | not counted; this is a judgement | `LM2596`, `XL4015` | Decide with the owner; consider showing the display/no-display variant as a filter, not a new page. |

An open measurement gap, not a defect: recall inside the 12,747 `unknown`-form offers. A labelled sample drawn from the whole snapshot (not weighted toward chips and boards) is needed to give a catalogue-wide wrong-merge and split rate. I would label about 300 random offers from the snapshot and score them with `partscan.matching.evaluate`.

## 7. Limits of this review

- The hand verdicts are one reviewer's judgement of titles and prices; part identity was judged from the titles, no datasheet or shop page was opened. Groups of 13 or more offers were read as a spread of titles, not every row; the full dumps are in the evidence folder so any verdict can be re-checked.
- The hand verdicts for groups of 3 to 6 offers marked `OK` mean "read in full, nothing found", not proof; the first pass of the 26 larger random groups was a spread and some verdicts moved when I re-read them, so expect a few more small misses.
- The 100 random groups include only groups of 3 or more offers (3,669 of 32,032 groups, 19,495 of 51,115 offers); 25,106 groups hold a single offer and cannot be wrongly merged. Splits in those are the S-kind counts above.
- Detector counts are lower bounds and some overlap; the K1 estimate rests on a 30-group sample (13 wrong; I judged them once, no second reviewer).
- The 513-card merge check uses card titles only (no snapshot package resolution) and a finer gold than the 668-offer cluster check; the two are not comparable with each other.
- The Torob queries were reconstructed from card titles; the saved Torob data has no query text.
- No rule, label, snapshot or `data/eval` file was changed. Nothing was merged or pushed.

## 8. Reproduce

```text
python scripts/grouping_review.py sample --db <snapshot> --out docs/reports/2026-12-19-grouping-review
python scripts/grouping_review.py detect --db <snapshot> --out docs/reports/2026-12-19-grouping-review
python scripts/grouping_review.py torob
python scripts/grouping_review.py search --db <snapshot>
python scripts/grouping_review.py tally
```

Files in `docs/reports/2026-12-19-grouping-review/`: `top40-dump.txt`, `random100-dump.txt`, `eval9-dump.txt` (the groups as read), `*-keys.json` (which groups, seed 20261219), `*-verdicts.tsv` (my verdict per group), `detect-output.txt`, `torob-output.txt`, `tally-output.txt`, `lahim-9queries.txt`, `junk30-keys.json`, `junk30-verdicts.tsv`.
