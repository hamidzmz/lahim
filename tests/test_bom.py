from pathlib import Path

import pytest

from partscan.bom.optimize import offer_cost
from partscan.bom.parse import parse_bom


@pytest.mark.parametrize("text,qty,query", [
    ("2x 10k resistor", 2, "10k resistor"),
    ("10k resistor x2", 2, "10k resistor"),
    ("NE555 * 3", 3, "NE555"),
    ("دو تا مقاومت 10k", 2, "مقاومت 10k"),
    ("۳ عدد LM7805", 3, "LM7805"),
    ("LM2596 (4)", 4, "LM2596"),
    ("ATMEGA328P-PU", 1, "ATMEGA328P-PU"),
])
def test_free_text_lines(text, qty, query):
    line = parse_bom(text)[0]
    assert (line.qty, line.query) == (qty, query)


def test_csv_with_unquoted_commas_in_description():
    lines = parse_bom("qty,part,description\n1,ESP32 DevKit,ESP32-WROOM-32 dev board, 30 or 38 pin\n4,10k,resistor 1/4W\n")
    assert [(l.qty, l.query) for l in lines] == [(1, "ESP32 DevKit"), (4, "10k")]
    assert lines[0].note == "ESP32-WROOM-32 dev board, 30 or 38 pin"


def offer(**kw):
    base = dict(shop="s", seller="", title="t", url="u", authenticity="unknown", in_stock=1, price_flag="",
                price_toman=1000, unit_price_toman=1000, pack_qty=1, min_qty=1, stock_qty=None, price_breaks=[])
    return {**base, **kw}


def test_cost_respects_min_order_packs_breaks_and_stock():
    assert offer_cost(offer(min_qty=10), 2).total == 10_000  # must buy 10
    pack = offer_cost(offer(pack_qty=10, price_toman=5000, unit_price_toman=500), 12)
    assert (pack.units, pack.pieces, pack.total) == (2, 20, 10_000)
    brk = offer_cost(offer(price_breaks=[{"min_qty": 1, "unit_price_toman": 1000}, {"min_qty": 10, "unit_price_toman": 800}]), 10)
    assert brk.total == 8_000
    assert offer_cost(offer(stock_qty=3), 5) is None
    assert offer_cost(offer(price_flag="too_low"), 1) is None


DB = Path("data/parts.db")


@pytest.mark.skipif(not DB.exists(), reason="data/parts.db not built")
def test_optimized_plan_never_costs_more_than_buying_each_cheapest():
    from fastapi.testclient import TestClient

    from partscan.api.app import app

    client = TestClient(app)
    text = Path("data/seeds/boms/esp32_iot_node.csv").read_text(encoding="utf-8")
    plan = client.post("/api/bom", json={"text": text}).json()
    assert plan["total"] <= plan["baselines"]["cheapest_each_item"]["total"]
    assert plan["total"] == plan["items_total"] + plan["shipping_total"]
    originals = client.post("/api/bom", json={"text": text, "policy": "original"}).json()
    chosen = [l["choice"] for l in originals["lines"] if l["choice"]]
    assert chosen and all(c["authenticity"] in ("original", "genuine") for c in chosen)
