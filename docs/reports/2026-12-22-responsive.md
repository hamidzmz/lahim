# Responsive layout and phone card redesign — report of 2026-12-22

Scope: web layout only (`web/src`, `scripts/ui-ux-audit.mjs`). No API, data, token, colour, font or header change.
Intent record: `docs/intent/2026-12-22-responsive-layout.md`. Plan entry: top of `plan.md`.
Second-opinion prompt for an outside reviewer: `docs/reports/2026-12-22-responsive/SECOND-OPINION-PROMPT.md`.

## 1. What the owner reported

"This is not responsive at all; it should be responsive at all views: desktop, mobile and tablets." Later, with a phone
screenshot of the quantity calculator (`phone-redesign/owner-screenshot-calculator-before-390.png`): the shop name wrapped
one word per line, the badge and the note sat on top of each other, and the price and button were squeezed beside them.
"Maybe you should change the design entirely for the mobile for these components."

## 2. What was measured first (live site, before any change)

A sweep of 10 routes at 13 widths (320 to 1920 px) plus 24 screenshots (`before/`). The page itself never scrolled sideways
at the common widths, but inside the page:

| # | Where | What was wrong |
|---|---|---|
| 1 | Search result rows, 640 to about 1100 px | Layout switched by screen width, but the filter sidebar takes 18 rem from the list at 1024 px. The "in stock in N shops" label wrapped to three lines and overlapped the price tiles. |
| 2 | Part page offers table, below 1024 px | A 6 column table inside a box with `overflow: hidden`. The buy buttons (last column) were cut off on a tablet. |
| 3 | Shops page, 640 to 1023 px | A table with a minimum width wider than the card: it scrolled sideways. |
| 4 | Search for ESP32 on a phone | A part whose "name" is a long Persian title: the part-number chip never shrank, so the whole page was 580 px wide on a 390 px screen. |
| 5 | 320 px screens | Related and popular tiles overflowed by 13 px. |
| 6 | Footer | One very long column on phones and tablets. |
| 7 | Phone, part page | The quantity calculator rows and the offer rows were cramped grids (the owner's screenshot). |

## 3. What was changed

Round 1, PR #14 (commits `c9e77a0`, `4637bde`):

- `part-row.tsx` + `search/page.tsx`: the row layout follows the width of its list (Tailwind 4 container queries), not the
  screen. Narrow list: two lines (photo, name, stock; then three price tiles). Wide list (48 rem and more): one line. The
  switch to the roomier phone-landscape spacing stays at the old 640 px.
- `offers-table.tsx`, `shops/page.tsx`: table from 1024 px, stacked cards below.
- `part-number.tsx`: the chip is capped at its container width, with an ellipsis and a title.
- `site-footer.tsx`: two columns on phones, four from 768 px. `part-card.tsx`: the footer wraps at 320 px.
- `facet-panel.tsx`, `page.tsx`: titles on clipped text.
- `scripts/ui-ux-audit.mjs`: viewports 320 and 1024 px, the long-names route, a row-overlap check, and a stale part key replaced.

Round 2, phone redesign of two components (this change):

- `quantity-calculator.tsx`: on a narrow card each shop is its own small card, top to bottom: rank + shop + seller + badge,
  the note ("exactly this quantity", pack, bulk price), then the total with the per-piece price beside it, then a
  full-width buy button. From 32 rem of card width it is the one-line row again (rank, shop and note, total, button).
- `offers-table.tsx` (rows below 1024 px): the same card idea with an explicit two column grid: shop and authenticity badge;
  price with "cheapest" badge and bulk tier, order terms at the other end; one line for stock and age; full-width buy
  button next to the datasheet button. Flagged prices stay struck through with the red marker and the neutral "view" button.

Unchanged on purpose (locked design foundation, `.claude/rules/design-system.md`): tokens, colours, radius, Yekan Bakh, the
header and shell, the phone contract of four result rows at 390x844, the 1360 px page width.

## 4. Evidence

- `tsc --noEmit`, `npm run lint`, `npm test` (20 passed), `npm run build`: exit 0 after each round.
- `scripts/ui-ux-audit.mjs` (five viewports: 390, 768, 1440, 320, 1024 px): round 1 `180 checks, 162 passed, 18 warnings,
  0 failed`; round 2, third attempt: `180 checks, 162 passed, 18 warnings, 0 failed`. The first two attempts of round 2 failed
  two steps and then many pages because the local Next.js production server on Windows crashed (exit code 3221226505)
  mid-run; the same build on a fresh server passed. TOOLING_ARTIFACT, not a page defect. The 18 warnings are Latin digits in shop-supplied
  titles and one dead shop image.
- Independent verifier on round 1 (commit `c9e77a0`): CONDITIONAL, no product failure; its two medium findings were fixed
  (see `plan.md`). Round 2 has NOT had an independent verifier run.
- Live check after the round 1 deploy (tag `8cbe0de052`): 77 page-width pairs, no sideways scroll, no overlapping cells, no clipped table.

## 5. Screenshot index (all in `docs/reports/2026-12-22-responsive/`)

| Folder | Content |
|---|---|
| `before/` | The live site before round 1: home, search, part, shops at 390, 768, 1024, 1920 px |
| `after/` | After round 1 (local build and live): search at 360, 768, 1024; part and shops full pages at 768 and 1024; BOM plan; category menu; filter sheet; suggestions; ESP32 long names |
| `phone-redesign/` | Round 2: the owner's original calculator screenshot, then the new calculator cards, offer cards (normal and flagged), my list, BOM plan, price spread at 360 and 390 px |
| `verifier/` | The eight screenshots the independent verifier took on round 1 |

Local copies (git-ignored, on the owner's machine): `M:\Torob-AI Product Engineer\artifacts\qa\responsive-before-2026-12-22\`,
`responsive-after-2026-12-22\`, `phone-redesign-2026-12-22\`, `responsive-verifier-2026-12-22\`, and the audit report
`artifacts\qa\2026-12-22\ui-ux-audit.json`. Note: in some element screenshots (`phone-calc-390.png`, `phone-spread-390.png`) the sticky site header
appears on top of the section. That is a capture artifact, not a layout fault.

## 6. Known limits and open questions

- Phones have no header menu to reach "Shops" and "How it works" (only the footer). A header menu changes the locked shell, so it needs the owner's approval.
- With an active filter chip on a phone, 390x844 shows three full rows, not four (the chip row takes 56 px). Present before this work.
- The BOM plan lines on a phone are still tall (name, badge, seller, note, price, button each on their own line). They were not redesigned.
- The audit's row-overlap check looks only at the direct cells of a row.
- Round 2 is verified by my own checks only.
