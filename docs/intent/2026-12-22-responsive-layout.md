# Intent: Responsive layout on every screen width

- **Date**: 2026-12-22
- **Author**: Claude (agent)
- **Branch**: `fix/responsive-layout`
- **Status**: Implemented (verification pending, see `plan.md`)
- **Authorized-By**: the Product Owner (the user)
- **Authorization Evidence**: chat of 2026-12-22: "this is not responsive at all it should be responsive at all views, desktop, mobile and tablets ... make the platform and product responsive in the production and on server please and update the github repo", and "make sure you check out every component and every corner of the product and frontend".

---

## 1. Intent

- **Capability**: every page of the platform reads and works on a small phone (320 px), a phone (390 px), a tablet (768 px), a laptop (1024 px) and a desktop (1440 px and wider), with no overlap, no clipped content and no sideways page scroll.
- **Users**: a repair technician on a phone or tablet at the bench, a student on a laptop, a workshop on a desktop.
- **Problem found** (measured on the live site with a 130 page-width sweep and screenshots at 390, 768, 1024 and 1920 px):
  1. Result rows (`part-row.tsx`) switched layout at the 640 px screen width, but the filter sidebar takes 18 rem from the list at 1024 px. On a tablet and a small laptop the stock label wrapped into three lines and overlapped the price tiles.
  2. The offers table on the part page (6 columns) kept its table layout from 640 px, so on a tablet its last column (the buy button) was cut off at the card edge.
  3. The shops table kept its table layout from 640 px and scrolled sideways on a tablet.
  4. A part whose name is a long Persian title (for example the ESP32 boards) made the whole page scroll sideways on a phone (580 px wide on a 390 px screen), because the part-number chip never shrank.
  5. On a 320 px screen the "popular" and "related" tiles overflowed by 13 px, and the footer was one very long column on phones and tablets.
- **Expected outcome**: the audit (`scripts/ui-ux-audit.mjs`) passes with 0 failures at 320, 390, 768, 1024 and 1440 px, including a new check that no two cells of a result row overlap.

## 2. Applicable Laws

- [x] **L4**: fa-IR RTL unchanged; no new text, no new digits.
- [x] **L10**: no horizontal page scroll at any width; 44 px targets kept; every clipped text now has a title (tooltip).
- [x] **L12**: evidence is the audit run, tsc, lint, vitest and the production build (see `plan.md`).
- [x] **S1 to S5**: no third-party writes; no protected paths touched; no test removed; deploy through `deploy/deploy.sh`; this record is the artifact chain.
- Design foundation (locked): no token, colour, radius, font, shell or phone-contract change. The phone result rows (four rows per screen at 390x844) are unchanged. The width at which layouts switch changed, and on phones two things changed on purpose: the footer is two columns (about 380 px shorter at 390 px) and the stock count in a related-part card wraps above the price at 320 px so the card no longer overflows. The result rows keep the old 640 px switch (`@[37.5rem]`, the list width at that screen width).

## 3. Reused Mechanisms

- Tailwind 4 container queries (`@container`, `@xl:`, `@3xl:`), already used in `price-field.tsx`.
- `scripts/ui-ux-audit.mjs` as the acceptance run.

## 4. Architecture Plan: REUSE vs EXTEND

- **REUSE**: all components, tokens, API and data.
- **EXTEND**: (a) result rows follow the width of their list through container queries instead of the screen width; (b) the offers table and the shops table switch to stacked cards below 1024 px; (c) `PartNumber` is capped at its container's width and ellipsized (with a title); (d) the footer is a 2 column grid on phones and 4 columns from 768 px; (e) the audit gains two viewports (320 and 1024 px), a long-names route and a row-overlap check.
- **Dependencies**: none new.

## 5. Blast Radius and Boundaries

Web only: `web/src/components/{part-row,part-number,part-card,offers-table,facet-panel,site-footer}.tsx`, `web/src/app/{page,shops/page,search/page}.tsx` and `scripts/ui-ux-audit.mjs`. No API, data, schema or backend change.

Non-goals: no new header menu on phones (a locked-shell change), no change to the 1360 px page width, no redesign.

## 6. Evidence Plan

Production build, `tsc`, lint, vitest, the audit at five viewports, before and after screenshots in `artifacts/qa/`, an independent verifier run, and a post-deploy check of the live site at the same widths.

---

## 7. Follow-up of the same day: phone redesign of two components

Authorization evidence: chat of 2026-12-22, with a phone screenshot of the quantity calculator: "these are so bad on some parts you should fix that", "this is on mobile view", "maybe you should change the design entirely for the mobile about these components", then "proceed based on the best practices about this".

Scope: below their breakpoint, the rows of the quantity calculator (`quantity-calculator.tsx`) and of the offers list (`offers-table.tsx`) become small cards (shop and badge, note or terms, price, full-width buy button). Same data, same order, same tokens; the table from 1024 px and the one-line calculator row from 32 rem of card width are unchanged. The audit selector for calculator rows moved from `ol.divide-y li` to `ol[data-quote-list] li`. Report: `docs/reports/2026-12-22-responsive.md`.
