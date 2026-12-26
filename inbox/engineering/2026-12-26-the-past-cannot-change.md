status: draft
kind: sim
needs: docs/architecture.md, decisions/2026-12-22-dated-changes-acceptance.md, decisions/2026-12-21-ssot-acceptance.md, inbox/engineering/2026-12-25-waterco-out-of-the-code.md

# The past cannot change unnoticed

TLDR: The night remembers what each finished week was like and which Matrix it ran with, and stops if the past comes out differently, because today a changed number in the Matrix rewrites finished weeks without a word.

Pure Matrix; WaterCo never hears of it. Two rules in `docs/architecture.md` ask for it: "What has happened stays", and "a run says which Matrix, which package and which seed it used".

## What is there today, read from the code and tried on 2026-12-26
- **Every night replays the whole life from week 1.** So the past is worked out anew each time, and it is only as fixed as everything that goes into it.
- **The night remembers some of that:** dated changes, WaterCo's facts and the hidden files (`run_night` in `src/wpc/nightrun.py`). It refuses if one of them reaches into a finished week. "WaterCo out of the code" (#48) adds the files it moves.
- **It does not remember** the ontology, the cast sheet, the criticality table, the code or the versions of its libraries.
- **Tried in an invented life:** one lifetime in `ontology/sim.yaml` changed after five weeks. The next night ran as if nothing had happened, on another past. A changed cast sheet did the same to old log entries.
- Published reports stay as they were. The published state names the commit, but nothing compares.

## Want
**Compare the result, not only the ingredients.** A list of files to watch is never complete, and code changes almost every day without touching the past. The replay already gives the finished weeks again every night, so look at them.
- **After each week the night saves two things:** a list of what happened that week (faults, jobs, who saw what, log entries written) as a fingerprint, and the week's sums of what flowed and was measured.
- **The next night compares** every finished week with what was saved. Events must be the same. Sums may differ by rounding and nothing more.
- **If they differ, the night stops before anything is written.** It names the first week that differs, and which of the ingredients below have changed since. It never says what happened in the week.
- **Each week also keeps its ingredients:** the commit, and whether the checkout had unsaved changes; the ontology, the package files and the library versions, each as a short name for its content.

**The idea was tried** with an invented life of eight weeks: one more week changed nothing in the first eight. Rounding noise in the water engine's input moved the sums by less than 1e-13 and no event. A bearing life of 290 days instead of 300 moved
the sums by 5e-4 in the first week it could matter, and changed events. So there is a wide gap to put the limit in. Log entries were not part of the trial.

| Where | What |
|---|---|
| **Matrix** | what makes two weeks the same, and the comparison |
| **Package** | nothing |
| **Run** | the night's state gets one short entry per finished week |

## Done when
The checks, with their numbers, are in `decisions/the-past-cannot-change-acceptance.md`, committed before the code. At least:
1. **Same history.** Weekly reports and KPI files of all weeks are the same as before, byte for byte. This item changes no rule and needs no start week.
2. **The night goes on.** A state saved before this change is accepted. The first night saves the finished weeks as they come out then, and says so in the night log. From then on they are guarded.
3. **It catches what slips through today.** One test each, in an invented life: a number in the ontology, a trait in the cast sheet, a class in the criticality table and a rule in the code, changed so that a finished week changes. All are refused,
   nothing is written, and the state is as it was.
4. **It lets the harmless through.** Another comment, a faster way to the same result, a new file, or a rule with a later start week: the night runs.
5. **Rounding is not a change.** Noise of 1e-12 in the engine's input passes. The limit is set before the first run and stands in the acceptance file.
6. **Growing is not changing.** 26 weeks, one at a time: no finished week is ever refused. A fault that began in one week and is repaired in a later one belongs to both, each with its part.
7. **It says enough and no more.** The message has the week and the ingredients that changed. No asset, person, fault or number from the week.
8. **It never leaves the night host.** The saved entries are not in the published state, the reports or the pages. A planted one is caught.
9. **Cheap.** At most two seconds more per night at 52 weeks, and at most 2 kB of state per week.
10. The week runs with every language model switched off.

## Traps seen while reading
- **Save by week, not by life.** A fault's repair time is filled in later, and an entry can be written a week after the job. Count only what had happened by the end of the week.
- **Do not round and then compare fingerprints.** A value close to a rounding edge jumps. That is the likely reason why two replay tests fail on another machine. Compare sums with a limit, and events by name and minute.
- **The fingerprint of the truth is itself a secret** (`decisions/2026-12-21-ssot-acceptance.md`). `STATE_KEYS` in `src/wpc/reportspush.py` lets only named keys out, and engineering branches may not touch that file. This item does not need to.
- **A new machine or library can move the last digits.** That passes. If it moves an event, the night stops, and that is right.

## Limits
- No switch to accept a changed past. If a finished week was wrong, it stays, and the better rule gets a start week. Another way is a decision for the owner, not for this item.
- The guards that exist stay. They say more precisely what is wrong, and they come first.
- It cannot say whether the finished weeks are what they were before its first night. Say so in the pull request.
- No database, and no copies of old weeks.
- The pull request says nothing about what happened at WaterCo.

## Place in the queue
**First, once the five open pull requests (#44 to #48) are merged.** It is small, and it guards what comes after: most items promise "same history", and from here on the machine checks that every night. `2026-12-26-every-event-its-own-luck.md` follows, and gets this item in its `needs` line in the same
commit that sets this one to `ready`, not before: a ready item that waits for a draft is stuck.
