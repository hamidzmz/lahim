---
description: User-visible errors via stable API code plus a Persian catalog; never raw English or exceptions (L1)
paths:
  - "web/**"
  - "partscan/api/**"
  - "tests/**"
---

# User-Visible Errors — Every Lahim Feature (L1)

This rule covers search, the part page, the BOM tool, "my list", shops, the image proxy, and any future page. The interface language is Persian (fa-IR). If a person should see an error, it is in Persian. **Never English in fa-IR, never a raw exception, never a raw status code.**

```text
API  ->  stable, language-neutral `code`  (+ optional `field` for input errors)
UI   ->  one Persian message catalog keyed by `code`
```

The English `message` or `detail` an API may also return is for logs and pytest. It is never rendered.

## API contract

Every error response from the API has this shape:

```json
{ "code": "bom_too_many_lines", "field": "text", "message": "at most 300 BOM lines" }
```

- `code`: lowercase snake_case, stable, never reworded once shipped. It names the problem, not the HTTP status.
- `field`: optional; the request field at fault.
- `message`: optional English text for developers.

Proposed code catalog for the errors the API raises today (none of these codes is implemented yet; see the known gap below):

| Situation | Status | `code` |
|---|---|---|
| BOM text contains no parseable lines | 400 | `bom_empty` |
| BOM has more than 300 lines | 400 | `bom_too_many_lines` |
| Unknown part key | 404 | `part_not_found` |
| Image host not allowlisted | 400 | `image_host_not_allowed` |
| Image not an image, SVG, or over 3 MB | 415 | `image_unsupported` |
| Shop image fetch failed or timed out | 502 | `image_unavailable` |
| Evaluation report missing | 404 | `evidence_not_found` |
| Request body or query failed validation (Pydantic) | 422 | `invalid_request` (with `field`) |

### Known gap (open EXTEND)

Today the API raises `HTTPException(status, "english text")` with no `code`, and `web/src/lib/api.ts` throws `ApiError(res.status)`, so the UI can only branch on the status number. New or changed endpoints must follow the contract above. Migrating the existing endpoints is tracked as its own change: add a small helper in `partscan/api/` that raises errors with a `code`, add tests asserting the `code` for each case, then add the catalog and read `code` in `api.ts`. Until that lands, never display `ApiError.message` or the response `detail` text.

## UI rules

- Keep one catalog: the Persian message for each `code` lives in a single module (a new `web/src/lib/errors.ts`, next to `labels.ts`). Do not scatter strings across components, and do not grow English-to-Persian string maps.
- Unknown or unmapped `code`: show the generic Persian message ("خطایی رخ داد. دوباره تلاش کنید.") and `console.warn` the raw code for developers.
- Network failure or a 5xx with no `code`: show the generic "service unavailable" Persian message (as `web/src/app/error.tsx` does) with a retry action.
- Presentation:
  - **Prevent** when the precondition is obvious (disable the submit button for an empty BOM).
  - Show the message **inline**, next to the control or in the page, so it persists. Do not rely on a transient toast alone.
  - Error text uses the flagged/red token plus words; never color alone.
  - Move focus to the first invalid field after a failed submit.
- Error pages (`error.tsx`, `not-found.tsx`) say what happened in plain Persian and offer a way forward (retry, back to search).

## Testing

- An API test per `code`: the status, the `code`, and that no stack trace or database text appears in the body.
- A UI check (browser acceptance) that triggers at least one error path and confirms the Persian message and no Latin error text.
