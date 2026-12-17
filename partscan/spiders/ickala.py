"""ickala.com: full catalog from the PrestaShop sitemap index (~42k products, one seller each)."""

from __future__ import annotations

import re

from partscan.parsers import ickala as parser
from partscan.spiders.base import ShopSitemapSpider

# https://ickala.com/<category-slug>/<id>-<slug>.html ; never query-string URLs (robots.txt).
PRODUCT_URL = re.compile(r"^https://ickala\.com/[^/?]+/\d+-[^/?]+\.html$")


class IckalaSpider(ShopSitemapSpider):
    name = "ickala"
    allowed_domains = ["ickala.com"]
    sitemap_urls = ["https://ickala.com/1_index_sitemap.xml"]  # /sitemap.xml is an HTML page

    def is_product_url(self, url: str) -> bool:
        return bool(PRODUCT_URL.match(url))

    def parse_product(self, response):
        yield from parser.parse_product(response.url, response.body)
