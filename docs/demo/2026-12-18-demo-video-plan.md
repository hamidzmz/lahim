# Lahim (لحیم): 5-minute demo video plan and script

For the Torob "AI Product Engineer" application. The video must be at most 5 minutes. Torob judges **innovation, the problem you found, your own idea, and the decisions you made**, so every scene below says which of the four it proves.

Narration is in English with the Persian words you point at on screen. If you want to narrate in Persian, translate the "Say" lines; the timings do not change. About 130 words per minute: the whole narration is roughly 640 words.

---

## 0. Before you record (30 minutes, do not skip)

The numbers in the script match the snapshot **after** these steps. Without them some scenes show different results.

1. **Data state.** Everything below was checked on 2026-12-19 against the live site and the snapshot of 2026-12-17 (51,115 offers). The branches are merged and the site is live at `https://lahim.hirasatech.ir`; record from that address. A fresh full crawl is running (see `docs/SCRAPING_PLAN.md`, "Full run"). When its snapshot goes live, prices, counts and some group names on screen change: re-run `python -X utf8 scripts/demo_evidence.py` and `node scripts/demo-screenshots.mjs`, read every row marked CHANGED in `docs/demo/evidence/claims.md`, and update the numbers in the "Say" lines. Record either entirely before or entirely after the switch, never across it.
2. Evidence folder: `docs/demo/evidence/claims.md` (every number, its source, and OK / CHANGED) and `artifacts/demo-evidence/<date>/INDEX.md` (25 screenshots, one per scene, with the caption for each). The screenshots are not committed; the script retakes them in about two minutes.
3. Browser: Chrome, 1440x900, zoom 100%, bookmarks bar hidden, one window. Right-to-left is the product, so do not translate the page.
4. Files to have ready in one folder (all are in the repo; all five were imported on the live site on 2026-12-19):
   - `tests/fixtures/bom/styles/01_fa_invoice.xlsx` (Persian shop invoice, merged title, Persian digits, totals row)
   - `tests/fixtures/bom/files/F-01x_plain_fa.xls` (old Excel format)
   - `tests/fixtures/bom/files/E-01_kicad-default-csv_en.csv` (KiCad export)
   - `tests/fixtures/bom/files/F-11_not-a-spreadsheet_en.xlsx` (refused with a Persian message, for the "clear message" line)
5. Torob screenshots. You cannot ask Torob again (it blocks bots, and the project rule is no new Torob requests). Use only what you saved in `data/torob_baseline/` and the screenshots from your own research. Open the saved page for each claim you show and read the number off it before you record. Do not quote a Torob number you did not see on a saved page.
6. Do a dry run once with a timer. The BOM scenes are where people run over.

---

## 1. The story in one sentence

> General price engines treat a transistor like a pair of shoes. For electronic parts the **part number plus the package** decides what is the same product, so one engine can group offers correctly, and a **parts list** can be turned into the cheapest complete order.

---

## 2. Scene by scene

| Time | Scene | Proves |
|---|---|---|
| 0:00 to 0:30 | The problem on Torob | problem found |
| 0:30 to 1:00 | Why this market, who it is for | decisions |
| 1:00 to 2:00 | Search and one part page | innovation, decisions |
| 2:00 to 2:30 | Grouping, live, on the hard cases | innovation |
| 2:30 to 3:50 | The parts list (BOM): paste and Excel upload, cheapest plan | own idea |
| 3:50 to 4:20 | Proof: the numbers against Torob, and freshness | problem found |
| 4:20 to 4:50 | Decisions and how it was built | decisions |
| 4:50 to 5:00 | Close, limits, next step | decisions |

### 0:00 to 0:30. The problem (screen: saved Torob pages)

- **Show:** the saved Torob search for a component, one result card that merges two different parts, the same part split over many cards, and the placeholder price.
- **Say:** "Torob lists hundreds of electronics shops, but it groups components like consumer products. One Torob product for an ESP32 board mixes 30-pin boards, 38-pin boards and bare modules. A Torob product for the ATMEGA328P-AU also holds the ATMEGA328A and the ATMEGA328PB, which are different chips. The same diode, 1N4007, fills 49 of the 74 result cards I saved, one card per seller. And a placeholder of 498 toman is the price on a card for a chip that costs about 560 thousand. For a technician at the bench that is useless."
- **Evidence (all from the saved Torob data; Torob is not requested again):**
  - ESP32 product (`data/torob_baseline/d_2.json`): of 59 offers the hand labels give 31 board with unknown pin count, 14 38-pin, 10 30-pin, 4 bare WROOM-32D/E/U modules.
  - ATMEGA328P-AU product (`d_0.json`): 29 ATMEGA328P, plus ATMEGA328A, ATMEGA328PB and ATMEGA328 offers; one offer is priced 498 toman against a median of about 559,000 in the same product.
  - NE555P product (`d_3.json`): one BTS555 offer, a different part, sits among 92 offers.
  - 1N4007 search: 49 of the 74 saved cards are the same DO-41 diode.
  - Full numbers and sources: `docs/demo/evidence/claims.md`.
- **Check before you say it:** open each saved file or page and read the number off it before you record. The label "wrong merge" is a hand label of mine; say "I labelled", not "Torob admits".

### 0:30 to 1:00. Why this market (screen: Lahim home page, the line "۵۱٬۱۱۵ قیمت از ۷ فروشگاه")

- **Show:** the home page, then the category bar.
- **Say:** "I chose electronic parts for three reasons. First, there is an objective answer to 'is this the same product': the part number and the package. Second, the buyer is concrete: a repair technician who has a part number in hand and needs to know who has it, whether it is original or a copy, and what one piece really costs. Third, they rarely buy one part. They buy a list. So I built Lahim: seven Iranian shops, fifty-one thousand prices, one page per real part."
- **Honest line:** "Torob covers far more shops. Lahim covers seven. My claim is about how well the data is grouped, not how much of it there is."

### 1:00 to 2:00. Search and a part page (screen: search `IRF3205`, then its page)

1. Type `IRF3205` in the search box, show the suggestions, press Enter. One result group: **IRF3205, TO-220**.
2. Open it. Point at, in this order:
   - the **three separate price lines**: original, copy, unknown. "These are never blended into one 'from' price. A copy at 54 thousand next to an original at 103 thousand is two different decisions."
   - **price per piece**, and a pack offer whose price was divided by its pack size.
   - the **offers table**: shop, seller, stock, minimum order, price tiers, the crawl date on each row.
   - a **flagged price**: the IRF3205 page has none, so open `NE555` / `555 · DIP` (7 flagged offers, for example giga at 8,030 toman while the median trusted price in stock is 46,590): the price is struck through, marked "قیمت مشکوک", it is never the cheapest, and its button is the neutral «مشاهده» instead of the blue «خرید». "Marked, never chosen as the cheapest."
   - the **quantity calculator**, the datasheet link, and the buy button on every offer row (the same short button in the calculator rows): "buying happens on the shop's own site; Lahim never touches the cart."
   - the **price spread chart**, best shown on `Arduino Uno` (28 offers): one row per class (original 14, copy 1, unknown 12) and a flagged row; click a dot to see the shop, price and its buy button. Say: "every offer is a dot, classes are never mixed, the suspicious price sits in its own row." (About 15 seconds.)
3. Add the part to **لیست من** (my list). "A list I can turn into an order later."

Say: "One part, one page. Original, copy and unknown are separate. Every price is per piece and carries the date it was read. A suspicious price is shown but never offered as the cheapest."

### 2:00 to 2:30. Grouping, live (screen: four quick searches)

Show only the result list each time, 6 to 7 seconds each:

- `ESP32` (127 results): "30-pin and 38-pin boards are different parts, so they are different pages; the ESP32-S3 and the ESP32-C3 are different silicon." The first result is the board with an unlisted pin count (13 offers), then the 38-pin board (11), the S3 (18) and the C3 (11); scroll once to show the 30-pin page, which exists.
- `ATMEGA328P`: "The DIP and the TQFP are different packages. They do not fit the same socket, so they are two pages."
- `LM2596`: "The module, the chip, and the high-voltage LM2596HV are three different things."
- `1N4007`: "Through-hole and surface-mount: two pages, instead of dozens."

Say: "The rule is simple and written down: manufacturer prefixes and suffixes do not split a part, a different package or different silicon always does. Whether a board uses a CH340 or another USB chip is an attribute, not a different product. I decided that deliberately."

### 2:30 to 3:50. The parts list (screen: **لیست قطعات و ارزان‌ترین خرید**, `/list`) (this is the scene to rehearse most)

1. **Paste.** Click an example chip ("نمونه: تعمیر منبع تغذیه"). Show the three authenticity choices: any, no copies, originals only. Press **محاسبهٔ ارزان‌ترین خرید**.
2. **Result.** Say: "For this power-supply list of nine lines, buying every item at its cheapest shop costs 731,700 toman across three shops, because each shop adds shipping. The plan Lahim picks costs 522,900 toman, all from one shop. It adds the shipping per shop, shows it as an assumption, and says why each line was chosen." Point at the shipping line, the free-shipping threshold note, and the unavailable lines.
3. **Switch to originals only.** "Same list, originals only: 654,768 toman across two shops, and it tells you which two lines no shop has as an original. The policy is a visible choice, not a hidden default."
4. **Upload.** Open the **بارگذاری فایل** tab. Drag in `01_fa_invoice.xlsx`.
   - Show **step 2, the columns**: header found on row 3 below a merged title; "ردیف / شرح کالا / تعداد" detected; the total row skipped; quantities written in Persian digits read correctly.
   - Say: "Real files are messy. The importer finds the header row, the part column and the quantity column by looking at the headers and at what is in the cells. You can correct any column before calculating."
5. **Show breadth, fast** (a few seconds each): the old `.xls`, a KiCad CSV, then the sample files link. "Excel, the old xls format, LibreOffice, CSV with Persian text, tab-separated text: all read. Hidden rows and DNP rows are skipped and reported. A file that is not a spreadsheet, or is too big, gets a clear Persian message."
6. **Boards.** Set the board multiplier to 5. "Five boards: quantities multiply, the plan updates."
7. Click **محاسبه** again; scroll the plan to the end.

### 3:50 to 4:20. Proof (screen: **روش کار** `/how`, then **فروشگاه‌ها** `/shops`)

- On `/how`, point at the comparison block: "I labelled 668 offers inside nine Torob products with these rules, before tuning, and kept a part of my own data out of tuning. Wrong merges: 0.9 percent for Lahim, 3.9 percent for Torob. Strict measure: 1.5 against 4.5. In Torob search results, 257 of 548 cards were the same part with the same pack size listed again."
- Say the caveat out loud: "It is a small sample, and I report it at its real size."
- On `/shops`: "Seven shops, the number of prices each, how many are original or copy, free-shipping thresholds, and when each was last read. Nothing is invented: a missing value stays a dash."

### 4:20 to 4:50. Decisions and how it was built

Say, one sentence each:

1. "Read-only toward shops: polite crawler, robots.txt, rate limits, no login, no cart. Buying happens on the shop's site."
2. "The database is built offline and the API opens it read-only. Every request is bounded. A parts list is one quick request, not a job with a progress bar."
3. "Honest data: crawl date everywhere, assumptions labelled, suspicious prices never the cheapest, no invented numbers or users."
4. "Persian first: right-to-left, Persian digits through one helper, one typeface, 44-pixel touch targets, tested on a phone width."
5. "I built it with AI agents as a team, and I did not let the author grade its own work. An independent read-only verifier agent ran the tests, the lint and the build, and rejected changes several times. There are more than 800 automated tests, and a fixed evaluation set whose labels I never edit to fit a rule." (When you say "rejected": it is true. For example the verifier failed the ESP32 and 1N4007 change once for a diode bug, and it was fixed.)

### 4:50 to 5:00. Close

Say: "Lahim is a working answer to one question: what is the right product page for an electronic part, and what is the cheapest way to buy a whole list. Next I would add an LLM pass for the offers the rules mark as uncertain, more shops, and price history." Put the live URL on screen.

---

## 3. Where Lahim is better than Torob for this market, and the evidence

Every row below is backed by a line in `docs/demo/evidence/claims.md` (re-run `scripts/demo_evidence.py` to refresh it).

Use this as the answer sheet. Only claim what the third column proves.

| Characteristic | Torob (general engine) | Lahim | Evidence you can show |
|---|---|---|---|
| What defines "the same product" | listing text and seller grouping | part number plus package, written rules | `/how` rules with examples; `docs/MATCHING.md` |
| Wrong merges | 3.9 percent of 668 labelled offers (4.5 strict) | 0.9 percent (1.5 strict) | `/how` block; `data/eval` |
| Same part split into many cards | 257 of 548 search cards were repeats | one page per part and package | `/how` block; the `1N4007` and `LM2596` searches |
| Original, copy, unknown | one price, mixed | three separate prices, never blended | any part page |
| Per-piece price | pack and piece prices mixed | per piece, pack size shown | a part page with a pack offer |
| Placeholder or absurd prices | can show as the cheapest | flagged, never cheapest, never in a plan | a flagged offer on a part page |
| Package and pin count | not modelled | 30 against 38 pin ESP32, DIP against TQFP | `ESP32`, `ATMEGA328P` searches |
| Parts list to cheapest order | none | BOM paste or Excel upload, plan across shops with shipping | the BOM scene |
| Honesty about freshness | not shown per offer for this market | crawl date on every offer and on `/shops` | part page and `/shops` |
| Language | Persian general | Persian, right-to-left, Persian digits | everywhere |
| **Coverage (where Torob wins)** | about 373 component shops | 7 shops | say it yourself, it builds trust |

Do not claim: that Lahim has accounts, a cart, payments, price history, live stock, or users. It has none, and the product notes say so.

---

## 4. Feature coverage map (nothing is left out of the video)

| Feature | Scene |
|---|---|
| Search by part number, any maker spelling (`L7805CV`, `LM7805`, `7805`) | 1:00 (say it) |
| Search in Persian (`مقاومت 10 کیلو`) | 1:00 (type it once, 3 seconds) |
| Suggestions, categories, filters, sort, chips, shareable URL | 1:00 and 2:00 (show the URL in the address bar) |
| Part page: offers, tiers, minimum order, stock, authenticity, datasheet, gallery | 1:00 |
| Original, copy, unknown shown separately | 1:00 |
| Flagged suspicious prices | 1:00 |
| Quantity calculator and price spread | 1:00 |
| My list, CSV export | 1:00 and 2:30 (one second each) |
| Grouping rules (package, silicon, board variants) | 2:00 |
| BOM paste, examples, policy any, no copy, originals only | 2:30 |
| BOM Excel and CSV upload, column review, header detection | 2:30 |
| Boards multiplier | 2:30 |
| Plan with per-shop subtotal, shipping assumption, free-shipping threshold, reasons | 2:30 |
| Comparison against Torob on Torob's own data | 3:50 |
| Shops page with freshness | 3:50 |
| Read-only crawl, offline build, bounded requests, tests, verifier | 4:20 |
| Phone layout | add a 5-second phone-width cut at 1:00 or on the closing screen |

---

## 5. If something goes wrong while recording

- A search is slow or a page is empty: reload once. The API caches nothing, but the snapshot is local, so it should answer in under a second.
- The plan shows different totals from the script: read the numbers off the screen, not from this file. The figures here (731,700 and 522,900 for the first example with "any"; 654,768 with originals only) come from the snapshot of 17 December 2026 and change if the snapshot changes.
- Shop photos missing: the image proxy needs a direct connection to the Iranian shop hosts. Record on this PC, not on a server abroad.
- A Torob page you saved looks different from your notes: say less, not more.

## 6. Questions the recruiters are likely to ask

- **Why not just scrape Torob?** It blocks bots, and the point is a better grouping, not a copy of their data. Lahim crawls the shops directly and politely.
- **Is it AI?** The grouping is rule-based and testable. AI built and checked the product, and the plan is an LLM pass for the offers the rules mark uncertain (roughly half of the offers carry low confidence today). Say this plainly.
- **Why only seven shops?** Depth before breadth: correct grouping needs per-shop parsers and checks. A new shop is a parser plus a fixture test.
- **What would you do next?** More shops, an LLM pass on uncertain offers, price history, an alert when a part is back in stock.
- **What does the CH340 decision mean?** A board with a CH340 and one with another USB chip run the same sketch, so they are the same part with a different attribute. I considered splitting them and decided against it.
