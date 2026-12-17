"""The one record every shop parser produces: a single purchasable offer."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PriceBreak:
    min_qty: int
    unit_price_toman: int


@dataclass
class Offer:
    shop: str  # key in data/shops.yaml, e.g. "ickala"
    url: str  # canonical product page a user can open
    title: str  # exactly as the shop wrote it
    price_toman: int | None  # price of one sellable unit (a pack if pack_qty > 1), VAT included; None = unknown/not sold
    in_stock: bool | None
    seller: str = ""  # marketplace sub-seller (ickala, roboeq); "" for single-seller shops
    shop_sku: str = ""  # the shop's own id/SKU, for dedup
    mpn: str = ""  # best-guess manufacturer part number, upper-case, e.g. "ATMEGA328P-PU"
    mpn_candidates: list[str] = field(default_factory=list)
    brand: str = ""
    package: str = ""  # normalized: DIP, SMD, TQFP, SOIC, TO-220, MODULE, BOARD, ...
    authenticity: str = "unknown"  # original | copy | genuine | refurbished | unknown
    authenticity_raw: str = ""  # the shop's own wording that led to the flag
    pack_qty: int = 1  # pieces per sellable unit
    unit_price_toman: int | None = None  # price per single piece
    price_breaks: list[PriceBreak] = field(default_factory=list)  # per-piece price by min quantity
    min_qty: int = 1
    stock_qty: int | None = None
    datasheet_url: str = ""
    category: str = ""
    image_url: str = ""
    fetched_at: str = ""  # ISO timestamp, set by the pipeline
