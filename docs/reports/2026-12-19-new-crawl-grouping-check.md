# New crawl (run 2026-12-19): grouping check on a provisional build

Date: 2026-12-19, about 18:15. Branch `fix/grouping-review-defects`. Everything below was measured on a **scratch copy**; no snapshot was committed, pushed or deployed.

## What the new crawl is and what state it is in

- Five shops were re-crawled in full by the supervisor (`logs/2026-12-19/status.json` in the crawl worktree); voltatech (5,069) and electrohertz (846) come from the earlier single-process run of the same day, which is already in `data/parts-2026-12-19.db`.
- **Finished cleanly** (`finish_reason: finished`, no errors in the logs checked): ickala (8 shards), giga (3), eca (2), roboeq (2).
- **Still running: skytech (8 shards).** Seven shards have crawled about 2,000 pages each at roughly 10 a minute; the crawl ETA tool says about 3.8 hours more. `skytech-s7` looked frozen at 339 pages from 4:24 PM. It was not: its range (ids 28001 to 32000) holds products only up to id 29,033, and for the ids above that the shop answers with a redirect, which the page counters do not count. I restarted its worker once at 17:49 and the supervisor resumed it; its final stats (`dupefilter/filtered` 3,999, 281 requests left on the disk queue, 280 of them redirects, finish reason `finished`, 0 further products) show that the first run had already requested 3,719 of the 4,000 ids before the restart, so the restart lost nothing and the shard is complete. I earlier estimated hours more for this shard; that estimate was wrong. A few ids probed by hand (one GET each: 28339, 28340, 28345, 29000, 30500, 31999) also answered 302.
- So **skytech is partial** in everything below (15,144 offers now; the previous snapshot had 602).

## Provisional build

Shards copied read-only (sqlite backup), merged with the crawl's `scripts/merge_crawl_dbs.py` into a scratch file, then `scripts/rederive_pack_qty.py --apply` (86 offers), `partscan.matching.build` and `partscan.search.index`, all with the fixed rules of this branch.

| | Old snapshot (2026-12-17) | Provisional new crawl |
|---|---|---|
| Offers | 51,115 | 99,811 |
| Parts | 32,032 | 69,858 |
| Parts with 3+ offers | 3,669 | 5,633 |
| ickala / giga / skytech offers | 4,983 / 249 / 602 | 32,669 / 6,721 / 15,144 (partial) |
| eca / roboeq / voltatech / electrohertz | 13,622 / 25,744 / 5,069 / 846 | 13,623 / 25,739 / 5,069 / 846 |
| Old offers not in the new crawl | | 375 (skytech 195, roboeq 79, giga 50, eca 48, ickala 2, voltatech 1): skytech mostly not reached yet or a changed URL form; the others delisted or re-keyed |
| New offers | | 49,071 (ickala 27,688, skytech 14,737, giga 6,522) |

Labelled evaluation on the new build: dev 4 real wrong merges (the file reports 10 because 6 labelled offers are no longer in the crawl and the scorer groups missing offers together: a harness artifact), held-out 0 real (it reports 3, all missing offers), Torob titles unchanged (10 wrong merges, recall 0.923).

## Hand check of the new data

I read 100 groups of 3+ offers that contain at least one new offer (seed 20261219), the largest groups of the new build, and the junk-candidate groups. About nine of ten groups were coherent: the new offers mostly joined existing parts (for example `chip:7805:TO-220` went from 41 to 47 offers across 7 shops), and ickala's long list of exact part numbers became single-offer parts, which is correct.

Defects found in the new data and fixed in this branch (tests first, `tests/test_matching_review_fixes.py`; 417 tests pass in the three matching files):

| Defect in the new data | Offers | Fix |
|---|---|---|
| ickala resistor shorthand "R10K 0805 5%", "R47k-3W" keyed by the value token alone, so 0402 to 2010 and 0.1% to 5% shared one page (`chip:R10K:SMD` 23, `chip:R100:SMD` 21) | 2,452 titles | parsed as resistors (value, size, power), joining the plain resistor pages |
| standards, cable types and series read as chip families: `DIN41612` (25), `GX16` (21), `RG58`, `CAT6`, `UL1332`, `24AWG`, `SMD5050`, `2-CONTACT`, `DIP-W-24`, `SMD-SO14`, `100KOHM` | about 330 | spec tokens |
| `A60KTYZ` gear motors (25 offers, 10 to 80 RPM) | 34 | speed series |
| relay models with coil voltage variants (`G2RL-1-E`, `G5NB-1A-E`, `JQC-3FP`, `HJR-3FF-S-Z`, `HJR-78F-S-Z`, `JZC-22F`, `TR5V`) | about 60 | coil-voltage series |

Left as they are (found, not fixed; none is a regression):

- `module:WS2812B MODULE` (22: rings of 7, 8, 12 and 24 LEDs, a 4x4 matrix and single LEDs) and `module:WS2812 MODULE`: the known residual.
- `board:ESP32-S3 dev board` (29): a 1.28 in round LCD board at 6.7M and a LILYGO encoder board at 15.2M share it with plain dev kits (owner decision 2: board models stay per chip).
- `chip:D203B:TO-3`: a PIR sensor; one shop's own package field says `TO-3` and the other offers inherit it.
- `chip:LX-12864` (a display and two backlights), `chip:STK621-015B` (18 and 19 pin): small mixes.
- `chip:ATMEGA8515` mixes the 16JC, 16JI and 16JU grades of one chip.
- Junk-candidate chip groups of 3+ offers: 358 groups and 1,505 offers (old crawl 212 and 963). The new ickala and giga catalogs add many non-component families (cables, connectors, switches), most coherent by model.

## What this means for publishing

- The grouping rules hold up on the new data after the fixes above; nothing found would block a release.
- **The data is not complete until skytech finishes (about 4 hours, possibly more because of `skytech-s7`).** Publishing now would put a partial skytech catalog on the live site.
- Not done yet, by design: rebuild and commit `data/parts.db` (Git LFS), merge, push, local platform restart and server deploy. They need the owner's go-ahead on timing (see the plan entry).
- The rule changes made after the verifier's run 4 (the new-data fixes above) have not had an independent verifier run.
