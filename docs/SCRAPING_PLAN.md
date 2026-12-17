# Scraping plan — electronic components (demo data)

Goal: collect clean, comparable **offers** (shop × part × price × stock × variant) from Iranian
component shops, enough to power the demo: part-number search, correct variant grouping, and a BOM
optimizer that picks the cheapest complete order across shops.

## Tool choice

**Scrapy** (not Selenium/Playwright, not a hand-rolled urllib client).

| Need | Scrapy gives | Why not the alternatives |
|---|---|---|
| Per-shop politeness | `DOWNLOAD_DELAY`, AutoThrottle, `CONCURRENT_REQUESTS_PER_DOMAIN` | Hoghooghdan re-implemented this by hand in `http.py` |
| robots.txt | `ROBOTSTXT_OBEY` | — |
| Retries / backoff | `RetryMiddleware` (429/5xx, transport errors) | — |
| Re-parse without re-fetch | `HTTPCACHE_ENABLED` (raw responses on disk) | Parsers will change often (copy/original, pack size) |
| Sitemaps | built-in `SitemapSpider` with URL filters | — |
| Resume after crash | `JOBDIR` per spider | Hoghooghdan used a Postgres frontier |
| Parallel shops | one Twisted reactor, per-domain slots | Selenium = 1 browser per page, 50–100× slower |

All 7 shops serve **server-rendered HTML or JSON** (checked in the audit), so no headless browser is
needed. If a shop later shows a JS challenge (ArvanCloud), port `arvan.py` from Hoghooghdan as a
downloader middleware rather than switching to a browser.

Reused from Hoghooghdan as ideas, not code: direct connection (no proxy), challenge/WAF detection,
circuit breaker on 403/challenge, budgets. Scrapy settings cover the rest.

Network: Iranian hosts reset connections that arrive through the VPN. The crawler sets
`HTTPPROXY_ENABLED = False`, so it always connects directly regardless of `HTTP(S)_PROXY` env vars.

## Architecture

```
crawler/partscan/
  settings.py          politeness, cache, no proxy, SQLite pipeline
  items.py             Offer: shop, url, title, mpn, package, brand, authenticity, price_toman,
                       pack_qty, unit_price_toman, price_breaks[], in_stock, stock_qty, min_qty,
                       datasheet_url, category, seller, fetched_at
  parsers/<shop>.py    pure functions: (url, body) -> list[Offer]; unit-tested on saved pages
  spiders/<shop>.py    discovery + requests only; delegate to parsers
  normalize.py         rial→toman, VAT, pack size, copy/original wording, part-number extraction
  pipelines.py         validate + upsert into data/parts.db (SQLite)
data/shops.yaml        hand-collected per-shop facts: VAT, free-shipping threshold, shipping fee
data/seeds/            demo BOMs + common part numbers
```

Fetch and parse are separate: the HTTP cache keeps raw pages; re-running a spider with
`HTTPCACHE_ENABLED` re-parses everything offline.

## Per-shop strategy

| Shop | Platform | Discovery | Data source | Gotchas |
|---|---|---|---|---|
| voltatech.ir | WooCommerce | Store API pages | `/wp-json/wc/store/v1/products?per_page=100&page=N` | prices in minor units; full catalog ≈ 51 requests |
| electrohertz.ir | WooCommerce | Store API pages | same | `-copy` suffix in name/SKU; ≈ 9 requests |
| skytech.ir | ASP.NET custom | **search only** (sitemap stale, 256 items) | `SearchPart.aspx?Part_Name=<pn>` | best data: price at 1/10/100/1000, stock count, original/copy icon, datasheet |
| eshop.eca.ir | PrestaShop | sitemap, category filter | product page meta tags (rial) | robots disallows `/*?*` → use percent-encoded slug URLs, never `index.php?id_product=`; out of stock shows price 0 → null |
| ickala.com | PrestaShop marketplace | sitemap, category filter | schema.org Product data | price excludes VAT (show ×1.1); per-seller min qty; schema `sku` = seller name, not part number; one seller per page |
| roboeq.ir | custom marketplace | `shop-sitemap.xml`, category filter | schema.org data + seller price-break table (1/25/50/100/300) | no stock flag in schema; several sellers per page |
| gigaelectronic.ir | WooCommerce (API 403) | search page | search results HTML | lowest priority; drop if it fights back |

## Scope (keep it to hours, not days)

1. **Seeds**: 3 demo BOMs (Arduino weather station, ESP32 IoT node, 12V→5V power supply) plus
   ~500 common maker part numbers. Expanded with what the WooCommerce catalogs contain.
2. **Category allowlist** for the big sitemaps (ickala 42k, roboeq 19k, eca 18k): microcontrollers,
   dev boards, modules, sensors, regulators/power, common ICs (timers, op-amps, logic), discretes
   (transistors, MOSFETs, diodes), passives, connectors. Expected ~30–40% of each catalog.
3. skytech/giga: query each seed part number.

Rate: 1 request/s per host baseline, AutoThrottle on, 1 concurrent request per host. Each shop is a
separate host, so all shops crawl in parallel. Estimated time for the scoped crawl: 2–5 hours.

## Verification

- **Pilot**: ~50 products per shop, then compare parsed price / stock / copy flag for the 6 audit
  parts (ATmega328P-PU, LM2596 module, ESP32 dev board, NE555, 7805, Arduino Uno) against the
  audit's numbers.
- Per-shop report: rows, null rate per field, price outliers (unit price < 1,000 toman or > 100M).
- Parser unit tests run on saved HTML fixtures.

## Not doing

- Torob as a data source (captcha; it is only the "before" in the demo video).
- Logins, carts, checkout, or any POST.
- Bypassing blocks. A shop that blocks or challenges us is paused, not worked around.
