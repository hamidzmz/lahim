from pathlib import Path

from partscan.items import PriceBreak
from partscan.parsers.eca import parse_product

FIX = Path(__file__).parent / "fixtures"


def offer(name: str):
    offers = parse_product("https://eshop.eca.ir/x/1-x.html", (FIX / f"eca_{name}.html").read_bytes())
    assert len(offers) == 1
    return offers[0]


def test_regulator_price_datasheet_and_encoded_url():
    o = offer("7805")
    assert o.shop == "eca"
    assert o.title == "رگولاتور 5+ ولت L7805CV پکیج TO-220"
    assert o.mpn == "L7805CV"
    assert o.price_toman == 31_000
    assert o.in_stock is True
    assert o.stock_qty is None  # 999999 placeholder
    assert o.package == "TO-220"
    assert o.shop_sku == "535"
    assert o.datasheet_url == "https://server4.eca.ir/eshop/000/regulator/7805.pdf"
    assert o.url.startswith("https://eshop.eca.ir/%D8%B1")  # percent-encoded, never index.php?id_product=
    assert "?" not in o.url
    assert o.seller == ""


def test_quantity_discount_table():
    o = offer("atmega")
    assert o.mpn == "ATMEGA328P-PU"
    assert o.price_toman == 623_000
    assert o.package == "DIP"
    assert o.price_breaks == [PriceBreak(10, 616_770), PriceBreak(50, 610_540), PriceBreak(100, 604_310)]
    assert o.category == "قطعات و تجهیزات الکترونیکی > میکروکنترلر و پروسسور > ATMEL"
    assert o.authenticity == "unknown"


def test_out_of_stock_has_no_price():
    o = offer("lm2596")
    assert o.price_toman is None
    assert o.in_stock is False
    assert o.price_breaks == []
    assert o.mpn == "LM2596"
    assert o.package == "MODULE"


def test_other_fixtures():
    assert offer("ne555").price_toman == 10_100
    assert offer("ne555").price_breaks[0] == PriceBreak(100, 9_898)
    assert offer("atmega_pb").mpn == "ATMEGA328PB-U"
    assert offer("atmega_pb").package == "TQFP"
    uno = offer("uno")
    assert uno.brand == "Arduino"
    assert uno.price_toman == 1_340_000
    assert uno.package == "BOARD"
    assert offer("esp32").price_toman == 1_220_000
    assert offer("uno_ch340").price_toman == 970_000


def test_home_page_fallback_is_skipped():
    assert parse_product("https://eshop.eca.ir/", "<html><body id='index'></body></html>") == []


def test_package_token_is_not_an_mpn():
    from partscan.parsers.eca import _mpn

    assert _mpn("کریستال 18.432MHZ پکیج HC-49US")[0] == ""
    assert _mpn("میکروکنترلر ATMEGA328PB-U پکیج SMD TQFP-32")[0] == "ATMEGA328PB-U"
    assert _mpn("LCD کاراکتری 4x20 بک لایت سبز")[0] == ""
    assert _mpn("پین هدر 1x40 نری استاندارد")[0] == ""
