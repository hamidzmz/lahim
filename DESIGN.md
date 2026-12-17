---
name: لحیم (Lahim)
description: Part-number search for electronic components across Iranian shops, read like a reel label.
colors:
  ground: "#eef1f4"
  label: "#ffffff"
  shell: "#111827"
  shell-2: "#1f2937"
  shell-ink: "#f9fafb"
  shell-muted: "#c3cad3"
  ink: "#111827"
  ink-2: "#374151"
  ink-3: "#4b5563"
  line: "#d5dbe1"
  line-strong: "#9aa4af"
  orig: "#0f7b5f"
  orig-tint: "#e6f3ee"
  copy: "#b45309"
  copy-tint: "#fcf0e2"
  unk: "#4b5563"
  unk-tint: "#eceff2"
  flag: "#b42318"
  flag-tint: "#fdecea"
  link: "#1d4ed8"
typography:
  display:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "clamp(1.75rem, 4.6vw, 2.75rem)"
    fontWeight: 900
    lineHeight: 1.35
  part-number:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "clamp(1.75rem, 6vw, 2.75rem)"
    fontWeight: 800
    lineHeight: 1.25
    letterSpacing: "0.01em"
    fontFeature: "\"tnum\" 1"
  headline:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 800
    lineHeight: 1.4
  title:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "1rem"
    fontWeight: 700
    lineHeight: 1.8
  price:
    fontFamily: "YekanBakh, Tahoma, ui-sans-serif, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 800
    lineHeight: 1.5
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
  tag: "4px"
  label: "6px"
  control: "8px"
  sheet: "16px"
  pill: "9999px"
spacing:
  gutter: "16px"
  row-pad: "12px"
  card-pad: "16px"
  panel-pad: "24px"
  grid-gap: "12px"
  section-gap: "48px"
  container: "1280px"
components:
  part-number:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.label}"
    typography: "{typography.part-number}"
    rounded: "{rounded.tag}"
    padding: "2px 10px"
  price-field-orig:
    backgroundColor: "{colors.orig-tint}"
    textColor: "{colors.ink}"
    typography: "{typography.price}"
    rounded: "{rounded.label}"
  price-band-orig:
    backgroundColor: "{colors.orig}"
    textColor: "{colors.label}"
    typography: "{typography.label}"
    padding: "0 8px"
  price-field-copy:
    backgroundColor: "{colors.copy-tint}"
    textColor: "{colors.ink}"
    typography: "{typography.price}"
    rounded: "{rounded.label}"
  price-band-copy:
    backgroundColor: "{colors.copy}"
    textColor: "{colors.label}"
    typography: "{typography.label}"
    padding: "0 8px"
  price-field-unk:
    backgroundColor: "{colors.unk-tint}"
    textColor: "{colors.ink}"
    typography: "{typography.price}"
    rounded: "{rounded.label}"
  price-band-unk:
    backgroundColor: "{colors.unk}"
    textColor: "{colors.label}"
    typography: "{typography.label}"
    padding: "0 8px"
  label-row:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink}"
    rounded: "{rounded.label}"
    padding: "12px"
  part-card:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink}"
    rounded: "{rounded.label}"
    padding: "12px"
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.label}"
    typography: "{typography.title}"
    rounded: "{rounded.control}"
    padding: "0 20px"
    height: "48px"
  button-primary-hover:
    backgroundColor: "{colors.shell-2}"
  button-outline:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink}"
    typography: "{typography.title}"
    rounded: "{rounded.control}"
    padding: "0 16px"
    height: "44px"
  button-outline-hover:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.label}"
  search-field:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.control}"
    height: "44px"
  search-field-hero:
    height: "56px"
  chip-filter:
    backgroundColor: "{colors.label}"
    textColor: "{colors.ink-2}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.pill}"
    padding: "0 14px"
    height: "40px"
  chip-filter-selected:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.label}"
  facet-option:
    textColor: "{colors.ink-2}"
    typography: "{typography.body-sm}"
    rounded: "{rounded.tag}"
    padding: "0 8px"
    height: "40px"
  facet-option-selected:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.label}"
  shell-bar:
    backgroundColor: "{colors.shell}"
    textColor: "{colors.shell-ink}"
    padding: "10px 16px"
---

# Design System: لحیم (Lahim)

## Overview

**Creative North Star: "The Reel Label"**

Every part is identified the way its reel or parts-bin drawer is: a white label on a cool grey bench. The part number sits in a black block in bold Latin, the facts are small captions over values separated by hairlines, and authenticity is announced by colour before a word is read: a green band for original, an amber-brown band for copy, a slate band for unknown. A dark slate shell bar carries the wordmark, the search field and the tools; everything below it is label stock.

The system is dense and utilitarian, built for a technician at the bench on a phone: five or more label rows per phone viewport, large tap targets (40-48px), tabular figures for every price that gets compared, and Persian right-to-left text with Latin part numbers isolated left-to-right inside it. Decoration is refused; the only colour on a screen is information (authenticity, a flagged price) or the black of identity and action. Product photos are evidence, shown small on white inside a bordered square, never as hero imagery.

**Key Characteristics:**
- Cool grey ground, white label surfaces, slate shell bar; no other surface colours.
- The black part-number block is the identity on every surface (rows, tiles, part header, lists, BOM lines).
- Authenticity is colour: a full-width coloured band across the top of each price field.
- Black is the action colour; blue exists only as the focus ring.
- Flat at rest: 1px borders define surfaces; a soft shadow appears only when a linked row or tile is hovered, or for floating overlays.
- Tabular, lining figures for all compared numbers; Persian digits in prose and prices.

## Colors

A near-monochrome slate-and-grey label palette with three authenticity colours and one alarm red; colour carries meaning, never mood.

### Primary
- **Label Black** (ink): the part-number block, primary buttons, selected chips and facet options, the "cheapest" tag, headline text. Black is both identity and action.
- **Slate Shell** (shell) and **Shell Hover** (shell-2): the sticky header bar, the home hero band, the evidence panel, and the dark state of hover on primary buttons. Text on the shell uses **Shell Ink** (shell-ink) and **Shell Muted** (shell-muted) for secondary lines.

### Secondary (authenticity)
- **Original Green** (orig) over **Original Tint** (orig-tint): the "اصل" band and its price field body, the original chip in the offers table, the original dot in the price spread, and the "added" confirmation text.
- **Copy Amber** (copy) over **Copy Tint** (copy-tint): the "کپی" band, chip and dot. Darkened from a brighter orange so white band text stays above 5:1.
- **Unknown Slate** (unk) over **Unknown Tint** (unk-tint): the "اصالت نامشخص" band. In the offers table the unknown chip is the tint with a strong-line ring and ink-2 text rather than a solid band.

### Tertiary
- **Flag Red** (flag), **Flag Tint** (flag-tint): only for a price we do not trust: struck-through price, the warning count on a row, the hollow ring in the price spread.
- **Focus Blue** (link): the 2px focus outline and the search field's focus ring. Never text, links, fills or icons.

### Neutral
- **Bench Grey** (ground): page background, hover fill for list options and menu items, table header fill, out-of-stock row wash.
- **Label White** (label): every card, row, table, panel, popover and sheet.
- **Ink 2** (ink-2): secondary text (10:1 on white). **Ink 3** (ink-3): captions, metadata, placeholders (7.5:1 on white).
- **Hairline** (line): every surface border and divider. **Strong Line** (line-strong): control borders, hovered row borders, scale axis, scrollbar thumb.

### Named Rules
**The Colour Is Data Rule.** Green, amber, slate and red appear only where they state authenticity or a price flag. No decorative accent, gradient or tinted section background exists.

**The Blue Is Focus Rule.** Focus Blue is reserved for the keyboard focus ring. Links are ink with an underline; actions are black.

**The Band Not Bar Rule.** Authenticity is a full-width band across the top of the price field, never a one-sided edge stripe.

## Typography

**Display Font:** Yekan Bakh (with Tahoma, ui-sans-serif fallback)
**Body Font:** Yekan Bakh (same family)

**Character:** One self-hosted Persian sans in five weights (400, 600, 700, 800, 900; no 500 exists). Hierarchy comes from weight jumps, not from a second family: 900 for display and the wordmark, 800 for part numbers, prices and section heads, 700 for titles and band labels, 400 for body.

### Hierarchy
- **Display** (900, clamp(1.75rem, 4.6vw, 2.75rem), 1.35): the home hero headline only.
- **Part Number** (800, clamp up to 2.75rem on the part page, 1.125rem in rows, 0.9375rem in tiles; tabular, left-to-right): the black identity block.
- **Headline** (800, 1.25rem): section heads ("offers", "categories"); 1.125rem for panel heads.
- **Title** (700, 1rem, 1.8): part descriptions beside the block, shop names, button text.
- **Price** (800, 1.125rem in rows, 1.5rem on the part page; tabular): per-piece toman values, with "تومان" in 0.8125rem 600 ink-3 beside them.
- **Body** (400, 1rem, 1.8; 0.9375rem / 1.7 for dense UI): running text, capped near 60ch.
- **Label** (700 for band and facet-group captions, 400 for metadata; 0.8125rem, 1.6): field captions over values, band names, counts.

### Named Rules
**The Tabular Figures Rule.** Every number that is compared (prices, counts, stats) uses tabular lining figures so columns line up.

**The Isolated Latin Rule.** Part numbers, packages and URLs are isolated left-to-right inside right-to-left text; they are never translated or mirrored.

## Layout

A single centred container of 1280px with a 16px side gutter at every width. The header is sticky and wraps on small screens: wordmark and tools on the first line, the full-width search field on the second; from 1024px everything sits on one line with a category menu.

Search results: a facet column beside the result list on wide screens; on phones the facets move into a bottom sheet behind a "فیلترها" button with an active-count badge. Result rows are a two-column grid on phones (photo, then identity above a two-up price pair) and a four-column row from 640px (photo, identity, price pair capped at 22rem, chevron). Part page: one bordered label panel holding gallery, identity and facts, and a price-decision column capped at 24rem, divided by a hairline; on phones the order becomes photo and name, price decision, then facts. Tile grids (categories, popular parts) step 2, 3, 4, 6 columns with a 12px gap.

Spacing rhythm: 8-12px inside rows and fields, 16-24px panel padding, 40-48px between home sections. Tap targets are at least 40px, primary actions 44-48px.

## Elevation & Depth

Flat by default. Surfaces separate from the ground by a 1px hairline border and the white-on-grey value step, not by shadow. Shadow is a response to state (hover on a linked row or tile, which also lifts it 1px and strengthens its border) or marks something floating above the page (suggestion list, category menu, bottom sheet). The shell bar is set off by a 1px light inner line.

### Shadow Vocabulary
- **Label Lift** (`box-shadow: 0 1px 2px rgb(17 24 39 / 0.06), 0 4px 12px -6px rgb(17 24 39 / 0.12)`): hover on linked result rows, part tiles and category tiles.
- **Popover** (`box-shadow: 0 12px 32px -12px rgb(17 24 39 / 0.35)`): search suggestions; the category menu uses the deeper `0 16px 40px -16px rgb(17 24 39 / 0.45)`.
- **Sheet** (`box-shadow: 0 -12px 40px -12px rgb(0 0 0 / 0.4)`): the phone filter sheet over a 40% black scrim.

### Named Rules
**The Flat-At-Rest Rule.** No resting surface casts a shadow. A shadow means "this is linked and you are on it" or "this floats".

## Shapes

Small, near-square corners that read as cut label stock: 4px on the part-number block, package tags and authenticity chips; 6px on every label surface (rows, tiles, price fields, panels, photo squares, popovers); 8px on controls (search field, buttons, selects, steppers). Two deliberate exceptions: pills (fully rounded) for toggle chips, example-query chips and count badges, and a 16px top radius on the phone bottom sheet. Price fields clip their band inside the 6px corner. Product photos are contained (object-fit: contain, 4px inset) in a bordered white square, never cropped or bled.

## Components

### Part Number Block
The signature. Black fill, white extra-bold Latin, 4px corners, isolated left-to-right and marked untranslatable. Three sizes: small in tiles, medium in rows and lists, large (fluid up to 2.75rem) as the part page heading. Persian description sits beside it in ink.

### Price Field
A label field per authenticity class. A full-width band (0.8125rem bold white text on orig, copy or unk) sits over a tinted body holding the tabular price and "تومان"; an optional caption (the shop) follows in ink-3. The border takes the band colour. With no offer in that class it collapses to one quiet white line ("اصل … ندارد") with a hairline border. Two sizes: rows (1.125rem price) and the part page (1.5rem).

### Label Row (search result)
A white 6px-cornered link with a hairline border: product photo square, part number block plus package tag and in-stock count (with a red warning count if any prices are flagged), then the original and copy price fields side by side on one scale, then a chevron. Hover: Label Lift, 1px raise, strong border, chevron nudges toward reading direction (200ms, expo-out).

### Part Card (tile)
Same material as the row, stacked: centred photo, small part-number block and description, then a hairline-topped footer with shop count and the lowest trusted price. Same hover as the row.

### Buttons
- **Primary:** black fill, white bold text, 8px corners, 48px tall for the click-out ("خرید ارزان‌ترین اصل از …") and the list call to action. Hover to shell-2, active to pure black.
- **Outline:** 1px ink border, ink text, 44px (40px in tables); hover fills ink with white text. Used for "add to list" and the per-offer shop link.
- **Quiet:** strong-line border, ink-2 text, 40px, hover border and text to ink (datasheet, package variants).

### Chips
- **Toggle chips** (offers authenticity filter): pill, 40px, strong-line border on white with ink-2 text; selected is ink fill with white text. Counts ride inside in tabular figures.
- **Authenticity chips** (offers table): 4px corners, solid orig or copy with white text; unknown is tint with a ring.
- **Example chips** (home hero, on the shell): pill outline in 25% white, hover full white border with a 10% white wash.

### Inputs / Fields
- **Search field:** white, 8px corners, 1px strong-line ring, magnifier at the start, a "/" shortcut hint on wide screens and a joined black submit button at the end. 44px in the header, 56px in the home hero. Focus: the ring becomes 2px Focus Blue. Suggestions open as a combobox list below (Popover shadow): photo square, bold Latin code, description, shop count and lowest price; the active option fills with ground.
- **Select, stepper, textarea:** strong-line border, 8px corners, 40px tall, white fill.

### Navigation
The slate shell bar is sticky: wordmark (a solder-pad mark plus "لحیم" in 900) at the start, category menu (a disclosure that opens a two-column white popover), search, then "فروشگاه‌ها" and the "لیست من" badge (a white pill count). Shell items are 44px with an 8px-cornered shell-2 hover. Breadcrumbs and back links are ink-3/ink-2 text that darkens to ink on hover. The footer repeats categories, shops and project links as plain lists.

### Facet Panel
Grouped option lists under bold 0.8125rem ink-3 captions. Each option is a 40px row with a 16px square checkbox (3px corners), label and count; hover fills ground. Selected options invert: ink fill, white bold text, white checkbox with an ink tick.

### Price Spread
A log-scale strip chart of every in-stock offer on one axis running right to left (cheapest on the right): 12px dots filled orig, copy or unk with a white ring, flagged prices drawn hollow with a 2px flag-red ring, an ink median tick, min and max in tabular figures below, and a legend of small dots.

### Offers Table
A white bordered table with a ground-filled header row in 0.8125rem ink-3. On phones each row reflows into a two-column grid card. The trusted cheapest price carries a small black "ارزان‌ترین" tag; a flagged price is struck through in flag red with a warning line beneath; out-of-stock rows are washed with ground.

## Do's and Don'ts

### Do:
- **Do** open every part with the black part-number block (ink fill, white 800-weight Latin, 4px corners).
- **Do** show original and copy prices as separate price fields with their coloured bands, side by side on one scale.
- **Do** keep every surface white on the grey ground with a 1px hairline (line) border and a 6px corner.
- **Do** use black for actions: primary buttons are ink fill, secondary actions are ink outline.
- **Do** render compared numbers in tabular lining figures and Latin codes isolated left-to-right.
- **Do** show product photos contained on white inside a bordered square beside the label, and fall back to the package name, never a broken-image icon.
- **Do** keep tap targets at least 40px and primary actions 44-48px.

### Don't:
- **Don't** add an accent colour; green, amber, slate and red mean authenticity and flags only.
- **Don't** use blue for links, buttons or icons; it is the focus ring.
- **Don't** mark authenticity with a one-sided edge stripe; use the full-width band across the top of the field.
- **Don't** add shadows to resting surfaces; shadow is hover on linked rows and tiles, or a floating overlay.
- **Don't** blend original and copy into one "from" price, or show a flagged price as cheapest; strike it through in flag red.
- **Don't** use product photos as hero imagery or crop them to fill a card.
- **Don't** introduce a second typeface; hierarchy comes from Yekan Bakh's weights.
