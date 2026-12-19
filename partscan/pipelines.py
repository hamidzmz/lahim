"""Validate offers, derive per-piece price, upsert into SQLite."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

from scrapy.exceptions import DropItem

from partscan.items import Offer
from partscan.normalize import unit_price

SCHEMA = """
CREATE TABLE IF NOT EXISTS offers (
    shop TEXT NOT NULL,
    url TEXT NOT NULL,
    seller TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    price_toman INTEGER,
    unit_price_toman INTEGER,
    in_stock INTEGER,
    stock_qty INTEGER,
    shop_sku TEXT,
    mpn TEXT,
    mpn_candidates TEXT,
    brand TEXT,
    package TEXT,
    authenticity TEXT,
    authenticity_raw TEXT,
    pack_qty INTEGER,
    price_breaks TEXT,
    min_qty INTEGER,
    datasheet_url TEXT,
    category TEXT,
    image_url TEXT,
    fetched_at TEXT,
    PRIMARY KEY (shop, url, seller)
);
CREATE INDEX IF NOT EXISTS offers_mpn ON offers (mpn);
"""

# Prices outside this band are parse errors or placeholders, not offers (toman per piece).
MIN_UNIT_PRICE = 100
MAX_UNIT_PRICE = 500_000_000


class ValidatePipeline:
    def __init__(self, crawler):
        self.crawler = crawler

    @classmethod
    def from_crawler(cls, crawler):
        return cls(crawler)

    def process_item(self, item: Offer):
        spider = self.crawler.spider
        if not item.title or not item.url:
            raise DropItem("missing title/url")
        if item.price_toman is not None and item.price_toman <= 0:
            item.price_toman = None  # "0" means not priced / out of stock on several shops
        if item.unit_price_toman is None:
            item.unit_price_toman = unit_price(item.price_toman, item.pack_qty)
        if item.unit_price_toman is not None and not MIN_UNIT_PRICE <= item.unit_price_toman <= MAX_UNIT_PRICE:
            spider.logger.warning("Implausible unit price %s on %s", item.unit_price_toman, item.url)
            item.price_toman = item.unit_price_toman = None
        if item.price_toman is None and item.in_stock:
            item.in_stock = None
        item.fetched_at = datetime.now(UTC).isoformat(timespec="seconds")
        return item


class SQLitePipeline:
    def __init__(self, crawler, path: str):
        self.crawler = crawler
        self.path = path
        self.conn: sqlite3.Connection | None = None
        self.count = 0

    @classmethod
    def from_crawler(cls, crawler):
        return cls(crawler, crawler.settings.get("PARTSCAN_DB", "data/parts.db"))

    def open_spider(self):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        # One process per shop writes to the same file: WAL, autocommit (never hold the write lock while
        # the event loop is busy, e.g. parsing a 15 MB sitemap) and a generous lock timeout.
        self.conn = sqlite3.connect(self.path, timeout=120, isolation_level=None)
        self.conn.execute("PRAGMA journal_mode=WAL")
        # WAL with synchronous=NORMAL flushes the log at checkpoints, not on every commit: a power cut can lose the
        # last few seconds, never corrupt the file. Per-item flushes made 23 shards wait on a slow disk.
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.executescript(SCHEMA)

    def close_spider(self):
        if self.conn:
            self.conn.commit()
            self.conn.close()
        self.crawler.spider.logger.info("SQLite: %d offers written to %s", self.count, self.path)

    def process_item(self, item: Offer):
        row = asdict(item)
        row["mpn_candidates"] = json.dumps(row["mpn_candidates"], ensure_ascii=False)
        row["price_breaks"] = json.dumps(row["price_breaks"], ensure_ascii=False)
        row["in_stock"] = None if row["in_stock"] is None else int(row["in_stock"])
        cols = ", ".join(row)
        marks = ", ".join(f":{k}" for k in row)
        self.conn.execute(f"INSERT OR REPLACE INTO offers ({cols}) VALUES ({marks})", row)
        self.count += 1
        if self.count % 200 == 0:
            self.conn.commit()
        return item
