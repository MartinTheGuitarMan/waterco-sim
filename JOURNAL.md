# Journal

## 2026-10-25: repo built
**Why.** The owner: the next experiment after Skylink Station, generic and clean-room, starting from tank levels only.
**Done.** Scaffold, README with the plant and the question, rules (`CLAUDE.md`), first design notes. No criteria, code or numbers.
**Decision.** Experiment not started; the pre-registration is the first step when it starts.

## 2026-10-25: the company (story only)
**Why.** The owner: run it as a fictional utility, "Water Plant Co", and think of a fleet. **Done.** README story and roles, fleet as
the last backlog arm and design note. **Decision.** One plant first; still not started.

## 2026-10-25: renamed to Water Plant Co
**Why.** The owner: the company is the experiment; virtual pump sensors are its first method. **Done.** Repo, package (`wpc`) and
texts renamed. **Decision.** Still not started.

## 2026-10-25: the loop is switched on
**Owner.** "Go": a scheduled daily pass at 09:00 on the day host; compute on the night host in daytime; the night-host checkout and
one uv package install there are approved. **Next pass.** Write the pre-registration only, commit it, stop.

## 2026-10-29: pre-registration for study 1 (Pass 1 of 21)
**Why.** The loop's first step: criteria before code. No journal entry from 2026-10-26 to 10-28, so this is the first pass that ran.
**Result.** `docs/success-criteria.md` committed on its own (7da494b): plant (two tanks, two alternating pumps with hidden swaps,
pump and system curves), wear as flow loss at equal head (5/10/20 %, 3- or 14-day ramp, one pump), demand, leaks and demand growth
as nuisances, level-sensor faults (half the scenarios get one in the reference window); arms (a) online-adaptive, (b) frozen checked
reference per pump, (b-unchecked), (c) pump vs pump; metrics M1-M6; criteria C1-C4; fixed verdict wording; hypotheses H1-H8.
Dev seeds 1-5, locked seeds 101-115 (not run).
**Read honestly.** The pass rules are guesses at what an operator would accept, not derived from anything; they now bind. Arm
parameters stay tunable on dev seeds until a freeze amendment, which also names the primary arm.
**Decision.** Stop here as the loop says. Next pass: night-host plumbing.

Pass 2026-10-29: no finding (pre-registration only). Open ideas: 4

## 2026-10-29: night fallback added to the plumbing requirements
**Why.** Skylink's night host idled three nights (10-26 to 10-28) because no pass ran. The owner accepts that the day host is often off.
**Done.** Backlog item 2 and `docs/design.md` now require a default queue (dev seeds only, commit recorded, empty until the simulator
exists) and missed-pass notes by the next pass. Docs only; nothing built, night host untouched.
**Decision.** Build it with the plumbing.


## 2026-10-30: night-host plumbing (Pass 2 of 21)
**Why.** First open backlog item; nothing can run on the night host without it.
**Result.** `wpc.night` works through `config/queue.txt`, then `config/default-queue.txt`: 07:00-22:00, 30 minutes of compute a day
(counted across starts), refuses while a Skylink job runs, logs every start in `runs/night-log.tsv` with its commit. A locked seed is
an error in the default queue, and in the queue unless `--allow-locked` is given (verdict step only). `wpc.missed` compares journal
pass dates with the log. `scripts/night-sync.sh` does setup, status, push, run, pull. 28 tests green on the day host. Checkout created on
the night host (95 MB, packages installed with uv, as approved); smoke run logged "nothing queued, fallback empty" at b523d8f.
Skylink's checkout was not touched. Free disk on the night host: 13 GB.
**Read honestly.** The tests prove the rules with a fake clock and fake Skylink check; on the night host only the idle path has run,
so the real pgrep guard, a real cut and the budget have not been seen live. **The fallback is not automatic yet**: nothing on the night
host starts the runner, because a timer there is outside the approval (checkout and packages only). Until the owner says yes, a
missed pass still means an idle day, which is what the requirement was meant to stop. Skylink's own `busy` pattern over ssh may match
its own shell line (no brackets); not checked and not touched, noted for its owner.
**Decision.** Item done apart from the timer, which goes to the owner. Not built around. Next pass: simulator.

Pass 2026-10-30: finding: the fallback cannot start itself without a timer on the night host, which needs the owner's yes. Open ideas: 3


## 2026-10-31: simulator (Pass 3 of 21)
**Why.** First open backlog item; the analysis needs level logs and truth to score against.
**Result.** `wpc.sim` builds section 1 of the pre-registration: `levels.npz` holds only the two logged series and the two areas,
`truth.json` the rest. 56 tests green on the day host. Dev seeds 1-5 ran on the night host at 72ca6ea through the real runner (mode
fallback, 34 s logged in all, nice'd, inside the window): 60 scenarios, no voids, water balance error at most 2.5e-13, swap share
5.03 %, 175-244 runs per scenario, median run 3.1 h, longest 8.0 h, reservoir 2.99-4.50 m, source 1.46-4.72 m. No locked seed used.
Flow loss at the operating point, mean at the end of each degraded run: D 5 % gives 3.6 %, D 10 % gives 7.2 %, D 20 % gives 15.3 %.
**Read honestly.** The real signal is about three quarters of D, so the 5 % probe is only 3.6 %, close to the 3 % flow-error target
(C4): H4's "5 % detected in < 50 %" looks likely, but that is a read of the arithmetic, not a measurement. The source tank swings
up to 3 m, which moves the lift by more than the 5 % signal, so the lift correction is essential, not a refinement. The share of
scenarios with a forced fault came out at 20 of 30 on the dev seeds (p = 0.5); chance, but the dev set has more of them than the
locked set should. These numbers check that the simulator behaves; they say nothing yet about detection. The runner has now done
real work on the night host, but the Skylink refusal and a budget cut are still unseen live.
Choices the pre-registration left open (no threshold touched, nothing the analysis sees): each condition has its own draws rather
than sharing a plant across a seed; treatment inflow base = mean demand, gain 80 m³/h per m, limit 250 m³/h, rate 60 m³/h per hour;
the daily shape's knots and a midday dip of 0.54 that gives a weekday mean of 1 (a weekend day comes out about 1 % higher); the
forced fault goes on a random sensor with a random kind; a drift's offset clears when it ends; duty alternates by start count, so a
swap does not shift it; a dry reservoir also voids a scenario. Section 0 mentions runs with both pumps, section 1.1 has one at a
time, so `both_pumps` is always false.
**Decision.** Item done. Next pass: level-only analysis on the dev seeds, front end first (run detection and per-run flow).

Pass 2026-10-31: finding: flow loss at the operating point is about three quarters of D (3.6 / 7.2 / 15.3 %), so the 5 % probe sits near the flow-error target. Open ideas: 2


## 2026-11-01: front end, run detection and per-run flow (Pass 4 of 21)
**Why.** First open backlog item, front end first.
**Result.** `wpc.frontend` cleans the levels, finds kinks in both tanks, pairs them into runs and gives flow, lift and the run checks.
`wpc.score` compares with truth; both are in the default queue. 71 tests green on the day host. Dev seeds 1-5 ran on the night host
at dffa143 and 22f8c2d (real runner, mode fallback, 151 s today, inside the window); no locked seed used. From day 14, 60 scenarios:
M1 precision 100 %, recall 99.98 % (9660 of 9662), and every run clear of faults found (8384 of 8384). M2 on accepted runs at
a 45 min fit: `q_kink` median 1.1 %, 90th percentile 2.7 %, bias 0.0 %, 1.9 % on runs with a burst; `q_source` alone 1.1 %,
`q_reservoir` alone 1.7 %; the pre-registered `q_whole` 11.1 %, bias -9.7 %. Run checks: 22.9 % accepted; failures were demand 7303,
level 764, unconfirmed 403, cross 264, length 23 (a run can fail several).
**Finding that matters.** The 30 % demand check (section 2, step 5) rejects 76 % of the runs. Counted with true pumps, so an upper
bound before attribution, only 10 % of pumps have 8 accepted runs by day 14 and 57 % by day 21, the last day allowed; with the demand
check ignored it is 100 % on both days. A pump without a reference counts every later miss, so as written about 43 % of pumps
are out of arms (b) and likely (c), and C1 at D = 20 % (90 %) looks out of reach for a reason unrelated to the study's question.
The check protected the whole-run formula from demand moving during a run; the kink estimate barely needs that protection.
**Read honestly.** The strong M1 and M2 are on a simulator whose demand is smooth by construction (cosine knots, 1 h noise), and the
kink method benefits directly from that; a real plant could be less kind. M2 covers accepted runs only, so it says nothing about the
rejected 77 %. Twins share their first weeks, so 60 scenarios are about 30 independent ones. The window was chosen on these same seeds
(1.4 % at 30 min, 1.1 % at 45, 1.2 % at 60). The selection explanation is measured, not assumed: interpolated demand sits 8.1 % of the
flow below true demand, out of the -9.7 % bias; the remaining 1.6 % is not explained. The 43 % is a count of runs, not a measured
detection rate; no arm exists yet. Sensor step faults are only spliced when both sides are in the log. H2 holds for `q_kink` but its
second half does not: burst runs are not clearly the worst. H1's "stuck and dropout cause most misses" cannot be judged from 2 misses.
**Process slip.** dffa143 was committed with one test failing (the default-queue test, out of date after an intended change), because
my command did not stop on the failure. Fixed in fbcf646, which was not on the night host for the first run; the failing test touched
no running code, and 22f8c2d includes the fix. Later commits were gated on a green run.
**Decision.** Amendment committed: Q̂ from the kinks (allowed, no threshold touched). The 30 % check is a pre-registered number, so it
stays as written and goes to the owner; not relabelled or worked around. Next pass: pump attribution, then the reference.

Pass 2026-11-01: finding: the pre-registered 30 % demand check leaves about 43 % of pumps without a reference by day 21, and the whole-run flow formula is 11 % off for a selection reason; kink flow is 1.1 %. Open ideas: 2


## 2026-11-02: pump attribution, M3 (Pass 5 of 21)
TLDR: Built pump attribution from flow and turn order, because the per-pump reference needs it; M3 is 94.0 %, just under the 95 % target.
**Why.** First open backlog item. No answer from the owner on the 30 % demand check, so it stands as written.
**Result.** `wpc.attribute`: alternation, a hidden swap called when a run's lift-corrected flow fits the other pump's last 6 runs, and
causal labels. 79 tests green on the day host at 3c1e729. Dev seeds 1-5 on the night host (real runner, mode fallback, 383 s today over
four commits, inside the window); no locked seed used. M1 and M2 unchanged. M3 from day 14: **94.0 %** (9101 of 9680), days 1-14:
94.2 % (2626 of 2788), target 95 % (C4). Errors: 371 hidden swaps, 164 other, 44 on worn runs. 112 of 483 hidden swaps found (23 %).
44 of 60 scenarios have pumps within 2 %: mean M3 95.5 %, against 90.8 % for the 16 others.
**Read honestly.** Plain alternation would score about 95 % with no lost step, so the correction has not shown it adds anything
overall, though I did not run alternation alone and that figure is arithmetic. H3's "nearly all errors are hidden swaps" fails: 64 % are. The
wider pairs' 90.8 % is partly the one lost run below (it falls in a 2.4 % pair) and false swaps are not separated from it. Both
M3 numbers come from scenarios that share a seed and early weeks. What M3 costs the arms is unknown until they exist.
**Lost run.** One true run (seed 1, day 42, in two scenarios) is missed and the turns stay shifted after it: 57 % M3 in those two.
It is the largest single error. No repair is in the code. Tried and dropped: a reservoir climb between runs (never fired, largest
climb 3 cm, cause of the hiding not established); flip rules (four mismatches: 93.0 %, worst 39.6 %; summed evidence: 89.8 %), which fire on
healthy or worn scenarios. The first flip rule passed its hand-made test and failed on the dev seeds. These comparisons are not one
change at a time: the 93.0 % version also kept called swaps in the history, and the 89.8 % version was the commit with the failing test.
**Process slip, second time.** 9e76bcc was committed and sent to the night host with one test failing (which one was not read before moving on), because `pytest | tail` hides the
exit code. Same cause as pass 4; that entry's "later commits were gated" did not fix the method. 9e76bcc ran on dev seeds only and its
numbers are the 89.8 % above. Fixed in 3c1e729; gating now reads pytest's exit code, and `docs/daily-loop.md` says so.
**Decision.** Item done with M3 under the soft target; no verdict depends on C4 alone. Amendment committed for the recent-run signature.
Next pass: the frozen checked reference, then arm (b). That will show what the demand check and M3 actually cost.

Pass 2026-11-02: finding: attribution reaches 94.0 %, and one lost run shifts the labels for the rest of a scenario with no safe repair yet. Open ideas: 2


## 2026-11-03: arm (b), frozen checked reference, scored on dev seeds (Pass 6 of 21)
TLDR: Built arm (b) and its unchecked twin and scored them on dev seeds, because the arms answer the study's question; the 30 % demand check as written cuts arm (b) detection to under half.
**Why.** First open backlog item: the frozen checked reference, then arm (b). No answer from the owner on the 30 % demand check, so it stands as written.
**Result.** `wpc.reference`: per pump (attributed labels), accepted runs in days 1-14, extended day by day to day 21 until 8; Q_ref = q0 +
slope × lift, the slope shared by both pumps; deficit 1 − Q̂/Q_ref on usable runs after the window; an alarm episode while the median of
the pump's last N deficits is over T. (b-unchecked) takes every run with a flow and a lift in the window. `wpc.armscore` scores M4, M5 and
M6 over T ∈ {3, 4, 5, 6 %} × N ∈ {3, 5, 9}. 88 tests green on the day host at 9653251. Dev seeds 1-5 on the night host (real runner, mode
fallback, about 100 s today, inside the window; the pool also ran there); no locked seed used. 30 degraded runs, 5 per condition.
At T = 5 %, N = 5: arm (b) has a reference for 53 % of pumps; detection 2/5 at D 20 % fast, 1/5 at D 20 % slow, 2/5 and 4/5 at D 10 %;
false alarms 0.06 per pump-month; 13 of 30 detected, and 15 of the 17 misses are a worn pump with no reference. (b-unchecked), same
setting: every pump has a reference at day 14; detection 5/5 in all four D ≥ 10 % conditions, median delay 2.7 and 6.7 days at D 20 %,
3.6 and 8.9 at D 10 %; false alarms 0.09 per pump-month; right pump 100 %. M6 (b) 16 against (b-unchecked) 17 at that setting.
**Read honestly.** The 30 % demand check, not the method, decides arm (b): its misses are almost all pumps it never gave a reference,
which the 2026-11-01 count predicted (43 % without one). With the check off in the window, the same deficit and alarm meet C1's numbers
on dev seeds, but 5 runs per condition give Wilson intervals of about 0.57-1 for 5/5, the grid was chosen and read on the same seeds, and
twins share their first weeks. C3 as worded counts misses, so a check that withholds references scores worse than no check (16 vs 17
here, 65 vs 79 at 3 %/3): it cannot pass while the demand check removes half the references. Runs that failed only the demand check still
count after the window (arm choice). Label mapping to true pumps uses truth, in the scorer only. Arms (a) and (c) do not exist yet.
**Decision.** Item done for (b). No threshold touched; the demand check stands until the owner answers, and is now the main question.
Next pass: arm (c), then arm (a), then the freeze amendment (primary arm and alarm settings) on dev seeds.

Pass 2026-11-03: finding: as pre-registered, arm (b) detects 13 of 30 dev wear runs because the 30 % demand check leaves 47 % of pumps without a reference; without the check in the window it detects every D ≥ 10 % run at 0.09 false alarms per pump-month. Open ideas: 2


## 2026-11-04: arm (c), pump vs pump, scored on dev seeds (Pass 7 of 21)
TLDR: Built arm (c) and scored it on dev seeds, because it is the next open arm; it has almost no false alarms but detects fewer wear runs than arm (b), as the demand check still starves it of references.
**Why.** First open backlog item: arm (c), then arm (a), then the freeze amendment. No missed passes. No answer from the owner on the 30 % demand check, so it stands.
**Result.** `reference.relative_alarms`: the median of each pump's last N lift-corrected deficits against the other pump's; the alarm names the pump
whose deficit is over the other's by more than T. Read only when both pumps have equally many runs after their windows (the first version raised a
one-run false alarm when a shift hit the pump that runs first; the test caught it). Same checked reference as arm (b). 89 tests green on the day host at e14c705.
Dev seeds 1-5 on the night host, fallback queue, about 20 s, daytime; no locked seed used. At T = 5 %, N = 5: (c) detects 8/30 (b: 13/30),
0.01 false alarms per pump-month (b: 0.06), 0 false alarms in scenarios with a leak or growth (b: 2), right pump 100 %, M6 14 (b: 16). At T = 3 %, N = 5:
(c) 10/30, 0.17 per pump-month, 1 with leak or growth; (b) 15/30, 0.56, 22.
**Read honestly.** The difference between pumps cancels what hits both (leak, growth), which is why (c) is quiet; the same cancelling costs it
detection, since it only fires when the worn pump is also checked against a healthy one with a reference. Both pumps need a reference, so (c) inherits the demand-check
problem twice (53 % per pump, so fewer pairs). H5 (fewer false alarms, similar detection) holds for false alarms and fails for detection on these 5 seeds.
Per-condition counts are 5 runs; the grid is read on the seeds it was chosen on. (c) was run only with the checked reference; (c) on the unchecked reference is not run.
**Decision.** Item done. No threshold touched. Next pass: arm (a), then the freeze amendment (primary arm and settings) on dev seeds. Whether (c) should use a reference built without the demand check is part of that amendment's question.

Pass 2026-11-04: finding: arm (c) is nearly silent on healthy and leak/growth scenarios (0.01 false alarms per pump-month) but detects 8 of 30 dev wear runs against arm (b)'s 13. Open ideas: 2


## 2026-11-05: arm (a), online-adaptive fill time, scored on dev seeds (Pass 8 of 21)
TLDR: Built arm (a) and scored it on dev seeds, because it is the next open arm; fill time follows demand, so the arm either alarms all the time or sees wear no better than noise.
**Why.** First open backlog item: arm (a), then the freeze amendment. No missed passes. No answer from the owner on the 30 % demand check, so it stands.
**Result.** `wpc.adaptive`: per two-tank-confirmed run, fill time (stop minus start) over an EWMA baseline taken before the run (alpha 0.03 or 0.1);
alarm when the median of the latest N deviations is over T; plant-level, no attribution, no checks, scored from day 14 over 2 pumps' time.
`armscore.judge_plant` scores it (any alarm after onset detects). 93 tests green on the day host. Dev seeds 1-5 on the night host (fallback queue, about 5 s a seed,
daytime, twice: the grid was widened after the first look); no locked seed used. At alpha 0.1, N = 9: T = 15 %: 1.73 false alarms per pump-month, detection 5/5 in every condition;
T = 25 %: 0.19 false per pump-month, 36 false alarms in leak or growth scenarios, detection 0.4-0.8 per condition, D 5 % about as often as D 20 %, median delays 4-31 days;
T = 40 %: 0.00 false, detection 0 (N = 9) or 0.2-0.4 (N = 5).
**Read honestly.** Fill time moves with demand, so no setting gives low false alarms and wear detection together: where it detects, it detects D 5 % as well as D 20 %, so it is
reacting to demand and leaks, not to wear. H6's two parts (< 40 % of slow 10 % ramps, > 1 false alarm per pump-month with leak or growth) are met at different settings, never at the
same one, so H6 is not cleanly shown either way on these seeds; it was designed as a trap and the trap is real, but a plant-level "any alarm after onset" rule flatters it when it
alarms constantly. For C2 the fair comparison is a setting with false alarms near the primary arm's (about 0.2 per pump-month): arm (a) 0.4-0.8 detection against arm (b-unchecked)
5/5, so the 20-point gap holds on dev seeds; with arm (b) as written (the demand check) the gap does not. 5 runs per condition, grid read on the seeds it was chosen on.
**Decision.** Item done. No threshold touched. Next pass: the freeze amendment (primary arm, alarm settings, and the demand-check question for (b) and (c)) on dev seeds.

Pass 2026-11-05: finding: arm (a) cannot separate wear from demand: its alarms are either constant (>1.7 false per pump-month) or, at 25 %, weakly tied to wear size (D 5 % detected about as often as D 20 %). Open ideas: 1


## 2026-11-06: freeze amendment (Pass 9 of 21)
TLDR: Froze the arm settings and named arm (b) primary on dev-seed numbers, because the verdict step needs fixed settings before any locked seed; no pass rule changed.
**Why.** First open backlog item: the freeze amendment. No missed passes. No answer from the owner on the 30 % demand check, so it stands as written.
**Result.** Amendment 2026-11-06 in `docs/success-criteria.md` (commit 01ca5de): primary (b), T = 5 %, N = 5; (c) T 5 %, N 5; (a) alpha 0.1, N 9, T 25 %; (b-unchecked) same as (b). Read from the existing dev pool; no new run, no code, no locked seed.
**Read honestly.** With the demand check as written, (b) detects 13/30 on dev seeds; C1's D = 20 % bar of 90 % is out of reach, so "not shown" is the likely verdict. This is stated in the amendment in advance. The settings were read on the seeds they were chosen on.
**Decision.** Item done. Next pass: the verdict step (locked seeds once, `reports/verdict-study1.md`, README answer), unless the owner answers the demand-check question first, which needs its own amendment before.

Pass 2026-11-06: finding: freeze set; arm (b) primary at 5 %/5, expected to end "not shown" unless the demand check changes. Open ideas: 1


## 2026-11-07: verdict on the locked seeds (Pass 10 of 21)
TLDR: Ran the pre-registered pass rule once on locked seeds 101-115 and wrote the verdict, because the arms were frozen on 2026-11-06; the answer is "not shown".
**Why.** First open backlog item: the verdict. No missed passes. No answer from the owner on the 30 % demand check, so it stood as written and no amendment was made.
**LOCKED RUN LOG.** 2026-11-07 09:09 on the night host, commit c25287a, queue `lock-sim-101..115`, `lock-fe-101..115`, `lock-arms-101..115`, all 45 items ok, about 4 minutes of compute, daytime, no Skylink job. Each locked seed was run once; nothing re-run, nothing tuned. Code: `wpc.verdict` (commit 64978c0, tested on hand-made rows and smoke-run on dev seeds before the locked run).
**Result.** `reports/verdict-study1.md`. Primary arm (b), 5 %/5: D 20 % detection 19/30 = 63 % (bar 90 %), median delay 2.7 d (bar 7); D 10 % 14/30 = 47 % (bar 70 %), 8.0 d (bar 14); false alarms 0.01 per pump-month (bar 0.5), right pump 100 % (bar 90 %). C1 fails on both detection rates: verdict "not shown" (not "no": other arms exceed 50 % at D 20 %).
C2 fails: slow ramps D >= 10 %, (b) beats (a) by 17 points (bar 20). C3 fails: M6 27 for (b) against 14 for (b-unchecked). C4: M1 100 %/100 %, M2 1.1 %, M3 95 % (target 98 % for M1 met; M3 target 95 % met).
Secondary arms: (b-unchecked) 100 % at D 20 % and D 10 %, 60 % at 5 %, 0.02 false per pump-month; (c) 27 % and 23 %; (a) 43 % and 37 %, 0.13 false.
**Read honestly.** The method works and the check is what fails: with the demand check as written the reference starves half the pumps, and every miss is a pump with no reference. Without the check the same method gets 100 % on 60 runs, which the dev seeds (5/5) predicted, now on seeds that were never tuned. C3 fails the other way round from its intent: the check withholds references, so it scores worse than no check. The verdict wording stays "not shown" because the pre-registered primary arm is (b) with the check. A follow-up study with the demand check relaxed or replaced would need its own pre-registration and the owner's go.
**Decision.** Verdict written, README states the answer. No threshold, rule or hypothesis changed. Next pass: confirm `no finding` to close the definition of done, then stop.

Pass 2026-11-07: finding: verdict "not shown" on locked seeds: arm (b) detects 63 % of 20 % wear and 47 % of 10 % wear (bars 90 and 70) because the 30 % demand check starves the reference; without the check, 100 %. Open ideas: 0



## 2026-11-14: study 1b pre-registration drafted (owner session, no pass)
TLDR: Drafted the pre-registration of follow-up study 1b (light reference check, new seeds), because the owner disliked study 1's ambiguous result and said to draft it; nothing is run and nothing is approved.
**Why.** Study 1's verdict is "not shown": the 30 % demand check starved half the pumps of a reference, while the unchecked arm found 100 %. The unchecked arm was not the registered primary, so it cannot be claimed; a new study with its own criteria and new seeds can test the light check.
**Result.** `docs/success-criteria-1b.md` on branch `study-1b` (not merged, no push): one change (the check keeps level sanity, two-tank confirmation and the 15 % flow cross-check; drops the 30 % demand band and the length range), arms b-light (primary), b and b-unchecked (reference), study 1's bars unchanged, kill rule, C5 for the causal claim, predictions with numbers, dev seeds 21-25, locked seeds 201-230 (30), one locked run.
**Read honestly.** The dev evidence is a bound from existing counts (the light check admits at least 85 % of runs; 764 + 403 + 264 failures of 9660), not a measure. The idea came from study 1's locked results, which is why none of its seeds may count. No simulation, scoring or seed was run or read; study 1's verdict is unchanged.
**Decision.** Waiting for the owner's approval and answers to the 3 open questions in section 9. Nothing built until then.


## 2026-11-14: study 1b built and smoke-run on dev seeds 21-25 (build session, no pass)
TLDR: Built the light reference check, the b_light arm and the study 1b verdict code, and smoke-ran them on dev seeds 21-25 only, because the approved criteria require code and a smoke before any locked seed; the smoke ran clean and no locked seed was touched.
**Why.** Study 1b was approved today ("Approve Water Plant Co"); its section "What happens on approval" asks for steps 2 and 3: build with tests, then a dev-seed smoke. Study 1's verdict ("not shown") is unchanged.
**Built (branch `build-1b`, four commits plus this one, no push).** `reference.in_reference(run, "light")` accepts a run if none of `level`, `unconfirmed`, `cross` failed (the demand band and length range are not read); `frontend.failed_checks` and every constant are untouched. `armscore.ARMS["b_light"]`, alarms as arm (b). `verdict.decide_1b` / `report_1b` / `--study 1b` (C1b, C5, C6, kill rule, M7; `--smoke` labels a dev report as not a verdict). `wpc.night` accepts dev 21-25 and locked 201-230 (locked still needs `--allow-locked`). 116 tests green.
**Tests.** Planted spike, stuck sensor, dropout and cross-check failures are rejected by the light check; planted demand bursts and a demand step inside a run are accepted (and rejected by the full check). Regression: (b), (b-unchecked), (c), (a) on dev seeds 1-5, all 240 arm cells, are byte-identical between unmodified main and this branch on one machine; against the stored night-host files they match except 8 b_unchecked cells whose fitted slope differs in the 14th digit (the night host's numeric library). That difference is identical on main, so it is not from this change; the stored-file test therefore compares floats to 1e-9.
**Smoke.** 2026-11-14 19:05 on the night host, branch build-1b at a69cb14, queue `dev-sim/fe/arms-21..25`, 15 items ok, about 5 s a seed for arms, daytime, no Skylink job; the night host's checkout is now on `build-1b`. Dev seeds 21-25, 10 degraded runs per D level: b_light 10/10 at D 20 % (4.7 d), 10/10 at D 10 % (6.3 d), 4/10 at D 5 %, 0.01 false alarms per pump-month, right pump 100 %, reference for 100 % of pumps (M7); b 4/10, 7/10, 3/10, M7 53 %; b_unchecked 10/10, 10/10, 5/10, M7 100 %. M6: 2, 3, 2 over 18 forced-fault scenarios.
**Read honestly.** Predictions: P1 hit (100 % against 95 %); P2 hit at D 20 and 10, D 5 % at 40 % is at the bottom of its range (n = 10); P3 hit; P4 hit; P5 missed for b (40 % at D 20, below 55-70; 70 % at D 10, above 40-55), with 10 runs per level the intervals are wide; P8's direction holds (b_light's M6 is no better than b_unchecked's, so C6 would not pass) but its size is not comparable at 5 seeds. No constant or bar was touched; no bug found. Dev seeds prove nothing for the verdict; the verdict-code line printed "Yes" on them only as a smoke.
**Decision.** Item done. Next, only with the owner's go after seeing the smoke: one locked run of seeds 201-230 (queue the 90 items, `--allow-locked`, merge `build-1b` into main with an `Approved-by`, push the code to the night host, log commit, queue and time here, then `reports/verdict-study1b.md` and the README).


## 2026-11-14: study 1b locked run and verdict (build session)
TLDR: Ran the pre-registered rule once on locked seeds 201-230 and wrote the verdict, because the owner said "Run locked 1b"; the answer is "Yes with a light check", and study 1's verdict "not shown" stands unchanged.
**LOCKED RUN LOG.** 2026-11-14 19:24 on the night host, commit 0aa4cad (main, merge 2215329), queue `lock-sim/fe/arms-201..230`, run with `--allow-locked`, all 90 items ok, about 10 minutes of compute (601 s), daytime, no Skylink job. Each locked seed run once; nothing re-run, nothing tuned. A first start attempt was blocked by the permission system before anything ran; no locked output existed before this run.
**Result.** `reports/verdict-study1b.md`. b-light: D 20 % 60/60 (Wilson 0.94-1.00, median delay 4.4 d), D 10 % 60/60 (7.6 d), D 5 % 39/60, false alarms 0.03 per pump-month, right pump 100 %: C1b passes. Kill rule not triggered. C5 supported (b-light minus b = 48 points at D 20 %). C6 fails: M6 47 (b-light) against 33 (b-unchecked), 78 (b). M7: b-light 100 %, b 54 %, b-unchecked 100 %. C4b: M1 100 %/100 %, M2 1.2 %, M3 94 % (target 95 %, missed by one point; soft, not part of the verdict).
**Read honestly.** Predictions that missed: P5 (b at D 20 % was 52 %, below 55-70 %); P8 (M6 b 78 against about 55, b-light 47 against 25-40; C6's direction was right, size not); detection was higher than predicted (100 % against 93 % and 90 %). The light check lets a few faulty references in (M6 47 against 33), which the kill rule's bars absorb but which is why C6 fails. 100 % on 60 runs per level is on simulated sensors of one invented plant, with the arm settings tuned on study 1's dev seeds. Study 1b does not overturn study 1's verdict.
**Decision.** Study 1b done. No threshold, rule or prediction changed. Night host's checkout is on main at 0aa4cad. Not pushed; no remote.


## 2026-12-22: on-call safety gate (build session, sim incident)
TLDR: Added a safety gate to the on-call rule, because in sim week 2 it booked a class A chlorine dosing pump fault for the day shift on cost alone; from sim week 3 such a fault is acted on at once.
**What the code did.** `oncall.py` looked at spare cost, trip or no trip, and standby. It never looked at criticality, and none of its nine acceptance checks did either.
**Built.** Class A dosing pumps, analysers, level transmitters and telemetry units: a tech is called in within 2 to 8 hours, never held for the owner; above the mandate the engineer messages the owner afterwards. Checks 10-13 in the amendment of `decisions/2026-12-20-oncall-acceptance.md`, committed before the code.
**Read honestly.** The gate starts at sim hour 336 because the night run replays from week 1; replay digests of weeks 1 and 2 are unchanged. The night host must have this code before it runs week 3, or week 3 is run under the old rule and a later update would rewrite it. Only pumps get faults in the sim, so today the gate only acts on dosing pumps. Analysers have no criticality class in the register, so the gate would not cover one.


## 2026-12-22: week 2 findings 2-5 (build session)
TLDR: Checked Viktor's work order against the truth and fixed the KPI, dashboard and shift report findings, because the owner's week 2 reading showed them; all four are closed, and one of them had also put a wrong cost on the dashboard.
**Finding 2, WO-00008 against the truth (Matrix only; the company does not know this).** The cause was not a worn mechanical seal. The truth is a blockage: the symptom Viktor wrote (low flow, high differential pressure) is the blockage's, and the cause and fix he wrote belong to another fault. The Copilot stand-in did not write it and was not offered: the shift report uses the log as written by people, and the Copilot arm exists only in the KPI file. So there was nothing for it to flag. The wrong cause is the log model's own human error (log quality 0.6). The debrief's belief that Copilot wrote the text is a company belief and stays one. The sim ends a fault at the repair time whatever the log says, so the pump was in fact repaired.
**Finding 4, KPIs.** The leak was wider than the MTTR: the log column also used the truth to count failures and to place a job in a week. All log figures now come from a function that is never given the truth. In week 2 the log now has 5 jobs, not 6 (one was logged in week 3), and total cost from the log would read 13,300 SEK, not the published 15,900. Published files of weeks 1 and 2 are not rewritten.
**Finding 3, and what it hid.** The subheadings are published. The dashboard had the same confusion: its card read the second table, so it showed the Copilot arm's 21,650 SEK as the log's cost.
**Finding 5.** The shift report says the walkdown is under way until its report is in the repo. The dashboard now waits for the same report; it would otherwise have shown the walkdown's numbers after tonight's run.
**Not done.** The walkdown report itself is run by hand in sim week 3.


## 2026-12-22: engineering pickup (build session)
TLDR: Built the rules that let engineering find its own work and check a branch before it leaves the machine, because the owner asked for more automation; nothing is scheduled and nothing can push yet.
**Built (branch `eng/pickup`).** `inbox/engineering/` with its format, `docs/engineering-pass.md`, `wpc.pickup next` (what to build) and `wpc.pickup guard` (may it leave), checks set first in `decisions/2026-12-22-engineering-pickup-acceptance.md`.
**Read honestly.** The guard refuses this very branch, because it touches the guard itself; that is by design, and the owner reads it instead. The guard catches mistakes, not a hostile session.
**Decision.** Waits for the owner: merge, a standing OK to push `eng/*`, branch protection on GitHub, and the schedule.


## 2026-12-22: dated changes (build session)
TLDR: Built one list of what changes in the sim and from which week, because the matrix core goes live step by step and must never rewrite a reported week.
**Built.** `decisions/dated-changes.csv`, `wpc.changes`, and a refusal in the night run; the on-call safety rule moved onto the list. Checks first, in `decisions/2026-12-22-dated-changes-acceptance.md`.
**Result.** Replay digests of sim weeks 1, 2 and 3 are the same as before (seed 11).
**Read honestly.** A test caught that the refusal would have ended as a normal skip, because its message holds the word "already" and the launcher looks for that word; it now ends as an error. The first night has no memory of the list, so that one night accepts it as it stands.
**Decision.** Next is the company's facts out of the code, then matrix core step 1.


## 2026-12-22: company facts out of the code (build session)
TLDR: Moved WaterCo's own facts into two files the maintenance manager can edit, because the owner decided the sim's code holds no company facts; nothing in the story changed.
**Built.** `org/how-we-work.csv` and `org/crew.csv`, read by `wpc.company`; a new value is a new line with a later week. The night refuses a file that would change a finished week.
**Result.** Same history: the replay digests of sim weeks 1 to 3 and all their report files are byte for byte the same.
**Read honestly.** Only what the item listed, plus who takes which kind of job and who walked the plant. `org/characters.md` and `org/criticality.csv` are company files too, but an edit there still changes finished weeks.
One line in the incident texts lost a name ("a tech caught it").
**Decision.** Matrix core step 1 next.


## 2026-12-22: matrix core step 1, pumps age and PM works (build session)
TLDR: Pumps now wear with age and a preventive job takes age off, because until now PM did nothing to the pump and MTBF was an input.
**Built.** `wpc.core`, `ontology/sim.yaml` with its check, start week 4 on the list of dated changes. Checks first, in `decisions/matrix-core-step-1-acceptance.md`; all passed at the first run and nothing was tuned after they were set.
**Result.** Core alone, 34 pumps, 5 years, 10 seeds: 91 failures a year with PM every 90 days, 135 without, more in 10 of 10 seeds. Cutting PM saves 41 ± 3 crew hours in the first quarter;
in years 4 and 5 it costs 20 ± 16 hours a year instead. In the limit the rate is today's 4.25 per pump-year within 5 %. One pump over 1,500 days: 7.74 failures here, 7.72 with surpyval, the library under RePyability.
Replay digests and report files of sim weeks 1 to 3 are the same.
**Read honestly.** The parameters were picked so that a 90-day PM is worth having, so this shows what the core can do, not what pumps do. A 15 % share of badly done jobs is a guess.
Source 4 (Kijima 1989) and source 5 (Doyen and Gaudoin 2006) are not open in full. Read instead: their abstracts, and Lindqvist's review (arXiv 0708.0362), which gives Kijima's model II as a factor times the age just before the repair. That is what is built.
The independent check needs `surpyval`, which is not a dependency: `uv run --with surpyval pytest tests/test_core.py -k test_8`.
**Decision.** Step 2 next.


## 2026-12-22: matrix core step 2, defects can be noticed (build session)
TLDR: People can now see a defect before it fails and an early repair is cheaper, because until now every fault ran its full course.
**Built.** Rounds, sights, reports and false reports in `wpc.core`, signs in `ontology/sim.yaml`, the rounds of the day in `org/how-we-work.csv`. Checks first, in `decisions/matrix-core-step-2-acceptance.md`.
**Result.** All checks pass, nothing tuned. The numbers are in the pull request. Sim weeks 1 to 3 are unchanged.
**Read honestly.** Check 2c was written too simply: a false report about a pump that does have a defect is not false, so the measured rate lies under 2 % of rounds and the test allows for it on the low side.
How visible each mode is, is a guess. The log still counts a false report and an early repair as a failure, since that is how WaterCo counts; the truth side does not. How to count is the company's.
**Decision.** Step 3 next.


## 2026-12-22: matrix core step 3, a real person does the work (build session)
TLDR: A job now waits until someone with the trade is at work, free and there, and how long and how well it is done depends on them, because until now the repair came first and a name was drawn afterwards.
**Built.** Jobs with states, shifts, travel, absence, other work and call-outs in `wpc.core`; true traits in `ontology/people.csv` (a proposal for the owner); `docs/design/traced-week.md` to mark. Checks first, in `decisions/matrix-core-step-3-acceptance.md`.
**Result.** All checks pass at the first run, nothing tuned. Mechanical jobs by Leif only: 7.0 hours per bearing, 6 % done badly, 86 failures a year. By Pelle only: 5.4 hours, 25 %, 93.
Jobs waiting, by quarter: full crew 0.3, 0.5, 0.6, 0.6; one tech per trade with 90 % other work 12, 32, 38, 45. Sim weeks 1 to 3 are unchanged.
**Read honestly.** With the full crew there is hardly any queue, because half a day on 34 pumps is plenty; whether half is right is the owner's to say. The traits and the travel times are guesses.
Weekends count as ordinary days for the on-call rule, as before: it can say "next day shift" on a Friday, and nobody comes until Monday.
**Decision.** Step 4 next.


## 2026-12-22: matrix core step 4, parts and waiting (build session)
TLDR: A repair now needs its part, and an empty shelf means waiting for the supplier, because until now every part was always there.
**Built.** Shelf, orders, promises and true lead times in `wpc.core`; what is kept on the shelf in `org/spares.csv`; "Waiting for parts" in the shift report. Checks first, in `decisions/matrix-core-step-4-acceptance.md`, with one amendment made after a first look at the deliveries and before any check was run.
**Result.** All checks pass. No motor on the shelf against one: 585 pump-days out of service a year against 330 (77 % more), failures 85 against 88. Sim weeks 1 to 3 are unchanged.
**Read honestly.** Parts now dominate the downtime: without step 4 it was 26 pump-days a year. Nearly all of it is motors: eight burn out a year, a new one takes 40 to 110 days, and one is kept.
With two, three and four kept (5 seeds), windings cost 148, 31 and 13 pump-days a year. The lead times and the level are both guesses, so this says how the sim behaves, not what WaterCo should buy. That is the company's to find and decide.
The failures check passed at 4.1 % against a limit of 5 %: pumps that stand still do not wear.
**Decision.** Step 5 next.


## 2026-12-22: matrix core step 5, causes that come back (build session)
TLDR: A pump can now carry a root cause that wears its new parts out twice as fast until somebody removes it, because until now every repair solved the problem for good; one check of the design, DuPont's puzzle, is not shown.
**Built.** Three causes in `ontology/sim.yaml`, how they come and go in `wpc.core`, and the graph of what truly happened in `wpc.graph` (in memory, written after the fact, never read by the core). Checks first, in `decisions/matrix-core-step-5-acceptance.md`.
**Result.** With the cause left in, the next seal defect comes after 154 days on average; with it removed, 335 (60 pairs; the check itself ran 200, every pair sooner). About 102 failures a year against 88 without causes. Sim weeks 1 to 3 are unchanged.
**Not shown: check 3, DuPont's puzzle.** A stretched crew that inspects every pump first came out better than one that does not, on both measures set in advance: over two years about 172 failures against 205, and 738 pump-days out of service against 993 (10 seeds).
Looking closer at three seeds: with inspections first, repairs fall from 84 to 50 a year, PM stops, and the jobs left open at the end go from about 60 to 135. So the work does pile up, but the measures do not see it.
Two likely reasons: a leaking or blocked pump nobody repairs cannot fail again and does not count as out of service, and a pump that stops is always repaired by call-out, however tired the crew is.
The test is kept as written and marked as failing. Nothing was tuned, and the measures were not changed after the fact.
**Read honestly.** The first run of check 5 stopped on a fault in the test (other defects had begun before they were held back); the setup was fixed, the limit was not touched. All numbers are invented, and nobody at WaterCo removes a cause on purpose yet.
**Decision.** All five steps are built. Whether call-outs should wear people out, and whether an unrepaired leak should count as downtime, goes to the owner.


## 2026-12-23: pump control as a company fact, and wear from starts (build session)
TLDR: Which pump runs is now WaterCo's to decide in its own files, and every start wears seals and windings a little, because both were added to the queue today.
**Built.** The pump rule, planned swaps and backwash times in `org/how-we-work.csv` with today's values; start weights in `ontology/sim.yaml`; `core-1-starts` on the list of dated changes, sim week 4. Checks first, in `decisions/2026-12-23-pump-control-and-starts-acceptance.md`.
**Result.** All checks pass, nothing tuned. Ten starts a day against none, per year over all pumps: seal defects 36 against 20, windings 12 against 9, blockages 43 against 45. Sim weeks 1 to 3 are unchanged.
**Read honestly.** The weights are guesses. Raw water pumps start about nine times a day in the sim and the station pumps hardly ever, so starts matter at the intake and almost nowhere else.
The standby pumps at the stations still never run; the file now says so, and it is for the company to notice. Wear from standing still is not built.
`docs/design/traced-week.md` was made again, since the physics behind it changed.
**Decision.** The queue is empty except for the company register, which is on hold.


## 2026-12-23: walkdown report (build session)
TLDR: Made the walkdown report by script, because the owner asked for it and it belongs before the criticality round; the list covered 16.3 % of the plant.
**Result.** 60 items found that were not on the list, 1 listed pump scrapped years ago, 8 without a readable year. The counts equal those written in the acceptance document on 2026-12-21.
**Read honestly.** From the merge the public pages may show the true plant's numbers. The nightly sim still runs on the starting list; how the finds enter the company's register is on hold (`inbox/engineering/2026-12-23-company-register.md`).
**Decision.** The finds are the company's to sort.


## 2026-12-24: failures reach the water, part A, stations and zones (build session)
TLDR: A booster station that stops now leaves the people behind it without water, because until now no failure there changed anything; from sim week 6, and the company cannot see it yet.
**Built.** The law that everything adds up (`wpc.balance`), the engine for flows and pressures (`wpc.water`, WNTR's EPANET 2.2), and WaterCo's invented pipe network in `plant/`, a first piece of the hidden side of the package. Checks first, in `decisions/failures-reach-the-water-acceptance.md`.
**Result.** All fourteen checks pass, no limit moved. A dead station empties its own zone and no other. One pump where two are needed still carries the July peak, but pressure falls from about 53 to 15 m. In five invented half-years with failures, two had water missing in one zone, 233 and 295 m3.
The balance closes at rounding level in every step. Sim weeks before 6 are unchanged. A sim week takes about 0.1 s more.
**What the law caught.** The first version of the engine failed the balance check: EPANET lets a trickle, about 0.0001 m3/h, through a closed pump and into a dead end. Both are now left out of the network that is solved. Nothing is adjusted afterwards.
**Read honestly.** The network, the pumps' curves and the pressure at which taps stop giving (15 m) are guesses. There is no way round a station's pumps, so a dead station means no water at all; a real one may have a bypass. The three reservoirs are still one volume.
**What the company sees.** Less water leaving the reservoirs, and the pumps' own readings. The weekly report still says 100 % delivered when a zone is dry, since that figure only asks if the reservoirs ran out. Booster pump current reads higher from week 6, because the load is now real.
**Decision.** WNTR has to be installed on the night host before the merge takes effect there. Part B, chlorine, next.


## 2026-12-24: failures reach the water, part B, chlorine (build session)
TLDR: The chlorine in the water now follows what the dosing pumps deliver, because a stopped dosing pump changed nothing before; it falls after a delay, comes back after the repair, and the company cannot see it yet.
**Built.** `wpc.transport` moves a substance with the water: one mixed reservoir volume, first in first out through the pipes, first-order decay. Dose and decay are in `plant/`. From sim week 6. Checks first, in `decisions/failures-reach-the-water-b-acceptance.md`.
**WNTR's own chlorine did not fit.** Its ledger closes over a whole run, but from outside a single step is off by up to 0.07 %, and it does not show the decay. The owner chose a small transport of our own; flows still come from WNTR.
**Result.** Healthy taps hold 0.52 to 0.62 mg/L in January and July. Half a dose on one line takes 25 % off after ten days, nothing after one hour, 37 to 52 % of the way after twelve. The balance closes at rounding level.
In five half-years with failures the lowest residual at a tap was 0.40 to 0.45 mg/L in four of them and 0.24 in one.
**Not met: check 8 as written.** It said a dead zone leaves the others alone. They fall about 3 %, because less water leaves the reservoirs and it stands longer. The model is right and the expectation was wrong; the check stays on record as failing, beside one that follows the formula.
**Read honestly.** Dose, decay rate and shares are invented, and no loss at the pipe walls is modelled. The set dose is the company's to decide and lies in `plant/` only until it takes it over.
**Decision.** Part C, pipes that leak, next.


## 2026-12-24: failures reach the water, part C, pipes that leak (build session)
TLDR: WaterCo's pipes now age and leak, because the network never wore before; a leak grows until somebody calls and it is mended, and small ones run on without anybody knowing.
**Built.** `wpc.pipes`, the ageing formula shared with the pumps in `wpc.ageing`, a hole half way along a pipe in the engine, and `plant/pipes.csv` and `plant/settings.csv`. From sim week 6. Checks first, in `decisions/failures-reach-the-water-c-acceptance.md`.
**Result.** All fourteen checks pass, no limit moved. Five invented two-year runs gave 1 to 5 leaks each, taking 0.04 to 0.11 % of the raw water; four of the fourteen were never called in, or not yet. Pipes laid in 1950 leak about eight times as often as those laid in 2010, and four times the length gives four times the leaks.
**Read honestly.** Real networks lose far more, often ten per cent or more, mostly to many small old leaks. Ours starts with no leaks at all and has only one hole per pipe, in 15 pipes. That is a gap in the model, not a good result for WaterCo.
Lives, hole sizes and the chance that a leak shows are guesses. The orifice equation is used as WNTR documents it; the book it cites was not read.
**What the company sees.** A little more water leaves the reservoirs than the zones use, and it has no meter that tells the difference. Calls about wet streets are in the hidden truth and reach nobody at WaterCo yet: there is nobody in the story who takes the call.
**For the owner.** Who takes the call, who digs, and how fast. Until then an outside contractor mends it 3 to 14 days after the call.
**Decision.** The physics in the queue is done. Traits next.


## 2026-12-24: true traits move to the package (build session)
TLDR: What WaterCo's techs are really like now lies in the company's own package and not in the Matrix, because another company could not use the Matrix with them in it; nothing in the sim changed.
**Built.** `hidden/`, the package's hidden side, with the true traits, the pipe network and the doses. `ontology/sim.yaml` says which traits exist, their range and what they do. One name in the code moved to a file. Checks first, in `decisions/traits-belong-to-the-package-acceptance.md`.
**Result.** All seven checks pass. The replay digests of sim weeks 5, 6 and 8 are the same before and after. An invented crew of three techs runs eight weeks with no change to the code.
**New.** The night refuses a change to a true trait once a week has run with it. Before, such a change would have rewritten finished weeks without a word.
**Read honestly.** Trait values are still a proposal. Changing one now needs a start week of its own, and there is no way to give it one yet. The travel times to WaterCo's stations are still in the ontology, and the rest of its true plant in the code.
**Decision.** Skills and learning next.


## 2026-12-24: skills and learning (build session)
TLDR: WaterCo's techs now get better at what they do and slowly worse at what they do not, because until now a tech was two numbers that never changed; working beside somebody who shares helps most.
**Built.** `wpc.skills`; a catalogue of three skills in `ontology/sim.yaml` (pump maintenance, electrical work, dosing), each job naming one; two new habits in `hidden/people.csv` (learns, shares); and room for `org/pairs.csv`, which WaterCo does not have. From sim week 6. Checks first, in `decisions/skills-and-learning-acceptance.md`.
**Result.** All ten checks pass. With learning off, the replay digests of sim weeks 5, 6 and 8 are unchanged. A beginner at 0.30 stands after two years at 0.54 beside somebody who shares, 0.44 beside somebody who does not, and 0.43 alone (ten seeds). A careful, slow tech takes 5.7 hours for a seal and does 20 % of the jobs badly; a quick, careless one 3.8 hours and 39 %.
**Read honestly.** The learning speeds, the fading and the two habits are invented. The law of practice is cited from memory and was not read. Some techs lose ground in a year, since these pumps give too little electrical work to keep a level up; their work elsewhere is not counted as practice.
**What the company sees.** Nothing directly: only hours and repeat jobs.
**For the owner.** The two new habits per person are proposals. Pairing is WaterCo's decision, by adding `org/pairs.csv`.
**Decision.** No writing from the sofa next.


## 2026-12-24: nobody writes work orders from the sofa (build session)
TLDR: Log entries are now written while their author is at work, because the sim let a day tech write one on a Sunday; two in three entries had been written outside working time.
**Built.** The core answers who is present at an hour (on shift and not away, or called in and still on the job), and the log asks it. From sim week 6. Checks first, in `decisions/no-sofa-writing-acceptance.md`.
**Result.** All six checks pass. Over 20 seeds and half a year, 1,645 of 2,506 entries had been written outside working time; none are now. The other 861 kept their time to the minute, and no text changed. What the reports of weeks 1 to 5 show is unchanged, sofa entries included.
**Read honestly.** Most moved entries now stand at the exact start of a shift, seven in the morning, which is tidier than people are. Working hours come from the company's file, but that the working days are Monday to Friday is still in the code, in the one rule that also hands out jobs.
**Asked in the item.** Writing late does not make the text worse today: what somebody writes depends on their care with the log, never on how long they waited.
**What the company sees.** Later entries, more of them after the weekend, and more jobs that show up in the next week's report.
**Decision.** The graph viewer is the last item in the queue that is ready.


## 2026-12-24: a page to look at the graphs (build session)
TLDR: There is now a page that shows what can go wrong with a pump and what did go wrong with one, because the links existed but nobody could see them; it shows a demo life and never WaterCo's own.
**Built.** `python -m wpc.graphview` draws `docs/graph/graph.html` and a still picture for the README. The dashboard copies the page and links to it under "Behind the matrix". No library and no server. Checks first, in `decisions/graph-viewer-acceptance.md`.
**Result.** All eight checks pass, and the page was looked at in a browser at 360 and 1200 pixels. The demo is high-lift pump 4 in seed 101: four repairs in a year, three of them with one misalignment behind, still there at the end.
**Read honestly.** The demo's techs have the same traits as WaterCo's, shown by role and a letter. Links between far-apart boxes run close together; tapping a box brings its own forward. The first sketch said that the misalignment was put right in the fourth repair. With learning and the changes since, it is not.
**When the core changes,** the page changes too: a test says so, and one command draws it again.
**Decision.** The queue has no engineering items left that are ready.


## 2026-12-25: the company register is made ready to build
TLDR: Checked the held item against `main` and set it to ready on a branch, because the work it waited for is merged; one older decision said the opposite and needs the owner.
**Result.** Dated changes and company facts are built and merged. The item now says that register entries are company facts in `org/`, not lines among the sim's own rules.
**Read honestly.** `decisions/2026-12-21-plant-switches.md` still had the whole register correct in one night. A dated amendment is proposed; it counts when the owner merges.
**Seen on the way.** Planned PM follows the machines, not the register. Left as it is and named in the item.
**Decision.** The owner's merge releases the item to the next engineering pass.


## 2026-12-25: four work orders written, nothing built
TLDR: Wrote one item for moving the rest of WaterCo out of the code and one for letting an approved job take time, because step 3 of the architecture has no item and the sim cannot carry the alarms approved on 20 December.
**Read honestly.** Written from reading the code, not from trying the move. Checked by script: `org/assets.csv` equals the list in the code, and tank volume and station shares stand in two places with the same numbers. A new line in `org/how-we-work.csv` for a finished week is refused today, so the move avoids one.
**Added after the company's meetings the same day.** Two gaps: a standby that can fail while it stands still, and checks the company orders (generator load test, monthly standby starts, condition checks).
**Decision.** All four are `ready`, by the owner's go.


## 2026-12-26: MTTR from the alarm and the log
TLDR: The log can now hold when a pump was running again, and MTTR is counted from the alarm to that time, because WaterCo asked its team and decided to measure it.
**Built.** The column does nothing until the company puts it in `org/how-we-work.csv` with a start week. The time is a person's, so it can be empty, rounded or the time of writing. Beside the figure stands how many stops it rests on. Checks first, in `decisions/measure-mttr-acceptance.md`.
**Result.** All eleven checks pass on invented seeds. Without the column, logs, reports and KPI tables are the same as on `main` over six seeds, and the digests of sim weeks 1 to 6 are the same.
**Read honestly.** Stops are few, so many weeks will say "no stop measured". Two replay digests in `tests/test_skills.py` (weeks 5 and 7) do not match on the cloud machine this was built on, with or without this change. A trial of the night meant for another seed ran the live one instead, in a throwaway folder and for weeks already published; nothing from it was kept.
**Decision.** The owner merges the code first, then WaterCo's own line with the start week.


## 2026-12-26: six tests follow the new log field
TLDR: Repaired six tests that failed on `main`, because they still assumed a log without `running again`, which WaterCo's log has from sim week 8; the sim is unchanged.
**Why it was missed.** The line in `org/how-we-work.csv` was merged after a run of the tests closest to it, not of the whole suite.
**Changed.** The KPI test no longer scrambles alarm times, which the company sees (KPI amendment 4). "Not measurable" is tested on a company without the field. The sofa test lets the new time differ for an entry that moved, and now asks that an entry that did not move is the same in every field.
**Decision.** The company register is next in the queue.


## 2026-12-26: the company's own asset register (build session)
TLDR: WaterCo's asset list is now its own and may differ from the real plant, because one list was both and the company could not decide how to take in what the walkdown found; without entries nothing changes.
**Built.** `wpc.register` and an optional file, `org/register.csv`: one line per entry (add, change or remove), with its start week and decision. The log, on-call, the log's KPIs, the Copilot and the page read the register; machines, faults, PM and alarms read the plant. Checks first, in `decisions/company-register-acceptance.md`.
**Result.** All eleven checks pass. On seed 11, eight weeks gave the same 34 files as `main`, byte for byte, with and without the rules Copilot. Over twelve other seeds, 27 entries were written for a pump taken off the list: each named another high-lift pump, and the truth did not move.
**Tried before WaterCo does.** The whole suite was also run with an invented register holding every find. Fifteen tests failed, because they took the name in the log for the truth or the file for empty. So did one real check, `kpi.check_inputs`. All are repaired.
**Read honestly.** How somebody picks the nearest name is invented. The control system keeps its own tags, so an alarm still names a pump that is not on the list. Nobody is told about the difference, but a careful reader could see it.
**Left as it is.** Planned PM follows the machines, not the register. `org/criticality.csv` still has no start week: a new row there would reach back to week 1, so a new class belongs in `org/register.csv`.
**Decision.** Which entries, when and how correct is for the owner and Chat.


## 2026-12-26: a standby can fail while it stands still (build session)
TLDR: A machine that has stood for a long time can now refuse to start, and nobody knows until it is asked, because a standby that never runs was as good as new for ever in the sim; the backup generator is there too, and can start without carrying its load.
**Built.** `wpc.standing`: a clock for days standing, one rule for whether a machine starts, the same for the control system and for a person who tests. A refusal becomes an ordinary job. The state on the first day was drawn by a rule written down before the code. Checks first, in `decisions/a-standby-can-fail-acceptance.md`.
**Result.** All eleven checks pass on invented seeds. One start after a year is refused 62 % of the time; with a start every month, 2 % per start. Started every hour for two years, forty pumps had 178 seal and motor faults, against 34 when started monthly. A refusal at a station with one standby leaves its own zone dry and no other.
**Read honestly.** The shape and every number are ours. The standby failure model is cited from memory and was not read. Routine PM does not help a machine that stands; a real one would perhaps be turned by hand. A refusal needs no part, which is kind.
**What the company sees.** Only what is asked: "did not start when asked" in the weekly report, and the job after it. Nothing starts a standby more often than before.
**Decision.** Checks the company orders are next: they need this rule.


## 2026-12-26: a check the company orders (build session)
TLDR: The company can now send people to look at or test one thing, once or on a schedule, because the workshop decided such checks and the sim could not carry them out; they cost people's time, and the company reads what was found in the report and the log.
**Built.** `wpc.checks` reads `org/checks.csv`, which the company makes when it orders something. Each check is a job in the ordinary queue. Four kinds: does it start, does it carry its load, does anybody notice anything, and a fact nobody has written down. Checks first, in `decisions/a-check-the-company-orders-acceptance.md`.
**Result.** All ten checks pass on invented orders. Without the file, eight nights give the same files as before. With techs 85 % on other work, ten looks a week raised the mean number of other open jobs in 10 of 10 seeds, from between 1.0 and 1.8 to between 3.2 and 5.1.
**Found on the way.** The person who had looked at a pump looked at it once more on the way out, so the report could say "nothing noticed" about a defect reported in the same hour. Fixed before the full run.
**Test changed.** The comparison of a good and a poor observer first used a half-grown bearing defect: 6 against 1 found of 200. That passed but was thin, so the test now uses a nearly full-grown one: 29 against 6. The rule itself was not touched.
**Read honestly.** One look seldom finds anything. The noticing rule is the old one, and gives even a good observer about 15 % on a bearing that is about to fail. The times on site are invented.
**Decision.** None for the company here; it has ordered nothing yet.


## 2026-12-26: approved jobs take time (build session)
TLDR: The sim can carry something the company has approved from paper to use, because the alarms and the station 7 unit were approved on 20 December and nothing happened; steps wait for each other, for goods and for people, and a tested alarm tells the company when the pressure is low.
**Built.** `wpc.approved` reads `org/approved-jobs.csv`, which the company makes when it has decided the steps. The hidden `goods.csv` says when suppliers really deliver; the company sees the promise. Checks first, in `decisions/approved-jobs-acceptance.md`.
**Result.** All ten checks pass on invented jobs. Eight nights without the file give the same files as before. The same job was in use later with techs 85 % on other work than with 20 % in 20 of 20 seeds. With every station dead, only the three with a tested alarm sounded, within one step.
**Found on the way.** A finished step at a desk stayed in the weekly report after the job had moved out to a station. Found by reading the printed line after the full run; fixed, with a test.
**Read honestly.** All delivery times, hours and the share of failed tests are invented. The telemetry unit has no effect on the plant yet. A quarterly test takes time and always passes, because nothing makes this equipment age. A step cannot be cancelled. An empty reservoir does not lower the pressure in the engine, so it does not sound the alarm. The hours are not in the maintenance KPIs, since new equipment is not a repair.
**Decision.** Nothing is entered for WaterCo. The pressure limit, what happens when the alarm comes and which station is first are open.


## 2026-12-26: the rest of WaterCo out of the code (build session)
TLDR: Everything that is only WaterCo's now stands in its package files, because another company could not use the Matrix while WaterCo's plant lived in the code; nothing that happens at WaterCo changed, and an invented second waterworks runs from files alone.
**Moved.** The machines and what a walkdown finds, sizes and normal readings, demand, storage, travel, part prices and delivery times. `wpc.plant` reads and checks them. Site, area and unit come from the columns, never from the id. Checks first, in `decisions/waterco-out-of-the-code-acceptance.md`.
**Result.** Eight nights on seed 11 give the same files as before, byte for byte, with and without the rules Copilot. Only the night's own memory differs: it now also remembers the moved files. The walkdown report is the same. A state saved by the old code after five nights goes on with night six as if nothing had happened. The second waterworks, Kalla, has 16 machines, three stations, ids without dashes and its own demand; it runs eight weeks with every rule live, and its water and chlorine add up.
**Failed first.** The first full run had 14 failures. Thirteen were tests that asked the code for what had moved. One was right: the log module may not know where the package lies, so the code was changed, not the test.
**Found on the way.** A table header in `docs/architecture.md` had a status line pasted over "The run". Put right.
**Read honestly.** The way through a waterworks (intake, high-lift, storage, stations) is still in the code, on purpose. So are WaterCo's map and texts in the dashboard and on the graph page. The starting list and the sim's machines are now two files with the same content; nothing makes them agree, as decided.
**Decision.** Next is a front door: one file that names a company.

**Correction, same day.** `tests/test_assets.py` asked for a name that had moved and could not be loaded. The suite script listed only the tests it could load, so the whole file was left out and nobody was told. The file is mended and its 14 tests pass; the script now stops when a file cannot be loaded. The earlier branches were checked for the same fault and have none.


## 2026-12-26: a company is a file (build session)
TLDR: `waterco.yaml` now names WaterCo and points to its tables, and the Matrix runs whatever such file it is given, because "new company = new file" is the plainest test that the Matrix stands on its own; nothing at WaterCo changed.
**Built.** `package.py` reads and checks the file; every path in the code comes from it. The night, the replay and trials take a file, and WaterCo's when nothing is said, so no script on the night host changes. The night remembers whose weeks it has run. A company without a list of start weeks has every rule from its week 1. Checks first, in `decisions/a-company-is-a-file-acceptance.md`.
**Result.** Eight nights on seed 11 are the same, byte for byte, with and without the rules Copilot; the night's memory has the company's name, and nothing else is new in it. A state saved by the code before, after five nights, goes on with the same night six. Kalla lies in a folder of its own in the same checkout, under other table names and another first day, and runs eight weeks from `kalla.yaml`. Each company refuses the other's state before anything is written.
**Failed first.** Nine tests in the first full run asked for names that had moved. No behaviour was wrong.
**Read honestly.** The front door is new, the house is the same: one kind of company, and Kalla's people and ways of working are borrowed from WaterCo. The company is known by its name alone, so a company that changes its name must say so in the night's memory too.
**Needs the owner.** PyYAML must be put on the night host before this is merged. Without it the host's update notices that the new code cannot start, goes back to the old code and runs the night on that. Nothing breaks, but no later merge or decision reaches the night until it is there.
**Decision.** The log you can read is next.


## 2026-12-26: a maintenance log you can read (build session)
TLDR: The dashboard gets `log.html`, where the whole maintenance log can be searched and every pump has its history, because until now one had to read every weekly report to find out what was done to one pump; a name shows only when the writer chose to sign.
**Built.** `logpage.py` builds the page from the published weekly reports and the asset register. Two pictures: which pumps come back, and planned work against repairs, week by week. Search and filters for pump, station and dates, and an address for each pump. The weekly report follows the same rule about names from sim week 9 (`log-2-signed`). Checks first, in `decisions/log-reader-acceptance.md`.
**Result.** The 31 entries of sim weeks 1 to 6 are on the page, once each. Tried in Chrome at 390 and 1280 px: nothing is wider than the screen, and 1,000 entries are searched in well under a tenth of a second. Without JavaScript everything can still be read, and the front page still has no script.
**Read honestly.** What kind of entry it is comes from the words, and the words are few and fixed today. When people write more freely, a PM described in another way would be counted as a repair. An ordered check counts as planned work, also when it finds something. Entries are counted in the week they were written, not the week the work was done.
**Decision.** Nobody signs until WaterCo says so. That is the company's fact to write.


## 2026-12-26: tests that do not follow WaterCo around
TLDR: The tests of the machinery now run on a frozen test company and compare histories in a way that holds on any machine, because one new line in WaterCo's log rules turned six tests red, and two more were red on every machine but one.
**The two.** The replay pins used nine decimals. With other versions of Python, numpy and scipy the same history differs in the tenth decimal, and that moves the ninth. The new fingerprint uses three decimals and adds every fault with its times, which the old one did not look at. The new pins give the same on the commits that made the old ones.
**The six** were repaired in #39. But with a dozen invented WaterCo decisions from sim week 9, thirteen tests turned red again. With the frozen company none do.
**Still on WaterCo's own files:** the replay pins, the night runs and the tests that are about WaterCo.
**Also:** a browser test of the log page counted the scrollbar, which takes room on Linux and none on a Mac. It now hides it.
**Read honestly.** A change so small that it moves no value across the third decimal passes unseen. The old pins could not be compared with the new ones on the machine that made them; the night host's next test run does that.
**Decision.** None needed. Never update the test company to follow WaterCo.


## 2026-12-28: the past cannot change unnoticed (engineering pass)
TLDR: The night now remembers what each finished week was like and stops if a replay comes out differently, because a changed number could rewrite finished weeks without a word; no rule changed.
**Built.** `wpc.past`: a fingerprint of the events and the sums of each week, what it was made of, and a comparison before anything is written. Checks first, in `decisions/the-past-cannot-change-acceptance.md`.
**Result.** Twelve nights give the same files as `main`, byte for byte. A changed lifetime, trait, class or line of code is refused; a comment, a new file, a later rule and rounding noise pass. 26 nights one at a time: none refused. About 1 s at 52 weeks.
**Failed first.** The guard refused an honest life at week 6: a check was listed as reported only once it was done. It now counts when done. The first version took 2.6 s; limit 2 s.
**Found on the way.** Ordered jobs that are withdrawn vanished from the history, so the core now keeps them.
**Read honestly.** It cannot say whether the finished weeks are what they were before its first night. Sums are over all pumps, so a change that moves two pumps' values against each other by exactly their weights would pass; events would have to be unchanged too.
**Decision.** None.
**Brought up to `main`, same day.** #50 had made a company a file, so what a week was made of is now read from that file: the file itself, every table it names, the hidden side and the list of start weeks. Before, it was two fixed folders. A note the company's file does not name is no longer an ingredient. The machinery tests run on the frozen company.


## 2026-12-28: every event its own luck (build session)
TLDR: From sim week 10 each random draw is named after the event it is about, because one extra hour of work on one pump used to change about half of the later faults on all the others; now the others stay as they were unless something real reaches them.
**Built.** `luck.py`, one small place that names draws. The core, the on-call rules and the log ask there from `luck-1-own`; before that week they throw the old shared dice in the old order. Checks first, in `decisions/every-event-its-own-luck-acceptance.md`.
**Result.** Nine nights are the same, byte for byte, with and without the rules Copilot, and a state from the old code goes on. One extra hour on one pump, nine kinds and times, 20 pairs of two years: at least 99.5 % (median) of the other pumps' faults stay the same, against 53 % on the shared dice, and their number moves by a standard deviation of at most 1.8, against 8. In the whole sim 99.8 % of the log entries about untouched jobs are the same. The odds agree over 100 and 100 lives: all six measures within two standard errors, the largest 1.6.
**Failed first.** A test of the log missed one job: it was finished after the last recorded hour, so it was not written yet. That can happen on the old dice too; the test now leaves such jobs out. Another test said that a pump's age in another plant's file decides what happens within six weeks. It does decide, but that pump had not run yet: the test passed only because the shared dice spread every change everywhere. It now runs twelve weeks.
**DuPont's puzzle** is still not shown. On the new dice one of its two groups of five lives tipped over on days out of service, so it was tried on 40 lives: inspecting first is better on both dice, by about 30 failures and more than 200 pump days.
**Read honestly.** This makes a fair comparison possible; it does not make one. A person who learns from the extra hour, or is busy, still reaches other pumps, and should. Several kinds of fault on one pump share that pump's dice. From week 10 WaterCo gets another future than it would have had, with the same odds.
**Decision.** None. The start week must be one that has not run when this is merged.


## 2026-12-29: an order for later does not stop a shorter run
TLDR: WaterCo can order a check of its backup generator; until now such an order made every run that ended before sim week 9 stop, because the generator was not known to it yet.
**Seen by** trying two generator orders for WaterCo on a copy: four tests that run early weeks failed. The nights themselves were not hit. The page with the graphs would have been.
**Changed.** The core reads which machines only stand by as soon as the company has ordered anything. Test first; it failed before the change.
**Result.** With the two orders in place no test fails. Weeks before an order begins are the same with and without it.
**Decision.** None. The orders themselves are the company's.


## 2026-12-30: the high-lift pumps feel the tank level
TLDR: From sim week 11 the high-lift pumps work against the water in the reservoirs, because they gave the same flow into a full reservoir as into an empty one; low reservoirs now help the pumps that are left.
**Built.** `highlift.py`: flow and head solved together, for pumps beside each other into one pipe; `hidden/plant/high-lift.csv`; line `water-4-high-lift`. Checks first, in `decisions/high-lift-pumps-feel-the-level-acceptance.md`.
**Result.** Flow falls with the level and agrees with EPANET within 0.5 %. Invented lives, two weeks of July without wear: with two of four pumps out the reservoirs ran dry before (19,141 m3 missing) and now stay above 54 %; with three out 139,928 m3 is missing against 186,923. On a normal day only the pump hours change (796 against 847).
**Failed first.** The head was 6 mm out, over the 1 mm set: up to 1 m3/h of what was asked went to nobody. Fixed in the code.
**Read honestly.** The size of the effect follows from invented numbers, chosen by one rule before the checks: nominal flow each with three duty pumps at 60 %. Pumps reach higher flows than the item's quick prototype. `state.json` is not byte for byte as check 1 said: it records what made each week. Wear still does not follow load.
**Decision.** None. The start week must be one that has not run when this is merged.

## 2026-12-31: is the line 2 pH dosing pump there (engineering pass)
TLDR: WaterCo can now order a check of whether the line 2 pH dosing pump exists, because the walkdown and the log disagree; from sim week 13 the answer holds for the whole sim, and it is not told here.
**Built.** Facts that hold from a week on (`hidden/plant/facts-dated.csv`), the question `is it there`, and what follows when a machine is not there: no running, wear, faults or work, and its number in the plant stays. Checks and the rule for the answer first, in `decisions/is-the-dosing-pump-there-acceptance.md`, both answers tried on invented facts.
**Result.** Sim weeks 10 and 12 give the same digest as on `main`. The night accepts the new row after weeks have run and refuses it once changed or removed.
**Failed first.** Check 3 said the pump may have no job or log entry at all, but asking about it is one; amended.
**Read honestly.** The answer is a row in a public repo, so it is hidden from the company in the sim, not from a reader. No order is entered.
**Decision.** None. The order is the company's, for sim week 13 or later.

## 2027-01-02: a pump can stop for more reasons
TLDR: From sim week 18 a pump can also stop on a dip in the power, its own protection or a drive, because pumps in the sim stopped too seldom; most such stops end by themselves or by a reset and are only a line on the list.
**Built.** `stops.py`; `hidden/plant/power.csv`; numbers under `stops` in `ontology/sim.yaml`; line `core-7-stops`. Checks first, in `decisions/more-reasons-to-stop-acceptance.md`.
**Result.** Over 40 invented companies and three years, bearing, winding, seal and blockage faults stay within 5 % of the run without stops, and dips per place and year lie from 2 to 9. Weeks 1 to 17 of WaterCo's own run come out with the same events and sums as on `main`.
**Failed first.** A trip's limit was drawn again at every step (same value, but one name used twice). Fixed in the code.
**Read honestly.** No figure for short trips at waterworks was found, so the protection and drive rates are guesses, and the power figure is from an industrial site and was not read. On WaterCo's seed the rule adds about two stops a week, fewer than the dips alone might suggest, because one dip stops only the pumps running at that place. In check 9 the dip stops the running high-lift pumps; the standby takes over.
**Not finished: the suite is not green.** Two checks of `luck-1-own` in `tests/test_luck.py` fail by a hair once the new stops are part of the core they run: test 2 (`check`, day 200) has a spread of 2.01 extra faults against at most 2 (1.79 without stops), and test 4 has one measure (parts lead time) at 2.005 standard errors against at most 2 (1.14 without). One try at a fix, making held pumps stand in `core.alone`, did not reach these tests and was undone. Nothing was tuned and no threshold was moved. No pull request.
**Decision.** Open, the owner's: leave the new stops out of the `luck-1-own` checks (as `graphview.py` now does for its demo page), keep them in and accept the two figures, or change how the stops work. Whether a short stop counts as a failure is the company's to decide.
