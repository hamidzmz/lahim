---
name: لحیم (Lahim)
description: Per-piece prices for electronic components across Iranian shops, original and copy kept apart, in the ParsPardaz platform family.
colors:
  ground: "#f5f7fa"
  label: "#ffffff"
  shell: "#1e2858"
  shell-2: "#2a3670"
  shell-ink: "#f8fafc"
  shell-muted: "#c9d3f0"
  ink: "#1b2540"
  ink-2: "#334155"
  ink-3: "#4d5d72"
  line: "#e1e6ed"
  line-strong: "#b3bfce"
  brand: "#1d4ed8"
  brand-dark: "#1e40af"
  brand-soft: "#eff4ff"
  brand-line: "#c9d8fb"
  orig: "#1c654b"
  orig-tint: "#e9f5ee"
  orig-line: "#bfe0cd"
  copy: "#8b5c16"
  copy-tint: "#fff4dd"
  copy-line: "#f0d9a4"
  unk: "#4d5d72"
  unk-tint: "#eef2f6"
  unk-line: "#d5dde7"
  flag: "#a93949"
  flag-tint: "#fff0f0"
typography:
  display:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "clamp(1.75rem, 4.2vw, 2.75rem)"
    fontWeight: 900
    lineHeight: 1.45
    letterSpacing: "-0.025em"
  metric:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 900
    lineHeight: 1.33
    fontFeature: "\"tnum\" 1"
  headline:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 800
    lineHeight: 1.7
  title:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "1rem"
    fontWeight: 700
    lineHeight: 1.8
  part-number:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 800
    lineHeight: 1.7
    letterSpacing: "0.01em"
  price:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 800
    lineHeight: 1.75
    fontFeature: "\"tnum\" 1"
  body:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.8
  body-sm:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.7
  label:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 700
    lineHeight: 1.6
rounded:
  badge: "4px"
  control: "10px"
  surface: "12px"
  pill: "9999px"
spacing:
  gutter: "16px"
  row-gap: "8px"
  grid-gap: "12px"
  panel-pad: "20px"
  section-gap: "24px"
  container: "1360px"
components:
  surface:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink}"
    rounded: "{rounded.surface}"
  part-number:
    backgroundColor: "#eef2fa"
    textColor: "{colors.ink}"
    typography: "{typography.part-number}"
    rounded: "8px"
    padding: "2px 10px"
  price-field-orig:
    backgroundColor: "{colors.orig-tint}"
    textColor: "{colors.ink}"
    typography: "{typography.price}"
    rounded: "{rounded.control}"
    height: "48px"
    padding: "0 10px"
  price-field-copy:
    backgroundColor: "{colors.copy-tint}"
    textColor: "{colors.ink}"
    typography: "{typography.price}"
    rounded: "{rounded.control}"
    height: "48px"
  price-field-unk:
    backgroundColor: "{colors.unk-tint}"
    textColor: "{colors.ink}"
    typography: "{typography.price}"
    rounded: "{rounded.control}"
    height: "48px"
  part-row:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink}"
    rounded: "{rounded.surface}"
    padding: "8px"
  part-card:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink}"
    rounded: "{rounded.surface}"
    padding: "12px"
  button-primary:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.label}"
    typography: "{typography.title}"
    rounded: "{rounded.control}"
    height: "48px"
    padding: "0 20px"
  button-primary-hover:
    backgroundColor: "{colors.brand-dark}"
  button-outline:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink-2}"
    rounded: "{rounded.control}"
    height: "40px"
    padding: "0 12px"
  select-trigger:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    height: "40px"
    padding: "8px 12px"
  chip-tag:
    backgroundColor: "{colors.brand-soft}"
    textColor: "{colors.brand}"
    rounded: "{rounded.pill}"
    height: "36px"
    padding: "0 12px"
  stock-badge:
    backgroundColor: "{colors.brand-soft}"
    textColor: "{colors.brand-dark}"
    rounded: "6px"
    padding: "0 8px"
  facet-option:
    textColor: "{colors.ink-2}"
    typography: "{typography.body-sm}"
    rounded: "6px"
    height: "40px"
    padding: "0 8px"
  facet-option-selected:
    backgroundColor: "{colors.brand-soft}"
    textColor: "{colors.brand}"
  search-field:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink}"
    rounded: "12px"
    height: "44px"
  search-field-hero:
    height: "56px"
  header:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink}"
    padding: "8px 20px"
  evidence-panel:
    backgroundColor: "{colors.shell}"
    textColor: "{colors.shell-ink}"
    rounded: "{rounded.surface}"
    padding: "20px"
---

# Design System: لحیم (Lahim)

## Overview

**Creative North Star: "The Platform Sibling"**

Lahim looks like a sibling of the owner's monitoring and CRM platforms: a cool canvas (#f5f7fa), white 12px surfaces held by 1px hairlines, navy ink, one blue for every action, and status shown the way the platform shows status, as a tinted badge with a dot and a short Persian word. A person who knows one of those tools recognises this one; what is Lahim's own is the content, a part number and a per-piece price split into original, copy and unknown.

The density is that of a workspace, not a storefront. The header is white and sticky with a scrolling category strip beneath it on wide screens; the home page opens on a hero that holds the search field beside live data (the best-stocked parts and the crawl date), then a four-cell metrics strip, then category tiles. Decoration is refused: no gradients, no tinted section washes, no illustration. Product photos are evidence, shown contained on white inside a bordered square, never as hero imagery. Yekan Bakh is the only typeface, in eight weights.

Phone is the primary device. At 390x844 the results page shows four full result rows (user decision, 2026-12-17), each a photo, one-line name, stock badge and an original/copy price pair.

**Key Characteristics:**
- Cool canvas, white 12px surfaces, 1px hairline borders; flat at rest.
- Navy ink; CRM blue is the only action colour (buttons, links, focus, selected state, stock badge).
- Authenticity is a status badge: green is original only, amber is copy, grey is unknown, red is a flagged price or an error.
- Original, copy and unknown prices are separate fields, never one blended "from" price.
- Persian digits and RTL throughout; Latin part numbers isolated left-to-right; tabular figures for compared numbers.

## Colors

A cool, blue-leaning neutral palette with one action blue and four status colours; colour carries meaning, never mood.

### Primary
- **CRM Blue** (brand, #1d4ed8): primary buttons, links, text-link affordances, the focus ring, selected facet options and chips, the "cheapest" tag, the stock badge and the hero accent phrase. Never a status of authenticity.
- **Blue Pressed** (brand-dark, #1e40af): primary button hover, text on the blue tint.
- **Blue Mist** (brand-soft #eff4ff, brand-line #c9d8fb): selected and hover fills, example and filter chips, the stock badge, the list call-to-action panel, category icon wells.

### Secondary (authenticity status)
- **Original Green** (orig #1c654b, tint #e9f5ee, line #bfe0cd): the "اصل" badge, its price field, the original chip in the offers table. Reserved for original and nothing else.
- **Copy Amber** (copy #8b5c16, tint #fff4dd, line #f0d9a4): the "کپی" badge and field; darkened so text on its tint stays legible.
- **Unknown Slate** (unk #4d5d72, tint #eef2f6, line #d5dde7): "اصالت نامشخص" badge and field.

### Tertiary
- **Flag Red** (flag #a93949, tint #fff0f0): only a price we do not trust (struck through, with the warning count) and errors.

### Neutral
- **Canvas** (ground, #f5f7fa): page background, table header fill, hover fill for menu items, out-of-stock row wash.
- **Surface White** (label, #ffffff): every card, row, table, popover and the header.
- **Navy Ink** (ink #1b2540), **Ink 2** (#334155), **Ink 3** (#4d5d72): primary, secondary and caption text.
- **Hairline** (line #e1e6ed) and **Strong Line** (line-strong #b3bfce): surface borders and dividers; control borders and axes.
- **Deep Panel** (shell #1e2858, shell-2 #2a3670, shell-ink #f8fafc, shell-muted #c9d3f0): the one dark surface, the home evidence card.

### Named Rules
**The Green Is Original Rule.** Green appears only where it says "original". In stock, success and cheapest use the brand blue or neutral styling.

**The One Action Colour Rule.** Blue is the only action colour; the deep panel is not an action surface.

**The Badge Not Bar Rule.** Status is a tint, a line, a dot and a word in one box. Colour is never the only signal.

## Typography

**Display Font:** Yekan Bakh (with Tahoma, ui-sans-serif fallback)
**Body Font:** Yekan Bakh (same family)

**Character:** One self-hosted Persian sans in eight weights (100, 300, 400, 600, 700, 800, 900, 950; no 500 exists, 600 is the step up). Hierarchy comes from weight and size, never a second family, including for part numbers and code.

### Hierarchy
- **Display** (900, clamp(1.75rem, 4.2vw, 2.75rem), 1.45): the home hero headline only.
- **Metric** (900, 1.5rem, tabular): the four figures in the metrics strip.
- **Headline** (800, 1.125-1.25rem): section heads and panel titles.
- **Title** (700, 1rem, 1.8): names beside part numbers, shop names, button text.
- **Part Number** (800, 1.0625rem in rows, 0.9375rem in tiles, fluid 1.5-2.25rem on the part page; Latin, left-to-right).
- **Price** (800, 1.0625rem in rows, 1.75rem on the part page; tabular), with "تومان" in 0.6875-0.75rem 600 ink-3.
- **Body** (400, 1rem, 1.8; 0.9375rem / 1.7 for dense UI), capped near 56ch in the hero.
- **Label** (700 for badge names and group heads, 400 for metadata; 0.75-0.8125rem).

### Named Rules
**The One Typeface Rule.** Yekan Bakh only. Part numbers use its Latin glyphs.

**The Tabular Figures Rule.** Compared numbers use the `.num` utility (tabular, lining).

**The Isolated Latin Rule.** Part numbers, packages and URLs sit in `.ltr` (isolated left-to-right) inside RTL text.

## Layout

One centred container, max 1360px, with a 12-16px gutter on phones and 20px from the sm breakpoint. The header is sticky and white: wordmark with a solder-pad mark, the search field filling the middle, tool links (shops, how it works, my list) and, from 1024px, a second strip with an "all categories" disclosure and a scrolling row of category links. On a phone the header fits one row. Home composes as hero surface (copy and search at the start, live-data list at the end from 1024px), metrics strip (2 columns, 4 from sm), a categories surface beside a list call-to-action and evidence card, a popular-parts tile grid (2, 3, 4, 6 columns at 12px gap) and a shops row.

Search: from 1024px a 16rem sticky facet column beside the result list; on phones the facets sit in a bottom sheet behind a "فیلترها" button with an active-count badge, and the title, count, sort select and filter button share the head. Result rows are a two-column grid on phones (photo and identity above the price pair) and four columns from 640px (photo, identity, price pair capped at 22rem, chevron). Part page: one bordered panel with gallery, identity and facts, and a price-decision column capped at 24rem separated by a hairline from 1024px; on phones photo and name, price decision, then facts. Detail routes open with a BackLink.

Spacing rhythm: 8px between rows, 12px grid gaps, 16-20px panel padding, 24px between home sections. Phone tap targets are at least 40-44px; primary actions 48px.

## Elevation & Depth

Flat at rest. Surfaces separate from the canvas by a 1px hairline and the white-on-grey value step. Shadow answers state or marks floating UI: hovering a linked row or tile lifts it 1px with a soft shadow and a blue-tinted border; the category menu, select popup and the phone filter sheet float with larger shadows. The header is separated by a border and a translucent blur, not a shadow.

### Shadow Vocabulary
- **Label Lift** (`--shadow-label`: `0 1px 2px rgb(27 41 59 / 0.05), 0 8px 20px -10px rgb(27 41 59 / 0.18)`): hover on linked rows and tiles.
- **Select Popup** (`0 12px 32px -12px rgb(27 41 59 / 0.28)` plus a 1px ink/5 ring): the AppSelect list.
- **Category Menu** (`0 16px 40px -16px rgb(27 41 59 / 0.35)`): the all-categories disclosure.
- **Sheet** (`0 -12px 40px -12px rgb(0 0 0 / 0.4)`): the phone filter sheet over a 40% black scrim.
- **Focus Halo** (`0 0 0 4px rgb(29 78 216 / 0.12)`): the search field when focused, beside a 2px blue ring.

### Named Rules
**The Flat-At-Rest Rule.** No resting surface casts a shadow. A shadow means "you are on it" or "this floats".

## Shapes

Soft, consistent corners from the platform: 12px on surfaces (rows, tiles, panels, popovers), 10px on controls and price fields (`--radius-control`), 12px on the search field, 4px on authenticity chips in the offers table, and fully round pills for filter and example chips and count badges. The hero panel and the part-page panel use a larger 16px radius. Photos are contained (never cropped) on white in a bordered square with a drawn package or part-type outline while loading or when absent.

## Components

### Part Number
Bold Latin on a cool tint (#eef2fa, border #d6deec), 8px corners, never wrapped, isolated left-to-right. Three sizes: small in tiles and hero list, medium in rows, large and fluid as the part-page heading. Persian description sits beside it.

### Price Field (status badge)
One field per authenticity class: a 10px-cornered box with the class's tint and line, a dot and name in status colour at the start ("اصل", "کپی", "اصالت نامشخص") and the tabular per-piece price with "تومان" at the end, 48px tall in rows and a stacked 1.75rem version on the part page. With no offer in the class it becomes a dashed white box reading the class name and "ندارد". Never a single blended price.

### Result Row and Part Card
White 12px surface with a hairline: photo, one-line name (Latin code in the part number chip, package tag for chips), a blue stock badge ("موجود در N فروشگاه") or a grey "ناموجود", a red warning count when prices are flagged, then the original and copy price fields side by side. Hover lifts 1px with a blue-line border and Label Lift; the chevron nudges toward reading direction. The part card stacks photo, identity and a hairline-topped footer with shop count and lowest trusted price.

### Buttons
- **Primary:** blue fill, white bold text, 10px corners, 48px; hover to blue pressed. Used for the shop click-out and "ساختن سفارش بهینه".
- **Outline:** white, strong-line border, ink-2 text, 40px; hover border and text go blue (datasheet, package variants).
- **Text link:** blue, semibold, underline on hover (section "see all").

### Chips
- **Filter and example chips:** pill, blue mist fill, blue-line border, blue text; filter chips carry a remove X. Selected state in segmented toggles is a white pill on a grey track.
- **Authenticity chips** (offers table): 4px corners; solid green or amber with white text, unknown as a grey tint with a ring.
- **Cheapest tag:** 4px, blue fill, white text.

### AppSelect (dropdown)
The platform's dropdown: shadcn Select on Base UI. A 40px (44px on phones) trigger with strong-line border, 10px corners, semibold text and a chevron that rotates when open; hover border and focus ring in blue at 25%. The popup is a 12px white surface with Select Popup shadow, items at least 44px on phones (36px from sm) that highlight in blue mist with blue text and show a blue check when selected. Used for sort on the results page and in the offers table. Open and close fade and scale from 0.97 over 140ms (`.pp-pop`).

### Inputs / Fields
**Search field:** white, 12px corners, 1px strong-line ring, magnifier at the start, a joined blue submit button, 44px in the header and 56px in the hero; focus becomes a 2px blue ring with the Focus Halo. Suggestions open as a list below.

### Navigation
White sticky header, wordmark «لحیم» in 900 with the solder-pad mark, tool links with 18px icons and a mist-grey hover, the "لیست من" badge, and the category strip (an "all categories" disclosure in blue bold, then plain ink-2 links) from 1024px. Footer repeats categories and project links.

### Facet Panel
Grouped option lists under 0.9375rem 800 ink titles. Each option is a 40px row with a 16px checkbox (3px corners), label and count; selected rows fill blue mist with blue bold text and a blue checkbox.

### Metrics Strip and Category Tiles
A white bordered strip of four figures (900 weight, tabular) divided by hairlines. Category tiles are hairline-gridded cells with a 40px blue-mist icon well, name and in-stock count; hover fills blue mist.

### Offers Table
A white bordered table with a canvas-filled header in 0.75rem ink-3. On phones each row reflows to a two-column card. The cheapest trusted price carries the blue tag; a flagged price is struck through in red with a warning line; out-of-stock rows wash to canvas.

## Do's and Don'ts

### Do:
- **Do** keep every surface white on the #f5f7fa canvas with a 1px hairline and 12px corners.
- **Do** use CRM blue for every action and for focus; use the status badge (tint, line, dot, word) for authenticity.
- **Do** show original, copy and unknown prices as separate fields; keep flagged prices red, struck through, never cheapest.
- **Do** use `AppSelect` for every dropdown and Yekan Bakh for every glyph.
- **Do** render compared numbers with `.num` and Latin codes with `.ltr`.
- **Do** show photos contained on white with a drawn outline fallback, never a broken-image icon.
- **Do** keep phone tap targets at least 40-44px and four result rows in the 390x844 first viewport.

### Don't:
- **Don't** use green for anything but "original" (not in stock, not success, not cheapest).
- **Don't** use blue as a status or authenticity colour.
- **Don't** add shadows to resting surfaces.
- **Don't** add a second typeface, a gradient, or a tinted section wash.
- **Don't** blend original and copy into one "from" price.
- **Don't** use product photos as hero imagery or crop them.
