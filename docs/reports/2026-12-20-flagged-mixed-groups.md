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

## 3. Rules added (all tests first, `tests/test_flagged_groups_fixes.py`, 28 tests)

| Family | Pages in the list | Rule |
|---|---|---|
| GT2 timing pulleys | 6 | bore (`شفت N`) and smooth idler |
| `RS-365` motors | 1 | shaft length, coupling |
| KCD rocker switches | 4 | round diameter, size `W*H` (either way round), current; generic split: only when two different values are stated on one page. Current is kept for rockers because the prices separate it (30 A KCD4 425,000 and 436,000 toman against 116,000 and 267,520 for 16 A) |
| `RS16`, `RS26` selector switches | 2 | positions (digits or Persian number words) and poles |
| `TRF` PTC fuses, `61TS` glass fuses | 2 | current, and voltage for `61TS` |
| `KSD-9700`, `KSD-302`, `KSD-01F` | 2 | trip temperature, NC/NO, also written `45C` |
| Servos (`MG995`, `MG996R`) | 2 | rotation 90, 120 or 270 degrees; 180 stays the plain part |
| Solder wire | 2 | wire diameter in mm, only on titles with a solder-wire word |
| Capacitors | 10 | solid or polymer kind (`جامد`, `پلیمر`, `سالید`, `SOLID STATE`), after electrolytic and tantalum so those keep their kind |
| Connectors | 4 | a complete male-and-female set (`Complete Set`, `ست کامل`, `جفتی`) is not a single gender |
| Piezo plates `PZT8` | 1 | size, longest side first (also fixes `PZT4` plates written both ways round) |

A rule for the SMD can size of electrolytic capacitors was written, run on the rebuilt copy, and **removed**: it moved about 70
offers, mostly single ones, away from silent ones, shops write the size both ways round (8x10 and 10*8), and the two pages that motivated
it had the size in one shop only. Its test was replaced by a guard test that pins the page as one part.

## 4. Result on the 366 read pages

Measured on the rebuilt copy against a rebuild of the same snapshot with the unchanged code (the old-code rebuild reproduces the
snapshot exactly: 72,664 parts).

| | Pages |
|---|---|
| SPLIT pages now split into two or more pages | 32 of 87 |
| of those, **fully fixed** (every page that results is one part as far as the titles show) | 24 |
| of those, partly fixed (the stated offers are separated; silent offers or locks stay on a bare page) | 8 |
| SPLIT pages left unchanged | 55 |
| UNSURE pages that split as a side effect (read as correct) | 4 of 30 |
| OK and MINOR pages that changed | 0 of 249 |

"Partly fixed" are 7 capacitor pages (an offer that says solid or polymer is now apart; silent offers of the same value stay together and
may still hide polymer parts) and `chip:KSD9700` (the thermoswitches are apart, the one-sided and two-sided locks remain on the
bare page). The count of fixed pages, by the readers' own verdicts and my reading of the 103 resulting pages, is therefore
**24 of the 87 pages read as wrong merges**, 8 more are partly fixed, and 55 remain mixed.

Parts: 72,664 to 72,762 (+98). Offers whose part key changed: 189 (68 into polymer capacitor pages, 121 into the other families), in 93 old keys, into 159 new keys.

**Still mixed: 55 of the 87 read SPLIT pages (plus 8 partly fixed), and 26 UNSURE pages.** `disposition.tsv` gives the reason per page. In short:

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
(`git archive` of `bc79282`, `partscan.__file__` checked): **18 fail, 10 pass** (the 10 are guards). Against the new code all 28 pass.

- Full suite with the rebuilt copy placed as
  `data/parts.db`: **1,230 passed, 0 failed** in 99 s (`python -m pytest -q`). The checkout's `data/parts.db` is a Git LFS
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
- Key-move audit (`scripts/grouping_keymove.py`, old against new): all 189 moved offers were read by hand, not a sample. **Wrong
  splits: 0 clear, 2 ambiguous.** The ambiguous ones: a `KCD1` 3-pin rocker written `10.4*15` is separated from two silent
  oval rockers, and the `KCD3` offer written `30x13.5` was re-keyed with the 13.5 by 30 size (correct) while its silent
  siblings stay bare. Polymer capacitors moved off silent pages were all titled solid or polymer in the offer itself. One move is a merge: a `PZT4` plate written `5*10*25` joined the page of `25*10*5`.
- Verifier: see `plan.md`.

## 6. Not done

- No redeploy and no committed snapshot; a rebuilt snapshot is the owner's call. Part keys changed for 189 offers, so saved
  links to those keys stop resolving after the next build, as in earlier rounds.
- The 1,311 pages of score 3 to 4 and all untagged pages were not read.
- Pages left mixed were not touched; they are listed with a reason in `disposition.tsv`.
