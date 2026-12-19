from pathlib import Path

from partscan.parsers.skytech import parse_page
from partscan.spiders.skytech import SkytechSearchSpider, SkytechSpider

FIX = Path(__file__).parent / "fixtures"
SEARCH = "https://www.skytech.ir/SearchPart.aspx?Part_Name=X"


def offers(name: str, url: str = SEARCH):
    return parse_page(url, (FIX / f"sky_{name}.html").read_bytes())


def by_id(items):
    return {o.shop_sku: o for o in items}


def test_search_rows_rial_to_toman_with_breaks():
    items = by_id(offers("s_atmega"))
    assert len(items) == 5
    mcu = items["380"]
    assert mcu.url == "https://www.skytech.ir/product_details.aspx?ID_Parts=380"
    assert mcu.mpn == "ATMEGA328P-PU"
    assert mcu.price_toman == 919_368  # 9,193,680 rial
    assert [(b.min_qty, b.unit_price_toman) for b in mcu.price_breaks] == [
        (1, 919_368),
        (10, 876_360),
        (100, 859_157),
        (1000, 850_555),
    ]
    assert (mcu.stock_qty, mcu.in_stock) == (115, True)
    assert mcu.package == "DIP"
    assert (mcu.authenticity, mcu.authenticity_raw) == ("original", "ORIGINAL(distributor)")
    nano = items["75"]
    assert (nano.stock_qty, nano.in_stock) == (0, False)


def test_board_is_not_its_microcontroller():
    uno = by_id(offers("s_atmega"))["4"]
    assert uno.package == "BOARD"
    assert uno.mpn == ""


def test_authenticity_icons():
    items = by_id(offers("s_7805"))
    assert len(items) == 18
    good = items["270"]
    assert (good.mpn, good.price_toman, good.stock_qty, good.authenticity) == ("L7805CV", 71_010, 185, "original")
    assert good.package == "TO-220"
    refurb = items["19332"]
    assert (refurb.mpn, refurb.authenticity, refurb.in_stock) == ("L7805CV", "refurbished", False)
    assert items["13337"].authenticity == "copy"  # KA7805ETU, Notoriginal(copy).png


def test_ne555_and_lm2596():
    ne = by_id(offers("s_ne555"))
    assert (ne["2860"].mpn, ne["2860"].price_toman, ne["2860"].stock_qty) == ("NE555P", 58_392, 591)
    assert ne["441"].package == "SOIC"
    assert ne["6983"].package == "MODULE"
    lm = by_id(offers("s_lm2596"))
    assert lm["2015"].authenticity == "copy"
    assert lm["24454"].mpn == "LM2596S-ADJ/NOPB"


def test_detail_page_matches_search_row():
    detail = offers("pd380", "https://www.skytech.ir/product_details.aspx?ID_Parts=380&ATMEGA328P-PU")
    assert len(detail) == 1
    d = detail[0]
    row = by_id(offers("s_atmega"))["380"]
    assert d.url == row.url
    assert d.price_toman == row.price_toman == 919_368
    assert d.price_breaks == row.price_breaks
    assert (d.stock_qty, d.mpn, d.package, d.authenticity) == (115, "ATMEGA328P-PU", "DIP", "original")
    assert d.datasheet_url == "https://www.skytech.ir/DownLoad/File/9001_ATMEGA328P.pdf"
    assert d.category.startswith("Embedded Processors & Controllers")


def test_login_page_yields_nothing():
    assert offers("foreign") == []


def test_search_url():
    spider = SkytechSearchSpider(parts="ATMEGA328P-PU,LM2596S-ADJ/NOPB")
    assert spider.search_url("ATMEGA328P-PU") == "https://www.skytech.ir/SearchPart.aspx?Part_Name=ATMEGA328P-PU"
    assert spider.search_url("LM2596S-ADJ/NOPB").endswith("Part_Name=LM2596S-ADJ%2FNOPB")


def test_catalog_spider_asks_for_every_part_id_once():
    urls = [u for u in SkytechSpider(max_id=5).part_ids()]
    assert urls == [1, 2, 3, 4, 5]
    pilot = SkytechSpider(start_id=380, limit=3).part_ids()
    assert list(pilot) == [380, 381, 382]
    assert list(SkytechSpider(start_id=31999, limit=10).part_ids()) == [31999, 32000]


def test_catalog_spider_parses_detail_and_ignores_missing_ids():
    import asyncio

    from scrapy.http import HtmlResponse

    spider = SkytechSpider(max_id=2)

    async def collect():
        return [r async for r in spider.start()]

    requests = asyncio.run(collect())
    assert [r.url for r in requests] == [
        "https://www.skytech.ir/product_details.aspx?ID_Parts=1",
        "https://www.skytech.ir/product_details.aspx?ID_Parts=2",
    ]
    url = "https://www.skytech.ir/product_details.aspx?ID_Parts=380"
    found = list(spider.parse(HtmlResponse(url=url, body=(FIX / "sky_pd380.html").read_bytes()), part_id=380))
    assert [(o.shop_sku, o.mpn, o.url) for o in found] == [("380", "ATMEGA328P-PU", url)]
    missing = HtmlResponse(url="https://www.skytech.ir/404.aspx", body=(FIX / "sky_foreign.html").read_bytes())
    assert list(spider.parse(missing, part_id=999999)) == []
    assert spider.found == 1


def test_catalog_spider_accepts_requests_queued_by_the_old_search_spider():
    from scrapy.http import HtmlResponse

    url = "https://www.skytech.ir/product_details.aspx?ID_Parts=380"
    response = HtmlResponse(url=url, body=(FIX / "sky_pd380.html").read_bytes())
    assert len(list(SkytechSpider().parse(response, part="ATMEGA328P-PU"))) == 1
