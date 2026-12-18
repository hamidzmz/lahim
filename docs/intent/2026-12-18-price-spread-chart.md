# Intent: Price spread chart (پراکندگی قیمت هر عدد) redesign

- **Date**: 2026-12-18
- **Author**: Claude (agent), for the Product Owner
- **Branch**: `feat/price-spread-chart` (to be created from `feat/parspardaz-ui-redesign` once that is merged or approved)
- **Status**: Design validated by the owner on 2026-12-18 (recommended options); not implemented
- **Authorized-By**: pending
- **Authorization Evidence**: pending. The owner asked on 2026-12-18 for a researched plan and spec first, to validate before implementation.

---

## 1. Intent

- **Capability**: On a part page, a person sees at a glance where every in-stock offer sits on the per-piece price scale, separately for original, copy and unknown, which offer is the cheapest trusted one in each class, how wide the spread is, and which prices are suspicious. Hovering, focusing or tapping a dot names the shop and the price, and links to that shop's row in the offers table. This serves the product's second question, "is the cheapest price trustworthy?".
- **Users**: a repair technician on a phone at the bench (first), a student or hobbyist, a workshop comparing shops for a quantity.
- **Current problem or motivation**: on 2026-12-18 the owner asked for the best chart for the "پراکندگی قیمت هر عدد" panel, based on best practices and popular websites, built with shadcn if possible. The existing panel is a hand-drawn strip with these weaknesses (read from `web/src/components/price-spread.tsx`):
  - dots at near-equal prices overlap and hide each other;
  - each dot is 12px with only a native `title` tooltip, so it cannot be reached by keyboard or touch;
  - one median line is computed across original, copy and unknown together, which blends the classes and breaks law L2;
  - the sentence "most expensive trusted offer is N times the cheapest" also blends classes;
  - the axis shows only the lowest and highest price, with no ticks, and the logarithmic scale is not explained;
  - nothing connects a dot to its row in the offers table.
- **Expected outcome**: a chart that is honest (no class blending, flagged prices never inside the trusted range), readable at 390px, operable by mouse, touch and keyboard, linked to the offers table, built on the platform's chart stack (shadcn chart on Recharts) with a measured bundle cost, and verified with an extended browser audit.

---

## 2. Applicable Laws (L1–L12, S1–S5)

- [x] **L2 (Evidence integrity and honest data)**: lanes per authenticity class, no blended median or ratio, flagged offers outside the trusted range and never labeled cheapest, the crawl date shown with the chart, in-stock offers only (as today), no invented values.
- [x] **L4 (Iran-primary UX)**: axis ticks and tooltip figures through `web/src/lib/format.ts` (one new tick helper, EXTEND), Persian digits, Latin shop or seller names isolated left-to-right, axis direction mirrored for RTL, Yekan Bakh only.
- [x] **L9 (Security and input safety)**: tooltip text built from shop and seller strings rendered as React text, never as HTML.
- [x] **L10 (Accessibility and feedback)**: non-text contrast at least 3:1, keyboard-reachable points, a text and table equivalent, reduced motion, 44px targets for the controls around the chart, empty state when there are fewer than three points.
- [x] **L12 (Deterministic verification)**: new pure-function tests (needs a JavaScript test runner, an open decision), new browser audit checks, bundle-size measurement.
- [x] **S5 (Artifact chain)**: this intent, `docs/specs/2026-12-18-price-spread-chart-spec.md`, a `plan.md` entry, an independent verifier run, `REVIEW.md`.
- Not touched: L1, L3, L5, L6, L7, L8, L11, S1–S4 (no API, data, crawl or URL change).

---

## 3. Reused Mechanisms

- **Web**: `web/src/components/price-spread.tsx` (replaced), `web/src/components/offers-table.tsx` (row anchors and highlight), `web/src/lib/labels.ts` (`authBand`, `SHOP_NAMES`, `AUTH_NAMES`), `web/src/lib/format.ts`, the authenticity tokens in `web/src/app/globals.css`, the status-badge pattern, `AppSelect` pattern for any control.
- **API**: `GET /api/parts/{key}` already returns every offer with `unit_price_toman`, `price_flag`, `in_stock`, `authenticity`, `shop`, `seller`, `pack_qty`, `min_qty`, `fetched_at`. No API change.
- **Verification**: `scripts/ui-ux-audit.mjs` (extended), the `verifier` agent.

---

## 4. Architecture Plan: REUSE vs EXTEND

- **REUSE (unchanged contracts)**: the part endpoint and its `Offer` type, the offers table data, the authenticity tokens, the part page layout position (next to the quantity calculator).
- **EXTEND (new contracts)**:
  - `web/src/components/ui/chart.tsx` (the shadcn chart wrapper, added with the shadcn CLI after adding `web/components.json` with RTL on, as the platforms do);
  - a pure layout function `layoutSpread` (lane assignment, tick choice, collision dodge) so the geometry can be tested without a browser;
  - one tick formatter in `format.ts`;
  - anchors and a highlight state on offers-table rows.
- **Dependencies**: `recharts` (the library under shadcn chart; the monitoring platform uses 3.8.0). A JavaScript test runner (`vitest`, dev only) is proposed for the pure functions and is an open decision. Exact versions are verified against the registry and advisories at implementation time, not fixed here.

---

## 5. Blast Radius and Boundaries

- **Shops (S1, L5)**: none; the chart reads offers already on the page.
- **Data (L2, L6)**: no write, no change to prices, grouping or flags. The chart only displays them, per class.
- **Locked items touched**: none beyond adding the chart dependency; the design tokens are reused as they are.
- **Non-goals**: a price-over-time chart (the snapshot holds one crawl, so there is no history; see the spec's future section), forecasts or "good time to buy" advice, a histogram of all parts in a category, any change to how offers are grouped or flagged.
- **Background processing (L7)**: none; computed in the browser from at most a few hundred offers.

---

## 6. Deterministic Verification and Evidence Plan

- [ ] **Python tests**: `.venv/Scripts/python -m pytest` (unchanged; must stay green).
- [ ] **Pure-function tests**: `layoutSpread`, tick choice, per-lane median and range (runner pending owner decision).
- [ ] **Web lint, typecheck, production build**: exit 0, with the first-load JS of `/part/[key]` recorded before and after.
- [ ] **Browser acceptance**: `/part/<key>` for a part with all three classes and flagged offers, one with a single class, one with fewer than three points; 390x844, 768x1024 and 1440x900; screenshots under `artifacts/qa/`; new checks in `scripts/ui-ux-audit.mjs` (listed in the spec).
- [ ] **Bounds and budgets**: bundle budget and render time recorded as measured numbers.
- [ ] **Failure taxonomy**: classify every failure as `PRODUCT_FAILURE`, `TEST_FAILURE`, `HARNESS_FAILURE`, `INFRA_FAILURE` or `TOOLING_ARTIFACT`.
