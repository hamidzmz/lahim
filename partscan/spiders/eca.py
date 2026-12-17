"""eshop.eca.ir: full catalog from the PrestaShop sitemap index (~17.5k products).

Sitemap locs are raw Persian; Scrapy percent-encodes them on request (the shop serves its home
page for unencoded slugs). robots.txt disallows `/*?*`, so only clean slug URLs are crawled.
"""

from __future__ import annotations

import re

from partscan.parsers import eca as parser
from partscan.spiders.base import ShopSitemapSpider

PRODUCT_URL = re.compile(r"^https://eshop\.eca\.ir/[^/?]+/\d+-[^/?]+\.html$")


class EcaSpider(ShopSitemapSpider):
    name = "eca"
    allowed_domains = ["eshop.eca.ir"]
    sitemap_urls = ["https://eshop.eca.ir/1_index_sitemap.xml"]

    def is_product_url(self, url: str) -> bool:
        return bool(PRODUCT_URL.match(url))

    def parse_product(self, response):
        if response.url.rstrip("/") == "https://eshop.eca.ir":
            self.logger.warning("Redirected to home page: %s", response.request.meta.get("redirect_urls"))
            return
        if not response.body:
            self.logger.warning("Empty body: %s", response.url)
            return
        yield from parser.parse_product(response.url, response.body)
