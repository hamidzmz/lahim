"""Measure the real crawl speed over a time window and estimate the time left per shop.

    python scripts/crawl_eta.py --run 2026-12-19 --window 420

Reads logs/<run>/status.json (written by crawl_run.py every 30 seconds) twice, `--window` seconds apart. The
totals are estimates of the catalog size (sitemap or id range), so the hours left are estimates too.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOTALS = {"skytech": 32000, "ickala": 42000, "giga": 6000, "eca": 17500, "roboeq": 18600}


def snap(run: str) -> tuple[float, dict[str, int], str]:
    doc = json.loads((ROOT / "logs" / run / "status.json").read_text(encoding="utf-8"))
    return time.time(), {shop: d["pages"] for shop, d in doc["shops"].items()}, doc["updated"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--window", type=int, default=300)
    args = ap.parse_args()
    t0, a, u0 = snap(args.run)
    print(f"start {u0}: {a}", flush=True)
    time.sleep(args.window)
    t1, b, u1 = snap(args.run)
    minutes = (t1 - t0) / 60
    print(f"end   {u1}: {b}\nwindow {minutes:.1f} min", flush=True)
    worst = 0.0
    for shop in a:
        rate = (b[shop] - a[shop]) / minutes
        total = TOTALS.get(shop)
        if not total:
            continue
        left = max(0, total - b[shop])
        hours = left / max(rate, 0.1) / 60
        worst = max(worst, hours)
        print(f"{shop:8s} {rate:6.1f} pages/min   ~{left:6d} left   ~{hours:5.1f} h", flush=True)
    print(f"slowest shop decides the finish: about {worst:.1f} h from now", flush=True)


if __name__ == "__main__":
    main()
