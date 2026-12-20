# 2026-12-20: Sim core v1, what "done" means (set before the code)

- **Who:** Claude Code, from the handoff (`docs/handoff/2026-12-20-smart-maintenance.md`); the owner approved the step ("Night run only, go on with step 2").
- **Scope:** `src/wpc/world.py`, a standalone plant core: demand (daily and seasonal), raw water and high-lift pumps feeding reservoir storage, booster stations by duty/standby, dosing and backwash assets, wear with seeded faults, per-asset condition features (current, vibration rms, temperature), a truth log, a historian-shaped output (long CSV). No import of ai-henchmen or any model code. A study-1 module (`wpc.sim`) is not touched.
- **Clock:** a parameter (start time, hours, step minutes). The night run is 168 sim hours; the pacing against the real clock belongs to the launcher, not the core.
- **Acceptance checks (in `tests/test_world.py`, all must pass):**
  1. **Demand.** Over a sim year the mean is 1000 m3/h within 3 %; the maximum is at most 1500 m3/h; the July mean is above the January mean; the daily peaks fall at 06 to 10 or 17 to 21.
  2. **Supply, no faults.** In a fault-free week at least 99.9 % of steps deliver the full demand, and the reservoir stays between 15 % and 98 %.
  3. **N+1 and honest shortfall.** With one high-lift pump forced out, the demand is still met in a normal week; with two forced out at the seasonal peak the shortfall is recorded, not hidden.
  4. **Wear shows in the features.** For a pump with a bearing fault the vibration rms rises with severity (rank correlation above 0.9) and a healthy twin (same seed, no faults) stays flat (change under 10 %); a winding fault raises current, a seal fault raises temperature.
  5. **Seeded.** The same seed gives identical truth and historian; a different seed gives a different fault schedule. Every truth event has its onset before its failure and its repair after.
  6. **Fault rate.** Over a sim year the default schedule gives on average 2 to 8 fault events per week.
  7. **Night run.** 168 sim hours at 5-minute steps run in under 60 real seconds on the Air (the Mini has nine hours).
  8. **Standalone.** The module's source contains no import of ai-henchmen, minions, MCP or a model client.
  9. **Checker.** `check_run` flags a planted bad run: a time gap, a NaN, a negative flow, a level outside 0 to 100 %.
- **Not in scope:** the maintenance log, InfluxDB (step 3), shift reports, personalities, the on-call engineer, maintenance beyond a simple reactive repair delay (4 to 48 hours), network hydraulics at the booster stations.
