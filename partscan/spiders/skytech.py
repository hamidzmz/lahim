"""skytech.ir (ASP.NET). The sitemap is stale (256 items) and category pages page through
`__doPostBack` (a POST), so neither lists the catalog with plain GET requests.

Two spiders:
- `skytech`: the whole catalog by part id. Every product has a public detail page at
  `product_details.aspx?ID_Parts=<id>`, with ids from 1 up (28,980 was the highest in the
  2026-12-17 snapshot). The spider asks for each id once, in order; ids that no longer exist
  return a page without a product and yield nothing. `-a max_id=N` sets the top id (default 32000),
  `-a start_id=N` the first, `-a limit=N` a pilot size.
- `skytech_search`: the older route, one public search request per seed part. An exact
  part-number match redirects to the product page; the parser handles both layouts.

GET only, one request at a time; robots.txt is obeyed by the project settings.
"""

from __future__ import annotations

from urllib.parse import quote

import scrapy

from partscan.parsers.skytech import parse_page, product_url
from partscan.spiders.base import ShopSearchSpider

DEFAULT_MAX_ID = 32000


class SkytechSpider(scrapy.Spider):
    name = "skytech"
    allowed_domains = ["www.skytech.ir"]
    custom_settings = {
        "DOWNLOAD_DELAY": 1.0,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "AUTOTHROTTLE_TARGET_CONCURRENCY": 1.0,
    }

    def __init__(self, *args, start_id: str | int = 1, max_id: str | int = DEFAULT_MAX_ID, limit: str | int = 0, **kwargs):
        super().__init__(*args, **kwargs)
        self.start_id = max(1, int(start_id or 1))
        self.max_id = int(max_id or DEFAULT_MAX_ID)
        self.limit = int(limit or 0)
        self.found = 0

    def part_ids(self) -> range:
        stop = self.max_id + 1
        if self.limit:
            stop = min(stop, self.start_id + self.limit)
        return range(self.start_id, stop)

    async def start(self):
        for part_id in self.part_ids():
            yield scrapy.Request(product_url(str(part_id)), cb_kwargs={"part_id": part_id})

    def parse(self, response, part_id: int = 0, **_old_kwargs):
        # **_old_kwargs: a JOBDIR left by the old search spider holds requests with `part=`.
        offers = parse_page(response.url, response.body)
        if offers:
            self.found += 1
            if self.found % 500 == 0:
                self.logger.info("skytech: %d products so far (at id %d)", self.found, part_id)
        yield from offers

    def closed(self, reason):
        ids = self.part_ids()
        self.logger.info("skytech: %d products found in ids %d-%d (%s)", self.found, ids.start, ids.stop - 1, reason)


class SkytechSearchSpider(ShopSearchSpider):
    name = "skytech_search"
    allowed_domains = ["www.skytech.ir"]

    def search_url(self, part: str) -> str:
        return f"https://www.skytech.ir/SearchPart.aspx?Part_Name={quote(part, safe='')}"

    def parse_results(self, response, part: str):
        offers = parse_page(response.url, response.body)
        if not offers:
            self.logger.info("skytech: no results for %s (%s)", part, response.url)
        yield from offers
