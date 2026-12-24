# 2026-12-24: Failures reach the water, part B (chlorine), what "done" means (set before the code)

TLDR: Setting the checks for chlorine before the code, because a dosing pump that stops changes nothing in the water today; when it is built, the residual falls after a delay and recovers after the repair.

Item: `inbox/engineering/2026-12-23-failures-reach-the-water-b-chlorine.md`. Sim layer only. Every number about the plant is invented.

## Why not EPANET's own water quality (tried 2026-12-24, scratch code)
The item says to stop and say so if WNTR does not fit, before building anything of our own. It was tried on WaterCo's network for 20 days with decay switched off:
- Over the whole run EPANET's own ledger closes, to about 5e-10.
- Seen from outside, with what it shows per step, the balance is off by up to 0.07 % of a step's chlorine with 5-minute quality steps, and 0.014 % with one minute. The limit is 1e-9.
- It does not show how much has decayed, so nobody but EPANET can check it.

**Decided by the owner, 2026-12-24 ("Own small transport"):** flows and pressures still come from WNTR; a small transport of our own moves the chlorine, so that the law can check it in every step.

## The model
- **Published:** first-order decay in the bulk of the water, as in Rossman, Clark and Grayman, *Modeling Chlorine Residuals in Drinking-Water Distribution Systems*, Journal of Environmental Engineering 120(4), 1994.
  Their loss at the pipe wall is left out here, and that is a simplification. The paper itself is behind a paywall; its abstract was read, not its text.
- **Mixing:** the reservoirs are one completely mixed volume, the simplest of the mixing models EPANET offers. Water moves through a pipe in order, first in first out, and mixes completely where pipes meet.
- **Decay is taken once per time step,** after the water has moved.
- **Dose:** each line treats its share of the water. Its hypochlorite pump adds the set dose times what the pump can still deliver; nothing when it stands still. The dose follows the flow.
- **Code:** `src/wpc/transport.py` moves any one substance through any network and knows no company. The dose and the decay rate are WaterCo's, in `plant/`.

## Checks
1. **Healthy band.** With every pump healthy, for four weeks in January and four in July, the residual stays between 0.55 and 0.70 mg/L in the reservoirs and between 0.45 and 0.70 mg/L in every zone.
2. **Against the textbook.** A steady well-mixed tank gives dose / (1 + k V/Q), and a pipe gives C exp(-k V/Q). The code agrees within 1 % for both, at a 5-minute step.
3. **Half a dose on one line.** One line's hypochlorite pump at half flow: the missing share is 25 %. After ten days the residual in every zone is 23 to 27 % lower than in the healthy twin.
4. **Not at once.** One hour after it starts, no zone has lost more than 2 %; after twelve hours the loss is between a third and nine tenths of the final one.
5. **It comes back.** Ten days after the repair every zone is within 1 % of the healthy twin.
6. **It adds up.** Added = change in the water + decayed + delivered + lost with named water losses, relative error at most 1e-9 in every step and over the whole run: five seeds, 26 weeks each, with faults. A planted
   error of 1e-6 stops the run.
7. **Named losses carry it too.** Water that overflows takes its chlorine with it.
8. **A dead zone goes stale.** Behind a dead station the water stands still and its chlorine decays; no other zone changes by more than 0.1 %.
9. **Another substance, another network.** The invented network of part A with a substance that does not decay: what goes in comes out. No company name in `transport.py`.
10. **Finished weeks stay,** and the water itself is the same with and without chlorine: same supply, same pressures.
11. **The company does not see it.** No residual in the series, the report, the KPIs or the grapevine.
12. **A broken file stops the run** with a message: a pump that is not in the plant, shares that do not add up to one, a missing decay rate.
13. **Fast enough.** One sim week takes at most 1 s more than after part A.

Start week: 6, `water-2-chlorine`, the same night as part A.

## Amendment, 2026-12-24, after the first run: check 8 is not met as written
TLDR: Half of check 8 failed because the expectation was wrong, not the model; it stays on record as not met, and a check that follows from the published formula stands beside it.
- **As written:** no other zone changes by more than 0.1 % when one zone is dead. **Measured:** about 3 % lower in the others after five days. The dead zone itself goes stale as expected.
- **Why:** a dead zone takes no water, so the reservoirs turn over more slowly and lose more chlorine. With 10 % less flow, dose / (1 + k V/Q) falls by 2.5 %, and the trunk main adds a little. That is
  a real effect: one dead station makes the water weaker for everybody.
- **8b, new:** with one zone dead for ten days, the level in the reservoirs falls by what the formula says for the smaller flow, within 0.5 percentage points, and every other zone falls by at least that and
  by at most 2 points more.
The code was not changed. The first check is kept in the tests, marked as failing.
