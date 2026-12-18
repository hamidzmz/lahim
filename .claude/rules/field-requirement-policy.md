---
description: Form field requiredness, visible labels, red asterisk, validation and error display (L1, L10)
paths:
  - "web/**"
  - "partscan/api/**"
---

# Field Requirement Policy — Every Lahim Form

Applies to every user-editable control: the BOM text area and policy choice, the "my list" quantities, price and quantity inputs in the quantity calculator (`web/src/components/quantity-calculator.tsx`, `price-field.tsx`), filters and the sort control, and any future form.

## Requiredness is metadata, not a per-screen guess

| State | UI |
|---|---|
| Optional | Visible label only |
| User input required | Visible label plus a red `*` |
| Read-only or system-computed | No `*`, even if the data model needs a value |

The backend is authoritative (L1). The frontend mirrors the same requiredness for convenience. A field has one requiredness; do not mark it required in one component and optional in another.

## Visual and accessibility rules (mandatory)

- Convention: **unmarked means optional; `*` means required.** Do not add "(اختیاری)" to optional fields.
- Every control has a **visible label above it**. A placeholder is an example or hint only, never the label.
- The asterisk is drawn by a shared label component, not typed by hand into copy. Style: the flagged/red token, `aria-hidden="true"`, plus a visually hidden word "الزامی" in the label. Set `aria-required="true"` on the control, and keep native `required` where it is semantically required.
- Forms use `noValidate` so the browser's native validation bubble (in the operating system's language) never intercepts submit. Validation messages come from the Persian catalog (`.claude/rules/persian-user-errors.md`).
- A form with more than one field shows one muted legend line explaining the red `*`.
- Touch targets are at least 44px high on phones.
- Error text appears under the control, with a red border and words (not color alone). After a failed submit, focus moves to the first invalid control.
- Separate **required** from **format**: an optional field that is empty is valid; a non-empty field with the wrong format is invalid.

## Search fields (the one narrow exemption)

The persistent search field in the header and on the home page is a single-purpose search control. It may use an accessible name (`aria-label`) and an example placeholder instead of a visible label, because its purpose is unambiguous and a label would cost scarce phone height. Every other field has a visible label. Do not extend this exemption to filters, BOM, quantity or price inputs.

## Known gap

There is no shared `FieldLabel`/`FormField` component in `web/src/components/` yet. Introducing one (EXTEND, with a test in the browser acceptance run) is the first step before adding another form; until it exists, follow the visible `<label htmlFor>` pattern of the BOM text area in `web/src/components/bom-tool.tsx` and add the red `*` as specified above rather than inventing a new pattern. The BOM text area is required (an empty BOM is rejected), so it must carry the red `*`; this is part of the redesign's acceptance checks.
