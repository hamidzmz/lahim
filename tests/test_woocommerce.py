from pathlib import Path

from partscan.parsers.woocommerce import parse_page

FIX = Path(__file__).parent / "fixtures"


def test_electrohertz_ne555_search_page():
    offers = parse_page("electrohertz", (FIX / "electrohertz.ir_ne555.json").read_bytes())
    assert offers, "fixture should yield offers"
    for offer in offers:
        assert offer.shop == "electrohertz"
        assert offer.url.startswith("https://electrohertz.ir/")
        assert offer.title
    tester = next(o for o in offers if "تستر" in o.title)
    assert tester.in_stock is False
    assert tester.package == "MODULE"


def test_price_is_toman_and_copy_flag():
    offers = parse_page("electrohertz", (FIX / "electrohertz.ir_7805.json").read_bytes())
    copies = [o for o in offers if o.authenticity == "copy"]
    assert copies, "electrohertz marks copies with -copy"
    priced = [o for o in offers if o.price_toman]
    assert all(1_000 <= o.price_toman <= 5_000_000 for o in priced)
