# Intent: ParsPardaz-family UI redesign and AI-SDLC adoption

- **Date**: 2026-12-18
- **Author**: Claude Code (on behalf of the Product Owner)
- **Branch**: `feat/parspardaz-ui-redesign` (to be created; work currently sits uncommitted on `master`)
- **Status**: Approved
- **Authorized-By**: Product Owner (the user)
- **Authorization Evidence**: the user's chat messages of 2026-12-18 (request to redesign in the family style, and the decision to adopt the ParsPardaz AI-SDLC governance).

---

## 1. Intent

- **Capability**: A technician, student or workshop can use Lahim in an interface that looks and behaves like the Product Owner's other platforms (the internet and bandwidth monitoring platform and the CRM), with the same shell, the same Persian typography (Yekan Bakh), the same status badges and the same detail-route navigation, while keeping Lahim's own domain meaning (part numbers, original versus copy prices, flagged prices). In the same change, the project adopts the ParsPardaz AI-SDLC governance (laws, artifact chain, independent verifier) so that this and later changes are specified, verified and reviewed the same way.
- **Users**: Repair technician on a phone at the bench (primary); student or hobbyist; workshop buying a BOM.
- **Current problem or motivation**: In the chat of 2026-12-18 the Product Owner said, in substance, that the Lahim interface was too simple and that it should follow their monitoring and CRM platforms, using Yekan Bakh. This is a paraphrase of those messages, not a quotation. The earlier direction (slate bar, black part-number blocks, label rows) is replaced by the family style.
- **Expected outcome**: Every page of the web app uses the family tokens and shell, passes the phone density contract (four full result rows at 390x844), keeps all honesty rules (original and copy separate, flagged never cheapest, existing crawl dates preserved), and has recorded evidence from tests, a build and browser screenshots, reviewed by an independent verifier.

---

## 2. Applicable Laws (L1–L12, S1–S5)

- [x] **L1 (Validation and error codes)**: error, empty and 404 states show Persian text and no raw error text or status code; the existing API error-code gap is not widened and is recorded as a known gap.
- [x] **L2 (Evidence integrity and honest data)**: the redesign must not blend original, copy and unknown prices, must keep flagged prices out of "cheapest", must preserve the crawl dates already shown, and must not render matching confidence. A stale marker and a crawl date on the BOM plan are pre-existing gaps, not part of this change. Green is reserved for "original".
- [x] **L3 (URL state)**: search, filters, sort and page remain in URL parameters (`web/src/lib/search-url.ts`); filter chips restyled, not re-implemented.
- [x] **L4 (Iran-primary UX)**: fa-IR RTL, Persian digits and toman only through `web/src/lib/format.ts`, Latin part numbers isolated, Yekan Bakh the only typeface.
- [ ] **L5, L6, L7, L8, L9, L11**: not touched. No API, data, crawl or query change.
- [x] **L10 (Accessibility and feedback)**: contrast (7:1 body, 4.5:1 secondary), 44px targets, visible labels with red `*`, BackLink on detail routes, loading, empty and error states, reduced motion, no navigation spinners.
- [x] **L12 (Deterministic verification)**: evidence from pytest, lint, typecheck, production build and browser screenshots at 390x844 and desktop, plus an independent verifier run.
- [x] **S3, S5**: the chain Intent, Spec, `plan.md`, Verifier, `REVIEW.md` is followed; no test is skipped or weakened.
- [ ] **S1, S2, S4**: no interaction with shops, no secrets, no deployment in this change.

---

## 3. Reused Mechanisms

- **Python**: unchanged (no API or data change).
- **API**: unchanged; the web app continues to call the existing endpoints.
- **Web components and helpers**: `BackLink`, `PartNumber`, `PriceField`, `OffersTable`, `PartRow`, `PartCard`, `FacetPanel`, `SearchBox`, `SearchControls`, `ListBadge`, `AddToList`, `QuantityCalculator`, `BomTool`, `ListTool`; helpers in `web/src/lib/` (`format.ts`, `labels.ts`, `search-url.ts`, `api.ts`, `my-list.ts`, `quote.ts`).
- **Tests and fixtures**: the existing pytest suite is the regression guard for the unchanged Python side.

---

## 4. Architecture Plan: REUSE vs EXTEND

- **REUSE**: every API endpoint and response shape; all formatting and label helpers; the route structure of `web/src/app/`.
- **EXTEND**: the design tokens in `web/src/app/globals.css` (family palette, status colors, radii), the shell and header, the status-badge style, the Yekan Bakh weights shipped in `web/public/fonts/`. These are visual contracts, recorded in `.claude/rules/design-system.md`.
- **Dependencies**: three packages added at the Product Owner's explicit request (chat, 2026-12-18: "make sure the dropdowns are also from those two platform ... the dropdowns that we used there were good"): `@base-ui/react` (the dropdown primitive the platforms use), `clsx` and `tailwind-merge` (its `cn` helper). Versions match the monitoring platform. No other package.

---

## 5. Blast Radius and Boundaries

- **Shops (S1, L5)**: no interaction. Images keep flowing through `/api/img`.
- **Data (L2, L6)**: no change to `data/parts.db`, prices or grouping.
- **Locked items touched**: the design foundation is being replaced with the ParsPardaz-family foundation by the Product Owner's decision; recorded in `.claude/rules/design-system.md`. The 2026-12-17 amendments (four phone rows, product photos, expanded scope) are retained.
- **Non-goals**: API changes, data or matching changes, new endpoints, new product features, an English interface, replacing the Python tests.
- **Background processing (L7)**: not applicable.

---

## 6. Deterministic Verification and Evidence Plan

- [ ] **Python tests**: `.venv/Scripts/python -m pytest` (baseline before the change: 55 passed)
- [ ] **Web lint**: `npm run lint` in `web/`
- [ ] **Web typecheck**: `npx tsc --noEmit` in `web/`
- [ ] **Production build**: `npm run build` in `web/`
- [ ] **Browser acceptance**: `/`, `/search` (part number, Persian query, empty result), `/part/<key>` (original and copy; flagged), `/bom`, `/list`, `/shops`, `/how`, an unknown route and the error boundary, at 390x844 and 1280x800; screenshots under `artifacts/qa/`; four full rows on the phone results page; BackLink on the part page.
- [ ] **Failure taxonomy**: any failure is classified and recorded in `plan.md`.
- [ ] **Independent verification**: the `verifier` agent runs against the final commit and its report is recorded in `plan.md`.
