# Second-opinion review of the responsive work (PR #14, PR #16), 2026-12-22

Reviewer: independent agent session, read-only. No code was changed.
Method: I read the report, the changed components and all four screenshot folders. I then measured the live site
(https://lahim.hirasatech.ir, deploy of 2026-12-22) in Chrome. Pages loaded in same-origin iframes at fixed widths,
so container and media queries resolved exactly. I swept 7 routes x 10 widths (320, 360, 390, 600, 768, 900, 1024, 1180,
1440 and 1920 px), took targeted screenshots at 390, 768 and 1024 px, and ran one mobile Lighthouse pass on `/part/chip%3A555%3ADIP`.
Working files are in the session scratchpad and are not committed.

## 1. Verdict

**The site no longer breaks at any width. It does not yet use the width it has, so it is not finished.**

Verified as fixed:

- No page scrolls sideways on `/`, `/search?q=IRF3205`, `/search?q=ESP32&in_stock=1`, `/part/chip:555:DIP`, `/shops`,
  `/list?mode=paste` or `/how`, at any of the 10 widths (document `scrollWidth` equals the viewport width in all 70 cases).
- No container other than the category strip scrolls sideways. The round-1 defects are gone: the overlapping rows at
  768 and 1024, the cut-off buy buttons, the sideways shops table and the 580 px ESP32 page.
- Touch targets are 44 px at 390 px. At 768 px with touch emulation, the filter chips, footer links, buy buttons and
  gallery thumbs are also 44 px (`pointer: coarse` is honoured).
- Lighthouse mobile, part page: Accessibility 100, Best Practices 100. SEO 91 (no meta description).

Still wrong (measured):

| Page | Width | Problem | Numbers |
|---|---|---|---|
| Part page | 320 to 900 | The offers list starts 3 to 4 screens down. Above it, the calculator repeats the same shops and prices at qty 1. | Offers heading at y = 3043 px at 390 (3.6 screens). Calculator 1102 px tall at 390, 1186 px at 320. |
| Part page | 390 to 1023 | Offer cards ignore the available width. A 768 px tablet gets phone cards with 700 px-wide buy slabs. | Card height 189 to 231 px at 390, 600, 768 and 900 alike. Offers section 5346 px tall at 768, against 2460 px at 1024. |
| Part page | 1024 to about 1150 | The calculator falls back to phone cards on a laptop: its column is 445 px, below the `@lg` (32 rem = 512 px) switch. The price-spread card beside it ends about 420 px earlier, leaving a white hole. | Calculator 1047 px at 1024, 629 at 1180, 558 at 1440. |
| Search | 1024 to about 1150 | Rows get *worse* when the screen gets wider. At 1024 the filter sidebar appears and pushes the list below the 48 rem one-line switch. | 900 px: one-line rows, 106 px, 6 full rows above the fold. 1024 px: two-line rows, 166 px, 3 to 4 rows. |
| Part facts, facets, shops | all | Latin values (`555`, `DIP`, `SMD`, `TO-220`, shop domains) are left-aligned inside right-aligned RTL columns. They sit away from their labels and next to the neighbouring column's value. | `dd.ltr.text-start` resolves to `direction: ltr; text-align: start` = left. Measured on the part page at 390. |
| Search, ESP32 + in-stock | 320 to 390 | The phone contract (four full rows at 390x844) fails whenever a filter chip is active. The report already lists this as a known limit. | 3 full rows. |
| All pages with images | phones on 4G | The image proxy serves full-size shop originals for 45 to 64 px thumbnails. | ESP32 search: 20 images, 1.92 MB, against 168 KB of JS. One 45 px thumb on the part page is 474 KB (800x800). |

The first agent's claims hold as far as they go. "No overlap, no sideways scroll, 0 failed checks" is true. The audit
script checks for breakage, not for density or wasted space, so it could not see the problems above. The note that the
sticky header covers the section in `phone-calc-390.png` and `phone-spread-390.png` is correct: it is an element-screenshot
artifact.

## 2. The phone cards (calculator and offers)

### What the eye does today

Offer card at 390 (`phone-offers-top-390.png`, about 210 px each, 3.5 per screen):

1. The eye lands first on the **full-width tinted buy button**. It is the largest, highest-contrast shape on the card,
   and every card has one. Five identical "خرید" slabs in a column read as stripes, not as information.
2. Next comes the bold price at the start edge. Good.
3. The authenticity badge sits at the far end of the first line, opposite the shop name. On a 390 px card the eye has to
   cross the card to learn "original or copy". This is the second of the product's three questions, and it is the
   least visible thing on the card.
4. Stock and data age share one line: "موجود  ۳ روز پیش" reads as "in stock 3 days ago". It is a crawl age, not a
   stock date. Under glare, with one hand, a technician will misread it.

Calculator card at 390 (`phone-calc-390.png`, about 175 px each, 5 cards = 1102 px):

- At qty 1, "۱۰,۷۰۰" and "هر عدد ۱۰,۷۰۰" print the same number twice on every card.
- "دقیقاً همین تعداد" ("exactly this quantity") is the default note and appears on every card. It is noise until a pack or minimum applies.
- The filled blue rank-1 marker sits on an **unknown** (نامشخص) ECA offer at 10,100. The original at roboeq is 600 toman more.
  For the "original or copy?" question, the strongest highlight on the screen goes to the class the technician trusts least.
  This is not a violation of data-honesty §5: each card is labelled and nothing is blended. It is a hierarchy choice for
  the owner to make. One option is to rank inside each class, or to mark the cheapest original separately.
- The quick quantity presets (1, 10, 50, 100) are hidden below 640 px (`hidden sm:flex`). They are the most
  thumb-friendly control, and phones are where typing a number is slowest.

**The calculator and the offers list are the same list at qty 1.** On a phone this is the main problem, more than
any styling. The technician sees the hero (cheapest original, copy and unknown, with a buy button), then the calculator
(top 5 by total), then the spread, then the offers (all, by per-piece price). The same shops and prices appear three
times before the full list starts at 3.6 screens.

### Is a card per offer the right pattern?

No. A card per offer suits records with uneven, rich content. An offer has seven short, fixed fields that the user
compares down a column (price, class, stock). That is a row. The round-2 cards fixed the cramped grid in the owner's
screenshot by giving every field its own line. That fixes legibility, but it costs 2.5 times the height and breaks the
column scan.

Recommended: **one quantity-aware list with a compact two-line row**, and no separate calculator list.

```text
┌──────────────────────────────────────────────┐
│ قیمت در فروشگاه‌ها          تعداد [− ۱ +]    │  stepper and presets stay at the top
│ [۱][۱۰][۵۰][۱۰۰]   همه ۲۵ | اصل ۱۰ | کپی ۲   │  presets also on phones, class filter on the same block
├──────────────────────────────────────────────┤
│ ✓اصل  روبوایکیو · بهامد       ۱۰,۷۰۰ [خرید↗] │  line 1: badge first, shop, per-piece price, 44 px button
│ موجود · از ۵۰ عدد ۱۰,۴۰۰ · قیمت ۳ روز پیش    │  line 2: muted facts, only those that apply
├──────────────────────────────────────────────┤
│ ?نامشخص  فروشگاه ECA            ۱۰,۱۰۰ [خرید↗] │
│ موجود · از ۱۰۰ عدد ۹,۸۹۸ · قیمت ۳ روز پیش    │
├──────────────────────────────────────────────┤
│ ⧉کپی  الکتروهرتز                ۱۱,۸۷۱ [خرید↗] │
│ حداقل ۵۰ عدد · موجود · قیمت ۳ روز پیش         │
└──────────────────────────────────────────────┘
when qty > 1, the price cell becomes:  ۵۳۵,۰۰۰  (above)  هر عدد ۱۰,۷۰۰ (below, muted)
and the list re-sorts by total, using the existing quote() from web/src/lib/quote.ts.
```

- About 72 to 80 px per offer: 9 to 10 offers per screen, against 3.5 today.
- The badge goes first, on the start edge, where the eye begins each line. That is where "original or copy" belongs.
- The buy button is a fixed 7 rem button (it already exists as `OfferLink`) at the end of line 1. It is aligned in
  one column, which is easy to reach with a right thumb on the left half of a phone. It is no longer a banner.
- The datasheet link and the full shop title go into an expandable second level (tap the row body, or a `details`
  disclosure). The technician rarely needs them at the bench, and today they take two lines on every card.
- Flagged offers keep the struck price and the red marker. Their button stays neutral "مشاهده".
- The rank numbers go away. The sort order is the rank, and the "ارزان‌ترین" chip marks the first valid row.

A **bottom sheet** is the wrong tool here: it hides the list that is being compared. A **horizontally scrolling table**
is wrong too: on a 390 px screen it hides the buy column or the class column, which is exactly the round-1 defect.

## 3. Tablet (768 to 1023 px)

The tablet layout is the wrong call.

- At 768 to 1023 px, the offers section is a stack of phone cards (`offers-768.jpeg` in the scratchpad: buy slabs 700 px
  wide, an empty middle third on every card). The 6-column table needs about 900 px. The compact two-line row above fits
  anywhere from 320 px up. Use it from 0 to 1023 px, or give 768 to 1023 px a 4-column row (shop and class | price and
  tier | stock and age | button).
- The switch should follow the container, like the result rows do, not the `lg` viewport breakpoint. The offers table
  is full-width today, so the viewport and the container agree. They will stop agreeing the day a sidebar is added.
- Search rows: at 768 px the list is about 720 px wide and still two-line (166 px rows, 4 above the fold). The one-line
  switch at `@3xl` (48 rem = 768 px) is more conservative than it needs to be. The one-line row is identity + a 24 rem
  price strip. With a 20 to 21 rem strip, it fits from about 40 rem. That gives 768 px tablets and 1024 px laptops
  (list about 680 px) one-line rows, and fixes the 1024 regression in section 1 at the same time.
- Alternatively, keep the filter sidebar as a sheet until `xl` (1280 px). That is how the 900 px layout already works,
  and it gives the best density measured: 6 rows above the fold.

## 4. Best-practice check

**Container queries.** This is the right tool for rows that live in columns of varying width, and using it for the
result rows was the best decision in round 1. The thresholds, though, were chosen in rem without measuring the real
column widths at common devices. The two measured regressions (the calculator at 1024, the search rows at 1024) both
come from a threshold a few dozen pixels above the actual column width. Fix: list the real container widths in the
audit (search list at 1024 = about 680 px; calculator column at 1024 = 445 px) and choose thresholds below them.
Better still, design the narrow form to work up to the wide one, so that no threshold is fragile.

**The 1024 px table switch.** It is acceptable for the 6-column table. It is wrong as the only alternative to the
phone card (see section 3).

**Truncation with a title.** `title` does nothing on touch screens, which make up most of the traffic for this product.
On the ESP32 phone results, the single-line name "برد توسعه، تعداد پایه نامشخ…" cuts off exactly the fact that
separates two ESP32 boards. On phones, allow two lines (`line-clamp-2`) for the Persian name. Keep the part-number chip
at one line with an ellipsis: the full number is on the part page.

**Footer.** Two columns on phones is fine. The real problem is that the footer is the only way to reach "Shops" and
"How it works" on a phone (section 5).

**Category strip (1024 px and up).** It scrolls sideways (`scrollWidth` 1581 against 838 at 1024 px), with no fade,
arrow or other sign that more items exist. The last visible item is cut mid-word ("ترانزیستور، ماسفت و…" at the left
edge). Add an end fade (`mask-image`) on the left edge in RTL.

**RTL and bidi.**

- Defect: `className="ltr text-start"` on a *block* element makes `start` mean left. Instances:
  `web/src/app/part/[key]/page.tsx:225` (the part facts: `555` and `DIP` sit at the left edge of the right-hand column,
  so the line reads "۷ از ۷ فروشگاه  555"), `web/src/components/facet-panel.tsx:110` (`SMD` and `TO-220` sit next to
  the counts instead of next to their checkboxes, visible in `after-search-1024.png`), and `web/src/app/shops/page.tsx:76`
  (the shop domain). Fix: keep the block RTL and wrap the value in an inline `<bdi className="ltr">`, which is the
  `latin-text.tsx` pattern that already exists. Where an LTR block must truncate with an ellipsis, use the physical
  `text-right`.
- Good: part numbers inside Persian titles render correctly in every screenshot I checked ("آی سی تایمر NE555",
  "NE555P-copy").

**Persian digits.** All prices go through `formatToman`. Stock counts use `toFaDigits` without grouping, so
"۱۰۰۰۰ عدد موجود" appears next to grouped prices ("۱۵,۴۰۰"). Use `formatNumber` for stock (`offers-table.tsx`, stock cell).

**Offers table semantics on phones.** Below 1024 px the `thead` is `display: none` (`hidden lg:table-header-group`),
so the column headers leave the accessibility tree. Cells such as a bare "۱۰,۷۰۰" or "تک‌فروشی" are then read with no
"per piece, toman" context. The `tr` and `td` are also re-displayed as grid and block. Safari and VoiceOver are known
to drop table semantics in that case. I could not test VoiceOver. Lighthouse scored 100, but it does not check this.
Below 1024 px, render a list (`ul`/`li`), or keep the `thead` as `sr-only` rather than `hidden`.

**Locked foundation.** One rule contradicts itself. `design-system.md` line 24 says the brand blue is "actions only;
never a status", and line 35 allows blue for "cheapest". The filled blue rank-1 dot in the calculator is a status in
the action colour. It competes with the real primary button in the hero ("خرید ارزان‌ترین اصل از روبوایکیو"). If
the calculator list is removed (section 2), the dot goes with it. Either way, the rule text should pick one meaning.

## 5. What you should also have asked for

- **A phone path to "Shops" and "How it works".** Today only the footer reaches them, below 5,000 to 10,000 px of page.
  A change that stays inside the one-row header: turn the existing "my list" icon button into a menu button that opens
  a small sheet with "لیست من", "فروشگاه‌ها" and "روش کار". The number of header elements and the row height stay the
  same. This changes the locked shell, so it needs your approval.
- **Performance on 4G.** The real cost is images, not JS (1.92 MB of images against 168 KB of JS on a phone search).
  `/api/img` serves the shop's original file (800x800, up to 474 KB) for 45 to 64 px thumbnails, without `srcset`.
  Resizing once when the image is written to the cache (for example 96 px and 400 px WebP) would cut the search page
  payload by an estimated 85 to 90 %. This touches the bounded image proxy (L7, L9) on a 1 GB server, so it needs its own
  intent record and a timing measurement. Fonts: five Yekan Bakh weights load (400, 600, 700, 800, 900, 151 KB decoded).
  Three would do. HTML of the part page is 42 KB on the wire and 307 KB decoded (the RSC payload). I did not run a
  throttled LCP trace.
- **The part page order on phones.** Hero, then the offers list, then the spread and related parts. The page answers its
  three questions in the hero. The next thing the technician wants is the full list, not two summaries of it.
- **The BOM plan lines** (`phone-plan-390.png`). Each line takes about 200 px: name, badge, seller, "cheapest of N
  prices", total, per-piece (again the same number when qty is 1) and an icon-only buy button. The button differs from
  the "خرید" button everywhere else. The same two-line row pattern applies here, and so does the same redundancy cleanup.
- **The phone contract with filters.** Put the active-filter chips on the same row as the filter and sort buttons,
  or in a horizontally scrolling chip strip. That restores four rows at 390x844 when one filter is active.
- **Accessibility checks the audit does not make**: screen-reader table semantics (above), focus order after the
  calculator is merged, and VoiceOver and TalkBack runs. The audit already covers contrast, focus rings, reduced motion
  and target size. I did not re-run those beyond Lighthouse and my touch-target sweep.

## 6. Ranked changes (at most ten)

| # | What | Where | Why | Effort |
|---|---|---|---|---|
| 1 | Merge the calculator into the offers list: one stepper with presets (presets also on phones) above a list that re-sorts by total for N and shows the total and per-piece price. Remove the separate top-5 calculator list. | `quantity-calculator.tsx`, `offers-table.tsx`, `app/part/[key]/page.tsx`; reuse `lib/quote.ts` | The same list appears twice on phones. The offers list starts 3.6 screens down. | Medium |
| 2 | Replace the offer card with a compact two-line row below 1024 px (badge, shop, price, 7 rem buy button; then facts). Datasheet and full title go behind a disclosure. | `offers-table.tsx` (`OfferRow`) | About 75 px instead of 189 to 231 px per offer: 9 or more per screen instead of 3.5. Fixes the 700 px buy slabs on tablets. | Medium |
| 3 | Lower the one-line switch for search rows to about 40 rem, with a 20 to 21 rem price strip, or keep the filter sidebar as a sheet until 1280 px. | `part-row.tsx`, `search/page.tsx` | At 1024 px rows are 166 px with 3 to 4 above the fold, against 106 px and 6 at 900 px. | Small |
| 4 | Stop the calculator falling back to phone cards on laptops: switch at the measured column width (below 445 px), or let it span the full width at `lg`. Not needed if #1 lands. | `quantity-calculator.tsx`, part page grid | 1047 px tall on a 1024 laptop, next to a 420 px white hole. | Small |
| 5 | Fix `ltr text-start` on block elements: inline `<bdi className="ltr">` inside an RTL block; physical `text-right` where an LTR block must truncate. | `app/part/[key]/page.tsx:225`, `facet-panel.tsx:110`, `app/shops/page.tsx:76` | Latin values drift away from their labels and read as part of the neighbouring value. | Small |
| 6 | Resize images once when the proxy caches them (two sizes, WebP), and serve the small size to thumbnails. | `partscan/api/app.py` (`/api/img`), `part-image.tsx` | 1.92 MB of images for one phone search on 4G. Needs an intent record (L7, L9). | Medium |
| 7 | Phone header menu: the "my list" button opens a sheet with My list, Shops and How it works. | `web/src/components/site-header.tsx` | Today only the footer reaches those pages. Needs approval: locked shell. | Medium |
| 8 | Make the phone offers list readable by screen readers: a `ul` below 1024 px, or an `sr-only` (not `hidden`) `thead`, with labels on the price and terms cells. | `offers-table.tsx` | The headers are `display: none` below 1024 px, so prices are read without context. | Small |
| 9 | Copy cleanup on the rows: "موجود · قیمت ۳ روز پیش" instead of "موجود ۳ روز پیش"; hide "هر عدد" when qty is 1; hide the default notes "دقیقاً همین تعداد" and "تک‌فروشی", showing only exceptions (minimum, pack); group stock counts with `formatNumber`. Allow 2 lines for Persian names on phones. | `offers-table.tsx`, `quantity-calculator.tsx`, `part-row.tsx` / `part-name.tsx` | Removes misreadings and repeated numbers; keeps the distinguishing words of long names. | Small |
| 10 | BOM plan lines: the same two-line row with the standard `OfferLink` "خرید" button instead of the icon-only button. | `web/src/components/bom-tool.tsx` | About 200 px per line now; inconsistent buy control. | Medium |

Also worth doing (smaller): an end fade on the category strip; filter chips on the same row as filter and sort, for
the four-rows contract; trim Yekan Bakh to three weights; resolve the blue "action vs cheapest" sentence in `design-system.md`.

## 7. What I could not verify

- VoiceOver and TalkBack behaviour of the re-displayed table (Safari and iOS not available here).
- A throttled 4G LCP and INP trace. The payload figures above are measured; the 85 to 90 % saving is an estimate.
- Focus order and focus visibility, by keyboard, on the new cards. Lighthouse found no failure, but I did not tab through them.
- Real devices. All measurements come from Chrome emulation, using same-origin iframes and DevTools device emulation.
- `/bom` with an uploaded file, the 404 page and the error boundary at the new widths. I did not sweep them.
