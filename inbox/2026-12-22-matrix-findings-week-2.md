# For engineering: sim-layer findings from the sim week 2 report

From: the owner, via the consultancy (reading `reports/weekly/2027-W02.md` and `reports/kpi/2027-W02.md` on the `reports` branch).
These are Matrix items. The company side of item 1 comes as a separate decision.

## 1. On-call logic ignores the safety gate — fix
- `src/wpc/oncall.py` decides on cost only (`spares > MANDATE_SEK`). It never looks at criticality class or the kind of fault.
- Week 2: WC1-PL-L2-DOS02 (line 2 hypochlorite dosing, class A) had low flow and high differential pressure; on-call booked it for the
  day shift ("the pump still runs"). All three on-call decisions that week read the same, regardless of asset.
- The handoff's mandate says: safety and quality are acted on first and explained afterwards. Build that: a fault on a class A asset
  that can affect water safety (dosing, analysers, level transmitters, station telemetry) is acted on now, whatever the cost; log the
  reason.
- Add the check to `check_decisions` and a test that fails on the week 2 case. Record the gap in `decisions/2026-12-20-oncall-acceptance.md`
  as a dated amendment (the acceptance missed it), not an in-place edit.
- Log it both ways: `JOURNAL.md` (what the code did) and `docs/chronicle.md` marked *(sim incident)*.

**Engineering, 2026-12-22:** items 1-5 done, nothing open here. Item 1 applies from sim week 3; the answer to item 2 is in `JOURNAL.md` only.

## 2. Viktor's work order (WO-00008) — check against the truth
- Text: "low flow and high differential pressure on line 2 hypochlorite dosing pump; worn mechanical seal; replaced the mechanical seal
  and checked the shaft sleeve." Viktor has the highest `ai_trust` in the cast.
- Check the truth: was the cause a worn mechanical seal? Was the text written by the Copilot stand-in, and did it flag the completion
  as possibly invented, as the handoff asks? Write the answer to `JOURNAL.md` only. The company does not learn it; Maria's check is a
  story event, and the truth waits for the director's cut.

## 3. The KPI file looks like a duplicated table — presentation bug
- The night writes two tables, "Log as written" and "With the local Copilot". `reportspush.public_text` keeps only `# ` headings and
  drops the `## ` subheadings, so the public file shows two unlabelled tables with different spares costs (300 vs 6,050 SEK).
- Fix: let `## ` headings through the filter. (The gap itself is worth keeping: the Copilot arm records far more spares than the log as
  written. Whether that is closer to the truth is a Matrix question, see item 2.)

## 4. MTTR shows "n/a" — definition, and a truth leak
- `kpi.compute` measures MTTR only over trips (`fail_h` not None). Week 2 had corrective jobs but no trips, so n/a is correct by that
  definition.
- But the "from the log" MTTR is `logged_h − truth fail_h`: it uses the truth's failure time. That is a leak of truth into a log metric.
  The log has one time field (the owner chose no reported/started/finished split), so a log-only MTTR cannot be computed. Show it
  honestly: "not measurable from the log yet (one time field)". That is a company finding for the strategy and targets workshop, not
  something to patch over.
- Add a test that no "from the log" figure reads a truth field.

## 5. Walkdown
- `wpc/walkdown.py` exists and the report is due in sim week 3, run by hand. The owner confirms the walkdown is under way: from now on,
  the shift report carries one line while it runs ("walkdown under way, report in week 3"), so the company story shows it.

Each fix: one logical change per commit, tests green, acceptance set before the code where it is new.
