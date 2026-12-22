# 2026-12-20: The on-call engineer (rules stand-in), what "done" means (set before the code)

- **Who:** Claude Code; the owner asked me to run the list. Design: the handoff, "On-call maintenance engineer".
- **Scope:** `src/wpc/oncall.py`. Sara and Jocke take the on-call week in turn (even sim weeks Sara, odd weeks Jocke). When a fault fully develops, the engineer on call decides how fast it is dealt with. The decision sets the repair delay in the sim (`world.run` gets an optional `repair_delay` hook; without it the sim is unchanged), is written down with its reason, and above the mandate becomes an `inbox/` item for the owner. This is a rules stand-in with a personality knob; a model-backed engineer comes later and is scored against it.
- **Mandate (config, defaults from the handoff):** decide directly: corrective work, calling in a tech, spares up to 20,000 SEK. Above that (the 38,000 SEK motor): status quo and an inbox item with the line `Above mandate: yes`; the owner's answer applies from the next night, so the job waits. Safety and water quality: always act, explain afterwards (not triggered by any fault in the current sim).
- **Personality (from the cast file, no new numbers):** Sara is bolder: a tripped pump at night with a standby behind it waits for the morning; Jocke is conservative: a trip is always handled at once. Non-tripping faults are dealt with in the next day shift by both.
- **Realism knob:** with probability 0.05 the engineer messages the owner "just so you know" even within the mandate.
- **Acceptance checks (in `tests/test_oncall.py`, all must pass):**
  1. **Rota.** Even weeks Sara, odd weeks Jocke, by the hour the fault fully developed.
  2. **Mandate.** Every job with spares above 20,000 SEK is escalated and gets an inbox item with `Above mandate: yes`; none at or below is.
  3. **Personality.** Over many night trips with a standby, Sara's share deferred to the morning is at least 0.2 above Jocke's; Jocke defers none.
  4. **Effect.** Escalated jobs wait at least 24 hours longer on average than within-mandate jobs of the same kind of trip.
  5. **Neutral hook.** A repair delay function that does the old draw gives a run identical to a run without the hook, and every earlier test still passes.
  6. **Written down.** Every decision has engineer, hour, asset, action and reason, the weekly report lists the week's decisions, and the report shows nothing the engineer could not know (no fault start times, no severities).
  7. **Fyi rate.** Over at least 500 decisions the share of "just so you know" is within 0.03 of 0.05.
  8. **Planted bad.** A decision record that calls a job above 20,000 SEK within mandate is rejected by `check_decisions`.
  9. **Night launcher.** The night run uses the on-call engineer, still passes its checks, and writes above-mandate items to its own `inbox/` that the tier 3 reminder reads.
- **Not in scope:** a model-backed engineer, production-manager joint decisions, safety or quality incidents, the owner's answers coming back.

## Amendment 2026-12-22: the safety gate (set before the code)

TLDR: Adding a safety check to the on-call rule, because this acceptance missed it: in sim week 2 a fault on a class A chlorine dosing pump was booked for the day shift on cost alone (`inbox/2026-12-22-matrix-findings-week-2.md`, item 1).

- **The gap.** The mandate above says safety and water quality are always acted on, "not triggered by any fault in the current sim". That was wrong: a dosing pump fault affects water safety, and none of the nine checks looked at the asset.
- **Rule.** A fault on a class A asset that can affect water safety (dosing pump, analyser, level transmitter, telemetry unit) is acted on now (a tech is called in, within 2 to 8 hours), at any hour, whoever is on call and whatever the spare costs. The reason is logged. Above the mandate it is not held for the owner; the engineer messages the owner afterwards. An asset without a class is not covered.
- **From sim week 3 (sim hour 336).** The night run replays the sim from week 1, so an earlier start would rewrite weeks already reported.
- **Added checks (all must pass):**
  10. **Week 2 case.** The week 2 decision (line 2 hypochlorite pump booked for the day shift) is rejected by `check_decisions` when the gate applies.
  11. **Acted on.** Every fault type on a safety asset, day or night, either engineer, is called in within 2 to 8 hours and never held for the owner, also above the mandate.
  12. **Others unchanged.** Decisions on other assets are as before.
  13. **History kept.** Before sim hour 336 every decision is as before, and the replay digests of weeks 1 and 2 do not change.
