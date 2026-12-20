# Technical Specification: Rules for the still-mixed part pages found by the 2026-12-20 hand check

- **Document ID**: SPEC-20261220-FLAGGED-MIXED-GROUPS
- **Date**: 2026-12-20
- **Author**: Claude (side session)
- **Status**: Approved (implementation in progress)
- **Target Branch**: `fix/flagged-mixed-groups`
- **Intent Reference**: `docs/intent/2026-12-20-flagged-mixed-groups.md`

---

## 1. Summary and Scope

- **Summary**: re-derive the list of pages that are probably still wrong merges with a read-only script, read each ranked page, record a verdict, and add a grouping rule for every family whose titles state the distinguishing fact in every offer. Families where a rule would have to guess stay as they are and are listed in the report.
- **Goals**: fewer wrong merges on the pages the hand check read; no metric of the labelled evaluation gets worse; no new false split.
- **Non-goals**: no redeploy, no committed snapshot, no change to `data/eval`, authenticity or price flags, no split on a fact that only some titles state in a word with other meanings (see the report's "left alone" list).

---

## 2. Design and Data Flow

```text
data/parts.db (read only, copy)  ->  scripts/flagged_groups.py rank  ->  worklist.tsv
worklist.tsv  ->  dump  ->  hand read (model readers)  ->  verdicts-NN.tsv, verdicts.tsv
verdicts.tsv  ->  rules in partscan/matching/canon.py (tests first)  ->  offline rebuild of a COPY  ->  evaluate + keymove
```

- **Plane isolation (L6)**: only `partscan.matching.build` and `partscan.search.index` write a database, and only a copy under the scratch directory. The API is untouched.

---

## 3. Contracts

### 3.1 Storage and data
- No table or column changes. Part keys change for the offers the new rules move. A rebuilt snapshot is needed before the change is visible; building and deploying it is the owner's decision.

### 3.2 API / 3.3 Web
- None.

### 3.4 Rules (all in `partscan/matching/canon.py`)

Each rule appends a spec to the key of one named series or to the capacitor kind. An offer whose title states nothing keeps the bare key (nothing is guessed). An offer that states a value other than the common default is split off when the default is the usual silent case (servo rotation other than 180 and 360 degrees).

| # | Family | Where | Distinguishing fact |
|---|---|---|---|
| 1 | GT2 timing pulleys (`GT2-nn`) | `_SERIES_SPECS` | shaft bore in mm (`شفت N`), smooth idler (`هرز گرد`, `فاقد دندانه`) |
| 2 | `RS-365` motors | `_SERIES_SPECS` | shaft length in mm, coupling |
| 3 | `KCD` rocker switches | `_SERIES_SPECS` | round diameter (`قطر N`), size `W*H`, current in A |
| 4 | `RS16`, `RS26` selector switches | `_SERIES_SPECS` | positions (digits or Persian number words) and poles |
| 5 | `TRF` PTC fuses, `61TS` glass fuses | `_SERIES_SPECS` | current in A, and the voltage of a `61TS` |
| 6 | `KSD` thermoswitches beyond `KSD-301` | `_SERIES_SPECS` | trip temperature and NC/NO (existing `_temperature_spec`) |
| 7 | Servos `SG90`, `MG9xx` | `_servo_spec` | rotation of 90, 120 or 270 degrees (180 stays plain) |
| 8 | Solder wire | `_spec_signature` | wire diameter in mm, only on titles with a solder-wire word |
| 9 | Capacitors | `_CAP_KINDS`, `passive_identity` | solid or polymer kind; can size `DxH` of an SMD electrolytic |
| 10 | Connectors | `_WORD_CLASSES`, `_spec_signature` | complete male-and-female set against a single gender |

---

## 4. Invariant and Governance Impact

### 4.1 Product invariants (L1–L12)
- **L1, L3, L4, L8, L9, L10, L11**: not touched.
- **L2**: only page membership changes; no price is created or altered; flagged, original, copy and unknown handling is unchanged.
- **L5**: no shop contact.
- **L6 / L7**: offline build only.
- **L12**: see section 6.

### 4.2 SDLC governance (S1–S5)
- **S1**: no shop or third-party write. **S2**: no credential file read; `data/parts.db` sha256 unchanged. **S3**: no test removed or loosened. **S4**: no deploy. **S5**: this chain.

---

## 5. Risks and Mitigations

- **False splits** were the main regression of earlier rounds. Each rule is limited to a named series or to a spec word that only that product class uses, has a guard test (a silent title stays on the bare page; a range or a second meaning does not split), and the moved offers are read by hand after a rebuild.
- **Silent offers** keep the bare key, so a page can still hold a silent offer next to a stated one. This is a known limit, not a guess.

---

## 6. Verification Plan

1. New tests in `tests/test_flagged_groups_fixes.py` fail before the rules and pass after; the whole suite passes.
2. Rebuild a copy; `partscan.matching.evaluate` shows no metric worse than `data/eval/report.json`.
3. `scripts/grouping_keymove.py` old against new; a hand-read sample of moved offers; wrong splits counted.
4. Independent `verifier` run; verdict recorded in `plan.md`.
