# Lahim (لحیم) — Claude Code Instructions

@AGENTS.md

## Claude Code Specific Guidance

- **Tool retrieval priority**: Always use graft (`graft_find_code`, `graft_find_all`, `graft_file_api`, `graft_trace_calls`, `graft_repo_map`) and graphify (MCP `graphify`, CLI `graphify query|explain|path`) before native `Grep`, `Glob`, or reading whole files with `Read`. If a graph is missing, build it (`graft build`, `graphify update .`) instead of falling back.
- **Rules architecture**:
  - Scoped rules live in `.claude/rules/`.
  - The living invariants (L1–L12) and SDLC governance (S1–S5) are summarized in `.claude/rules/core-invariants.md` (always active).
  - Background and offline processing law: `.claude/rules/background-processing-law.md`.
  - Plan mode and the artifact chain: `.claude/rules/plan-mode.md`.
  - Deterministic verification: `.claude/rules/agent-independent-verification.md`.
  - Error codes and Persian messages: `.claude/rules/persian-user-errors.md`.
  - Persian digits, toman and dates: `.claude/rules/iran-display-digits.md`.
  - Form fields and required markers: `.claude/rules/field-requirement-policy.md`.
  - Browser testing: `.claude/rules/browser-testing.md`.
  - Locked design foundation: `.claude/rules/design-system.md`.
  - Honest data and the read-only stance toward shops: `.claude/rules/data-honesty-and-shop-boundaries.md`.
- **Agents and skills**:
  - `.claude/agents/verifier.md` is the read-only independent verifier. Dispatch it for verification instead of self-certifying.
  - `/generate-intent` scaffolds an intent record in `docs/intent/`.
  - `/verify-lahim` is the manual verification workflow (pytest, lint, typecheck, build, browser screenshots).
- **Chain of artifacts**: non-trivial work starts with an intent record, then a spec, then `plan.md`. Templates are in `docs/intent/TEMPLATE.md` and `docs/specs/TEMPLATE.md`; the review checklist is `REVIEW.md`.
- **Language of files**: write documentation and code comments in plain, professional English. User-visible interface text is Persian.
- **Concurrent sessions**: another session may be editing `web/src/`. Check `git status` before touching files you did not create, and do not revert changes you did not make.

## Claude Code Efficiency

- Prefer graft and graphify for repository discovery and symbol analysis.
- Batch independent searches, reads and tool calls in a single turn when practical instead of sequential round trips.
- Avoid re-reading files already present in the current context.
- Do not spawn subagents unless parallel investigation provides a material, verified benefit. The verifier is the exception: independent verification is mandatory for non-trivial changes.
- Prefer one targeted retrieval followed by a small number of authoritative file reads.
- Keep terminal output concise; filter logs and test output to actionable lines.
