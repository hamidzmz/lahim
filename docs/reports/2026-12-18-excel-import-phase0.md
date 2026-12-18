# Excel BOM import, Phase 0 report: reader choice, safety and speed

- **Date**: 2026-12-18
- **Author**: Claude (agent), for the Product Owner
- **Spec**: `docs/specs/2026-12-18-excel-bom-import-spec.md` (section 11, Phase 0)
- **Status**: Findings and recommendations for the owner's approval. No product code was written; the prototype lives in `scripts/`.
- **Evidence**: `scripts/phase0_excel_probe.py` and `scripts/phase0_xlsx_scan.py`; full output in `docs/reports/2026-12-18-excel-import-phase0-probe-output.txt`; reproduce with `uv run --with xlrd --with psutil python scripts/phase0_excel_probe.py` from the repository root. The test files are the 205-file corpus in `tests/fixtures/bom/`.

---

## 1. Questions Phase 0 had to answer

1. Which reader library (or libraries) should the product use for `.xlsx`, `.xls` and `.ods`?
2. Can the facts the spec depends on (merged cells, hidden rows and sheets, error cells, formulas, macros, external links) be read reliably?
3. Is it fast enough and light enough for the caps (5 MB, 5,000 rows, 60 columns, 5 s)?
4. Do hostile files do harm, and how do the readers fail, so errors can be mapped to stable codes?
5. Which dependency versions are safe?

## 2. Results

### 2.1 What each reader can see (measured on the corpus)

| Fact the spec needs | openpyxl (xlsx/xlsm) | python-calamine (xlsx, xls, ods) | Own scanner on the xlsx XML (defusedxml, prototype) |
|---|---|---|---|
| Cell values, text, Persian text | yes | yes | not its job |
| Merged cells | yes | **yes**: `merged_cell_ranges`, also for `.xls` | yes |
| Sheet visibility (hidden, very hidden) | yes | **yes**: `sheets_metadata` | yes |
| Hidden rows | yes | **no** (no API) | **yes**, 4 of 4 and 3 of 3 expected |
| Error cells (`#N/A`) | yes (`data_type "e"`) | **no**: returned as an empty string | **yes**, found both |
| Formula present, with and without a cached value | yes (two loads) | **no**: a formula without a cached value is an empty string, with one a number | **yes**: 2 uncached and 2 cached found |
| Macro part, external-link part | not exposed | not exposed | **yes** |
| Password-protected file | fails as "not a zip file" | **`PasswordError`** | detected by the OLE signature |
| File decided by | the **file extension** (refuses an `.xlsx` named `.csv`) | by path it opened that file; from bytes it always works | bytes |

Hidden rows in the other two formats: `.xls` hidden rows are readable with `xlrd` (found 3 of 3) but not with calamine; `.ods` hidden rows are readable by scanning `content.xml` for `table:visibility="collapse"` (found 3 of 3, row-repeat counts still to handle). Error cells and formula state are not visible through calamine for `.xls` and `.ods`.

Typing differences (calamine returns floats for integers, `4.0`, and `date` objects; openpyxl returns `int` and `datetime`): the importer normalizes numbers itself. Across the 154 Office files in the corpus calamine opened all of them, and the only text differences against openpyxl were these typing differences and formula text.

### 2.2 Speed and memory (child process per run)

| File | openpyxl, normal | openpyxl, read-only | python-calamine |
|---|---|---|---|
| 5,000 rows x 10 columns (208 KB) | 0.89 s, +21.6 MB | 1.09 s, +0.4 MB | **0.07 s, +2.6 MB** |
| 5,000 rows x 60 columns (1 MB) | **6.5 s, +122.9 MB** | **7.1 s**, +0.6 MB | **0.38 s, +1.6 MB** |

At the spec's worst case openpyxl alone would miss the 5 s deadline and, in normal mode, use 123 MB per request. Calamine is 15 to 20 times faster. The prototype scanner on the same worst-case file takes 2.4 s (pure-Python streaming over 300,000 cells), so calamine plus scanner is about 2.8 s, inside the deadline; a regex pre-pass over the already-guarded XML for hidden rows, error cells and formulas should cut that to well under 0.5 s and is an optimization for Phase 1.

### 2.3 Hostile and broken files

| File | openpyxl | calamine | Product guard (prototype) |
|---|---|---|---|
| F-05 truncated, F-05b garbage, F-11 PDF named xlsx, F-03 empty | `BadZipFile` | `ZipError` | `import_corrupt` (and magic-byte sniffing gives `import_unsupported_type` or `import_empty_file`) |
| F-06 encrypted | `BadZipFile` (not helpful) | `PasswordError` | OLE signature then `import_encrypted` |
| F-07 zip bomb (62.9 MB inside 66 KB) | read normally, +0.9 MB | read normally, +1.8 MB | **rejected before parsing** (`import_unsafe`: total 62.9 MB over the 50 MB cap) |
| F-08 external entity, F-08b nested entities | `ValueError` (only because `defusedxml` happens to be installed) | `XmlError` | **rejected before parsing**: any `<!DOCTYPE` or `<!ENTITY` in an XML part gives `import_unsafe` |
| F-09 macro, F-10 external link | read normally, no signal | read normally, no signal | detected from the ZIP part names; warnings `macro_ignored`, `external_links_ignored` |

Conclusions: both libraries fail safely, none followed the external entity or expanded the nested ones, and the zip bomb costs almost nothing to a streaming parser, but the library errors are generic and some hostile files are read as if they were fine. The product therefore needs its own guard (size, entry count, ratio, DOCTYPE/ENTITY scan, magic bytes) in front of the reader, as the spec says; the prototype guard classified the five rejection cases it was tested on (F-05, F-05b, F-07, F-08, F-08b) correctly in both languages, and its scanner agreed with the labels on 27 of 27 checks. Magic-byte sniffing for the encrypted, PDF and empty files (the codes in the last column for F-03, F-06 and F-11) is planned but was not prototyped.

### 2.4 Dependencies and advisories

- **python-calamine 0.11.0** (installed): compiled Rust wheels. The API image is `python:3.12-slim-bookworm` (glibc), for which prebuilt wheels are the norm; confirm the wheel resolves in the image build.
- **openpyxl 3.1.5**: not needed in the product after this phase (see recommendation). Kept as a test and fixture dev dependency. Searches found only an old external-entity issue (before 2.4.1); `defusedxml` is recommended by security guidance for files you did not create.
- **defusedxml 0.7.1**: present today only because Scrapy and odfpy pull it in. The API image installs from `requirements-api.txt`, which has no Scrapy, so it must be declared explicitly there.
- **python-multipart**: needed for file uploads in FastAPI. Searches show several denial-of-service advisories in older versions (a content-type regex issue fixed in 0.0.7, a malformed-boundary issue fixed in 0.0.18 and 0.0.19, and a newer unbounded-header issue reported as fixed in 0.0.27 and later). The search results disagree in places, so the exact floor must be taken from the GitHub advisories and PyPI on the day of implementation; the plan is to pin the latest release and enforce our own size limit while streaming.
- **xlrd** (for `.xls` hidden rows only) is not recommended; see below.
- No dependency version in this report was checked against the registry beyond what is installed here and the searches above.

### 2.5 Sample formats

- **Altium**: the Excel BOM is driven by a template (the user maps columns such as `Column=Description` in the Report Manager), so there is no fixed header set to copy. The alias-based detection in the spec is the right approach, and the corpus' Altium-style file stays a representative guess.
- **Digi-Key and Mouser** exports: no public description of the CSV headers was found. The corpus files E-06 and E-07 remain approximations. A real export from the owner would settle this.
- **KiCad and JLCPCB**: headers were found in public guides and are already used in the corpus.

## 3. Recommendations (these change the spec; each needs the owner's approval)

1. **One product reader: python-calamine for `.xlsx`, `.xlsm`, `.xls` and `.ods`.** It is the only candidate that is fast and light enough for the caps, reads all four formats, exposes merged ranges and sheet visibility, and reports password-protected files. **Drop openpyxl from the product plan** (spec section 3 and the dependency list); keep it as a test dependency.
2. **Own small scanner for `.xlsx` facts calamine cannot give** (hidden rows and columns, error cells, formula state, macro and external-link parts), built on `defusedxml` and preceded by the guard. Prototype result: 27 of 27 checks and 140 of 140 corpus files. Production version lives in `partscan/bom/spreadsheet/`.
3. **`.xls` and `.ods` are second-class on purpose in v1.x.** Hidden rows in `.ods` are detectable with a small `content.xml` scan (Phase 2); hidden rows in `.xls` are not detectable with the chosen reader, and error cells and formula state are invisible in both. For those formats the preview says so ("ردیف‌های پنهان در این نوع فایل تشخیص داده نمی‌شوند") and a blank or invalid quantity is flagged as `qty_missing` instead of `cell_error` or `formula_not_calculated`. Adding `xlrd` just for `.xls` hidden rows is not recommended (an extra dependency for one rare case).
4. **Never trust the extension.** Sniff the bytes first and pass bytes to calamine (`from_filelike`); openpyxl-style path loading refuses a valid workbook named `.csv`.
5. **Guard first, then read**, in this order: size, magic bytes, ZIP entry count, total uncompressed size and ratio, DOCTYPE or ENTITY in any XML part, then the reader, with every library exception mapped to a stable code (`ZipError` to `import_corrupt`, `PasswordError` to `import_encrypted`, `XmlError` to `import_unsafe`).
6. **Normalize values after reading**: integers returned as floats become integers, dates are flagged for part-number columns, Persian digits and letters are normalized by the shared function.
7. **Dependencies for Phase 1** (versions verified on the day): `python-calamine`, `defusedxml` (declared explicitly in `requirements-api.txt` and `pyproject.toml`), `python-multipart` (at or above the fixed release, with our own streaming size limit of 5 MB). Remove `openpyxl` from the product list in the intent, spec and plan.
8. **Time budget**: parse deadline stays 5 s. Worst-case measured today is about 2.8 s (calamine 0.4 s plus the unoptimized scanner 2.4 s); the Phase 1 scanner optimization targets under 1 s.

## 4. Risks and things not verified

- The wheel for `python-calamine` in the Docker image was not built here.
- Hidden-row handling for `.ods` with repeated rows is not prototyped.
- Real Excel, LibreOffice, Google Sheets and Numbers files were not available; behavior was measured on generated files read by two libraries. Owner-supplied real BOMs would close this.
- Memory was measured as process resident size in child processes; peak memory under concurrent uploads is not measured.
- Advisory information came from web searches that disagree on some version numbers; it must be rechecked at implementation time.

## 5. Decision requested

Approve recommendations 1 to 8 (or amend them) so the spec can be updated and Phase 1 can start. Nothing else is blocked.
