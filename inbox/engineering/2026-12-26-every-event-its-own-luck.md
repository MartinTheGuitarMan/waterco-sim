status: ready
kind: sim
needs: docs/architecture.md, docs/design/matrix-core-v2.md, decisions/2026-12-22-dated-changes-acceptance.md, inbox/engineering/2026-12-25-waterco-out-of-the-code.md, inbox/engineering/2026-12-26-the-past-cannot-change.md

# Every event its own luck

TLDR: Each random draw belongs to the event it is about, so that two versions of a company differ only by what was decided, because today one extra hour of work on one pump changes most later faults on all the others.

Pure Matrix; WaterCo never hears of it. Physics and people keep their rules and their odds. Only where the dice come from changes.

## What is there today, read from the code and tried on 2026-12-26
- **Each pump has dice of its own** for when it fails, and each pipe too. So do sick weeks and other work (`Core.away`, `Core.elsewhere`). That is the pattern to follow.
- **The rest is shared by the whole plant,** in the order things happen: how well a job went, who saw what, who takes a job, when a part arrives, causes that come and go (`src/wpc/core.py`), the on-call engineer's delays
  (`src/wpc/oncall.py`) and what people write in the log (`build_log` in `src/wpc/worklog.py`). One extra draw moves all that follow.
- **Tried:** the core alone, invented lives, two years, 20 pairs. One harmless hour of checking on one pump, then a count of the faults on the *other* pumps:

| | Faults that stayed the same (median) | Change in their number (standard deviation) |
|---|---|---|
| Today | 36 % | 6.6 |
| A quick prototype of this item | 100 % | 0.9 |

The prototype was patched in memory and tried with one kind of extra job, without the water, the on-call rules or the log. It shows that the idea works, not that it is finished.

## Want
- **A draw is named after what it is about,** for example this seed, this pump, its third seal repair. The same event gets the same luck in both versions, whatever else happened in between.
- **Real causes still spread.** If the extra job kept a tech busy or used the last seal kit, other pumps are affected. That is the point of comparing.
- **Three groups, one per commit:** the core, the on-call rules, the log.

| Where | What |
|---|---|
| **Matrix** | how a draw gets its name, in one small place that all three groups use |
| **Package** | nothing |
| **Run** | one line on the list of dated changes, `luck-1-own` |

## WaterCo's past stays as it is
- The night replays WaterCo's life from week 1. Up to the start week it uses the old, shared dice, in the old order. From that week on it uses the new ones. The old code therefore stays.
- **Start week:** the first sim week that has not run when this is merged. Six weeks had run on the morning of 2026-12-26, and week 7 is due that night, so **week 8 at the earliest**. The pull request sets the number, and the night refuses one that reaches back.
- **What is under way at the switch keeps its course:** faults that have begun, parts already ordered, jobs already given to somebody.
- **From the start week WaterCo gets another future than it would have had,** with the same odds. Once a week has run on it, there is no way back.

## Done when
The checks, with their numbers, are in `decisions/every-event-its-own-luck-acceptance.md`, committed before the code. At least:
1. **Same history.** On the same machine, before and after: the replay digests, weekly reports and KPI files of every finished week are identical, byte for byte.
2. **A small change stays small.** Over 20 pairs of lives and two years, one extra hour on one pump leaves at least 90 % of the other pumps' faults the same (median), and the change in their number has a standard deviation of at most 2.
   Tried with three kinds of extra job, at three different times.
3. **In the whole sim too.** The same, with water, on-call and log on: log entries about untouched events have the same author and text in at least 90 % of cases.
4. **The odds are the same.** Over at least 40 lives, old and new dice agree within two standard errors of the difference on: faults, stops, share of jobs done badly, share of faults found early, delivery times and hours.
5. **Real causes still spread.** Taking the last part of a kind, or a tech away for a month, does change what happens to other pumps.
6. **No hidden pattern.** Draws for neighbouring pumps, jobs and seeds are not correlated, and no two different events share a name. A planted clash is found.
7. **Same luck every time.** The same seed gives the same life in a new process.
8. **The existing checks of the core pass** on the new dice as well. DuPont's puzzle keeps its own rule: if it suddenly shows, say so.
9. **Fast enough.** A year takes at most 20 % longer than before.
10. The week runs with every language model switched off.

## Traps seen while reading
- **No running number for the whole plant in a name.** "Job 214" moves as soon as there is one more job. Count per pump and kind.
- **Not the hour alone either.** If a visit slips an hour because of something else, the hour gives it new luck. Prefer the fault, the person and which visit it was.
- **Python's own `hash()` differs between processes.** Text as the seed, as in `Core.away`, does not.
- **The log is written again from week 1 every night.** Each entry must know whether its work was done before or after the start week. An entry number counts the whole plant, and `running_again` uses it today.
- **The name on the list matters.** Names that start with `core-` or `water-` make the weekly report say that key figures are not comparable. The rules are the same here, so the report says nothing.
- **Two replay tests are pinned to one machine** (`tests/test_skills.py`). Compare before and after on the same machine.

## Limits
- No odds, rule or number in `ontology/sim.yaml` changes. If an average moves, stop and report it. Do not tune.
- Several kinds of fault on one pump still share that pump's dice. An extra fault may change later luck on the same pump, never on another. Say so in the pull request.
- Rumours are left alone: they are drawn anew each week and never leave the night host.
- Studies 1 and 1b have their own simulator and stay as they are.
- No tool for comparing decisions, and no comparison of WaterCo's own. This only makes a fair one possible.
- The pull request says nothing about what WaterCo's new future holds.
- Not started before the test suite on `main` is green.

## Place in the queue
**After the five orders whose pull requests are open (#44 to #48), before `2026-12-26-a-company-is-a-file.md`,** which now waits for this one. Those five were built while this was being written, so an earlier version of this section, which put it before the standby pumps, was out of date.
What they brought already follows the pattern: standing still has dice per machine (`standing.py`), and approved jobs name each draw (`approved.py`). Two spots to take along: who does an ordered check (`crew_rng` in `core.py`), and the vague entry about a machine the register lacks, which goes by entry number (`worklog.py`).
