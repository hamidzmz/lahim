# Grouping audit: products whose page mixes different things

Date: 2026-12-18. Snapshot: `data/parts.db` as built on the owner's machine (30,915 parts, 3,691 with at least 3 offers). Method: read-only heuristics over `part_stats` and `search_offers`, run by `scripts/audit_grouping.py` (the full lists are the CSV files named below). The heuristics find groups that look wrong; each list needs a human or evidence check before a rule is changed. Nothing in the data was altered.

Trigger: the result row for `board:Arduino Mega 2560` showed an original price below the copy price. The prices are the shops' own, but the group mixes products (Mega WIFI, ADK, Pro Mini Mega, an LCD shield, a 46.4M toman listing). This audit looks for the same defect everywhere.

## Result: six kinds of defect

| # | Kind | Groups | What it means | CSV (in `artifacts/qa/2026-12-18/`) |
|---|---|---|---|---|
| 1 | A board, module or kit sold under a chip or passive group | 14 | the chip's price page lists dev boards and kits that contain the chip | `grouping-audit-board_or_module_inside_chip_or_passive.csv` |
| 2 | One chip group names different package families | 11 | for example 7805 TO-220 together with TO-3 metal-can parts; AMS1117 SMD with TO-252 | `grouping-audit-mixed_package_in_chip_group.csv` |
| 3 | A passive group mixes type or rating | 26 | 10 nF caps of 1 kV, EMI filters, mylar and polyester caps in the same group as 0805 SMD parts | `grouping-audit-passive_mixes_type_or_rating.csv` |
| 4 | Unflagged price outliers (more than 8 times the group median) | 10 | placeholder or per-lot prices that the flagging rules did not catch | `grouping-audit-unflagged_price_outlier.csv` |
| 5 | Copy dearer than original by more than 15% | 6 | the symptom the owner saw; mostly a result of kinds 1 to 3 plus real shop pricing | `grouping-audit-copy_dearer_than_original.csv` |
| 6 | Pack sizes mixed in one group | 227 | informational: unit prices are derived from pack size; check a sample, not necessarily a defect | `grouping-audit-pack_sizes_mixed.csv` |

A wider spread screen (p90 / p10 of unit price above 3) flagged 809 of 2,111 groups with at least four priced offers, and 327 above 5. Spread alone is not proof (shops price differently), so it is only a prioritization hint; the full table is `grouping-audit.csv` with a `suspicion` column.

## The groups, by kind

### 5. Copy dearer than original (all 6)

| Group | Offers | Original from | Copy from |
|---|---|---|---|
| `board:Arduino Uno` | 43 | 833,000 | 1,135,462 |
| `board:Arduino Mega 2560` | 34 | 3,400,000 | 4,418,280 |
| `chip:IRF640N:TO-220` | 12 | 61,580 | 85,703 |
| `chip:C945:SMD` | 7 | 1,170 | 2,170 |
| `passive:capacitor electrolytic 470µf 10v` | 7 | 4,420 | 8,980 |
| `passive:capacitor tantalum 100µf 6.3v` | 3 | 24,680 | 52,000 |

### 1. Boards, modules and kits inside chip groups (top by offers)

`chip:STM32F103C8:LQFP` (BlueWave and BLUEMCU boards, a header board), `chip:ATTINY85:` (Digispark board), `chip:SIM800C:` (GSM board), `chip:STM32F103ZET6:`, `chip:STM32F103VCT6:TQFP`, `chip:STM32F405RGT6:TQFP` (development boards), `chip:TDA7297:` (an amplifier kit), `chip:AT89S51:DIP` (a robot kit). Effect: the group's price range includes boards costing 3 to 8 million toman next to a 320,000 toman chip.

### 2. Mixed packages in a chip group

`chip:7805:TO-220` (46 offers, 5 are TO-3 metal-can), `chip:AMS1117:SMD` (34), `chip:7809:TO-220`, `chip:7815:TO-220`, `chip:MAX232:DIP` (DIP and SMD), `chip:78M05:SMD`, `chip:OTS-16-03:`, `chip:LM317:SMD`, and the case that shows the effect most clearly: `chip:LM317K:SMD` holds a 37,800 toman TO-252 part next to metal-can LM317K parts at 173,000 to 3,799,400 toman.

### 3. Passives that mix type or rating (top by offers)

`passive:capacitor 100nf` (1 kV and SMD together), `passive:capacitor ceramic 4.7nf`, `passive:capacitor 10nf` (an EMI filter priced 34,900 to 42,700 next to 660 to 8,070 toman capacitors), `passive:capacitor 1nf`, `passive:capacitor ceramic 220pf`, `passive:capacitor ceramic 2.2nf`, `passive:capacitor 4.7nf`, `passive:capacitor ceramic 1nf`. The rest are in the CSV.

### 4. Unflagged outliers

`chip:220VAC:` (67 offers, which is not a part: a value read as a part number), `chip:20X20MM:`, `chip:30X30MM:`, `chip:7X5MM:SMD`, `chip:150UH:` (all dimensions or inductor values read as part numbers), `module:NEO-6M MODULE`, `passive:capacitor electrolytic 10µf 16v`, `chip:LM317K:SMD`. Two sub-problems: (a) non-part tokens become part keys; (b) the price flag rules (`too_low`, `too_high`) miss prices such as ULN2803APG at 387,000 to 562,000 toman against a 25,300 to 95,000 toman median.

## What to do (for the grouping fix session)

1. Treat the Mega 2560 group as one case of kinds 1 to 3; write rules from the evidence of these lists, not from the Mega titles alone.
2. Rules to add or tighten in `partscan/matching/canon.py` and `build.py`: dev-board and kit words (`برد توسعه`, `هدربرد`, `کیت`, `module`, `shield`, `programmer`) keep an offer out of a chip or passive group; package words `قابلمه`, `TO-3` split from `TO-220`; passive keys carry voltage class and dielectric/type when the title states them (`1KV`, `مایلار`, `پلی استر`), and EMI filters are not capacitors; dimension and value tokens (`20X20MM`, `150UH`, `220VAC`) are never a chip family.
3. Price flags (`partscan/` flag rules): consider a robust outlier rule (for example more than 8 times the group's median unit price) as a third flag, then re-check that flagged offers are never shown as cheapest.
4. Measure with `partscan.matching.evaluate`, record before and after counts for each CSV above, and keep the per-kind lists as regression fixtures.

Not decided here: whether CH340 clones and original R3 boards stay one group (shops label some CH340 boards «اصل»). Surface the facts; do not change authenticity values.
