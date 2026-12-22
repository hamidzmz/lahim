# Prompt for a second opinion (paste into Claude Opus 5.5)

You are a senior product designer and front-end engineer. I want an independent, critical review of a responsive-layout
and mobile-redesign job that another AI agent (Claude) did on my web app. Do not be polite for its own sake: find what is
wrong, what is weak, and what you would do differently. Rank your findings.

## The product

**Lahim (لحیم, "solder")** is a Torob-style price-comparison engine for electronic components sold by seven Iranian shops
(about 100,000 offers). One page per real part (part number plus package). It answers three questions for a repair
technician at the bench, often on a phone: who has it in stock, is it original or a copy, and what does one piece really
cost. A second tool turns a pasted or uploaded parts list into the cheapest complete order across shops.

- Live: https://lahim.hirasatech.ir (Persian, right-to-left). Source: https://github.com/hamidzmz/lahim (public, branch `main`).
- Stack: Next.js 15 (App Router), React 19, Tailwind 4 (container queries are used), FastAPI, SQLite. Font: Yekan Bakh only.
- Locked design foundation (do not suggest changing these, but do tell me if one of them causes a problem): canvas
  `#f5f7fa`, white 12px-radius surfaces, navy ink, blue `#1d4ed8` for actions only, teal = "original", orange = "copy",
  grey = "unknown", red = "flagged price", page max width 1360 px, one-row header on phones, four full result rows on a
  390x844 phone, 44 px touch targets, no dark mode. Rules are in `.claude/rules/design-system.md` in the repo.

## What I asked for

1. "The platform is not responsive at all; it must be responsive on desktop, mobile and tablet" (everything, every component).
2. Then, with a phone screenshot of the quantity calculator: "these are so bad on some parts; maybe change the design entirely for mobile for these components."

## What the agent found and did

Full report: `docs/reports/2026-12-22-responsive.md` in the repo. Summary:

**Measured first** (live site, 10 routes x 13 widths from 320 to 1920 px, plus screenshots). The page rarely scrolled
sideways, but inside it: search result rows overlapped between 640 and about 1100 px (the layout switched by screen
width, while the filter sidebar eats 18 rem of the list); the offers table lost its buy buttons on tablets (clipped by
`overflow: hidden`); the shops table scrolled sideways on tablets; a long Persian part title made the page 580 px wide on a
390 px phone; tiles overflowed by 13 px at 320 px; the footer was one very long column.

**Round 1** (PR #14, merged and deployed): result rows now follow the width of their list with container queries
(narrow list = two lines, 48 rem and wider = one line); offers table and shops table are tables from 1024 px and stacked
cards below; the part-number chip is capped at its container; footer in two columns on phones; titles on clipped text; the
acceptance script gained 320 and 1024 px viewports and a row-overlap check. An independent verifier agent said CONDITIONAL
(no product failure, two medium findings, both fixed).

**Round 2** (the phone redesign of two components, not yet merged when this prompt was written; check `main`):
- Quantity calculator rows on a narrow card became small cards: rank + shop + seller + authenticity badge, the note, the
  total with the per-piece price beside it, then a full-width buy button. From 32 rem of card width: one line.
- Offer rows on the part page below 1024 px became cards on a two column grid: shop and badge; price (with "cheapest"
  badge and bulk tier) and the order terms; one line for stock and age; full-width buy button next to the datasheet button.
  Flagged prices stay struck through with a red marker and a neutral "view" button.

## Evidence

`tsc`, lint, unit tests and production build pass. The browser acceptance script (`scripts/ui-ux-audit.mjs`, five viewports,
180 checks) ends with 0 failed, 18 warnings (Latin digits in shop titles, one dead shop image). Round 1 had an independent
verifier; round 2 did not (my own checks only). Details and caveats are in the report, section 4.

## Where the screenshots are

On GitHub (public): https://github.com/hamidzmz/lahim/tree/main/docs/reports/2026-12-22-responsive

Raw files follow the pattern `https://raw.githubusercontent.com/hamidzmz/lahim/main/docs/reports/2026-12-22-responsive/<folder>/<file>`:

- `before/` : the live site BEFORE any change. `live-before-search-768.png` and `live-before-search-1024.png` show the
  overlapping result rows; `live-before-part-768.png` shows the cut-off offers table; `live-before-shops-768.png` the
  sideways-scrolling table; also home, search, part at 390 and 1920 px.
- `after/` : after round 1 (search at 360, 768, 1024 px; part page and shops full page at 768 and 1024 px; BOM plan at
  768 px; category menu; filter sheet; suggestions; long ESP32 names at 390 px).
- `phone-redesign/` : round 2. `owner-screenshot-calculator-before-390.png` is the original problem; then
  `phone-calc-390.png`, `phone-offers-top-390.png`, `phone-offers-top-360.png`, `phone-offers-flagged-390.png`,
  `phone-offers-flagged-360.png`, `phone-mylist-390.png`, `phone-plan-390.png`, `phone-spread-390.png`. In
  `phone-calc-390.png` and `phone-spread-390.png` the sticky site header overlays the section: a capture artifact.
- `verifier/` : eight screenshots from the independent verifier on round 1.

If you cannot open the links: on the owner's computer the same files are in `M:\Torob-AI Product Engineer\docs\reports\2026-12-22-responsive\`,
and the full working set (git-ignored) is in `M:\Torob-AI Product Engineer\artifacts\qa\` (folders `responsive-before-2026-12-22`,
`responsive-after-2026-12-22`, `phone-redesign-2026-12-22`, `responsive-verifier-2026-12-22`).
You can also open https://lahim.hirasatech.ir yourself at 320, 390, 768, 1024 and 1440 px. Good pages to try:
`/search?q=IRF3205`, `/search?q=ESP32&in_stock=1`, `/part/chip%3A555%3ADIP`, `/shops`, `/list?mode=paste`.
Code to read: `web/src/components/{part-row,quantity-calculator,offers-table,part-number,site-footer,part-card}.tsx`,
`web/src/app/{shops,search}/page.tsx`, and the diff of PR #14 (https://github.com/hamidzmz/lahim/pull/14).

## What I want back

1. **Verdict** on the responsive work: is it now genuinely responsive from 320 to 1920 px, or what is still broken? Name pages and widths.
2. **Design critique of the phone cards** (calculator and offers): hierarchy, scan speed, tap targets, how a technician with one hand and glare reads them, what the eye lands on first, what is redundant. Is a card per offer the right pattern, or would you do something else (a compact two-line row, a bottom sheet, a comparison table that scrolls, something else)? Show a sketch in words or ASCII.
3. **Tablet (768 to 1023 px)**: result rows are the two-line layout and offers are stacked cards, while a laptop gets the table. Is that the right call, or should tablets get a denser layout (two columns of cards, a table with fewer columns)?
4. **Best-practice check**: container queries versus viewport breakpoints as used here; the 1024 px table switch; text truncation with a title; the footer; anything that breaks RTL, bidi (Latin part numbers inside Persian text) or Persian digit rules.
5. **Things I should have asked for**: accessibility (focus order, contrast, touch targets, reduced motion), performance on a 4G phone, a header menu for phones (today the footer is the only way to reach "Shops" and "How it works"; the header is part of the locked shell), the still-tall BOM plan lines on phones.
6. **A ranked list of at most ten concrete changes**, each with: what, where (file or component), why, and effort (small, medium, large).

Be specific and evidence-based. Say "I could not verify X" instead of guessing. The first agent's claims in the report are claims: check them against the screenshots and the live site.
