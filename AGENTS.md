# AGENTS.md — Lahim (لحیم)

Treat `PRODUCT.md` as the authoritative statement of what the product is for. `docs/MATCHING.md` and `docs/SCRAPING_PLAN.md` are authoritative for grouping and crawling. `.claude/rules/design-system.md` is authoritative for the visual design; `DESIGN.md` and `.impeccable/surfaces/web-src-app.md` describe the earlier design direction and are being replaced.

## 1. Mission and Scope

Lahim is a Torob-style search engine for electronic components sold by Iranian shops. It crawls seven shops (ickala, ECA, roboeq, skytech, voltatech, electrohertz, giga; about 51,000 offers), groups offers into one page per real part (part number plus package), and answers three questions for a repair technician at the bench: who has it in stock, is it original or a copy, and what does one piece really cost. A second tool turns a pasted parts list (BOM) into the cheapest complete order across shops.

### What is in scope

- **Crawl**: Scrapy spiders in `partscan/spiders/` with parsers in `partscan/parsers/`, normalization in `partscan/normalize.py`, and a write pipeline in `partscan/pipelines.py`. Output is a SQLite snapshot, `data/parts.db`.
- **Matching and search**: grouping offers into parts (`partscan/matching/`), the search index and engine (`partscan/search/`), and the BOM parser and optimizer (`partscan/bom/`).
- **API**: FastAPI in `partscan/api/app.py` (search, suggest, categories, popular, part page, shops, stats, `POST /api/bom`, and the image proxy `/api/img`).
- **Web**: Next.js 15, React 19 and Tailwind 4 in `web/`. Persian, right-to-left, Yekan Bakh. Prices are in toman per piece.
- **Delivery**: Docker Compose (`docker-compose.yml`), tests in `tests/` (pytest).

### What is out of scope

Accounts, carts, payments, shop-side actions of any kind, and any data the crawl did not observe. Buying happens on the shop's own site (click-out). No testimonials, users or traffic figures are ever invented.

---

## 2. Permanent Invariants (L1–L12) and SDLC Governance (S1–S5)

> **"L1–L12 are living product invariants, not historical milestones. Every new feature, change, refactor, API endpoint, form, crawl job, parser, page or UI component must conform to every invariant it materially touches, reuse the established mechanisms that implement those laws, and provide appropriate evidence for any new risk it introduces. S1–S5 govern SDLC operations, credential isolation and release discipline."**

Passing these laws in the past does not exempt new code. A change that violates an invariant is a product regression even if the existing tests stay green.

### Mandatory Agent Reasoning Order

For any task, reason strictly in this order:

1. **Intent**: What capability is being delivered, for which user (technician, student, workshop buying a BOM)?
2. **Applicable laws**: Which of L1–L12 and S1–S5 does the change materially touch?
3. **Reused mechanisms**: Which existing helpers, components, API functions, parsers and tests already do part of this? Look them up with graft or graphify first (section 7).
4. **Reuse vs extend**: Classify every change as REUSE (the default) or EXTEND (a new field, endpoint, helper or token, with a written justification).
5. **Stop for approval**: Stop and ask before changing a locked law, the design foundation, the data-honesty rules, or anything that makes Lahim act on a shop or on a user's behalf.
6. **Evidence for new risks**: Add targeted tests and verification artifacts for every new failure mode.

### Summary of L1–L12

The full text, with the mechanism each law relies on and its known gaps, is in `.claude/rules/core-invariants.md` and the topic rules it links.

- **L1 (Authoritative validation and stable error codes)**: The backend validates every input and returns a stable, language-neutral error `code`. The UI maps codes to a Persian message catalog. English API text and raw exceptions never reach the fa-IR interface.
- **L2 (Evidence integrity and honest data)**: Prices come from the crawl snapshot and are shown with the crawl date and a stale marker. Shipping and VAT assumptions are labeled. No price is fabricated or interpolated. A flagged (suspicious) price is never presented as the cheapest. Original, copy and unknown prices are never blended into one "from" price. Matching confidence is internal; the UI states plain facts. See `.claude/rules/data-honesty-and-shop-boundaries.md`.
- **L3 (List, search and filter state in the URL)**: Search, filters, sort and page live in stable URL parameters (`web/src/lib/search-url.ts`), are shareable and back-button safe, and are shown as filter chips. Every list query has a budget.
- **L4 (Iran-primary UX)**: fa-IR and right-to-left layout are release-blocking. Persian digits and toman amounts are produced only through the shared helpers in `web/src/lib/format.ts`. Latin part numbers are isolated left-to-right. Yekan Bakh is the only typeface. No English or raw codes leak into the interface.
- **L5 (Read-only toward shops)**: The crawler issues polite GET requests that honor `robots.txt` and rate limits. It never logs in, adds to a cart, checks out, submits a form, or mutates anything on a shop. Lahim's own server-side requests to shops are limited to crawling and the allowlisted image fetch.
- **L6 (Plane isolation)**: Crawl and build jobs write `data/parts.db` offline. The API opens it read-only (`mode=ro`, compose mount `:ro`). No request path ever writes to the database.
- **L7 (Background and offline processing)**: Crawls, matching builds and index builds are offline jobs. API requests are bounded in time and size. See section 3.
- **L8 (Query discipline)**: Indexed lookups, capped page sizes, bounded result sets, no unbounded scans, no per-row queries inside loops on a request path.
- **L9 (Security and input safety)**: The image proxy is an allowlist with SSRF defenses, query and BOM input are sanitized and capped, every spreadsheet or CSV export escapes formula-leading characters, no secrets live in the repository, and the web app sends security headers.
- **L10 (Accessibility and feedback)**: Body text contrast at least 7:1 and secondary text at least 4.5:1, 44px touch targets, visible labels with a red `*` on required fields, a BackLink on every detail route, loading, empty and error states, reduced-motion support, and no spinners on navigation.
- **L11 (Observability)**: A health endpoint, crawl freshness surfaced to operators and users, and structured logs.
- **L12 (Deterministic verification)**: No agent declares PASS by prose. Evidence is pytest output, a typecheck, lint, a production build, and browser screenshots, with failures classified as `PRODUCT_FAILURE`, `TEST_FAILURE`, `HARNESS_FAILURE`, `INFRA_FAILURE` or `TOOLING_ARTIFACT`.

### Summary of S1–S5

- **S1 (No mutation of shops or third-party systems)**: Lahim observes shops and never changes them. No scripted logins, carts, checkouts, form posts or write calls against the seven shop domains or any other third-party system.
- **S2 (Protected paths and credential isolation)**: `.env` files, private keys (`*.pem`, `*.key`, `id_rsa*`, `id_ed25519*`), cookie jars and credential files are never read into a conversation, edited by an agent, searched, or committed. Only `.env.example` with placeholder values belongs in git. Direct commits and force-pushes to `main` or `master` are forbidden.
- **S3 (Test integrity)**: Never skip verification: no `--no-verify`, no deleting or disabling tests to make a run pass, no `--deselect` or `-k` filters to hide a failure, no loosening an assertion to match a bug.
- **S4 (Deploy discipline)**: Deploy through Docker Compose from a clean, committed tree and record the image digests of what was deployed. Never run `docker system prune -af`, `docker compose down -v`, or `docker rm -f` on a volume holder; the `img_cache` volume and `data/parts.db` are not disposable by accident.
- **S5 (Change-scoped artifact chain)**: Every non-trivial change follows Accepted Intent (`docs/intent/`) to Approved Spec (`docs/specs/`) to committed `plan.md` to Independent Verifier execution to `REVIEW.md`, with human authorization metadata.

---

## 3. Background Processing Law

> **"Never build a progress bar for a synchronous process. If a user needs to wait, watch, or retry, the operation does not belong inside an HTTP request."**

- **Offline by design**: the crawl, the matching build (`partscan.matching.build`), the search index build (`partscan.search.index`) and the evaluation run are command-line jobs that run on a workstation or a scheduled runner. They produce a new `data/parts.db`; the API never triggers them.
- **Bounded requests**: every API request must finish in a few hundred milliseconds with a bounded amount of work and output. Current caps: search `q` at most 200 characters, `limit` at most 100, `offset` at most 5000; suggest `q` at most 100; popular `limit` at most 48; BOM text at most 20,000 characters and at most 300 parsed lines (measured about 1.5 s for 300 lines, raised from 100 on 2026-12-18 after the optimizer speed-up).
- **BOM input caps**: `POST /api/bom` rejects oversize input before doing any optimization work. Raising a cap needs a written justification and a timing measurement.
- **No fake progress**: the UI shows no progress bar for a request that is a single synchronous call. Navigation uses the framework's loading states, not spinners.
- **Image proxy exception**: `/api/img` may fetch one allowlisted image from a shop on a cache miss. It stays bounded by a host allowlist, a 3 MB cap and a 15 second timeout, and caches to disk. Any further outbound work inside a request is forbidden.
- If a feature needs more than a few seconds of work, it becomes an offline job whose result is read from the database, not a longer request.

Full text: `.claude/rules/background-processing-law.md`.

---

## 4. Architecture Facts

- **Data**: `data/parts.db` (SQLite) is a snapshot built offline. It is git-ignored and mounted read-only into the API container.
- **API**: FastAPI (`partscan/api/app.py`), `GET` and `POST` only, CORS limited by `PARTSCAN_CORS`. Health check at `/api/health`.
- **Web**: Next.js 15.5, React 19, Tailwind 4, `lucide-react`. The web container reaches the API at `API_URL`; the browser goes through the web origin.
- **Python tooling**: Python 3.12+, run with the project virtual environment (`.venv/Scripts/python -m pytest`, or `uv run pytest`).
- **Frontend tooling**: `npm run lint`, `npx tsc --noEmit`, `npm run build`, all inside `web/`.

---

## 5. Design Foundation (Locked)

The design follows the ParsPardaz product family (the monitoring and CRM platforms). The full contract, with tokens, is `.claude/rules/design-system.md`. In short:

- Canvas `#f5f7fa`; white surfaces with 12px radius; navy ink; CRM blue `#1d4ed8` for actions only.
- Teal-green means "original" and nothing else. Orange means "copy". Slate grey means "unknown". Red means "flagged". Status badges carry an icon per class (`auth-badge.tsx`), so color is never the only cue.
- Secondary actions are real buttons (`.btn-quiet`, `.btn-soft`), never underlined text.
- Yekan Bakh is the only typeface. Persian digits through `web/src/lib/format.ts`.
- A BackLink is mandatory on every detail route (`web/src/components/back-link.tsx`).
- Phone contract: four full result rows per viewport at 390x844, 44px touch targets.
- Form fields have a visible label above the control; required fields carry a red `*`; unmarked means optional; no "(اختیاری)" suffixes.

Changing a token, the shell, or the phone contract is a "stop for approval" event.

---

## 6. Git Procedure (Locked)

- One Git repository at the project root.
- The repository's default branch is `main`, and pull requests target `main`. Treat `main` (and a legacy `master`, if one reappears) as protected: never commit directly to either.
- Work on a short-lived feature branch (`feat/*`, `fix/*`, `chore/*`, `docs/*`). Create the branch before the first commit.
- Conventional Commits: `type(scope): description`.
- Commit lockfiles with dependency changes. Never commit secrets (`.env.example` only), `data/parts.db`, `graft/` or `graphify-out/`.
- Never use `--no-verify`, never force-push a protected branch, never rewrite published history.
- Agents commit only when the user asks.

---

## 7. Tool Retrieval Priority and Development Efficiency

- **Graft and graphify first**: for any code question (where something is, how it works, who calls it, blast radius, architecture), use graft (`graft_find_code`, `graft_find_all`, `graft_file_api`, `graft_trace_calls`, `graft_repo_map`) and graphify (`graphify query|explain|path`) before `Grep`, `Glob` or whole-file reads. Open files only for the exact lines the graph located. Rebuild a stale graph with `graft build` and `graphify update .`.
- **Batching**: batch independent searches, reads and tool calls in a single turn.
- **Conciseness**: keep terminal output short; filter test output to the actionable lines.
- **Targeted verification**: run the narrowest test that proves the change, then the full suite before declaring a task done.
