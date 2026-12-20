# Intent: Hand-check the part pages that are still wrong merges and fix the ones that can be fixed

- **Date**: 2026-12-20
- **Author**: Claude (side session started by the session that merged PR #6 and PR #8)
- **Branch**: `fix/flagged-mixed-groups` (cut from `feat/excel-bom-import` at `bc79282`)
- **Status**: Approved (implementation in progress)
- **Authorized-By**: the Product Owner (the user)
- **Authorization Evidence**: the parent session's brief to this session states that the owner asked in chat on 2026-12-20 to hand-check the remaining flagged (still mixed) groups and fix them. I did not read the owner's message myself; the quote is second-hand through that brief. Deploying a new snapshot is explicitly out of scope and stays the owner's decision after reviewing the result.

---

## 1. Intent

- **Capability**: a part page holds one purchasable part. A technician who opens `KSD301`, a rocker switch, a selector switch or a capacitor page sees offers of one part, so the "from" price and the offers table are comparable.
- **Users**: repair technician on a phone at the bench; workshop buying a BOM (the optimizer reads the same part keys).
- **Current problem**: the full hand check of 2026-12-19 flagged 769 wrong-merge pages; 654 could be traced, 389 are fixed and 265 are still mixed (`docs/reports/2026-12-19-final-snapshot-check.md`). The list of those 265 pages was not saved (the 28 chunk verdict files are gone), so the work list has to be re-derived first. The classes named in the report: chip pages keyed by a bare model code whose offers differ in a word-only variant (KSD trip temperature, HLS contact form, rocker size and current, selector-switch positions and poles, male and female, momentary and latching, touch and non-touch, pot values), capacitors whose titles state no package or kind, accessories filed under a chip name, and chip keys with at least 80% of their offers in non-semiconductor shop categories.
- **Expected outcome**: (1) a read-only script that ranks pages of two or more offers by suspicion; (2) one hand-read verdict per ranked page, kept in the repository this time; (3) a rule for every family whose titles state the distinguishing fact consistently, tests first; (4) the remaining pages listed with the reason no rule was added. No evaluation metric gets worse.

---

## 2. Applicable Laws (L1–L12, S1–S5)

- [x] **L2 (Evidence integrity and honest data)**: only which offers share a page changes. No price is created or changed; a flagged price still never becomes a "from" price; original, copy and unknown stay separate. Splitting moves offers to other pages, so a page's "from" price can change; this is intended.
- [x] **L5 / S1**: no shop contact. The snapshot is read through a copy opened with `mode=ro`; tests use titles only.
- [x] **L6 / L7**: every rule runs in the offline matching build; no request path changes. The ranking script is an offline, read-only tool.
- [x] **L12 / S3**: tests first for every rule; no test is deleted, skipped or loosened; no `data/eval` label is edited; the `verifier` agent runs the verification; failures are classified.
- [x] **S2**: no `.env`, key or credential is read. `data/parts.db` is not committed (verified by sha256 before and after).
- [x] **S5**: this record, `docs/specs/2026-12-20-flagged-mixed-groups-spec.md`, the `plan.md` entry, then `REVIEW.md`.
- Not materially touched: L1, L3, L4, L8, L9, L10, L11 (no API, web or request-path change).

Changing grouping rules edits the written rubric (`docs/MATCHING.md`) and is the owner's call; this work was requested by the owner. No locked law, design token or data-honesty rule changes.

---

## 3. Reused Mechanisms

- `partscan/matching/canon.py`: `_spec_signature`, `_split_by_spec`, `_SPEC_CLASSES`, `_WORD_CLASSES`, `passive_identity`, `_identify_base` (found with graft). The generic split ("when the offers of one page state different single values of the same spec, the page is split; an offer that states nothing stays on the bare page") is the mechanism every new rule reuses.
- `scripts/grouping_review.py detect` (non-semiconductor category detector), `scripts/grouping_keymove.py` (old against new keys), `partscan.matching.build`, `partscan.search.index`, `partscan.matching.evaluate`.
- Tests: `tests/test_matching_review_fixes.py` (pattern: real titles in, key out).

---

## 4. Architecture Plan: REUSE vs EXTEND

| # | Change | Class | Justification |
|---|---|---|---|
| 1 | `scripts/flagged_groups.py` (rank, dump) | EXTEND (new read-only script) | The earlier worklist was lost; the script makes it reproducible. |
| 2 | Verdict files under `docs/reports/2026-12-20-flagged-groups/` | EXTEND (data) | The brief asks to keep them. |
| 3 | New spec classes and variant words in `canon.py` for the families that the verdicts show are stated consistently | REUSE the generic split | Same mechanism as the 2026-12-19 rules; no new abstraction. |

- **Dependencies**: none new. No schema, API, web or design change.
- **Keys change**: part keys change for the affected offers. Saved links to an old key stop resolving after the next offline build, as in earlier rounds.

---

## 5. Blast Radius and Boundaries

- **Shops (S1, L5)**: none.
- **Data (L2, L6)**: `data/parts.db` is never overwritten. Builds run on a copy; the repository file's sha256 (`14ae93b2ded3...`) is checked before and after.
- **Non-goals**:
  - No redeploy and no new committed snapshot (the owner decides after reviewing).
  - No rule that guesses. A family whose titles state the fact only in some offers, or in wording shared with other meanings, is left alone and listed. False splits were the main regression of earlier rounds (amplifier wattage, mono/stereo, NPN/PNP, body material, Persian دوبل and حلقه were removed for that reason).
  - No change to `data/eval` labels, authenticity or price flags.
  - No push, no PR, no merge.
- **Reviewer limits**: the hand verdicts are model readings of titles and prices, not ground truth. Pages ranked below the cut-off of the script were not read.

---

## 6. Deterministic Verification and Evidence Plan

- [ ] Tests first: new cases fail before the rule and pass after; then the full `.venv/Scripts/python -m pytest`.
- [ ] Rebuild a copy of the snapshot (`partscan.matching.build`, then `partscan.search.index`), never `data/parts.db`; sha256 of the repository file recorded before and after.
- [ ] `python -m partscan.matching.evaluate` on the copy: no metric worse than `data/eval/report.json` and `docs/MATCHING.md` (dev 4 wrong merges, held-out 1, Torob titles 10 wrong, recall 0.923).
- [ ] `scripts/grouping_keymove.py` old against new, a sample of the moved offers read by hand; wrong splits counted and reported.
- [ ] Independent `verifier` agent run; the verdict and commit SHA are recorded in `plan.md` only from its output.
- [ ] Web lint, typecheck, build and browser: not applicable (no web change).
- [ ] Failure taxonomy per `.claude/rules/agent-independent-verification.md`.
