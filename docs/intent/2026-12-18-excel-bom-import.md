# Intent: Import a BOM from an Excel (or CSV) file

- **Date**: 2026-12-18
- **Author**: Claude (agent), for the Product Owner
- **Branch**: `feat/excel-bom-import`
- **Status**: Phase 1 implemented on the branch; verification run 2 pending
- **Authorized-By**: the Product Owner (the user)
- **Authorization Evidence**: chat of 2026-12-18: "Take recommended" on the spec's open questions, "Yes, start Phase 0", "Approve, start Phase 1".

---

## 1. Intent

- **Capability**: a workshop or technician uploads a parts-list spreadsheet (a KiCad, Altium, EasyEDA or JLCPCB export, a supplier cart export, or a hand-made Persian or English sheet) and gets the same result as pasting a list: the cheapest complete order across the seven shops. The platform finds the right sheet, header row and columns by itself, shows what it understood, lets the person correct it, and never silently changes a quantity or a part number. This serves the product's fourth job: turning a parts list into the cheapest order.
- **Users**: a workshop buying a BOM in quantity (primary for this feature), a student or hobbyist with a project export, a technician with a hand-made sheet.
- **Current problem or motivation**: on 2026-12-18 the owner asked that the BOM tool also accept imported Excel files, "for every kind of excel and scenario as accurate as possible". Today only pasted text and CSV with a simple header are accepted (`partscan/bom/parse.py`), at most 100 lines and 20,000 characters (`partscan/api/app.py`). Real BOMs are spreadsheets with title rows, merged cells, several sheets, designator lists, do-not-populate rows, Persian digits and many header spellings.
- **Expected outcome**: upload `.xlsx` (and the other formats in the spec), see a preview with the detected sheet, header row, column roles and the normalized lines, correct anything wrong in one click, and build the order. A fixture corpus and a "no silent wrong line" rule make accuracy measurable.

---

## 2. Applicable Laws (L1–L12, S1–S5)

- [x] **L1 (Validation and error codes)**: the new endpoint returns stable `code`s with a Persian catalog; this also introduces the shared error helper that the known L1 gap needs, applied first to the BOM endpoints.
- [x] **L2 (Evidence integrity and honest data)**: price, URL and total columns in the user's file are never used as prices (all prices come from the crawl); no invented quantity or part number; every skipped, merged or inferred row is reported as a plain fact; the shipping and crawl-date gaps of the BOM plan are listed as follow-ups, not hidden.
- [x] **L3 (URL state)**: not applicable to the file itself (a file cannot live in a URL); the tab choice may use `?mode=upload`.
- [x] **L4 (Iran-primary UX)**: Persian and Arabic-Indic digits, Arabic yeh and kaf, zero-width characters, Persian headers, right-to-left sheets, windows-1256 CSV; all UI in Persian with the platform dropdown.
- [x] **L6 (Plane isolation)**: files are processed in memory and discarded; nothing is written to disk or to `data/parts.db`.
- [x] **L7 (Offline and bounded work)**: file size, uncompressed size, rows, columns and parse time are capped; an upload is one bounded request with no progress bar.
- [x] **L8 (Query discipline)**: the line cap and the optimizer's cost are measured before any cap is raised.
- [x] **L9 (Security and input safety)**: untrusted binary input; zip-bomb and XML-entity defenses, no macro execution, no external link following, magic-byte sniffing, encrypted file rejection, cell-length caps, inert handling of formula-like text.
- [x] **L10 (Accessibility and feedback)**: keyboard-operable dropzone, visible labels, status announced to screen readers, 44px targets, phone layout for the mapping step.
- [x] **L12 (Deterministic verification)**: fixture corpus, property tests, security tests, audit-script checks, independent verifier.
- [x] **S3, S5**: tests are added, never loosened; the chain intent, spec, plan, verifier, review.
- Not touched: L5, L11, S1, S2, S4 (no shop contact, no secrets, no deploy change).

---

## 3. Reused Mechanisms

- **Python**: `parse_bom` and `BomLine` (`partscan/bom/parse.py`) for free-text and CSV lines, `clean_text` (`partscan/normalize.py`) for Persian normalization, `BomOptimizer` (`partscan/bom/optimize.py`) unchanged, `POST /api/bom` (`partscan/api/app.py`), `tests/test_bom.py`.
- **Web**: `BomTool`, `PlanView`, `ListTool` tabs (`web/src/components/bom-tool.tsx`, `list-tool.tsx`), `AppSelect`, `FieldLabel`, `RequiredLegend`, `LatinText`, `toAsciiDigits` and `toFaDigits`, the status-badge and surface styles.
- **Verification**: `scripts/ui-ux-audit.mjs` (extended), the `verifier` agent.

---

## 4. Architecture Plan: REUSE vs EXTEND

- **REUSE (unchanged contracts)**: the optimizer and its plan response, the policy choice, the plan view, the pasted-text path.
- **EXTEND (new contracts)**:
  - `POST /api/bom/import` (multipart upload, stateless, returns a preview);
  - `POST /api/bom` accepts structured `lines` as an alternative to `text`;
  - a new package `partscan/bom/spreadsheet/` (reading, header and column detection, row cleanup, normalization);
  - a shared API error helper that returns `code` (first used by the BOM endpoints);
  - the upload UI (a third tab in the list tool, mapping and review steps);
  - a fixture corpus under `tests/fixtures/bom/`.
- **Dependencies**: `openpyxl` (xlsx and xlsm), `python-calamine` (xls and ods), `defusedxml` (hardened XML), `python-multipart` (FastAPI file uploads); all open-source, versions verified against the registry and advisories at implementation time. Alternatives are in the spec.

---

## 5. Blast Radius and Boundaries

- **Shops (S1, L5)**: none.
- **Data (L2, L6)**: no database write; uploaded files are never stored or logged beyond a size and outcome count.
- **Locked items touched**: the error contract (L1) gains a `code`; the BOM line cap may change from 100 (an open decision, needing a timing measurement); the design foundation is reused as it is.
- **Non-goals**: OCR of PDFs or photos, reading prices or supplier part numbers from the file, saving BOMs to an account (there are no accounts), exporting a plan to Excel (CSV export exists), editing the user's file, cross-reference to non-Iranian distributors.
- **Background processing (L7)**: parsing a capped file is a bounded request; anything larger is rejected with a clear message, not queued.

---

## 6. Deterministic Verification and Evidence Plan

- [ ] **Python tests**: fixture-corpus tests (at least 30 files), property tests with random noise, security tests, API tests for every `code`, regression tests for the paste path.
- [ ] **Web lint, typecheck, production build**: exit 0.
- [ ] **Browser acceptance**: upload journeys at 390x844, 768x1024 and 1440x900 with the corpus files (screenshots under `artifacts/qa/`), new checks in `scripts/ui-ux-audit.mjs`.
- [ ] **Bounds and budgets**: parse time for a 5,000-row file, memory use, optimizer time for the proposed line cap, all as measured numbers.
- [ ] **Failure taxonomy**: classify every failure as `PRODUCT_FAILURE`, `TEST_FAILURE`, `HARNESS_FAILURE`, `INFRA_FAILURE` or `TOOLING_ARTIFACT`.
