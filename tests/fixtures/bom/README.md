# BOM import fixture corpus

Test spreadsheets for the Excel and CSV BOM import (`docs/specs/2026-12-18-excel-bom-import-spec.md`).

- `files/`: the generated files, every scenario of the spec in English (`_en`) and Persian (`_fa`).
- `manifest.json`: for every file, the result the importer is expected to produce (the gold lines, skipped-row counts, warning codes, the
  header row and the column roles). Each gold line lists `evidence` tokens that must appear in its source row.
- `INDEX.md`: a readable table of the scenarios.

Regenerate or randomize:

```text
python -m tests.bomgen                       # the committed corpus (seed 20261218); must reproduce manifest.json exactly
python -m tests.bomgen --seed 7 --out /tmp/bom-7/files    # a fresh random corpus, same scenarios
python -m tests.bomgen --only H-02,Q-02      # some scenarios only
python -m tests.bomgen --large /tmp/large    # also write the over-5 MB files (not committed)
```

`tests/test_bom_fixtures.py` proves the corpus is sound (every file opens with openpyxl and calamine, every gold line points at a real row,
the hostile files really are hostile, the generator is deterministic). It does not test the importer, which is not built yet.
