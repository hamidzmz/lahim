from pathlib import Path

from partscan.parsers.roboeq import parse_product
from partscan.spiders.roboeq import RoboeqSpider

FIX = Path(__file__).parent / "fixtures"
URL = "https://roboeq.ir/products/detail/0860680/میکروکنترلر-ATMEGA328P-PU-DIP/"


def offers(name: str, url: str = URL):
    return parse_product(url, (FIX / f"rq_{name}.html").read_bytes())


def by_seller(items):
    return {o.seller: o for o in items}


def test_atmega_one_offer_per_seller_with_breaks():
    items = offers("atmega")
    sellers = by_seller(items)
    assert set(sellers) == {"تکنوجو", "مگا الکترونیک"}
    tek = sellers["تکنوجو"]
    assert tek.price_toman == 697_000  # 6,970,000 rial
    assert [(b.min_qty, b.unit_price_toman) for b in tek.price_breaks] == [
        (1, 697_000),
        (25, 686_000),
        (50, 684_000),
        (100, 683_000),
    ]  # the 300+ column is "-"
    assert sellers["مگا الکترونیک"].price_toman == 924_000
    for o in items:
        assert o.shop == "roboeq"
        assert o.url == "https://roboeq.ir/products/detail/0860680"
        assert o.shop_sku == "0860680"
        assert o.mpn == "ATMEGA328P-PU"  # title wins over the spec table's "ATMEGA328P-U"
        assert o.package == "DIP"
        assert o.brand == "ATMEL"
        assert o.authenticity == "original"
        assert o.in_stock is True
        assert o.min_qty == 1
        assert o.category == "نیمه هادی > پردازنده Embedded > میکروکنترلر"
        assert o.datasheet_url.endswith(".pdf")


def test_break_quantities_come_from_the_page():
    o = by_seller(offers("ne555_norm"))["روبوایکیو"]
    assert [b.min_qty for b in o.price_breaks] == [1, 100, 500, 1000, 5000, 10000]
    assert o.price_toman == 9_930
    assert offers("7805")[0].price_breaks[1].min_qty == 50


def test_min_qty_is_per_seller():
    sellers = by_seller(offers("ne555_norm"))
    assert sellers["روبوایکیو"].min_qty == 1
    assert sellers["الکترونیک یاران"].min_qty == 4
    assert sellers["الکتروسهیل"].min_qty == 5


def test_authenticity_flags():
    assert {o.authenticity for o in offers("atmega_copy")} == {"copy"}
    assert {o.authenticity for o in offers("ne555_norm")} == {"copy"}
    assert {o.authenticity for o in offers("7805_norm")} == {"copy"}
    italy = offers("uno_italy")
    assert [(o.seller, o.price_toman, o.authenticity) for o in italy] == [("الکتروسهیل", 13_200_000, "genuine")]
    assert {o.authenticity for o in offers("ne555")} == {"original"}


def test_mpn_and_package_fall_back_to_spec_table():
    o = offers("7805")[0]
    assert o.mpn == "L7805CV"  # title is just "رگولاتور 5 ولت 7805"
    assert o.package == "TO-220"
    assert len(offers("7805")) == 9
    assert offers("lm2596")[0].package == "MODULE"
    assert offers("uno")[0].package == "BOARD"


def test_login_page_yields_nothing():
    assert offers("foreign") == []


def test_spider_category_is_slug_without_part_numbers():
    spider = RoboeqSpider()
    assert spider.is_product_url(URL)
    assert not spider.is_product_url("https://roboeq.ir/search/q/new/")
    assert spider.category_of("https://roboeq.ir/products/detail/0100472/فیلامنت-پرینتر-سه-بعدی-ABS/").startswith("فیلامنت")
    # "fan7387" / "lm293dt" must not trip the shared denylist ("fan", "3d")
    assert "fan" not in spider.category_of("https://roboeq.ir/products/detail/0300001/آی-سی-گیت-درایور-smd-fan7387/")
    assert "3d" not in spider.category_of("https://roboeq.ir/products/detail/0300002/آی-سی-مقایسه-کننده-smd-lm293dt/")


# Out-of-stock layout seen in the pilot (e.g. /products/detail/0101040): the notify button is
# enabled, the buy box says "ناموجود با امکان تامین", and the seller row still shows prices.
_OUT_OF_STOCK = """<html><head>
<meta property="og:url" content="https://roboeq.ir/products/detail/0101040" />
<script type="application/ld+json">{"@type":"Product","name":"موتور گیربکس 12 ولت 500 دور ZGA25RP","sku":"0101040"}</script>
</head><body>
<span>ناموجود با امکان تامین</span>
<button type="button" id="notify_btn" class="btn-outline teal-500 w-full mb-2" data-id="0101040">
<span>موجود شد بهم خبر بده</span></button>
<div id="sellers"><table id="non_chinese_sellers"><thead><tr>
<th>نام فروشنده داخلی</th><th>۱+ <small>عدد</small></th><th>۲۵+ <small>عدد</small></th></tr></thead>
<tbody>%s</tbody></table></div></body></html>"""
_ROW = """<tr><td><span class="seller-name"><a href="/shop/x/">روبوایکیو</a></span></td>
<td><span id="seller-603985ae-1a4c-62d2-9f33-f38ae99fce2c-100-1" class="rial-symbol">23,800,000</span></td>
<td><span id="seller-603985ae-1a4c-62d2-9f33-f38ae99fce2c-100-25" class="rial-symbol">22,900,000</span></td>
<td><form><input class="qty-input" type="number" min="1" />
<button type="button" class="req-btn teal-500 seller-add-to-cart-btn h-full ">x</button></form></td></tr>"""


def test_out_of_stock_keeps_price_but_flags_stock():
    [o] = parse_product("https://roboeq.ir/products/detail/0101040/x/", _OUT_OF_STOCK % _ROW)
    assert (o.seller, o.price_toman, o.in_stock) == ("روبوایکیو", 2_380_000, False)
    assert [b.min_qty for b in o.price_breaks] == [1, 25]


def test_no_sellers_yields_one_unpriced_offer():
    [o] = parse_product("https://roboeq.ir/products/detail/0101040/x/", _OUT_OF_STOCK % "")
    assert (o.seller, o.price_toman, o.in_stock, o.shop_sku) == ("", None, False, "0101040")
