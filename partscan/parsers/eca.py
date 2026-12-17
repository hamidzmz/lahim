"""eshop.eca.ir product page (PrestaShop 1.7) -> one Offer.

No schema.org Product. The PrestaShop `#product-details[data-product]` JSON plus the
`product:price:amount` meta tag (rial) carry everything. Price 0 / `available_for_order == '0'`
means out of stock. `quantity` is a 999999 placeholder, not real stock.
"""

from __future__ import annotations

import json
import re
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

SHOP = "eca"
FAKE_STOCK = 99_999  # quantities at or above this are placeholders
# Titles say "... پکیج HC-49US"; the token after "پکیج" is a package, never the part number.
_PACKAGE_WORD = re.compile(r"پکیج\s+(?:SMD\s+)?([A-Za-z0-9\-]+)", re.I)

_DIMENSION = re.compile(r"^\d+X\d+$")  # "1X40" pin headers, "4X20" LCDs, "64X128" GLCDs


def _mpn(title: str) -> tuple[str, list[str]]:
    packages = {m.upper() for m in _PACKAGE_WORD.findall(title)}
    candidates = [c for c in best_mpn(title)[1] if c not in packages and not _DIMENSION.match(c)]
    return (candidates[0] if candidates else ""), candidates


def _price_breaks(sel: Selector, product: dict, price_rial: int | None) -> list[PriceBreak]:
    if not price_rial:
        return []
    breaks: list[PriceBreak] = []
    # Rendered table: "10 | 1% | 616,770 تومان" (toman per piece).
    for row in sel.css("table.table-product-discounts tbody tr"):
        cells = [clean_text(c.xpath("string()").get()) for c in row.css("td")]
        if len(cells) >= 3:
            qty, unit = parse_int(cells[0]), parse_int(cells[-1])
            if qty and unit:
                breaks.append(PriceBreak(qty, unit))
    if breaks:
        return breaks
    for rule in product.get("quantity_discounts") or []:
        qty = parse_int(rule.get("from_quantity"))
        reduction = float(rule.get("reduction") or 0)
        if not qty:
            continue
        if rule.get("reduction_type") == "percentage":
            unit_rial = price_rial * (1 - reduction)
        else:
            unit_rial = price_rial - reduction
        breaks.append(PriceBreak(qty, round(unit_rial / 10)))
    return breaks


def parse_product(url: str, body: bytes | str) -> list[Offer]:
    sel = Selector(text=body.decode("utf-8", "replace") if isinstance(body, bytes) else body)
    if sel.xpath("//body/@id").get() != "product":
        return []  # e.g. an unencoded URL that fell back to the home page
    raw = sel.css("#product-details::attr(data-product)").get()
    if not raw:
        return []
    try:
        product = json.loads(raw)
    except ValueError:
        return []

    title = clean_text(product.get("name")) or clean_text(
        sel.css('meta[property="og:title"]::attr(content)').get()
    )
    price_rial = parse_int(sel.css('meta[property="product:price:amount"]::attr(content)').get())
    if price_rial is None:
        price_rial = parse_int(product.get("price_amount"))
    price_rial = price_rial or None  # 0 = not sold right now
    orderable = str(product.get("available_for_order")) == "1"
    in_stock = bool(price_rial) and orderable

    quantity = parse_int(product.get("quantity"))
    stock = quantity if quantity is not None and 0 <= quantity < FAKE_STOCK else None

    page_url = sel.css('meta[property="og:url"]::attr(content)').get() or url
    slug = unquote(urlsplit(page_url).path)
    mpn, candidates = _mpn(title)  # not the slug: its hyphens glue words into fake MPNs
    auth, auth_raw = authenticity(title, slug)
    crumbs = [clean_text(c) for c in sel.css("[itemtype*=BreadcrumbList] [itemprop=name]::text").getall()]
    category = " > ".join(crumbs[1:-1]) or clean_text(product.get("category_name"))
    datasheet = next(
        (h for h in sel.xpath("//a/@href").getall() if h.lower().split("?")[0].endswith(".pdf")), ""
    )

    return [
        Offer(
            shop=SHOP,
            url=page_url,
            title=title,
            price_toman=rial_to_toman(price_rial),
            in_stock=in_stock,
            shop_sku=str(product.get("id_product") or ""),
            mpn=mpn,
            mpn_candidates=candidates,
            brand=clean_text(product.get("manufacturer_name")),
            package=package(title, mpn),
            authenticity=auth,
            authenticity_raw=auth_raw,
            pack_qty=pack_qty(title),
            price_breaks=_price_breaks(sel, product, price_rial),
            min_qty=max(1, parse_int(product.get("minimal_quantity")) or 1),
            stock_qty=stock,
            datasheet_url=datasheet,
            category=category,
            image_url=sel.css('meta[property="og:image"]::attr(content)').get() or "",
        )
    ]
