# 2026-12-21: After the walkdown the plant switches to the true plant (checks set before the code)

TLDR: Recording the owner's decision that the nightly sim moves from the starting list to the true plant after the walkdown, because the owner said "After the walkdown the plant switches"; nothing is switched yet, since it changes the historian and needs its own checks first.

Decided by: owner, 2026-12-21. Context: `decisions/2026-12-21-walkdown.md` (walkdown in sim week 2, report in week 3) and `decisions/2026-12-21-walkdown-acceptance.md`.

- **When:** from the first night after the week 3 walkdown report (not before; weeks 1 to 3 run on the starting list as they do today).
- **What:** the nightly run, historian, work log dropdown and on-call read the true plant. New assets are register-only until a later step gives them behaviour (wear, failures, series), so the switch itself adds names and counts, not new failures.
- **Acceptance checks (to build, none built yet):**
  1. Weeks before the switch are byte-identical to today (same seed, same outputs); the switch week is a named config value, not a date check.
  2. After the switch the work log dropdown lists the true plant's assets (60 more, the scrapped dosing pump gone), and an old log entry on the scrapped pump stays readable.
  3. The sim's rotating-asset behaviour is unchanged for assets that existed before; new rotating assets that have no behaviour model are skipped by name, never silently simulated.
  4. The historian writes no series for register-only assets, and the check names them.
  5. A resume across the switch (state saved before, loaded after) works; a switch week in the past is refused.
  6. Locked study seeds never see the true plant (the studies run on the starting list).
- **Open for the owner:** none; engineering builds it after the walkdown report exists, with a go.

## Amendment, 2026-12-25: the register changes by the company's entries, not in one night
Proposed by the consultancy; the owner accepts it by merging. TLDR: The register no longer becomes correct by itself after the walkdown report, because what WaterCo has on its list is WaterCo's to
decide, and it may be incomplete or wrong (`docs/architecture.md`; `decisions/2026-12-22-matrix-core-first.md`).
- **Replaced:** "When", "What" and check 2 above. The work log, on-call and KPIs read the company's register. It stays the starting list until the company decides an entry, each with its own start week
  and decision.
- **Still holds:** finished weeks do not change, assets without a behaviour model are never silently simulated and get no historian series, a resume works, and the studies stay on the starting list.
- **Built by:** `inbox/engineering/2026-12-23-company-register.md`. No entry is decided here.
