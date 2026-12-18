# Technical Specification: ParsPardaz-family UI redesign

- **Document ID**: SPEC-20261218-PARSPARDAZ-UI-REDESIGN
- **Date**: 2026-12-18
- **Author**: Claude Code (on behalf of the Product Owner)
- **Status**: Approved
- **Target Branch**: `feat/parspardaz-ui-redesign`
- **Intent Reference**: `docs/intent/2026-12-18-parspardaz-ui-redesign.md`

---

## 1. Summary and Scope

- **Summary**: Restyle the whole Lahim web app (`web/`) to the ParsPardaz product-family design: the family tokens, shell, status badges and detail-route navigation, with Yekan Bakh as the only typeface. The domain presentation (part numbers, separate original, copy and unknown prices, flagged prices, crawl date) is kept and re-expressed in the family style. The locked contract is `.claude/rules/design-system.md`.
- **Goals**:
  - One consistent shell and token set across all pages.
  - Four full result rows per phone viewport at 390x844, one-row phone header, 44px touch targets.
  - A BackLink on every detail route.
  - Loading, empty and error states on every data page.
  - Evidence from tests, a build and screenshots, plus an independent verifier PASS.
- **Non-goals**: any change to the API, the database, crawling, matching, search ranking or the BOM optimizer; new endpoints or product features; an English interface; new dependencies other than `@base-ui/react`, `clsx` and `tailwind-merge` (added on the owner's request for the platform dropdown, see the intent record); changing the error-code contract (recorded as a known gap).

### Pages in scope

| Area | Routes and files |
|---|---|
| Header and shell | `web/src/components/site-header.tsx`, `site-footer.tsx`, `web/src/app/layout.tsx`, `globals.css` |
| Home | `web/src/app/page.tsx`, `search-box.tsx` |
| Search results | `web/src/app/search/page.tsx`, `search/loading.tsx`, `part-row.tsx`, `part-card.tsx`, `facet-panel.tsx`, `search-controls.tsx`, `price-field.tsx`, `price-spread.tsx` |
| Part page | `web/src/app/part/[key]/page.tsx`, `offers-table.tsx`, `quantity-calculator.tsx`, `add-to-list.tsx`, `gallery.tsx`, `part-image.tsx`, `part-number.tsx`, `back-link.tsx` |
| BOM and my list | `web/src/app/bom/page.tsx`, `web/src/app/list/page.tsx`, `bom-tool.tsx`, `list-tool.tsx`, `list-badge.tsx` |
| Shops | `web/src/app/shops/page.tsx` |
| How it works | `web/src/app/how/page.tsx` |
| Error, not found, loading | `web/src/app/error.tsx`, `not-found.tsx`, `search/loading.tsx` |

---

## 2. Design and Data Flow

The data flow is unchanged:

```text
crawl / offline jobs -> data/parts.db (read-only for the API) -> FastAPI -> /api/* -> Next.js -> browser
```

- **Data flow narrative**: the web app's server components fetch from the API through `web/src/lib/api.ts`; the browser reaches the API through the same-origin `/api/*` rewrite. No new request is added. The redesign changes markup, classes and tokens only.
- **Plane isolation (L6)**: untouched.

---

## 3. Contracts

### 3.1 Storage and data
None. No table, index or column changes. No rebuilt `data/parts.db` is needed.

### 3.2 API
No endpoint, request or response changes. The known gap (English `HTTPException` details, no error `code`) is unchanged and is out of scope.

### 3.3 Web

- **Tokens**: defined once in `web/src/app/globals.css` and listed in `.claude/rules/design-system.md`:
  - canvas `#f5f7fa`; white surfaces with `12px` radius and hairline border;
  - navy ink; secondary and caption ink meeting 7:1 / 4.5:1;
  - CRM blue `#1d4ed8` for actions, links and focus only;
  - green for original only; amber for copy; grey for unknown; red for flagged prices and errors.
- **Shell**: the family header (wordmark, search field, navigation) that fits one row at 390px; footer; a single container width.
- **Status badges**: tint background, matching line, colored text, short Persian word. Used for original, copy, unknown, flagged, in stock.
- **Typography**: Yekan Bakh only (`web/public/fonts/`), weights per `globals.css`; tabular figures through `.num`.
- **Phone contract**: four full result rows at 390x844; whole row opens the part; part number never wraps; names one line; product photo through `/api/img` on a white frame with an outline fallback.
- **Detail routes**: `BackLink` at the top of `/part/[key]`.
- **Forms**: visible label above each control; red `*` on required fields (the BOM text area); unmarked is optional; `noValidate`.
- **URL parameters (L3)**: unchanged keys (`q`, `category`, `form`, `package`, `shop`, `sort`, `page`, `in_stock`, `original_only`); filter chips restyled.
- **Formatting (L4)**: all figures through `web/src/lib/format.ts`; no local digit maps.
- **Motion**: transitions limited to short opacity or transform changes; all disabled under `prefers-reduced-motion`; no spinners on navigation.

---

## 4. Invariant and Governance Impact

### 4.1 Product invariants (L1–L12)
- **L1**: error, empty and 404 pages use Persian copy only; no raw text. The API error-code gap is unchanged.
- **L2**: original, copy and unknown remain separate fields; a flagged price carries a badge and an explanation and is never the cheapest (the data layer already guarantees this); existing crawl dates (home, part page, shops, offers table) are preserved; no confidence or score is shown; existing shipping wording on the BOM plan is preserved. Pre-existing L2 gaps that this UI-only change does not close and must not be failed for: no crawl date on the BOM plan, no stale marker or freshness threshold.
- **L3**: the redesign does not move state out of the URL; chips remain removable.
- **L4**: RTL; Persian figures and toman through the helpers; Latin part numbers isolated left-to-right; one typeface; no English words.
- **L5, L6, L7, L8, L9, L11**: untouched.
- **L10**: contrast tokens verified; 44px targets; visible labels and `*`; BackLink; loading, empty, error states; reduced motion.
- **L12**: see section 6.

### 4.2 SDLC governance (S1–S5)
- **S1, S2, S4**: not touched.
- **S3**: no test is skipped, deleted or weakened.
- **S5**: this spec, its intent record and the `plan.md` entry form the chain; the verifier and `REVIEW.md` complete it.

---

## 5. Security and Data-Honesty Boundaries

- **Shops**: no new request to any shop; images only through the allowlisted `/api/img`.
- **Honesty (L2)**: the redesign changes presentation only. Any visual treatment that makes one price class look like another (for example a green style on a copy price, or one "from" figure across classes) is a defect.
- **Input safety (L9)**: unchanged; no new inputs.

---

## 6. Verification and Test Matrix

| Level | Scope | Command or check | Acceptance criterion |
|---|---|---|---|
| Python | Unchanged backend regression guard | `.venv/Scripts/python -m pytest` | All pass (baseline 55 passed) |
| Lint | Web code | `npm run lint` in `web/` | Exit 0 |
| Types | Web code | `npx tsc --noEmit` in `web/` | Exit 0 |
| Build | Web app | `npm run build` in `web/` | Exit 0 |
| Browser | `/`, `/search` (part number, Persian text, empty), `/part/<key>`, `/bom`, `/list`, `/shops`, `/how`, 404, error boundary at 390x844 and 1280x800 | Screenshots under `artifacts/qa/`; console and network checked | Four full rows at 390x844; one-row header; BackLink on the part page; Persian digits; green only for original; flagged never cheapest; no horizontal scroll |
| Contrast | Tokens | Computed ratios recorded | Body at least 7:1; secondary at least 4.5:1 |
| Independent | Verifier agent | `.claude/agents/verifier.md` | PASS with recorded evidence |
