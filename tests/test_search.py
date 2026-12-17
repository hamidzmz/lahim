"""Search behaviour on the crawled database (skipped when data/parts.db has not been built)."""

from pathlib import Path

import pytest

DB = Path("data/parts.db")
pytestmark = pytest.mark.skipif(not DB.exists(), reason="data/parts.db not built")


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient

    from partscan.api.app import app

    return TestClient(app)


def top_keys(client, q, **params):
    r = client.get("/api/search", params={"q": q, **params})
    assert r.status_code == 200
    return [h["part_key"] for h in r.json()["results"]]


def test_part_number_with_package_suffix_ranks_that_package_first(client):
    assert top_keys(client, "ATMEGA328P-PU")[0] == "chip:ATMEGA328P:DIP"


def test_maker_variants_resolve_to_one_part(client):
    for q in ("L7805CV", "LM7805", "7805"):
        assert top_keys(client, q)[0] == "chip:7805:TO-220", q


def test_persian_query_finds_board(client):
    assert top_keys(client, "آردوینو uno")[0] == "board:Arduino Uno"


def test_persian_resistor_value(client):
    assert top_keys(client, "مقاومت 10 کیلو")[0].startswith("passive:resistor 10kω")


def test_original_only_filter(client):
    r = client.get("/api/search", params={"q": "ne555", "original_only": True}).json()
    assert r["results"] and all(h["from_original"] for h in r["results"])


def test_from_prices_never_mix_authenticity(client):
    part = client.get("/api/parts/chip:ATMEGA328P:DIP").json()
    trusted = [o for o in part["offers"] if o["in_stock"] and not o["price_flag"] and o["unit_price_toman"]]
    copies = [o["unit_price_toman"] for o in trusted if o["authenticity"] == "copy"]
    originals = [o["unit_price_toman"] for o in trusted if o["authenticity"] in ("original", "genuine")]
    assert part["from_copy"] == min(copies)
    assert part["from_original"] == min(originals)


def test_unknown_part_404(client):
    assert client.get("/api/parts/chip:NOPE:DIP").status_code == 404
