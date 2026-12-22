# Intent: Part page density, search rows at 1024 px, Latin value alignment

- **Date**: 2026-12-22
- **Author**: Claude (agent)
- **Branch**: `fix/part-page-density`
- **Status**: Implemented (verification pending, see `plan.md`)
- **Authorized-By**: the Product Owner (the user)
- **Authorization Evidence**: chat of 2026-12-22. After the second-opinion review (`docs/reports/2026-12-22-responsive/second-opinion-review.md`) listed ten ranked changes, the owner answered "Yes, do 1 to 5".

---

## 1. Intent

- **Capability**: on the part page, a technician on a phone sees the full list of offers right after the price decision, can set a quantity and see each shop's real total for it in the same list, and can compare offers row by row instead of card by card. Search rows stay one line on tablets and small laptops. Latin values (part family, package, shop domains) sit next to their Persian labels.
- **Users**: a repair technician on a phone at the bench; a student or workshop on a tablet or a 1024 px laptop.
- **Problem found** (measured on the live site, 2026-12-22, details in the review):
  1. The quantity calculator repeats the offers list at qty 1. On a 390 px phone it is 1102 px tall, and the offers list starts at y = 3043 px (3.6 screens).
  2. Offer cards are 189 to 231 px tall at every width from 390 to 1023 px. A 768 px tablet shows phone cards with 700 px-wide buy buttons.
  3. Search rows at 1024 px are two lines (166 px, 3 to 4 rows above the fold), while at 900 px they are one line (106 px, 6 rows). The filter sidebar pushes the list below the 48 rem one-line switch.
  4. The calculator falls back to its phone cards on a 1024 px laptop (column 445 px, switch 512 px): 1047 px tall.
  5. `ltr text-start` on a block element resolves `start` to left, so `555`, `DIP`, `SMD` and shop domains sit at the far edge of right-aligned columns.
- **Expected outcome**: offers start directly after the price decision on every width; offer rows are about half their current height below 1024 px and one line on tablets; search rows are one line from a 40 rem list width; Latin values align with their labels; the audit passes with 0 failures.

## 2. Applicable Laws

- [x] **L2**: the quantity totals reuse `quote()` in `web/src/lib/quote.ts` (the same rules as the BOM optimizer). Flagged and out-of-stock offers never get a total and are never marked cheapest. Original, copy and unknown keep their own badge on every row; nothing is blended.
- [x] **L4**: all digits and toman amounts through `format.ts`; Latin values isolated LTR; no new English.
- [x] **L10**: 44 px targets kept (stepper, presets, buy and datasheet buttons); the presets become visible on phones; offer rows keep a visible label on every control.
- [x] **L12**: evidence is tsc, lint, vitest, the production build, the audit and an independent verifier run.
- [x] **S1 to S5**: no third-party writes, no protected paths, no test removed, this record and the `plan.md` entry are the chain.
- Design foundation (locked): no token, colour, radius, font, header or page-width change. The phone result rows (four rows at 390x844) are unchanged: the search-row switch moves from a 48 rem to a 40 rem list width, and a phone list is at most about 37 rem wide.

## 3. Reused Mechanisms

- `quote()` and `quotes()` (`web/src/lib/quote.ts`) for totals per quantity.
- `OfferLink`, `AuthBadge`, `AddToList`, `AppSelect`, `formatToman`, `formatNumber`, `toFaDigits`, `toAsciiDigits`.
- Tailwind 4 container queries, as in `part-row.tsx`.

## 4. Architecture Plan: REUSE vs EXTEND

- **REUSE**: the quote logic, the buy link, the badges, all tokens.
- **EXTEND**:
  (a) The quantity stepper, the presets and "add N to my list" move from `QuantityCalculator` into the header of `OffersTable`. The separate top-5 calculator list is removed. When the quantity is above 1, the price cell shows the total for that quantity with the per-piece price under it, and the "cheapest" sort orders by that total.
  (b) Below 1024 px an offer row is two lines on a grid (badge, shop, price; then stock and terms, buy button). From a 44 rem table width (tablets) it is one line. From 1024 px it is the table, as before.
  (c) The part page shows the offers right after the price decision; the price spread follows.
  (d) The search-row one-line switch moves from 48 rem to 40 rem, with a 20 rem price strip instead of 24 rem.
  (e) `ltr text-start` becomes `ltr text-right` in the three places that use it.
  (f) `PartName oneLine` (used only by the result row) keeps the name on one line at every width, not only below 640 px. With the one-line row from 40 rem, a long Persian name otherwise wrapped to three lines in the narrower identity column (a 185 px row at 1024 px).
- **Dependencies**: none new.

## 5. Blast Radius and Boundaries

Web only: `web/src/components/{offers-table,quantity-calculator (removed),part-row,part-name,facet-panel}.tsx`, `web/src/app/part/[key]/page.tsx`, `web/src/app/shops/page.tsx`, `scripts/ui-ux-audit.mjs`. No API, data, schema or backend change.

Non-goals: the image proxy resize, the phone header menu, the screen-reader table semantics and the BOM plan lines (items 6 to 10 of the review) are not part of this change.

## 6. Evidence Plan

`tsc --noEmit`, `npm run lint`, `npm test`, `npm run build`, `node scripts/ui-ux-audit.mjs`, screenshots of the part and search pages at 390, 768, 1024 and 1440 px in `artifacts/qa/part-density-2026-12-22/`, and an independent verifier run.
