# 2026-12-20: Criticality as data Chat can edit, what "done" means (set before the code)

TLDR: Moving the criticality classes out of the code into a small table (`org/criticality.csv`), because the owner said the engineers' classification is Chat's job and the sim must support it; Chat adds rows, the register picks them up, and a wrong row is caught instead of silently ignored.

- **Scope:** `org/criticality.csv` with columns `scope`, `class`, `source`. `scope` is an asset id (`WC1-NW-BS1-BP02`), an asset type at one unit (`booster pump@BS1`), or an asset type (`dosing pump`); the most specific row wins. `class` is A, B or C; `source` names the decision it comes from. `assets.build()` reads the table; the hard-coded dictionary in `assets.py` goes. The rows of `decisions/2026-12-20-criticality.md` seed the table, so the register is unchanged by the move.
- **Acceptance checks (added to `tests/test_assets.py`):**
  1. **Same register:** the register built from the seeded table equals the committed `org/assets.csv` (nothing changed by the move).
  2. **Specificity:** a row for one asset id beats a type-at-unit row, which beats a type row (tested on a temporary table).
  3. **Chat's case:** adding `booster pump@BS1` and `level transmitter` rows classifies exactly the three BS1 pumps and the three level transmitters and nothing else.
  4. **Caught mistakes:** a class other than A, B or C, a scope that matches no asset (a typo), a duplicate scope and an empty source each raise an error that names the row.
  5. **Open list:** `assets.unclassified(rows)` returns the assets still without a class, and today it holds exactly the booster pumps (17) and the level transmitters (3).
  6. **Sim untouched:** the full existing suite still passes; no sim behaviour changes.
- **For Chat:** to classify, add rows to `org/criticality.csv`, commit with the decision file; the generator rebuilds `org/assets.csv` and the open list shrinks.
