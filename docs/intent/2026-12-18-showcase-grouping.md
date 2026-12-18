# Intent: Fix the grouping a reviewer sees first (ESP32 and 1N4007 searches)

- **Date**: 2026-12-18
- **Author**: Claude (desktop session)
- **Branch**: `fix/esp32-1n4007-grouping`
- **Status**: Implemented, awaiting verifier and owner review
- **Authorized-By**: the Product Owner (the user)
- **Authorization Evidence**: chat of 2026-12-18: "Yes, fix grouping", answering the readiness review that found these two searches still showing Torob's own mistakes.

## 1. Intent

- **Capability**: searching `ESP32` and `1N4007` returns groups a technician can trust. The application pitch is "Torob groups components badly"; these are the first searches a reviewer tries.
- **Users**: repair technician; Torob reviewer judging the demo.
- **Current problem** (owner's snapshot, 51,115 offers): the first `ESP32` result is a 52-offer "pin count unknown" bucket that also holds ESP32-C6/H2/C5/C2 boards, TTGO, LILYGO and M5Stack boards, relay and 3D-printer controllers, a case, a remote and a system-in-package chip. `1N4007` is spread over four groups (27 with no package, 17 SMD, 8 "DIP", 1) although the through-hole diode is one part.
- **Expected outcome**: rules in `docs/MATCHING.md` ("Showcase grouping"); evaluation not worse.

## 2. Applicable Laws

- [x] **L2**: no price or authenticity change; offers are only regrouped.
- [x] **L5 / S1**: no shop contact; titles and fixtures only.
- [x] **L6 / L7**: rules run in the offline build.
- [x] **L12 / S3**: fixture tests added, none removed or loosened; gold labels in `data/eval` untouched; independent verifier.
- [x] **S5**: this record and the `plan.md` entry.

## 3. Reused Mechanisms

`_BOARD_MODELS` and `board_identity` (a model of `""` keeps a title apart), `identify`'s chip branch, `_SMD_FAMILY`. Same pattern as the Mega 2560 rules.

## 4. REUSE vs EXTEND

- **EXTEND** (small): `_AXIAL_DIODE` / `_SMD_DIODE` in `partscan/matching/canon.py`; the package token `THT` for axial diodes (already used for passives). No new dependency, no UI, schema or API change.

## 5. Blast Radius

Part keys change for the matching titles: `chip:1N4007:` and `chip:1N4007:DIP` become `chip:1N4007:THT`; new ESP32 variant keys appear. Saved links to the old keys stop resolving after the next offline build.
