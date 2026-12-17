"""skytech.ir: one public search request per seed part (the sitemap is stale).

An exact part-number match redirects to the product page; the parser handles both layouts.
"""

from __future__ import annotations

from urllib.parse import quote

from partscan.parsers.skytech import parse_page
from partscan.spiders.base import ShopSearchSpider


class SkytechSpider(ShopSearchSpider):
    name = "skytech"
    allowed_domains = ["www.skytech.ir"]

    def search_url(self, part: str) -> str:
        return f"https://www.skytech.ir/SearchPart.aspx?Part_Name={quote(part, safe='')}"

    def parse_results(self, response, part: str):
        offers = parse_page(response.url, response.body)
        if not offers:
            self.logger.info("skytech: no results for %s (%s)", part, response.url)
        yield from offers
