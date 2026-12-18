---
description: Agent-independent deterministic verification policy (L12) — evidence over agent prose
paths:
  - "**/*"
---

# Agent-Independent Deterministic Verification Policy (L12)

This repository is developed with AI coding agents. **No AI agent gets to define success or declare "PASS" by prose alone.** The repository's tests, type checker, linter, production build and recorded browser evidence define success.

The workflow does not rely on a model checking itself:

```text
coding agent implementation
  -> pytest (parsers, matching, search, BOM, API)
  -> web quality gates (lint, typecheck, production build)
  -> browser acceptance (screenshots at 390x844 and desktop, fa-IR RTL)
  -> independent verifier agent (read-only)
  -> human review (REVIEW.md)
  -> commit / merge on the owner's instruction
```

## 1. Testing hierarchy (authoritative for all agents)

1. **Python unit and parser tests** in `tests/` (spider and parser tests against HTML/JSON fixtures in `tests/fixtures/`, matching and normalization, BOM parsing and optimization, search).
   - Command: `.venv/Scripts/python -m pytest` from the repository root (or `uv run pytest`). `pyproject.toml` sets `testpaths = ["tests"]`.
2. **API tests** with the FastAPI test client (`httpx` is a dev dependency): bounds, error `code`s, read-only behavior.
3. **Lint**: `npm run lint` in `web/`.
4. **Typecheck**: `npx tsc --noEmit` in `web/` (there is no `typecheck` script).
5. **Production build**: `npm run build` in `web/`.
6. **Browser acceptance**: screenshots and DOM checks of the changed routes at 390x844 and at desktop width, in fa-IR RTL. See `.claude/rules/browser-testing.md`.
7. **Manual or exploratory browsing**: for debugging and reproducing only; never the sole evidence for acceptance.

The repository has no CI pipeline yet. Until one exists, the verifier's recorded evidence plays that role.

## 2. Independent deterministic evidence

> **"Implementation claims must be supported by independent deterministic evidence rather than the implementing agent's prose alone."**

Evidence includes:
- pytest output with the exact command, the pass and fail counts, and the duration;
- `tsc`, `eslint` and `next build` exit codes and their output;
- screenshots saved with a file name that states the route, the viewport and the date;
- measured numbers for any budget (response time of a new query, number of rows on a phone viewport);
- `git diff --stat` and the commit SHA the evidence was produced on.

Never accept "tests passed, everything works" without inspecting the command output. Never accept a count that cannot be reproduced from the command line.

## 3. Failure taxonomy

Classify every failure:

- `PRODUCT_FAILURE`: a bug in Lahim's logic, data handling or UI.
- `TEST_FAILURE`: a broken assertion, outdated fixture or mock mismatch.
- `HARNESS_FAILURE`: runner, fixture-loading, dependency or environment problem in the test setup (for example a missing virtual environment).
- `INFRA_FAILURE`: Docker, network, disk or port problem; a missing `data/parts.db`; a shop being unreachable during a live check.
- `TOOLING_ARTIFACT`: a timeout, path-encoding or shell-parsing artifact that does not reflect a product issue.

## 4. Rules for verifiers and implementers

- The verifier is read-only: it does not edit source, tests, configuration or `plan.md` evidence it did not produce.
- A flaky result is re-run once and recorded as flaky with both outputs; it is not silently retried until green.
- A skipped or deselected test is a finding, not a pass.
- If a command cannot run, report that explicitly with its failure class instead of substituting a weaker check.
- Do not run a production build in a tree that another session is actively editing without telling the owner; a failing build there may reflect their half-finished work. Record the working-tree state (`git status --short`) with the evidence.
