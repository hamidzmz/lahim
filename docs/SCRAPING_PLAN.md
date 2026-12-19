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
| skytech.ir | ASP.NET custom | every part id: `product_details.aspx?ID_Parts=1..32000` (spider `skytech`); seed search kept as `skytech_search` | product detail page | sitemap stale (256 items) and category pages page by POST, so ids are the only GET listing; best data: price at 1/10/100/1000, stock count, original/copy, datasheet |
| eshop.eca.ir | PrestaShop | sitemap, category filter | product page meta tags (rial) | robots disallows `/*?*` → use percent-encoded slug URLs, never `index.php?id_product=`; out of stock shows price 0 → null |
| ickala.com | PrestaShop marketplace | sitemap, category filter | schema.org Product data | price excludes VAT (show ×1.1); per-seller min qty; schema `sku` = seller name, not part number; one seller per page |
| roboeq.ir | custom marketplace | `shop-sitemap.xml`, category filter | schema.org data + seller price-break table (1/25/50/100/300) | no stock flag in schema; several sellers per page |
| gigaelectronic.ir | WooCommerce (API 403) | Yoast `product-sitemap*.xml` (spider `giga`); seed search kept as `giga_search` | product page (one Offer per pack variant) | robots.txt allows all; lowest priority; drop if it fights back |

## Scope (keep it to hours, not days)

1. **Seeds**: 3 demo BOMs (Arduino weather station, ESP32 IoT node, 12V→5V power supply) plus
   ~500 common maker part numbers. Expanded with what the WooCommerce catalogs contain.
2. **Category allowlist** for the big sitemaps (ickala 42k, roboeq 19k, eca 18k): microcontrollers,
   dev boards, modules, sensors, regulators/power, common ICs (timers, op-amps, logic), discretes
   (transistors, MOSFETs, diodes), passives, connectors. Expected ~30–40% of each catalog.
3. skytech/giga: full catalog since 2026-12-19 (part ids and product sitemaps). The older seed-part
   search spiders remain as `skytech_search` and `giga_search`.

## Full run (fresh data, separate database)

`CRAWL_RUN=<date> ./crawl_all.sh electrohertz voltatech skytech giga eca roboeq ickala` gives the run
its own resume state, HTTP cache and database (`data/parts-<date>.db`), so the committed snapshot is
untouched and every page is fetched again (a page served from an old cache would get today's date on
a stale price). Re-run the same command to resume. Crawl all seven shops in one run: the new database
holds only the shops crawled into it, and the grouping and index are rebuilt from that file.

Without `CRAWL_RUN` the script reuses `data/jobs/<shop>` and `.scrapy/httpcache/` from earlier runs.
For `skytech` and `giga` those belong to the old search spiders, so the new catalog spiders would skip
pages the old ones saw and re-date cached pages; use `CRAWL_RUN` for them.

Pilot first: `uv run scrapy crawl giga -a limit=50 -s PARTSCAN_DB=data/parts-pilot.db -s HTTPCACHE_ENABLED=False`
and the same for `skytech` (`-a start_id=375 -a limit=50`). For skytech also open one id above the
newest product on the site and one gap id in a browser, to see what a missing id returns (an error
code would be retried) and whether `max_id=32000` covers the catalog.

Rough, unmeasured times with shops in parallel: ickala ~42k pages 12-15 h, skytech 32k ids ~10-13 h
(one request at a time), roboeq ~18.6k and eca ~17.5k pages 3-6 h each, giga up to ~6k pages
2-3 h (one at a time), voltatech and electrohertz a few minutes. ickala, roboeq and eca use the
sitemap base's two concurrent requests per shop.

giga's URLs carry no category, so the category denylist does not apply to it: expect tools, lamps
and other non-component products from giga in the new database.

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
