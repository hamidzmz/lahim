---
description: L2 evidence integrity and honest data, L5 read-only toward shops, S1 no mutation of third-party systems
paths:
  - "**/*"
---

# Data Honesty and Shop Boundaries — Permanent Engineering Law (L2, L5, S1)

## Core directive

Lahim helps a person decide where to buy a part. A wrong or flattering number costs that person money and trust. The product shows what the crawl observed, says how old it is, and states its assumptions. It also treats the shops it reads as third parties it must not burden or change.

---

## Part A — Evidence integrity and honest data (L2)

### 1. Where numbers come from

- Prices, stock, minimum orders, price tiers and authenticity wording come from the crawl snapshot in `data/parts.db`. Nothing else is a source of a price.
- Never fabricate, estimate, interpolate, average across shops, or "fill in" a missing price. A missing value is shown as `—` (see `formatToman`), with the reason if known.
- Never present an authenticity claim the shop did not make. If the shop does not say, the class is "unknown" (نامشخص).

### 2. Freshness

- Show the snapshot's crawl date wherever prices appear: result rows may use a short form, the part page and BOM plan must show the date (`formatDate`) and the relative age (`formatAgo`).
- Mark data as stale when it is older than the freshness threshold. The threshold is a single constant, defined once and used by every page; propose a value in the spec (default proposal: 7 days).
- **Known gaps**: today the crawl date appears on the home page, the part page, the shops page and per offer in the offers table, but not on the BOM plan, and no stale marker or threshold exists. A change that does not address freshness must leave the existing dates in place and must not be failed for the missing marker; a change that adds one must follow the rules above.
- Stock and price can change after the crawl. Wording must say "at the time of the crawl", never imply live stock.

### 3. Assumptions are labeled

- Shipping: the optimizer assumes a flat shipping fee per shop (110,000 toman) and known free-shipping thresholds (ickala 5,000,000; ECA 10,000,000). Wherever a total includes shipping, say it is an assumption and show it as its own line. Do not fold it silently into per-piece prices.
- VAT and other taxes: if a shop shows prices with or without VAT and the crawl cannot tell, say so. Do not add or remove VAT.
- Per-piece prices derive from pack prices only through the parser's recorded pack size. Show the pack size when the displayed price was derived from a pack.

### 4. Flagged prices

- Offers whose prices were flagged as suspicious (`too_low`, `too_high`; see `PRICE_FLAG_TEXT` in `web/src/lib/labels.ts`) are **never** presented as the cheapest, never used for "from" prices (already true in `partscan/search/index.py`), and never chosen by the BOM optimizer (already true in `partscan/bom/optimize.py`). They remain visible, struck through or badged, with a plain Persian explanation.
- Placeholder prices (for example 498 toman) are exactly the case this rule exists for.

### 5. Original, copy and unknown stay separate

- Prices are reported per authenticity class: original (`original`, `genuine`), copy, unknown, with refurbished shown as its own wording. There is no blended "from" price.
- A sort or filter by price states which class it uses. "Original only" is a filter, not a hidden default.
- Never write a sentence that mixes classes ("from X toman" without the class).

### 6. Matching confidence is internal

- Fields such as `PartSummary.confidence` and `SearchHit.score`, and the matching-evidence report, are for ranking, audit and the `/how` page's honest explanation of method. The UI does not render a score, a percentage, a "high/medium/low" word or a hedge like "probably the same part" on a part or offer.
- The UI states plain facts: part number, package, shop, price, stock, authenticity, flag. Where grouping genuinely matters to a decision (a variant with another package), show it as a separate variant link, not a confidence label.
- The `/how` page may describe how grouping works in general terms; it does not show per-item scores.

### 7. Honest about gaps

- Unknown package, unknown pin count or missing datasheet are stated as unknown in Persian, not omitted and not guessed.
- Do not invent testimonials, users, traffic, partnerships, or "trusted by". `PRODUCT.md` records that none exist.

---

## Part B — Read-only toward shops (L5, S1)

Lahim is a guest on seven shop websites: ickala (`ickala.com`), ECA (`eshop.eca.ir`), roboeq (`roboeq.ir`), skytech (`www.skytech.ir`), voltatech (`voltatech.ir`), electrohertz (`electrohertz.ir`) and giga (`gigaelectronic.ir`). It reads public pages and nothing else.

### Allowed

- **Polite GET requests** from the Scrapy spiders in `partscan/spiders/`, with the settings in `partscan/settings.py`: `ROBOTSTXT_OBEY = True`, a download delay with jitter, AutoThrottle, per-domain concurrency of 1 (a spider may raise it to 2 in `base.py`, no higher without a written reason). **Sharded full-catalog run** (owner's approval, 2026-12-19, to finish the catalog in about 4 hours): `scripts/crawl_run.py` may split one shop into shards, each making one request at a time with AutoThrottle and the delays on, with at most 8 shards (8 requests in flight) per shop. Shards of one shop never share a `JOBDIR`. A shard closed by block detection pauses the whole shop, with no retry and no workaround.
- Fetching **one allowlisted product image** on a cache miss through `/api/img`, then serving it from disk.
- **Click-out links** from Lahim pages to the shop's own product page. The person buys there.

### Forbidden

- Logging in, creating accounts, using cookies or tokens that belong to a person, adding to a cart, checking out, submitting any form, subscribing to anything, or calling a shop's write endpoints (POST, PUT, PATCH, DELETE) in code, tests, scripts or by hand.
- Ignoring `robots.txt`, disabling AutoThrottle, removing delays, or running a spider against a shop in parallel with another run of itself (the shards of the approved sharded run above are the one exception). No instruction to "use any method" widens this: robots.txt, the delays, AutoThrottle and the stop-on-block rule stay.
- Evading blocks (rotating identities, rotating or additionally spoofed user agents, CAPTCHA bypass). If a shop blocks the crawler, stop and tell the owner.
- Hot-linking shop images from the browser. Images go through `/api/img`.
- Calling shop sites from tests. Tests use the fixtures in `tests/fixtures/`.
- Storing anything a shop treats as private (customer data, order data). The crawl stores public product data only.

### Operational expectations

- A new spider is added by subclassing the existing base (`partscan/spiders/base.py`, `woocommerce.py` where applicable), with its own fixture-based parser test and a note in `docs/SCRAPING_PLAN.md`.
- Respect shop-specific limits already recorded in the settings. A change that raises request volume for a shop needs the owner's approval and a mention in the spec.
- **Known gap**: `partscan/settings.py` sends a generic desktop-browser `USER_AGENT` string, which does not identify the project. Do not make this worse (no per-request rotation, no impersonating a specific person's browser or session). Moving to an honest, contactable user agent is an open decision for the owner, because some shops may block unknown agents; raise it, do not change it silently.
- Live checks against a shop (to confirm a parser still matches) are a single GET of a public page by hand, never a loop.

### Relationship to S1

S1 extends this to every third-party system: package registries are read normally, but no script may write to a shop, a marketplace, a messaging service or any account that is not the project's own.
