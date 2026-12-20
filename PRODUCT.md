# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Next.js (App Router) + React + Tailwind, same family as the owner's ParsPardaz CRM-ERP so its RTL, font and
formatting rules carry over. Backend: the existing FastAPI service (`partscan.api.app`) over SQLite.

## Users

Primary: **repair technicians** in Iran (electronics/board repair shops, appliance and phone repair) who
need one specific part fast. They arrive with a part number read off a board or a datasheet
(e.g. `IRF3205`, `LM2596`, `NE555`), often on a phone at the bench, and need to know: who has it in stock
now, is it original or a copy, what does one piece really cost, and is the cheapest price trustworthy.

Secondary (served, not optimized for first): students/hobbyists buying parts for a project, and small
workshops buying a parts list (BOM) in quantity.

## Product Purpose

A Torob-style search engine for electronic components across Iranian shops (7 today: ickala, ECA,
roboeq, skytech, voltatech, electrohertz, giga; ~51k offers). One page per real part, not per listing.
Success: a technician finds the right part, sees the true per-piece price by original/copy, and clicks
through to a shop in seconds; a parts list turns into the cheapest complete order across shops.

Built as the owner's application demo for Torob's "AI Product Engineer" role: it must be usable online
by Torob's reviewers.

## Positioning

General price-comparison engines group components badly: different chips merged into one product
(30- and 38-pin ESP32 boards, ATmega328P with 328PB), the same part split across dozens of products
(one 1N4007 diode as 32 single-piece cards, 48 counting its pack listings, in the first three Torob result
pages saved), copy and original prices mixed, per-pack and per-piece prices mixed, placeholder headline
prices ("from 498 toman" on a saved ATmega328P-AU product whose median offer is 546,000) shown as the
price. This product groups by
**part number + package**, keeps **original and copy prices separate**, compares **per piece**, flags
**untrustworthy prices**, and optimizes a whole **BOM** across shops including shipping.

## Operating Context

- Search by part number (any maker spelling: `L7805CV` = `LM7805` = `7805`), Persian text
  (`مقاومت 10 کیلو`, `آردوینو uno`), or value.
- Part page: every offer with shop, seller, per-piece price, quantity price tiers, minimum order, stock,
  authenticity wording, datasheet, and why the offer was matched.
- BOM: paste CSV or free text (English/Persian), choose policy (any / no copies / originals only), get
  the cheapest plan with per-shop subtotals, shipping, and a reason per line.
- Prices are toman. Shops are Iranian; buying happens on the shop's own site (click-out).

## Capabilities and Constraints

- API: `GET /api/search`, `GET /api/parts/{key}`, `GET /api/shops`, `POST /api/bom`.
- Data is a crawl snapshot; prices and stock can be stale. No accounts, no cart, no payments.
- Shipping fees are mostly assumed (110k toman/shop); free-shipping thresholds known for ickala (5M)
  and ECA (10M). The UI must show assumptions, not hide them.
- Known data gaps: some parts have no package or pin count (e.g. "ESP32 board, pin count unknown").
- Language: Persian, right-to-left; part numbers stay Latin (left-to-right inside RTL text).

## Brand Commitments

- Name: **لحیم** (Lahim, "solder"); code name `partscan`.
- Font: **Yekan Bakh** (owner's standard across projects).
- Must feel like a sibling of Torob's product (familiar search-engine patterns) with its own point of view.

## Evidence on Hand

- Crawled data: `data/parts.db` (51,115 offers, 30,892 parts).
- Grouping evaluation vs Torob: `data/eval/report.json` (Torob 3.9–4.5% wrong merges vs ours 0.9–1.5%
  on 668 labeled offers inside nine saved Torob products, 130 more offers unlabeled and not counted; 47% of
  the 548 labeled cards in the first three result pages of nine saved searches repeat a part and pack size
  already shown). Recounted from the raw saved JSON by `scripts/verify_torob_numbers.py`. Our result on those
  titles is not a held-out result (the rules were tuned while looking at them); see `docs/MATCHING.md`.
- Demo BOMs: `data/seeds/boms/*.csv`.
- No testimonials, users, or traffic exist; never invent them.

## Product Principles

1. The part number is the identity. Never merge what an engineer would not swap on a board.
2. Show the real price: per piece, by authenticity, with suspicious prices flagged, not hidden.
3. Say why. Every grouping, price flag and BOM choice can explain itself in one sentence.
4. Speed at the bench: the answer to "who has it, original, how much" is visible without scrolling.
5. Be honest about data limits: stale prices, assumed shipping, unknown packages are labeled.

## Accessibility & Inclusion

Mobile-first use at a workbench (one hand, glare, gloves): large tap targets, high contrast, numbers
legible at a glance. RTL with correct bidi for Latin part numbers.
