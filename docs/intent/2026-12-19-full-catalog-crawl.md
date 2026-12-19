# Intent: Full catalog for skytech and giga, fresh crawl runs

- **Date**: 2026-12-19
- **Author**: Claude (cloud session)
- **Branch**: `claude/project-thread-u3ks96`
- **Status**: Implemented
- **Authorized-By**: the Product Owner (the user)
- **Authorization Evidence**: chat of 2026-12-19, asking to improve the data and gather all products and offers from the sources

---

## 1. Intent

- **Capability**: a technician searching Lahim finds every part the seven shops list, not only the seed parts, so "who has it" is complete for skytech and giga too.
- **Users**: repair technician, student or hobbyist, workshop buying a BOM.
- **Current problem or motivation**: the 2026-12-17 snapshot has 602 skytech and 249 giga offers because both shops were only searched by about 500 seed part numbers; ickala's full crawl stopped at about 5k of 42k products.
- **Expected outcome**: `scrapy crawl skytech` and `scrapy crawl giga` list the whole catalog with GET requests only, and `CRAWL_RUN=<date> ./crawl_all.sh <all shops>` writes a fresh, separately dated database without touching `data/parts.db`.

---

## 2. Applicable Laws

- [x] **L2**: a fresh HTTP cache per run, so no cached old page is stored with a new crawl date.
- [x] **L5 / S1**: GET only, robots.txt obeyed, one request at a time for skytech and giga, no login, cart or form.
- [x] **L6**: crawl output goes to `data/parts-<run>.db`, offline; the API and the committed snapshot are unchanged.
- [x] **L12**: offline tests on saved pages; independent verifier run.
- [x] **S5**: this record and the `plan.md` entry.

## 3. Out of scope

Running the crawl (this cloud session cannot reach the shops), rebuilding grouping or the index, replacing `data/parts.db`.
