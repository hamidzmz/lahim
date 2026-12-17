"""roboeq.ir product page -> one Offer per marketplace seller (price-break table, rial)."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from urllib.parse import unquote, urlsplit

from parsel import Selector

from partscan.items import Offer, PriceBreak
from partscan.normalize import (
    authenticity,
    best_mpn,
    clean_text,
    pack_qty,
    package,
    parse_int,
    rial_to_toman,
)

SHOP = "roboeq"
BASE = "https://roboeq.ir"

_ID = re.compile(r"/products/detail/(\d{5,})")
_BREAK_ID = re.compile(r"-(\d+)$")  # seller-<uuid>-<variant>-<min qty>
_NOT_A_BRAND = {"", "سایر", "متفرقه", "-"}


def _text(sel) -> str:
    return clean_text(" ".join(sel.xpath(".//text()").getall()))


def _json_ld(sel: Selector) -> list[dict]:
    blocks = []
    for raw in sel.css('script[type="application/ld+json"]::text').getall():
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        blocks.extend(data if isinstance(data, list) else [data])
    return blocks


def _params(sel: Selector) -> dict[str, str]:
    """Spec table: 'پارت نامبر' -> 'L7805CV', 'اصالت' -> 'اصل (Original)', ..."""
    params: dict[str, str] = {}
    for row in sel.xpath('//tr[td[contains(@class, "param-name")]]'):
        name = clean_text(" ".join(row.xpath('./td[contains(@class, "param-name")]//text()').getall()))
        value = clean_text(" ".join(row.xpath('./td[not(contains(@class, "param-name"))][1]//text()').getall()))
        if name and name not in params:
            params[name] = value
    return params


def _breaks(row, header_qty: list[int | None]) -> list[PriceBreak]:
    breaks: list[PriceBreak] = []
    for col, cell in enumerate(row.xpath("./td")[1:]):
        span = cell.css('span[id^="seller-"]')
        if not span:
            continue  # "-" = no price at this quantity
        price = parse_int(_text(span[0]))
        match = _BREAK_ID.search(span[0].attrib.get("id", ""))
        qty = int(match.group(1)) if match else (header_qty[col] if col < len(header_qty) else None)
        if price and qty:
            breaks.append(PriceBreak(min_qty=qty, unit_price_toman=rial_to_toman(price)))
    return sorted(breaks, key=lambda b: b.min_qty)


def parse_product(url: str, body: bytes | str) -> list[Offer]:
    sel = Selector(text=body.decode("utf-8", "replace") if isinstance(body, bytes) else body)
    canonical = sel.css('meta[property="og:url"]::attr(content)').get() or url
    product_id = _ID.search(canonical)
    ld = _json_ld(sel)
    product = next((b for b in ld if b.get("@type") == "Product"), {})
    if not product_id or not (product or sel.css("#sellers")):
        return []  # login redirect, search page, etc.
    crumbs = next((b for b in ld if b.get("@type") == "BreadcrumbList"), {})
    crumb_names = [clean_text(i.get("name")) for i in crumbs.get("itemListElement") or []]

    title = clean_text(product.get("name")) or re.sub(r"\s*\|[^|]*$", "", clean_text(sel.css("title::text").get()))
    params = _params(sel)
    slug = unquote(urlsplit(url).path).rstrip("/").rsplit("/", 1)[-1].replace("-", " ")
    english = params.get("عنوان انگلیسی", "")
    part_no = params.get("پارت نامبر", "")
    mpn, candidates = best_mpn(title, part_no, english)
    auth, auth_raw = authenticity(title, slug, english, params.get("اصالت", ""))
    pkg_raw = params.get("پکیج", "")
    brand = params.get("برند", "") or params.get("سازنده", "")
    datasheet = sel.xpath('//a[contains(@href, "/uploads/files/") and contains(@href, ".pdf")]/@href').get("")

    base = Offer(
        shop=SHOP,
        url=canonical,
        title=title,
        price_toman=None,
        in_stock=False,
        shop_sku=product_id.group(1),
        mpn=mpn,
        mpn_candidates=candidates,
        brand="" if brand in _NOT_A_BRAND else brand,
        package=package(f"{title} {pkg_raw} {english}", mpn) or pkg_raw.upper(),
        authenticity=auth,
        authenticity_raw=auth_raw,
        pack_qty=pack_qty(title),
        datasheet_url=datasheet,
        category=" > ".join(crumb_names[:-1]),
        image_url=sel.css('meta[property="og:image"]::attr(content)').get(""),
    )

    notify = sel.css("#notify_btn")
    page_buyable = bool(notify) and notify[0].attrib.get("disabled") is not None

    offers: list[Offer] = []
    for table in sel.css("#sellers table"):
        header_qty = [parse_int(_text(th)) for th in table.css("thead th")[1:]]
        for row in table.css("tbody > tr"):
            seller = _text(row.css(".seller-name"))
            if not seller:
                continue
            breaks = _breaks(row, header_qty)
            one_piece = next((b.unit_price_toman for b in breaks if b.min_qty == 1), None)
            cart = row.css(".seller-add-to-cart-btn")
            row_buyable = bool(cart) and cart[0].attrib.get("disabled") is None
            min_qty = parse_int(row.css("input.qty-input::attr(min)").get()) or 1
            if one_piece is None and breaks:
                one_piece = breaks[0].unit_price_toman  # seller sells only from a higher quantity
            offers.append(
                replace(
                    base,
                    seller=seller,
                    price_toman=one_piece,
                    in_stock=bool(breaks) and row_buyable and page_buyable,
                    price_breaks=breaks,
                    min_qty=max(1, min_qty),
                    mpn_candidates=list(candidates),
                )
            )
    return offers or [base]  # no seller rows: listed but not sold right now
