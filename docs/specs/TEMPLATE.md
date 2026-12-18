# Technical Specification: [Feature or System Name]

- **Document ID**: SPEC-[YYYYMMDD]-[SLUG]
- **Date**: YYYY-MM-DD
- **Author**: [Author name or agent]
- **Status**: Draft | Approved | Implemented | Superseded
- **Target Branch**: `feat/[slug]`
- **Intent Reference**: `docs/intent/YYYY-MM-DD-[slug].md`

---

## 1. Summary and Scope

- **Summary**: [Concise description of the technical design and the change.]
- **Goals**: [Explicit technical objectives.]
- **Non-goals**: [Explicit exclusions.]

---

## 2. Design and Data Flow

```text
[crawl / offline jobs]  ->  data/parts.db (SQLite snapshot)
                                  |  read-only
                                  v
                      FastAPI (partscan/api/app.py)
                                  |  /api/*
                                  v
                       Next.js web (web/)  ->  browser
```

- **Data flow narrative**: [Step-by-step trace of the data or user action through the pieces this change touches.]
- **Plane isolation (L6)**: [Which jobs write the database; confirmation that the API stays read-only.]

---

## 3. Contracts

### 3.1 Storage and data
- **Tables, indexes, columns changed**: [none | list; produced by which offline job]
- **Snapshot compatibility**: [Does the web or API need a rebuilt `data/parts.db`?]

### 3.2 API
- **Endpoints**: [method, path, request model, response model]
- **Bounds (L7, L8)**: [caps on text length, `limit`, `offset`, line counts; expected response time]
- **Error `code`s (L1)**: [code, status, Persian catalog key]

### 3.3 Web
- **Routes and components**: [pages in scope, components reused or added]
- **Tokens and design foundation**: [tokens used; any change is a stop-for-approval item]
- **URL parameters (L3)**: [keys added or changed in `web/src/lib/search-url.ts`]
- **Formatting (L4)**: [helpers from `web/src/lib/format.ts` used]

---

## 4. Invariant and Governance Impact

### 4.1 Product invariants (L1–L12)
- **L1 (Validation and error codes)**: [...]
- **L2 (Evidence integrity and honest data)**: [...]
- **L3 (URL state)**: [...]
- **L4 (Iran-primary UX)**: [...]
- **L5 (Read-only toward shops)**: [...]
- **L6 (Plane isolation)**: [...]
- **L7 (Offline and bounded work)**: [...]
- **L8 (Query discipline)**: [...]
- **L9 (Security and input safety)**: [...]
- **L10 (Accessibility and feedback)**: [...]
- **L11 (Observability)**: [...]
- **L12 (Deterministic verification)**: [see section 6]

### 4.2 SDLC governance (S1–S5)
- **S1 (No mutation of shops or third parties)**: [...]
- **S2 (Protected paths and credentials)**: [...]
- **S3 (Test integrity)**: [...]
- **S4 (Deploy discipline)**: [...]
- **S5 (Artifact chain)**: Intent, Spec, `plan.md`, Verifier, `REVIEW.md`.

---

## 5. Security and Data-Honesty Boundaries

- **Shops**: [Confirm no write, login, cart or form interaction with any shop.]
- **Honesty (L2)**: [Statements about price source, crawl date, assumptions, flagged prices, authenticity classes.]
- **Input safety (L9)**: [Caps, escaping, allowlists.]

---

## 6. Verification and Test Matrix

| Level | Scope | Command or check | Acceptance criterion |
|---|---|---|---|
| Python | Parsers, matching, search, BOM, API bounds and codes | `.venv/Scripts/python -m pytest` | All pass; new behavior has a test |
| Lint | Web code | `npm run lint` (in `web/`) | Exit 0, no new warnings |
| Types | Web code | `npx tsc --noEmit` (in `web/`) | Exit 0 |
| Build | Web app | `npm run build` (in `web/`) | Exit 0 |
| Browser | Changed routes at 390x844 and 1280x800 | Playwright or browser MCP; screenshots in `artifacts/qa/` | Layout, RTL, digits, states, phone density as specified |
| Independent | Verifier agent | `.claude/agents/verifier.md` | PASS with recorded evidence |
