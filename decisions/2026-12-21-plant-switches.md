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
