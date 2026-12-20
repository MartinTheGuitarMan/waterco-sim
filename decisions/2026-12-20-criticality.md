# 2026-12-20 — Criticality classification, method and first rulings

Decided by: Maintenance Manager (owner), on the recommendations of the maintenance engineers.
Present: Sara Lindqvist, Johan "Jocke" Bergström, Mikael Norén (production), Helena Strand (quality lab); Leif Holm listening.

## Method
- **ABC classes**, with one rule above them:
- **Safety gate first.** Any asset whose failure can make the water unsafe is **A**, whatever its redundancy or cost. Water safety is not
  negotiable.
- Then ABC on supply, cost and redundancy for everything else. Redundancy counts only if the standby is proven to work.

## Classifications
| Asset group | Class | Why |
|---|---|---|
| Hypochlorite dosing pumps (both lines) | A | Safety gate: disinfection |
| Coagulant dosing pumps (both lines) | A | Safety gate: turbidity, disinfection efficacy |
| pH correction dosing pumps (both lines) | A | Safety gate: disinfection depends on pH |
| Raw water pumps (2 duty + 1 standby) | B | N+1 redundancy |
| High-lift pumps (3 duty + 1 standby) | B | Redundancy; old units (HLP01 1994, HLP03 1999) → maintenance programme review |
| Backwash pumps and blowers | C | Backwash can wait hours; two lines |
| Station telemetry units (RTUs) | A | Safety gate: losing them hides low network pressure, a contamination (intrusion) risk. The function is critical, not the box |
| Booster pumps, stations with one standby | Pending | Condition check and programme review first (action 3) |

## Investment: station telemetry (Jocke's recommendation, approved)
- **Now:** independent low-pressure alarm path at all 7 stations (≈180 kSEK, ≈10 kSEK/yr), outside the SCADA network, plus a new RTU at
  BS7 (≈150 kSEK; no spares left for the 1994 unit). Total ≈330 kSEK.
- **Next year's budget:** new RTU at BS4.
- Estimated benefit ≈190 kSEK/yr (fewer two-person night drive-outs, earlier detection of failed standbys, lower boil-water risk);
  net ≈140 kSEK/yr after running and testing costs. Payback for the alarm path alone ≈1.3 years. The BS7 unit is justified by
  obsolescence, not payback. All figures are simulation estimates.

## Actions
1. **Sara** — review the high-lift pumps' maintenance programme, starting with HLP01 and HLP03. Back to tier 3.
2. **Jocke** — install the alarm path and the BS7 RTU; set up quarterly function tests (alarm comes through, standby starts remotely);
   **document the BS7 SCADA integration, including the known workarounds, reviewed by someone else before it counts as done.**
3. **Leif and Amir** — condition check and maintenance programme review for booster pumps at stations with a single standby
   (BS2, BS3, BS5, BS6); return to tier 3 with a coordinated recommendation.
4. **Maintenance Manager and Leif** — a morning in the pump hall at BS4: Leif shows how pump 2 sounds when it is not quite right.
   Start of the knowledge capture before his retirement: on the floor, not on a form. Scheduled for next sim week; what comes out of
   it goes to a later tier 3.

## For engineering
Fill the `criticality` column in `org/assets.csv` from this decision through the register's generator (the committed file must equal a
fresh build). Booster pumps at single-standby stations stay blank until action 3 returns.
