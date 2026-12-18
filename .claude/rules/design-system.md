---
description: Locked ParsPardaz-family design foundation for Lahim (tokens, shell, status colors, phone density, BackLink)
paths:
  - "web/**"
---

# Design System — Locked Foundation

Lahim is a sibling of the ParsPardaz monitoring and CRM platforms. It shares their visual language so that a person who knows one recognizes the others, while the content (parts, prices, original versus copy) is Lahim's own. This file supersedes the slate shell bar and black part-number block of the earlier `.impeccable/surfaces/web-src-app.md` direction contract and of `DESIGN.md`. The user decisions recorded there that still hold are kept below (four phone rows, product photos, expanded scope).

Changing a token, the shell, the status colors, the typeface or the phone contract is a **stop for approval** event (reasoning order step 5).

## Tokens

All tokens are CSS variables in `web/src/app/globals.css` (Tailwind 4 `@theme`). Components use the token, never a hard-coded hex value. `globals.css` is the source of truth for the exact values; the table fixes the role and the locked values.

| Role | Token (in `globals.css`) | Locked value / rule |
|---|---|---|
| Canvas | `--color-ground` | `#f5f7fa` |
| Surface | `--color-label` | white, `12px` radius (`--radius-label`), 1px hairline border, no heavy shadows |
| Ink (primary text) | `--color-ink` | navy; at least 7:1 on white |
| Secondary text | `--color-ink-2` | at least 4.5:1 on its background (aim for 7:1) |
| Caption text | `--color-ink-3` | at least 4.5:1 |
| Action | `--color-brand` | CRM blue `#1d4ed8`: primary buttons, links, focus ring. Actions only; never a status |
| Original | `--color-orig` + tint + line | green. **Reserved for "original" and nothing else** |
| Copy | `--color-copy` + tint + line | amber |
| Unknown | `--color-unk` + tint + line | neutral grey |
| Flagged | `--color-flag` + tint | red. Only for flagged (suspicious) prices and for errors |
| Controls | `--radius-control` | rounded controls, consistent across the app |

Values present in `globals.css` when this foundation was adopted (2026-12-18, during the redesign): ink `#1b2540`, secondary `#334155`, caption `#4d5d72`, original `#1c654b`, copy `#8b5c16`, flagged `#a93949`, deep panel `#1e2858`. If `globals.css` and this table disagree on a locked value, the locked value wins and `globals.css` is the defect.

## Color semantics

- **Green means "original" only.** Do not use green for "in stock", "success", "cheapest" or any other positive state. Use the brand blue or neutral styling for those.
- Amber means "copy". Grey means "unknown". Red means a flagged price or an error.
- Status is shown as a **status badge**, in the ParsPardaz family style: a tint background, a matching line, a colored text, with a short Persian word (اصل، کپی، نامشخص، قیمت مشکوک). Color is never the only signal.
- The brand blue is the only action color. A destructive-looking red button is not used; Lahim has no destructive actions.

## Typography

- **Yekan Bakh is the only typeface**, loaded from `web/public/fonts/` through `@font-face` in `globals.css`. No second typeface for numbers, code, part numbers or headings. Part numbers use Yekan Bakh's Latin glyphs, isolated left-to-right.
- Use the weights defined in `globals.css` (Thin through ExtraBlack). Body text is Regular; emphasis is SemiBold or Bold. Do not synthesize weights.
- Numerals use `.num` (tabular, lining) wherever figures are compared in a column.

## Layout and shell

- The shell is the `SiteHeader` plus page content on the canvas, and the `SiteFooter`. The header is the family header: white or deep-navy bar, the wordmark «لحیم», the search field, and the navigation (BOM, my list, shops, how it works). On a phone it must fit **one row**.
- Content lives on white 12px surfaces on the `#f5f7fa` canvas. Do not nest surfaces inside surfaces more than once.
- Page max width is `max-w-[1360px]` (set in the 2026-12-18 redesign, user-approved); do not introduce a second container width.
- Motion is minimal: short opacity or transform transitions only; everything is disabled under `prefers-reduced-motion`. No spinners on navigation; use `loading.tsx` skeletons.

## BackLink is mandatory

Every detail route (today `/part/[key]`; any future detail page) renders `BackLink` from `web/src/components/back-link.tsx` at the top. The chevron sits at the inline start and points the way "back" goes in RTL. A detail route without a BackLink is a release blocker.

## Phone contract (4 rows per viewport)

At 390x844, the search results page shows **four full result rows** (the top of the fifth may be visible) with the header, search field and filter row above them. This amends the original "five rows" contract by the user's decision of 2026-12-17: product photos are shown on every row and the user accepted four rows. Other phone rules:

- Every tappable control is at least 44px high and wide (`min-h-11`).
- A row's whole surface opens the part. A part number never wraps. Names are one line on a phone row.
- Photos come through `/api/img` on a white frame with a drawn package/part-type outline while loading or when absent.
- No horizontal page scroll at 390px.

## Components that carry domain meaning

- **Part number block** (`part-number.tsx`): the identity of a part. Latin, left-to-right isolated, never wrapped.
- **Price field** (`price-field.tsx`): one price per authenticity class (original, copy, unknown), each with its status badge, per piece, in toman. Never a single blended price.
- **Offers table** (`offers-table.tsx`): shop, seller, per-piece price, price tiers, minimum order, stock, authenticity, flags. Flagged prices are marked and never shown as the cheapest.
- **Price spread**, **facet panel**, **chips**: follow the family chip and badge styles; filters are shown as removable chips (L3).

## Do not

- Do not add a color, radius, shadow or font that is not in `globals.css`.
- Do not use green for anything but original.
- Do not render confidence scores, "evidence" labels or disclaimers (L2).
- Do not ship a detail route without a BackLink, a page without loading/empty/error states, or a form without visible labels (L10).
- Do not use English words in the interface, or Latin digits for figures that are not part of a part number (L4).
