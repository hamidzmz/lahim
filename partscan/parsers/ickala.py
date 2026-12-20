"""ickala.com product page (PrestaShop 1.6 marketplace) -> one Offer.

Sources, most trusted first:
- the page's JS vars (`productPrice` is tax-included rial, `quantityAvailable`, `minimalQuantity`);
- the schema.org Product JSON-LD (name, mpn, brand, image, availability, tax-excluded price);
- the marketplace seller box `.mp_shop_seller_detail`.

The "other sellers" list further down the page belongs to *other* products; never read it.
"""

from __future__ import annotations

import json
import re
from urllib.parse import unquote, urlsplit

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

SHOP = "ickala"
OWN_SELLER = "آی سی کالا"  # products ickala stocks itself have no marketplace seller box
_PERSIAN = re.compile(r"[؀-ۿ]")


def _js_var(html: str, name: str) -> str | None:
    match = re.search(rf"\bvar {name}=('([^']*)'|[^;]*);", html)
    if not match:
        return None
    return match.group(2) if match.group(2) is not None else match.group(1)


def _json_ld(sel: Selector) -> tuple[dict, list[str]]:
    product: dict = {}
    crumbs: list[str] = []
    for raw in sel.xpath('//script[@type="application/ld+json"]/text()').getall():
        try:
            data = json.loads(raw, strict=False)
        except ValueError:
            continue
        if not isinstance(data, dict):
            continue
        if data.get("@type") == "Product" and not product:
            product = data
        elif data.get("@type") == "BreadcrumbList":
            crumbs = [clean_text(i.get("name")) for i in data.get("itemListElement") or []]
    return product, crumbs


def _seller(sel: Selector, sku: str) -> str:
    name = clean_text(sel.css(".mp_shop_seller_detail .name a").xpath("string()").get())
    if name:
        return name
    if sku.startswith("فروشگاه:"):
        return clean_text(sku.split(":", 1)[1])
    return OWN_SELLER


_USED = re.compile(r"(?:^|[-_ ])used(?![A-Za-z])", re.I)  # "IR2110-used": second-hand stock
_DIMENSION = re.compile(r"^\d+X\d+$")  # "1X40" pin headers, "4X20" LCDs


def _mpn(ld_mpn: str, title: str) -> tuple[str, list[str]]:
    """Schema mpn is usually the part number, but sometimes the whole Persian title."""
    ld_mpn, title = _USED.sub("", ld_mpn), _USED.sub("", title)
    candidates = best_mpn(title)[1]
    if ld_mpn and not _PERSIAN.search(ld_mpn) and " " not in ld_mpn:
        candidates = [ld_mpn.upper()] + [c for c in candidates if c != ld_mpn.upper()]
    elif ld_mpn:
        candidates = best_mpn(ld_mpn, title)[1]
    candidates = [c for c in candidates if not _DIMENSION.match(c)]
    return (candidates[0] if candidates else ""), candidates


_PACKAGE_PHRASE = re.compile(r"(?:پکیج|package|بسته بندی)\s*:?\s*([A-Za-z0-9\-]{2,15})", re.I)


def _package(title: str, mpn: str, slug: str, description: str) -> str:
    """Titles are often a bare part number; fall back to the slug, then "پکیج X" in the description."""
    found = package(title, mpn) or package(slug.replace("-", " "))
    if not found:
        match = _PACKAGE_PHRASE.search(clean_text(description))
        found = package(match.group(1)) if match else ""
    return found


def _datasheet(sel: Selector) -> str:
    for href in sel.xpath("//a/@href").getall():
        if re.search(r"ickala\.com/downloads/\d+/", href) or "controller=attachment" in href:
            return href
    return ""


_HEADING_PREFIX = re.compile(r"^\s*مشخصات،?\s*دیتاشیت،?\s*قیمت\s*و\s*خرید\s*")


def _heading_title(sel: Selector) -> str:
    """Title of the few pages that carry no JSON-LD name: the page heading without the shop's boilerplate prefix."""
    heading = clean_text(sel.css("h1::text").get()) or clean_text(sel.xpath("//meta[@property='og:title']/@content").get())
    return clean_text(_HEADING_PREFIX.sub("", heading))


def parse_product(url: str, body: bytes | str) -> list[Offer]:
    html = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    sel = Selector(text=html)
    if sel.xpath("//body/@id").get() != "product":
        return []
    ld, crumbs = _json_ld(sel)
    if not ld and _js_var(html, "id_product") is None:
        return []

    title = clean_text(ld.get("name")) or clean_text(_js_var(html, "productName")) or _heading_title(sel)
    sku = clean_text(ld.get("sku") or _js_var(html, "productReference"))
    offers = ld.get("offers") or {}

    # Tax-included rial; fall back to the tax-excluded schema price plus the page's tax rate.
    price_rial = parse_int(_js_var(html, "productPrice"))
    if not price_rial:
        excl = parse_int(offers.get("price"))
        rate = float(_js_var(html, "taxRate") or 10)
        price_rial = round(excl * (1 + rate / 100)) if excl else None
    price = rial_to_toman(price_rial) or None

    availability = offers.get("availability") or ""
    stock = parse_int(_js_var(html, "quantityAvailable"))
    if availability:
        in_stock: bool | None = availability.endswith("InStock")
    else:
        in_stock = None if stock is None else stock > 0
    min_qty = parse_int(_js_var(html, "minimalQuantity")) or parse_int(
        sel.css("#minimal_quantity_label::text").get()
    )

    slug = unquote(urlsplit(url).path)
    mpn, candidates = _mpn(clean_text(ld.get("mpn")), title)
    brand = clean_text((ld.get("brand") or {}).get("name"))
    auth, auth_raw = authenticity(title, slug)
    used = _USED.search(title)
    if auth == "unknown" and used:
        auth, auth_raw = "refurbished", used.group(0).strip("-_ ")
    category = " > ".join(c for c in crumbs if c)
    image = ld.get("image") or ""

    return [
        Offer(
            shop=SHOP,
            url=ld.get("url") or url,
            title=title,
            price_toman=price,
            in_stock=in_stock,
            seller=_seller(sel, sku),
            shop_sku=str(ld.get("@id") or _js_var(html, "id_product") or ""),
            mpn=mpn,
            mpn_candidates=candidates,
            brand="" if brand in ("", "متفرقه") else brand,
            package=_package(title, mpn, slug.rsplit("/", 1)[-1], ld.get("description") or ""),
            authenticity=auth,
            authenticity_raw=auth_raw,
            pack_qty=pack_qty(title),
            min_qty=max(1, min_qty or 1),
            stock_qty=stock,
            datasheet_url=_datasheet(sel),
            category=category,
            image_url=image if isinstance(image, str) else "",
        )
    ]
