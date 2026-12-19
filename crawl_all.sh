#!/usr/bin/env bash
# Crawl every shop in parallel (one process per host), resumable via JOBDIR.
# Re-run the same command after a stop to resume. Logs in logs/<shop>.log.
#
# CRAWL_RUN=<tag> starts a separate, fresh run: its own resume state (data/jobs/<tag>/<shop>),
# its own HTTP cache (.scrapy/httpcache-<tag>, so every page is fetched again and the crawl date on
# each offer is true) and its own database (data/parts-<tag>.db). The committed data/parts.db is
# left alone. Re-run with the same CRAWL_RUN to resume that run.
#   CRAWL_RUN=2026-12-19 ./crawl_all.sh ickala skytech giga
set -u
cd "$(dirname "$0")"
run="${CRAWL_RUN:-}"
jobs="data/jobs"
logs="logs"
extra=()
if [ -n "$run" ]; then
  jobs="data/jobs/$run"
  logs="logs/$run"
  extra=(-s "PARTSCAN_DB=data/parts-$run.db" -s "HTTPCACHE_DIR=httpcache-$run")
fi
mkdir -p "$logs" "$jobs"
for shop in "$@"; do
  uv run scrapy crawl "$shop" -s JOBDIR="$jobs/$shop" "${extra[@]}" --logfile "$logs/$shop.log" &
done
wait
for shop in "$@"; do
  printf "%-13s " "$shop"; grep -hE "SQLite:|finish_reason'" "$logs/$shop.log" | tr '\n' ' '; echo
done
