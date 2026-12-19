"""gigaelectronic.ir (WooCommerce, Store API answers 403).

Two spiders:
- `giga`: the whole catalog from the Yoast product sitemaps (`product-sitemap.xml`,
  `product-sitemap2.xml`, ...; about 6 files of up to 1,000 products when last saved). Every product
  page is parsed with `parse_product`, which yields one Offer per pack-size variant.
- `giga_search`: the older route, one public search (`/?s=<part>&post_type=product`) per seed part.

robots.txt allows everything and names `/?sitemap=1` as the sitemap. Never logs in, adds to cart or
POSTs. One request at a time, like every other shop.
"""

from __future__ import annotations

import re
from urllib.parse import quote_plus

import scrapy

from partscan.items import Offer
from partscan.parsers.giga import (
    is_product_page,
    matches_part,
    parse_product,
    parse_search,
)
from partscan.spiders.base import ShopSearchSpider, ShopSitemapSpider

MAX_PAGES = 3  # results pages per part; later pages are mostly description-only hits

# Product permalinks: plain (`/?product=<slug>`) as the shop serves them today, or pretty
# (`/product/<slug>/`) in case the permalink setting changes.
PRODUCT_URL = re.compile(r"^https://gigaelectronic\.ir/(?:\?product=[^&#/]+|product/[^/?#]+/?)$")


def prefer_part(offer: Offer, part: str) -> Offer:
    """Titles name several chips ("ESP32 ... CP2102"); pick the candidate that matches the query."""
    hit = next((c for c in offer.mpn_candidates if matches_part(c, part)), "")
    if hit:
        offer.mpn = hit
    return offer


class GigaSpider(ShopSitemapSpider):
    """Full catalog. `-a limit=N` for a pilot, `-a seeds_only=1` for seed-part slugs only."""

    name = "giga"
    allowed_domains = ["gigaelectronic.ir"]
    # sitemap_index.xml is Yoast's standard index; robots.txt names the same index as /?sitemap=1.
    sitemap_urls = ["https://gigaelectronic.ir/robots.txt", "https://gigaelectronic.ir/sitemap_index.xml"]
    sitemap_follow = [r"/product-sitemap\d*\.xml$", r"/sitemap_index\.xml$", r"/\?sitemap=1$"]
    # A small WooCommerce shop: keep to the project default of one request at a time.
    custom_settings = {
        "DOWNLOAD_DELAY": 1.0,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "AUTOTHROTTLE_TARGET_CONCURRENCY": 1.0,
    }

    def is_product_url(self, url: str) -> bool:
        return bool(PRODUCT_URL.match(url))

    def category_of(self, url: str) -> str:
        return ""  # giga URLs carry no category; the page's own category is kept on the Offer

    def parse_product(self, response):
        if not is_product_page(response.body):
            self.logger.warning("giga: not a product page: %s", response.url)
            return
        yield from parse_product(response.url, response.body)


class GigaSearchSpider(ShopSearchSpider):
    """Seed-part search only (the route used before the sitemap crawl)."""

    name = "giga_search"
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
