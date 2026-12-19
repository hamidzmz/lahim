"""Shared spider bases: sitemap-driven shops and part-number search shops."""

from __future__ import annotations

import re
import zlib
from pathlib import Path
from urllib.parse import unquote, urlsplit

import scrapy
from scrapy.spiders import SitemapSpider

SEEDS = Path(__file__).resolve().parents[2] / "data" / "seeds" / "parts.txt"

# Category slugs (any language) that are not electronic components. Matched as substrings of the
# URL's first path segment, after percent-decoding and lower-casing.
_DENY_WORDS = (
    r"oring|o-ring|screwdriver|پیچ-گوشتی|tool|ابزار|book|کتب|spray|اسپری|varnish|وارنیش|silicon$|سیلیکون"
    r"|bolt|پیچ|nylon|cable-tie|بست-کمری|drill|سوراخ|oscilloscope|اسیلوسکوپ|multimeter|مولتی-متر"
    r"|solder-sucker|قلع-کش|anti-static|lamp|لامپ|چراغ|lighting|روشنایی|filament|فیلامنت|پرینتر|3d"
    r"|battery|باتری|جاباتری|adaptor|آداپتور|شارژر-موبایل|کیس-پاوربانک|tv-box|تی-وی-باکس|car|خودرو|book"
    r"|fan|فن|ملخ|میکروسکوپ|ذره-بین|گیره|جعبه|کیف|پنس|انبردست|سشوار|کوره|ساختمان|خورشیدی"
)
# Match whole hyphen/underscore-separated words of the slug (optional plural "s"), so "فن" does not
# hit "میکروفن" and "car" does not hit "card-edge".
DENY_CATEGORY = re.compile(rf"(?:^|[-_])(?:{_DENY_WORDS})s?(?=[-_]|$)", re.I)

# Categories crawled first (core maker/BOM parts); everything else follows at lower priority.
CORE_CATEGORY = re.compile(
    r"micro|atmega|attiny|stm|avr|pic|arduino|آردوینو|esp|module|ماژول|sensor|سنسور|regulat|رگولاتور"
    r"|dc-to-dc|dc-dc|converter|timer|تایمر|opamp|op-amp|logic|mosfet|ماسفت|bjt|ترانزیستور|diode|دیود"
    r"|relay|رله|display|نمایشگر|lcd|oled|interface|واسط|driver|درایور|crystal|کریستال|eeprom|ic-parts|تراشه",
    re.I,
)


def first_path_segment(url: str) -> str:
    path = unquote(urlsplit(url).path).strip("/")
    return path.split("/", 1)[0].lower() if path else ""


def shard_of(url: str, shards: int) -> int:
    """Stable shard (0 .. shards-1) of a URL: the same URL always lands in the same shard, on every machine."""
    return zlib.crc32(url.encode("utf-8")) % shards


def seed_parts() -> list[str]:
    lines = SEEDS.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


def alnum_key(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def seed_keys() -> list[str]:
    """Seed part numbers as slug-matchable keys: full key plus the family stem before a suffix.

    "ATMEGA328P-PU" -> ATMEGA328PPU, ATMEGA328P; "L7805CV" -> L7805CV; "Arduino Uno" -> ARDUINOUNO.
    Keys shorter than 4 characters are dropped (too many false matches).
    """
    keys: set[str] = set()
    for part in seed_parts():
        keys.add(alnum_key(part))
        stem = re.split(r"[-\s]", part)[0]
        if len(alnum_key(stem)) >= 5:
            keys.add(alnum_key(stem))
    return sorted(k for k in keys if len(k) >= 4)


class ShopSitemapSpider(SitemapSpider):
    """Sitemap crawl with a category denylist and core-first priority.

    Subclasses set `name`, `allowed_domains`, `sitemap_urls`, optionally `sitemap_follow`,
    and implement `parse_product(response)` (yield Offers) and `is_product_url(url)`.
    Pass `-a limit=N` to stop after N product pages (pilot runs), and `-a seeds_only=1` to fetch only
    product URLs whose slug contains a seed part number (data/seeds/parts.txt): a few hundred pages
    instead of a whole catalog.
    `-a shards=N -a shard=I` crawls only the I-th of N disjoint slices of the catalog (by a stable hash of
    the product URL), so several processes can share one shop: run shards 0..N-1, each with its own JOBDIR.
    """

    # Large catalogs (10k-40k pages): ~2 requests/s per shop. AutoThrottle still backs off when the
    # shop slows down, and BlockDetectionMiddleware stops the spider on repeated block signals.
    custom_settings = {
        "DOWNLOAD_DELAY": 0.5,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 2,
        "AUTOTHROTTLE_TARGET_CONCURRENCY": 2.0,
    }

    def __init__(self, *args, limit: str | int = 0, seeds_only: str | int = 0, shard: str | int = 0, shards: str | int = 1, **kwargs):
        super().__init__(*args, **kwargs)
        self.shards = max(1, int(shards or 1))
        self.shard = int(shard or 0)
        if not 0 <= self.shard < self.shards:
            raise ValueError(f"shard {self.shard} is outside 0..{self.shards - 1}")
        self.limit = int(limit or 0)
        self.scheduled = 0
        self.seed_keys = seed_keys() if str(seeds_only) not in ("", "0", "false") else []

    def is_product_url(self, url: str) -> bool:
        raise NotImplementedError

    def category_of(self, url: str) -> str:
        return first_path_segment(url)

    def sitemap_filter(self, entries):
        for entry in entries:
            loc = entry["loc"]
            if loc.split("?", 1)[0].endswith((".xml", ".xml.gz")):
                yield entry  # nested sitemap
                continue
            if not self.is_product_url(loc) or DENY_CATEGORY.search(self.category_of(loc)):
                continue
            if self.seed_keys:
                slug = alnum_key(unquote(loc))
                if not any(key in slug for key in self.seed_keys):
                    continue
            if self.shards > 1 and shard_of(loc, self.shards) != self.shard:
                continue
            if self.limit and self.scheduled >= self.limit:
                continue
            self.scheduled += 1
            yield entry

    def _parse_sitemap(self, response):
        for request in super()._parse_sitemap(response):
            if CORE_CATEGORY.search(self.category_of(request.url)):
                request = request.replace(priority=10)
            yield request

    def parse(self, response):
        yield from self.parse_product(response)

    def parse_product(self, response):
        raise NotImplementedError


class ShopSearchSpider(scrapy.Spider):
    """Query a shop's public search page once per seed part number.

    Subclasses set `name`, `allowed_domains` and implement `search_url(part)` and
    `parse_results(response, part)`. `-a parts=A,B` overrides the seed list.
    """

    def __init__(self, *args, parts: str = "", **kwargs):
        super().__init__(*args, **kwargs)
        self.parts = [p.strip() for p in parts.split(",") if p.strip()] or seed_parts()

    def search_url(self, part: str) -> str:
        raise NotImplementedError

    async def start(self):
        for part in self.parts:
            yield scrapy.Request(self.search_url(part), cb_kwargs={"part": part})

    def parse(self, response, part: str):
        yield from self.parse_results(response, part)

    def parse_results(self, response, part: str):
        raise NotImplementedError
