<div align="center">

# Lahim · لحیم

**Price search for electronic components sold by Iranian shops.**<br>
One page per real part. Original and copy priced apart. Real price per piece. A parts list turned into the cheapest complete order.

[**Live demo → lahim.hirasatech.ir**](https://lahim.hirasatech.ir) &nbsp;·&nbsp; Persian, right-to-left &nbsp;·&nbsp; 7 shops &nbsp;·&nbsp; 100,000+ prices

<br>

<img src="docs/assets/home-desktop.png" alt="Lahim home page: search box, example parts and the cheapest original price of popular parts" width="880">

</div>

<br>

## The problem

A repair technician has a part number read off a board, often on a phone at the bench. They need three answers:

1. **Who has it in stock right now?**
2. **Is it original or a copy?**
3. **What does one piece really cost?**

General price-comparison engines answer these badly for components. They merge different chips into one product
(30-pin and 38-pin ESP32 boards, an ATmega328P with an ATmega328PB), split one part across dozens of cards,
blend original and copy prices, mix per-pack and per-piece prices, and show placeholder prices such as "from 498 toman" as the headline.

Lahim is built around the opposite rules:

1. **The part number is the identity.** Never merge what an engineer would not swap on a board.
2. **Show the real price.** Per piece, by authenticity, with suspicious prices flagged and never shown as the cheapest.
3. **Say why.** Every grouping, price flag and BOM choice can explain itself in one sentence.
4. **Be honest about the data.** Every price shows its crawl date, shipping is labelled as an assumption, and unknown stays unknown.

## What it does

<table>
<tr>
<td width="50%" valign="top">

### Search by part number, name or value

`L7805CV`, `LM7805` and `7805` find the same regulator. Persian text works too (`مقاومت ۱۰ کیلو`, `آردوینو uno`).
Filters, sort and page live in the URL, so every result is shareable.

<img src="docs/assets/search-desktop.png" alt="Search results for IRF3205 with original, copy and unknown prices per part">

</td>
<td width="50%" valign="top">

### One page per real part

Every offer with shop, seller, per-piece price, quantity tiers, minimum order, stock and the shop's own wording on authenticity.
Original, copy and unknown prices are separate values, never blended.

<img src="docs/assets/part-desktop.png" alt="IRF3205 part page with original and copy prices and the offers table">

</td>
</tr>
<tr>
<td width="50%" valign="top">

### Parts list to cheapest order

Paste text (`2x 10k resistor`, `NE555 * 3`, `۳ عدد LM7805`) or upload an Excel or CSV file.
The optimizer searches shop combinations, including shipping, minimum orders and quantity prices, and explains each line.

<img src="docs/assets/bom-desktop.png" alt="Cheapest-order plan for a power-supply parts list, with a reason per line">

</td>
<td width="50%" valign="top">

### Built for the bench

Four full results per phone screen, 44 px touch targets, high-contrast numbers, and Latin part numbers kept left-to-right inside right-to-left text.

<img src="docs/assets/search-phone.png" alt="Search results on a 390 px phone screen" width="260">

</td>
</tr>
</table>

## How the grouping works

Offers become one page per part with **part number + package** as the key. The rules, with examples:

| Offers | Result | Why |
|---|---|---|
| `L7805CV` and `LM7805` | **one part** | Only the maker prefix and suffix differ. Both are the same TO-220 regulator. |
| `NE555P` and `NE555N` | **one part** | Two makers, the same DIP-8 timer. |
| `ATMEGA328P-PU` and `ATMEGA328P-AU` | **two parts** | The package differs: DIP-28 does not fit where TQFP-32 goes. |
| `ATMEGA328P` and `ATMEGA328PB` | **two parts** | A different chip, not a suffix. |
| `ESP32` 30-pin and 38-pin | **two parts** | The pin count and layout differ. |
| `LM2596` and `LM2596HV` | **two parts** | Maximum input voltage 40 V against 60 V. |

Full method, scoring and known gaps: [docs/MATCHING.md](docs/MATCHING.md).

### How well does it work?

Measured against hand labels, with the limits stated:

- On **668 labelled offers** inside nine saved Torob products, Lahim wrongly merges **10 (1.5%)** and Torob **30 (4.5%)**. Most of the gap is two clusters: ESP32 boards and ATMEGA328P-AU. Recounted from the raw saved data by [`scripts/verify_torob_numbers.py`](scripts/verify_torob_numbers.py).
- Those labels were written by an AI reviewer and the rules were tuned while looking at the same titles. Only a 125-offer held-out split is untouched (1 wrong merge). **Do not read 1.5% as a catalogue-wide error rate.**
- In a hand check of every multi-offer page, wrong merges remain, mostly chips keyed by a bare model code and capacitors whose titles state no package. They are listed with a reason each in [docs/reports/2026-12-20-flagged-groups/](docs/reports/2026-12-20-flagged-groups/).
- Torob covers far more shops (373 against 7). Lahim does not compete on coverage.

## Architecture

```mermaid
flowchart LR
    subgraph offline["Offline jobs (a workstation or a scheduled runner)"]
        A["Scrapy spiders<br/>7 shops, polite GET only"] --> B[("data/parts.db<br/>SQLite snapshot")]
        B --> C["matching.build<br/>offers → parts"]
        C --> D["search.index<br/>FTS, price flags, stats"]
    end
    D -- "read-only mount" --> E["FastAPI<br/>search · part · BOM · images"]
    E --> F["Next.js 15 · React 19 · Tailwind 4<br/>Persian · RTL"]
    F -. "click-out" .-> G(["Shop's own site"])
```

- **The API never writes.** It opens the snapshot read-only. Crawls, matching and indexing are offline jobs, and every API request is bounded in time and size.
- **Read-only toward shops.** The crawler sends polite GET requests that honor `robots.txt` and rate limits. It never logs in, adds to a cart or submits a form. Buying happens on the shop's own site.
- **Honest data.** Prices come only from the crawl snapshot. Nothing is estimated or filled in, and no user, testimonial or traffic figure is invented.

| Layer | Tech |
|---|---|
| Crawl | Python 3.12, Scrapy, one parser per shop |
| Matching and search | Deterministic rules, SQLite with FTS5 |
| API | FastAPI, read-only SQLite, stable error codes |
| Web | Next.js 15, React 19, Tailwind 4, Yekan Bakh |
| BOM | Text parser, spreadsheet importer, exact shop-subset optimizer |
| Delivery | Docker Compose, nginx, scripted deploy ([deploy/README.md](deploy/README.md)) |

### BOM file import

`POST /api/bom/import` reads **xlsx, xlsm, xls, ods, csv, tsv and txt** (5 MB, 300 lines). The file type comes from its bytes, never the extension.

- Columns are found by header name in **Persian and English** (`part`, `mpn`, `نام قطعه`, `qty`, `تعداد`, `value`, `footprint`) and by cell content. No header row is needed.
- A **part column plus a quantity column** is the basic case. KiCad and Altium exports (`Value`, `Footprint`, `Reference`) work too.
- Hidden rows, subtotals and do-not-populate rows are skipped. Duplicate rows are summed. Every guess is flagged in the preview before anything is priced.
- Hostile files (zip bombs, XML entity declarations, corrupt or encrypted workbooks) are refused with a stable error code, and every export escapes cells that start with `=`, `+`, `-` or `@`.

## Run it locally

The snapshot `data/parts.db` is stored with [Git LFS](https://git-lfs.com), so pull it after cloning.

```bash
git clone https://github.com/hamidzmz/lahim.git && cd lahim
git lfs pull                      # downloads data/parts.db

docker compose up --build         # web on http://localhost:3000
```

Without Docker:

```bash
uv sync
uv run uvicorn partscan.api.app:app --reload          # API on http://localhost:8000

cd web && npm ci
API_URL=http://localhost:8000 npm run dev              # web on http://localhost:3000
```

Rebuild the data yourself (crawls take hours; they are resumable):

```bash
./crawl_all.sh electrohertz voltatech skytech giga eca roboeq ickala
uv run python -m partscan.matching.build         # offers -> canonical parts
uv run python -m partscan.search.index           # price flags, stats, full-text index
uv run python -m partscan.matching.evaluate      # grouping quality (data/eval/report.json)
```

Iranian shops reset connections that come through a foreign VPN exit, so the crawler always connects directly.

### Tests and checks

```bash
uv run pytest -q                                  # parsers, matching, search, BOM, API bounds
cd web && npm run lint && npx tsc --noEmit && npm run build && npm test
node scripts/ui-ux-audit.mjs                      # browser audit: layout, RTL, contrast, tap targets
```

## API

| Endpoint | What it returns |
|---|---|
| `GET /api/search?q=atmega328p&in_stock=1&original_only=1&package=DIP` | Ranked parts with per-class prices |
| `GET /api/parts/{part_key}` | Every offer for one part, cheapest trusted in-stock offer first |
| `GET /api/shops` | Shop facts (VAT, free-shipping threshold) used by the optimizer |
| `POST /api/bom` | Cheapest complete order for pasted text or structured lines, with a reason per line |
| `POST /api/bom/import` | Preview of the lines found in an uploaded spreadsheet (nothing is stored) |
| `GET /api/health` | Liveness |

## Repository map

```text
partscan/            crawl, matching, search, BOM and the FastAPI app
  spiders/ parsers/  one spider and one parser per shop
  matching/          offers → parts (rules, scoring, evaluation)
  search/            index build and query engine
  bom/               text parser, spreadsheet importer, optimizer
  api/app.py         the HTTP API
web/                 Next.js app (Persian, RTL)
deploy/              nginx, production compose file, deploy and server-setup scripts
docs/                MATCHING.md, SCRAPING_PLAN.md, specs, intent records, reports
tests/               pytest suite with HTML and JSON fixtures per shop
scripts/             evaluation, audits and the browser acceptance run
```

## Documentation

- [PRODUCT.md](PRODUCT.md): who it is for and the product principles
- [docs/MATCHING.md](docs/MATCHING.md): when two offers are the same product, and how that is scored
- [docs/SCRAPING_PLAN.md](docs/SCRAPING_PLAN.md): the seven shops, crawl strategy and politeness
- [deploy/README.md](deploy/README.md): production setup on one small server
- [AGENTS.md](AGENTS.md): the engineering rules (L1 to L12, S1 to S5) every change follows

## Limits

- Prices and stock come from a crawl snapshot, so they can be stale. Every price shows its crawl date.
- Shipping is mostly an assumption (110,000 toman per shop). Free-shipping thresholds are known only for some shops, and the plan says so.
- Skytech is covered only in part, and some parts have no known package or pin count. They are shown as unknown, not guessed.
- There are no accounts, carts or payments. Lahim links to the shop.

<div align="center"><sub>لحیم · "solder" · code name <code>partscan</code></sub></div>
