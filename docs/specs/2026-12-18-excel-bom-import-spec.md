# Technical Specification: Excel and CSV BOM import

- **Document ID**: SPEC-20261218-EXCEL-BOM-IMPORT
- **Date**: 2026-12-18
- **Author**: Claude (agent), for the Product Owner
- **Status**: Design validated by the owner on 2026-12-18 (recommended options); not implemented
- **Target Branch**: `feat/excel-bom-import`
- **Intent Reference**: `docs/intent/2026-12-18-excel-bom-import.md`

---

## 1. Summary and Scope

- **Summary**: add a file path to the BOM tool. The person uploads a spreadsheet; the server reads it in memory with hardened parsers, finds the sheet, the header row and the column roles with deterministic rules, returns a **preview** (what it understood and what it skipped, as plain facts); the person confirms or corrects it; the confirmed lines go to the existing optimizer. The pasted-text path stays and shares the same line rules.
- **Governing rule, "no silent wrong line"**: every line the optimizer receives either came through unchanged from a cell, or carries a visible reason (inferred quantity, merged duplicate, expanded designators, cleaned text). Any row the reader is unsure about is shown for review, never guessed quietly. Accuracy is measured on a fixture corpus against this rule.
- **Goals**:
  1. Accept the files people really have: `.xlsx`, `.xlsm`, `.xls`, `.ods`, `.csv`, `.tsv`, `.txt`.
  2. Handle EDA exports (KiCad, Altium, EasyEDA/JLCPCB, Eagle), supplier cart exports and hand-made Persian or English sheets.
  3. Detect structure automatically; let the person correct it without re-uploading.
  4. Be safe against hostile files and bounded in time and size.
  5. Be measurable: a corpus, metrics, and security tests.
- **Non-goals**: OCR, PDF, images; reading prices, URLs, totals or supplier part numbers from the file (all prices come from the crawl); saving BOMs; writing Excel; editing the user's file; any contact with shops.

---

## 2. Research Findings and What Each Decides

Research on 2026-12-18 (web searches; vendor pages are marketing-level, so only their stated behaviors are used).

| Source | Finding | Decision |
|---|---|---|
| [Octopart BOM tool, improved column import](https://blog.octopart.com/archives/2016/05/bom-tool-update-improved-column-import) and [Getting started](https://octopart.com/pulse/p/getting-started-octopart-bom-tool) | Headers are matched automatically, including non-English ones; the user reviews the detected headers and can change them without uploading again; the manufacturer part number is the key column, manufacturer is strongly recommended; XLSX, CSV and JSON up to 5 MB. | Auto-detect plus a review step; re-detect from the file already in the browser (the client re-posts it with overrides; the server stores nothing). 5 MB limit. Persian headers are first-class. |
| [Mouser, create a BOM](https://www.mouser.com/create-bom/) | At least one of two part-number columns must be mapped; the tool remembers mapping choices for later BOMs. | Require at least one identifying column (part number, or value plus description); remember a mapping per header signature in the browser (phase 2). |
| [JLCPCB, KiCad BOM guide](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad) and KiCad grouped-BOM scripts | KiCad's default CSV headers are Reference, Qty, Value, Footprint, Datasheet, Description; older grouped scripts emit Item, Qty, Reference(s), Value, LibPart, Footprint, Datasheet; JLCPCB's own template uses Comment, Designator, Footprint, JLCPCB Part #. | Seed the alias dictionary with these headers. A `Reference`/`Designator` column with a list such as `R1, R2, R5-R9` is a first-class case (count and expand). `Value` or `Comment` is the part value when there is no manufacturer part number. |
| [openpyxl security notes](https://safeguard.sh/resources/blog/pypi-openpyxl) and advisories | Old openpyxl versions (before 2.4.1) resolved XML external entities; an `.xlsx` is a ZIP of XML, so zip bombs and XML attacks apply; guidance is to install `defusedxml` and check uncompressed size and compression ratio before parsing. | Use a current openpyxl with `defusedxml`; check ratio and uncompressed size before opening; no macros, no external links. |
| [Baymard, price per unit](https://baymard.com/research-articles/price-per-unit) | Show unit price and package price together. | The preview shows the per-line quantity the optimizer will buy; the plan already shows pack and unit prices. |
| Lahim code (`partscan/bom/parse.py`, `app.py`) | Today: CSV with a header containing `qty|quantity|تعداد` and `part|name|قطعه|item`, or free text; max 20,000 characters and 100 parsed lines; errors are English `detail` strings without a `code`. | Keep the paste path working and share line rules (section 5.7); add structured `lines` input; add error `code`s. |

Not found or not verified: Altium's exact Excel column names (the search returned nothing usable), Digi-Key and Mouser cart export headers, and the `python-calamine` library's support for merged cells and hidden rows. These are listed as prototype tasks (section 11), not assumed.

---

## 3. Supported Inputs

| Input | Support | Reader | Notes |
|---|---|---|---|
| `.xlsx` | Yes | `openpyxl`, read-only mode, cached formula values | Merged cells, hidden rows, columns and sheets, and sheet state are available |
| `.xlsm` | Yes, data only | `openpyxl` | Macros are never read or run; a warning "فایل شامل ماکرو است؛ ماکرو نادیده گرفته شد" |
| `.xls` (Excel 97–2003) | Yes | `python-calamine` | Merged and hidden information may be limited (prototype task) |
| `.ods` (LibreOffice) | Yes | `python-calamine` | Same limitation |
| `.csv`, `.tsv`, `.txt` | Yes | Python `csv` after decoding | Encodings tried in order: UTF-8 with or without BOM, UTF-16 with BOM, windows-1256, ISO-8859-6; delimiter detected among comma, semicolon, tab, pipe; a decoding with replacement characters is rejected in favor of the next encoding |
| `.numbers`, `.xlsb`, `.pdf`, images, `.docx` | No | | Rejected with a code and a Persian hint "فایل را به xlsx یا csv ذخیره کنید" |
| Password-protected files | No | | Rejected with `import_encrypted` |

Format is decided from the file's leading bytes (ZIP `PK` signature, OLE `D0 CF 11 E0`, text), never from the file name or the browser's content type.

---

## 4. Scenario Catalogue

Each scenario has an identifier that a fixture file and a test must cover. "Warn" means a visible, plain-language note in the preview; it never blocks.

### 4.1 File level
| ID | Scenario | Expected behavior |
|---|---|---|
| F-01 | Valid `.xlsx` from Excel, LibreOffice, Google Sheets or Numbers export | Parsed |
| F-02 | Wrong extension (an `.xlsx` named `.csv`, or the reverse) | Decided by bytes; parsed |
| F-03 | Empty file, zero bytes | `import_empty_file` |
| F-04 | Over 5 MB | `import_file_too_large` before parsing |
| F-05 | Corrupt or truncated archive | `import_corrupt` |
| F-06 | Encrypted workbook | `import_encrypted` |
| F-07 | Zip bomb (small file, huge uncompressed content or ratio above 100) | `import_file_too_large` or `import_unsafe`, never parsed |
| F-08 | XML with external entities or entity expansion | Neutralized by `defusedxml`; `import_unsafe` |
| F-09 | `.xlsm` with macros | Data read, macros ignored, warn |
| F-10 | Workbook with external links or linked data | Links ignored, never followed; warn |
| F-11 | A non-spreadsheet (PDF, image, executable) renamed `.xlsx` | `import_unsupported_type` |
| F-12 | Dozens of sheets, or a very large sheet | At most 20 sheets listed; at most 5,000 rows and 60 columns scanned; beyond that `import_too_many_rows` for the chosen sheet, with the count |
| F-13 | CSV in windows-1256 (Persian from old Excel), UTF-16, or UTF-8 with BOM | Correct text, no mojibake |
| F-14 | CSV with semicolon or tab delimiter, or quoted multi-line cells | Detected; quoted newlines kept inside the cell |
| F-15 | Unquoted commas inside a description (today's CSV case) | Extra fields glued back into the last text column, as the existing parser does |

### 4.2 Sheet level
| ID | Scenario | Expected behavior |
|---|---|---|
| S-01 | One sheet | Used |
| S-02 | Several sheets with one BOM sheet and others notes, pivot, "Cover", "Revision" | The best-scoring visible sheet is chosen; the others are listed in the sheet selector with their row counts |
| S-03 | Hidden or "very hidden" sheets | Not offered by default; a note says how many were hidden |
| S-04 | Several sheets that are all BOM pieces (one per board or per assembly) | v1: one sheet at a time, with a clear selector; v2 (open decision): "combine all sheets" with a per-sheet note |
| S-05 | Sheet is a chart or empty | Skipped, listed as empty |
| S-06 | Right-to-left sheet view | Reading order is by cell address, not by view; no change |

### 4.3 Header level
| ID | Scenario | Expected behavior |
|---|---|---|
| H-01 | Header in row 1 | Detected |
| H-02 | Title, company name, logo row, project name and date above the header (rows 1 to about 30) | Header row detected by scoring the first 30 rows (alias hits and type contrast with the rows below) |
| H-03 | No header at all, only data | Roles inferred from content (quantity-like integer column, part-number-like text column); the preview states "ردیف عنوان پیدا نشد" and shows the inference for review |
| H-04 | Two-row header (a group row over a name row) | The lower row is the header; upper-row text is prefixed when it disambiguates |
| H-05 | Merged header cells | The merged value is applied to every column it spans |
| H-06 | Header text with line breaks, extra spaces, underscores, punctuation, mixed case, Persian digits, Arabic yeh or kaf, zero-width joiners | Normalized before matching |
| H-07 | Persian, English, German or Chinese headers | Persian and English alias lists ship in v1; German (as Octopart's blog notes) and the common JLCPCB and EasyEDA Chinese labels are a v1.1 candidate; unknown headers are left for the person to assign |
| H-08 | Two columns that could both be the part number (for example "Manufacturer Part Number" and "Supplier Part Number") | Manufacturer part number wins; the other is offered under "ignore" or "supplier code" |
| H-09 | A column that is a row counter ("ردیف", "No.", "Item", "#", 1..n) | Role "row number", ignored; it is never taken as a quantity |
| H-10 | Unknown extra columns (cost, link, stock, notes, reviewer, status) | Ignored; price and link columns are never used as prices or sources |

### 4.4 Row level
| ID | Scenario | Expected behavior |
|---|---|---|
| R-01 | Blank rows | Skipped silently (counted) |
| R-02 | Section rows such as "Resistors" or "خازن‌ها" with no quantity or part number | Treated as group labels; carried as the note of the lines below, skipped as items |
| R-03 | Subtotal, total, "جمع" or "Total" rows | Skipped and reported ("۲ ردیف جمع نادیده گرفته شد") |
| R-04 | Rows below the data holding notes, signatures or dates | Skipped when they have no quantity and no part-like value; reported |
| R-05 | Hidden rows | Skipped by default and reported with a count; a switch includes them |
| R-06 | Filtered-out rows | Treated as hidden |
| R-07 | Do-not-populate rows (a DNP, DNI, NC or "نصب نشود" column or the same words in the description or note) | Excluded by default with a visible list; a switch includes them |
| R-08 | Optional or alternate parts ("optional", "اختیاری", "alt") | Kept, flagged with the note |
| R-09 | The same part on several rows | Merged into one line with the summed quantity and a note "از ۳ ردیف جمع شد"; the unmerged rows stay visible in the details |
| R-10 | Same part with different spelling (case, spaces, hyphens, `NE555P` and `NE555 P`) | Merged only when the normalized key is identical; near matches are left separate and not guessed |
| R-11 | Multi-line cell holding several parts, or several MPNs separated by `/`, `;` or new lines | One row stays one line; a warning "چند قطعه در یک سلول" lets the person split it; no automatic splitting |
| R-12 | A very long cell (above 500 characters) | Truncated for display, full text kept as the query up to the cap, warn |
| R-13 | Cell shows an error value (`#N/A`, `#REF!`) | Row flagged, not used |

### 4.5 Quantity
| ID | Scenario | Expected behavior |
|---|---|---|
| Q-01 | Integer or `2.0` numeric | Used |
| Q-02 | Text `2`, `۲`, `٢`, `2x`, `x2`, `2 pcs`, `۲ عدد`, `2 ea`, `qty 2` | Parsed with the existing count-word rules (extended with `ea`, `pc`, `units`, `ست`) |
| Q-03 | Thousands separators (`1,000`, `۱٬۰۰۰`, `1.000`) | Parsed; ambiguity between `1.000` as one thousand or one is resolved by column context and flagged |
| Q-04 | Fraction or decimal quantity (`0.5`, `1.5`) | Rounded up for whole pieces and flagged ("مقدار اعشاری"), never silently |
| Q-05 | Zero, negative, empty or non-numeric quantity | Empty quantity with a part present: 1 with a warning; zero: skipped with a note (a row "0" is not bought); negative or text junk: row flagged for review |
| Q-06 | Quantity per board and a boards multiplier | The preview has a labeled field "تعداد بُرد" (default 1); quantity is multiplied and the multiplier is shown on every line |
| Q-07 | Quantity versus designator count mismatch (`Qty 3` but `R1, R2`) | Quantity kept as written, row flagged with both numbers |
| Q-08 | No quantity column, only designators | Quantity = number of designators (with range expansion), noted as "از شمارهٔ مرجع" |
| Q-09 | A value that is a formula | The cached value is used; a formula with no cached value (a file never opened in Excel) is flagged "مقدار فرمول محاسبه نشده"; formulas are never evaluated |
| Q-10 | Unreasonably large quantity (above 100,000) | Flagged |

### 4.6 Part identification
| ID | Scenario | Expected behavior |
|---|---|---|
| P-01 | A manufacturer part number column | It is the query; manufacturer, package and description only break ties |
| P-02 | No part number; Value plus Footprint plus Description (the typical KiCad passive row, for example `10k`, `R_0603`, `Resistor`) | Query built as value, package and type words in Persian and English so the existing passive search finds it ("مقاومت 10k 0603") |
| P-03 | Comment instead of Value (Altium, JLCPCB) | Treated as value |
| P-04 | A distributor code only (`C25804`, a Digi-Key or Mouser number) | Not searchable in Iranian shops; kept as a note; flagged "شمارهٔ قطعهٔ سازنده نیست" |
| P-05 | Part numbers Excel damaged: leading zeros dropped, `1E5` turned into a number, `3-4` turned into a date | A date-typed cell in a part column is flagged and its displayed text is used where the reader exposes it; the preview says what cannot be recovered |
| P-06 | Part number with manufacturer prefix or packaging suffix (`ST-L7805CV`, `ATMEGA328P-PU-TR`) | Kept exactly as written; the existing search already strips suffixes; no rewriting in the reader |
| P-07 | Persian description only ("مقاومت ده کیلو ۱/۴ وات") | Used as the query as is (existing Persian number words and value rules apply) |
| P-08 | Part number written with Persian or Arabic digits or letters | Digits converted to ASCII inside part-like tokens only; Arabic yeh and kaf normalized in Persian words |
| P-09 | Description contains the real part number inside text | Not extracted in v1 (guessing); shown as the query so the person can edit |
| P-10 | Duplicate designators across rows | Warn |

### 4.7 Designators
| ID | Scenario | Expected behavior |
|---|---|---|
| D-01 | `R1, R2, R3`, `R1 R2`, `R1;R2`, new-line separated | Counted |
| D-02 | Ranges `R1-R4`, `R1~R4`, `C10-C12` | Expanded when prefix matches and numbers ascend |
| D-03 | Mixed prefixes `R1, C2, U3` in one cell | Counted; flagged if the group's Value suggests one type |
| D-04 | Very long designator lists (above 200 items) | Counted, display truncated |

---

## 5. Processing Pipeline

All stages are deterministic functions (no model calls, no network). Package: `partscan/bom/spreadsheet/` with one module per stage so each can be tested alone.

1. **Sniff and guard**: size, magic bytes, ZIP central directory read (entry count, total uncompressed size, ratio above 100 rejected), encryption markers.
2. **Read**: produce a uniform `Grid` per visible sheet: a list of rows of cell objects `{text, number, kind, hidden_row, hidden_col, merged_from}`; text is Unicode-normalized, control characters removed, length capped. Read-only, cached values only, no macro or link handling.
3. **Choose sheet** (when not forced by `sheet`): score each visible sheet by the number of rows that look like BOM lines (a part-like cell plus a quantity-like cell) and by header alias hits; highest wins; ties go to the first.
4. **Locate header** (when not forced by `header_row`): over the first 30 rows score each as header by alias hits (weighted by role), the share of non-empty text cells, and contrast with the next three rows (header cells are text, the rows below hold numbers and codes). No header found: headerless mode.
5. **Classify columns**: for every column compute a role score from the header alias match (exact, token, fuzzy within one edit for headers of 4 or more characters) plus a content score from the rows below. Content rules: *quantity* = at least 80% of non-empty cells are positive numbers or count-word forms and the maximum is plausible; *row number* = ascending integers starting at 0 or 1; *designators* = cells matching a prefix-plus-number list pattern; *part number* = tokens mixing letters and digits with high uniqueness; *value* = short tokens with units (`10k`, `100nF`, `4.7uF`); *package* = known footprint vocabulary (0402, 0603, 0805, 1206, SOIC-8, TO-220, DIP-8, SMD); *DNP* = column whose values are yes, no, x, 1, empty. Roles are assigned greedily by score with each role used once, except *note* and *ignore*. The result keeps the top three alternatives per column for the correction menu. Scores are internal; the UI says "ستون تشخیص داده نشد" for an unassigned column and nothing else about certainty (L2).
6. **Extract rows** between the header and the end of data, applying hidden-row and filter handling, merged-cell fill, group-label capture (section rows) and subtotal detection.
7. **Normalize lines** with the same functions the paste path uses (`clean_text`, quantity parser, Persian count words), shared in one module so both paths agree (this also removes the small client and server line-count difference found by the fourth verifier run).
8. **Semantic cleanup**: DNP handling, designator counting and expansion, duplicate merge, boards multiplier, optional flags.
9. **Build queries** (section 5.2) and a per-line `notes` list.
10. **Assemble the preview** (section 6.1): sheet and header choices, columns with chosen role and alternatives, the normalized lines, skipped-row counts by reason, and warnings with stable `code`s.

### 5.1 Alias dictionary (v1, to be extended from the corpus)
- **part number**: `mpn`, `manufacturer part number`, `mfr part number`, `part number`, `part no`, `p/n`, `pn`, `part`, `partnumber`, `model`, `شماره قطعه`, `شماره فنی`, `پارت نامبر`, `مدل`, `نام قطعه`, `کد قطعه`
- **quantity**: `qty`, `quantity`, `qnty`, `count`, `amount`, `pcs`, `تعداد`, `مقدار`, `تعداد کل`, `تیراژ`
- **value**: `value`, `comment`, `val`, `مقدار قطعه`, `ظرفیت`, `مشخصه`
- **description**: `description`, `desc`, `details`, `توضیحات`, `شرح`, `مشخصات`
- **package**: `footprint`, `package`, `case`, `پکیج`, `پکیج قطعه`, `فوت‌پرینت`
- **manufacturer**: `manufacturer`, `mfr`, `brand`, `maker`, `سازنده`, `برند`, `شرکت`
- **designators**: `reference`, `references`, `designator`, `ref`, `refdes`, `شماره مرجع`
- **row number**: `item`, `no`, `no.`, `#`, `ردیف`, `شماره`
- **DNP**: `dnp`, `dni`, `do not populate`, `nc`, `fitted`, `نصب نشود`
- **supplier code (ignored)**: `lcsc`, `jlcpcb part`, `digikey`, `mouser`, `supplier part`
- **price, url, total, stock (ignored, never used)**: `price`, `unit price`, `cost`, `total`, `url`, `link`, `قیمت`, `فی`, `جمع`, `لینک`

### 5.2 Query building (priority order)
1. Manufacturer part number, plus the manufacturer as a hint when present.
2. Value, package and a type word taken from the description or designator prefix (R is resistor, C capacitor, L inductor, D diode, Q transistor, U IC, J or P connector), in the form the passive search already understands.
3. Description alone.
4. Nothing identifying: the line is kept in the preview, marked, and excluded from the order until the person fills it.

---

## 6. Contracts

### 6.1 `POST /api/bom/import` (new, stateless)
- **Request**: `multipart/form-data` with `file`, and optional text fields `sheet` (name), `header_row` (1-based), `mapping` (JSON of column index to role), `boards` (integer 1 to 1000), `include_hidden`, `include_dnp` (booleans). The server stores nothing; the browser keeps the `File` and re-posts it with overrides to re-detect, so "change without uploading again" costs one bounded request.
- **Response 200 (`BomImportPreview`)**: `{ file: {kind, size}, sheets: [{name, rows, visible, chosen}], header_row, columns: [{index, header, role, alternatives: [role...], samples: [...3 cells]}], lines: [{qty, query, note, source_row, flags: [code...]}], skipped: {blank, subtotal, hidden, dnp, group_label, other}, warnings: [{code, row?, column?, detail?}], limits: {max_lines, max_rows} }`.
- **Caps**: file 5 MB; uncompressed at most 50 MB and ratio at most 100; at most 20 sheets listed; at most 5,000 rows and 60 columns scanned; cell text at most 500 characters; at most 300 output lines (open decision Q1; today the API accepts 100); parse deadline 5 s (exceeding returns `import_timeout`); expected time for a typical file under 300 ms (to be measured).
- **Error `code`s (L1)** with a Persian catalog entry each: `import_empty_file`, `import_file_too_large`, `import_unsupported_type`, `import_corrupt`, `import_encrypted`, `import_unsafe`, `import_no_sheets`, `import_no_rows`, `import_too_many_rows` (file over 5,000 rows, 60 columns or 20 sheets), `import_too_many_lines` (more than 300 lines read), `import_no_identifying_column`, `import_timeout`. As built: a file with no identifying column is not refused; the response carries its columns and the warning `no_identifying_column` so the person can choose one; one order holds at most 100 lines (preview at most 300). Body shape `{ "code": "...", "field": "file", "message": "..." }`; the English `message` is for logs.

### 6.2 `POST /api/bom` (extended)
- Accepts either `text` (today) or `lines: [{qty, query, note?}]` (new), never both (`invalid_request`); the same caps apply to the number of lines; `policy` and `part_keys` unchanged.
- Gains stable `code`s: `bom_empty`, `bom_too_many_lines`, `bom_text_too_long`, `invalid_request`. The English `detail` stays for compatibility until the web catalog reads `code`.
- The optimizer, plan and assumptions are unchanged.

### 6.3 Shared error helper (EXTEND, closes the L1 gap for these endpoints)
- `partscan/api/errors.py`: `ApiProblem(status, code, field=None, message="")` and an exception handler producing the body above. New endpoints use it from day one; the existing BOM errors move to it in this change; the remaining endpoints are migrated in a separate change.

### 6.4 Web
- **Catalog**: `web/src/lib/errors.ts` maps every `code` to Persian; unknown codes show the generic message and `console.warn` the code. `api.ts` reads `code` from the body.
- **Files**: `web/src/components/bom-upload.tsx` (dropzone and steps), `bom-mapping.tsx` (sheet, header row, columns), `bom-review.tsx` (editable lines), tab wiring in `list-tool.tsx`; `AppSelect` for every dropdown.
- **Static assets**: `web/public/bom-template.xlsx` and `bom-template.csv` (a documented sample), generated by a script and committed.

---

## 7. UI and UX

### 7.1 Flow
1. **Tab** "بارگذاری فایل" next to "لیست من" and "چسباندن لیست قطعات" (`?mode=upload`).
2. **Step 1, file**: a dropzone that is also a native button and `<label>` for a hidden file input (keyboard and screen-reader operable). Text: accepted formats, "تا ۵ مگابایت", a link "دانلود فایل نمونه", and a one-line privacy note "فایل ذخیره نمی‌شود". Drag-over state, selected-file chip with a remove button, errors inline with `role="alert"` and a recovery hint. One bounded request; the button shows "در حال خواندن فایل…" (no progress bar, L7).
3. **Step 2, columns**: shows what was understood: sheet (a dropdown only if more than one visible sheet), header row (a dropdown of candidate rows), and one role dropdown per detected column with three sample cells under it. Roles offered: شمارهٔ قطعه، تعداد، مقدار، پکیج، توضیحات، سازنده، شمارهٔ مرجع، نادیده بگیر. A required-field legend marks that part number (or value) and quantity are the roles needed; an unassigned required role is an inline error. Changing anything re-posts the file and refreshes the preview.
4. **Step 3, review**: a count line ("۴۲ ردیف خوانده شد؛ ۵ ردیف نادیده گرفته شد، جزئیات"), a field "تعداد بُرد", switches "نمایش ردیف‌های مخفی" and "شامل نصب‌نشده‌ها", then the editable lines: quantity stepper, part text input, a flag icon with the plain reason, remove. Skipped rows are listed grouped by reason with the original sheet row number, so nothing disappears unexplained.
5. **Build**: the existing policy choice and primary button "ساختن ارزان‌ترین سفارش"; the plan view is unchanged. The plan header notes "از فایل «name.xlsx»".

### 7.2 Phone
- Step 2 is a list, not a table: each column is a row "ستون B، «Part Number»" with a role dropdown (44px) and its sample cells beneath. The steps are stacked sections with a sticky bottom action. Step 3 lines are cards with quantity and part on one row and flags below. Everything within 390px with no horizontal scroll; the dropzone is a large tap target.

### 7.3 Accessibility and copy
- Visible labels with the red `*` where required; `noValidate`; focus moves to each step's heading when it appears; a polite live region announces results ("فایل خوانده شد: ۴۲ ردیف"); errors are never color only; Latin part numbers isolated; Persian digits everywhere; the platform dropdown only.
- Persian error copy draft: file too large "فایل بزرگ‌تر از ۵ مگابایت است"; unsupported "این نوع فایل پشتیبانی نمی‌شود؛ آن را به xlsx یا csv ذخیره کنید"; encrypted "فایل رمزدار است؛ رمز را بردارید و دوباره بارگذاری کنید"; no identifying column "ستون شمارهٔ قطعه پیدا نشد؛ آن را از فهرست بالا انتخاب کنید".

---

## 8. Accuracy and Quality Plan

- **Corpus** (`tests/fixtures/bom/`, at least 30 files, generated by a script where possible so they are reviewable text and small, plus a few real exports): KiCad default CSV and grouped CSV, Altium-style xlsx, Eagle, EasyEDA and JLCPCB, a Digi-Key and a Mouser cart export (to be authored from their public format descriptions during the prototype), hand-made Persian sheets (Persian digits, Arabic letters, right-to-left view), sheets with title rows, merged headers, section rows, subtotal rows, hidden rows and sheets, DNP columns, designator-only BOMs, no-header BOMs, duplicates, multi-sheet workbooks, formulas with and without cached values, date-damaged part numbers, `.xls`, `.ods`, `.csv` in each encoding and delimiter, and a 5,000-row stress file.
- **Gold labels**: every file has a JSON file of expected `(qty, query, flags)` lines and expected skipped counts.
- **Metrics**: on well-formed files, exact line accuracy of at least 98%; on messy files, 100% of lines with a wrong quantity or part either correct or flagged ("no silent wrong line" is a hard test, not a percentage); column-role accuracy per role; header-row accuracy; parse time and memory on the stress file.
- **Property tests**: generate a clean gold BOM, then apply random noise (title rows, merged cells, hidden columns, Persian digit conversion, extra columns, reordered columns, blank rows, duplicate rows) and require the parser to recover the gold lines or flag the difference.
- **Security tests**: zip bomb, XML entity file, encrypted file, macro file, truncated archive, wrong magic bytes, oversized cell, formula-like text (`=cmd|...`) which must stay inert text and must be escaped on any CSV export (the existing escaping is re-tested), extremely wide and tall sheets.
- **Corpus as built (2026-12-18)**: `tests/fixtures/bom/` holds 205 generated files (207 manifest entries; the over-5 MB files are written on demand) covering every scenario id of section 4 in English and Persian, plus seven real-export shapes (KiCad default and grouped, Altium, JLCPCB/EasyEDA, Eagle, Digi-Key and Mouser style). `python -m tests.bomgen` regenerates the committed corpus byte-for-byte in its labels, or a fresh random one with `--seed`. `tests/test_bom_fixtures.py` (329 checks) proves the files are sound; it does not test an importer. Gold conventions fixed by the corpus and to be confirmed or changed here: the query forms (`value package type` in English, `type value package` in Persian), a KiCad-style `Value` that looks like a part number is the query, quantity from designators carries `qty_from_designators`, a fractional quantity rounds up and carries `qty_fractional`, flag names are provisional. The Digi-Key and Mouser header layouts were written from memory of the public formats and must be checked against real exports. Files produced by Excel, LibreOffice, Google Sheets and Numbers themselves (F-01) cannot be generated here; add anonymized real files when available.
- **Downstream check (reported, not a gate)**: share of corpus lines that resolve to a part in the catalog, to separate parsing mistakes from matching limits.

---

## 9. Invariant and Governance Impact

### 9.1 Product invariants (L1–L12)
- **L1**: stable `code`s and a Persian catalog; shared helper; BOM endpoints migrated.
- **L2**: no price from the file; every inferred or changed line explained; the existing plan assumptions unchanged; a follow-up to add the crawl date and shipping label to the BOM plan stays on the gap list (not hidden by this change).
- **L3**: only `?mode=upload`.
- **L4**: Persian digits and letters normalized on input and shown through `format.ts`; Persian UI; Latin tokens isolated.
- **L5**: none.
- **L6**: no storage; memory only; the upload is discarded after the response.
- **L7**: all caps in section 6.1; the single bounded request; deadline.
- **L8**: the optimizer cost is measured for 100, 200 and 300 lines before the cap is raised.
- **L9**: sniffing, zip and XML defenses, macro and link neutrality, caps, inert text.
- **L10**: section 7.3.
- **L11**: log one structured line per import (kind, size, rows, duration, outcome, error code), never file content or names beyond the extension.
- **L12**: section 10.

### 9.2 SDLC governance (S1–S5)
- **S1**: no third-party contact. **S2**: fixtures contain no personal data (generated or anonymized). **S3**: tests are added, none weakened. **S4**: no deploy change except new Python dependencies in the image. **S5**: this is step two of the chain.

---

## 10. Verification and Test Matrix

| Level | Scope | Command or check | Acceptance criterion |
|---|---|---|---|
| Python unit | Each pipeline stage, alias matching, designator expansion, quantity parsing | `.venv/Scripts/python -m pytest tests/bom` | All pass |
| Corpus | Every fixture against its gold file | pytest parametrized | Metrics in section 8 met; "no silent wrong line" holds on every file |
| Property | Noise round trip | pytest with seeded random | Recovers gold or flags, 500 seeds |
| Security | Hostile files | pytest | Each rejected with the expected `code`, within the time and memory cap |
| API | Every `code`, caps, `lines` versus `text`, regression of the paste path | FastAPI test client | Status, `code` and no stack text; old requests still work |
| Performance | 5,000-row file; optimizer at 100, 200, 300 lines | timed pytest or script | Parse under the target (to be set from the measurement, expected under 1.5 s); optimizer under 2 s for the chosen cap |
| Lint, types, build | Web | `npm run lint`, `npx tsc --noEmit`, `npm run build` | Exit 0 |
| Browser | Upload journeys at 390x844, 768x1024, 1440x900 with corpus files; unreadable file; wrong columns corrected; DNP and hidden switches; boards multiplier; keyboard-only run | `scripts/ui-ux-audit.mjs` extended, screenshots in `artifacts/qa/` | All controls work by mouse, touch and keyboard; no overflow; targets at least 44px; Persian messages; no English or raw codes |
| Independent | Verifier agent | `.claude/agents/verifier.md` | PASS with measured numbers |

---

## 11. Phases and Prototype Tasks

- **Phase 0 (prototype, one day)**, done 2026-12-18; results and recommendations in `docs/reports/2026-12-18-excel-import-phase0.md`, awaiting the owner's approval (section 15): confirm the library choice on real files: merged-cell and hidden-row support in `python-calamine` versus `openpyxl`, `.xls` and `.ods` behavior, memory in read-only mode, timing; author the Digi-Key, Mouser and Altium sample formats from public descriptions; pick the final versions after checking advisories.
- **Phase 1**: shared error helper and BOM `code`s; the `spreadsheet` package for `.xlsx` and CSV; the import endpoint; the upload UI with steps 1 to 3; corpus and tests.
- **Phase 2**: `.xls` and `.ods`; boards multiplier; saved mapping per header signature in the browser; "combine all sheets".
- **Phase 3 (candidates)**: German and Chinese header aliases, an Excel export of the plan, a per-line "choose another match" panel using the existing alternatives.

---

## 12. Options Considered

- **Server-side parsing (recommended)**: consistent rules for paste and upload, hardened and bounded in one place, testable with fixtures, no large library in the browser bundle, no change to the privacy stance (nothing stored).
- **Client-side parsing in the browser** (a spreadsheet library in JavaScript): the file never leaves the device and the server stays untouched, but the parsing rules would be duplicated in TypeScript, the bundle grows, security limits are enforced on the client only, and the public npm package of the most popular spreadsheet library is reported to be stale (to be checked before any decision). Rejected unless the owner prefers "the file never leaves the device" over consistency.
- **One reader versus two**: `python-calamine` alone is one dependency for xlsx, xls and ods but may lose merged-cell and hidden-row information that BOM accuracy needs; `openpyxl` for xlsx plus `python-calamine` for xls and ods keeps the rich information where it matters most. Recommended: both, decided in Phase 0.
- **Automatic guessing with no review step**: rejected. A wrong silent mapping would put wrong quantities into an order; the review step is the safety net.

---

## 13. Open Questions for the Owner (validate before implementation)

1. **Q1**: Raise the line cap from 100 to 300 (after measuring the optimizer) so real BOMs fit, or keep 100?
2. **Q2**: Support `.xls` and `.ods` in v1, or `.xlsx` and CSV only first?
3. **Q3**: Exclude do-not-populate rows by default (shown and switchable), as proposed?
4. **Q4**: Server-side parsing (recommended) or the file never leaving the device?
5. **Q5**: Add the "تعداد بُرد" multiplier in v1?
6. **Q6**: Confirm that price, link and total columns in the file are always ignored.
7. **Q7**: File size limit 5 MB and 5,000 scanned rows acceptable?
8. **Q8**: Remember column mappings in the browser (phase 2) acceptable?
9. **Q9**: Migrate only the BOM endpoints to error `code`s now, and the rest later (proposed), or all endpoints in this change?
10. **Q10**: Do you have real BOM spreadsheets from your workshop or suppliers (anonymized) to add to the corpus? Real files are the best test of "every kind of Excel".

## 14. Owner Decisions (2026-12-18)

The owner answered "Take recommended" to the question listing these choices. The recommended option was applied to each open question:

1. **Q1**: raise the line cap to 300 only if the measured optimizer time for 300 lines is at most 2 s; otherwise keep 100 and report the measurement.
2. **Q2**: version 1 supports `.xlsx`, `.xlsm` and CSV/TSV/TXT; `.xls` and `.ods` come in phase 2 (as the phases in section 11 state).
3. **Q3**: do-not-populate rows are excluded by default, listed in the review, and switchable.
4. **Q4**: server-side parsing.
5. **Q5**: the "تعداد بُرد" multiplier is included (phase 2, as in section 11).
6. **Q6**: confirmed: price, link and total columns in the file are always ignored.
7. **Q7**: 5 MB and 5,000 scanned rows accepted.
8. **Q8**: remembering column mappings in the browser is accepted (phase 2).
9. **Q9**: only the BOM endpoints migrate to error `code`s in this change; the other endpoints follow in a separate change.
10. **Q10**: no answer was given about real BOM files. Phase 1 proceeds with a generated corpus; the owner can add anonymized real files at any time.

Status after these decisions: the design is validated; **implementation has not started and waits for the owner's explicit go-ahead.**

---

## 15. Phase 0 Results (2026-12-18), amendments APPROVED by the owner on 2026-12-18 ("Approve, start Phase 1")

Measured on the corpus; full report `docs/reports/2026-12-18-excel-import-phase0.md`. These replace the matching statements above:

- **Reader (sections 3 and 4, dependencies)**: `python-calamine` is the one reader for xlsx, xlsm, xls and ods. `openpyxl` is dropped from the product plan and stays a test dependency. Reason: at 5,000 rows x 60 columns openpyxl needs 6.5 s and 123 MB, calamine 0.38 s and 1.6 MB; calamine also exposes merged ranges, sheet visibility and password detection.
- **Facts calamine cannot give** (hidden rows and columns, error cells, formula state, macro and external-link parts) come from a small `defusedxml` scanner for `.xlsx` (prototype: 27 of 27 checks, 140 of 140 corpus files, 2.4 s worst case before optimization). Formats `.xls` and `.ods` get a preview note that these facts are not detectable (`.ods` hidden rows are added in phase 2 by scanning `content.xml`).
- **Order of work per upload**: size, magic bytes, ZIP entry count, uncompressed size and ratio, DOCTYPE/ENTITY scan, then the reader; library exceptions map to the codes of section 6.1 (`ZipError` to `import_corrupt`, `PasswordError` to `import_encrypted`, `XmlError` to `import_unsafe`). The extension is never trusted.
- **Dependencies for Phase 1**: `python-calamine`, `defusedxml` (declared explicitly: the API image does not install Scrapy, which pulls it in today), `python-multipart` (latest release, at or above the fixed one; own 5 MB streaming limit). Versions and advisories are rechecked on the day.
- **Open evidence gaps**: the Docker wheel build, Digi-Key and Mouser header layouts (need a real export), real Excel and LibreOffice files.

## 16. Phase 2 delta: `.xls` and `.ods` accepted (2026-12-18)

Owner request: "test the BOM excel file uploading in full ... different kind of style of excel files". Testing found that old Excel files (`.xls`) and LibreOffice files (`.ods`) were refused with `import_unsupported_type`, and the file picker did not offer them.

- `.xls` and `.ods` now go through the same calamine reader as `.xlsx` (`partscan/bom/spreadsheet/reader.py`). `.ods` keeps the archive guard; `.xls` has no archive. An encrypted `.xls` still answers `import_encrypted`.
- Documented limit (formats table, section 4): calamine gives no row visibility for these formats, so hidden rows are read like the rest and the file gets the warning `hidden_rows_unchecked` ("در فایل xls و ods ردیف‌های مخفی تشخیص داده نمی‌شوند ..."). `.xlsx` keeps `hidden_rows_skipped`.
- The upload field accepts `.xls` and `.ods`; its help text names them.
- Detection fixes found with 18 hand-written real-world styles (`tests/fixtures/bom/styles`, `tests/test_bom_import_styles.py`): a sheet that is one column of part numbers (one cell per row) is read as parts, not group labels; "Item" over a column of part numbers is the part column, not a row counter; "مقدار" over cells like `10k` or `100nF` is the value column; the header words `نام`, `نام کالا`, `کالا`, `name`, `part name`, `item name`, `component` name the part column.
- **Worker process (hostile files, L9)**: a crafted spreadsheet can make calamine try to allocate gigabytes, and a Rust memory failure ends the whole process; a guard that predicts the allocation from the XML was bypassed seven ways by the verifier (rows without `r`, namespace prefixes, sheets outside `xl/worksheets/`, many sheets under the limit, empty repeated ods rows before a data row, a `>` inside an attribute). So each import now runs in a worker process (`partscan/bom/spreadsheet/worker.py`, `ProcessPoolExecutor`, 3 workers, `RLIMIT_AS` 1 GiB where the OS has it). If a worker dies the API answers `import_too_many_rows` and starts a fresh pool; the next request works. The XML guard stays as a cheap first line. Set `PARTSCAN_IMPORT_ISOLATION=0` to run imports in threads (only the tests that patch the parser do this).

