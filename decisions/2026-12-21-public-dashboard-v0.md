# 2026-12-21 — Public dashboard, v0 now

Decided by: owner.

**Why:** people follow WaterCo from LinkedIn and the repo; a page they can look at is the window into the company. Enough is already real
to show, and the rest grows with the chapters.

## What
- A static site on **GitHub Pages**, built every morning from the `reports` branch (`decisions/2026-12-21-reports-branch.md`). No
  server, no database; only data that is already public.
- **Real data only. No sample values.** Where a series is too short to be a curve, say so honestly ("collecting data — week 1").
- **v0 content:**
  - Status: chapter, sim week, nights run and skipped.
  - The plant map, coloured by the real criticality classes, with pending reviews marked.
  - Smart Maintenance maturity radar (four dimensions, per chapter).
  - Chronicle and latest decisions.
  - Coffee-machine quotes from the week's grapevine (only lines the grapevine marks as shareable).
  - KPI cards (MTTR, MTBF, maintenance cost, delivery, kWh/m³) that turn into curves as weeks accumulate.
- **Later, as the parts exist:** a separate "Behind the matrix" panel for the sim layer (escalation ladder, spend against the cap,
  night-run health, sim incidents).

## Rules
- **No spoilers.** Hidden states (morale, true wear, floor credibility, ground truth) never appear, except in a chapter's director's cut.
- The grapevine holds ground truth: the page shows only quotes, never the underlying truth, and never anything from locked study seeds.
- Clean-room: generic, invented, no personal paths or names.
- Works at phone width; accessible (contrast, real links, reduced motion respected).

## Design reference
The owner's design mock-up "WaterCo live dashboard" (a private design canvas; the owner shares or exports it for engineering): dark
control-room look, KPI cards with trend lines, plant schematic by criticality, maturity radar, chronicle, coffee-machine quotes, and the
"Behind the matrix" panel. The mock-up's numbers are samples; the real page uses none of them.

Full design spec: `docs/dashboard-design.md`.

## Order
After the reports push exists. Engineering decides the build tool; keep it small.
