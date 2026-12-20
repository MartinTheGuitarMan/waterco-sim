# 2026-12-20: Asset register, what "done" means (set before the code)

- **Who:** Claude Code, from the handoff (`docs/handoff/2026-12-20-smart-maintenance.md`, "The plant"); the owner approved the step ("Start on the asset register").
- **Scope:** one generated register, `org/assets.csv`, and the dropdown list for the maintenance log, `org/asset-dropdown.txt`. Hierarchy: site, area (plant or network), unit (line, station, reservoir), asset. Invented data only.
- **Acceptance checks (all must pass, in `tests/test_assets.py`):**
  1. One site. The plant has 2 treatment lines.
  2. 3 raw water pumps (N+1: 2 duty, 1 standby) and 4 high-lift pumps; each line has a backwash pump, a blower and dosing pumps.
  3. 15 to 20 critical rotating assets in the plant.
  4. 6 to 8 booster stations with 2 or 3 pumps each, at least one duty and one standby pump per station; 2 or 3 reservoirs or towers.
  5. Every asset id is unique and its parent exists; the dropdown holds exactly the asset ids, once each.
  6. The register is deterministic: building it twice gives the same file, and the committed files equal a fresh build.
  7. A planted bad register (duplicate id, missing parent, N+1 broken) is caught by the validator.
- **Not in scope:** sim physics, failure rates, the log itself.
