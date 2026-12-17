"""WooCommerce Store API (`/wp-json/wc/store/v1/products`) -> Offers. Used by voltatech, electrohertz."""

from __future__ import annotations

import json
import re
from urllib.parse import unquote

from partscan.items import Offer
from partscan.normalize import (
    authenticity,
    best_mpn,
    clean_text,
    pack_qty,
    package,
    parse_int,
)

_DATASHEET = re.compile(r'href="([^"]+\.pdf)"', re.I)


def _price_toman(prices: dict) -> int | None:
    raw = parse_int(prices.get("price"))
    if raw is None:
        return None
    raw = raw // (10 ** int(prices.get("currency_minor_unit") or 0))
    code = (prices.get("currency_code") or "").upper()
    return round(raw / 10) if code == "IRR" else raw  # IRT = toman


def parse_product(shop: str, product: dict) -> Offer:
    title = clean_text(product.get("name"))
    sku = clean_text(product.get("sku"))
    slug = unquote(product.get("slug") or "")
    short = clean_text(re.sub(r"<[^>]+>", " ", product.get("short_description") or ""))
    mpn, candidates = best_mpn(title, sku)
    auth, auth_raw = authenticity(title, sku, slug)
    cats = [clean_text(c.get("name")) for c in product.get("categories") or []]
    images = product.get("images") or []
    datasheet = _DATASHEET.search(product.get("description") or "")
    in_stock = bool(product.get("is_in_stock")) and not product.get("is_on_backorder")
    minimum = int((product.get("add_to_cart") or {}).get("minimum") or 1)
    return Offer(
        shop=shop,
        url=product.get("permalink") or "",
        title=title,
        price_toman=_price_toman(product.get("prices") or {}),
        in_stock=in_stock,
        shop_sku=str(product.get("id")),
        mpn=mpn,
        mpn_candidates=candidates,
        package=package(title, mpn),
        authenticity=auth,
        authenticity_raw=auth_raw,
        pack_qty=pack_qty(title, short),
        min_qty=max(1, minimum),
        stock_qty=product.get("low_stock_remaining"),
        datasheet_url=datasheet.group(1) if datasheet else "",
        category=" > ".join(cats),
        image_url=(images[0].get("src") if images else "") or "",
    )


def parse_page(shop: str, body: bytes | str) -> list[Offer]:
    data = json.loads(body)
    return [parse_product(shop, p) for p in data if p.get("type") != "variation"]
