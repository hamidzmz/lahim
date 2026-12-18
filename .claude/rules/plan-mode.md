---
description: Plan mode and verifier protocol; the Intent, Spec, plan.md, Verifier, REVIEW.md chain (S5)
paths:
  - "**/*"
---

# Plan Mode and Verifier Agent Protocol — Permanent Engineering Law (S5)

## Core Principle

> **"Planning without committed artifacts is ephemeral. Every non-trivial implementation has an explicit, committed `plan.md`, and its verification is executed independently by the Verifier Agent rather than self-certified by the implementing model."**

A change is non-trivial when it touches more than one file in a way that changes behavior, changes a user-visible page, endpoint, schema, parser or matching rule, or touches any of L1–L12. Typo fixes, comment edits and pure formatting are trivial and need no chain.

## The chain

```text
Accepted Intent (docs/intent/)  ->  Approved Spec (docs/specs/)  ->  plan.md  ->  Independent Verifier  ->  REVIEW.md
```

Every link is a file in the repository. Each has an owner and a status. The chain is per change, not per project.

## Lifecycle

1. **Intent and discovery**
   - Scaffold or reference the intent record in `docs/intent/` with `/generate-intent` (template: `docs/intent/TEMPLATE.md`). File name: `YYYY-MM-DD-<slug>.md`.
   - Find reusable mechanisms with graft or graphify before reading files.
   - Write or update the spec in `docs/specs/YYYY-MM-DD-<slug>-spec.md` from `docs/specs/TEMPLATE.md`.
   - Update `plan.md` at the repository root so it links the intent and the spec.

2. **Plan approval**
   - Check every step against L1–L12 and S1–S5, and against the non-goals in the intent.
   - The Product Owner approves the plan in chat. Record `Authorized-By`, `Authorization-Date` and the authorization evidence (the quoted chat message or its date) in `plan.md`. Do not invent evidence; if there is none, say so and ask.
   - Stop for approval before changing a locked law, the design foundation or the data-honesty rules.

3. **Implementation**
   - Work on a feature branch, never on `main` or `master`.
   - One task at a time. Tick the checklist in `plan.md` as work lands.
   - Shortest working diff, root-cause fixes, no unrequested abstractions. Match the surrounding code's idioms and comment density.

4. **Independent verification**
   - Dispatch the `verifier` agent (`.claude/agents/verifier.md`). It runs the hierarchy in `.claude/rules/agent-independent-verification.md`.
   - The implementing agent must not declare PASS from its own confidence or prose.
   - Record the tested commit SHA, the exact commands, the counts, the failure taxonomy and the verdict in the "Verification Gate" section of the plan entry.
   - A FAIL is fixed, committed and re-verified; the re-run is recorded next to the failed one.

5. **Review**
   - Walk `REVIEW.md` against the final commit. Check the boxes that apply, and write "not applicable" with a reason for the ones that do not.
   - Merge only on the owner's instruction.

## `plan.md` conventions

- `plan.md` holds one entry per change. Newest first. A finished entry is left in place with its status updated (`VERIFIED`, `MERGED`, `SUPERSEDED`).
- Status values: `DRAFT`, `IN_PROGRESS`, `VERIFIED`, `MERGED`, `ABANDONED`.
- Never write a verdict, commit SHA or test count into a plan entry before the verifier has produced it.
- Leave unfinished sections visibly marked "pending".

## Lazy Senior Dev principle

Shortest diff that fixes the root cause. No speculative abstractions, no feature flags for hypothetical needs, no renaming for taste, no new dependency unless it is justified in the spec.
