---
description: Browser acceptance policy for Lahim: viewports, what to capture, which tool is authoritative
paths:
  - "web/**"
  - "tests/**"
---

# Browser Testing Policy

1. **Acceptance evidence is repeatable and recorded.** For any change to a page, a shared component, a design token or the shell, run the changed routes in a real browser and save screenshots. A scripted browser run (Playwright, through the Playwright MCP tools) is the authoritative form. Playwright is not a dependency of `web/` today; it is used through the MCP tools. If a spec asks for a committed browser test, adding `@playwright/test` is an EXTEND that needs its own justification.
2. **Interactive browsers** (the built-in browser pane, Chrome DevTools MCP, Claude in Chrome) are for exploration, visual inspection and reproducing a problem. They are not the sole evidence for acceptance of a critical journey.
3. **Do not use a browser run to replace backend tests** for bounds, error codes, read-only database behavior, matching or parsing. Those belong in pytest.
4. **fa-IR RTL only.** Acceptance is judged in the Persian interface. There is no English UI to test.

## Required viewports

| Viewport | Size | What must hold |
|---|---|---|
| Phone | 390 x 844 | Four full result rows visible above the fold on the results page; no horizontal scroll; 44px touch targets; the header fits on one row |
| Desktop | 1280 x 800 | The shell, filter panel and results table lay out without overlap |

Add a tablet width (768 x 1024) when the change touches the shell or grid.

## Routes to cover

Cover the routes the change touches. The full set is: `/` (home), `/search?q=...` (a part number, a Persian query, and an empty-result query), `/part/<key>` (a part with original and copy prices and one with a flagged price), `/bom` (an empty submit, a small valid BOM, an over-limit BOM), `/list`, `/shops`, `/how`, an unknown route (404), and the error boundary.

## What to check on every screenshot

- Canvas, surfaces, radius and colors match `.claude/rules/design-system.md`; green appears only for "original".
- All digits and prices are Persian; part numbers are Latin and left-to-right isolated; no English words or raw codes.
- Yekan Bakh renders (no fallback glyphs); no second typeface.
- BackLink is present on `/part/<key>` and other detail routes.
- Loading, empty and error states exist for the route.
- Prices show the crawl date; flagged prices are marked and never labeled cheapest; original and copy are separate.
- Focus ring is visible when tabbing; `prefers-reduced-motion` removes non-essential motion.

## Recording

Save screenshots under `artifacts/qa/` (create it if missing; it is not committed unless the owner asks) with names such as `search-390x844-2026-12-18.png`. Record in `plan.md`: route, viewport, tool used, and what was observed. Console errors and failed network requests seen during the run are part of the evidence.

## Hierarchy

```text
pytest             -> parsing, matching, search, BOM, API bounds and error codes
tsc / lint / build -> type and compile safety of the web app
browser run        -> layout, RTL, digits, states, phone density
interactive browse -> exploration and debugging only
```

## The Lahim audit script

`scripts/ui-ux-audit.mjs` is the repeatable browser acceptance run, modelled on the monitoring platform's `ui-ux-responsiveness-audit.mjs`. It speaks the Chrome DevTools Protocol directly, so it adds no dependency.

```text
API on :8000  +  built web app on LAHIM_URL (default http://127.0.0.1:3001)  +  Chrome  +  Node 22+
node scripts/ui-ux-audit.mjs          # exit code 1 when any check fails; report in artifacts/qa/<date>/ui-ux-audit.json
```

- **Phase 1** runs 10 routes at phone (390x844), tablet (768x1024) and desktop (1440x900): horizontal overflow, 44px tap targets (24px on desktop), accessible names, field labels, heading order and one `<h1>`, landmarks, duplicate ids, `lang=fa dir=rtl`, fonts (only Yekan Bakh), text contrast (4.5:1, 3:1 for large text), Latin digits in prose, console errors and failed requests.
- **Phase 2** exercises each control with real mouse and keyboard events: skip link, focus rings, search suggestions (combobox, arrow keys, Enter, Escape), categories menu, example chips, category tiles, sort dropdowns, segmented filter, facets, filter chips, filter sheet, pagination, row to part to BackLink, gallery, add to list, quantity calculator, offers filters and sort, my list, CSV export escaping, pasted BOM (empty, example, over the cap), 404, reduced motion, and the four-rows-per-phone contract.
- Warnings are not failures: Latin digits inside shop-supplied titles (kept Latin by owner decision, 2026-12-18) and dead shop images (a 502 from `/api/img`).
- A new page, component or control must be added to this script in the same change.
