"""Fold the per-shard crawl databases into one file.

    python scripts/merge_crawl_dbs.py --run 2026-12-19 [--into data/parts-2026-12-19.db] [--from <dir>]

Each shard of `scripts/crawl_run.py` writes its own SQLite file (no cross-process write contention). This copies
every offer into the target with INSERT OR REPLACE on the table's primary key (shop, url, seller), so running it
twice, or on a target that already holds earlier rows of the same run, gives the same result. Later shard files
win over earlier ones only for the same offer. The target must already have been built by a crawl pipeline, or is
created with the same schema.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from partscan.pipelines import SCHEMA  # noqa: E402


def shard_dir(run: str) -> Path:
    base = Path(os.environ.get("LAHIM_CRAWL_WORK") or (Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "lahim-crawl"))
    return base / run / "db"


def merge(target: Path, sources: list[Path]) -> dict[str, int]:
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, timeout=120, isolation_level=None)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    columns = [r[1] for r in conn.execute("PRAGMA table_info(offers)")]
    cols = ", ".join(columns)
    for src in sources:
        conn.execute(f"ATTACH DATABASE ? AS shard", (str(src),))
        try:
            conn.execute("BEGIN")
            conn.execute(f"INSERT OR REPLACE INTO offers ({cols}) SELECT {cols} FROM shard.offers")
            conn.execute("COMMIT")
        finally:
            conn.execute("DETACH DATABASE shard")
    counts = dict(conn.execute("SELECT shop, COUNT(*) FROM offers GROUP BY shop").fetchall())
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.close()
    return counts


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--into")
    ap.add_argument("--from", dest="src")
    args = ap.parse_args()
    source_dir = Path(args.src) if args.src else shard_dir(args.run)
    sources = sorted(source_dir.glob("*.db"))
    if not sources:
        print(f"no shard databases in {source_dir}")
        return 1
    target = Path(args.into) if args.into else ROOT / "data" / f"parts-{args.run}.db"
    counts = merge(target, sources)
    print(f"merged {len(sources)} shard databases into {target}")
    for shop, n in sorted(counts.items()):
        print(f"  {shop:13s} {n:7d}")
    print(f"  {'total':13s} {sum(counts.values()):7d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
