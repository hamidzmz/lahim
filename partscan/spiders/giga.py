"""gigaelectronic.ir: public product search per seed part, product pages for variable products.

The Store API answers 403 and robots.txt allows everything, so the classic search page
(`/?s=<part>&post_type=product`) is the discovery route. Never logs in, adds to cart or POSTs.
"""

from __future__ import annotations

from urllib.parse import quote_plus

import scrapy

from partscan.items import Offer
from partscan.parsers.giga import is_product_page, matches_part, parse_product, parse_search
from partscan.spiders.base import ShopSearchSpider

MAX_PAGES = 3  # results pages per part; later pages are mostly description-only hits


def prefer_part(offer: Offer, part: str) -> Offer:
    """Titles name several chips ("ESP32 ... CP2102"); pick the candidate that matches the query."""
    hit = next((c for c in offer.mpn_candidates if matches_part(c, part)), "")
    if hit:
        offer.mpn = hit
    return offer


class GigaSpider(ShopSearchSpider):
    name = "giga"
    allowed_domains = ["gigaelectronic.ir"]

    def search_url(self, part: str) -> str:
        return f"https://gigaelectronic.ir/?s={quote_plus(part)}&post_type=product"

    def parse_results(self, response, part: str, page: int = 1):
        if is_product_page(response.body):  # WooCommerce jumps straight to the product on 1 hit
            for offer in parse_product(response.url, response.body):
                yield prefer_part(offer, part)
            return
        offers, variable, next_url = parse_search(response.body)
        variable = [(url, title) for url, title in variable if matches_part(title, part)]
        for offer in offers:
            if matches_part(offer.title, part):
                yield prefer_part(offer, part)
        for url, _title in variable:
            yield scrapy.Request(url, callback=self.parse_product_page, cb_kwargs={"part": part})
        relevant = any(matches_part(o.title, part) for o in offers) or bool(variable)
        if next_url and relevant and page < MAX_PAGES:
            yield response.follow(next_url, callback=self.parse, cb_kwargs={"part": part, "page": page + 1})

    def parse(self, response, part: str, page: int = 1):
        yield from self.parse_results(response, part, page)

    def parse_product_page(self, response, part: str):
        for offer in parse_product(response.url, response.body):
            yield prefer_part(offer, part)
