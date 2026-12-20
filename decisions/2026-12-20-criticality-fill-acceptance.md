# 2026-12-20: Filling the criticality column, what "done" means (set before the code)

- **Who:** Claude Code, from `decisions/2026-12-20-criticality.md` (the owner, on the engineers' recommendations); the owner said the criticality meeting is done.
- **Scope:** the register generator fills `criticality` from the ruling, by asset type, and nothing else: dosing pumps A (all three kinds, both lines), telemetry units A, raw water pumps B, high-lift pumps B, backwash pumps and blowers C. Booster pumps stay blank (action 3 is open). **Not covered by the ruling, so also blank:** the level transmitters at the reservoirs and tower, and the booster pumps at the three-pump stations (BS1, BS4, BS7), because the table names only "stations with one standby". Units, areas and the site stay blank.
- **Acceptance checks (added to `tests/test_assets.py`, all must pass):**
  1. Every filled class is A, B or C and matches the ruling's table for its asset type.
  2. Every asset type the ruling does not cover (booster pump, level transmitter) is blank.
  3. The committed `org/assets.csv` equals a fresh build.
  4. The ruling's note holds: the two old high-lift pumps (HLP01, HLP03) and the BS7 telemetry unit carry the years the ruling cites (1994, 1999, 1994).
- **Open for the engineers (to inbox):** the classes of the booster pumps at BS1, BS4, BS7 and of the level transmitters.
