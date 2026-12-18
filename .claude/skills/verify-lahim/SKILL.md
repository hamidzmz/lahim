---
name: verify-lahim
description: >
  Deterministic verification workflow for Lahim. Runs pytest, web lint, typecheck and production build,
  captures browser screenshots, and audits L1-L12 and S1-S5. Use before declaring any feature or fix done.
license: Apache-2.0
metadata:
  author: Lahim
  version: "1.0.0"
  scope: [root, verification]
disable-model-invocation: true
allowed-tools: Read, Glob, Grep, Bash
---

# Verification Workflow: Lahim

Run this procedure before declaring any feature or fix complete. Never declare PASS by prose. For a non-trivial change, dispatch the `verifier` agent (`.claude/agents/verifier.md`) instead of running this yourself, because the implementer must not certify their own work.

## Phase 1: State of the tree

1. `git rev-parse HEAD`, `git branch --show-current`, `git status --short`. Record them. Work must be on a feature branch, not `main` or `master`.
2. Note whether another session has uncommitted edits in `web/src/`; a build failure there may not be yours.

## Phase 2: Automated gates

Run from the repository root unless stated, and quote the summary line of each:

1. `.venv/Scripts/python -m pytest` (or `uv run pytest`). Expect exit 0.
2. In `web/`: `npm run lint`.
3. In `web/`: `npx tsc --noEmit`.
4. In `web/`: `npm run build`.

Classify any failure with the taxonomy (`PRODUCT_FAILURE`, `TEST_FAILURE`, `HARNESS_FAILURE`, `INFRA_FAILURE`, `TOOLING_ARTIFACT`).

## Phase 3: Browser acceptance

1. Start the stack: the API (`uv run uvicorn partscan.api.app:app --port 8000`) and the web app (`npm --prefix web run dev` or the production server), or `docker compose up -d --build` if checking the deployed shape. `data/parts.db` must exist; if it does not, that is an `INFRA_FAILURE`, not a pass.
2. Open the changed routes at 390x844 and 1280x800 (see `.claude/rules/browser-testing.md` for the route list).
3. Save screenshots to `artifacts/qa/` with route, viewport and date in the file name. Check the console and the network log.
4. Inspect each screenshot against `.claude/rules/design-system.md`: canvas and surfaces, green only for original, four full rows on the phone results page, one-row phone header, BackLink on detail routes, Persian digits, no English or raw codes, Latin part numbers isolated.

## Phase 4: Invariant spot-checks

Choose the laws the change touches and gather evidence for each:

- **Honesty (L2)**: a part with a flagged price never shows it as cheapest; original and copy are separate; existing crawl dates are still shown (the BOM plan date and a stale marker are known gaps); no score or confidence word appears.
- **Errors (L1)**: trigger an empty BOM, an over-limit BOM (more than 100 lines) and an unknown part key; confirm the UI shows Persian text and no English or status code. Note the known gap if the API still returns no `code`.
- **URL state (L3)**: change a filter, reload, and confirm the state and the filter chips persist; confirm page resets to 1 on filter change.
- **Bounds (L7, L8)**: confirm that `limit` above 100, `offset` above 5000 and a `q` longer than 200 characters are rejected by the API.
- **Read-only (L5, L6, S1)**: `grep` the diff for `POST`, `FormRequest`, `login`, `checkout` and for any write to SQLite on a request path.
- **Security (L9)**: image proxy still rejects a non-allowlisted host; no secrets in the diff.

## Phase 5: Report

Report exact commands, exit codes, counts, screenshot paths and per-law findings. List gaps separately from failures. Never claim a check passed without having run it. If anything could not be run, say so and give its failure class.


## Browser acceptance (scripted)

With the API on :8000 and the production build on :3001, run `node scripts/ui-ux-audit.mjs` from the repository root. Report the command, the exit code and the `Checks / Passed / Warnings / Failed` line, and attach `artifacts/qa/<date>/ui-ux-audit.json`. See `.claude/rules/browser-testing.md`.
