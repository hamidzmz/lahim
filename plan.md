# Plan Log

One entry per change, newest first. See `.claude/rules/plan-mode.md` for the lifecycle and `REVIEW.md` for the review checklist.

---

# ParsPardaz-family UI redesign and AI-SDLC adoption — Implementation Plan

- **Branch**: `feat/parspardaz-ui-redesign` (to be created before the first commit; work is currently uncommitted on `master`)
- **Intent Record**: `docs/intent/2026-12-18-parspardaz-ui-redesign.md`
- **Spec Reference**: `docs/specs/2026-12-18-parspardaz-ui-redesign-spec.md`
- **Status**: IN_PROGRESS
- **Authorized-By**: the Product Owner (the user)
- **Authorization-Date**: 2026-12-18
- **Authorization Evidence**: the user's chat messages of 2026-12-18 (the request to redesign Lahim in the style of the ParsPardaz monitoring and CRM platforms with Yekan Bakh, and the decision to adopt the ParsPardaz AI-SDLC governance).

## 1. Business Intent and Scope

Restyle the whole Lahim web app to the ParsPardaz product-family design and adopt the AI-SDLC governance (laws L1–L12, rules S1–S5, artifact chain, independent verifier). Pages in scope: header and shell, home, search results, part page, BOM and my list, shops, how it works, error, 404 and loading. Not in scope: API, data, crawl, matching, search ranking, the BOM optimizer, new features, new dependencies.

## 2. Reuse and Boundaries

Reuses every API endpoint, all helpers in `web/src/lib/`, and the existing components, restyled. Extends the design tokens in `web/src/app/globals.css` and the Yekan Bakh font weights in `web/public/fonts/`. Laws touched: L1, L2, L3, L4, L10, L12 (and S3, S5). The 2026-12-17 user decisions (four phone rows, product photos, expanded scope) are retained. Stop-for-approval items: none outstanding.

## 3. Implementation Steps

- [x] Governance adopted: `AGENTS.md`, `CLAUDE.md`, `.claude/rules/*`, `.claude/agents/verifier.md`, `.claude/skills/generate-intent`, `.claude/skills/verify-lahim`, `docs/intent/TEMPLATE.md`, `docs/specs/TEMPLATE.md`, `REVIEW.md`, this file.
- [x] Intent record and spec written (this change).
- [ ] Feature branch `feat/parspardaz-ui-redesign` created from the current tree.
- [ ] Tokens, shell and header in the family style (`globals.css`, `site-header.tsx`, `site-footer.tsx`).
- [ ] Search results: row, filters, chips, sort; four full rows at 390x844.
- [ ] Part page: BackLink, price fields per class, offers table, flagged handling, crawl date.
- [ ] Home, BOM and my list, shops, how it works.
- [ ] Error, 404 and loading states.
- [ ] Self-checks by the implementer: pytest, lint, typecheck, build (not a verdict; the verifier decides).
- [ ] Independent verifier run on the final commit.
- [ ] `REVIEW.md` review log entry.
- [ ] Merge only on the owner's instruction.

## 4. Verification Gate (Verifier Agent)

- **Tested Commit SHA**: pending
- **Verifier Session ID**: pending
- **Timestamp (UTC)**: pending
- **Failure Taxonomy**: pending
- **Final Verdict**: pending
- **What the verdict covers**: pending
- **Not covered by the verdict**: pending

## 5. Review and Merge Readiness

- **Evaluated Commit SHA**: pending
- **Evaluated By**: pending
- **Review Date**: pending
- **Checklist**: `REVIEW.md`
