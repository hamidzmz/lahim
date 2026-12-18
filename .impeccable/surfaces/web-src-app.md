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

THESIS: Lahim is a sibling of the ParsPardaz monitoring and CRM platforms: a person who knows one
recognises this one. Every part is a white row with its identity (part number, name, photo) and its
prices split by authenticity as status badges before you read a word. Refuses the category default of
product-photo cards with one blended "from" price.

OWN-WORLD: The ParsPardaz family. Canvas #f5f7fa, white 12px surfaces with 1px hairlines, navy ink
(#1b2540), CRM blue (#1d4ed8) as the only action colour. Yekan Bakh is the only typeface (eight weights).
Authenticity is a status badge (tint, line, dot, Persian word): green #1c654b is original only, amber
#8b5c16 copy, grey #4d5d72 unknown; red #a93949 only for a flagged price (struck through) or an error.
White sticky header with a category strip; the AppSelect dropdown (shadcn Select on Base UI); one deep
navy panel (#1e2858) for the evidence card. Part numbers are bold Latin on a cool tint chip, left-to-right.
Token source of truth: web/src/app/globals.css; locked rules: .claude/rules/design-system.md.

STORY: The technician types IRF3205 or "مقاومت 10 کیلو", reads label rows (original price, copy price,
shops in stock), opens the part, sees the cheapest trusted offer first and every other offer in a
sortable table with stock, tiers and flags, and taps through to the shop. A workshop pastes a BOM, picks
a policy and gets a plan of parcels with a reason per line.

FIRST VIEWPORT: Results screen at 390x844. White sticky header on one row: wordmark, search field,
list badge. Under it the result title and count with the sort AppSelect and a filter button (facets in a
bottom sheet); active filters as removable blue chips. Then four full result rows (top of the fifth
visible): photo on white, one-line name with the part-number chip, blue stock badge, and the original
and copy price fields side by side with per-piece toman. Primary action: open the part (whole row).
Home first viewport: hero surface with the search field and example chips beside (from 1024px) a live
list of best-stocked parts with the crawl date, then a four-figure metrics strip and category tiles.
Signature move: the authenticity status badge on every price field, repeated on the part page and in
the offers table.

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

FORM: ParsPardaz-family workspace (supersedes the earlier reel-label form; adopted in the 2026-12-18 redesign). seed:ad683a59742c3c42

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
