# Lahim — Code Review Checklist

This checklist is authoritative for human reviewers and AI verification agents reviewing a change before it is merged to `main`. Evaluate every change against these gates. Check a box only with evidence (a command output, a screenshot, a file and line). Write "not applicable" with a reason instead of leaving a box silently unchecked.

---

## 1. Git and SDLC

- [ ] **Branch**: Work was done on a short-lived feature branch (`feat/*`, `fix/*`, `chore/*`, `docs/*`), never directly on `main` or `master`.
- [ ] **Commit messages**: Conventional Commits (`type(scope): description`).
- [ ] **No force-push or rewritten history** on `main` or `master`.
- [ ] **Attribution**: AI-assisted commits carry the `Co-Authored-By` line required by the project's commit procedure.
- [ ] **Credential safety**: No `.env` file, private key (`*.pem`, `*.key`, `id_rsa*`, `id_ed25519*`), cookie file or credential file is committed. Only `.env.example` with placeholders is tracked.
- [ ] **No generated or local artifacts committed**: not `data/parts.db`, `data/imgcache/`, `graft/`, `graphify-out/`, `artifacts/qa/` (unless the owner asked), `.venv/`, `node_modules/`.
- [ ] **No verification bypass**: no `--no-verify`.

---

## 2. SDLC and Operational Governance (S1–S5)

- [ ] **S1 (No mutation of shops or third-party systems)**: No code, test or script logs in to, posts to, adds to a cart on, or otherwise writes to a shop (ickala, ECA, roboeq, skytech, voltatech, electrohertz, giga) or any other third-party system. Shops are only read, politely.
- [ ] **S2 (Protected paths and credentials)**: No secrets in the diff or in logs; no direct commit to `main` or `master`; no read or search of key, cookie or `.env` files by agents.
- [ ] **S3 (Test integrity)**: No tests deleted, skipped, deselected or weakened to pass; no assertion loosened to match a bug; the full suite was run, not only a subset.
- [ ] **S4 (Deploy discipline)**: For deploy changes: deployed through Docker Compose from a committed tree, image digests recorded in `plan.md` or this file, no `docker system prune -af`, no `docker compose down -v`, no force-removal of volume-holding containers. Otherwise "not applicable".
- [ ] **S5 (Change-scoped artifact chain)**: Accepted Intent (`docs/intent/`), Approved Spec (`docs/specs/`), committed `plan.md` entry, Independent Verifier run, and this review, all linked, with `Authorized-By` and authorization evidence.

---

## 3. Product Invariants (L1–L12)

- [ ] **L1 (Validation and error codes)**
  - API validation is authoritative (Pydantic and explicit checks).
  - New or changed error responses carry a stable `code`.
  - The UI maps `code` to a Persian message; no English API text, status text or raw exception is rendered.
- [ ] **L2 (Evidence integrity and honest data)**
  - Prices come only from the crawl snapshot; existing crawl dates are preserved and a stale marker is shown where the change adds prices (no stale marker exists yet: record as a known gap if unchanged).
  - Shipping and VAT assumptions are labeled; no fabricated or interpolated price.
  - A flagged price is never labeled cheapest or used as a "from" price.
  - Original, copy and unknown are separate; no blended "from" price.
  - No matching confidence, score or hedge text is rendered.
- [ ] **L3 (URL state)**
  - Search, filters, sort and page round-trip through URL parameters; active filters show as chips.
  - Every list query has a capped `limit`/`offset` and no unbounded scan.
- [ ] **L4 (Iran-primary UX)**
  - fa-IR RTL; figures, toman and dates only through `web/src/lib/format.ts`.
  - Latin part numbers isolated left-to-right; Yekan Bakh is the only typeface.
  - No English words, raw codes or enum keys visible.
- [ ] **L5 (Read-only toward shops)**
  - Spiders issue polite GET requests only; `ROBOTSTXT_OBEY`, delays and AutoThrottle intact; no login, cart, checkout or form submission.
- [ ] **L6 (Plane isolation)**
  - Only offline jobs write `data/parts.db`; the API opens it `mode=ro`; compose keeps the `:ro` mount; no request path writes.
- [ ] **L7 (Offline and bounded work)**
  - Crawl, matching and index builds stay offline; no new outbound call on a request path except the allowlisted image fetch.
  - BOM input caps intact (20,000 characters, 300 lines); no progress bar for a synchronous call.
- [ ] **L8 (Query discipline)**
  - Indexed lookups; bounded `LIMIT`s; no per-row queries on a request path; new queries come with a timing or plan note.
- [ ] **L9 (Security and input safety)**
  - Image proxy allowlist, size, type and timeout limits intact; no open proxy; redirects cannot leave the allowlist.
  - User text is length-capped and never concatenated into SQL or rendered as HTML.
  - Exports escape formula-leading characters (`=`, `+`, `-`, `@`).
  - Security headers present (or recorded as a known gap, unchanged).
- [ ] **L10 (Accessibility and feedback)**
  - Body text contrast at least 7:1, secondary at least 4.5:1; color is never the only signal.
  - 44px touch targets; visible labels with a red `*` on required fields; BackLink on every detail route.
  - Loading, empty and error states; reduced-motion respected; no spinners on navigation.
  - Four full result rows at 390x844 on the results page.
- [ ] **L11 (Observability)**
  - `/api/health` works; crawl freshness is surfaced; logs are structured. Known gaps are recorded as gaps.
- [ ] **L12 (Deterministic verification)**
  - Evidence below is reproducible and was produced on the evaluated commit.

---

## 4. Design Foundation

- [ ] Tokens only from `web/src/app/globals.css`; canvas `#f5f7fa`, white 12px surfaces, navy ink, CRM blue `#1d4ed8` for actions only.
- [ ] Green is used only for "original"; amber for copy; red only for flagged prices and errors.
- [ ] No second typeface; no new color, radius or shadow outside the tokens.
- [ ] Status badges follow the family style; no confidence or evidence badges.
- [ ] Phone header fits one row; photos use `/api/img`.

---

## 5. Verification and Deterministic Evidence

- [ ] **Python tests**: `.venv/Scripts/python -m pytest` — command, exit code and summary line recorded.
- [ ] **Web lint**: `npm run lint` (in `web/`) — recorded.
- [ ] **Web typecheck**: `npx tsc --noEmit` (in `web/`) — recorded.
- [ ] **Production build**: `npm run build` (in `web/`) — recorded.
- [ ] **Browser acceptance**: changed routes at 390x844 and 1280x800, screenshots saved, console and network checked — recorded.
- [ ] **Evidence over prose**: the review or `plan.md` quotes actual output (counts, durations, measured numbers) rather than model assertions.
- [ ] **Failure taxonomy**: every failure classified as `PRODUCT_FAILURE`, `TEST_FAILURE`, `HARNESS_FAILURE`, `INFRA_FAILURE` or `TOOLING_ARTIFACT`.
- [ ] **Independent verifier**: the `verifier` agent ran against the evaluated commit (SHA recorded in `plan.md`) and returned PASS, or its FAIL findings were fixed and re-verified.

---

## 6. Code Style and Efficiency (Lazy Senior Dev)

- [ ] **YAGNI**: no unrequested abstractions or speculative extensibility.
- [ ] **Reuse**: existing components, helpers, endpoints and fixtures reused; EXTENDs are justified in the spec.
- [ ] **Minimal diff**: root-cause fix at the shared function, not patched across callers; no unrelated edits.
- [ ] **Dependencies**: no new package without justification and an updated lockfile.
- [ ] **Idioms**: matches the surrounding code's naming and comment density.

---

## Review Log

Add one dated entry per reviewed change below. Keep the checklist above unchanged; record the checked items that apply to that change only, with links to the evidence.

### 2026-12-18 — Excel and CSV BOM import, Phase 1 (`feat/excel-bom-import`)

- Intent: `docs/intent/2026-12-18-excel-bom-import.md`; spec: `docs/specs/2026-12-18-excel-bom-import-spec.md`; plan entry in `plan.md`.
- Commits: `c162147` (importer), `bc5ac62` (API), `ec475d2` (web), `54847ad` (verifier fixes).
- Verifier run 1 on `ec475d2`: FAIL (INCOMPLETE), findings fixed in `54847ad`; evidence in the plan's Verification Gate. Run 2: pending.
- Checked and applicable: L1, L2, L4, L5, L6, L7, L8, L9, L10, L12, S1 to S5. Not applicable: L3 (a file cannot live in a URL; only `?mode=upload`), L11 beyond the counts-only import log.
- Authorized-By: the Product Owner (chat of 2026-12-18). Merge: only on the owner's instruction.

### 2026-12-20 — Hand check of the still-mixed part pages (`fix/flagged-mixed-groups`)

- Intent: `docs/intent/2026-12-20-flagged-mixed-groups.md`; spec: `docs/specs/2026-12-20-flagged-mixed-groups-spec.md`; plan entry in `plan.md`; report `docs/reports/2026-12-20-flagged-mixed-groups.md`.
- Commits: `b251ad3` (rules, tests, evidence), `093467b`, `e1b9bf1`, `409031b`, `8c8cbab`, `2cbd6ae`, `4458ae2` (verifier fixes).
- Verifier run 1 on `e1b9bf1`: CONDITIONAL, fixed in `409031b`. Run 2 on `5e1d21f`: CONDITIONAL (two latent items), addressed in `8c8cbab`. Run 3 on `aa0950f` (whole branch): CONDITIONAL (three latent items), fixed in `2cbd6ae`. Run 4 on `438d3cc`: CONDITIONAL (one latent item), fixed in `4458ae2`. Run 5: stopped and discarded at the owner's request (second-hand, via the parent session). The verdict stays CONDITIONAL after four runs; commit `4458ae2` and the docs after it are not covered by a verifier run (see `plan.md`).
- Checked and applicable: L2 (only page membership changes), L5, L6, L7, L12, S1 to S5. Not applicable: L1, L3, L4, L8 to L11 (no API, web or request-path change); web lint, typecheck, build and browser (no web diff).
- Authorized-By: the Product Owner, second-hand through the parent session's brief (2026-12-20). Merge and any new snapshot: only on the owner's instruction.
