"""Run a full crawl as several shards per shop under one supervisor, with no Claude session needed.

    python scripts/crawl_run.py start  --run 2026-12-19 [--plan skytech=8,ickala=8,giga=3,eca=2,roboeq=2,voltatech=1,electrohertz=1]
    python scripts/crawl_run.py status --run 2026-12-19
    python scripts/crawl_run.py stop   --run 2026-12-19      # graceful: shards save their resume state

What it does:
  * one process per shard: sitemap shops (ickala, eca, roboeq, giga) take `-a shard=I -a shards=N` (a stable hash
    of the product URL), skytech takes a contiguous range of product ids; each shard has its own resume folder
    (data/jobs/<run>/<shop>-sI) and log (logs/<run>/<shop>-sI.log); all write the same SQLite file in WAL mode
    (data/parts-<run>.db) and share the run's HTTP cache, so a page is never fetched twice;
  * each shard makes one request at a time (CONCURRENT_REQUESTS_PER_DOMAIN=1, AutoThrottle on), so a shop with N
    shards sees at most N requests in flight: this is the request volume the owner approved on 2026-12-19;
  * a shard that crashes is restarted with a growing wait; a shard that stops because the shop pushed back
    (403, challenge page: the BlockDetectionMiddleware closes it) is NOT restarted and the shop's other shards
    are stopped: a blocked shop is paused, never worked around (L5);
  * progress is written to logs/<run>/status.json every 30 seconds;
  * on Windows it asks the system not to idle-sleep while shards run (the same request a video player makes);
    it changes no setting and ends with the supervisor.
Run it from the repository root. To survive closing the terminal or Claude, start it from a scheduled task (see
docs/SCRAPING_PLAN.md, "Full run"): resume is automatic because every shard has its own JOBDIR.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Sized on 2026-12-19 for a finish within about 4 hours: remaining pages divided by 210 minutes, over the measured
# rate of one shard (skytech ~20 pages/min, ickala ~25, giga ~12, eca and roboeq ~40). In flight per shop = shards.
DEFAULT_PLAN = "skytech=8,ickala=8,giga=3,eca=2,roboeq=2,voltatech=1,electrohertz=1"
MAX_IN_FLIGHT_PER_SHOP = 8  # the ceiling the owner approved on 2026-12-19
SKYTECH_FIRST_ID, SKYTECH_LAST_ID = 1, 32000
WOO = {"voltatech", "electrohertz"}  # one API request per 100 products: a single shard is enough
POLL_SECONDS = 15
STATUS_SECONDS = 30
START_STAGGER_SECONDS = 4
MAX_RESTARTS = 25
FINISHED = re.compile(r"'finish_reason': 'finished'")
BLOCKED = re.compile(r"'finish_reason': 'blocked")
PROGRESS = re.compile(r"Crawled (\d+) pages \(at (\d+) pages/min\), scraped (\d+) items")


@dataclass
class Shard:
    shop: str
    index: int
    shards: int
    args: list[str]
    proc: subprocess.Popen | None = None
    state: str = "pending"  # pending running done blocked failed stopped
    restarts: int = 0
    next_start: float = 0.0
    pages: int = 0
    rate: int = 0
    items: int = 0
    extra: dict = field(default_factory=dict)

    @property
    def key(self) -> str:
        return f"{self.shop}-s{self.index}"


def parse_plan(text: str) -> dict[str, int]:
    plan: dict[str, int] = {}
    for part in text.split(","):
        shop, _, n = part.partition("=")
        count = max(1, int(n or 1))
        if count > MAX_IN_FLIGHT_PER_SHOP:
            raise SystemExit(f"{shop.strip()}: {count} shards is over the approved ceiling of {MAX_IN_FLIGHT_PER_SHOP} requests in flight per shop")
        plan[shop.strip()] = count
    return plan


def make_shards(plan: dict[str, int]) -> list[Shard]:
    shards: list[Shard] = []
    for shop, n in plan.items():
        n = 1 if shop in WOO else n
        for i in range(n):
            if shop == "skytech":
                span = SKYTECH_LAST_ID - SKYTECH_FIRST_ID + 1
                lo = SKYTECH_FIRST_ID + span * i // n
                hi = SKYTECH_FIRST_ID + span * (i + 1) // n - 1
                args = ["-a", f"start_id={lo}", "-a", f"max_id={hi}"]
            elif n > 1:
                args = ["-a", f"shard={i}", "-a", f"shards={n}"]
            else:
                args = []
            shards.append(Shard(shop, i, n, args))
    return shards


class Run:
    def __init__(self, run: str, cache: bool = False):
        self.run = run
        self.logs = ROOT / "logs" / run
        # Resume state and the shard databases are written all the time, so they go on a fast local disk
        # (default: %LOCALAPPDATA%/lahim-crawl/<run>; override with LAHIM_CRAWL_WORK). On 2026-12-19 the
        # project drive was saturated by small writes (disk time over 500%, 70-215 ms per write) and 23 shards
        # stalled for 10-33 s at a time. `scripts/merge_crawl_dbs.py` folds the shard databases into
        # data/parts-<run>.db when the crawl is done.
        base = Path(os.environ.get("LAHIM_CRAWL_WORK") or (Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "lahim-crawl"))
        self.work = base / run
        self.jobs = self.work / "jobs"
        self.shard_dbs = self.work / "db"
        self.db = f"data/parts-{run}.db"  # the merged result
        self.cache = cache  # one cache file per page is the heaviest small-write load: off unless asked for
        self.python = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        self.stop_file = self.logs / "STOP"
        self.status_file = self.logs / "status.json"

    def log_path(self, s: Shard) -> Path:
        return self.logs / f"{s.key}.log"

    def command(self, s: Shard) -> list[str]:
        return [
            str(self.python), "-m", "scrapy", "crawl", s.shop, *s.args,
            "-s", f"JOBDIR={(self.jobs / s.key).as_posix()}",
            "-s", f"PARTSCAN_DB={(self.shard_dbs / (s.key + '.db')).as_posix()}",
            "-s", f"HTTPCACHE_ENABLED={'True' if self.cache else 'False'}",
            *(["-s", f"HTTPCACHE_DIR={(self.work / 'httpcache').as_posix()}"] if self.cache else []),
            "-s", "CONCURRENT_REQUESTS_PER_DOMAIN=1",
            "--logfile", self.log_path(s).as_posix(),
        ]

    def launch(self, s: Shard) -> None:
        flags = 0
        if os.name == "nt":
            flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
        s.proc = subprocess.Popen(self.command(s), cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
        s.state = "running"

    def tail(self, s: Shard, size: int = 40000) -> str:
        path = self.log_path(s)
        if not path.exists():
            return ""
        with path.open("rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - size))
            return f.read().decode("utf-8", "replace")

    def refresh_progress(self, s: Shard) -> None:
        last = None
        for m in PROGRESS.finditer(self.tail(s)):
            last = m
        if last:
            s.pages, s.rate, s.items = int(last.group(1)), int(last.group(2)), int(last.group(3))

    def outcome(self, s: Shard) -> str:
        text = self.tail(s)
        if FINISHED.search(text):
            return "done"
        if BLOCKED.search(text):
            return "blocked"
        return "crashed"

    @staticmethod
    def stop_proc(s: Shard, wait: int = 90) -> None:
        p = s.proc
        if not p or p.poll() is not None:
            return
        try:
            if os.name == "nt":
                p.send_signal(signal.CTRL_BREAK_EVENT)  # Scrapy closes cleanly and saves its JOBDIR
            else:
                p.send_signal(signal.SIGINT)
            p.wait(timeout=wait)
        except Exception:
            p.kill()

    def write_status(self, shards: list[Shard]) -> None:
        shops: dict[str, dict] = {}
        for s in shards:
            d = shops.setdefault(s.shop, {"pages": 0, "items": 0, "rate_per_min": 0, "states": {}})
            d["pages"] += s.pages
            d["items"] += s.items
            d["rate_per_min"] += s.rate if s.state == "running" else 0
            d["states"][s.state] = d["states"].get(s.state, 0) + 1
        doc = {"run": self.run, "updated": time.strftime("%Y-%m-%d %H:%M:%S"), "db": self.db, "shops": shops,
               "shards": [{"key": s.key, "state": s.state, "restarts": s.restarts, "pages": s.pages, "rate_per_min": s.rate, "items": s.items} for s in shards]}
        tmp = self.status_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(doc, indent=2), encoding="utf-8")
        tmp.replace(self.status_file)


def keep_awake() -> None:
    if os.name != "nt":
        return
    import ctypes

    ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
    ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
        return str(pid) in out
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def start(args: argparse.Namespace) -> int:
    run = Run(args.run, cache=args.cache)
    run.logs.mkdir(parents=True, exist_ok=True)
    run.jobs.mkdir(parents=True, exist_ok=True)
    run.shard_dbs.mkdir(parents=True, exist_ok=True)
    if sys.stdout is None or not sys.stdout.isatty():  # started by a scheduled task: keep a log instead of a console
        sys.stdout = sys.stderr = (run.logs / "supervisor.log").open("a", buffering=1, encoding="utf-8")
    (ROOT / ".scrapy").mkdir(exist_ok=True)  # several processes creating it at once is a race on Windows
    pidfile = run.logs / "supervisor.pid"
    if pidfile.exists():
        try:
            other = int(pidfile.read_text().strip() or 0)
        except ValueError:
            other = 0
        if other != os.getpid() and pid_alive(other):
            print("a supervisor for this run is already running")
            return 0
    pidfile.write_text(str(os.getpid()))
    if run.stop_file.exists():
        run.stop_file.unlink()
    shards = make_shards(parse_plan(args.plan))
    keep_awake()
    print(f"{time.strftime('%F %T')} supervisor: {len(shards)} shards for run {args.run}", flush=True)
    last_status = 0.0
    last_launch = 0.0
    try:
        while True:
            now = time.time()
            if run.stop_file.exists():
                print("STOP file found: stopping shards gracefully", flush=True)
                for s in shards:
                    run.stop_proc(s)
                    if s.state in ("running", "pending"):
                        s.state = "stopped"
                break
            for s in shards:
                if s.state == "pending" and now >= s.next_start:
                    if now - last_launch < START_STAGGER_SECONDS:
                        continue
                    run.launch(s)
                    last_launch = time.time()
                    print(f"{time.strftime('%T')} started {s.key}", flush=True)
                elif s.state == "running" and s.proc and s.proc.poll() is not None:
                    run.refresh_progress(s)
                    result = run.outcome(s)
                    if result == "done":
                        s.state = "done"
                    elif result == "blocked":
                        s.state = "blocked"
                        for sib in shards:
                            if sib.shop == s.shop and sib.state in ("running", "pending"):
                                run.stop_proc(sib)
                                sib.state = "blocked"
                        print(f"{time.strftime('%T')} {s.shop} pushed back: paused, not retried", flush=True)
                    elif s.restarts >= MAX_RESTARTS:
                        s.state = "failed"
                    else:
                        s.restarts += 1
                        s.state = "pending"
                        s.next_start = now + min(600, 30 * 2 ** min(s.restarts, 5))
                        print(f"{time.strftime('%T')} {s.key} exited without finishing, restart {s.restarts} in {int(s.next_start - now)}s", flush=True)
            if now - last_status >= STATUS_SECONDS:
                for s in shards:
                    if s.state == "running":
                        run.refresh_progress(s)
                run.write_status(shards)
                last_status = now
            if all(s.state in ("done", "blocked", "failed", "stopped") for s in shards):
                break
            time.sleep(POLL_SECONDS)
    finally:
        for s in shards:
            if s.state == "running":
                run.stop_proc(s, wait=30)
        run.write_status(shards)
        if pidfile.exists():
            pidfile.unlink()
    print(f"{time.strftime('%F %T')} supervisor finished: " + ", ".join(f"{s.key}={s.state}" for s in shards), flush=True)
    return 0


def status(args: argparse.Namespace) -> int:
    path = Run(args.run).status_file
    if not path.exists():
        print("no status yet")
        return 1
    doc = json.loads(path.read_text(encoding="utf-8"))
    print(f"run {doc['run']} updated {doc['updated']}, database {doc['db']}")
    for shop, d in doc["shops"].items():
        print(f"  {shop:13s} pages {d['pages']:6d}  items {d['items']:6d}  {d['rate_per_min']:4d}/min  {d['states']}")
    return 0


def stop(args: argparse.Namespace) -> int:
    run = Run(args.run)
    run.logs.mkdir(parents=True, exist_ok=True)
    run.stop_file.write_text("stop")
    print(f"STOP written to {run.stop_file}; the supervisor stops the shards within about {POLL_SECONDS} seconds")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("start")
    p.add_argument("--run", required=True)
    p.add_argument("--plan", default=DEFAULT_PLAN)
    p.add_argument("--cache", action="store_true", help="keep raw pages in an HTTP cache (heavy on small writes)")
    p.set_defaults(fn=start)
    for name, fn in (("status", status), ("stop", stop)):
        q = sub.add_parser(name)
        q.add_argument("--run", required=True)
        q.set_defaults(fn=fn)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
