# partscan

Search and price comparison for electronic components across Iranian shops: one product per real part,
separate prices for original and copy, per-piece prices across pack sizes, and suspicious prices flagged.

## Pipeline

```bash
uv sync
CRAWL_RUN=2026-12-19 ./crawl_all.sh electrohertz voltatech skytech giga eca roboeq ickala   # fresh full crawl into data/parts-2026-12-19.db (re-run to resume)
uv run scrapy crawl ickala -a seeds_only=1 -s JOBDIR=data/jobs/ickala_seeds   # targeted ickala crawl
uv run python -m partscan.matching.build      # offers -> canonical parts (--db for another database)
uv run python -m partscan.search.index        # stats, price flags, full-text index
uv run python -m partscan.matching.evaluate   # grouping quality vs. Torob (data/eval/report.json)
uv run uvicorn partscan.api.app:app --reload  # API on http://localhost:8000
uv run pytest -q
```

Iranian shops reset connections that come through a foreign VPN exit; the crawler always connects
directly (`HTTPPROXY_ENABLED = False`).

## Docs

- [docs/SCRAPING_PLAN.md](docs/SCRAPING_PLAN.md): shops, crawl strategy, politeness.
- [docs/MATCHING.md](docs/MATCHING.md): when two offers are the same product, and how grouping is scored.

## API

- `GET /api/search?q=atmega328p&in_stock=1&original_only=1&package=DIP&form=chip&shop=eca`
- `GET /api/parts/{part_key}`: every offer for one part, cheapest trusted in-stock offer first.
- `GET /api/shops`: shop facts (VAT, free-shipping threshold) used by the BOM optimizer.
- `POST /api/bom` `{"text": "<CSV or one item per line>", "policy": "any|no_copy|original"}`: cheapest
  complete order across shops (exact search over shop subsets; pack sizes, minimum orders, quantity
  prices, stock and per-shop shipping included), with a reason per line and baselines
  (cheapest-per-item, best single shop).
