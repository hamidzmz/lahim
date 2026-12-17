---
version: 1
slug: "web-src-app"
primary_target: "web/src/app"
related_targets: []
---

# Surface: لحیم web app (search, part page, BOM)

Mode: Operate. Audience: repair technicians at the bench, phone first, one hand, bright workshop light.
Job: find a part by number, see real per-piece price by original/copy and who has it in stock, click out
to a shop; turn a parts list into the cheapest complete order.
Constraints: Persian RTL, Persian digits for numbers, Latin part numbers isolated LTR; Yekan Bakh;
ParsPardaz laws (contrast 7:1 body / 4.5:1 secondary, filters in URL, BackLink on detail routes, no
spinners on navigation, loading/empty/error states, reduced motion, no English leakage, no raw codes).
Data is a crawl snapshot: label stale prices and assumed shipping.

## Direction contract

THESIS: Every part is identified the way its reel is: a label. Part number in a black block, the facts as
labelled fields, and an edge stripe that says original or copy before you read a word. Refuses the
category default of product-photo cards with one blended "from" price.

OWN-WORLD: Cool grey ground (#F1F3F5) with white label stock; slate shell bar (#111827). Part numbers in
white bold Latin on a black block, tabular. Label fields are small captions over values, hairline
dividers, 6px radius at most. Authenticity is colour: green stripe original (#0F7B5F), orange copy
(#D97706), grey unknown; red (#B42318) only for a flagged price, struck through. No other accents.

STORY: The technician types IRF3205 or "مقاومت 10 کیلو", reads label rows (original price, copy price,
shops in stock), opens the part, sees the cheapest trusted offer first and every other offer in a
sortable table with stock, tiers and flags, and taps through to the shop. A workshop pastes a BOM, picks
a policy and gets a plan of parcels with a reason per line.

FIRST VIEWPORT: Results screen. Slate bar: wordmark right, search field filling the bar, BOM tab. Under
it a filter row (package, type, original only, in stock) as standard chips. Then label rows, ≥5 per
phone viewport: black part-number block at the inline start with the stripe on its edge, package/type
fields, two price columns (اصل / کپی) with per-piece toman, in-stock shop count. Primary action: open
the part (whole row). Signature move: the authenticity edge stripe + black part-number block, repeated
on the part page header and in BOM lines.

AMENDMENTS (user decisions, 2026-12-17):
- Density: "≥5 rows per phone viewport" is amended to 4 full rows (plus the top of the 5th) at 390x844.
  The user asked for product photos on every row and accepted 4 rows in their own words ("Accept 4
  rows") over folding the two price fields into fewer lines.
- Edge stripe: shipped as a full-width colour band across the top of each price field (craft-floor ban
  on one-sided bars); copy colour darkened to #b45309 for white-text contrast.
- Photos: each row and part page carries the shop's product photo (served via /api/img) on white, with
  a drawn package/part-type outline while loading or when there is none (user request).
- Scope: the user asked for a more mature product; categories, suggestions, facets, quantity
  calculator, price spread, "my list", /shops and /how were added inside the same world.

FORM: Reel label, card 1 of 3 in the user-requested safer hand (grounded). seed:ad683a59742c3c42

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
