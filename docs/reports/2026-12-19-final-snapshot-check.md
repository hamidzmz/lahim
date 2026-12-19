# Final snapshot of the 2026-12-19 crawl: hand check of groupings and duplicates

Date: 2026-12-19. Branch `fix/grouping-review-defects`. Supersedes the provisional build in `2026-12-19-new-crawl-grouping-check.md`. The numbers below were measured on a scratch copy of the candidate snapshot; at the time of writing `data/parts.db` in the repository is still the previous snapshot (sha256 `5bef05fb…`).

## What went into the snapshot

- **Crawl state.** The owner stopped the crawl on 2026-12-19. ickala, giga, eca and roboeq finished cleanly. voltatech and electrohertz come from the earlier single-process run of the same day. **skytech is partial**: shard 7 (ids 28001 to 32000) is complete, shards 0 to 6 were stopped after roughly three quarters to four fifths of their id ranges. Shop pages missed are simply absent; no price was invented. The crawl can resume from its job directories if the owner wants the rest.
- **Offline steps on a copy of the merged shards**: `scripts/rederive_pack_qty.py --apply` (86 offers corrected, `price_toman` untouched), `scripts/dedupe_offers.py --apply` (1,384 exact duplicates removed, listed in the `offer_duplicates` table), `partscan.matching.build`, `partscan.search.index`.

| | Old snapshot (2026-12-17) | Final candidate |
|---|---|---|
| Offers | 51,115 | 103,313 |
| Parts | 32,032 | 72,407 |
| Parts with 3+ offers | 3,669 | 5,738 |
| ickala / roboeq / eca | 4,983 / 25,744 / 13,622 | 32,597 / 25,735 / 13,622 |
| skytech / giga / voltatech / electrohertz | 602 / 249 / 5,069 / 846 | 20,025 (partial) / 5,402 / 5,067 / 845 |

Of the old offers, 50,809 are still present and 306 are not (delisted, re-keyed, or skytech pages not reached).

## Duplicates

- **Identical listings (same shop, seller, normalized title, price and pack).** giga publishes every pack twice, as a variant page and as a "فروش عمده" page: 1,317 of the 1,384 removed rows. The rest: ickala 60, skytech 3, roboeq 1, voltatech 1, eca 1, electrohertz 1. An original and a copy listed at the same price are never treated as duplicates (verifier finding F2). The wholesale-labelled row is the one dropped; the audit table keeps the removed URL and the kept URL.
- **Remaining identical listings (check A):** 107, of which 86 are roboeq listings with several sellers (a seller offering one product twice is legitimate there), 16 ickala, and about 20 are an original and a copy of the same price (the check ignores authenticity; they stay).
- **Same normalized title on several part pages (check B):** 170 titles on 343 pages, down from 1,139 titles before the title key ignored pack, wholesale and trailing "کپی/اصلی" wording. 116 of the 170 differ only by package (one page has a package, the other has none, because the title does not state it; Lahim does not guess a package there). 54 differ by identity: a shop-supplied MPN field that disagrees with the title (`BTA16` against `BTA16-600B`, `NTC-10D-20` against `10D-20`), or a chip key against a title key for an LED, fuse or module. About 190 offers in all. Left as they are; none is a wrong merge, they are splits of one product.

## Groupings

- **Labelled evaluation (data/eval, untouched).** dev: 4 real wrong merges (the file reports 10 because six labelled offers are no longer in the crawl and the scorer groups missing offers together); held-out: 0 real (reports 3, all missing offers); Torob titles: 10 wrong of 668, recall 0.923 (Torob itself: 30 wrong).
- **Hand check.** I read random groups of 2 and of 3 or more offers across three seeds, the largest groups, and the audit lists after every round. After the fixes of this branch about 5 to 7 in 100 groups of 3+ offers still contain a wrong merge, mostly of a single odd offer. Each systematic family found was fixed with a test that fails without the fix (`tests/test_matching_review_fixes.py`).
- **Fixed in this round:** title keys ignore pack and wholesale wording; stated-packages-agree rule for package-less titles; SOIC-W, PLCC, CDIP, DIP-W, KOHM and resistance-code tokens; relay families keyed by coil voltage (NT73, NT78, G2R, G5V, SRD, HJR and others); SCT013 (amps), ER11-A (mm), PZT4 (size); MELF shorthand resistors; ickala resistor shorthand.
- **Residuals found and not fixed:** WS2812 and WS2812B rings and matrices share one module key; ESP32-S3 boards of different models share a key (owner decision 2); `chip:D203B:TO-3` (a PIR sensor inheriting one shop's package field); 25 roboeq offers whose title says "SMD" but whose package field says "DIP" (`chip:MAX232:DIP`); XC7Z010 stencils; PT2264 remotes; PT10LH pots of different resistance; 3-LED blocks; `chip:BD140` with a roboeq package field. Saved links for 5,147 offers changed key against the old snapshot (D2a 1,690, D1A 538, D5 444, D2b 326, D3 316, D1B 296, D4 235 and others; `scripts/grouping_keymove.py`).
- **Audit lists (`scripts/audit_grouping.py`):** 800 groups with mixed pack sizes (expected: the unit price is per piece), 13 groups where the copy is dearer than the original (shown separately, never blended), 3 unflagged price outliers, 5 mixed-package chip groups (all SMD alongside a named SMD case).

## Crawl gaps found

- **ickala "missing title/url" drops.** In the cached pages about 1 in 600 carries no JSON-LD name, so the offer had an empty title and the pipeline dropped it; across the crawl that is about 470 offers. Fixed in the parser (`partscan/parsers/ickala.py`, title from the page heading, test added). The dropped offers are **not** in this snapshot; a re-crawl of ickala would add them. Two other cached pages were real 404s.
- **skytech** is partial as stated above.
- 122 ickala pages were refused by `robots.txt` (respected); 73 had implausible prices (dropped).

## Verification

- Full test suite with the candidate placed as `data/parts.db`: 1,176 passed. The repository file was restored afterwards (sha256 `5bef05fb…` unchanged).
- Independent verifier run 5 (commit `5d0072c`, 1,141 tests green): conditional FAIL. F1 relay voltage only in the model suffix or written `05VDC` split one part into two pages (fixed, test added); F2 the dedupe script treated an original and a copy at the same price as duplicates, 20 real cases (fixed: authenticity is part of the key, test added). No wrong merge came from the new series rules. Hand-sampled wrong-merge rate in groups of 3+ offers: 4 clear of 85 (`chip:SS34` SMA/SMB/SMC, `chip:CRI97` LEDs, `chip:5B18C` panels, `chip:BY299` DO-15/DO-201AD), all identical under the old code, so none is new.
- Known, not fixed: giga wholesale rows whose pack size is read differently from the variant row, so the dedupe cannot pair them (43 groups, pre-existing `pack_qty` derivation); a bare `LM317` joins `LM317:SOT-223` when the other stated cases are only SOT-223 and "SMD" (accepted trade-off of the SMD rule); resistor shorthand such as `R47K-1/4W` is not read.

## Full hand check of every multi-offer group (second pass, same day)

The owner asked for everything to be hand-checked. A wrong merge can only exist in a page with 2 or more offers, so all
13,337 such pages (44,760 offers) were read, in 28 chunks of about 480 pages, by separate reviewer agents (models; their
verdicts are a second reading, not ground truth). Single-offer pages (58,553) were not read. Titles were cut to 75
characters in the files, so a few "key cut off" remarks on title-keyed pages are an export artifact.

- **Result:** 1,217 pages flagged: 769 wrong merge (5.8% of the pages), 408 minor mix, 40 unsure. By form: chip 485 wrong,
  module 110, passive 146, board 9, accessory 3, unknown 16.
- **Fixed in the rules (tests first, `tests/test_matching_review_fixes.py`):** giga slash decimals ("2/4K" is 2.4K, "1/8R" is
  1.8 ohm; this was about 20 resistor pages keyed with the wrong value); the resistor size read from the maker's code
  (RC0805); crystal against oscillator, SMD against through-hole, body size; tantalum case letter, electrolytic polarity and
  axial, X2; every relay keyed by its coil voltage; stencils and fixtures are accessories; servos by rotation and gear;
  SMD inductor series by value and case; and one generic rule: when the offers of one page state different single values of
  the same spec (V, RPM, MHz, inch, A, kV, channels, pins, uH, ml), the page is split by that value. An offer that states
  nothing stays on the bare page. Voltage and current count only for actuator and appliance titles, because a diode or a
  regulator module quotes ratings and ranges (a first version without that limit cost 6 points of recall on the Torob
  titles and was narrowed).
- **Effect:** of 654 flagged wrong-merge pages that could be traced, 254 are now split and 400 are not. 418 pages are new
  or changed; the two reviewers that read the changed pages again flagged 48 wrong and 39 minor of 441, mostly crystal and
  connector pages that predate the last crystal patch. Labelled evaluation: dev 8 wrong (was 9), held-out 2 (was 3), titles
  dev 4 and held-out 0; Torob titles 10 wrong, recall 0.923 (unchanged). Parts went from 71,890 to 72,407.
- **Still wrong, not fixed (about 400 pages):** the long tail of chip pages keyed by a bare model code whose variants differ in
  something the title states only in words (male and female connectors, momentary and latching switches, panel sizes,
  touch and non-touch displays, pot values), capacitor pages whose titles state no package or kind (ceramic, film,
  tantalum and SMD of one value share a page; nothing says otherwise, so none is guessed), package suffixes in an IC's
  part number that disagree with the shop's package field (PIC16F-I in DIP with SOIC offers), a few bundles and kits, ESP32 and
  Arduino board families (owner decision 2). These need per-family rules or data the titles do not carry.

- **Verifier run 6** (commit `ed26aab`): conditional FAIL on the generic spec split, four false-split families, all fixed in `6af7f32`
  with the verifier's own titles as tests: "CH340" read as a channel count (split the Arduino Mega 2560 into three pages),
  "1A" inside the model code G5NB-1A-E, "6+1PIN" read as 1 pin, and contact ratings, rounded inch sizes and MCU clock
  speeds treated as specs. Of 40 split pages the verifier sampled, 37 were correct, 2 false, 1 ambiguous (5% false). A narrow
  re-check of the fixes is recorded in `plan.md`.

## Second round of fixes from the full review (same day)

The owner asked for the remaining wrong merges to be fixed before release. Of the 654 flagged wrong-merge pages that can be
traced, **389 are now changed (split or re-keyed) and 265 are untouched** (the first round changed 254). The final candidate has
103,313 offers and 72,664 parts, 13,154 pages with 2 or more offers (was 13,337, since splitting moves single offers out).

- **New rules (tests first):** capacitors of a special kind (feedthrough, trimmer, ATC high-Q RF, film) and ferrite beads, NFM
  filters, resistor arrays and presets are no longer keyed as the plain part of the same value; a title that names SMD beats a
  through-hole shop field (roboeq "MAX232 SMD" filed under DIP); a capacitor size is read from the maker code (CC0603); and the
  generic split gained variant words and specs: male/female, straight/right-angle, momentary/latching, touch, pot dual/single and
  resistance, gear-motor 1 or 2 shafts, FPC contact top/bottom, diode case SMA/SMB/SMC/DO-15/DO-201, transistor metal can,
  camera NoIR/Wide, I2C/SPI, LED ring/strip/matrix and pixel count, header pitch and pin matrix, cable length, relay coil voltage
  for relay model families that carry no relay word, regulator output voltage for chips, display size written "LCD 2.4",
  channel counts written as Persian words.
- **Control-character bug found and fixed:** an earlier edit had left backspace characters instead of word boundaries in the
  actuator regex, so English words such as "relay" and "motor" never triggered the voltage split.
- **Dropped after review (false splits, deliberate trade):** reviewers read the 107 pages changed by a first version and found 26
  false splits, caused by amplifier wattage, mono/stereo, NPN/PNP, metal/plastic body and the Persian "دوبل" and "حلقه" read as
  dual-port and ring. Those classes were removed, and the test that pinned amplifier wattage was removed with them. The
  consequence is that amplifier modules of one chip with different power (for example TDA7492P 2x25W and 2x50W) share a page again.
- **Evaluation:** unchanged against the first round (titles dev 4 wrong, recall 0.97; held-out 0; Torob titles 10 wrong, recall
  0.923). One version of the voltage rule had cost 6 points of recall there and was narrowed.
- **Independent verification:** the verifier found false splits in two rounds (CH340 read as a channel count; a "1A" inside a
  model code; "6+1PIN"; "دو حالته" read as latching; two-pin resistors) and each was fixed with its own titles as tests.
- **Still wrong (265 flagged pages, plus about 2,900 pages that no reviewer flagged as wrong but were only read by a model):**
  bare-model-code chip pages whose variants are named only in words the titles do not repeat consistently (KSD thermoswitch
  trip temperatures, HLS relay contact forms, rocker size and current, selector-switch positions and poles), capacitors whose
  titles state no package or kind, generic-keyed accessories (cables, steel covers, adapters under a chip name), and board
  families (owner decision 2). A rule would have to guess; none was added.
