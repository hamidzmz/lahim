---
description: Architectural law for offline jobs (crawl, matching, index) and bounded API work
paths:
  - "**/*"
---

# Background and Offline Processing Rule — Permanent Engineering Law (L7)

## Principle

> **"Never build a progress bar for a synchronous process. If a user needs to wait, watch, or retry, the operation does not belong inside an HTTP request."**

Lahim has no job queue and no user accounts. Its long-running work is a set of command-line jobs that produce a new database snapshot, and its API only reads that snapshot. The law therefore has two halves: heavy work stays offline, and everything on a request path is bounded.

## Offline jobs

These are offline jobs. They run on a workstation or a scheduled runner, never inside the API process, and never because a user pressed a button:

| Job | Entry point | Writes |
|---|---|---|
| Crawl a shop | `scrapy crawl <spider>` (spiders in `partscan/spiders/`), `crawl_all.sh` | offers into `data/parts.db` via `partscan/pipelines.py` |
| Group offers into parts | `partscan.matching.build` | part tables in `data/parts.db` |
| Build the search index | `partscan.search.index` | FTS and stats tables in `data/parts.db` |
| Grouping evaluation | `partscan.matching.evaluate` | `data/eval/` (reads the database read-only) |

Rules for offline jobs:
- They are the only writers of `data/parts.db`. The finished file is what gets mounted read-only into the API container.
- They are re-runnable and idempotent: running a job twice on the same input produces the same database state, not duplicates.
- They log what they did in a machine-greppable way (counts, durations, failures per shop) so freshness can be reported (L11).
- A crawl failure for one shop must not discard the other shops' data.

## Bounded API work

Every request on the API must finish quickly with a bounded amount of work and output.

| Endpoint | Bound today |
|---|---|
| `GET /api/search` | `q` at most 200 characters, `limit` 1–100, `offset` 0–5000, engine `LIMIT`s on every inner query |
| `GET /api/suggest` | `q` at most 100 characters |
| `GET /api/popular` | `limit` 1–48 |
| `POST /api/bom` | `text` 1–20,000 characters, at most 300 parsed lines (about 1.5 s measured; `docs/reports/2026-12-18-bom-optimizer-speed.md`), `policy` restricted to `any`, `no_copy`, `original` |
| `GET /api/img` | allowlisted host only, 3 MB body cap, 15 second timeout, disk cache |

A change that loosens a bound, adds an endpoint, or adds a query on a request path must:
1. State the bound in its spec.
2. Add a test that proves the bound is enforced (an oversize request is rejected before any heavy work).
3. Record a timing measurement if the work scales with input size.

### The image proxy exception

`/api/img` is the single place where a request may reach an outside host: on a cache miss it fetches one image from an allowlisted shop host. It is acceptable only because it is bounded (allowlist, size cap, timeout, one image) and cached. Do not add other outbound calls to a request path. Do not follow redirects to hosts outside the allowlist.

## What to do when a feature needs more than a few seconds

Turn it into an offline job that writes its result into the snapshot (or a file under `data/`), and have the API read the result. Do not extend timeouts, do not stream fake progress, and do not add a polling endpoint for work that is not tracked by anything.

## UI consequences

- A single synchronous request shows no progress bar. Use the framework loading state (`loading.tsx`) and skeletons. No spinners on navigation.
- The UI tells the user the data age (crawl date), not the age of a job.
- Pasting a BOM and receiving the plan is one bounded request. If the input is over the caps, say so in Persian before submitting and again from the API's error `code` if it still arrives.
