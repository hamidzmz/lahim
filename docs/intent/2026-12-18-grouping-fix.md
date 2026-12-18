# Intent: Keep different products out of one part page (grouping fix)

- **Date**: 2026-12-18
- **Author**: Claude (cloud session, continuing the stopped desktop session)
- **Branch**: `claude/grouping-fix-oh2nk6`
- **Status**: Implemented, awaiting owner review
- **Authorized-By**: the Product Owner (the user)
- **Authorization Evidence**: chat of 2026-12-18 16:26 UTC: "Torob-AI Product Engineer work on this project. continue from where i hit my usage limit on them in the claude desktop"; the stopped session's brief and the scope change to "all products" from the UI/UX session.

## 1. Intent

- **Capability**: a part page shows one real part; boards, kits, displays, other packages and other capacitor types get their own page, so "who has it and what does one piece cost" is answered for the right product.
- **Users**: repair technician at the bench; workshop buying a BOM.
- **Current problem**: `board:Arduino Mega 2560` mixed Mega WiFi, ADK, Pro Mini, an LCD shield and a MultiWii board, so the original "from" price came out below the copy price. The audit (`docs/reports/2026-12-18-grouping-audit.md`) found the same defect in chip and passive groups.
- **Expected outcome**: the rules in `docs/MATCHING.md` ("Grouping rules added 2026-12-18"); evaluation not worse than before.

## 2. Applicable Laws

- [x] **L2**: no price or authenticity value changes; flagged prices still never "from"; outlier flag basis widened only when too few offers are in stock.
- [x] **L5 / S1**: no shop contact; titles and fixtures only.
- [x] **L6 / L7**: rules run in the offline build; no request-path change.
- [x] **L12**: `tests/test_matching_grouping.py`, the evaluation, independent verifier.
- [x] **S3 / S5**: no test removed or weakened; this record, `plan.md` entry.

## 3. Reused Mechanisms

`identify`, `resolve_packages` and the board/module/passive identity functions in `partscan/matching/canon.py`; `normalize.package` and `_NOT_MPN`; `partscan/search/index.py` outlier rule; `partscan/matching/evaluate.py`.

## 4. REUSE vs EXTEND

- **EXTEND**: `normalize.is_spec_token` (so a shop's part-number field is checked like a title token); `index.outlier_flags` (the existing rule as a testable function); `evaluate.our_sample_titles` and `--db` / `--report` options (score without a snapshot). No new dependency.

## 5. Blast Radius

Part keys change for the titles that match the new rules; part pages and saved links for those keys move after the next offline build. The API, the web app and the database schema are unchanged.
