# Lahim (لحیم): 5-minute demo video plan and script

For the Torob "AI Product Engineer" application. The video must be at most 5 minutes. Torob judges **innovation, the problem you found, your own idea, and the decisions you made**, so every scene below says which of the four it proves.

Narration is in English with the Persian words you point at on screen. If you want to narrate in Persian, translate the "Say" lines; the timings do not change. About 130 words per minute: the whole narration is roughly 640 words.

---

## 0. Before you record (30 minutes, do not skip)

The numbers in the script match the snapshot **after** these steps. Without them some scenes show different results.

1. **Data state.** Everything below was checked on 2026-12-19 against the live site and the snapshot of 2026-12-19 (103,313 offers from the new full crawl; skytech is partial). The site is live at `https://lahim.hirasatech.ir`; record from that address. The previous snapshot (2026-12-17, 51,115 offers) is replaced. After any later snapshot goes live, prices, counts and some group names on screen change: re-run `python -X utf8 scripts/demo_evidence.py` and `node scripts/demo-screenshots.mjs`, read every row marked CHANGED in `docs/demo/evidence/claims.md`, and update the numbers in the "Say" lines. Record either entirely before or entirely after the switch, never across it.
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
- **Say:** "Torob has many shops, but it groups components like consumer products. One Torob product for an ESP32 board mixes 30-pin boards, 38-pin boards and bare modules. A Torob product for the ATMEGA328P-AU also holds the ATMEGA328A and the ATMEGA328PB, which are different chips. In the first three result pages I saved for 1N4007, 48 of the 73 distinct cards are the same DO-41 diode. And the headline price of the ATMEGA328P-AU product is 498 toman, while the middle offer inside that same product is about 546 thousand. For a technician at the bench that is useless."
- **Evidence (all from the saved Torob data; Torob is not requested again):**
  - ESP32 product (`data/torob_baseline/d_2.json`): of 59 offers the hand labels give 31 board with unknown pin count, 14 38-pin, 10 30-pin, 4 bare WROOM-32D/E/U modules.
  - ATMEGA328P-AU product (`d_0.json`): 29 ATMEGA328P, plus ATMEGA328A, ATMEGA328PB and ATMEGA328 offers; the product's own header says "from 498 toman, in 28 shops" while the median of its 29 priced offers is 546,000 (the cheapest offer is the 498 one). The IRF3205PBF product (`d_4.json`) shows the same thing: header "from 111 toman", median offer 99,700.
  - NE555P product (`d_3.json`): one BTS555 offer, a different part, sits among 92 offers.
  - 1N4007 search (`s_7_p0` to `s_7_p2`, the first three result pages of the 742 results Torob reported): 73 distinct cards, 48 of them the DO-41 diode, 32 of those sold as a single piece (the rest are packs of 10 to 5,000). This is where PRODUCT.md's "32 separate products" comes from: say "32 single-piece cards for one diode".
  - Full numbers and sources: `docs/demo/evidence/claims.md`.
- **Check before you say it:** open each saved file or page and read the number off it before you record. The label "wrong merge" is a hand label of mine; say "I labelled", not "Torob admits".
- **What the Torob numbers are, exactly** (recounted from the raw saved JSON by `scripts/verify_torob_numbers.py` on 2026-12-20; every stated number matched):
  - nine product pages, 798 offers, of which 668 carry a hand label; the other 130 (for example ESP32 boards whose title gives no pin count, chargers whose title says nothing about protection) are not counted either way;
  - wrong merge = an offer whose labelled part is not the most common labelled part of its Torob product: 30 of 668 (4.5 percent) strict, 26 (3.9 percent) if the four LM2596 constant-current boards count as the plain module; Lahim's matcher on the same titles: 10 (1.5 percent) and 6 (0.9 percent);
  - of Torob's 26, 21 are clear-cut (a different chip, a different pin count, a bare module, a different MOSFET) and 5 depend on a labelling judgement (TP4056 with or without protection circuit, a smaller diode package);
  - search results: the first three result pages of nine searches (595 to 920 results each); 548 labelled cards, 513 of them parts; 257 repeat a part and pack size already shown (47 percent of 548, 50 percent of the 513 part cards);
  - Lahim's 0.9 and 1.5 percent were **not held out**: the matcher's rules were tuned while looking at these same titles. Only the 125-offer held-out split of Lahim's own data (1 wrong merge) was never used for tuning. Say "on the same titles", never "on unseen data".

### 0:30 to 1:00. Why this market (screen: Lahim home page, the line "۱۰۳٬۳۱۳ قیمت از ۷ فروشگاه")

- **Show:** the home page, then the category bar.
- **Say:** "I chose electronic parts for three reasons. First, there is an objective answer to 'is this the same product': the part number and the package. Second, the buyer is concrete: a repair technician who has a part number in hand and needs to know who has it, whether it is original or a copy, and what one piece really costs. Third, they rarely buy one part. They buy a list. So I built Lahim: seven Iranian shops, fifty-one thousand prices, one page per real part."
- **Honest line:** "Torob covers far more shops. Lahim covers seven. My claim is about how well the data is grouped, not how much of it there is."
- **Why (section 7, D1 and D9):** an electronic part has an objective identity, the buyer is a specific person, and they buy lists; seven shops because each needs its own parser and tests, so depth comes before breadth.

### 1:00 to 2:00. Search and a part page (screen: search `IRF3205`, then its page)

1. Type `IRF3205` in the search box, show the suggestions, press Enter. One result group: **IRF3205, TO-220**.
2. Open it. Point at, in this order:
   - the **three separate price lines**: original, copy, unknown. "These are never blended into one 'from' price. A copy at 54 thousand next to an original at 104 thousand is two different decisions."
   - **price per piece**, and a pack offer whose price was divided by its pack size.
   - the **offers table**: shop, seller, stock, minimum order, price tiers, the crawl date on each row.
   - a **flagged price**: the IRF3205 page has none, so open `NE555` / `555 · DIP` (5 flagged offers, for example giga at 8,030 toman while the median trusted price in stock is 46,590): the price is struck through, marked "قیمت مشکوک", it is never the cheapest, and its button is the neutral «مشاهده» instead of the blue «خرید». "Marked, never chosen as the cheapest."
   - the **quantity calculator**, the datasheet link, and the buy button on every offer row (the same short button in the calculator rows): "buying happens on the shop's own site; Lahim never touches the cart."
   - the **price spread chart**, best shown on `Arduino Uno` (37 offers): one row per class (original, copy, unknown) and a flagged row; click a dot to see the shop, price and its buy button. Say: "every offer is a dot, classes are never mixed, the suspicious price sits in its own row." (About 15 seconds.)
3. Add the part to **لیست من** (my list). "A list I can turn into an order later."

Say: "One part, one page. Original, copy and unknown are separate. Every price is per piece and carries the date it was read. A suspicious price is shown but never offered as the cheapest."

**Why each of those (section 7):** one page per part because the part number plus the package is what an engineer would swap on a board (D2); per piece because a pack price is not comparable with a single piece (D4); a flagged price stays visible but is never the cheapest because a wrong cheap price costs the buyer money and trust (D5); original, copy and unknown stay separate because copies are a real market and a blended price misleads (D6); the shop button opens the shop's own page because buying happens there and Lahim has no cart (D8).

### 2:00 to 2:30. Grouping, live (screen: four quick searches)

Show only the result list each time, 6 to 7 seconds each:

- `ESP32` (152 results): "30-pin and 38-pin boards are different parts, so they are different pages; the ESP32-S3 and the ESP32-C3 are different silicon." The first result is the board with an unlisted pin count (16 offers), then the S3 (23), the 38-pin board (10) and the C3 (11); scroll to show the 30-pin page, which exists.
- `ATMEGA328P`: "The DIP and the TQFP are different packages. They do not fit the same socket, so they are two pages."
- `LM2596`: "The module, the chip, and the high-voltage LM2596HV are three different things."
- `1N4007`: "Through-hole and surface-mount: two pages, instead of dozens."

Say: "The rule is simple and written down: manufacturer prefixes and suffixes do not split a part, a different package or different silicon always does. Whether a board uses a CH340 or another USB chip is an attribute, not a different product. I decided that deliberately."

**Why (D2 and D3):** the rule is "would an engineer swap it on the board without re-checking the design". I also reviewed the result by hand: it is far better than Torob on popular parts, but about 10 percent of random groups still had a wrong merge, so I fixed the biggest defect kinds before the new snapshot. Say that if a reviewer asks how good the grouping really is.

### 2:30 to 3:50. The parts list (screen: **لیست قطعات و ارزان‌ترین خرید**, `/list`) (this is the scene to rehearse most)

1. **Paste.** Click an example chip ("نمونه: تعمیر منبع تغذیه"). Show the three authenticity choices: any, no copies, originals only. Press **محاسبهٔ ارزان‌ترین خرید**.
2. **Result.** Say: "For this power-supply list of nine lines, buying every item at its cheapest shop costs 725,400 toman across three shops, because each shop adds shipping. The plan Lahim picks costs 516,600 toman, all from one shop. It adds the shipping per shop, shows it as an assumption, and says why each line was chosen." Point at the shipping line, the free-shipping threshold note, and the unavailable lines.
3. **Switch to originals only.** "Same list, originals only: 661,884 toman across two shops, and it tells you which line no shop has as an original. The policy is a visible choice, not a hidden default."
4. **Upload.** Open the **بارگذاری فایل** tab. Drag in `01_fa_invoice.xlsx`.
   - Show **step 2, the columns**: header found on row 3 below a merged title; "ردیف / شرح کالا / تعداد" detected; the total row skipped; quantities written in Persian digits read correctly.
   - Say: "Real files are messy. The importer finds the header row, the part column and the quantity column by looking at the headers and at what is in the cells. You can correct any column before calculating."
5. **Show breadth, fast** (a few seconds each): the old `.xls`, a KiCad CSV, then the sample files link. "Excel, the old xls format, LibreOffice, CSV with Persian text, tab-separated text: all read. Hidden rows and DNP rows are skipped and reported. A file that is not a spreadsheet, or is too big, gets a clear Persian message."
6. **Boards.** Set the board multiplier to 5. "Five boards: quantities multiply, the plan updates."
7. Click **محاسبه** again; scroll the plan to the end.

**Why this scene exists (section 7, D10 to D13); say this in two sentences:** "A technician rarely buys one part; a workshop buys a list, and the cheapest item at each shop is usually not the cheapest order, because every shop adds shipping. Real parts lists are spreadsheets with title rows, merged cells and Persian digits, so the upload finds the columns by itself, shows what it understood, and lets you correct it, because a wrong silent guess would put a wrong quantity into an order."
- If asked **why the plan ignores the prices in my file:** all prices come from the crawl, so the numbers are never invented (D12).
- If asked **why paste and upload give the same answer:** the file is parsed on the server with the same rules as pasted text, so there is one place to test and secure (D12).
- If asked **why shipping is 110,000 toman:** most shops publish no flat fee, so it is an assumption, shown as its own line, with the free-shipping thresholds that are known (D10).

### 3:50 to 4:20. Proof (screen: **روش کار** `/how`, then **فروشگاه‌ها** `/shops`)

- On `/how`, point at the comparison block: "I labelled 668 offers inside nine Torob products with these rules, before tuning, and kept a part of my own data out of tuning. Wrong merges: 0.9 percent for Lahim, 3.9 percent for Torob. Strict measure: 1.5 against 4.5. In Torob search results, 257 of 548 cards were the same part with the same pack size listed again."
- Say the caveat out loud: "It is a small sample, and I report it at its real size."
- On `/shops`: "Seven shops, the number of prices each, how many are original or copy, free-shipping thresholds, and when each was last read. Nothing is invented: a missing value stays a dash."

### 4:20 to 4:50. Decisions and how it was built

Every sentence below has its full reason, the alternative we turned down and the evidence in section 7 (D14 to D20). Pick the four that fit the time; the rest are for questions.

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
| **Coverage (where Torob wins)** | at least 315 different shops appear in the nine product pages I saved (the total Torob has was not measured) | 7 shops | say it yourself, it builds trust |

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
- The plan shows different totals from the script: read the numbers off the screen, not from this file. The figures here (725,400 and 516,600 for the first example with "any"; 661,884 with originals only) come from the snapshot of 19 December 2026 and change if the snapshot changes.
- Shop photos missing: the image proxy needs a direct connection to the Iranian shop hosts. Record on this PC, not on a server abroad.
- A Torob page you saved looks different from your notes: say less, not more.

## 6. Questions the recruiters are likely to ask

- **Why not just scrape Torob?** It blocks bots, and the point is a better grouping, not a copy of their data. Lahim crawls the shops directly and politely.
- **Is it AI?** The grouping is rule-based and testable. AI built and checked the product, and the plan is an LLM pass for the offers the rules mark uncertain (roughly half of the offers carry low confidence today). Say this plainly.
- **Why only seven shops?** Depth before breadth: correct grouping needs per-shop parsers and checks. A new shop is a parser plus a fixture test.
- **What would you do next?** More shops, an LLM pass on uncertain offers, price history, an alert when a part is back in stock.
- **What does the CH340 decision mean?** A board with a CH340 and one with another USB chip run the same sketch, so they are the same part with a different attribute. I considered splitting them and decided against it.
- **Why did you build a parts-list tool at all, and why a file upload?** Section 7, decisions D10 to D13.
- **How do you know a part is original or a copy?** You do not: Lahim reports what the shop says. Section 7, decision D6.

---

## 7. Decision log: what we decided, why, and what we turned down

Each entry says what we do, the reason we wrote down when we decided, the alternative we rejected, and where the evidence is. The reasons are quoted from the project's own records (`PRODUCT.md`, `docs/MATCHING.md`, the intent records in `docs/intent/`, the specs in `docs/specs/`, `AGENTS.md`, `plan.md`). Where I add my own reading of a decision, the entry says so. If a decision has no written reason in those records, it is marked "no written reason" and you should not invent one on camera.

### A. The product

**D1. The market is electronic components, for a repair technician.**
- *Why:* three reasons, in your script's own words: there is an objective answer to "is this the same product" (part number plus package); the buyer is concrete (a technician with a part number read off a board, often on a phone at the bench); and the same people rarely buy one part, they buy a list. `PRODUCT.md`, "Users" and "Product Purpose".
- *Not chosen:* a general price engine. General engines treat a transistor like a pair of shoes, which is the gap Lahim exists for.
- *Say:* "An electronic part has an objective identity, the buyer is specific, and they buy lists."

**D2. A page is one real part: part number plus package, not one listing.**
- *Why:* a part is "what an engineer would accept as interchangeable on a BOM line without re-checking the design". A different package, different silicon, or a board variant that changes wiring always splits (ATMEGA328P-PU in DIP against -AU in TQFP; 30-pin against 38-pin ESP32). A maker prefix or suffix never splits (`L7805CV` = `LM7805` = `7805`). `docs/MATCHING.md`, "Identity".
- *Not chosen:* grouping by listing text, which is what the saved Torob pages show: different chips in one product, the same diode on dozens of cards.
- *Evidence:* `data/eval/report.json` and `docs/reports/2026-12-19-grouping-review.md`. Honest limit: the 1.5 percent wrong-merge figure is for nine popular parts; in random groups of three or more offers the hand review found about 10 percent wrong merges (95 percent range 5.5 to 17.4), which is why the 2026-12-19 grouping fixes were made.

**D3. Things that do not split a part: pack size, USB chip, authenticity.**
- *Why:* a 10-pack and a single piece are the same part, so prices are compared per piece. A CH340 board and one with another USB chip run the same sketch, so the chip is an attribute for a filter, not a different product.
- *The CH340 decision (2026-12-18, owner):* a first version split the Uno, Nano and Mega 2560 by USB chip. You reviewed it and chose one group. The arguments for splitting that you weighed and did not adopt: the original Uno Rev3 uses an ATmega16U2, so a CH340 board needs another driver, and Torob lists CH340 boards as separate cards. Revisit only with you, because it changes the rubric. `docs/MATCHING.md`, "Decision: the USB bridge stays an attribute".
- *Related rule:* labels in `data/eval` are never edited to fit a rule.

**D4. Every price is per piece.**
- *Why:* a technician needs what one piece really costs. A pack price divided by the parsed pack size is the only fair comparison, and the research the chart spec cites (Baymard) says shoppers need the unit price next to the package price. Pack size is shown when a price was derived from a pack.
- *Honest limit:* the 2026-12-19 review found roughly 100 to 130 offers where "N تایی" was wrongly read as a pack; the fix is in `docs/specs/2026-12-19-grouping-fixes-spec.md`.

**D5. Suspicious prices are shown, flagged, and never the cheapest.**
- *Why:* a wrong cheap price costs a buyer money and trust. The saved Torob data has a product header "from 498 toman" for a chip whose middle offer costs about 546 thousand, and "from 111 toman" for a MOSFET whose middle offer costs about 99,700. A flagged price stays visible (struck through, with a Persian reason), never feeds a "from" price, and is never chosen by the BOM optimizer. `PRODUCT.md`, principle 2; `AGENTS.md`, L2.
- *Not chosen:* hiding them. A hidden price looks like a missing offer; a shown, marked one is honest.
- *My reading:* on the offer rows the button for a flagged or out-of-stock offer is the neutral «مشاهده», not the blue «خرید», so Lahim never invites a purchase it would not recommend.

**D6. Original, copy and unknown are separate prices, and "original" is the shop's claim.**
- *Why:* copies are a real market and buyers want to compare them, but a blended "from" price would mislead. So originals, copies and unknown each get their own price, and the BOM tool has an "originals only" switch. `docs/MATCHING.md`, "What does NOT split".
- *How it is detected:* wording and badges the shop publishes. Skytech has a badge image (ORIGINAL, Notoriginal(copy), Refurbished); roboeq has an authenticity field and words in the title; the other shops use words in the title, SKU or URL (for example «-copy»). A fixed list of Persian and English patterns is applied in order, most specific first. If the shop says nothing, the class is unknown, about 75 percent of offers today. Lahim does not guess from price or brand and does not verify parts. The code is `partscan/normalize.py` (the patterns) and each shop's parser in `partscan/parsers/`. Numbers in the 2026-12-19 snapshot (103,313 offers): unknown about 78,000, original about 22,000 (about 18,700 of them are skytech's badge), copy about 1,800, refurbished about 740.
- *Known limits to say plainly:* a counterfeit the shop labels "original" shows as original; a genuine part with no wording shows as unknown; roboeq labels CH340 clone boards «اصل» and we keep the shop's word (D3); a word such as «معمولی» (ordinary) or «چینی» (Chinese) in a title reads as copy even when the shop did not mean it.
- *Not chosen:* inferring authenticity from price. That would be inventing a claim (`AGENTS.md`, L2).

**D7. "Say why": every grouping, flag and BOM choice can explain itself in one sentence.**
- *Why:* `PRODUCT.md`, principle 3. It is also why the part page shows what the shop wrote and the BOM plan gives a reason per line.

**D8. Buying happens on the shop's own site: no accounts, no cart, no payments.**
- *Why:* out of scope by design (`AGENTS.md`, section 1), and Lahim is read-only toward the shops. Every offer has a button that opens that offer's page on the shop in a new tab.
- *Not chosen:* a cart. It would make Lahim act on a shop or on a buyer's behalf, which is a "stop for approval" event in the project rules.

**D9. Seven shops, depth before breadth, and Torob is not a data source.**
- *Why seven:* correct grouping needs a parser and a fixture test per shop; a new shop is a parser plus a test. Coverage is where Torob is ahead (hundreds of shops against seven), and the video says so.
- *Why not Torob as data:* it blocks bots and the project rule is no new Torob requests; it is only the "before" in the comparison. `docs/SCRAPING_PLAN.md`, "Not doing". The saved measurements in `data/eval` and `data/torob_baseline` were taken once on 2026-12-17.

### B. The parts list (BOM)

**D10. Why a parts-list tool at all.**
- *Why:* the product's secondary users are small workshops buying a list in quantity, and technicians rarely buy one part. A list turns into the cheapest complete order across shops. `PRODUCT.md`, "Users" and "Product Purpose".
- *Why the cheapest per item is not the plan:* every shop adds shipping. In the power-supply example, buying each of nine items at its cheapest shop costs 725,400 toman across three shops; the plan the optimizer picks costs 516,600 from one shop. Shipping is a flat 110,000 toman per shop where the shop publishes no fee (a stated assumption, shown as its own line), with the known free-shipping thresholds for ickala (5,000,000) and ECA (10,000,000). `partscan/bom/optimize.py`; `PRODUCT.md`, "Capabilities and Constraints".
- *Why three policies (any, no copies, originals only):* authenticity is a visible choice, not a hidden default.
- *Why one bounded request, not a job:* a plan takes about 1.5 seconds for 300 lines, so there is no progress bar (`.claude/rules/background-processing-law.md`). The cap of 300 lines was raised from 100 only after that timing was measured.

**D11. Why a spreadsheet upload, not only paste.**
- *Why:* on 2026-12-18 you asked that the BOM tool also accept Excel files "for every kind of excel and scenario as accurate as possible". The reason in the intent record: real BOMs are spreadsheets, with title rows, merged cells, several sheets, designator lists, do-not-populate rows, Persian digits and many header spellings, while paste only took simple CSV. `docs/intent/2026-12-18-excel-bom-import.md`.
- *What the upload accepts:* `.xlsx`, `.xlsm`, `.xls`, `.ods`, CSV and tab-separated text, from KiCad, Altium, EasyEDA, JLCPCB and supplier carts, and hand-made Persian or English sheets.

**D12. How the upload is designed, and what we turned down.**
- *Server-side parsing (chosen)* over parsing in the browser: the same rules for paste and upload, hardening and limits in one place, testable with fixtures, no large library in the browser, and nothing stored. Client-side parsing would duplicate the rules in TypeScript, grow the bundle and enforce security limits only on the client. `docs/specs/2026-12-18-excel-bom-import-spec.md`, section 12.
- *A review step (chosen)* over silent guessing: the tool shows the detected sheet, header row and columns and lets you correct any of them. A wrong silent mapping would put wrong quantities into an order. The rule is "never silently change a quantity or a part number"; every skipped, merged or inferred row is reported.
- *Prices, links and totals in the file are always ignored:* all prices come from the crawl (`AGENTS.md`, L2).
- *Do-not-populate rows* are excluded by default, listed, and switchable. The board multiplier multiplies quantities.
- *One reader, python-calamine, for `.xlsx`, `.xlsm`, `.xls` and `.ods`*, chosen after a measured comparison in Phase 0 (fast and light enough for the caps, reads all four formats). `.xls` and `.ods` are second-class on purpose: hidden rows in `.xls` cannot be detected, and the preview says so. `docs/reports/2026-12-18-excel-import-phase0.md`.
- *Limits:* 5 MB and 5,000 scanned rows, accepted by you on 2026-12-18.

**D13. Why the upload is hardened.**
- *Why:* an uploaded file is untrusted binary input. The extension is never trusted (the bytes are sniffed first), and the order is size, magic bytes, zip entries and uncompressed size, DOCTYPE or ENTITY in any XML part, then the reader. Files are processed in memory and discarded. Each import runs in a worker process with a 1 GiB memory limit; a crafted spreadsheet that killed a worker is now a clean Persian error, not an API crash (`plan.md`, the BOM upload entry). Errors are stable codes shown as Persian messages (`.claude/rules/persian-user-errors.md`).

### C. The platform

**D14. The data is a snapshot built offline; the API only reads it.**
- *Why:* crawls, matching and index builds are offline jobs; every API request must finish in a few hundred milliseconds with bounded work. The API opens the database read-only, so no request can change data. If something needs more than a few seconds, it becomes an offline job, not a longer request or a fake progress bar. `AGENTS.md`, L6 and L7; `.claude/rules/background-processing-law.md`.
- *The price:* data is as old as the last crawl. That is why the crawl date is shown on every offer.

**D15. Read-only and polite toward the shops.**
- *Why:* Lahim is a guest on seven shop sites. It issues GET requests only, obeys robots.txt, keeps delays and AutoThrottle on, never logs in, never touches a cart, and stops a shop that blocks it instead of working around the block. `.claude/rules/data-honesty-and-shop-boundaries.md`.
- *The sharded crawl of 2026-12-19:* you asked for a finish within about four hours and authorized "any possible method". We raised the ceiling to 8 requests in flight per shop (23 shards in total). The project rule was amended in writing; the delays, robots.txt, AutoThrottle and the stop-on-block rule were not relaxed. `docs/intent/2026-12-19-sharded-crawl.md`.
- *What the measurements said:* the first sharded run was slow because the project drive was saturated by small writes, not because of the shops. Shard databases and resume state moved to the fast local disk, the page cache was turned off, and speeds rose two to six times. Skytech's own server limits it (about 9 pages a minute per shard), so it ended about 60 percent done.

**D16. The look and the stack follow your other platforms.**
- *Why:* Next.js and React with a FastAPI service over SQLite, the same family as your ParsPardaz CRM, so its right-to-left, font and formatting rules carry over (`PRODUCT.md`, "Stack"). On 2026-12-18 you said the interface was too simple and should follow your monitoring and CRM platforms with Yekan Bakh (`docs/intent/2026-12-18-parspardaz-ui-redesign.md`).
- *Fixed choices:* Persian and right-to-left first; one typeface; Persian digits and toman through one helper; teal-green means "original" and nothing else, orange is "copy", grey is "unknown", red is "flagged", and every class also has an icon so colour is never the only cue (`.claude/rules/design-system.md`). Four full result rows on a 390 by 844 phone, 44-pixel touch targets: you accepted four rows on 2026-12-17 because product photos are shown on every row.

**D17. The price chart: one row per class, built by hand.**
- *Why:* the old strip blended original, copy and unknown into one median and one "N times dearer" sentence, which broke the honesty rule; its dots overlapped and could not be reached by keyboard or touch. Research in `docs/specs/2026-12-18-price-spread-chart-spec.md` (strip plots show every value and stay honest for small samples; a logarithmic axis when prices span 5x or more) led to a lane per class plus a lane for flagged prices.
- *Hand-built, not Recharts (my recommendation, approved with "Build it" on 2026-12-19):* no new runtime library for a page that must stay light on a 1 GB server and on phones. The spec's chosen option was Recharts, with a hand-built version as the fallback.

**D18. Deployment: one small Debian server, nginx on the host, images built on the workstation.**
- *Why:* the server has 1 GB of RAM and 1 vCPU and sits in an Iranian data centre where Docker Hub and Debian mirrors can be slow or unreachable, so the server never builds: images are built on your PC and shipped over ssh. Docker and nginx come from Debian's own packages. The database is shipped in rollback-journal mode because SQLite cannot open a WAL database from a read-only mount (the first deploy failed on exactly that). HTTPS is a Let's Encrypt certificate; nginx answers only the Lahim name and drops other names that point at the same server. `docs/intent/2026-12-19-production-deploy.md`.
- *Not chosen yet:* the Parspack CDN.

**D19. Nothing is "passed" by prose.**
- *Why:* the project is built with AI agents, and the author does not grade its own work. An independent read-only verifier agent runs pytest, lint, the type check, the production build and browser checks, and failures are classified. A scripted audit of the live pages (151 checks across phone, tablet and desktop) is repeatable evidence. Tests are never deleted or loosened to make a run pass, and the evaluation labels are never edited to fit a rule. `.claude/rules/agent-independent-verification.md`; `AGENTS.md`, L12 and S3.

**D20. Say the limits out loud.**
- *Why:* `PRODUCT.md`, principle 5, and no invented numbers, users or testimonials. The limits as of 2026-12-19: seven shops against Torob's hundreds; prices are as old as the crawl; about 75 percent of offers have no authenticity wording; skytech is about 60 percent crawled; shipping is assumed; the grouping is much better on popular parts than across the whole catalog (D2); and real BOM files from users have not been tested because none were provided (the BOM spec lists this as an open question that stayed unanswered).
