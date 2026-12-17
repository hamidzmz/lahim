"""roboeq.ir: product pages from shop-sitemap.xml (~18.6k), one Offer per seller."""

from __future__ import annotations

import re
from urllib.parse import unquote, urlsplit

from partscan.parsers.roboeq import parse_product
from partscan.spiders.base import ShopSitemapSpider

_PRODUCT = re.compile(r"^https://roboeq\.ir/products/detail/\d{7}/")
_HAS_DIGIT = re.compile(r"\d")
SLUG_WORDS = 3


class RoboeqSpider(ShopSitemapSpider):
    name = "roboeq"
    allowed_domains = ["roboeq.ir"]
    sitemap_urls = ["https://roboeq.ir/sitemap.xml"]
    sitemap_follow = [r"/shop-sitemap\.xml$"]  # skip the blog sitemaps

    def is_product_url(self, url: str) -> bool:
        return bool(_PRODUCT.match(url))

    def category_of(self, url: str) -> str:
        """The URL has no category, only a Persian slug that starts with the product type
        ("باتری-سکه-ای-...", "میکروکنترلر-ATMEGA328P-PU-DIP"). Keep the first few words without
        digits, so part numbers (fan7387, lm293dt) and words deep in the name (ماژول-کنترل-شارژ-باتری)
        do not trip the shared substring denylist."""
        slug = unquote(urlsplit(url).path).rstrip("/").rsplit("/", 1)[-1].lower()
        words = [w for w in slug.split("-") if w and not _HAS_DIGIT.search(w)]
        return "-".join(words[:SLUG_WORDS])

    def parse_product(self, response):
        yield from parse_product(response.url, response.body)
