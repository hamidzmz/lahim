#!/usr/bin/env bash
# Crawl every shop in parallel (one process per host), resumable via JOBDIR.
# Re-run the same command after a stop to resume. Logs in logs/<shop>.log.
set -u
cd "$(dirname "$0")"
mkdir -p logs data/jobs
for shop in "$@"; do
  uv run scrapy crawl "$shop" -s JOBDIR="data/jobs/$shop" --logfile "logs/$shop.log" &
done
wait
for shop in "$@"; do
  printf "%-13s " "$shop"; grep -hE "SQLite:|finish_reason'" "logs/$shop.log" | tr '\n' ' '; echo
done
