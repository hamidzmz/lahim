"""Shards split a sitemap crawl into disjoint slices that together cover the whole catalog."""

import pytest

from partscan.spiders.base import ShopSitemapSpider, shard_of


class _Spider(ShopSitemapSpider):
    name = "shard_test"
    allowed_domains = ["example.test"]
    sitemap_urls = ["https://example.test/sitemap.xml"]

    def is_product_url(self, url: str) -> bool:
        return "/p/" in url


URLS = [f"https://example.test/p/{i}-part-{i}.html" for i in range(600)]


def entries(urls):
    return [{"loc": u} for u in urls]


def kept(**kwargs) -> set[str]:
    return {e["loc"] for e in _Spider(**kwargs).sitemap_filter(entries(URLS))}


def test_shard_of_is_stable_and_in_range():
    assert shard_of(URLS[0], 3) == shard_of(URLS[0], 3)
    assert {shard_of(u, 4) for u in URLS} <= {0, 1, 2, 3}


@pytest.mark.parametrize("shards", [2, 3, 5])
def test_shards_are_disjoint_and_cover_everything(shards):
    parts = [kept(shard=i, shards=shards) for i in range(shards)]
    assert set().union(*parts) == set(URLS)
    assert sum(len(p) for p in parts) == len(URLS)  # no URL in two shards


def test_shards_are_balanced():
    sizes = [len(kept(shard=i, shards=3)) for i in range(3)]
    assert max(sizes) - min(sizes) < 0.2 * len(URLS) / 3 + 20


def test_one_shard_is_the_whole_catalog():
    assert kept() == set(URLS)
    assert kept(shard=0, shards=1) == set(URLS)


def test_nested_sitemaps_are_followed_by_every_shard():
    nested = [{"loc": "https://example.test/sitemap-2.xml"}]
    assert list(_Spider(shard=1, shards=3).sitemap_filter(nested)) == nested


def test_shard_outside_range_is_rejected():
    with pytest.raises(ValueError):
        _Spider(shard=3, shards=3)


def test_pilot_limit_applies_inside_a_shard():
    spider = _Spider(shard=0, shards=2, limit=5)
    assert len(list(spider.sitemap_filter(entries(URLS)))) == 5
