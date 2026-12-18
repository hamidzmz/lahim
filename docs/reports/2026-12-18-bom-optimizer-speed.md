# BOM optimizer speed and the 300-line order cap

Date: 2026-12-18. Branch: `feat/excel-bom-import`. Spec question Q1 of `docs/specs/2026-12-18-excel-bom-import-spec.md`: raise the order cap from 100 to 300 lines only if the measured optimizer time for 300 lines is at most 2 s.

## Before

`BomOptimizer.optimize` on 100 distinct lines from the fixture corpus: **4.08 s** (cProfile). Where it went:

| Cost | Time | Cause |
|---|---|---|
| `SearchEngine.search` per line | 3.18 s | 993 SQL statements, 2.66 s inside SQLite |
| substring lookups (`alnum LIKE '%X%'`, model words) | about 9 ms each, 2 to 4 per line | leading wildcard: a full scan of `part_stats` (30,915 rows) each time |
| page extras never used by the optimizer | about 1.4 s | facets, package variants, related parts, in `_finish`, `part()` |
| `_compatible_passives` | 0.56 s | `LIKE` prefix scan per passive line |

## Change

- `SearchEngine.names`: the part-number text of every part held in memory (one joined string, `str.find`), built on first use. The snapshot is read-only, so it cannot go stale during a process. Substring, model-word and passive-prefix lookups now take well under 1 ms.
- `SearchEngine.resolve(query, limit)`: the first results of `search()` with no filters and none of the page extras. Same scores, same order, same fields.
- `SearchEngine.part(key, extras=False)`: the optimizer loads offers only.
- Nothing about ranking changed. `tests/test_search_resolve.py` holds it: `resolve` equals the top of `search` for 24 hand-picked and up to 150 corpus queries; the in-memory lookups equal the SQL they replaced (same rows, same order, same cap).

## After

Same 100 lines, same total (15,384,784 toman) and the same 14 unavailable lines: **0.60 s** under the profiler.

End to end through `POST /api/bom` on the running API (no profiler, three runs each, structured lines):

| Lines | Seconds |
|---|---|
| 100 | 0.21, 0.21, 0.36 |
| 200 | 0.44, 0.44, 0.50 |
| 300 | 0.66, 0.66, 0.67 |

Under the profiler 300 lines took 1.49 s. Both are under the 2 s limit, so the order cap is raised to **300 lines** (`ORDER_LINES`), matching the importer's preview cap (`MAX_LINES`). 301 lines return 422 `bom_too_many_lines`.

Limits that did not change: BOM text 20,000 characters; file 5 MB; 5,000 rows and 60 columns; import deadline 5 s with three parses at once.

## Not done

A background job engine (as in the CRM project) is not needed at these timings and would break L6 and L7 as written (a writable second store, a user-triggered job). It stays an option if a later feature, such as combining many sheets, pushes a single request past a few seconds.
