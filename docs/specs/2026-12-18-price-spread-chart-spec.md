# Technical Specification: Price spread chart (پراکندگی قیمت هر عدد)

- **Document ID**: SPEC-20261218-PRICE-SPREAD-CHART
- **Date**: 2026-12-18
- **Author**: Claude (agent), for the Product Owner
- **Status**: Design validated by the owner on 2026-12-18 (recommended options); not implemented
- **Target Branch**: `feat/price-spread-chart`
- **Intent Reference**: `docs/intent/2026-12-18-price-spread-chart.md`

---

## 1. Summary and Scope

- **Summary**: replace the hand-drawn strip in `price-spread.tsx` with a **lane dot plot**: one horizontal lane per authenticity class (original, copy, unknown), one dot per in-stock offer on a shared per-piece price axis, a thin trusted-range bar and a median tick per lane, the cheapest trusted offer labeled in each lane, suspicious (flagged) offers in their own muted lane outside the trusted range. Built with the shadcn chart component (Recharts) so it matches the ParsPardaz platforms. Every dot is reachable by mouse, touch and keyboard, shows a tooltip, and links to its row in the offers table.
- **Goals**:
  1. Show the whole distribution without hiding offers, per class, so the answer to "is the cheapest price trustworthy?" is visible.
  2. Remove the class blending that exists today (one median, one ratio sentence across all classes).
  3. Make the chart accessible and operable on a phone.
  4. Keep the cost small and measured.
- **Non-goals**: price over time (no history exists), forecasts, buy-time advice, a category-level histogram, API or data changes, changing how offers are grouped, flagged or classified.

---

## 2. Research Findings and What Each Decides

Research was done on 2026-12-18 with web searches, the dataviz skill's reference files, and a direct look at Torob in the built-in browser.

| Source | Finding | Decision here |
|---|---|---|
| [Domo, strip plot](https://www.domo.com/learn/charts/strip-plot) and [ThoughtSpot, strip chart guide](https://www.thoughtspot.com/data-trends/data-visualization/strip-chart-guide) | A strip chart is a one-dimensional dot plot; it shows every value and suits smaller data sets, and it clutters as data grows or categories pass about six. | A part page has roughly 3 to 80 in-stock offers and 3 classes, so a strip (dot) plot is the right base form. |
| [Domo, density plots](https://www.domo.com/learn/charts/density-plots) | Density curves can be noisy and misleading with very small samples; a strip plot is more honest. | No violin, density or smoothed area. Dots only. |
| [Baymard, price per unit](https://baymard.com/research-articles/price-per-unit) | Show the unit price next to the package price; many sites fail to. | The chart's value is always the per-piece price (`unit_price_toman`), as the product already states. The tooltip shows pack size and minimum order when they are not 1. |
| [Baymard, slider interfaces](https://baymard.com/research-articles/slider-interfaces) | On linear price sliders a large share of the width can control a tiny share of products; dual-handle sliders are misread; typed values help. | Use a logarithmic axis when prices span a wide range (rule in section 3.2). No range slider on the chart; filtering stays in the offers table. |
| [Google, Flights price help](https://support.google.com/travel/answer/7664728) | Cheapest options are highlighted and judged relative to the lowest-priced option and the number of options; "Best" and "Cheapest" are separate, explicit views. | Label the cheapest trusted offer in each lane, and keep authenticity classes explicit instead of one blended "cheapest". |
| Torob (inspected 2026-12-18, search "lm2596" and one product page) | The result list shows one "from" price per product ("از ۱۴۶٫۰۰۰ تومان در ۹۹ فروشگاه"). The product page lists sellers in price order with an "ارزان‌ترین" tag and a collapsed section "لیست تغییرات قیمت" (price changes over time). No price distribution chart was found. I could not see inside the collapsed price-change section. | Torob's chart is a time series; Lahim has a single snapshot and answers a different question (spread across shops and classes). A per-class distribution is a differentiator. Digikala was not inspected. |
| dataviz skill (`choosing-a-form`, `interaction`, `anti-patterns`) | Pick the form by the data's job; thin marks, 2px surface ring on overlapping marks; hit targets at least 24px (nearest-point layer for dense scatter); tooltip values lead, labels follow; a table view always exists; no dual axis; status colors reserved. | Applied in section 3. The offers table is the table view. |
| [shadcn chart docs](https://ui.shadcn.com/docs/components/radix/chart) | The chart component wraps Recharts; `ChartContainer` needs a height so it can measure; `ChartTooltip` with `ChartTooltipContent` provides tooltips; an `accessibilityLayer` prop exists (shown on a bar chart; support on a scatter chart is unconfirmed). | Use shadcn chart over Recharts `ScatterChart`. Verify keyboard behavior in a prototype; fall back to our own roving-focus layer if the built-in one does not cover scatter points. |

---

## 3. Design

### 3.1 Form and layout

```text
 قیمت هر عدد (تومان)                                 ارزان‌ترین معتبر          گران‌ترین معتبر
  ┌──────────────────────────────────────────────────────────────────────────────────────────┐
  │ اصل      ●  ● ●●   ●        ▮━━━━━━━━━━━━━━━━━━|━━━━━━━━━━━━━━▮     ● (۴ برابر ارزان‌ترین)  │  lane: original
  │ کپی         ●●●   ●  ●                                                                   │  lane: copy
  │ نامشخص   ●●  ●                                                                           │  lane: unknown
  │ مشکوک    ○     ○                                                          ○              │  lane: flagged (hollow, red ring)
  └──────────────────────────────────────────────────────────────────────────────────────────┘
        ۵۰٬۰۰۰        ۱۰۰٬۰۰۰        ۲۰۰٬۰۰۰        ۵۰۰٬۰۰۰   (axis, mirrored for RTL: cheapest at the start side)
```

- **Lanes** in the same order the price fields use: original, copy, unknown; a fourth muted lane for flagged offers. A lane with no offers is omitted (not drawn empty); if only one class exists, the chart is one lane plus the flagged lane if any.
- **Dots**: 10px circle, 2px surface ring, class color from the existing tokens (`--color-orig`, `--color-copy`, `--color-unk`). Class is also carried by lane position and the lane label, so color is never the only signal. Flagged dots are hollow with a `--color-flag` ring.
- **Overlap**: dots at (nearly) equal prices are dodged vertically inside the lane by a deterministic algorithm (a beeswarm on the log axis) so none hides another; a lane grows to at most 3 dodge rows and beyond that stacks tighter, never over 72px.
- **Trusted range**: a 4px bar from the cheapest to the most expensive trusted offer in the lane, with a median tick (per lane). The range and median never include flagged offers.
- **Cheapest label**: the cheapest trusted dot in each lane gets a ring and a direct label "شروع از ۴۱٬۴۰۰" with the shop name; only one direct label per lane (selective labeling).
- **Summary line** above the chart, per class and without blending: "اصل: از ۴۱٬۴۰۰ تا ۲۲۰٬۰۰۰ تومان، میانه ۷۰٬۰۰۰ (۱۴ پیشنهاد)". It replaces today's "N times" sentence, which mixed classes. A ratio may be shown only inside one class.
- **Caption**: "قیمت‌ها در زمان بررسی، {formatDate(lastSeen)}؛ فقط پیشنهادهای موجود" (L2).
- **Legend**: three status badges (the family badge style) plus a hollow-dot key for "قیمت مشکوک". A legend is always present for two or more series.
- **Empty and small states**: fewer than three in-stock dots, or a price ratio below 1.05 (today's rule): do not draw the chart; the price fields and the offers table carry the information, and a one-line text states the single price or range.

### 3.2 Axis

- Value: per-piece price in toman (`unit_price_toman`). Unit "تومان" is printed once in the axis title.
- **Scale rule**: logarithmic when (highest trusted price) / (lowest trusted price) is at least 5; otherwise linear. When logarithmic, the axis title says "مقیاس لگاریتمی" in small text so it is not a hidden trick.
- **Ticks**: "1-2-5" steps (50k, 100k, 200k, 500k, ...), 3 to 4 ticks on a phone, up to 6 on desktop; Persian digits and thousands separators through the shared helpers; a new `formatTickToman` (EXTEND) uses compact forms such as "۱۰۰ هزار" above 100k and "۱٫۲ میلیون" above one million, consistent with `formatTomanShort`.
- **Direction**: the axis runs right to left like the page (lowest price at the inline start). Recharts `XAxis` with `reversed` and `orientation` set; the plot is not mirrored as an image, so digits stay readable.
- No second axis. Never dual-axis (anti-pattern in the dataviz skill).

### 3.3 Interaction

- **Hover and focus tooltip** (shadcn `ChartTooltipContent`, customized): the price leads (per piece, bold, tabular), then shop name and seller (seller in a left-to-right isolate), then a status badge for the class, then only the facts that differ from the default: pack size when above 1 ("بسته ۱۰ تایی"), minimum order when above 1, stock quantity when known, and the age of the crawl ("۲۱ ساعت پیش"). A flagged dot's tooltip states the Persian reason from `PRICE_FLAG_TEXT`. No scores or confidence words.
- **Hit target**: each dot has a transparent circle of at least 24px (44px on coarse pointers) so a 10px mark is reachable; nearest-point selection covers dense areas.
- **Keyboard**: the chart is one tab stop (`role="group"` with an `aria-label` and a short description); inside it, arrow keys move between dots in ascending price order within a lane, Up/Down moves between lanes, Home/End jump to the cheapest and the dearest, Enter or Space selects, Escape clears. Focus shows the same tooltip as hover. If Recharts' `accessibilityLayer` does not provide this for scatter points, a small roving-tabindex layer replaces it (decided in the prototype).
- **Link to the table**: selecting a dot (click, tap, Enter) scrolls the matching row in the offers table into view (`scroll-margin-top` for the sticky header), highlights it for the session until another selection or Escape, and moves focus to the row's buy link. If the offers table filter hides that row, the filter is set to "همه" first. Conversely, when the table filter is set to one class, the other lanes dim (not hide) so the two views agree.
- **Motion**: only a 150ms tooltip fade; no entrance animation; nothing under `prefers-reduced-motion`.

### 3.4 Responsive

- Desktop 1440: lanes labeled at the inline start, plot width fills the card, axis labels up to 6.
- Tablet 768: same, 4 to 5 ticks.
- Phone 390: the lane label sits above its lane (not beside it) so the plot keeps the full 358px width; 3 to 4 ticks; dots stay 10px; tooltips appear above the dot, clamped to the viewport, and the selected dot's details are also written under the chart as a text card (tap targets are small, so the card is the touch-friendly readout). Chart height about 200px, never more than 240px, with a reserved height to avoid layout shift.

### 3.5 Color and accessibility

- Marks use the existing authenticity tokens. Run `node scripts/validate_palette.js` from the dataviz skill on the three class colors against the card surface; record the result in the verification evidence. Non-text contrast of each dot against the surface must be at least 3:1.
- Text uses ink tokens, never the series color; axis ticks `ink-3`; grid hairline `line`; no gradients, no shadows on marks beyond the 2px surface ring.
- The chart container has `role="group"` and an accessible name and description; the per-class summary line and the offers table are the text and table equivalents.
- A `<noscript>` and server-rendered summary lines render without JavaScript so the information is present before hydration.

---

## 4. Contracts

### 4.1 Storage, API
- None. All data comes from the existing part endpoint (`GET /api/parts/{key}`).

### 4.2 Web
- **Files**: `web/src/components/price-spread.tsx` (rewritten as a thin client component), `web/src/components/ui/chart.tsx` (shadcn wrapper), `web/src/lib/spread-layout.ts` (pure functions), `web/src/lib/format.ts` (`formatTickToman`), `web/src/components/offers-table.tsx` (row ids, highlight, filter sync), `web/components.json` (shadcn config, RTL on).
- **`layoutSpread(offers, { width, scale })`** (pure): returns lanes, each with trusted min, median, max, the cheapest trusted offer, and dots with `x`, `lane`, `dodge` offsets and `flagged`; also the tick values. No DOM access, so it is unit-testable.
- **Dependencies**: `recharts` (pinned after checking the latest stable release and advisories on the day of implementation); `vitest` as a dev dependency if the owner approves a JavaScript test runner (open decision Q2).
- **Loading**: the chart is a client component loaded with `next/dynamic` below the fold, with a fixed-height skeleton (no spinner) so the page does not shift.
- **Bundle budget**: record `/part/[key]` first-load JS before and after (today 172 kB). Budget: no more than +15 kB in the initial load, with the chart chunk loaded on idle or on scroll and at most 120 kB gzipped. If the budget fails, fall back to option B in section 7.

---

## 5. Invariant and Governance Impact

### 5.1 Product invariants (L1–L12)
- **L1**: not touched.
- **L2**: per-lane statistics only; no blended median or ratio; flagged offers never inside the trusted range and never labeled cheapest; caption states crawl date and "in stock only"; no confidence words.
- **L3**: not touched (the highlighted row is session state, not a URL parameter; the spec could add `#offer-<id>` later).
- **L4**: Persian digits and tick labels through `format.ts`; Latin seller names isolated; mirrored axis; Yekan Bakh only (chart text inherits the page font, no chart-library font).
- **L5, L6, L7, L8**: not touched.
- **L9**: shop and seller strings rendered as text nodes only.
- **L10**: contrast, keyboard, table equivalent, reduced motion, phone readout card, reserved height.
- **L11**: not touched.
- **L12**: see section 6.

### 5.2 SDLC governance
- **S1–S4**: no shop contact, no secrets, no test changes, no deploy change.
- **S5**: this document is step two of the chain; step three is the plan entry; implementation waits for the owner's approval.

---

## 6. Verification and Test Matrix

| Level | Scope | Command or check | Acceptance criterion |
|---|---|---|---|
| Unit | `layoutSpread`, tick choice, per-lane median and range, dodge | vitest (if approved) | Flagged never in range; median per lane; no two dots overlap within a lane after dodge; ticks are 1-2-5 values; same input gives the same output |
| Python | Whole suite | `.venv/Scripts/python -m pytest` | Unchanged, all pass |
| Lint, types, build | Web | `npm run lint`, `npx tsc --noEmit`, `npm run build` | Exit 0; first-load JS delta recorded and within budget |
| Palette | Class colors | dataviz `validate_palette.js` | Recorded; marks at least 3:1 against the surface |
| Browser audit (new checks in `scripts/ui-ux-audit.mjs`) | `/part/chip%3A7805%3ATO-220` and one single-class part and one part with fewer than three dots | at 390, 768, 1440 | Chart renders non-empty with reserved height; lane dot counts equal in-stock offer counts per class in the table; flagged dots equal flagged rows; hover and focus show the tooltip with a price first; keyboard moves between dots; Enter scrolls to and highlights the row; no horizontal overflow; no console errors; the chart region is absent, with a text line, when fewer than three dots |
| Independent | Verifier agent | `.claude/agents/verifier.md` | PASS with measured numbers |

---

## 7. Options Considered

- **A (recommended): shadcn chart on Recharts `ScatterChart`**. Matches the platforms and the owner's request, gives tooltips, responsive sizing and a maintained base; cost is a dependency and bundle size; Recharts has no beeswarm, so the dodge is ours (pure function).
- **B (fallback): hand-built SVG** like today but with the new layout function, ticks, per-lane statistics and keyboard layer. Zero dependency and server-rendered, but more code to maintain and not "shadcn".
- **Rejected forms**: histogram (loses which shop and class each offer is), box or violin plot (hides single offers and misleads with small samples), bar per offer (duplicates the offers table), dual-axis or per-class separate scales (invites false comparison), pie or donut (no part-to-whole question here).

## 8. Future (not in this change)

- A price-over-time view needs several retained crawls; the snapshot holds one. When at least two crawls are kept per offer, add a per-class line chart (min and median over time) in the same card as a second tab, as Torob's "لیست تغییرات قیمت" suggests users expect.
- Quantity-aware spread: reflect quantity price breaks from the quantity calculator in the dot positions.

## 9. Open Questions for the Owner (validate before implementation)

1. **Q1**: Recharts through shadcn chart (option A), or the hand-built SVG (option B)?
2. **Q2**: May I add `vitest` as a dev dependency so pure functions (including `format.ts`, which has no tests today) get unit tests?
3. **Q3**: Should the flagged lane be shown by default, or behind a "نمایش قیمت‌های مشکوک" toggle?
4. **Q4**: Keep "in stock only" (as today), or add a toggle to show out-of-stock offers dimmed?
5. **Q5**: Is a +15 kB initial and 120 kB lazy bundle budget acceptable?

## 10. Owner Decisions (2026-12-18)

The owner answered "Take recommended" to the question listing these choices. The recommended option was applied to each open question:

1. **Q1**: option A, the shadcn chart on Recharts. Option B (hand-built SVG) stays the fallback only if the bundle budget fails in the prototype.
2. **Q2**: yes, add `vitest` as a dev dependency for pure functions (including the untested `format.ts`).
3. **Q3**: the flagged lane is shown by default (suspicious prices stay visible and honest).
4. **Q4**: in-stock offers only, as today; no out-of-stock toggle in this change.
5. **Q5**: the budget is accepted (+15 kB initial, at most 120 kB gzipped lazy chunk).

Status after these decisions: the design is validated; **implementation has not started and waits for the owner's explicit go-ahead.**
