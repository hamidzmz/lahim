# Intent: Fix the grouping defects found by the 2026-12-19 grouping review

- **Date**: 2026-12-19
- **Author**: Claude (side session, drafted from `docs/reports/2026-12-19-grouping-review.md`)
- **Branch**: `fix/grouping-review-defects` (to be created at implementation; this record lives on `docs/grouping-fixes-spec`)
- **Status**: Approved (implementation in progress)
- **Authorized-By**: the Product Owner (the user)
- **Authorization Evidence**: chat of 2026-12-19, in the session that started this work. After that session reported the draft chain (`Authorized-By` pending, six open decisions) and asked "Do you want me to list them for you?", the owner replied "Yes, fix them". That session relayed the reply to this one and named it as approval to implement. I read the reply in that session's transcript. Note the question it answered was about listing the decisions, so the wording is read as "go ahead and fix the defects"; the owner gave no separate answer to the six decisions, so the spec's recommended options are used as defaults (section 7).

---

## 1. Intent

- **Capability**: a technician searching a common part (`resistor 10k`, `AMS1117`, `LM2576`, `BD139`, `DIP switch`, a solder-wire or connector query) gets pages that hold one part each, with the right package label and a per-piece price that is right.
- **Users**: repair technician on a phone at the bench; workshop buying a BOM (the optimizer reads the same part keys and unit prices).
- **Current problem**: the review of the 2026-12-17 snapshot (51,115 offers, 32,032 parts) opened 160 groups by hand. 9 of the 40 largest groups and 10 of 100 random groups of 3+ offers are wrong merges (random: 95% interval about 5.5% to 17.4%). The offline evaluation (1.5% wrong merges) cannot see these, because they sit in shop categories its 487-offer sample barely covers. Six defect families account for most of what was found:

| # | Defect (report section 6) | Offers affected | Where a user meets it |
|---|---|---|---|
| 1 | Non-part or series tokens keyed as `chip:` (`100G`, `250G`, `10CC`, `DB15`, `7-SEGMENT`, `ZGA12`, `KSD-301`, `KF350`) | 1,604 in candidate groups, about 700 in wrong merges | solder wire, flux, UV paint, VGA sockets, gear motors, terminal blocks |
| 2 | Splits of one part: resistor `tht` vs `axial` (463), no-package keys (302), `SMD` vs `SOIC` and `LQFP` vs `TQFP` (144), voltage spelling (67), word order in title keys (454), hyphenated module names (21) | about 1,450 | `resistor 10k`, `555`, `LM2596`, `STM32F103C8`, `HC-05` |
| 3 | Different voltage versions on one page (`AMS1117` 3.3 V / 5 V / 1.8 V, `LM2576T` 3.3 / 5 / 12 V / ADJ) | 160 in 14 groups | `AMS1117`, `LM2576`, `LM2596`, `LM1117` |
| 4 | Thermistors, resistor arrays, pots, LDR, varistors and shunts keyed as resistors | 249 in 117 groups (the first result for `resistor 10k` is 21 of them) | `resistor 10k`, `100k`, `4.7k` |
| 5 | Package words the matcher does not know (TO-126, TO-263, SOT-223, SOT-89, TO-3P, TO-39, TO-251) | 191 titles | `BD139`, `BD140`, `AMS1117`, power transistors |
| 6 | "N تایی" read as a pack of N when it means N positions or N LEDs | 206 offers without a pack word, about 100 to 130 wrong; all 54 DIP-switch offers | `دیپ سوئیچ`, LED rings and strips, breaker panels |

- **Expected outcome**: the numbers in section 6 of the spec, measured with the commands in section 6 of this record: the six detector counts fall, the 40 largest and 100 random verdicts improve, and the evaluation does not get worse (dev 7 wrong merges, held-out 1, Torob titles 10, recall 0.920).

---

## 2. Applicable Laws (L1–L12, S1–S5)

- [x] **L2 (Evidence integrity and honest data)**: defect 6 changes a displayed per-piece price, so the fix must keep "per-piece prices derive from pack prices only through the parser's recorded pack size". No price is invented; where "N تایی" is not a pack the offer keeps its listed price as one piece. Defects 1 to 5 change only which offers share a page, so a flagged price still never becomes a "from" price and original, copy and unknown stay separate. Several fixes split or move an offer between pages, so a page's "from" price can change; this is intended and is listed in the spec's blast radius.
- [x] **L5 / S1**: no shop contact. Titles and fixtures only; the snapshot is read-only.
- [x] **L6 / L7**: every rule runs in the offline matching build (`partscan.matching.build`) and the offline index build; no request path changes.
- [x] **L8**: no new query on a request path.
- [x] **L12 / S3**: fixture tests for every rule (`tests/test_matching_grouping.py`, `tests/test_normalize.py` or the existing file for `pack_qty`), none removed or loosened; `data/eval` labels never edited to fit a rule; independent verifier run; failures classified.
- [x] **S2**: no `.env`, key or credential is touched; the snapshot (`data/parts.db`, Git LFS) is not committed by this change.
- [x] **S5**: this record, `docs/specs/2026-12-19-grouping-fixes-spec.md` and the `plan.md` entry.
- Not materially touched: L1 (no API change), L3, L4 (no UI string or digit), L9, L10, L11.

**Matching-rule changes need the owner's approval before implementation** (AGENTS.md, reasoning step 5: "Stop and ask before changing ... the data-honesty rules"; `docs/MATCHING.md` is the written rubric). The open owner decisions are in section 7.

---

## 3. Reused Mechanisms

- **Python**: `is_spec_token` and `_NOT_MPN` and `pack_qty` and `_PACKAGES` in `partscan/normalize.py`; `_PKG_ALIASES`, `_SMD_FAMILY`, `_CHIP_RULES`, `chip_identity`, `passive_identity`, `module_core`, `resolve_packages`, `identify` in `partscan/matching/canon.py`; the outlier and flag code in `partscan/search/index.py` is read, not changed.
- **Pattern**: the 2026-12-18 audit-fix rules (`docs/MATCHING.md`, "Grouping rules added 2026-12-18" and "Showcase grouping"): each rule is a small regex or table entry pinned by real titles in `tests/test_matching_grouping.py`.
- **Tools**: `python -m partscan.matching.evaluate --report <scratch>`, `scripts/audit_grouping.py`, and the new `scripts/grouping_review.py` (`detect`, `torob`, `tally`, `search`), committed with the review.
- **Tests and fixtures**: `tests/test_matching_grouping.py` (217 tests today), `tests/fixtures/`, `data/eval/` (read-only).

---

## 4. Architecture Plan: REUSE vs EXTEND

| # | Change | Class | Justification |
|---|---|---|---|
| 1 | Extend `_NOT_MPN` (weights, volumes, connector series, AWG, lumen, PPM); a table of motor, thermoswitch, terminal and relay series whose key carries the distinguishing spec | REUSE the spec-token mechanism; EXTEND for the series table | Same mechanism as the `220VAC` / `20X20MM` fix; the series table is new data, small, and listed in the spec. |
| 2 | `AXIAL` and `THT` one resistor package; `SMD` upgraded to the family's dominant specific SMD package in `resolve_packages`; `LQFP` and `TQFP` one key; voltage suffix normalized; module model hyphen removed from the key | REUSE `resolve_packages` and `_PKG_ALIASES`; EXTEND one rule in `resolve_packages` | Smallest change that merges the pairs counted in the report. Word-order normalization of `unknown:` keys is **not** proposed (see non-goals). |
| 3 | A rule for `LM2575/76/96` (S, T, HV) and a wider voltage table for `AMS1117`, `LM1117`, with the voltage read from the title when the part number lacks it | EXTEND: `chip_identity` gets the title as an optional argument | The voltage often exists only in words ("رگولاتور 3.3 ولت AMS1117"), so the part number alone cannot decide. |
| 4 | Thermistor, array, pot, LDR, varistor and shunt words leave the resistor branch of `passive_identity` | REUSE (the branch already excludes `متغیر|پتانسیومتر|ولوم|trim`) | Add words to an existing exclusion; a thermistor gets its own key `thermistor …` or a title key. |
| 5 | Seven packages added to `_PACKAGES` (`normalize.py`) and `_PKG_ALIASES` (`canon.py`); decision on whether TO-263 and SOT-223 join `_SMD_FAMILY` | REUSE (table entries) | Same pattern as TO-3 and TO-247. |
| 6 | `pack_qty`: a bare "N تایی/عددی" next to a multi-position noun is not a pack | EXTEND: a guard list in `normalize.py` | The ambiguity is in the Persian wording, so a noun guard is the narrowest fix. |

- **Dependencies**: none new. No schema, API, web or design change.
- **Keys change**: part keys change for the affected offers (for example `chip:BD139:DIP` becomes `chip:BD139:TO-126`). Saved links to old keys stop resolving after the next offline build, as in the 2026-12-18 fixes.

---

## 5. Blast Radius and Boundaries

- **Shops (S1, L5)**: no request to any shop. Tests use fixtures and the saved eval titles.
- **Data (L2, L6)**: `data/parts.db` is written only by the offline build, and only after the code is merged and the owner agrees. Implementation validates on **scratch rebuilds** (a copy of the snapshot rebuilt with `partscan.matching.build` then `partscan.search.index`), never the repository file. The 23-process crawl running on this PC is not touched; scratch rebuilds wait until it has finished or use a low-priority single process.
- **Locked items touched**: the grouping rubric (`docs/MATCHING.md`) gains rules, which is the owner's call. No design token, shell, error contract or data-honesty rule changes. Price flags are outside this change (report defect 8, not in scope).
- **Non-goals**:
  - No change to `data/eval` gold labels, to authenticity values or to price flags.
  - No decision on the LM2596 display or current-limit variants, the CH340 or Uno/Nano boards, or ESP32 board models: those are product choices in section 7.
  - No word-order normalization of `unknown:` keys: "male to female" and "female to male" adapters have the same words, so it would create wrong merges for 454 offers of gain.
  - No catalogue-wide labelling run (a separate task: label about 300 random offers and score them).
- **Background processing (L7)**: all work is the existing offline build; nothing moves into a request.

---

## 6. Deterministic Verification and Evidence Plan

- [ ] **Python tests**: `.venv/Scripts/python -m pytest tests/test_matching_grouping.py -q` (new title tests per rule), then the full `.venv/Scripts/python -m pytest`.
- [ ] **Evaluation, never overwriting `data/eval/report.json`**: `python -m partscan.matching.evaluate --db <scratch rebuilt copy> --report <scratch>/report.json`. Pass criteria: dev wrong merges no more than 7 and held-out no more than 1; Torob-title wrong merges no more than 10 and recall no lower than 0.920; the `data/eval` diff is empty.
- [ ] **Detector run on the rebuilt scratch copy**: `python scripts/grouping_review.py detect --db <scratch copy>` and compare with `docs/reports/2026-12-19-grouping-review/detect-output.txt` (counts for K1 candidates, resistor class, unknown packages, S1 to S6, pack size).
- [ ] **Torob card check**: `python scripts/grouping_review.py torob` before and after; the 48 merged cards and the 23 extra pages must not grow. The LM2596 and ESP32 numbers move only if the owner decides section 7 questions 1 and 2.
- [ ] **Hand verdicts**: re-run the same 40 + 100 groups (`top40-keys.json`, `random100-keys.json`, seed 20261219) against the rebuilt copy, record new verdicts, and run `python scripts/grouping_review.py tally`. The 10 random wrong merges and 9 top-40 wrong merges should drop; any group that gets worse is a finding.
- [ ] **Key-movement audit** (as in verifier run 13): every offer whose key moved between parent and HEAD, listed with old and new key, 0 wrong moves in a seeded sample of 150.
- [ ] **Web lint, typecheck, build, browser**: not applicable (no web change); say so in `REVIEW.md`.
- [ ] **Failure taxonomy**: `PRODUCT_FAILURE` (a wrong move) is fixed and re-verified; `TEST_FAILURE` fixes the test only if the fixture was wrong; `HARNESS_FAILURE` (missing venv, LFS pointer instead of the snapshot) is recorded; `INFRA_FAILURE` covers a missing snapshot; `TOOLING_ARTIFACT` covers encoding and shell-quoting problems (the review hit two).

---

## 7. Owner Decisions (defaults taken from "Yes, fix them", 2026-12-19)

The owner did not answer these separately. The spec's recommended options were taken as defaults; the owner can still reverse any of them. Decisions 1 and 2 stay exactly as today.

1. **LM2596 modules**: keep display, current-limit (CC-CV), HV and fixed-12 V versions on one page (today, by the rubric) or split them? The card check shows 22 of Lahim's 48 merged Torob cards are exactly this. Splitting makes pages more exact and adds repeated pages.
2. **ESP32 boards**: S3, C3, C6 and display boards share one page per chip; 13 merged cards. Split by board model (DevKitC, Super Mini, specific Waveshare boards) or keep per chip?
3. **Non-semiconductor series** (defect 1): choose how far to go. Option A, spec-token words only (certain). Option B, A plus a named table of series keyed with their distinguishing spec (RPM, trip temperature, pin count, pitch, coil voltage). Option C, a generic spec signature for any chip-keyed offer in a non-semiconductor shop category; it splits colour variants, and in the 30-group sample 17 groups (servo models, rocker switches) are coherent today and would be cut. The spec recommends A and B.
4. **Packages**: should SOT-223 and TO-263 join `_SMD_FAMILY` (one `SMD` key, as `TO-252` does not) or keep their own keys (the SOT-223 and SOT-89 `AMS1117` offers then separate)? The spec recommends their own keys because the footprints differ.
5. **Pack price**: for sets such as "سیم برد بوردی 65 تایی" (a set of 65 wires), is price per wire the right headline, or should the set stay one piece? The spec keeps one piece for sets and positions, and a pack only when a pack word is present.
6. **Rebuild**: after merge, may the owner's machine rebuild and commit a new `data/parts.db` (Git LFS) as in the 2026-12-18 snapshot releases?
