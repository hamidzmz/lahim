import json
from html import escape
from pathlib import Path

from scrapy.http import HtmlResponse, XmlResponse
from scrapy.utils.test import get_crawler

from partscan.normalize import unit_price
from partscan.parsers.giga import (
    is_product_page,
    matches_part,
    parse_product,
    parse_search,
)
from partscan.spiders.giga import GigaSpider

FIX = Path(__file__).parent / "fixtures"


def _search(name: str):
    return parse_search((FIX / f"giga_s_{name}.html").read_bytes())


def test_ne555_simple_cards_rial_to_toman_pack_and_original():
    offers, variable, next_url = _search("ne555")
    by_sku = {o.shop_sku: o for o in offers}
    assert set(by_sku) == {"109572", "101113", "14004"}
    assert variable == [("https://gigaelectronic.ir/?product=ysy-taymr-ne555-pkyj-dip-8", "آی سی تایمر NE555 پکیج DIP-8")]
    assert next_url is None

    orginal = by_sku["14004"]
    assert orginal.title == "آی سی NE555 DIP 8PIN ORGINAL"
    assert orginal.price_toman == 46_590  # 465,900 rial
    assert (orginal.authenticity, orginal.authenticity_raw) == ("original", "ORGINAL")
    assert orginal.pack_qty == 1
    assert orginal.in_stock is True
    assert orginal.mpn == "NE555"
    assert orginal.package == "DIP"
    assert orginal.url.startswith("https://gigaelectronic.ir/?product=")

    wholesale = by_sku["101113"]
    assert wholesale.price_toman == 803_000  # pack price, not the "(هر عدد ...)" unit price
    assert wholesale.pack_qty == 100
    assert unit_price(wholesale.price_toman, wholesale.pack_qty) == 8_030

    not_priced = by_sku["109572"]
    assert not_priced.price_toman is None
    assert not_priced.pack_qty == 2500
    assert not_priced.mpn == "NE555DR"
    assert not_priced.package == "SMD"


def test_atmega_copy_pack_and_out_of_stock():
    offers, variable, _ = _search("atmega")
    by_sku = {o.shop_sku: o for o in offers}
    copy = by_sku["76142"]
    assert copy.authenticity == "copy"
    assert copy.pack_qty == 20
    assert copy.price_toman == 6_380_000
    assert copy.mpn == "ATMEGA328P-AU"
    assert copy.package == "TQFP"

    original = by_sku["12401"]
    assert original.in_stock is False
    assert original.price_toman is None  # "ریال 0"
    assert original.authenticity == "original"
    assert len(variable) == 6


def test_lm2596_out_of_stock_and_7805_variable_urls():
    offers, _, _ = _search("lm2596")
    small_cap = next(o for o in offers if o.shop_sku == "129199")
    assert small_cap.in_stock is False and small_cap.price_toman is None
    assert small_cap.package == "MODULE"

    offers, variable, _ = _search("7805")
    assert {o.shop_sku for o in offers} == {"109596", "101111"}
    assert ("https://gigaelectronic.ir/?product=ysy-rgvlatvr-lm7805-pkyj-to-220",
            "آی سی رگولاتور LM7805 پکیج TO-220") in variable


def test_esp32_pagination_and_relevance():
    offers, variable, next_url = _search("esp32")
    assert next_url == "https://gigaelectronic.ir/?s=esp32&post_type=product&paged=2"
    assert len(offers) + len(variable) == 20
    titles = [o.title for o in offers] + [t for _, t in variable]
    relevant = [t for t in titles if matches_part(t, "ESP32")]
    assert not any("پاوربانک" in t for t in relevant)
    assert any("ESP32-CAM" in t for t in relevant)
    assert matches_part("میکروکنترلر ATMEGA328P-AU کپی", "ATMEGA328P-PU")
    assert not matches_part("برد بزرگ دسته کنترل K8", "ATMEGA328P")


# Trimmed from the live page of product 12217 (LM7805, variable by pack size).
_VARIATIONS = [
    {"attributes": {"attribute_pa_quantity-in-package": "1pcs"}, "display_price": 330000, "is_in_stock": True,
     "is_purchasable": True, "max_qty": 876, "min_qty": 1, "sku": "retailselling-70103578", "variation_id": 101826,
     "variation_is_active": True, "variation_is_visible": True},
    {"attributes": {"attribute_pa_quantity-in-package": "%d8%a8%d8%b3%d8%aa%d9%87-50-%d8%b9%d8%af%d8%af%db%8c"},
     "display_price": 14575000, "is_in_stock": True, "is_purchasable": True, "max_qty": 17, "min_qty": 1,
     "sku": "wholesaling-70103578", "variation_id": 101827, "variation_is_active": True, "variation_is_visible": True},
]
PRODUCT_PAGE = f"""<html><head>
<link rel="canonical" href="https://gigaelectronic.ir/?product=ysy-rgvlatvr-lm7805-pkyj-to-220" />
<meta property="og:image" content="https://gigaelectronic.ir/wp-content/uploads/2024/08/transistor-04.jpg" />
</head><body class="product-template-default single single-product postid-12217">
<h1 class="product_title entry-title">آی سی رگولاتور LM7805 پکیج TO-220</h1>
<form class="variations_form cart" action="https://gigaelectronic.ir/?product=ysy-rgvlatvr-lm7805-pkyj-to-220"
 method="post" data-product_id="12217" data-product_variations="{escape(json.dumps(_VARIATIONS))}">
<select id="pa_quantity-in-package" name="attribute_pa_quantity-in-package"
 data-attribute_name="attribute_pa_quantity-in-package"><option value="">یک گزینه را انتخاب کنید</option>
<option value="1pcs" selected>بسته 1 عددی (تکی)</option>
<option value="%d8%a8%d8%b3%d8%aa%d9%87-50-%d8%b9%d8%af%d8%af%db%8c">بسته 50 عددی</option></select>
</form>
<div class="product_meta"><span class="sku">70103578</span><span class="posted_in">
<a href="https://gigaelectronic.ir/?product_cat=ic">آی سی</a>, <a href="https://gigaelectronic.ir/?product_cat=regulator">رگولاتور</a></span></div>
</body></html>"""


def test_variable_product_one_offer_per_pack_variant():
    assert is_product_page(PRODUCT_PAGE)
    assert not is_product_page((FIX / "giga_s_7805.html").read_bytes())
    single, pack50 = parse_product("https://gigaelectronic.ir/?p=12217", PRODUCT_PAGE)

    assert single.url == "https://gigaelectronic.ir/?product=ysy-rgvlatvr-lm7805-pkyj-to-220&attribute_pa_quantity-in-package=1pcs"
    assert single.title == "آی سی رگولاتور LM7805 پکیج TO-220 - بسته 1 عددی (تکی)"
    assert (single.price_toman, single.pack_qty, single.stock_qty, single.shop_sku) == (33_000, 1, 876, "101826")

    assert pack50.url != single.url  # (shop, url, seller) is the DB key
    assert (pack50.price_toman, pack50.pack_qty, pack50.stock_qty) == (1_457_500, 50, 17)
    assert unit_price(pack50.price_toman, pack50.pack_qty) == 29_150
    for offer in (single, pack50):
        assert offer.in_stock is True
        assert offer.mpn == "LM7805"
        assert offer.package == "TO-220"
        assert offer.category == "آی سی > رگولاتور"
        assert offer.image_url.endswith("transistor-04.jpg")


# --- full-catalog spider (product sitemaps) ---------------------------------------------------

_PRODUCT_SITEMAP = b"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>https://gigaelectronic.ir/shop/</loc></url>
<url><loc>https://gigaelectronic.ir/?product=ysy-taymr-ne555-pkyj-dip-8</loc></url>
<url><loc>https://gigaelectronic.ir/?product=ysy-rgvlatvr-lm7805-pkyj-to-220</loc></url>
<url><loc>https://gigaelectronic.ir/?product_cat=ic</loc></url>
<url><loc>https://gigaelectronic.ir/?product=kabl-usb-type-c-1m</loc></url>
<url><loc>https://example.com/?product=elsewhere</loc></url>
</urlset>"""


def _giga_spider(**kwargs) -> GigaSpider:
    return GigaSpider.from_crawler(get_crawler(GigaSpider), **kwargs)


def _sitemap_urls(spider: GigaSpider, url: str, body: bytes) -> list[str]:
    return [r.url for r in spider._parse_sitemap(XmlResponse(url=url, body=body))]


def test_sitemap_index_follows_product_sitemaps_only():
    spider = _giga_spider()
    urls = _sitemap_urls(spider, "https://gigaelectronic.ir/sitemap_index.xml", (FIX / "giga_sm.html").read_bytes())
    assert urls == [
        "https://gigaelectronic.ir/product-sitemap.xml",
        *[f"https://gigaelectronic.ir/product-sitemap{n}.xml" for n in range(2, 7)],
    ]


def test_product_sitemap_yields_product_pages_only():
    spider = _giga_spider()
    urls = _sitemap_urls(spider, "https://gigaelectronic.ir/product-sitemap.xml", _PRODUCT_SITEMAP)
    assert urls == [
        "https://gigaelectronic.ir/?product=ysy-taymr-ne555-pkyj-dip-8",
        "https://gigaelectronic.ir/?product=ysy-rgvlatvr-lm7805-pkyj-to-220",
        "https://gigaelectronic.ir/?product=kabl-usb-type-c-1m",
    ]
    assert spider.is_product_url("https://gigaelectronic.ir/product/lm7805/")
    assert not spider.is_product_url("https://gigaelectronic.ir/?product=a&add-to-cart=1")


def test_pilot_limit_and_seed_filter():
    assert len(_sitemap_urls(_giga_spider(limit=1), "https://gigaelectronic.ir/p.xml", _PRODUCT_SITEMAP)) == 1
    seeded = _sitemap_urls(_giga_spider(seeds_only=1), "https://gigaelectronic.ir/p.xml", _PRODUCT_SITEMAP)
    assert seeded == [  # NE555 and LM7805 are seed parts; the USB cable is not
        "https://gigaelectronic.ir/?product=ysy-taymr-ne555-pkyj-dip-8",
        "https://gigaelectronic.ir/?product=ysy-rgvlatvr-lm7805-pkyj-to-220",
    ]


def test_sitemap_spider_parses_product_pages_and_skips_others():
    spider = _giga_spider()
    page = HtmlResponse(url="https://gigaelectronic.ir/?p=12217", body=PRODUCT_PAGE.encode(), encoding="utf-8")
    offers = list(spider.parse(page))
    assert [o.pack_qty for o in offers] == [1, 50]
    search = HtmlResponse(url="https://gigaelectronic.ir/?s=x", body=(FIX / "giga_s_7805.html").read_bytes())
    assert list(spider.parse(search)) == []
