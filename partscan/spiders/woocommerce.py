"""Full-catalog crawl of WooCommerce shops through the public Store API (100 products per request)."""

from __future__ import annotations

import scrapy

from partscan.parsers.woocommerce import parse_page

PER_PAGE = 100


class WooCommerceSpider(scrapy.Spider):
    """Base class; subclasses set `name` and `base_url`."""

    base_url = ""

    def api_url(self, page: int) -> str:
        return f"{self.base_url}/wp-json/wc/store/v1/products?per_page={PER_PAGE}&page={page}&orderby=id&order=asc"

    async def start(self):
        yield scrapy.Request(self.api_url(1), cb_kwargs={"page": 1})

    def parse(self, response, page: int):
        if page == 1:
            total_pages = int(response.headers.get("X-WP-TotalPages", b"1"))
            self.logger.info("%s: %s products in %d pages", self.name, response.headers.get("X-WP-Total"), total_pages)
            for next_page in range(2, total_pages + 1):
                yield scrapy.Request(self.api_url(next_page), cb_kwargs={"page": next_page})
        yield from parse_page(self.name, response.body)


class VoltatechSpider(WooCommerceSpider):
    name = "voltatech"
    base_url = "https://voltatech.ir"
    allowed_domains = ["voltatech.ir"]


class ElectrohertzSpider(WooCommerceSpider):
    name = "electrohertz"
    base_url = "https://electrohertz.ir"
    allowed_domains = ["electrohertz.ir"]
