---
description: Persian digits, toman amounts, relative and Jalali dates through the shared helpers in web/src/lib/format.ts (L4)
paths:
  - "web/**"
---

# Persian Digits, Toman and Dates — Shared Helpers (L4)

Every visible number, price and date in the Lahim UI goes through `web/src/lib/format.ts`. Do not invent a local digit map, a local `toLocaleString` call, or a second `Intl.NumberFormat` on a page or component.

## What `web/src/lib/format.ts` actually exports

| Export | Input | Output | Use it for |
|---|---|---|---|
| `toFaDigits(value)` | `string \| number` | string with `0-9` replaced by `۰-۹` | any number embedded in text that is not a price (counts, pin numbers in prose) |
| `toAsciiDigits(value)` | `string` | string with Persian and Arabic-Indic digits replaced by `0-9` | normalizing user input before it goes into a URL parameter, an API body or a number parser |
| `formatNumber(n)` | `number` | `fa-IR` number, no fraction digits (e.g. `۱٬۲۰۰`) | counts of offers, shops, results |
| `formatToman(n)` | `number \| null \| undefined` | rounded `fa-IR` figure, or `—` for null | every per-piece and total price. The unit word "تومان" is printed once by the caller, not after every figure |
| `formatTomanShort(n)` | `number` | `۳٫۲ میلیون` style for totals of one million or more, otherwise `formatToman` | compact totals (order totals, shop subtotals) |
| `formatAgo(iso, now?)` | ISO string or null | relative Persian time (e.g. "دیروز") or "نامشخص" | "last crawled" and stock-age wording |
| `formatDate(iso)` | ISO string or null | Persian (Jalali) calendar date in `Asia/Tehran`, or "نامشخص" | the crawl date shown next to prices |

`formatNumber`, `formatToman` and `formatTomanShort` share one `Intl.NumberFormat("fa-IR")` instance. Keep it that way; do not construct formatters inside render functions.

## Rules

1. **Prices are toman, per piece.** Format with `formatToman`; print the unit once per price field or table header, not after every figure. A missing price is `—`, never `۰`.
2. **Totals** use `formatTomanShort` only where compact is wanted and the exact figure is available elsewhere on the page.
3. **Dates**: show the Jalali date from `formatDate` for the crawl snapshot, and `formatAgo` for freshness. Storage and API values are ISO UTC; conversion happens only in presentation.
4. **Latin part numbers stay Latin** (`IRF3205`, `LM2596`, `ESP32-WROOM-32`). Do not convert digits inside a part number, package name (`TO-220`, `SOP-8`) or model string. Render them in an isolated left-to-right element (`web/src/components/part-number.tsx` is the component for part numbers; use `dir="ltr"` with `unicode-bidi: isolate` for other Latin tokens).
5. **Shop-supplied titles keep their own digits.** Text copied from a shop, such as an offer title, is shown as the shop wrote it, Latin digits included (owner decision, 2026-12-18). Figures Lahim produces itself (prices, counts, dates) still go through `format.ts`.
6. **Form inputs**: the input value may contain Persian digits; run it through `toAsciiDigits` before parsing or putting it in a URL. Never show raw ASCII digits for a quantity or price the user typed; show it back through the formatters.
7. **Tabular alignment**: wrap columns of figures in the shared `.num` utility (tabular, lining numerals) from `globals.css`.
8. **No inline digit strings in JSX**: do not hand-write `۱۲۰۰۰` or `12,000` in markup for data. Literal numbers in copy (for example "۴ ردیف") are fine if they are static prose.

```tsx
// BAD — Latin digits, unit repeated, local formatting
<span>{offer.price.toLocaleString()} تومان</span>
<span>{shops} shops</span>

// GOOD — shared helpers, unit once in the header
<th>قیمت هر عدد (تومان)</th>
<td className="num">{formatToman(offer.unit_price)}</td>
<span>{formatNumber(shops)} فروشگاه</span>
```

## Gaps and extensions

- There is no helper for percentages or quantity ranges; if one is needed, add it to `format.ts` (EXTEND) with a test, instead of formatting locally.
- **Pre-existing gap**: `web/src/lib/labels.ts` keeps a private `toFa` digit map instead of importing `toFaDigits`. Replace it with the shared helper the next time that file is edited; do not copy the pattern.
- `format.ts` has no unit tests yet. A change that edits it must add them (Persian digits, null handling, rounding, the million threshold).
