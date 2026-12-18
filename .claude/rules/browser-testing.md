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
