from pathlib import Path

import pytest

from partscan.parsers.ickala import OWN_SELLER, parse_product

FIX = Path(__file__).parent / "fixtures"


def offer(name: str, url: str = "https://ickala.com/x/1-x.html"):
    offers = parse_product(url, (FIX / f"ickala_{name}.html").read_bytes())
    assert len(offers) == 1
    return offers[0]


def test_marketplace_seller_min_qty_and_vat_price():
    o = offer("atmega")
    assert o.shop == "ickala"
    assert o.url == "https://ickala.com/atmega-series/46040-atmega328p-pu-dip.html"
    assert o.title == "ATMEGA328P-PU"
    assert o.mpn == "ATMEGA328P-PU"
    assert o.price_toman == 1_228_370  # 11,167,000 rial excl. VAT * 1.1 / 10
    assert o.in_stock is True
    assert o.seller == "گستر الکترونیک"
    assert o.min_qty == 2
    assert o.stock_qty == 31
    assert o.package == "DIP"
    assert o.shop_sku == "46040"
    assert o.authenticity == "unknown"
    assert o.category.endswith("سری AVR > سری atmega")


def test_own_stock_with_datasheet_and_brand():
    o = offer("7805")
    assert o.title == "L7805CV"
    assert o.mpn == "L7805CV"
    assert o.brand == "STMicroelectronics"
    assert o.price_toman == 83_160
    assert o.seller == OWN_SELLER  # schema sku "L7805CV-amanda" is not a seller name
    assert o.stock_qty == 2121
    assert o.package == "TO-220"
    assert o.datasheet_url == "https://ickala.com/downloads/128/l78xxcv.html"


def test_out_of_stock_and_persian_mpn_field():
    o = offer("esp32")
    assert o.in_stock is False
    assert o.stock_qty == 0
    assert o.min_qty == 3
    assert o.seller == "ارمغان الکترونیک"
    assert o.mpn == "ESP32"  # schema mpn holds the whole Persian title
    assert o.package == "BOARD"  # "ESP32 Dev Kit" is a dev board even though the title says ماژول


@pytest.mark.parametrize(
    ("name", "mpn", "price", "seller", "datasheet"),
    [
        ("atmega_au", "ATMEGA328P-AU", 957_990, "گستر الکترونیک", "controller=attachment"),
        ("lm2596", "LM2596-ADJ-MODULE", 415_800, OWN_SELLER, "/downloads/704/"),
        ("ne555", "NE555P", 132_770, OWN_SELLER, "/downloads/9623/"),
        ("uno", "", 1_885_620, "رادین الکترونیک", ""),
    ],
)
def test_other_fixtures(name, mpn, price, seller, datasheet):
    o = offer(name)
    assert o.mpn == mpn
    assert o.price_toman == price
    assert o.seller == seller
    assert o.in_stock is True
    assert (datasheet in o.datasheet_url) if datasheet else o.datasheet_url == ""
    assert "4-category" not in o.datasheet_url  # site-wide nav link, not this product's sheet


def test_non_product_page_yields_nothing():
    assert parse_product("https://ickala.com/", "<html><body id='index'></body></html>") == []


def test_used_suffix_is_refurbished_and_stripped_from_mpn():
    from partscan.parsers.ickala import _mpn

    assert _mpn("IR2110-used", "IR2110-used")[0] == "IR2110"
    html = (FIX / "ickala_ne555.html").read_text(encoding="utf-8").replace('"name": "NE555P"', '"name": "NE555P-used"', 1)
    o = parse_product("https://ickala.com/x/1-x.html", html)[0]
    assert o.authenticity == "refurbished"
    assert o.authenticity_raw == "used"


def test_page_without_a_json_ld_name_takes_its_title_from_the_heading():
    html = (FIX / "ickala_atmega.html").read_text(encoding="utf-8")
    html = html.replace('"name": "ATMEGA328P-PU"', '"name": ""').replace('"name":"ATMEGA328P-PU"', '"name":""')
    html = html.replace("var productName = ", "var removedProductName = ")
    offers = parse_product("https://ickala.com/x/1-x.html", html)
    assert len(offers) == 1
    assert offers[0].title  # never an empty title: the pipeline would drop the offer
