# Hand check of the still-mixed part pages (2026-12-20)

Intent: `docs/intent/2026-12-20-flagged-mixed-groups.md`. Spec: `docs/specs/2026-12-20-flagged-mixed-groups-spec.md`.
Evidence folder: `docs/reports/2026-12-20-flagged-groups/` (worklist, verdicts, disposition, key-move output).

**Read this first.** Every verdict below is a model reading of titles and prices (eight reader agents, one chunk of 46 pages
each). They are not ground truth. The first reading of a page was never repeated by a second reader. Only pages that the
ranking script scored 5 or higher were read.

## 1. The worklist

The 2026-12-19 list of 265 pages was not saved, so it was re-derived. `scripts/flagged_groups.py rank` opens a copy of
`data/parts.db` with `mode=ro` (sha256 `14ae93b2ded3...`, 103,313 offers, 72,664 parts) and scores every page of two or more offers
(13,154 pages) by the classes the 2026-12-19 report names: word-only variants of one model code (male/female,
momentary/latching, touch, angle, shaft, case and others from the grouping rules), unit-valued variants (temperature,
contact form, positions, poles, mm, A, ohm, V, MHz, inches, channels, pins), capacitor kind words that differ or are missing,
accessory words on a chip or module page, chip keys with at least 80% of the offers in non-semiconductor shop categories,
and a price spread of 5 or more.

- 1,677 pages score 3 or more; 366 pages score 5 or more. **The 366 were read.** The other 1,311 pages (score 3 to 4) and every
  page with no tag were not read. The score is a reading order, not a verdict, so wrong merges below the cut-off exist
  unseen. Whether the 366 contain the 265 of the earlier list cannot be checked, because that list is gone.
- Files: `worklist.tsv` (ranked, with the tags that fired), `verdicts-00.tsv` to `verdicts-07.tsv` (one per reader chunk),
  `verdicts.tsv` (merged in worklist order), `disposition.tsv` (verdict, what the rules did to the page, why a page was left).

## 2. Verdicts

| Verdict | Pages |
|---|---|
| OK (one part) | 224 |
| SPLIT (two or more different parts) | 87 |
| MINOR (one part, sloppy titles) | 25 |
| UNSURE (titles do not settle it) | 30 |
| **Read** | **366** |

Of the 87 SPLIT pages the reader judged that the titles state the distinguishing fact in every offer for 45, in most for 7, and in
only some for 35. The pages of the first group are the ones where a rule does not have to guess.

## 3. Rules added (all tests first, `tests/test_flagged_groups_fixes.py`, 40 tests)

| Family | Pages in the list | Rule |
|---|---|---|
| GT2 timing pulleys (`GT2-10` and up; belts `GT2-6` are not pulleys) | 6 | bore (`شفت N`), smooth idler (no teeth) and toothed idler apart |
| `RS-365` motors | 1 | shaft length, coupling |
| KCD rocker switches | 4 | round diameter, size `W*H` (either way round), current; generic split: only when two different values are stated on one page. Current is kept for rockers because the prices separate it (30 A KCD4 425,000 and 436,000 toman against 116,000 and 267,520 for 16 A) |
| `RS16`, `RS26` selector switches | 2 | positions (digits or Persian number words) and poles |
| `TRF` PTC fuses, `61TS` glass fuses | 2 | current only; the voltage is left out because shops that omit it would split from those that state it (so 8 A 125 V and 8 A 250 V share a page) |
| `KSD-9700`, `KSD-302`, `KSD-01F` | 2 | trip temperature, NC/NO, also written `45C` |
| Servos (`MG995`, `MG996R`) | 2 | rotation 90, 120 or 270 degrees; 180 stays the plain part |
| Solder wire | 2 | wire diameter in mm, only on titles with a solder-wire word |
| Capacitors | 10 | solid or polymer kind (`جامد`, `پلیمر`, `سالید`, `SOLID STATE`), after electrolytic and tantalum so those keep their kind |
| Connectors | 4 | a complete male-and-female set (`Complete Set`, `ست کامل`) is not a single gender; `جفتی` was dropped (it can mean a two-pack) |
| Piezo plates `PZT8` | 1 | size, longest side first (also fixes `PZT4` plates written both ways round) |

A rule for the SMD can size of electrolytic capacitors was written, run on the rebuilt copy, and **removed**: it moved about 70
offers, mostly single ones, away from silent ones, shops write the size both ways round (8x10 and 10*8), and the two pages that motivated
it had the size in one shop only. Its test was replaced by a guard test that pins the page as one part.

## 4. Result on the 366 read pages

Measured on the rebuilt copy against a rebuild of the same snapshot with the unchanged code (the old-code rebuild reproduces the
snapshot exactly: 72,664 parts).

| | Pages |
|---|---|
| SPLIT pages now split into two or more pages | 31 of 87 |
| of those, **fully fixed** (every page that results is one part as far as the titles show) | 22 |
| of those, partly fixed (the stated offers are separated; silent offers, locks or one voltage stay on a bare page) | 9 |
| SPLIT pages left unchanged | 56 |
| UNSURE pages that split as a side effect (read as correct) | 4 of 30 |
| OK and MINOR pages that changed | 0 of 249 |

"Partly fixed" are 7 capacitor pages (an offer that says solid or polymer is now apart; silent offers of the same value stay together and
may still hide polymer parts), `chip:KSD9700` (the thermoswitches are apart, the one-sided and two-sided locks remain on the
bare page) and `chip:61TS` (the currents are apart, an 8 A 125 V and an 8 A 250 V fuse still share a page). The count of fixed
pages, by the readers' own verdicts and my reading of the resulting pages, is therefore **22 of the 87 pages read as wrong
merges**, 9 more are partly fixed, and 56 remain mixed.

Parts: 72,664 to 72,761 (+97). Flagged offers 884 to 881 (price-flag membership follows the page; no price code changed). Offers whose part key changed: 187 (68 into polymer capacitor pages, 119 into the other families), in 92 old keys, into 157 new keys.

**Still mixed: 56 of the 87 read SPLIT pages (plus 9 partly fixed), and 26 UNSURE pages.** `disposition.tsv` gives the reason per page. In short:

- About 21 pages are different product types under one model code (a steel cover or a cable next to the sensor or connector, a
  heater element next to the soldering station, a USB cable next to the converter module). No title word separates them from the
  real part reliably ("قاب" means a case on one title and "with case" on another), so a rule would have to guess.
- About 20 pages state the fact in some titles only and leave the others silent (SMD can size, crystal "large/small", display or
  not on a buck module, touch or not, polymer or film beside silent capacitors, disc against multilayer ceramic, pin size).
- 3 pages are relays whose contact current differs (5, 7, 10, 20 A). Earlier rounds decided that contact ratings are not keyed
  because shops round them; this stays. `module:AMS1117 MODULE` (3.3 V against 5 V) stays because the module rule excludes
  voltage ranges, an earlier false-split finding.
- The LM2596, XL4015 and XL6009 display and current-limit versions stay on one page by the owner's earlier decision 1.
- About 11 are single pages where a rule would be a one-off or the wording is ambiguous (a driver board of 3 or 4 A, a shunt meter
  of 10 or 50 A written as a current-voltage pair, a version string `V1.3` used as the key, TTL against USB RS485 wording).
- 26 UNSURE pages: the reader could not tell from the titles whether the parts differ; nothing was done to them.

## 5. Checks run

Commit `b251ad3` holds the rules, tests and evidence (no database file). The 28 new tests run against the unchanged code
(`git archive` of `bc79282`, `partscan.__file__` checked): **18 fail, 10 pass** (the 10 are guards; the 28 tests of commit e1b9bf1, the verifier reproduced it). Six more tests came with the verifier fixes (section 7); each failed on the code of e1b9bf1 before the fix.

- Full suite with the rebuilt copy placed as
  `data/parts.db`: **1,242 passed, 0 failed** in 86 s (commit 4458ae2) (`python -m pytest -q`). The checkout's `data/parts.db` is a Git LFS
  pointer (sha256 `4febb113d214...`); it was backed up, replaced by the candidate for the run, and restored (same sha256). The
  real snapshot in the main checkout was only read (`sha256sum` at the end of the work: `14ae93b2ded34ccd56f27622037356b59e8c240702dda92f04b1e819c4494266`, the same as at the start).
- Evaluation (`partscan.matching.evaluate`) on the old-code rebuild and on the new-code rebuild: **every metric identical**
  (flattened JSON diff empty). From titles: dev 4 wrong merges (precision 0.980, recall 0.970), held-out 0; Torob titles 10 wrong
  (precision 0.971, recall 0.923); our sample by shop fields: dev 8, held-out 2. The committed `data/eval/report.json` is older than the
  snapshot and records Torob-title recall 0.928 and 18 dev wrong merges by shop fields; the old-code rebuild of the current
  snapshot already gives 0.923 and 8, so the comparison that matters (old code against new code, same snapshot) shows no
  difference. `docs/MATCHING.md` quotes held-out 1 in one table;
  the measured value is 0 from titles and 2 by shop fields, before and after this change alike. `data/eval/report.json` (older
  than the snapshot) was not overwritten.
- Key-move audit (`scripts/grouping_keymove.py`, old against new): all 187 moved offers were read by hand, not a sample (189 on e1b9bf1; the difference was read as a diff). **Wrong
  splits: 0 clear, 4 ambiguous.** The ambiguous ones: a `KCD1` 3-pin rocker written `10.4*15` is separated from two silent
  oval rockers, and the `KCD3` offer written `30x13.5` was re-keyed with the 13.5 by 30 size (correct) while its silent
  siblings stay bare. Polymer capacitors moved off silent pages were all titled solid or polymer in the offer itself. One move is a merge: a `PZT4` plate written `5*10*25` joined the page of `25*10*5`.
- Verifier run 1 on `e1b9bf1`: CONDITIONAL, see section 7.

## 7. Independent verification (run 1, commit e1b9bf1)

The `verifier` agent rebuilt from the commit and reproduced: 72,664 to 72,762 parts, 189 moved offers, an identical evaluation (185 metrics, 0 differ),
1,230 passed, 18 failed and 10 passed for the new tests on the old code, the 366-page worklist and the verdict counts. It read all 189 moved offers
(no clear false split in the snapshot). It did not reproduce the "fully fixed" count (a reading, not a measurement). Verdict **CONDITIONAL**, with seven
latent false splits found with constructed titles (none present in the snapshot), all fixed in `409031b` with a failing test first:

| Finding | Fix |
|---|---|
| V1 a ceramic, film or mylar title with a solid or polymer word became polymer | polymer is checked last in `_CAP_KINDS` |
| V2 servo `تا 90 درجه سانتیگراد`, `90°C`, `90 درجه در ثانیه` read as a rotation | temperature and speed contexts skipped |
| V3 a fuse or selector that omits one of two values split from siblings that state both | fuse keyed by current only; selector needs both positions and poles |
| V4 rocker with a dual rating (`6A 250V`, `10A 125V`) split by current | rocker current ignored when the title quotes a voltage |
| V5 `جفتی` (two-pack) read as a male-and-female set | word dropped; this **gives up a genuine fix**: `FRD1.25-156` (a female lug pack and a male-and-female pair offer) is one page again |
| V6 `GT2-6` belts read as pulleys | pulley rule starts at `GT2-10` |
| V7 smooth and toothed idlers of one bore merged | `SMOOTH` and `IDLER` are separate |

Also noted by the verifier and kept as known limits: `KCD4-102N 10A` (giga, no price) is apart from two silent offers; `KSD-01F` offers lose the
`TO-220` package word; a silent offer stays on the bare page and is not merged with a sibling that states a value. The narrow re-check of `5e1d21f` (run 2) is below.

### Run 2 (commit 5e1d21f): CONDITIONAL, then fixed in 8c8cbab

The verifier closed V1 to V7 and reproduced every deterministic number (72,761 parts, 187 moved offers, evaluation identical, 249 of 249 OK/MINOR pages
unchanged, 1,236 passed, the six new tests failing on e1b9bf1). It found two latent regressions of the fixes and one wording issue:

- **N1** a dash before a servo angle (`توان 13 کیلو - 90 درجه`, the ECA title style) was read as a range, so a 90 or 120 degree ECA servo would have
  merged into the plain page. Fixed: only `digit-digit` and `تا` are ranges; test added (failed first).
- **N2** any voltage in a rocker title disables the current split, so `KCD4 16A 250V` and `30A 250V` are one page. **Kept as a known limit**, pinned by a
  test: a dual rating (`6A 250V`, `10A 125V`) cannot be told apart from a single one inside one title. The KCD4 titles in the snapshot give the current
  without a voltage, so no snapshot page is affected.
- **N3** the `FRD1.25-156` wording (above).

One existing test of this branch was edited, not loosened in silence: the 61TS test asserted a voltage split and now asserts that the voltage is ignored
(rule change, V3). No test of `bc79282` was changed.

### Run 3 (commit aa0950f, the whole branch): CONDITIONAL, then fixed in 2cbd6ae

Reproduced from the commit: 72,664 and 72,761 parts, 884 and 881 flagged offers, evaluation 185 metrics 0 differ, 187 moved offers (all read: 0 clear wrong splits,
4 ambiguous: KCD1 `10.4*15`, KCD3 `30x13.5`, `KCD4-102N 10A`/`30A` against two silent offers, and three `KCD4 16A` offers against `KCD4 4PIN 16A`, the last
already present on the old code), 1,238 passed, the new tests against `bc79282` (21 of 36 fail) and `e1b9bf1` (9 of 36 fail). Against `data/eval/report.json`
(older than the snapshot) one metric is worse, Torob-title recall 0.928 to 0.923; the old-code rebuild of the same snapshot already shows 0.923, so it does not
come from this branch. Three more latent false splits on constructed titles (0 snapshot offers), fixed with a failing test first:

| Finding | Fix |
|---|---|
| F1 solder-wire diameter written `0,8`, `0٫8` or giga's `0/8` | separators read |
| F2 selector poles in words (`دو پل`, `تک پل`) not read; `12 پلاستیکی` read as 12 poles | pole words read; a pole count may not run into a letter |
| F3 PZT8 sizes with units (`50mm*17mm*6.5mm`) or a pack count in front (`10*20`) | three sides preferred, units allowed |

`docs/MATCHING.md` now says the fuse voltage is not keyed. 
### Run 4 (commit 438d3cc, code 2cbd6ae): CONDITIONAL, then fixed in 4458ae2

Reproduced from the commit: 72,664 and 72,761 parts, flagged 884 and 881, evaluation old vs new 185 metrics 0 differ (the only metric worse than the older committed
`report.json`, Torob-title recall 0.928 to 0.923, is the same on the old code), 187 moved offers (92 old keys, 157 new keys; all read, 0 clear wrong splits, 4 ambiguous),
1,241 passed, the 39 tests on `bc79282` 23 failed, on `e1b9bf1` 12 failed, on `aa0950f` the last 3 failed, no data file or test deletion in the diff. F1 to F3, N1, V1 to V7 closed.
New latent findings (0 snapshot offers): **G1** the decimal separators (`6,35`, `6٫35`, `0/5`) were read for solder wire only, so `0,5 آمپر` on a TRF fuse keyed as 5 A and `6,35`
on a GT2 bore as 6 mm: fixed in `4458ae2` with one shared helper and a failing test first (applies to pulley bore, fuse current and rocker size). **G2** bore as `1/4 اینچ` or in
words, `500mA`, pole words above four; **G3** PZT8 with two sides only, or a `2x` pack prefix: both kept as known limits. Documentation mismatches fixed: "2 ambiguous"
in `plan.md` and in section 5 of this report now say 4. A fifth verifier run on `4458ae2` was not made.

**Verification status: the verdict stays CONDITIONAL after four verifier runs; none returned PASS.** A fifth run was started on `a13d251`, then stopped and discarded because the
owner declined it; that is recorded second-hand from the message of the parent session ("Owner says: do not run the fifth verifier."). Commit `4458ae2` (decimal separators) and the docs
after it are covered only by the implementer's own run (1,242 passed, evaluation unchanged), not by a verifier run. Known limits: G2 and G3 above, N2 (rocker current ignored when a
voltage is quoted), the ambiguous KCD cases, and the readings of the 366 pages being model readings.

## 6. Not done

- No redeploy and no committed snapshot; a rebuilt snapshot is the owner's call. Part keys changed for 187 offers, so saved
  links to those keys stop resolving after the next build, as in earlier rounds.
- The 1,311 pages of score 3 to 4 and all untagged pages were not read.
- Pages left mixed were not touched; they are listed with a reason in `disposition.tsv`.
