"""skytech.ir (ASP.NET) search results and product pages -> Offers. Prices are rial.

`SearchPart.aspx?Part_Name=<pn>` lists every part whose name contains <pn>; an exact match
redirects (302) to `product_details.aspx?ID_Parts=<id>`, so both layouts are parsed here.
"""

from __future__ import annotations

import re
from urllib.parse import urljoin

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

SHOP = "skytech"
BASE = "https://www.skytech.ir/"

_ID = re.compile(r"ID_Parts=(\d+)", re.I)
# Quality badge images: ORIGINAL(distributor).png, Notoriginal(copy).png, Refurbished.png.
# The other badge (1.png, 0.97.png, ...) is not about authenticity.
_QUALITY_ICON = re.compile(r"Icon/((?:not)?original[^/\"']*|refurb[^/\"']*)\.(?:png|jpe?g|gif)$", re.I)
_SIZE = re.compile(r"^\d+(\.\d+)?(INCH|MM|CM)$|^\d+X\d+$", re.I)  # screen size, resolution
_MPN_LIKE = re.compile(r"^(?=.*[A-Za-z])(?=.*\d)[A-Za-z0-9][\w\-./+#]{3,}$")


def product_url(part_id: str) -> str:
    """One canonical url per part; search rows and redirected detail pages must agree."""
    return f"{BASE}product_details.aspx?ID_Parts={part_id}"


def _text(sel) -> str:
    return clean_text(" ".join(sel.xpath(".//text()").getall())) if sel else ""


def _mpn(part: str, pkg: str) -> tuple[str, list[str]]:
    """Skytech's part field is usually the exact MPN; boards/modules get a product name instead."""
    _, candidates = best_mpn(part)
    candidates = [c for c in candidates if not _SIZE.match(c)]  # "3.5INCH" is a screen size
    mpn = candidates[0] if candidates else ""
    if _MPN_LIKE.match(part) and not _SIZE.match(part):
        return part.upper(), [part.upper(), *[c for c in candidates if c != part.upper()]]
    first = part.split()[0] if part.split() else ""
    if _MPN_LIKE.match(first) and first.upper() in candidates:
        return first.upper(), candidates
    if pkg in ("BOARD", "MODULE"):
        return "", candidates  # "ARDUINO UNO R3 (DIP Version Atmega328P)" is not an ATMEGA328P
    return mpn, candidates


def _offer(
    *,
    part_id: str,
    part: str,
    description_fa: str,
    package_raw: str,
    quality: str,
    prices: list[tuple[int, int | None]],
    stock: int | None,
    datasheet: str = "",
    category: str = "",
    image: str = "",
) -> Offer:
    title = clean_text(f"{description_fa} {part}") if description_fa else part
    # The shop's own package field wins over words in the title ("UNO R3 (DIP Version ...)" is a BOARD).
    pkg = package(package_raw) or clean_text(package_raw).upper() or package(title)
    mpn, candidates = _mpn(part, pkg)
    if not pkg:
        pkg = package(title, mpn)
    auth, auth_raw = authenticity(quality) if quality else ("unknown", "")
    breaks = [PriceBreak(qty, rial_to_toman(rial)) for qty, rial in prices if rial]
    one_piece = next((b.unit_price_toman for b in breaks if b.min_qty == 1), None)
    return Offer(
        shop=SHOP,
        url=product_url(part_id),
        title=title,
        price_toman=one_piece,
        in_stock=None if stock is None else stock > 0,
        shop_sku=part_id,
        mpn=mpn,
        mpn_candidates=candidates,
        package=pkg,
        authenticity=auth,
        authenticity_raw=quality if auth != "unknown" else auth_raw,
        pack_qty=pack_qty(part),
        price_breaks=sorted(breaks, key=lambda b: b.min_qty),
        stock_qty=stock,
        datasheet_url=datasheet,
        category=category,
        image_url=image,
    )


def _search_rows(sel: Selector, page_url: str) -> list[Offer]:
    offers = []
    for row in sel.xpath('//div[@class="thumbnail"][.//span[contains(@id, "DataList1_Label3_")]]'):

        def span(key: str, _row=row) -> str:
            return _text(_row.xpath(f'.//span[re:test(@id, "DataList1_{key}_\\d+$")]'))

        href = row.xpath('.//a[contains(@href, "ID_Parts=")]/@href').get("")
        part_id = _ID.search(href)
        part = span("Label3")
        if not part_id or not part:
            continue
        qty_labels = [parse_int(t) for t in row.xpath('.//h5[re:test(text(), "^\\s*\\d+\\s*:")]/text()').getall()]
        price_keys = ["Pre_PRICELabel", "New_PRICELabel", "New2_PRICELabel", "New3_PRICELabel"]
        quantities = qty_labels if len(qty_labels) == len(price_keys) else [1, 10, 100, 1000]
        prices = [(qty, parse_int(span(key))) for qty, key in zip(quantities, price_keys)]
        quality = next((m.group(1) for src in row.css("img::attr(src)").getall() if (m := _QUALITY_ICON.search(src))), "")
        image = row.xpath('.//img[contains(@src, "images/Parts/")]/@src').get("")
        offers.append(
            _offer(
                part_id=part_id.group(1),
                part=part,
                description_fa=span("Label5"),
                package_raw=span("Label6"),
                quality=quality,
                prices=prices,
                stock=parse_int(span("Label1")),
                category=span("Label5"),
                image=urljoin(page_url, image) if image else "",
            )
        )
    return offers


def _detail(sel: Selector, page_url: str) -> list[Offer]:
    def span(element_id: str) -> str:
        return _text(sel.xpath(f'//span[@id="{element_id}"]'))

    action = sel.css("form#form1::attr(action)").get("") or page_url
    part_id = _ID.search(action) or _ID.search(page_url)
    part = span("DataList21_Label7_0")
    if not part_id or not part:
        return []
    prices = [(1, parse_int(span("DataList21_Label1_0")))]
    for price_id, qty_id in (("Label11", "Label10"), ("Label12", "Label13"), ("Label2", "Label3")):
        qty = parse_int(span(f"DataList21_{qty_id}_0"))
        if qty:
            prices.append((qty, parse_int(span(f"DataList21_{price_id}_0"))))
    datasheet = sel.xpath('//table[@id="GridView3"]//a[contains(translate(@href, "PDF", "pdf"), ".pdf")]/@href').get("")
    crumbs = [
        _text(s)
        for s in sel.xpath('//ul[contains(@class, "breadcrumb")]//span[starts-with(@id, "DataList4_")]')
        if not s.attrib.get("id", "").startswith("DataList4_Part_Name")
    ]
    image = sel.xpath(f'//img[contains(@src, "images/S/{part_id.group(1)}-")]/@src').get("")
    return [
        _offer(
            part_id=part_id.group(1),
            part=part,
            description_fa=span("DataList21_Label23_0"),
            package_raw=span("DataList21_Label21_0"),
            quality=span("DataList21_Label22_0"),
            prices=prices,
            stock=parse_int(span("Label9")),
            datasheet=urljoin(page_url, datasheet.replace("\\", "/")) if datasheet else "",
            category=" > ".join(c for c in crumbs if c),
            image=urljoin(page_url, image) if image else "",
        )
    ]


def parse_page(url: str, body: bytes | str) -> list[Offer]:
    """Search results page or product detail page; anything else (login, error) -> []."""
    sel = Selector(text=body.decode("utf-8", "replace") if isinstance(body, bytes) else body)
    if sel.xpath('//span[@id="DataList21_Label7_0"]'):
        return _detail(sel, url)
    return _search_rows(sel, url)
