# Matching rubric: when are two offers "the same product"?

Written **before** labeling or measuring anything, so the Torob comparison uses rules chosen in
advance, not rules picked to make Torob look bad.

## Identity

Every offer maps to exactly one **canonical part**. A canonical part is what an engineer would accept
as interchangeable on a BOM line without re-checking the design.

| Form | Identity key | Example |
|---|---|---|
| `chip` (IC, transistor, diode, regulator…) | normalized **base part number** + **package** | `ATMEGA328P · DIP-28`, `7805 · TO-220`, `NE555 · DIP-8` |
| `module` (breakout / small PCB with one main function) | main chip or model + module type | `LM2596 buck module (adj)`, `HC-SR04 module` |
| `board` (dev board) | board model + revision | `Arduino Uno R3`, `ESP32 DevKit 30-pin` |
| `passive` (R, C, L, LED, crystal) | type + value + rating + package | `resistor 10k 1/4W THT`, `capacitor ceramic 100nF` |
| `accessory` (shield, case, tester, cable, kit) | own model | `Uno proto shield` (never merged with the Uno) |

### What splits (different canonical parts)

1. **Form** always splits. A chip, a module built on it, and a board carrying it are three parts:
   `LM2596S` (chip) ≠ `LM2596 buck module`; `ATMEGA328P` ≠ `Arduino Uno`.
2. **Package** splits: `ATMEGA328P-PU` (DIP-28) ≠ `ATMEGA328P-AU` (TQFP-32).
3. **Different silicon** splits, even when names are close: `ATMEGA328P` ≠ `ATMEGA328` ≠ `ATMEGA328PB`;
   `NE555` ≠ `NE556`; `IRF540N` ≠ `IRF540` ≠ `IRF3205`; `LM2596` ≠ `LM2596HV` (different voltage rating).
4. **Board variants that change wiring or pinout** split: ESP32 30-pin ≠ 38-pin; Arduino Uno R3 ≠ Uno R4.

### What does NOT split (attributes of one part)

- **Manufacturer prefix/suffix that only names the maker or ordering code**: `L7805CV` = `LM7805` = `7805`
  (TO-220); `NE555P` = `NE555N` = `NE555` (DIP-8); `SN74HC595N` = `74HC595N`.
- **USB chip on a dev board** (CH340 vs CP2102 vs 16U2), **connector** (micro-USB vs Type-C): attribute,
  shown as a filter, because the board is a drop-in replacement for the same sketch.
- **Pack size**: a 10-pack and a single piece are the same part; prices are compared per piece.
- **Authenticity** (original / copy / refurbished / unknown): an attribute of the **offer**, not the
  part. Copies are a real market and buyers want to compare them. But it drives two rules:
  - a headline "from" price is **never** computed across mixed authenticity: originals and copies get
    separate "from" prices;
  - the BOM optimizer has an "original only" switch.

## Errors we measure (same definitions for Torob and for us)

- **Wrong merge**: one product group contains offers for two or more different canonical parts.
  Counted per offer: an offer is wrongly merged if its canonical part differs from the group's majority part.
- **Split**: one canonical part appears as two or more separate product groups in the same search results.
- **Misleading headline price** (reported separately, not as a merge error): the group's "from" price
  comes from a pack priced per piece wrongly, a placeholder/implausible price, or a copy while the
  group is presented as one product with originals.

## Evaluation data

- **Torob**: only the pages saved during research (9 component queries: search results plus the full
  offer list of the top group per query). No new Torob requests (it serves a bot captcha).
  Reported with its real size ("N groups, M offers"), not as a broad statistic.
- **Apples to apples**: our matcher is also run on Torob's own offer titles, so the comparison is not
  "Torob's 373 shops vs our 7".
- **Our data**: a stratified sample of our offers, weighted toward hard cases (boards, modules, copies,
  packs, passives).
- Labels are fixed before the matcher is tuned; a held-out part is never used for tuning; the user
  spot-checks labels.
