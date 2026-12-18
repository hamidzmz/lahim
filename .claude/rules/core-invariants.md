---
description: Permanent L1-L12 Lahim invariants, S1-S5 SDLC governance, and the mandatory reasoning order
paths:
  - "**/*"
---

# Core Invariants (L1–L12) and SDLC Governance (S1–S5) — Living Acceptance Laws

## Primary Law

> **"L1–L12 are living product invariants, not historical milestones. Every new feature, change, refactor, API endpoint, form, crawl job, parser, page or UI component must conform to every invariant it materially touches, reuse the established mechanisms that implement those laws, and provide appropriate evidence for any new risk it introduces. S1–S5 govern SDLC operations, credential isolation and release discipline."**

Passing these laws in the past does not exempt new code. A new change that violates an invariant is a product regression even if the historical tests remain green.

Each law below names the mechanism that implements it today. Where a mechanism does not exist yet, the law says so under **Known gap**. A known gap is not permission to violate the law: new work must not widen the gap, and work that touches the area should close it (as an EXTEND, with its own intent record).

## Mandatory Agent Reasoning Order

For any task, reason strictly in this order:

1. **Intent**: What capability is delivered, for which user?
2. **Applicable laws**: Which of L1–L12 and S1–S5 are touched?
3. **Reused mechanisms**: Find existing helpers, components, endpoints, parsers and tests with graft or graphify before reading files.
4. **Reuse vs extend**: Classify each change as REUSE (default) or EXTEND (justified in writing).
5. **Stop for approval**: Stop before changing a locked law, the design foundation, the data-honesty rules, or anything that would make Lahim act on a shop or on behalf of a user.
6. **Evidence for new risks**: Add targeted tests and verification artifacts for each new failure mode.

## L1–L12

### L1 — Authoritative backend validation and stable error codes
- The API validates all input (FastAPI/Pydantic models, `Query(...)` bounds, explicit checks) and returns failures with a stable, language-neutral `code` (for example `bom_empty`, `bom_too_many_lines`, `part_not_found`, `image_unavailable`).
- The UI maps each `code` to a Persian message in a single catalog. The UI never prints an English API message, a status text, a stack trace or a raw exception in fa-IR.
- The frontend may mirror validation for convenience, but the backend result is authoritative.
- Details and examples: `.claude/rules/persian-user-errors.md`.
- **Known gap**: today the API raises `HTTPException` with English `detail` strings ("no BOM lines found", "at most 100 BOM lines", "part not found", "image unavailable") and no `code`; `web/src/lib/api.ts` throws `ApiError(status)` and maps by status only. New or changed endpoints must return a `code`; migrating the existing ones is an open EXTEND.

### L2 — Evidence integrity and honest data
- Every price shown comes from the crawl snapshot. Show the crawl date and mark stale data.
- Shipping and VAT figures that are assumed (for example the default shipping per shop) are labeled as assumptions wherever a total is shown.
- Never fabricate, interpolate, round up or otherwise invent a price, stock status or authenticity claim.
- A price flagged as suspicious (placeholder prices, per-pack/per-piece mix-ups) is never presented as the cheapest.
- Original, copy and unknown prices are separate values. They are never blended into one "from" price.
- Matching confidence (`PartSummary.confidence`, `score`) is internal. The UI states plain facts and does not render scores, confidence words or hedging disclaimers.
- Full text: `.claude/rules/data-honesty-and-shop-boundaries.md`.
- **Already holding in code**: `from_original`, `from_copy`, `from_unknown` and `from_any` exclude flagged and out-of-stock offers (`partscan/search/index.py`), and the BOM optimizer skips flagged offers (`partscan/bom/optimize.py`). Do not regress either.
- **Known gaps**: the crawl date is shown on the home page, the part page (`formatDate`), the shops page and per offer (`formatAgo(fetched_at)`), but not on the BOM plan; there is no stale marker and no freshness threshold anywhere in the code; the shipping assumption in the BOM plan (`DEFAULT_SHIPPING` in `partscan/bom/optimize.py`) should be checked for an on-screen label. Closing these is an EXTEND with its own intent record.

### L3 — List, search and filter state in the URL
- Search text, filters, sort and page live in URL parameters (`web/src/lib/search-url.ts`: `STATE_KEYS`, `searchHref`, `pickState`). Any filter change returns to page 1.
- Active filters are shown as removable chips. A list page restores fully from its URL.
- Every list endpoint has a query budget: a capped `limit`, a capped `offset`, and no unbounded scan.

### L4 — Iran-primary UX
- fa-IR and right-to-left are release-blocking.
- Persian digits, toman amounts and dates come only from `web/src/lib/format.ts` (`toFaDigits`, `formatNumber`, `formatToman`, `formatTomanShort`, `formatAgo`, `formatDate`). Do not write a local digit map.
- Latin part numbers (`IRF3205`, `LM2596`) are isolated left-to-right inside RTL text.
- Yekan Bakh is the only typeface.
- No English strings, raw codes or enum keys reach the interface. Labels come from `web/src/lib/labels.ts` or an equivalent Persian catalog.
- Details: `.claude/rules/iran-display-digits.md`.

### L5 — Read-only toward shops
- The crawler only issues polite GET requests: `ROBOTSTXT_OBEY`, a download delay with jitter, AutoThrottle, and low per-domain concurrency (`partscan/settings.py`, overridden per spider in `partscan/spiders/base.py`).
- It never logs in, adds to a cart, checks out, submits a form, or changes anything on a shop. Lahim's only other server-side contact with shops is the allowlisted image fetch.
- Full text: `.claude/rules/data-honesty-and-shop-boundaries.md`.

### L6 — Plane isolation
- Offline writers build `data/parts.db`: the crawl pipeline (`partscan/pipelines.py`), the matching build (`partscan/matching/build.py`) and the index build (`partscan/search/index.py`).
- The API opens the database read-only (`partscan/search/engine.py` uses `mode=ro`; `docker-compose.yml` mounts it `:ro`). No request path writes to it. User state (such as "my list") lives in the browser, not in the database.

### L7 — Background and offline processing
- Crawls, matching builds, index builds and evaluations are offline jobs. A request never starts one and never waits for one.
- Every API request is bounded in time and size. `POST /api/bom` has input caps (20,000 characters, 100 lines).
- Details: `.claude/rules/background-processing-law.md`.

### L8 — Query discipline
- Use indexed lookups and the FTS index. Cap `limit` (100) and `offset` (5000). Bound every `LIMIT` inside the engine.
- No per-row queries in a loop on a request path, no table scans over `offers`, no unbounded result sets.
- A new query on a request path comes with a plan or timing note in its spec.

### L9 — Security and input safety
- `/api/img` accepts only allowlisted shop hosts over http(s), caps the body at 3 MB, rejects non-image types and SVG, times out after 15 seconds, and caches to disk. Any change must keep it from becoming an open proxy and must not allow a redirect to a host outside the allowlist.
- Search text, BOM text and URL parameters are treated as hostile: length-capped, parsed defensively, never interpolated into SQL (use bound parameters) or rendered as HTML.
- Any CSV or spreadsheet export prefixes cells that begin with `=`, `+`, `-` or `@` so spreadsheet software cannot execute them.
- No secrets in the repository. `.env` is git-ignored; only `.env.example` is tracked.
- The web app sends security headers (CSP, `X-Content-Type-Options`, `Referrer-Policy`, frame protections) and the API restricts CORS to `PARTSCAN_CORS`.
- **Known gap**: security headers are not yet configured in `web/next.config.ts`.

### L10 — Accessibility and feedback
- Body text contrast at least 7:1 on its background; secondary text at least 4.5:1. Color is never the only carrier of meaning (original/copy/flagged also have text).
- Touch targets at least 44px on phones.
- Every form field has a visible label; required fields carry a red `*` (`.claude/rules/field-requirement-policy.md`).
- Every detail route has a BackLink (`web/src/components/back-link.tsx`).
- Every data view has loading, empty and error states (`web/src/app/search/loading.tsx`, `error.tsx`, `not-found.tsx`).
- Respect `prefers-reduced-motion`. No spinners on navigation.

### L11 — Observability
- `GET /api/health` is the liveness check used by Docker Compose.
- Crawl freshness is surfaced: operators can see when `data/parts.db` was last built, and users see the crawl date next to prices.
- Server logs are structured (one event per line, with request path, status and duration for the API).
- **Known gap**: `/api/health` returns only `{"ok": true}`; it does not report the snapshot date or row counts, and the API has no structured request log yet.

### L12 — Deterministic verification
- No agent declares PASS by prose. Success is defined by evidence: pytest output with command and counts, `npx tsc --noEmit`, `npm run lint`, `npm run build`, and browser screenshots at 390x844 and desktop.
- Failures are classified as `PRODUCT_FAILURE`, `TEST_FAILURE`, `HARNESS_FAILURE`, `INFRA_FAILURE` or `TOOLING_ARTIFACT`.
- Details: `.claude/rules/agent-independent-verification.md`.

## S1–S5 Summary

- **S1 (No mutation of shops or third-party systems)**: Observe only. No scripted logins, carts, checkouts, form posts or write requests against the seven shop domains or any other third-party system.
- **S2 (Protected paths and credential isolation)**: Never read, edit, search or commit `.env*` (except `.env.example`), `*.pem`, `*.key`, `id_rsa*`, `id_ed25519*`, cookie jars, or credential files. Never commit to `main` or `master`, never force-push them, never touch `.git` internals by hand.
- **S3 (Test integrity)**: No `--no-verify`, no deleting or disabling tests, no `--deselect` or `-k` filters used to hide a failure, no weakened assertions to fit a bug.
- **S4 (Deploy discipline)**: Deploy through Docker Compose from a committed tree and record the image digests deployed (in `plan.md` or `REVIEW.md`). Never run `docker system prune -af`, `docker compose down -v`, or force-remove containers that hold a volume.
- **S5 (Change-scoped artifact chain)**: Intent (`docs/intent/`) to Spec (`docs/specs/`) to `plan.md` to Independent Verifier to `REVIEW.md`, with `Authorized-By` and authorization evidence.

Authoritative review checklist: `REVIEW.md`.
