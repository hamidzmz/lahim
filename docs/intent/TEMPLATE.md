# Intent: [Short Descriptive Title]

- **Date**: YYYY-MM-DD
- **Author**: [Author name or agent]
- **Branch**: `feat/[slug]`
- **Status**: Draft | Approved | Implemented
- **Authorized-By**: [Product Owner name, or "pending"]
- **Authorization Evidence**: [Date and wording of the chat message that approves this intent, or "pending"]

---

## 1. Intent

- **Capability**: [What can a person now do or see? Which of the product's jobs does it serve: find a part, see the real per-piece price by original/copy, click out to a shop, or turn a parts list into the cheapest order?]
- **Users**: [Repair technician on a phone at the bench | student or hobbyist | workshop buying a BOM]
- **Current problem or motivation**: [Why is this change needed? State the request in your own words and cite the date of the chat. Do not invent quotations.]
- **Expected outcome**: [An observable state: a page, a number, a behavior, a measured bound.]

---

## 2. Applicable Laws (L1–L12, S1–S5)

Mark only the laws the change materially touches, and say how each is satisfied. For the others write "not applicable" in the review, not here.

- [ ] **L1 (Validation and error codes)**: [stable `code`, Persian catalog entry, no raw text in the UI]
- [ ] **L2 (Evidence integrity and honest data)**: [snapshot prices, crawl date, stale marker, labeled assumptions, flagged never cheapest, original/copy/unknown separate, no confidence shown]
- [ ] **L3 (URL state)**: [URL parameters, filter chips, query budget]
- [ ] **L4 (Iran-primary UX)**: [fa-IR RTL, helpers from `web/src/lib/format.ts`, Latin part numbers isolated, Yekan Bakh only]
- [ ] **L5 (Read-only toward shops)**: [polite GET only; no login, cart, form or write]
- [ ] **L6 (Plane isolation)**: [offline writers; API read-only]
- [ ] **L7 (Offline and bounded work)**: [offline jobs; request bounds]
- [ ] **L8 (Query discipline)**: [indexed lookups; caps]
- [ ] **L9 (Security and input safety)**: [allowlist, input caps, escaping, headers, no secrets]
- [ ] **L10 (Accessibility and feedback)**: [contrast, 44px, labels and `*`, BackLink, states, reduced motion]
- [ ] **L11 (Observability)**: [health, crawl freshness, logs]
- [ ] **L12 (Deterministic verification)**: [evidence plan in section 6]
- [ ] **S1–S5**: [which of: no third-party mutation, protected paths, test integrity, deploy discipline, artifact chain]

---

## 3. Reused Mechanisms

List what already exists and will be reused. Find it with graft or graphify first.

- **Python**: [e.g. `SearchEngine` in `partscan/search/engine.py`, `BomOptimizer`, `parse_bom`]
- **API**: [endpoints and models reused]
- **Web components and helpers**: [e.g. `PartNumber`, `PriceField`, `BackLink`, `formatToman`, `searchHref`]
- **Tests and fixtures**: [e.g. `tests/fixtures/*`, `tests/test_bom.py`]

---

## 4. Architecture Plan: REUSE vs EXTEND

- **REUSE (unchanged contracts)**: [modules, endpoints, tokens consumed without modification]
- **EXTEND (new or modified contracts)**: [each new field, endpoint, helper, token or dependency, with a one-sentence justification]
- **Dependencies**: [None new | name, version, why, license]

---

## 5. Blast Radius and Boundaries

- **Shops (S1, L5)**: [Confirm no request to a shop other than polite crawling and the allowlisted image fetch.]
- **Data (L2, L6)**: [Confirm `data/parts.db` is not written outside offline jobs; no change to prices or grouping unless stated.]
- **Locked items touched**: [design foundation, data-honesty rules, error contract: "none" or list, with the approval needed]
- **Non-goals**: [what this change deliberately does not do]
- **Background processing (L7)**: [Any work beyond a few seconds becomes an offline job.]

---

## 6. Deterministic Verification and Evidence Plan

- [ ] **Python tests**: `.venv/Scripts/python -m pytest` (list the new or changed tests)
- [ ] **Web lint**: `npm run lint` (in `web/`)
- [ ] **Web typecheck**: `npx tsc --noEmit` (in `web/`)
- [ ] **Production build**: `npm run build` (in `web/`)
- [ ] **Browser acceptance**: [routes x viewports (390x844, 1280x800); screenshots under `artifacts/qa/`]
- [ ] **Bounds and budgets**: [measured numbers, e.g. response time of a new query]
- [ ] **Failure taxonomy**: [how PRODUCT_FAILURE, TEST_FAILURE, HARNESS_FAILURE, INFRA_FAILURE and TOOLING_ARTIFACT will be handled]
