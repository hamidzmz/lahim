# Plan Log

One entry per change, newest first. See `.claude/rules/plan-mode.md` for the lifecycle and `REVIEW.md` for the review checklist.

---

# Part page density, search rows at 1024 px, Latin value alignment — Implementation Plan

- **Branch**: `fix/part-page-density` (cut from `main` at `71592f8`)
- **Intent Record**: `docs/intent/2026-12-22-part-page-density.md`
- **Spec**: not separate; the intent record carries the scope (web layout and one list merge, no contract change)
- **Review that led here**: `docs/reports/2026-12-22-responsive/second-opinion-review.md` (items 1 to 5)
- **Status**: MERGED and deployed (verifier verdict CONDITIONAL, findings fixed)
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-22
- **Authorization Evidence**: chat of 2026-12-22, "Yes, do 1 to 5"; for the commit, push, merge and deploy, the owner's answer "yes carry on with that go ahead" to my proposal (commit, push, PR, merge into `main`, deploy with `deploy/deploy.sh`, live check)

## 1. Scope

`web/src` components and the part page, plus `scripts/ui-ux-audit.mjs`. No API, data, token or shell change.

## 2. Steps

- [x] Merge the quantity calculator into the offers list (stepper, presets on phones too, add N to my list, totals per quantity through `quote()`); `quantity-calculator.tsx` removed
- [x] Compact offer rows: two lines below 44 rem, one line from a 44 rem table width, table from 1024 px; the phone buy button is 6 rem, the datasheet button is icon-only below 1024 px; "قیمت ۳ روز پیش" instead of a bare age on phones; stock counts through `formatNumber`
- [x] Part page order: offers right after the price decision, then the price spread
- [x] Search rows one line from a 40 rem list width (20 rem price strip); `PartName oneLine` keeps the name on one line at every width
- [x] `ltr text-start` to `ltr text-right` in the part facts, the facet panel and the shops cards
- [x] Audit script: calculator-row check replaced by "Quantity 10 shows totals in the offers list and sorts by them"
- [x] Own run (local build, API on :8000, web on :3001): `npx tsc --noEmit` exit 0, `npm run lint` exit 0, `npm test` 20 passed, `npm run build` exit 0. Audit run 1: `Checks: 180 Passed: 161 Warnings: 18 Failed: 1` (facet option click, `lastClickHit=SPAN`; the same click works by hand, navigation in 250 ms); run 2 on the same build: `Checks: 180 Passed: 162 Warnings: 18 Failed: 0` (flaky, both logs in `artifacts/`); final build after the last wording fix: `Checks: 180 Passed: 162 Warnings: 18 Failed: 0`. Measurements (same-origin iframe sweep, 7 routes x 10 widths, 320 to 1920 px): no sideways page scroll; part page offers heading at y = 1170 px at 390 (live before: 3043); offer rows 122 to 139 px at 390 (live: 189 to 231), about 72 px at 768 and 900 (live: 209 to 231); search rows one line at 768 and 1024 (106 to 123 px; at a 1024x1024 viewport 5 full rows above the fold against 3 to 4 live, 166 px rows; at 1024x768 the verifier measured 3 full rows of 124 px). Screenshots: `artifacts/qa/part-density-2026-12-22/`
- [x] Independent verifier run (section 3); findings F1 to F4 fixed, own re-check below
- [x] Committed as `64831e2`, PR #18 merged into `main` (merge commit `6b42901`); deployed 2026-12-22T20:01:56Z from the clean tree with `deploy/deploy.sh` at tag `6b42901c3d`: web image `sha256:aaa10ab267f9...`, api image unchanged `sha256:7550f0592e30...`, database `ca580633df9f...` unchanged (local shipped copy and server file hashed equal before the deploy, so no swap). Live check on https://lahim.hirasatech.ir: `/api/health` ok; `/`, `/search?q=IRF3205`, `/shops`, `/how`, `/list?mode=paste` and `/part/chip%3A555%3ADIP` HTTP 200; the part page carries the quantity presets and no `data-quote-list`; width sweep on 4 routes at 320, 390, 768, 1024 and 1440 px (20 pairs): no sideways page scroll; offers heading at y = 1170 px at 390; offer rows 122 to 139 px at 390, 72 to 89 px at 768, 76 to 114 px at 1024; search rows one line at 768 and 1024 (106 to 123 px); four full rows at 390x844 for IRF3205.

## 3. Verification Gate

Run 1, uncommitted working tree on `fix/part-page-density` (base `71592f8`), verifier agent (its first attempt stopped on an API authentication error and was resumed): **CONDITIONAL**, 2 PRODUCT_FAILURE (both low), 0 TEST_FAILURE, 0 HARNESS_FAILURE, 0 INFRA_FAILURE, 2 TOOLING_ARTIFACT (Playwright browser locked by another session, a heredoc quoting error). `.venv/Scripts/python -m pytest -q` exit 0, `1242 passed, 1 warning in 136.64s`; `npm run lint` exit 0; `npx tsc --noEmit` exit 0; `npm test` 20 passed; `npm run build` exit 0; `node scripts/ui-ux-audit.mjs` exit 0 with `Checks: 180   Passed: 162   Warnings: 18   Failed: 0`. L2: at qty 50 on `/part/chip%3A555%3ADIP` the verifier ran `quote.ts` on the 29 API offers and compared with the 25 rendered in-stock rows: 0 mismatches in order, total or per-piece price; "ارزان‌ترین" on row 0 only; 0 flagged rows with a total or the cheapest mark; out-of-stock rows show no total. L4: Latin facts aligned with their labels at 390 (`DIP` right edge 190 = label 190, `555` 357 = 357). L10: no control under 44 px in the offers section at 390; four full rows at 390x844 on IRF3205; no sideways scroll at 320/390/768/1024/1440 on the part and search routes; offers table 972 px in a 974 px card at 1024. Screenshots: `artifacts/qa/part-density-verifier-2026-12-22/`.

Findings and what was done:
1. F1 (low, docs) "5 full rows at 1024" did not state the viewport height; the verifier measured 3 at 1024x768. Fixed: the step now says 5 at 1024x1024 and quotes the verifier's 3 at 1024x768.
2. F2 (low, PRODUCT_FAILURE, accessibility) the quantity input's `aria-label="تعداد"` did not contain the visible label "تعداد مورد نیاز" (WCAG 2.5.3). Fixed: the visible label is now "تعداد", the same as the accessible name (the audit selects the input by that name).
3. F3 (low, PRODUCT_FAILURE, cosmetic) at 1024 the stock column wrapped word by word (rows 90 to 125 px). Fixed: the datasheet button is icon-only up to 1280 px and the stock count and age do not wrap; own measurement at 1024: stock column 141 px, rows 76 to 114 px, table not wider than its card.
4. F4 (low, test gap) the new audit check only looked for "هر عدد" in the first row. Fixed: it now parses the totals of every row that can fill the order and asserts they are in ascending order, that "ارزان‌ترین" is on the first row only, and that no flagged row has a total or the mark.
5. F5 (info) ESP32 with the in-stock chip shows 3 full rows at 390x844; below 40 rem the row layout is unchanged by this diff (known limit, report of 2026-12-22).
6. S5: no separate spec (the intent record carries the scope); the intent record and the review are untracked until the owner asks for a commit.

Own re-check after the fixes (rebuilt tree): `tsc` and lint exit 0, `npm test` 20 passed, `npm run build` exit 0. Audit run A: `Checks: 180 Passed: 161 Warnings: 18 Failed: 1`, the facet-option click (`lastClickHit=SPAN.min-w-0 flex-1 truncate`, a category item, not touched by this change; the same click by hand navigates in 250 ms). Run B: the local web server died mid-run when the agent session restarted (pages did not load), INFRA_FAILURE. Run C, server and audit in one process: `Checks: 180   Passed: 162   Warnings: 18   Failed: 0`. The facet-click check failed in 2 of 6 audit runs on this branch, always the same step; I classify it as a HARNESS_FAILURE (the click probably lands before hydration). Logs in `artifacts/audit-density*.log`. These fixes were re-checked by me only, not by a second verifier run.

---

# Responsive layout on every screen width — Implementation Plan

- **Branch**: `fix/responsive-layout` (cut from `main` at `3218572`)
- **Intent Record**: `docs/intent/2026-12-22-responsive-layout.md`
- **Spec**: not separate; the intent record carries the scope (web layout only, no contract change)
- **Status**: VERIFIED (verifier verdict CONDITIONAL, findings fixed)
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-22
- **Authorization Evidence**: chat of 2026-12-22 (quoted in the intent record)

## 1. Scope

`web/src` layout classes only, plus `scripts/ui-ux-audit.mjs`. No API, data, token or shell change.

## 2. Steps

- [x] Reproduce on the live site: 130 page-width pairs (10 routes x 13 widths) and 24 screenshots, saved in `artifacts/qa/responsive-before-2026-12-22/`
- [x] Fix: result rows by list width, offers and shops tables as cards below 1024 px, part-number cap, footer grid, card footer wrap, titles on clipped text
- [x] Audit script: viewports 320 and 1024 px, route `/search?q=ESP32&in_stock=1`, row-overlap check; stale fixture `chip:LM2596S-ADJ:SMD` (the key no longer exists since the 2026-12-20 grouping) replaced by `chip:555:DIP`
- [x] Own run: `tsc --noEmit` clean, `npm run lint` clean, `npm test` 20 passed, `npm run build` exit 0, audit 180 checks, 0 failed, 18 warnings (shop-title Latin digits, a dead shop image)
- [x] Independent verifier run on `c9e77a0`: CONDITIONAL (details in section 3); findings 1 and 2 fixed in the follow-up commit, own re-check below
- [x] PR #14 merged into `main` (merge commit `8cbe0de`); deployed 2026-12-22T17:34Z from the clean tree with `deploy/deploy.sh` at tag `8cbe0de052`: api image `sha256:7550f0592e30...` (unchanged code), web image `sha256:6e8e19e2ee3e...`, database `ca580633df9f...` (unchanged, not swapped); live check on https://lahim.hirasatech.ir at 320, 360, 390, 430, 600, 768, 820, 1024, 1280, 1440 and 1920 px on 7 routes (77 pairs): no sideways page scroll, no overlapping cells, no clipped table; `/api/health` ok

- [x] Follow-up (branch `fix/calculator-rows`): phone card redesign of the quantity calculator rows and the offer rows (intent record section 7, report `docs/reports/2026-12-22-responsive.md`). Own run: `tsc` and lint clean, `npm test` 20 passed, `npm run build` exit 0, audit `Checks: 180   Passed: 162   Warnings: 18   Failed: 0` on the third attempt (the first two attempts hit a crashed local Next.js server, exit code 3221226505, TOOLING_ARTIFACT). **No independent verifier run for this follow-up.** Merged as PR #16 (merge commit `7b0a607`), deployed 2026-12-22T18:06Z with `deploy/deploy.sh` at tag `7b0a607e5e` (the first attempt stopped before shipping because the api image was not tagged by a transient Docker build problem; the second attempt was clean): web image `sha256:c46aa0ca4f4b...`, api image unchanged `sha256:7550f0592e30...`, database `ca580633df9f...` unchanged. Live check: 88 page-width pairs on 8 routes at 320 to 1920 px, no sideways scroll, no overlapping cells, no buy button outside its card or under text.

## 3. Verification Gate

Run 1, commit `c9e77a0`, verifier agent (its first attempt died on an authentication error and was resumed; no result from the first attempt): **CONDITIONAL**, 0 PRODUCT_FAILURE, 0 TEST_FAILURE, 0 HARNESS_FAILURE, 0 INFRA_FAILURE, 1 TOOLING_ARTIFACT (its web server died after the audit). `tsc --noEmit` exit 0, `npm run lint` exit 0, `npm test` 20 passed, `npm run build` exit 0, `node scripts/ui-ux-audit.mjs` exit 0 with `Checks: 180   Passed: 162   Warnings: 18   Failed: 0`. Own browser measurements at 320, 360, 390, 768, 1024 and 1440 px on 7 routes: no sideways page scroll, 0 overlapping cells in result rows (8 rows IRF3205, 24 rows ESP32 in stock), 0 cut-off buy buttons in the offers list (25 rows), shops as cards below 1024 px and a table from 1024 px, four full rows at 390x844 for IRF3205, only Yekan Bakh. Screenshots: `artifacts/qa/responsive-verifier-2026-12-22/`.

Findings and what was done:
1. (medium) The intent record said the phone layout is unchanged, but the footer is now two columns on phones (859 px instead of 1237 px tall at 390 px), related-part cards grow from 192 to 217 px at 320 px (the stock count wraps above the price) and a result row with a wrapped flag line was 4 px taller. Fixed: the intent record now states the footer and card changes as intended, and the row gap is applied only from the wider layout, so phone rows are identical to `main`.
2. (medium) Result rows took the wider padding and the "N قیمت" count from a 576 px list width (about 608 px screen) instead of 640 px. Fixed: the switch is now `@[37.5rem]` (600 px list width). Own check on the rebuilt tree: first row heights 138, 113, 138 px at 390, 560, 600 and 639 px (the verifier measured 138 px for `main` at 639 px), then 158 at 640 px; 0 overlaps and no sideways scroll at 390, 560, 600, 639, 640, 768 and 1024 px.
3. (low, note) With an active filter chip (`/search?q=ESP32&in_stock=1`) the first phone screen shows three full rows, because the chip row adds 56 px. Present on `main` too; not changed here.
4. (info, tooling) Server died after the audit; the run was repeated. No effect on the result.
5. (info) The row-overlap check in the audit compares only the four direct cells of a row; the verifier's deeper check found none. A deeper audit check is a later change.

The fixes for findings 1 and 2 were re-checked by me only (`tsc`, lint and build exit 0, row measurements above), not by a second verifier run.
---

# Hand check of the still-mixed part pages and rules for the stated families — Implementation Plan

- **Branch**: `fix/flagged-mixed-groups` (cut from `feat/excel-bom-import` at `bc79282`); merged as PR #10, merge commit `6709fc3`; deployed 2026-12-20 (see the production deploy entry)
- **Intent Record**: `docs/intent/2026-12-20-flagged-mixed-groups.md`
- **Spec**: `docs/specs/2026-12-20-flagged-mixed-groups-spec.md`
- **Report**: `docs/reports/2026-12-20-flagged-mixed-groups.md` (evidence in `docs/reports/2026-12-20-flagged-groups/`)
- **Status**: MERGED (verifier verdict CONDITIONAL)
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-20
- **Authorization Evidence**: for the push, merge and deploy, the owner's direct chat answer "Yes, all three" to my question of 2026-12-20; for the rest, second-hand: the brief of the parent session says the owner asked in chat on 2026-12-20 to hand-check the remaining flagged groups and fix them. I did not read the owner's own message.

## 1. Scope

`scripts/flagged_groups.py` (read-only ranking and dump), verdict files, rules in `partscan/matching/canon.py`, tests in `tests/test_flagged_groups_fixes.py`. No API, web, schema or data change. No push, PR, merge or deploy; the owner decides on a new snapshot.

## 2. Steps

- [x] Intent, spec
- [x] Worklist script; 366 pages (score 5 or more of 13,154 multi-offer pages) read by eight reader agents (model readings, not ground truth): 224 OK, 87 SPLIT, 25 MINOR, 30 UNSURE
- [x] Tests first (18 of 28 fail against the unchanged code, the other 10 are guards), then rules for 11 families; an SMD can-size rule was tried and removed (weak evidence)
- [x] Verifier run 1 on `e1b9bf1`: CONDITIONAL (7 latent false splits, 0 clear false splits in the snapshot); fixed in `409031b`, 6 new tests (each failed first)
- [x] Rebuild of a copy (`partscan.matching.build`, `partscan.search.index`): 72,664 to 72,761 parts; evaluation identical to a rebuild with the old code; key-move audit, all 187 moved offers read, 0 clear wrong splits, 4 ambiguous
- [x] Full suite with the candidate as `data/parts.db`: 1,242 passed (commit `4458ae2`); the pointer file was restored (sha256 `4febb113d214...`); the snapshot in the main checkout is unchanged (`14ae93b2ded3...`)
- [ ] Independent verifier run
- [ ] `REVIEW.md` walk-through, owner decision on a rebuilt snapshot

## 3. Verification Gate (Verifier Agent)

- **Run 1**, commit `e1b9bf1`, tree clean at start and end: full suite on a rebuilt copy 1,230 passed (`python -m pytest -q`, 87 s); new tests on the old code 18 failed, 10 passed; rebuild 72,664 to 72,762 parts; evaluation 185 metrics, 0 differ; key moves 189 offers (all read); OK and MINOR verdict pages unchanged 249 of 249; no data file, `.env` or price code in the diff; no test removed or skipped. Failure taxonomy: 7 PRODUCT_FAILURE (latent, found with constructed titles, 0 offers in the snapshot), 1 HARNESS_FAILURE (the LFS pointer fails DB-backed tests, handled by a rebuilt copy). Verdict: **CONDITIONAL**. Conditions: V1 to V7 fixed or pinned, report corrections, authorization evidence and the verifier verdict recorded here.
- **Fixes** in `409031b`; implementer's own run: 1,236 passed, evaluation unchanged, 72,761 parts, 187 offers moved (all read).
- **Run 2**, commit `5e1d21f`, tree clean at start and end: V1 to V7 closed; rebuild 72,761 parts, 187 moved offers, evaluation 185 metrics 0 differ, OK and MINOR pages 249 of 249 unchanged, flagged offers 884 to 881, full suite 1,236 passed (85 s), the six new tests fail on `e1b9bf1` (7 failed there including the edited 61TS test). Verdict: **CONDITIONAL**: N1 servo dash read as a range (latent, 0 snapshot offers), N2 rocker current ignored when a voltage is quoted (latent, limit), N3 report wording on `FRD1.25-156`. Taxonomy: 2 PRODUCT_FAILURE (latent), 1 HARNESS_FAILURE (LFS pointer).
- **Fixes** in `8c8cbab`: N1 fixed with a failing test first; N2 pinned as a known limit with a test; N3 wording corrected. Implementer's run: 1,238 passed, evaluation unchanged, 72,761 parts, 187 offers moved. 
- **Run 3**, tip `aa0950f` (whole branch; code `8c8cbab`), tree clean at start and end: rebuild 72,664 and 72,761 parts, flagged 884 and 881; evaluation old vs new 185 metrics 0 differ (against the older `data/eval/report.json` Torob-title recall 0.928 to 0.923, already 0.923 on the old-code rebuild); key moves 187 offers, 92 old keys, 157 new keys, all 187 read, 0 clear wrong splits, 4 ambiguous; full suite 1,238 passed (92 s); new tests on `bc79282` 21 failed of 36, on `e1b9bf1` 9 failed of 36; no `data/`, `.env` or test deletion in the diff (tests: 265 insertions, 0 deletions). Verdict: **CONDITIONAL**: F1 solder-wire decimal separators, F2 selector pole words, F3 PZT8 partial sizes (all latent, 0 snapshot offers), `docs/MATCHING.md` fuse wording, verdict not yet in `plan.md`. Taxonomy: 3 PRODUCT_FAILURE (latent), 1 HARNESS_FAILURE (LFS pointer).
- **Fixes** in `2cbd6ae`: F1 to F3 fixed with failing tests first, `docs/MATCHING.md` corrected. Implementer's run: 1,241 passed, evaluation unchanged (0 differ), 72,761 parts, 187 offers moved. 
- **Run 4**, tip `438d3cc` (code `2cbd6ae`), tree clean at start and end: rebuild 72,664 and 72,761 parts, flagged 884 and 881; evaluation old vs new 185 metrics 0 differ (against the older `data/eval/report.json` only Torob-title recall 0.928 to 0.923 is worse, same on the old code; against `docs/MATCHING.md` dev from titles 4 wrong and Torob titles 10 wrong match, held-out from titles 0 against 1 is better); key moves 187 offers, 92 old keys, 157 new keys, all read, 0 clear wrong splits, 4 ambiguous; full suite 1,241 passed (84 s); the 39 tests on `bc79282` 23 failed, on `e1b9bf1` 12 failed, on `aa0950f` 3 failed (the last three); OK and MINOR pages 249 of 249 unchanged; diff has no `data/`, `.env` or test deletion (tests: 288 insertions, 0 deletions). Verdict: **CONDITIONAL**: G1 decimal separators in the bore, fuse and rocker regexes (latent), two doc numbers ("2 ambiguous" should be 4). G2 and G3 may stay as documented limits. Taxonomy: 3 PRODUCT_FAILURE (latent), 1 HARNESS_FAILURE (LFS pointer).
- **Fixes** in `4458ae2`: G1 fixed with a failing test first; doc numbers corrected; G2 and G3 recorded as known limits. Implementer's run: 1,242 passed, evaluation unchanged (0 differ), 72,761 parts, 187 offers moved. **Run 5 on `4458ae2` / `a13d251`: started, then stopped before it produced a result and discarded.** The last verifier verdict stays **CONDITIONAL after four runs; no run has returned PASS.** The owner declined a fifth run; this is recorded second-hand from the message of the parent session (local_5acc3add), which said: "Owner says: do not run the fifth verifier." Known limits not covered by any verifier run: commit `4458ae2` (decimal separators in pulley bore, fuse current and rocker size) and the docs commits after it; G2 and G3 (bore as `1/4 اینچ` or in words, `500mA`, pole words above four, PZT8 with two sides or a `2x` prefix).
- Authorization evidence stays second-hand (the brief of the parent session); the owner's own message was not read by this session.

---

# Production deploy: nginx and Docker Compose on one Debian server — Implementation Plan

- **Deploy of 2026-12-19 (snapshot with the full hand check):** deployed by the owner's instruction ("push and deploy if everything is sound") at tag 7c29a5b250; images lahim-api sha256:c31acf6ef1ca, lahim-web sha256:4b44e7fcb603; database sha256 14ae93b2ded34ccd (103,313 offers, 72,664 parts). Live checks: /api/health ok, /api/stats 103,313 offers, home and part page render without console errors; demo evidence regenerated against the live site, 34 claims, 0 CHANGED (commit bda35e0).

- **Deploy of 2026-12-20 (snapshot with the flagged-mixed-groups rules):** PR #10 (`fix/flagged-mixed-groups`) merged into `feat/excel-bom-import` as merge commit `6709fc3` (snapshot via Git LFS, sha256 `ca580633df9f44cd...`); deployed from the clean tree of that commit with `deploy/deploy.sh` at tag `6709fc35c4`, server log time 2026-12-20T11:48:37Z. Image ids: lahim-api sha256:7550f0592e305609674a2cbfcd82fa1a72147ac732afe8b05adeddf983fa4482, lahim-web sha256:6bd3dc4c3be9416b4322996794cf4972211f126157ad147a1a31e2710f2cb7fb; database sha256 ca580633df9f44cdd87b78c4fd3b76fbac05b33c75e8381560e2d2d96e4733ae. Rollback material kept: server `/opt/lahim/data/parts.db.prev-14ae93b2` (sha256 14ae93b2ded34ccd...), `/opt/lahim/.env.prev-a195fecd3e` (previous tag `a195fecd3e`, its images remain on the server), and `data/backup/parts.2026-12-19-14ae93b2.db` in the main checkout. Live counts: `/api/stats` 103,313 offers, 7 shops, parts 56,682 (`form <> 'unknown'`; 72,761 pages in total), 2,133 parts in 3+ shops. Smoke from outside (https): `/api/health` ok; home 200; `/api/search?q=GT2-20` gives the new pages (`GT2-20 5MM`, `8MM`, `6.35MM`, `5MM SMOOTH`, `3MM IDLER`); the new key page 200; the old key `chip:GT2-20:` gives API 404 and the web page 404 with the Persian "این صفحه پیدا نشد"; `POST /api/bom` 200 and `POST /api/bom/import` (CSV) 200; containers healthy, memory 553 of 967 MiB. No rollback needed. Demo evidence regenerated: 34 claims, 1 CHANGED (parts 56,585 to 56,682), the constant in `scripts/demo_evidence.py` updated, `docs/demo/2026-12-18-demo-video-plan.md` cites only the unchanged 103,313 prices line. Authorization: the owner's direct chat answer "Yes, all three" (push, merge, deploy) of 2026-12-20, after relayed requests from the parent session. The grouping rules ship with a verifier verdict of **CONDITIONAL** (four runs, no PASS; the fifth was declined by the owner).

- **Branch**: `claude/deploy-nginx-docker-74b5c4` (from `feat/excel-bom-import` at `5d38f95`)
- **Intent Record**: `docs/intent/2026-12-19-production-deploy.md`
- **Status**: IN_PROGRESS
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-19
- **Authorization Evidence**: chat of 2026-12-19: "let's deploy the project on this server using ngnix and docker and docker compose", then "run everything I authorize that enter the server and setup the project please"

## 1. Scope

`deploy/` (production compose file, nginx template, server bootstrap, deploy script, README); the API image drops `apt-get` and `curl` (Python health probe in the Dockerfile and both compose files); `.dockerignore` extended. No application code change. CDN, TLS and the final domain name are a later step.

## 2. Steps

- [x] Production compose, nginx template, `server-setup.sh`, `deploy.sh`
- [x] Both images build locally (`lahim-web` 278 MB, `lahim-api` 254 MB); the API container started against the real snapshot answered `/api/health` and `/api/search?q=ESP32` (127 results) and reported healthy
- [x] Server bootstrapped (Docker 26.1.5, Compose 2.26.1, nginx 1.26.3, 2 GB swap, ufw 22/80/443)
- [x] Commit, then run `deploy/deploy.sh` from the committed tree. First deploy (`27e98728cd`) served the pages but `/api/search` returned 500 (`unable to open database file`): the snapshot is in WAL mode, which SQLite cannot open from a `:ro` mount. `deploy.sh` now ships a rollback-journal copy (same pages, header only). Redeployed as `3ffca1960a` (shipped database sha256 `34a03e564dda68465397a4ba4c5b5614bb7b3e6eb3366f6d27c6386aaa20a0dc`; source snapshot `5bef05fb4c8b...`); image ids are in `/opt/lahim/deploy.log` on the server.
- [x] Smoke test from outside over plain HTTP on the bare IP: `/` 200, `/search?q=ESP32` 200, `/list` 200, `/api/search?q=ESP32` 127 results, `/api/search?q=IRF3205` 8, `/api/suggest`, `/api/stats` (51,115 offers, 7 shops). Server memory after start: web 94 MiB, api 52 MiB of 967 MiB.
- [x] DNS live (A `lahim` to the server, seen from 8.8.8.8 and 1.1.1.1); nginx switched to the domain with a catch-all that refuses other names; Let's Encrypt certificate for `lahim.hirasatech.ir` issued with `certbot certonly --nginx` (no email, expires 2027-03-18, renewal by `certbot.timer`); nginx rendered by `deploy/render-nginx.sh` (HTTP to HTTPS redirect, HSTS one day). Deployed as `cda96700b3`. From outside: `https://lahim.hirasatech.ir/` 200 with a valid chain, `/search?q=ESP32` 200, `/api/search?q=IRF3205` 8 results, `http://` answers 301 to https.
- [ ] Parspack CDN in front; key-only ssh; verifier run

## 3. Verification Gate (Verifier Agent)

Pending. Not yet run; no verdict recorded.

---

# Grouping fixes from the 2026-12-19 review: non-part keys, splits, voltage versions, thermistors, packages, pack price — Implementation Plan

- **Branch**: `fix/grouping-review-defects` (cut from `docs/grouping-fixes-spec`, where the intent, spec and this entry were drafted)
- **Intent Record**: `docs/intent/2026-12-19-grouping-fixes.md`
- **Spec Reference**: `docs/specs/2026-12-19-grouping-fixes-spec.md`
- **Evidence**: `docs/reports/2026-12-19-grouping-review.md` and `docs/reports/2026-12-19-grouping-review/`
- **Status**: IN_PROGRESS (verifier runs 1 to 4 FAIL, the last only latent items; fixes applied; no run 5)
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-19
- **Authorization Evidence**: chat of 2026-12-19: "Yes, fix them", answering "Do you want me to list them for you?" after the draft chain was reported with six open decisions. Relayed to this session by the session that talks to the owner; I checked the wording in that session's transcript. Defaults for the six decisions are the spec's recommended options (spec section 9); decisions 1 and 2 (LM2596 and ESP32 variants) stay as today. No rebuild or commit of `data/parts.db`, no push, no merge until the owner says so (a full crawl is still running).

## 1. Scope

`partscan/normalize.py` (`_NOT_MPN`, `_PACKAGES`, `pack_qty`) and `partscan/matching/canon.py` (`_PKG_ALIASES`, `_CHIP_RULES`, `chip_identity`, `passive_identity`, `module_core`, `resolve_packages`), tests in `tests/test_matching_grouping.py`, and `docs/MATCHING.md`. No API, web, schema, price-flag or `data/eval` change; no shop contact; no committed snapshot.

## 2. Steps (nothing started)

- [x] Owner decisions: defaults taken from "Yes, fix them" (spec section 9).
- [x] D5 unknown packages (TO-126, TO-263, SOT-223, SOT-89, TO-3P, TO-39, TO-251): table entries and tests.
- [x] D4 thermistors, arrays, pots, LDR, varistors, shunts out of the resistor key.
- [x] D6 `pack_qty` guard for "N تایی" next to position and element nouns; decide re-derivation of stored `pack_qty` and `unit_price_toman` versus waiting for the next crawl.
- [x] D2 splits: resistor `tht`/`axial`, generic `SMD` to the family's specific package, `LQFP`/`TQFP`, module hyphen (word-order keys deliberately not done).
- [x] D3 voltage versions: `LM2575/76/96`, `AMS1117`, `LM1117`; `chip_identity` takes the title.
- [x] D1 non-part keys: Option A spec tokens, plus Option B series table if approved.
- [x] Scratch rebuild and the acceptance matrix (spec section 6); results into `docs/MATCHING.md`.
- [x] Hand check of the final snapshot candidate (groupings and duplicates): `docs/reports/2026-12-19-final-snapshot-check.md`.
- [x] Independent verifier run 5 on commit `5d0072c`: conditional FAIL (F1 relay suffix voltage, F2 dedupe blended original and copy); both fixed with tests that fail without the fix, 1,148 tests pass with the rebuilt candidate. Other findings (F3 giga pack, F4 SMD guess, F5 shorthand) recorded in `docs/reports/2026-12-19-final-snapshot-check.md`. Narrow re-check on `d508f67`: PASS (1,148 tests; F2 removed rows all match the kept row's authenticity; one low residual: `SRD-12VDC-SL-C` with the voltage in the middle of the model name is still split from its titled twin, 1+1 offers).
- [x] Full hand check of every multi-offer group (13,337 groups, reviewer agents) and the rules it led to; verifier run 6 on those rules: FAIL on four false-split families (CH340, model-code amps, plus pin counts, marketing ratings), fixed in `6af7f32`; narrow re-check: PASS (1,176 tests, 29 of 30 sampled splits correct, 1 ambiguous).
- [x] Third round after the owner asked for the remaining flagged groups to be fixed first: new rules for special capacitors, variant words, relay families, headers, cables, display sizes and LED rings; reviewers found 26 false splits in 107 changed pages and the noisy classes (amplifier wattage, mono/stereo, NPN/PNP, body material, dual-port from the Persian word for double) were removed. **Decision recorded:** this deliberately accepts that amplifier modules of one chip with different power share a page again, and removes the test test_amplifier_modules_of_one_chip_differ_by_power_and_channels together with the feature it pinned (not to hide a failure). Verifier runs 7: FAIL on four false-split families, fixed in 5683c82; narrow re-check: PASS (1,202 tests, evaluation unchanged, 36 of 40 sampled splits correct, 4 questionable, 0 definite false). 389 of 654 traceable flagged wrong-merge pages changed, 265 untouched (report).
- [x] Third snapshot committed (LFS) after that round; merged locally into `feat/excel-bom-import` on the owner's earlier instruction "Yes, merge locally"; local API restarted. No push, no production deploy: those need a further explicit go-ahead.
- [ ] `REVIEW.md` walk; merge only on the owner's instruction; snapshot release is a separate owner decision.

## 3. Verification Gate (Verifier Agent)

Implementation notes: the rules deviate from the spec in the ways listed in spec section 10 (D6 guard nouns narrowed; corpus-aware module hyphen merge; a specific case in the title beats a generic `SMD` field; `S` = TO-263; LQFP/TQFP one key). Owner decisions are the defaults of spec section 9. No rebuild or commit of `data/parts.db`, no push, no merge.

Run 1, commit `f7ee10c`, verifier agent: **FAIL (narrow)**. Rebuild from the committed snapshot copy (sha256 `5bef05fb…bdcd`, never written), `scripts/rederive_pack_qty.py --apply` (85 offers), `partscan.matching.build`, `partscan.search.index`: all exit 0. Evaluation identical to the implementer's: dev 5 wrong merges (0.977 / 0.970), held-out 1, Torob titles 10 (0.971 / 0.923). Audit: copy dearer 6, mixed package 4, outlier 1. `git diff 5d38f95..HEAD -- data/eval` empty; `tests/test_matching_grouping.py` unchanged. Pytest: targeted 355 passed; full suite with the rebuilt copy as `data/parts.db` 1045 passed (the file was restored, sha256 `5bef05fb…bdcd`). Findings (all PRODUCT_FAILURE unless noted): F1 RPM decimals truncated (7.5 read as 5); F2 `thermistor ntc 10kΩ` had no Persian label (L4); F3 thermistor key merged sizes and waterproof probes (L2); F4 `_pick_mpn` preferred `LM2596` over a module's own model (`HW411`) and put two new wrong merges into `module:LM2596 BUCK CONVERTER`; F5 generic `SMD` guessed SOIC for `LM317`; F6 gear motors of one speed and different voltage merged; F7 spec section 6 thresholds not met (acceptance); F8 plan and spec still DRAFT at HEAD (process); F9 residual spec tokens (`4KG.CM`, `6P4C`, `G5V-1` relays merged); F10 old keys return an English 404 (pre-existing gap, not this change).

Fixes after run 1 (see spec section 10): thermistors keep title keys; `_VOLTAGE_RULES` separate from `_CHIP_RULES`; D2b denominator includes all specific SMD cases; motor key carries decimal RPM and stated voltage; `G5V-1` relay series; `4KG.CM`, `6P4C` spec tokens; this plan and the spec committed with the authorization.

Run 2, commit `0da0335`, verifier agent: **FAIL (narrow)**. Rebuild and numbers reproduce the implementer's (dev 4 wrong merges 0.981 / 0.970, held-out 1, Torob titles 10 with recall 0.923, audit copy dearer 6 / mixed package 4 / outlier 1, 3,712 offers moved in 1,334 old keys); targeted pytest `362 passed`; full suite with the rebuilt copy `1052 passed` (`data/parts.db` restored, sha256 `5bef05fb…bdcd`); `git diff 5d38f95..HEAD -- data/eval` and `-- tests/test_matching_grouping.py` empty; 214 moved offers read by hand, 0 wrong; F1 to F6 and F9 confirmed fixed. Findings: V2-1 (medium, latent) the relay spec read `5V` from the model `G5V-1` when the title put the model first; V2-2 (low) shared voltage table (`AMS1117 12V`); V2-3 (low) `chip:BD140:TO-220` kept by roboeq's own package field; V2-4 (low) 5 package-less titles guessed SOIC after the SMD move inflated the count; V2-5 (tooling) two cause labels in `grouping_keymove.py`.

Fixes after run 2 (spec section 10): family token stripped before the series spec; per-family voltage versions; package counts taken before the generic `SMD` move; V2-3 and V2-5 recorded as known gaps. New tests fail on `0da0335` and pass after (5 failed, 144 passed on the old code).

Run 3, commit `1b4aad0`, verifier agent: **FAIL (narrow)**. Numbers reproduce (dev 4 wrong merges 0.981 / 0.970, held-out 1, Torob titles 10 with recall 0.923, audit copy dearer 6 / mixed package 4 / outlier 1 / pack sizes mixed 258, Torob cards 45 wrong merges of 513 with precision 0.889 and recall 0.929, 3,691 offers moved in 1,321 old keys); targeted pytest `369 passed`; full suite with the rebuilt copy `1059 passed` (`data/parts.db` restored, sha256 `5bef05fb…bdcd`); `git diff 5d38f95..HEAD -- data/eval` and `-- tests/test_matching_grouping.py` empty; two new test files only, 0 lines deleted; about 150 offers read plus all 277 D1B, 201 D3 and 142 D2b offers, 0 wrong except V3-2. Findings: V3-1 (medium, latent) relay contact rating read as coil voltage; V3-2 (low, 1 offer) PIC16F1829 `SS` merged into SOIC; V3-3 display font and terminal height read as the spec (latent); V3-4 `6-12V` picked as part number (latent); V3-5 stale doc sentences; V3-6 tooling (my invocation). Pre-existing siblings not in the series table (`25GA-370`, `KSD-9700`, `HLS6-4100H`) noted as non-blocking.

Fixes after run 3 (spec section 10): coil-voltage set, SSOP/`SS` guard on the SMD move, font and pitch guards, `6-12V` token, stale text corrected. The new tests fail on `1b4aad0` (7 failed, 149 passed on the old code) and pass after.

Run 4, commit `7ccc13d`, verifier agent: **FAIL (narrow, latent only)**. Reproduced exactly: rederive 85 offers, 32,294 parts, evaluation JSON byte-identical to the committed one (dev 4 wrong merges 0.981 / 0.970, held-out 1, Torob titles 10 with recall 0.923), audit 6 / 4 / 1 / 258, Torob cards 45 of 513 merged (0.889 / 0.929), keymove 3,701 offers in 1,327 old keys; targeted pytest `376 passed`; full suite with the rebuilt copy `1066 passed` (`data/parts.db` restored, sha256 `5bef05fb…bdcd`); `data/eval` and `tests/test_matching_grouping.py` diffs empty; 192 new-seed moves, all 235 D4 moves and the 12 offers that differ from `1b4aad0` read, 0 wrong; run-3 findings V3-1, V3-4 closed, V3-2 closed for the live offer. Remaining findings, all latent (0 real offers): V4-1 the MSOP claim in the spec was not true of the regex; V4-2 pitch regex had no left boundary; V4-3 stale "130 titles"; V4-4 Latin unit words in new key names (L4 observation); V4-5 to V4-8 contrived titles. The verifier judged nothing remaining to be blocking for the snapshot rebuild.

Fixes after run 4 (spec section 10): MSOP, VSSOP and QSOP join the SSOP guard; the pitch needs a left boundary; the test count corrected. The rebuild on the snapshot is identical before and after these three fixes (the cases are latent). **No fifth independent run was done**; the fixes are pinned by tests (`382 passed` in the three matching files) and the full suite passed again. Status therefore stays `IN_PROGRESS`, not `VERIFIED`: the last independent verdict on record is FAIL (narrow, latent, judged non-blocking), and the owner decides whether to accept it, to ask for a run 5, or to take the open latent items (spec section 10) into a follow-up.

Owner decision (chat of 2026-12-19, answering "Accept the last verifier verdict and take the open items later?"): **"Accept"**. Recorded as: the run 4 verdict (FAIL, latent items only, judged non-blocking) is accepted, and the open latent items go to a follow-up intent. No fifth run. The status stays `IN_PROGRESS`, not `VERIFIED`, because no independent run passed; nothing is merged, pushed or rebuilt. The owner's answer did not separately name the spec section 6 thresholds or the saved-link churn below, so they are listed as open for the owner.

After run 4 and the owner's acceptance, the owner asked for the new crawl (run 2026-12-19) to be added to the product and the grouping hand-checked. A provisional build on a scratch copy found and fixed defects specific to the new data (ickala shorthand resistors, standards and cable types read as chips, `A60KTYZ` motors, more relay models); see `docs/reports/2026-12-19-new-crawl-grouping-check.md`. **Those changes have had no independent verifier run.** Skytech is still crawling, so no snapshot was committed, pushed or deployed.

Owner instructions after run 4 (chat of 2026-12-19): wait for skytech to finish before publishing; then hand-check everything for grouping and duplicates (wrong merges, wrong splits, the same product in several groups or offered twice) on the final build before any release. Crawl status at 18:35: ickala, giga, eca and roboeq finished cleanly; skytech about 2 hours from done for seven shards, `skytech-s7` finished (complete, no products above id 29,033; see `docs/reports/2026-12-19-new-crawl-grouping-check.md`).

Owner waivers wanted (not separately answered): spec section 6 thresholds not met (audit copy dearer 6 against 5; non-part chip groups 212 against under 100; word-order variants of `unknown:` keys 263 groups); the open latent items above; the 698 resistor `axial` to `tht` key renames and the 1,271 old keys that no longer exist (saved links).

Owner waivers wanted for F7 (spec section 10): audit copy-dearer 6 against 5; non-part chip groups 212 against under 100; word-order variants of `unknown:` keys 263 groups.

---

# Snapshot release 2 (ESP32, 1N4007, BOM upload merged) — Implementation Plan

- **Branch**: `chore/data-snapshot-showcase` (from `feat/excel-bom-import` at `9c56825`)
- **Status**: IMPLEMENTED
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-18
- **Authorization Evidence**: chat of 2026-12-18: "Yes, push it", answering "Commit and push the rebuilt snapshot to GitHub too?"

`data/parts.db` (Git LFS) rebuilt from the same crawl (51,115 offers) with the merged matcher (`9c56825`): `partscan.matching.build`, then `partscan.search.index`, WAL checkpointed. SHA-256 `5bef05fb4c8bad9126bdc2bac0d201f790c425d92afb26a9d85e0b1caee1bdcd`, 126,648,320 bytes, 32,032 parts, 573 flagged offers, `pragma integrity_check` ok. `board:Arduino Mega 2560` 21 offers / 5 shops; `chip:1N4007:THT` 33 and `:SMD` 19; largest plain ESP32 group 13 offers. Previous file kept locally at `data/backup/parts.pre-showcase-2026-12-18.db` (not committed). Checked on the running API (:8000) after the swap; `.xls` import returns 10 lines.

---

# Showcase grouping: ESP32 and 1N4007 searches — Implementation Plan

- **Branch**: `fix/esp32-1n4007-grouping` (from `feat/excel-bom-import` at `6b4d4e9`)
- **Intent Record**: `docs/intent/2026-12-18-showcase-grouping.md`
- **Spec Reference**: `docs/MATCHING.md`, section "Showcase grouping: ESP32 and axial diodes (2026-12-18)"
- **Status**: VERIFIED (verifier run 13 PASS); not merged
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-18
- **Authorization Evidence**: chat of 2026-12-18: "Yes, fix grouping"

## 1. Scope

`partscan/matching/canon.py` only (ESP32 board models, axial diode package) plus tests and docs. No UI, price, authenticity, schema or API change; no shop contact; gold labels untouched.

## 2. Steps

- [x] Inspect the `ESP32` and `1N4007` groups on the owner's snapshot.
- [x] Rules and fixture tests (`tests/test_matching_grouping.py`, 206 tests in the file).
- [x] Rebuild to a scratch copy, evaluate, run `scripts/audit_grouping.py`; numbers in `docs/MATCHING.md`.
- [x] Independent verifier run; verdict below.
- [ ] Owner decision: rebuild and commit a new `data/parts.db` (Git LFS) once the code is merged.

## 3. Verification Gate (Verifier Agent)

Run 12, commit `d2ecdeb`, verifier agent: **FAIL**. `206 passed` in the matching file, full suite `848 passed`; evaluation as expected. Findings (PRODUCT_FAILURE): F1 `1N4148W` / `1N5819W` (surface-mount, W suffix) filed as through-hole (4 real offers); F2 SOT-23, SMT, 0603/0805/1206, LL-34 not read as SMD; F3 a helper board for an ESP32 module fell into `module:ESP32-WROOM-32 MODULE`. Low: negated display, `M7`/`SMA` look-alikes, LOLIN D32 Pro and PICO V3 joining neighbouring models.

Run 13, commit `03d5c69`, verifier agent: **PASS**. `python -X utf8 -m pytest tests/test_matching_grouping.py -q` gave `217 passed`; the full suite with a rebuilt snapshot copy as `data/parts.db` gave `859 passed, 1 warning` (the repository's `data/parts.db` is a Git LFS pointer and was restored; `git status` clean). Key-movement audit over all 51,115 offers, parent `6b4d4e9` vs HEAD: 338 offers moved in 121 groups, all ESP32 boards or `1N` diodes, 0 wrong moves; the F1 offers are back in their old keys and no helper board sits in a module group. Evaluation: dev 7 wrong, 0.972 / 0.959; heldout 1 wrong, 0.992 / 0.989; Torob titles 10 wrong, 0.971 / 0.920; `data/eval` diff empty. Audit: copy dearer 5, pack sizes 225, outlier 1, mixed package 4. Failure taxonomy: none. Residual low items: a piece count such as "1206 تایی" reads as the 1206 size, and `Minimelf` (one word) is not matched by `MELF`; no real offer is affected.
---

# BOM upload: full style test, xls and ods, detection fixes — Implementation Plan

- **Branch**: `feat/bom-xls-ods` (from `feat/excel-bom-import` at `6b4d4e9`)
- **Intent Record**: `docs/intent/2026-12-18-excel-bom-import.md` (existing; delta in section 16 of the spec)
- **Spec Reference**: `docs/specs/2026-12-18-excel-bom-import-spec.md`, section 16
- **Status**: VERIFIED (run 18 PASS WITH CONDITIONS: F-10 and a Linux RLIMIT_AS check are follow-ups); not merged
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-18
- **Authorization Evidence**: chat of 2026-12-18: "make sure you test the BOM excel file uploading that we made in full make sure it works for different kind of style of excel files and it correctly detects the BOM this is a very important feature"

## 1. Scope

`partscan/bom/spreadsheet/` (reader, detect, lines), `web/src/components/bom-upload.tsx` (accepted types, help text), `web/src/lib/labels.ts` (one warning text), tests and fixtures. No price, matching or optimizer change.

## 2. Steps

- [x] Run the existing corpus (205 files, 8 random seeds) and the API tests: green before any change.
- [x] 18 hand-written styles (Persian invoice with merged title and totals, Persian-digit and text quantities, Altium, one column of part numbers, header on row 7, cover sheet, DNP, values only, caps headers, Windows-1256 CSV, UTF-8 BOM CSV, TSV, blank columns, remarks in the part cell, 40 columns, merged group column, hidden row, thousands separators): 14 of 18 read as expected; 4 defects found.
- [x] Fix the 4 detection defects and accept `.xls` and `.ods`; 18 of 18 now read as expected.
- [x] Browser run at 1280x800 (Playwright, built web app on :3001, new backend on :8000): Persian invoice `.xlsx` uploaded, columns detected, 6 lines, 1 subtotal row skipped, plan computed (2 shops, total with shipping); `.xls` (10 lines) and the single-column file (6 lines, quantity assumed 1 with the notice) uploaded. Screenshots in `artifacts/qa/2026-12-18/` (not committed).
- [x] `npx tsc --noEmit` and `npm run lint` clean; full `pytest` 838 passed.
- [x] Independent verifier runs 14 to 18; verdicts below.

## 3. Verification Gate (Verifier Agent)

Run 14, commit `ec95a0a`, verifier agent: **FAIL**. Tests and web gates green (`838 passed`; `tsc` and lint clean); 1,863 corpus file-runs showed 0 unintended changes. Findings: F-1 (medium) a 2 KB `.ods` with a data row repeated a million times, or an `.xlsx` with one cell at BG1048576, made calamine allocate gigabytes (process abort, or an API 500); F-2 (high) the new weak aliases `name`, `نام`, `component` became the part column and hid a Value or Description column, so `Resistor 10k`, `Resistor 4.7k` merged into one generic line; F-3 (low-medium) a group label with digits (`Section2`, `Group1`) became a part line; F-4 no tests for these layouts.

Fix commit follows: the weak name aliases now map to the description role (never outrank a value, part or description header); lone-cell part rows count only in a sheet that is one column throughout; a size guard reads the claimed sheet size (`xlsx` dimension, `ods` repeated rows) before calamine and refuses it with `import_too_many_rows`; calamine's cell-limit error maps to the same code; 8 new tests. `846 passed`.

Run 15, commit `0306ce7`, verifier agent: **PASS WITH CONDITIONS**. F-2 and F-3 fixed with no regression against the parent, 1,863-run audit shows only intended differences, `846 passed`, `tsc` and lint clean. Residual F-1b (medium): the size guard trusted a `<dimension>` tag and one attribute spelling, so a crafted `.xlsx` or `.ods` (single-quoted or spaced attribute, more than 4,000 bytes between tag and text, 210 rows each repeated 4,999 times, a missing or forged dimension) still reached calamine and could abort the process.

Fix commit follows: the guard now measures what the cells really span from the XML text (largest `<row r>` times largest `<c r>` column per sheet, must stay under 10 million; for `.ods`, data-bearing rows counted with their repeats, at most 20,000), tolerant of quotes, spaces and padding; 5 more tests (`851 passed`).

Run 16, commit `fedad9a`, verifier agent: **PASS WITH CONDITIONS**. `851 passed`; `tsc` and lint clean; audit differences only the intended ones. Finding F-1c (medium-high): seven crafted files (E1 to E7: rows without `r`, cells without `r`, namespace-prefixed XML, a worksheet outside `xl/worksheets/`, three sheets each just under the limit, empty repeated ods rows before a data row, a `>` inside an attribute) still made calamine abort the API process; the verifier judged this a blocker for an endpoint exposed to untrusted users and recommended running the import in a child process.

Fix commit follows: each import runs in a worker process (`worker.py`, 3 workers, `RLIMIT_AS` 1 GiB where available); a dead worker gives `import_too_many_rows` and a fresh pool. Measured on this PC: the E6 ods file killed the worker ("memory allocation of 1484783616 bytes failed"), the API answered 400 `import_too_many_rows` in 1.1 s and the next normal upload returned 200; live uvicorn on :8000 answers `.xlsx` in 0.2 s and `.xls` in 0.02 s. 3 new API tests (`854 passed`).

Run 17, commit `cff8a7d`, verifier agent: **FAIL until F-7 is fixed**. `854 passed`; E1 to E7 and all older bypasses give 400 `import_too_many_rows` in 0.05 to 1.2 s with the API alive and the next upload 200 (job-object 1 GiB limit harness); no zombie growth after 50 uploads; cold pool within the 5 s deadline. Findings: F-7 (medium-high) `submit` on a just-broken pool raised `BrokenProcessPool` and ended as a codeless HTTP 500 (hit 10 of 64 requests in a 3 hostile + 5 normal burst); F-8 (low-medium) neighbours of a dead worker got `import_too_many_rows`; F-9 (medium) a pool that cannot start answered `import_too_many_rows` for every file.

Fix commit follows: `submit` on a broken pool replaces the pool once; a worker death re-runs the file once on a fresh pool (a second death means the file is the cause: `import_too_many_rows`); if then a tiny known-good file cannot be read either, the answer is 503 `import_unavailable` with its Persian message. 4 new API tests (`857 passed`).

Run 18, commit `5ed11a4`, verifier agent: **PASS WITH CONDITIONS**. `857 passed`; `tsc` and lint clean. Burst of 3 hostile + 5 normal uploads, 8 rounds: 24 of 24 hostile 400 `import_too_many_rows`; 39 of 40 normal 200, 1 collateral `import_too_many_rows`; no codeless 500 (was 10 of 64); no 504; worst latency 1.2 s. A hostile file alone: 400 in 0.6 to 1.6 s. Workers that cannot start: 503 `import_unavailable` in under 1 s, `/api/health` 200, automatic recovery. `IMPORT_SLOTS` never leaked or double-released (range 0 to 3, back to 3). No blocker. Follow-ups: F-10 (low-medium) the slot is released when the first future fails, so a retry runs without a slot and up to 9 parses were in flight in a flood of 20 hostile uploads (each pool still has 3 workers); fix by carrying the slot to the retry future. A real Linux `RLIMIT_AS` run in Docker was not done (Windows has no per-worker limit; the verifier used a job object).


---

# Grouping fix (Mega 2560 and the audit's defect kinds) — Implementation Plan

- **Branch**: `claude/grouping-fix-oh2nk6` (from `feat/excel-bom-import` at `4488830`, which holds the audit)
- **Intent Record**: `docs/intent/2026-12-18-grouping-fix.md`
- **Spec Reference**: `docs/MATCHING.md`, section "Grouping rules added 2026-12-18"; evidence in `docs/reports/2026-12-18-grouping-audit.md`
- **Status**: IMPLEMENTED, awaiting the owner's review; not merged
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-18
- **Authorization Evidence**: chat of 2026-12-18: "continue from where i hit my usage limit on them in the claude desktop"

## 1. Scope

Rules only (`canon.py`, `normalize.py`), the outlier-flag basis (`search/index.py`), and a titles-only score in `evaluate.py`. No UI, price or authenticity change; no shop contact.

## 2. Steps

- [x] Locate the board, chip and passive key rules (`canon.py`: `_BOARD_MODELS`, the chip fallback in `identify`, `passive_identity`).
- [x] Mega 2560 variants and Persian board names; unrecognized boards never take a chip key; kits and board displays are accessories.
- [x] TO-3 package and K suffix; TO-252 own key; capacitor dielectric, kV and SMD size; EMI filters out; spec tokens never part numbers.
- [x] Outlier flag basis falls back to all priced offers when fewer than 4 are in stock.
- [x] `tests/test_matching_grouping.py` (105 tests); evaluation before and after recorded in `docs/MATCHING.md`.
- [x] Rebuild the snapshot to temporary copies (before: code at `4488830`; after: this branch) from the owner's `data/parts.db` (Git LFS, commit `0bc38e5`), re-run `scripts/audit_grouping.py` (now takes `--db` and `--out`), evaluate with `--db`; numbers in `docs/MATCHING.md`. The repository's `data/parts.db` is unchanged.
- [x] CH340 question: owner decided 2026-12-18 ("Keep one group"). The USB bridge stays an attribute (`attrs["usb_chip"]`); the bridge split in `board_identity` and the 24 relabelled gold rows in `data/eval` were reverted. Recorded in `docs/MATCHING.md`.
- [x] Real-snapshot defects fixed: non-Arduino "nano" boards, Uno Q and bundles, adapters and cases, ESP32 boards in NodeMCU / Wemos groups, Wemos D1 R2 / Mini Pro, NodeMCU with OLED, Pico look-alikes, LilyPad modules, ProMega 128; genuine boards no longer flagged too high.

## 3. Verification Gate (Verifier Agent)

Run 1, commit `fdb5ebf`, verifier agent: **FAIL**.
- Passed: `.venv/bin/python -m pytest -q --continue-on-collection-errors` `653 passed, 12 skipped, 1 error` (parent `4488830`: `592 passed, 12 skipped, 1 error`; the error is `tests/test_bom_import_api.py` without `data/parts.db`, INFRA_FAILURE on both). Evaluation: no metric worse (dev wrong merges 17 to 15). 61 of 1,951 eval titles changed key: about 52 better, 7 neutral, 1 slightly worse (a thermal switch labelled TO-3 by "قابلمه"). Levels 2 to 5 not applicable (no `web/` change).
- Findings (PRODUCT_FAILURE, adversarial titles): F1 capacitor ratings written `50VDC` / `400VAC` dropped; F2 Persian "مگا" inside مگاهرتز / مگابایت read as Mega; F3 chip titles that name a board ("آی سی CH340G مناسب برد آردوینو نانو") left their chip group; F4 "ماژول کیت شارژر" became a kit; F5 "15V" read as Pro Mini 5V. S5 gap: no separate spec or `REVIEW.md` entry (`docs/MATCHING.md` section serves as the spec).
- Fixes in `297871e`: VDC/VAC accepted; `_MEGA_FA` guard; a title opening with a chip or passive word is never a board; a title opening with "ماژول" is never a kit; left boundary on the Pro Mini voltage. 12 regression tests. After the fixes: `665 passed, 12 skipped, 1 error`; evaluation unchanged from run 1 (dev 15 wrong, 0.940 / 0.926).
Run 2, commit `cf471f3`, verifier agent: **FAIL (narrow)**. `665 passed, 12 skipped, 1 error` (INFRA, as above); evaluation identical to run 1; F1 to F5 confirmed fixed; 0 eval keys moved between runs 1 and 2. Findings: V2-1 PRODUCT_FAILURE, a title that opens with a chip word but names a dev board outright ("میکروکنترلر ESP32 برد توسعه 30 پین") became a chip; V2-2 low, a VAC rating shared a key with the same V rating; V2-3 low and pre-existing, Persian "پرو" not read in Mega Pro titles.
- Fixes: the chip-lead guard yields to `_STRONG_BOARD` wording unless the title says the part fits a board (`مناسب`, `برای`, `for`); `VAC` kept in capacitor keys; "مگا پرو" / "مگاپرو" read as Mega Pro Mini. 6 regression tests. `671 passed, 12 skipped, 1 error`; evaluation unchanged; 0 eval keys moved.
Run 3, commit `0737907`, verifier agent: **FAIL**. `671 passed, 12 skipped, 1 error` (INFRA); evaluation identical; 0 keys moved across the 1,951 eval titles and 1,424 Torob baseline titles; V2 fixes confirmed. Findings: F1 the strong-board override pulled chip and passive titles that name a board in Latin script or with جهت / مخصوص / قابل استفاده into board groups ("آی سی CH340G Arduino Nano", "مقاومت 220 اهم Arduino Uno"); F2 passives naming "برد توسعه" became title-keyed boards.
- Fixes: passive-lead titles are never boards; the override for chip-lead titles fires only when the title gives no part number of its own beyond a board family (ESP32, ESP8266, RP2040, STM32); fit words widened (جهت, مخصوص, ویژه, استفاده, بوت لودر, bootloader). 14 regression tests. `685 passed, 12 skipped, 1 error`; evaluation unchanged; 0 eval keys moved.
Run 4, commit `22f2d4d`, verifier agent: **FAIL (narrow)**. `685 passed, 12 skipped, 1 error` (INFRA); evaluation identical; 0 keys moved since run 3; against the parent, 64 of 1,869 eval and Torob-baseline titles changed key, 60 with gold: the parent matched gold on none of them, this branch on 13, no regressions. Run-3 titles confirmed fixed. Finding F1 (medium): a chip-word title that sells a board and names its USB bridge ("میکروکنترلر آردوینو نانو Arduino Nano CH340") became chip:CH340 (0 such titles in the corpus). Low: fit words like جهت in board marketing text ("... جهت پروژه های IoT"); a full MCU number before the board wording ("میکروکنترلر STM32F103 برد توسعه Blue Pill") stays a chip.
- Fixes: position rule. A chip-word title is a board when its board wording comes before its first own part number (board families ESP32, ESP8266, RP2040, STM32 do not count) and no fit word comes before the board wording. 6 regression tests. `691 passed, 12 skipped, 1 error`; evaluation unchanged; 0 eval keys moved. The two low items stay open: they are titles where the part number comes first, which the rule reads as the part.
Run 5, commit `54c4bfa`, verifier agent: **FAIL (narrow)**. `691 passed, 12 skipped, 1 error` (INFRA); evaluation identical; run-4 finding confirmed fixed. Findings: F1 chip titles that name a Raspberry Pi board ("میکروکنترلر RP2040 رزبری پای") became boards; F2 chip titles sold with a bootloader after the word Arduino ("میکروکنترلر آردوینو ATMEGA328P-PU با بوت لودر") became boards. Low, accepted: "مقاومت 220 اهم Arduino Uno" keeps a stray "board" word in its resistor key (same on the parent).
- Fixes: the chip-lead override now needs explicit dev-board wording (`_STRONG_BOARD`, with Persian model names), not any board word; a bootloader anywhere in the title keeps the chip. 6 regression tests. `697 passed, 12 skipped, 1 error`; evaluation unchanged (dev 15 wrong, 0.940 / 0.926; heldout 2, 0.984 / 0.976); 0 of 1,951 eval keys moved since run 5.
Run 6, merge commit `d7c55e0` (after updating from `feat/excel-bom-import`, which brought in web/ files only), verifier agent: **FAIL (narrow)**. `697 passed, 12 skipped, 1 error` (INFRA); evaluation against the parent: dev 17 to 15 wrong, 0.932 / 0.922 to 0.940 / 0.926, heldout and Torob unchanged; 61 of 1,951 eval keys changed, none away from gold; run-5 findings and the five Mega titles confirmed. Findings (adversarial, no such title in the corpus): F1 "میکروکنترلر ESP32-S3 DevKitC-1 N16R8" became chip:DEVKITC-1 (board wording and part number start at the same place); F2 chip-word titles naming NodeMCU, Wemos or Raspberry Pi Pico became chips. Low, accepted: "میکروکنترلر ESP32-WROOM-32 برد توسعه 30 پین" stays a chip (part number first, as at run 4).
- Fixes: the board wording may start at the first part number; NodeMCU, Wemos and Raspberry Pi Pico (Latin and Persian) count as explicit board wording; RP2040 counts as a part number of its own, so "آی سی RP2040 رزبری پای پیکو" stays a chip; Persian names for the NodeMCU, Wemos and Pico models. 7 regression tests. `704 passed, 12 skipped, 1 error`; evaluation unchanged; 0 of 1,951 eval keys moved since run 5.
Run 7, commit `991798b`, verifier agent: **FAIL (narrow)**. `704 passed, 12 skipped, 1 error` (INFRA); evaluation unchanged; 0 keys moved over 2,010 eval title runs; the پیکو (picofarad) guard holds; fit-word and bootloader chip titles stay chips. Findings: F1 (medium) treating RP2040 as a part number turned RP2040 dev-board titles ("میکروکنترلر RP2040 برد توسعه", "میکروکنترلر RP2040 Dev Board") into chip:RP2040; F2 (low) "Raspberry Pi Pico H" merged with the plain Pico. Gap, not a regression: Persian-only NodeMCU naming after a chip word still reads as a chip.
- Fixes: RP2040 is a board family again; only the Latin "Raspberry Pi Pico" counts as explicit board wording, so "آی سی RP2040 رزبری پای پیکو" stays a chip through the board-family rule; Pico H and Pico WH are models of their own. 2 more regression tests. `706 passed, 12 skipped, 1 error`; evaluation unchanged (dev 15 wrong, 0.940 / 0.926; heldout 2, 0.984 / 0.976); 0 of 1,951 eval keys moved since run 5.
Run 8, commit `9d9896e`, verifier agent: **FAIL (narrow)**. `706 passed, 12 skipped, 1 error` (INFRA); evaluation unchanged; 0 keys moved over the eval titles; run-7 findings confirmed fixed. Finding R1 (medium): Persian Pico 2 and Pico H titles ("برد رزبری پای پیکو 2", "برد رزبری پای پیکو 2W", "برد رزبری پای پیکو اچ") merged into the plain Pico; Latin "Pico 2" already did so on the parent.
- Fixes: Pico 2 and Pico 2 W (Latin, Persian, or RP2350) are models of their own; Persian اچ / دبلیو اچ read as Pico H / WH. 6 regression tests. `712 passed, 12 skipped, 1 error`; evaluation unchanged (dev 15 wrong, 0.940 / 0.926; heldout 2, 0.984 / 0.976); 0 of 1,951 eval keys moved since run 5. This last change only adds board model names and was checked by the test suite, the evaluation and the key diff, not by a ninth verifier run.
- Real snapshot work (after the owner uploaded `data/parts.db`): see the checklist above. `800 passed, 1 warning` (the snapshot is present, so `tests/test_bom_import_api.py` now runs). Run 9, commit `687886e`, verifier agent: **PASS**. `800 passed`; a rebuilt copy reproduces every number in `docs/MATCHING.md` (audit 0/4/0/1/3/224; dev 12 wrong, 0.954 / 0.936; heldout 1 wrong, 0.992 / 0.976; before side 14/11/26/10/6/227 and 699 flagged); all 24 relabelled gold rows name CH340 or FT232 and nothing else changed; against the old gold, dev wrong merges are still 12 versus 15; 0 genuine offers flagged too high; `data/parts.db` unchanged. Low findings: Persian-only titles with a version hint ("برد نانو V3 با تراشه CH340G", "برد یونو R3 DIP") and "LilyPad Arduino 328 Main Board" became singletons (fixed after the run: the Arduino gate accepts Persian model names with V3/R3, and "LilyPad Arduino" is read; 3 tests); a CP2102 Nano gets its own part (now stated in the doc); one Wemos title with only "ESP8266 ... CH340" lands in the mixed `module:ESP8266 MODULE` bucket (open). Pre-existing and open: "Arduino Nano RP2040 Connect" reads as a Nano; a few chip-word board titles that name CH340 stay `chip:CH340`.

Run 10, commit `d9c58eb` (CH340 revert after the owner chose one group), verifier agent: **PASS**. `python -m pytest tests/test_matching_grouping.py -q` gave `163 passed`; the full suite with a rebuilt snapshot copy as `data/parts.db` gave `805 passed, 1 warning` (the repository's `data/parts.db` is a Git LFS pointer and was restored afterwards; `git status` clean). `git diff 687886e^ HEAD -- data/eval` is empty (gold labels fully restored). Identity check of nine titles: both Mega 2560 R3 and CH340 titles share `board:Arduino Mega 2560`, Uno and Nano CH340 keep the plain Uno and Nano keys with `usb_chip` as an attribute, WiFi, ADK, Pro Mini and MWC have their own keys, the LCD is an accessory. Evaluation on a rebuilt copy: dev 12 wrong, 0.953 / 0.936; heldout 1 wrong, 0.992 / 0.976; Torob titles 10 wrong, 0.971 / 0.920. Failure taxonomy: none. Not covered: web gates (no `web/` change), accuracy of the documentation prose, S5 links.

Release check of `f72de8b` (cloud session, 2026-12-18): rebuilt from the owner's LFS snapshot (`c20a5d7a…`) to a temporary copy; everything in run 10 reproduced: Mega 2560 34 / 6 -> 21 / 5 offers / shops, from original 3,400,000, copy 4,418,280, unknown 1,980,000; audit kinds 1 to 6 = 0 / 4 / 0 / 1 / 5 / 224; dev 12 wrong, 0.953 / 0.936; heldout 1 wrong, 0.992 / 0.976; Torob titles 10 wrong; `805 passed, 1 warning`.

Run 11, commit `1143c03` (Nano RP2040 Connect is its own board; "و / با / دارای مبدل CH340" on a dev board is its USB bridge, not a converter module), verifier agent: **PASS**. `166 passed` (grouping), `808 passed, 1 warning` (full suite, rebuilt copy as `data/parts.db`, pointer restored, tree clean); `git diff f72de8b..1143c03 -- data/eval` empty; tests only added; on the snapshot exactly one offer moved (roboeq WEMOS ESP8266 + CH340 title, out of `module:ESP8266 MODULE` into its own title key, no price); Mega 2560 unchanged; evaluation re-run identical (dev 12, 0.953 / 0.936; heldout 1, 0.992 / 0.976; Torob 10). Finding F1 (low): "Nano RP2040 Connect 133MHz" would hit the Nano ESP32/33 rule first. Fixed in `d285fa4` by checking RP2040 Connect first, plus a test: `167 passed`, `809 passed, 1 warning`; 0 offers moved against `1143c03`, audit and evaluation report identical. This rule-order change was checked by tests, the key diff and the evaluation, not by a twelfth verifier run. Info, pre-existing: a module title "ماژول ESP32 ... با مبدل CH340G" is keyed `module:CH340G MODULE`; the committed `data/eval/report.json` is older than the current code and was left unchanged.

Snapshot release, 2026-12-18 (owner chose to push from the PC): `data/parts.db` rebuilt from the same crawl (51,115 offers) with the merged matcher `1537be7` (`partscan.matching.build`, then `partscan.search.index`, WAL checkpointed). SHA-256 `8485f796b8f17ba314a0921775f12a8f9a977b727e7494105f35ba8567d0e969`, 126,537,728 bytes, 32,002 parts, 582 flagged offers; `pragma integrity_check` ok. `board:Arduino Mega 2560`: 21 offers, 5 shops, from_original 3,400,000, from_copy 4,418,280, from_unknown 1,980,000, 0 flagged. `python -m pytest -q` with this file: `809 passed, 1 warning`. Committed on its own through Git LFS on `chore/data-snapshot-grouping`. The owner's local `data/parts.db` and the compose volume were not replaced.

## 4. Review and Merge Readiness

Owner instruction 2026-12-18: merge into `feat/excel-bom-import` (the repository has no `main`; that branch is the default and the one the owner's PC pulls). The CH340 question is closed: the owner chose one group (2026-12-18); the first version's bridge split was reverted. Known low item: "قابلمه" is read as TO-3 for any part, so a thermal switch gets a TO-3 label (its group is unchanged).

---

# Excel and CSV BOM import — Implementation Plan

- **Branch**: `feat/excel-bom-import`
- **Intent Record**: `docs/intent/2026-12-18-excel-bom-import.md`
- **Spec Reference**: `docs/specs/2026-12-18-excel-bom-import-spec.md`
- **Status**: IN_PROGRESS, Phase 1 (design validated; Phase 0 recommendations approved 2026-12-18)
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-18
- **Authorization Evidence**: chat of 2026-12-18: "Take recommended" on the spec's open questions, "Yes, start Phase 0", and "Approve, start Phase 1" after the Phase 0 report (calamine as the single reader, own defusedxml scanner, guard first, openpyxl dropped from the product plan).

## 1. Business Intent and Scope

Let a workshop upload a parts-list spreadsheet (`.xlsx`, `.xlsm`, `.xls`, `.ods`, `.csv`, `.tsv`, `.txt`) and get the cheapest complete order, with automatic sheet, header and column detection, a review step, and a "no silent wrong line" guarantee measured on a fixture corpus. Not in scope: OCR, prices from the file, saving BOMs, writing Excel, any shop contact.

## 2. Reuse and Boundaries

Reuses the optimizer, the plan view, `parse_bom` rules, `clean_text`, `AppSelect`, `FieldLabel`, `LatinText`. Extends: `POST /api/bom/import`, structured `lines` on `POST /api/bom`, the shared API error helper with `code`, `partscan/bom/spreadsheet/`, the upload UI, the fixture corpus. New dependencies (versions checked at implementation): `openpyxl`, `python-calamine`, `defusedxml`, `python-multipart`. Laws touched: L1, L2, L4, L6, L7, L8, L9, L10, L12, S3, S5.

## 3. Implementation Steps

- [x] Owner validated the spec and chose the recommended option for Q1 to Q10 (2026-12-18).
- [x] Fixture corpus generator and corpus (done 2026-12-18 on the owner's request): `tests/bomgen`, `tests/fixtures/bom` (205 files, 207 manifest entries, English and Persian), `tests/test_bom_fixtures.py` (329 checks; full suite 384 passed). Dev dependencies added for it: `openpyxl`, `python-calamine`, `xlwt`, `odfpy`, `msoffcrypto-tool`. No importer code yet.
- [x] Phase 0 prototype done 2026-12-18: `docs/reports/2026-12-18-excel-import-phase0.md` (calamine as the one reader, own defusedxml scanner for xlsx extras, guard first; openpyxl dropped from the product plan). Recommendations await the owner's approval (spec section 15).
- [x] Phase 1 implemented (scope per owner decision Q2: xlsx, xlsm and CSV/TSV/TXT; xls and ods answer `import_unsupported_type` until phase 2): shared error helper and BOM `code`s (`c162147`, `bc5ac62`); reader and pipeline; import endpoint; upload UI steps 1 to 3 and the downloadable templates (`ec475d2`); verifier fixes (`54847ad`). Spec deltas decided while building: a file with no identifying column returns its columns plus the warning `no_identifying_column` (not an error); one order holds at most 100 lines (optimizer cost, Phase 0 report) while a preview holds at most 300, and a file over 300 lines answers `import_too_many_lines`; the boards multiplier is applied in the importer and the UI.
- [ ] Phase 2: `.xls`, `.ods`, boards multiplier, saved mappings, combine sheets.
- [x] Extend `scripts/ui-ux-audit.mjs` with the upload journeys (real file selection through the browser protocol, phone and desktop; 142 checks).
- [ ] Independent verifier run on the final commit; `REVIEW.md` entry; merge only on the owner's instruction.

## 4. Verification Gate (Verifier Agent)

Run 1, commit `ec475d2`, verifier agent: **FAIL (INCOMPLETE)**.
- Passed: `.venv/Scripts/python -m pytest -q` `634 passed`; `npm run lint` and `npx tsc --noEmit` exit 0; `node scripts/ui-ux-audit.mjs` exit 0, `Checks: 142 Passed: 133 Warnings: 9 Failed: 0`; an independent Playwright pass of the upload journey at 390x844 and 1440x900 (screenshots in `artifacts/qa/verifier5/`); invariants L1, L2, L4 to L10 checked.
- Not run: `npm run build` (INFRA/TOOLING: the standalone server held `.next`; BUILD_ID newer than every source file was the substitute check).
- Findings: F1 PRODUCT_FAILURE (an ascending quantity column under a clear `qty` header was read as a row counter), F2 PRODUCT_FAILURE (a 600-character section label or part text became a line the API refuses with 422), F3 PRODUCT_FAILURE (a file over 300 lines was told the 5,000-row limit), F5 PRODUCT_FAILURE (a timed-out parse kept running while its slot was freed), F6 PRODUCT_FAILURE (`requirements-api.txt` pinned `python-multipart` below `pyproject.toml`), F4 spec gap (skipped-row details show counts, not row numbers; header-row dropdown range; no sticky phone action).
- Fixes in `54847ad`: header of strength 1.0 outweighs content that looks like a counter; `note` capped at 500 and `maxLength=500` on the part input; new code `import_too_many_lines` with its Persian message; the import slot is released when the parse really ends; pin raised to `>=0.36`; header-row dropdown 30 rows. Regression tests added (4). After the fixes: `pytest -q` `638 passed`; lint and tsc exit 0; `npm run build` exit 0; audit `Checks: 142 Passed: 133 Warnings: 9 Failed: 0`.
- Open (low, accepted for Phase 2): F4 items.
- Run 2 (re-verification of `54847ad`): pending.

## 5. Review and Merge Readiness

pending (waits for verifier run 2 and the owner)

---

# Price spread chart (پراکندگی قیمت هر عدد) redesign — Implementation Plan

- **Branch**: `feat/price-spread-chart` (not yet created)
- **Intent Record**: `docs/intent/2026-12-18-price-spread-chart.md`
- **Spec Reference**: `docs/specs/2026-12-18-price-spread-chart-spec.md`
- **Status**: DEPLOYED (`e2bf071477`, 2026-12-19) and VERIFIED by verifier run on `e2bf071` (PASS with findings F1 to F8); fixes for F1, F2, F5, F6 follow in the next commit (see section 4)
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-19
- **Authorization Evidence**: chat of 2026-12-19: "Build it", answering "Build the approved lane-based price chart now?" after the assistant recommended option B (hand-built, no Recharts) for the 1 GB server. The spec's Q1 had chosen Recharts through shadcn with option B as the fallback; the owner's "Build it" followed that stated deviation.

## 1. Business Intent and Scope

Replace the hand-drawn strip with a per-class lane dot plot (shadcn chart on Recharts): every in-stock offer visible, original, copy and unknown never blended, flagged offers outside the trusted range, cheapest trusted offer labeled per lane, tooltips and keyboard access, a link from each dot to its offers-table row. Not in scope: price over time, forecasts, API or data changes.

## 2. Reuse and Boundaries

Reuses the part endpoint and `Offer` type, the offers table, the authenticity tokens, `format.ts`. Extends: `components/ui/chart.tsx` (shadcn, with `web/components.json`), `lib/spread-layout.ts` (pure functions), `formatTickToman`, row anchors and highlight in the offers table. New dependency: `recharts` (version checked at implementation); `vitest` (dev) pending the owner's decision. Laws touched: L2, L4, L9, L10, L12, S5.

## 3. Implementation Steps

- [x] Owner validated the spec and chose the recommended option for Q1 to Q5 (2026-12-18).
- [x] Option B chosen instead of a Recharts prototype (hand-built, no new runtime dependency; `/part/[key]` is 9.85 kB, 177 kB first load in `next build`).
- [x] `web/src/lib/spread-layout.ts` (`buildSpread`, `niceTicks`, `dodgeRows`, `fraction`, `median`) and `formatTickToman`; `vitest@3` added as a dev dependency (vitest 5 needs `@types/node` 22+); 17 unit tests pass (`npx vitest run`). The log-axis rule uses the span of all drawn dots, flagged included, not only trusted ones, so a placeholder price far away cannot crush the trusted dots.
- [x] `web/src/components/price-spread.tsx`: lanes per class plus flagged lane, trusted range bar, median tick, ring on the cheapest, per-lane summary text, crawl-date caption, one tab stop with arrow keys (right arrow = cheaper, in RTL), Home/End, Escape, 24px hit targets, a readout panel instead of a floating tooltip. Simplifications against the spec: lane labels sit above each lane on every width; the cheapest is named in the lane's summary line instead of a label beside the dot; no floating tooltip (the readout is the touch-friendly equivalent).
- [ ] Offers-table linking (anchors, highlight, filter sync). NOT DONE; a follow-up change.
- [ ] Palette validation with the dataviz script; record the result. NOT DONE (the dots reuse the existing authenticity mark tokens).
- [x] `scripts/ui-ux-audit.mjs` has four chart checks in phase 2 (syntax checked with `node --check`; the full audit has NOT been run).
- [ ] Independent verifier run; `REVIEW.md` entry; merge only on the owner's instruction.

## 4. Verification Gate (Verifier Agent)

Verifier agent, commit `e2bf071`, 2026-12-19: **PASS**, no blocking failure. `npx tsc --noEmit` 0, `npx eslint src` 0, `npx vitest run` 17 passed, `npm run build` 0, `node --check scripts/ui-ux-audit.mjs` 0; scripted Chrome run at 1280x800 and 390x844, 0 console errors; mark contrast on white 3.53 to 3.74 (flag 6.23). Findings: F1 refurbished blended into the unknown lane (PRODUCT_FAILURE); F2 overlapping hit areas on phones, and the global 44px button rule shifted dots about 10px (PRODUCT_FAILURE); F3 class marks differ by hue only (accepted: lane, label and icon carry the class); F4 more than 4 rows or identical prices overlap exactly (accepted); F5 a hard-coded colour; F6 all-flagged part drew a chart, equal-price lane named one shop, duplicate ticks on a tiny range; F7 one layout shift after mount (accepted); F8 plan text stale. Taxonomy: 2 PRODUCT_FAILURE, 1 INFRA_FAILURE (browser MCP servers timed out, worked around with a CDP script), 1 TOOLING_ARTIFACT. Fixes after the run (next commit): refurbished gets its own lane; dots are selected by nearest point and centred exactly; token for the ring; all-flagged returns no chart; equal-price wording; tick dedupe; 20 unit tests pass. Full `scripts/ui-ux-audit.mjs` on a local production build of the fixed tree (headless Chrome, 3 viewports, 2026-12-19): 147 checks, 138 passed, 9 warnings, 0 failed; the 3 failures of the first run were an audit check that still expected `.xls` to be refused (now accepted; the check uses F-11), an Escape check that read the idle text after focusing a dot, and the home page's clipped part description (fixed with a `title`). The 9 warnings are Latin digits in shop titles (owner decision), Latin digits in the upload page's sample text (not addressed here), and one dead shop image (502 from `/api/img`). The independent verifier has not re-run on the fixes. Earlier local evidence, not a verdict: `npx tsc --noEmit` ok, `npx eslint src` clean, `npx vitest run` 17 passed, `npm run build` ok; browser check of `/part/board:Arduino Uno` at 1280 and 390 wide (28 dots in four lanes, arrow keys move focus, readout updates, no overflow inside the chart, no hydration error on a fresh load). Known unrelated finding: a fixed-position hidden text input from the offers sort select sits at left -29px and gives the page 29px of horizontal scroll at 390 wide.

## 5. Review and Merge Readiness

pending

---

# ParsPardaz-family UI redesign and AI-SDLC adoption — Implementation Plan

- **Branch**: `feat/parspardaz-ui-redesign`
- **Intent Record**: `docs/intent/2026-12-18-parspardaz-ui-redesign.md`
- **Spec Reference**: `docs/specs/2026-12-18-parspardaz-ui-redesign-spec.md`
- **Status**: VERIFIED at `4a523e4`; later commits are not independently verified (see section 4)
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-18
- **Authorization Evidence**: the user's chat messages of 2026-12-18: the request to redesign Lahim in the style of the ParsPardaz monitoring and CRM platforms with Yekan Bakh; the decision to adopt the ParsPardaz AI-SDLC playbook without safety hooks; the request that dropdowns come from those platforms; the request to check every button, dropdown and component with a browser audit.
- **Process note**: the artifact chain was not followed in order. Implementation began before the intent, spec and plan existed, and the owner did not approve this plan before coding. The intent and spec were written in parallel with the work, and the three added npm packages were recorded in them only after the first verifier run flagged them. The owner requested the dropdowns (the reason for the packages) but did not approve the plan itself. The owner can accept or reject the result on review; this is a process deviation, not a hidden one.

## 1. Business Intent and Scope

Restyle the whole Lahim web app to the ParsPardaz product-family design and adopt the AI-SDLC governance (laws L1–L12, rules S1–S5, artifact chain, independent verifier). Pages in scope: header and shell, home, search results, part page, BOM and my list, shops, how it works, error, 404 and loading. Not in scope: API, data, crawl, matching, search ranking, the BOM optimizer, new product features. Dependencies added on the owner's request: `@base-ui/react`, `clsx`, `tailwind-merge` (the platform dropdown).

## 2. Reuse and Boundaries

Reuses every API endpoint, all helpers in `web/src/lib/`, and the existing components, restyled. Extends the design tokens in `web/src/app/globals.css`, the Yekan Bakh font weights in `web/public/fonts/`, `web/src/lib/format.ts` (`formatPercent`, `formatTimes`, `formatDecimal`), and adds `AppSelect`, `CategoryMenu`, `FieldLabel`, `LatinText` and `scripts/ui-ux-audit.mjs`. Laws touched: L1, L2, L3, L4, L10, L12 (and S3, S5). The 2026-12-17 user decisions (four phone rows, product photos, expanded scope) are retained. The container width changed to `max-w-[1360px]` and the design foundation was replaced; both follow the owner's request for the platform look, but neither was put to the owner as a separate approval.

## 3. Implementation Steps

- [x] Governance adopted: `AGENTS.md`, `CLAUDE.md`, `.claude/rules/*`, `.claude/agents/verifier.md`, `.claude/skills/generate-intent`, `.claude/skills/verify-lahim`, `docs/intent/TEMPLATE.md`, `docs/specs/TEMPLATE.md`, `REVIEW.md`, this file. No safety hook, by the owner's decision.
- [x] Intent record and spec written.
- [x] Feature branch `feat/parspardaz-ui-redesign` created.
- [x] Tokens, shell and header in the family style.
- [x] Search results: row, filters, chips, sort; four full rows at 390x844.
- [x] Part page: BackLink, price fields per class, offers table, flagged handling, crawl date.
- [x] Home, BOM and my list, shops, how it works.
- [x] Error, 404 and loading states.
- [x] Platform dropdown (`AppSelect`) for both sort controls.
- [x] Scripted browser audit `scripts/ui-ux-audit.mjs` (99 checks).
- [x] Self-checks by the implementer: pytest, lint, typecheck, build (not a verdict; the verifier decides).
- [x] Independent verifier run (three rounds, section 4).
- [ ] `REVIEW.md` review log entry by the owner.
- [ ] Merge only on the owner's instruction (nothing is pushed or merged).

## 4. Verification Gate (Verifier Agent)

Three independent runs, each by a fresh read-only verifier agent:

| Run | Tested commit | Verdict | Findings |
|---|---|---|---|
| 1 | `ff9510c` | FAIL | tap targets under 44px on phones; green used for "free shipping"; three dependencies not declared in intent/spec; monospace `kbd`; local number formatting; hard-coded hex values |
| 2 | `4217445` | FAIL | residual tap targets (quantity stepper, a few links, BOM example buttons); two local `Intl` formatters; a duplicate class |
| 3 | `4a523e4` | PASS | none blocking; F1 flaky script waits, F2 over-cap BOM shows a connection error (L1 gap), F3 two weak assertions in the audit script, F4 no plan entry (this section) |

Evidence of the PASS run (`4a523e4`):

- **Tested Commit SHA**: `4a523e4a2f79e633fc48f9c26774e2f7bd85ee42`
- **Verifier Session ID**: the verifier exposes no separate session id; it ran as a fresh read-only agent
- **Timestamp (UTC)**: 2026-12-18, afternoon (the verifier did not record a clock time)
- **Commands**: `.venv/Scripts/python -m pytest -q` exit 0, `55 passed, 1 warning in 7.31s`; `npm run lint` exit 0; `npx tsc --noEmit` exit 0; `npm run build` exit 0, 9 routes; `node scripts/ui-ux-audit.mjs` three runs: `Checks: 99 Passed: 90 Warnings: 7 Failed: 2` (two timing flakes on a cold first run), then `Passed: 92 Failed: 0` twice.
- **Independent measurements**: no horizontal overflow on 14 route/viewport pairs (scrollWidth 380 at 390, 1430 at 1440); 0 real targets under 44px at 390 on 7 routes; four fully visible result rows on `/search?q=LM2596` at 390x844 (row 4 ends at 809 of 844) and on `/search?category=mcu`; category menu opens (16 links), Escape closes it and returns focus to the trigger; sort dropdown has 3 options and works by mouse and keyboard; BOM form has `aria-required`, a decorative red `*`, a screen-reader "الزامی", `noValidate`, and a disabled submit when empty; 0 elements with a first font family other than YekanBakh on 14 pairs; green used only for "original" (9 uses); hex only in `themeColor` and the logo SVG.
- **Failure Taxonomy**: 1 PRODUCT_FAILURE (F2, pre-existing L1 gap), 1 TEST_FAILURE (weak assertions in the script), 0 HARNESS_FAILURE, 0 INFRA_FAILURE (one dead shop image returns 502, a known degraded path), 1 TOOLING_ARTIFACT (flaky waits).
- **Final Verdict**: PASS for `4a523e4`.
- **Not covered by the verdict**: tablet width measured independently (the script's tablet pass only); contrast re-computed independently; outside-click close of the category menu; python code (unchanged).

Changes made after the PASS, not independently verified:

- `bom-tool.tsx`: a client-side check that shows a Persian message naming the 100-row and 20,000-character caps before any request (closes F2 for the pasted BOM; the API still returns English text without a `code`, so the L1 gap remains for other errors).
- `scripts/ui-ux-audit.mjs`: the over-cap and flagged-price checks now require the specific message and a page that has flagged rows (F3); waits raised from 4 s to 7 s and a warm-up pass added (F1). After these edits the script passed three consecutive runs against a freshly restarted server: `Checks: 99 Passed: 92 Warnings: 7 Failed: 0`.
- This plan entry (F4).

These were verified by a fourth independent run on `cb97bad`: verdict **PASS**. Evidence: `.venv/Scripts/python -m pytest -q` exit 0, `55 passed`; `npm run lint`, `npx tsc --noEmit`, `npm run build` exit 0; `node scripts/ui-ux-audit.mjs` twice, exit 0, `Checks: 98 Passed: 92 Warnings: 6 Failed: 0` and `Checks: 99 Passed: 92 Warnings: 7 Failed: 0`; the BOM cap behaviour measured at 390x844 and 1440x900 (101 non-empty lines and 20,007 characters: 0 requests and a Persian `role=alert` naming ۱۰۰ ردیف and ۲۰۰۰۰ نویسه; exactly 100 lines and exactly 20,000 characters: 1 request each; blank lines interleaved: allowed; Persian digits: allowed; alert clears after a fix); the API still rejects 101 lines (400) and 20,001 characters (422); `/search?q=LM2596` shows four fully visible rows (row 4 bottom 809 of 844) with no target under 44px and no overflow. Open low finding F1: the client counts every non-empty line while the API skips `#` comment lines and a CSV header, so a list of 100 rows plus a comment or header is blocked in the browser although the API accepts it; it is to be fixed by sharing the line rules with the server in the Excel import change (`docs/specs/2026-12-18-excel-bom-import-spec.md`, pipeline stage 7). Known audit false-green risks recorded by the verifier: the over-cap check does not assert the 20,000-character path or the zero-request outcome, the warm-up swallows errors, and the Latin-digit and dead-image checks are warnings only.

## 5. Review and Merge Readiness

- **Evaluated Commit SHA**: pending (owner review)
- **Evaluated By**: pending
- **Review Date**: pending
- **Checklist**: `REVIEW.md`
- **Owner decision (2026-12-18)**: Latin digits inside shop-supplied titles stay as the shop wrote them ("Keep Latin digits"); the audit still lists them as a warning, which is expected.
- **Open items for the owner**: the L1, L2, L9 and L11 known gaps listed in `.claude/rules/core-invariants.md`; the audit's known blind spots (error boundary, contrast over images, focus rings beyond the first ten tab stops).
