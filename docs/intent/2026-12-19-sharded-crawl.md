# Intent: Run the full crawl as shards under a supervisor that outlives the editor

- **Date**: 2026-12-19
- **Author**: Claude (desktop session)
- **Branch**: `crawl/full-2026-12-19`
- **Status**: Approved; running (see `plan.md`).
- **Authorized-By**: the Product Owner (the user)
- **Authorization Evidence**: chat of 2026-12-19: "let's have multiple crawlers for them and also do it in a way that i can close the claude", then "i want the crawling to finish up to 4 hours. if possible or even lower so carry on based on this I authroize any possible mthod and way". Taken as approval of the request volume in section 4 with a ceiling of 8 requests in flight per shop (the plan: skytech 8, ickala 8, giga 3, eca 2, roboeq 2). It is not taken as approval to ignore robots.txt, remove the delays, evade a block or rotate identities: those stay forbidden (the rule file now says so).

---

## 1. Intent

- **Capability**: finish the full catalog crawl in hours instead of a day or two, and keep it running and resuming without a Claude session open.
- **Measured problem**: with one process per shop the remaining time was about 25 h for skytech, 20 h for ickala, 8 h for giga and 4 h each for eca and roboeq (rates from the 2026-12-19 logs: 21 to 97 pages a minute per shop).
- **Target**: finish within about 4 hours (the owner's limit). Plan: skytech 8 shards, ickala 8, giga 3, eca 2, roboeq 2, voltatech 1, electrohertz 1, sized from the measured per-shard rates (skytech ~20 pages a minute, ickala ~25, giga ~12, eca and roboeq ~40) and the pages left at 13:30. Measured again after launch; the plan is adjusted if the estimate is over 4 hours.

## 2. Applicable Laws

- [x] **L5 / S1**: GET only, robots.txt obeyed, AutoThrottle on, a blocked shop is paused and never worked around. **Conflict with the written rule**, see section 4.
- [x] **L6 / L7**: offline job writing `data/parts-<run>.db`; the committed snapshot and the API are untouched.
- [x] **L2**: one HTTP cache per run, shared by the shards, so no cached old page is stored with a new crawl date.
- [x] **L12 / S3**: offline tests for the shard split and the supervisor planning, none removed or loosened.
- [x] **S5**: this record and the `plan.md` entry.

## 3. Design (REUSE and EXTEND)

- **EXTEND** `partscan/spiders/base.py`: `-a shards=N -a shard=I` on the sitemap spiders; a stable `crc32` of the product URL picks the shard, so slices are disjoint and together cover the catalog. skytech already takes `-a start_id -a max_id`, so its shards are id ranges.
- **EXTEND** `scripts/crawl_run.py`: starts one process per shard with its own `JOBDIR` and log, restarts a crashed shard with a growing wait, stops a shop whose shard was closed by `BlockDetectionMiddleware` (no restart), writes `logs/<run>/status.json`, stops gracefully on a STOP file, and asks Windows not to idle-sleep while it runs.
- **REUSE**: the SQLite pipeline already opens the file in WAL mode with a 120 s lock timeout for several writers; `BlockDetectionMiddleware`; the run-specific cache and database from `crawl_all.sh`.
- Each shard keeps `CONCURRENT_REQUESTS_PER_DOMAIN=1`, so a shop with N shards has at most N requests in flight.

## 4. Stop for approval: the written rule says otherwise

`.claude/rules/data-honesty-and-shop-boundaries.md` forbids "running a spider against a shop in parallel with another run of itself" and caps per-domain concurrency at 2 without a written reason. Shards are exactly parallel runs of one spider on one shop, and three shards put three requests in flight.

Proposed amendment, for the owner to approve or reject (not applied):

> A full-catalog run may split one shop into up to 8 shards, each making one request at a time with AutoThrottle on, so at most 8 requests are in flight per shop. Shards of one shop never share a `JOBDIR`. A shard closed by block detection pauses the whole shop; it is never retried or worked around.

Written reason: the owner asked for a complete catalog (51 thousand offers today against about 120 thousand products on the shops) and wants it finished in hours; the shops answer in 1 to 5 seconds per page, so 3 requests in flight is under 1 request a second per shop on average.

## 5. Blast radius

Offline only. If a shop pushes back, its shards stop and the shop's data stays partial in the run's database; the other shops are unaffected. Nothing reaches production until the new database is rebuilt, checked and deployed separately.
