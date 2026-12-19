"""The crawl supervisor's planning: which shards run, which ids each skytech shard owns, and how a finished log is read."""

import importlib.util
import sys
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("crawl_run", Path(__file__).resolve().parents[1] / "scripts" / "crawl_run.py")
crawl_run = importlib.util.module_from_spec(SPEC)
sys.modules["crawl_run"] = crawl_run  # a dataclass looks its module up here
SPEC.loader.exec_module(crawl_run)


def test_plan_parsing_and_default_covers_all_seven_shops():
    plan = crawl_run.parse_plan(crawl_run.DEFAULT_PLAN)
    assert set(plan) == {"ickala", "skytech", "giga", "eca", "roboeq", "voltatech", "electrohertz"}
    assert max(plan.values()) <= crawl_run.MAX_IN_FLIGHT_PER_SHOP  # the approved ceiling of requests in flight per shop


def test_a_plan_over_the_ceiling_is_refused():
    with pytest.raises(SystemExit):
        crawl_run.parse_plan("ickala=9")


def test_woocommerce_shops_always_run_one_shard():
    shards = crawl_run.make_shards({"voltatech": 4, "electrohertz": 2})
    assert [s.key for s in shards] == ["voltatech-s0", "electrohertz-s0"]
    assert all(s.args == [] for s in shards)


def test_sitemap_shops_get_shard_arguments():
    shards = crawl_run.make_shards({"ickala": 3})
    assert [s.args for s in shards] == [["-a", f"shard={i}", "-a", "shards=3"] for i in range(3)]


@pytest.mark.parametrize("n", [1, 2, 3, 5])
def test_skytech_id_ranges_are_contiguous_disjoint_and_cover_the_catalog(n):
    shards = crawl_run.make_shards({"skytech": n})
    ranges = []
    for s in shards:
        start = int(s.args[1].split("=")[1])
        stop = int(s.args[3].split("=")[1])
        ranges.append((start, stop))
    assert ranges[0][0] == crawl_run.SKYTECH_FIRST_ID
    assert ranges[-1][1] == crawl_run.SKYTECH_LAST_ID
    for (_, prev_stop), (next_start, _) in zip(ranges, ranges[1:]):
        assert next_start == prev_stop + 1  # no gap, no overlap
    assert all(lo <= hi for lo, hi in ranges)


def test_command_gives_each_shard_its_own_resume_state_and_database():
    run = crawl_run.Run("2026-12-19")
    shards = crawl_run.make_shards({"ickala": 2})
    cmds = [" ".join(run.command(s)) for s in shards]
    assert "ickala-s0" in cmds[0] and "ickala-s1" in cmds[1]
    # no two shards share a JOBDIR or a database file (a shared file made 23 shards wait on each other)
    jobdirs = {c.split("JOBDIR=")[1].split()[0] for c in cmds}
    dbs = {c.split("PARTSCAN_DB=")[1].split()[0] for c in cmds}
    assert len(jobdirs) == 2 and len(dbs) == 2
    assert all(d.endswith(".db") for d in dbs)
    assert "HTTPCACHE_ENABLED=False" in cmds[0]  # one file per page is off unless --cache is given
    cached = " ".join(crawl_run.Run("2026-12-19", cache=True).command(shards[0]))
    assert "HTTPCACHE_ENABLED=True" in cached and "HTTPCACHE_DIR=" in cached


def test_command_keeps_one_request_at_a_time_per_shard():
    run = crawl_run.Run("2026-12-19")
    shard = crawl_run.make_shards({"ickala": 2})[1]
    cmd = run.command(shard)
    assert "CONCURRENT_REQUESTS_PER_DOMAIN=1" in cmd  # one request at a time per shard
    assert cmd[cmd.index("crawl") + 1] == "ickala"


@pytest.mark.parametrize(
    ("log", "expected"),
    [
        ("INFO: Dumping Scrapy stats:\n{'finish_reason': 'finished',\n 'item_scraped_count': 5}", "done"),
        ("{'finish_reason': 'blocked: 5 consecutive block signals',", "blocked"),
        ("Traceback (most recent call last):\nOSError: boom", "crashed"),
        ("", "crashed"),
    ],
)
def test_a_log_is_read_as_done_blocked_or_crashed(tmp_path, log, expected):
    run = crawl_run.Run("t")
    run.logs = tmp_path
    shard = crawl_run.make_shards({"eca": 1})[0]
    (tmp_path / f"{shard.key}.log").write_text(log, encoding="utf-8")
    assert run.outcome(shard) == expected


def test_progress_is_read_from_the_last_scrapy_status_line(tmp_path):
    run = crawl_run.Run("t")
    run.logs = tmp_path
    shard = crawl_run.make_shards({"eca": 1})[0]
    (tmp_path / f"{shard.key}.log").write_text(
        "INFO: Crawled 10 pages (at 5 pages/min), scraped 9 items (at 5 items/min)\n"
        "INFO: Crawled 40 pages (at 30 pages/min), scraped 39 items (at 29 items/min)\n",
        encoding="utf-8",
    )
    run.refresh_progress(shard)
    assert (shard.pages, shard.rate, shard.items) == (40, 30, 39)
