"""gigaelectronic.ir (WooCommerce + Woodmart theme, Store API blocked) -> Offers.

Two page types:
- search results (`/?s=<part>&post_type=product`): one card per product. Simple products become
  Offers directly; variable products only show a "from" price, so their URLs are returned for a
  product-page fetch.
- product page: variable products embed every variant in `data-product_variations`; each
  purchasable variant (usually a pack size, e.g. "بسته 50 عددی") becomes its own Offer.

All prices on giga are in RIAL.
"""

from __future__ import annotations

import json
import re
from urllib.parse import unquote

from parsel import Selector

from partscan.items import Offer
from partscan.normalize import (
    authenticity,
    best_mpn,
    clean_text,
    pack_qty,
    package,
    parse_int,
    rial_to_toman,
)

SHOP = "giga"
_DATASHEET = re.compile(r'href="([^"]+\.pdf)"', re.I)
_CAT_CLASS = re.compile(r"^product_cat-(.+)$")


def _price_toman(rial_text: str | int | None) -> int | None:
    toman = rial_to_toman(parse_int(rial_text))
    return toman if toman else None  # "ریال 0" = out of stock / not priced


def _slug(url: str) -> str:
    match = re.search(r"[?&]product=([^&]+)", url)
    return unquote(match.group(1)) if match else unquote(url.rstrip("/").rsplit("/", 1)[-1])


def _build(url: str, title: str, price: int | None, in_stock: bool | None, sku: str, **extra) -> Offer:
    mpn, candidates = best_mpn(title)
    auth, auth_raw = authenticity(title, _slug(url))
    offer = Offer(
        shop=SHOP,
        url=url,
        title=title,
        price_toman=price,
        in_stock=in_stock,
        shop_sku=sku,
        mpn=mpn,
        mpn_candidates=candidates,
        package=package(title, mpn),
        authenticity=auth,
        authenticity_raw=auth_raw,
        pack_qty=pack_qty(title),
    )
    for key, value in extra.items():
        setattr(offer, key, value)
    return offer


# --- search results ---------------------------------------------------------------------------


def _card_price(card: Selector) -> int | None:
    # The first amount is the sellable price; ".my-unit-price" holds "(هر عدد ...)" for packs.
    amounts = card.xpath(
        ".//*[contains(@class,'wrap-price')]//span[contains(@class,'woocommerce-Price-amount')]"
        "[not(ancestor::*[contains(@class,'my-unit-price')])]"
    )
    if not amounts:
        return None
    return _price_toman(" ".join(amounts[0].css("bdi ::text").getall()))


def parse_search(body: bytes | str) -> tuple[list[Offer], list[tuple[str, str]], str | None]:
    """Return (offers for simple products, (url, title) of variable products, next results page URL)."""
    sel = Selector(text=body.decode("utf-8") if isinstance(body, bytes) else body)
    offers: list[Offer] = []
    variable: list[tuple[str, str]] = []
    for card in sel.css("div.product-grid-item"):
        classes = card.attrib.get("class", "").split()
        link = card.css("h3.wd-entities-title a")
        url = link.attrib.get("href", "")
        title = clean_text(" ".join(link.css("::text").getall()))
        if not url or not title:
            continue
        if "product-type-variable" in classes:
            variable.append((url, title))
            continue
        stock_text = clean_text(card.css(".wd-product-stock::text").get())
        if "outofstock" in classes or stock_text == "ناموجود":
            in_stock = False
        elif "instock" in classes or stock_text == "موجود":
            in_stock = True
        else:
            in_stock = None
        cats = [m.group(1) for c in classes if (m := _CAT_CLASS.match(c))]
        offers.append(
            _build(
                url,
                title,
                _card_price(card),
                in_stock,
                card.attrib.get("data-id", ""),
                category=" > ".join(cats),
                image_url=card.css("img::attr(src)").get(""),
            )
        )
    next_url = sel.css("nav.woocommerce-pagination a.next::attr(href)").get()
    return offers, variable, next_url


# --- product page -----------------------------------------------------------------------------


def is_product_page(body: bytes | str) -> bool:
    text = body.decode("utf-8", "ignore") if isinstance(body, bytes) else body
    return bool(re.search(r'<body[^>]*class="[^"]*\bsingle-product\b', text))


def _option_labels(sel: Selector) -> dict[tuple[str, str], str]:
    """(attribute_<name>, option value) -> visible option label."""
    labels: dict[tuple[str, str], str] = {}
    for select in sel.css("form.variations_form select"):
        name = select.attrib.get("data-attribute_name") or select.attrib.get("name", "")
        for option in select.css("option"):
            value = option.attrib.get("value", "")
            if value:
                labels[(name, value)] = clean_text(option.css("::text").get())
    return labels


def parse_product(url: str, body: bytes | str) -> list[Offer]:
    """One Offer per variant of a variable product, or one Offer for a simple product page."""
    sel = Selector(text=body.decode("utf-8") if isinstance(body, bytes) else body)
    url = sel.css("link[rel=canonical]::attr(href)").get() or url
    title = clean_text(sel.css("h1.product_title::text").get() or sel.css("h1::text").get())
    sku = clean_text(sel.css(".product_meta .sku::text").get())
    cats = [clean_text(t) for t in sel.css(".product_meta .posted_in a::text").getall()]
    datasheet = _DATASHEET.search(sel.css("#tab-description").get() or "")
    common = {
        "category": " > ".join(cats),
        "image_url": sel.css("meta[property='og:image']::attr(content)").get(""),
        "datasheet_url": datasheet.group(1) if datasheet else "",
    }

    form = sel.css("form.variations_form")
    raw = form.attrib.get("data-product_variations", "") if form else ""
    variations = json.loads(raw) if raw and raw != "false" else []
    if not variations:  # simple product, or too many variants to embed
        # Elementor layout: no summary wrapper. Skip related-product cards (".product-grid-item").
        outside_cards = "[not(ancestor::*[contains(@class,'product-grid-item')])]"
        price_sel = sel.xpath(
            f"//p[contains(@class,'price')]{outside_cards}//span[contains(@class,'woocommerce-Price-amount')]"
            "[not(ancestor::*[contains(@class,'my-unit-price')])]"
        )
        price = _price_toman(" ".join(price_sel[0].css("bdi ::text").getall())) if price_sel else None
        stock_cls = sel.xpath(f"//p[contains(@class,'stock')]{outside_cards}/@class").get("")
        in_stock = True if "in-stock" in stock_cls else False if "out-of-stock" in stock_cls else None
        product_id = (
            sel.css("button[name=add-to-cart]::attr(value)").get()
            or (form.attrib.get("data-product_id", "") if form else "")
        )
        return [_build(url, title, price, in_stock, product_id or sku, **common)]

    labels = _option_labels(sel)
    offers = []
    for var in variations:
        if not var.get("variation_is_active", True) or not var.get("variation_is_visible", True):
            continue
        attrs = var.get("attributes") or {}
        names = [labels.get((key, value)) or clean_text(unquote(value)) for key, value in attrs.items() if value]
        query = "&".join(f"{key}={value}" for key, value in attrs.items() if value)
        var_url = f"{url}{'&' if '?' in url else '?'}{query}" if query else f"{url}#variation-{var['variation_id']}"
        var_title = f"{title} - {' - '.join(names)}" if names else title
        in_stock = bool(var.get("is_in_stock")) and bool(var.get("is_purchasable", True))
        max_qty = var.get("max_qty")
        offer = _build(
            var_url,
            var_title,
            _price_toman(var.get("display_price")),
            in_stock,
            str(var.get("variation_id", "")),
            min_qty=max(1, int(var.get("min_qty") or 1)),
            stock_qty=max_qty if isinstance(max_qty, int) and in_stock else None,
            **common,
        )
        offer.pack_qty = pack_qty(*names) if names else offer.pack_qty
        offers.append(offer)
    return offers


# --- relevance --------------------------------------------------------------------------------


def _alnum(text: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", clean_text(text).upper())


def matches_part(title: str, part: str) -> bool:
    """Search also hits descriptions (an ESP32 query returns a power-bank case); keep title hits only.

    Matches the full part number or its base before the first '-' (ATMEGA328P-PU -> ATMEGA328P).
    """
    needle = _alnum(part)
    base = _alnum(part.split("-", 1)[0])
    hay = _alnum(title)
    return bool(needle) and (needle in hay or (len(base) >= 4 and base in hay))
