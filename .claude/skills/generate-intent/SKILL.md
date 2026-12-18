---
name: generate-intent
description: >
  Scaffolds and validates a formal Intent Record in docs/intent/ that follows the six steps of the
  Mandatory Agent Reasoning Order and the Lahim invariants L1-L12 and S1-S5.
license: Apache-2.0
metadata:
  author: Lahim
  version: "1.0.0"
  scope: [root, docs, architecture]
allowed-tools: Read, Edit, Write, Glob, Grep, Bash
---

# Intent Generation Skill: Lahim

Use this skill when planning any non-trivial feature, fix, refactor or redesign. Do not start writing code before an intent record exists. The intent record is the first link of the chain Intent, Spec, `plan.md`, Verifier, `REVIEW.md` (`.claude/rules/plan-mode.md`).

## Workflow

1. **Extract the intent.**
   - What capability is requested? For which user: a repair technician at the bench on a phone, a student or hobbyist, or a workshop buying a parts list? Use `PRODUCT.md` for the user definitions.
   - Record the user's request in your own words and name the date of the chat that carries it. Do not put invented text in quotation marks.
   - Note the current problem and the expected outcome in observable terms (what the person can now do or see).

2. **Evaluate the applicable laws.** Walk every one of L1–L12 and S1–S5 and mark only those materially touched, with how each is satisfied:
   - **L1** Backend validation and stable error `code`; Persian catalog in the UI.
   - **L2** Honest data: snapshot prices, crawl date, stale marker, labeled assumptions, no flagged "cheapest", original/copy/unknown separate, no confidence shown.
   - **L3** Filter, sort and page state in URL parameters; query budgets.
   - **L4** fa-IR, RTL, Persian digits and toman through `web/src/lib/format.ts`, Latin part numbers isolated, Yekan Bakh only.
   - **L5** Read-only toward shops: polite GET only.
   - **L6** The crawl writes the database offline; the API reads it read-only.
   - **L7** Offline processing and bounded requests.
   - **L8** Query discipline: indexed, capped.
   - **L9** Security: image allowlist, SSRF, input caps, spreadsheet escaping, headers, no secrets.
   - **L10** Accessibility: contrast, 44px targets, labels and `*`, BackLink, states, reduced motion.
   - **L11** Observability: health, crawl freshness, structured logs.
   - **L12** Deterministic verification evidence.
   - **S1–S5**: no mutation of third parties, protected paths, test integrity, deploy discipline, the artifact chain.

3. **Discover reusable mechanisms.**
   - Use graft (`graft_find_code`, `graft_file_api`, `graft_trace_calls`) and graphify (`graphify query`) before reading files.
   - List existing components (`web/src/components/`), helpers (`web/src/lib/`), API functions (`partscan/api/`, `partscan/search/`, `partscan/bom/`) and tests (`tests/`) that already cover part of the task.
   - Classify each planned change as **REUSE** (default) or **EXTEND** (new field, endpoint, helper, token or dependency, justified in one sentence each).

4. **Check the boundaries.**
   - Does anything act on a shop or a third party? It must not (S1, L5).
   - Does any request path become slower or unbounded? It must not (L7, L8). If work would exceed a few seconds, it becomes an offline job.
   - Does it touch a locked law, the design foundation or the data-honesty rules? Then the plan must stop for the Product Owner's approval.

5. **Write the record.**
   - Create `docs/intent/YYYY-MM-DD-<slug>.md` from `docs/intent/TEMPLATE.md`, using today's date.
   - Fill every section with concrete, verified details. Delete no section; write "not applicable" with a reason where a law does not apply.
   - Put the exact verification commands in section 6 (pytest, lint, typecheck, build, browser acceptance).
   - Set `Status: Draft`. Only the Product Owner's chat approval moves it to `Approved`; record that in the authorization fields, never assume it.

6. **Hand off.** Tell the user the path of the record and which laws and non-goals need their decision. Do not start implementation until the plan is approved.
