status: ready
kind: sim
needs: decisions/2026-12-20-oncall-acceptance.md, decisions/2026-12-21-plant-switches.md

# Dated changes: one list of what changes in the sim, and from which week

TLDR: The sim gets one list of its dated changes, because the on-call rule has its start week written into the code and the plant switch needs the same thing next.

## Want
The nightly sim replays every week from the start, so a new rule without a start week rewrites weeks that are already reported. Today each rule solves this by itself.
One readable list in the repo should say, for each change: a short name, the first sim week it applies, and the decision file behind it. The code asks the list whether a change applies at a given time, and has no start weeks of its own.
Move the on-call safety rule (from sim week 3) onto the list as the first entry.

## Done when
- The replay digests of sim weeks 1, 2 and 3 (seed 11) are the same before and after this work.
- The on-call safety rule's start week is only in the list. Moving it there, in a test, moves when the rule starts.
- A broken list stops the run with a clear message: a missing field, a week that is not a whole number from 1 up, the same name twice, or a decision file that does not exist.
- Code that asks for a name that is not on the list fails, and does not quietly answer "no".
- The nightly run refuses, before it writes anything, if a change is added, moved or removed so that it affects a week that has already run. The message names the change and the week. The first night after this is merged accepts the on-call entry as it is.
- A resume across a start week gives the same result as one run straight through.
- A test adds a second, invented change using only the list and one question in the code, to show that the next change needs no new machinery.
- `docs/engineering-pass.md` says that a new rule with a start week goes on the list.

## Limits
- Do not switch to the true plant. That is its own item, after the walkdown report.
- No start week for the plant switch on the list yet.
- Studies 1 and 1b, the pilot and their seeds do not read the list.
- Nothing the company sees changes: no reports, KPIs or dashboard text.
- No settings per change beyond name, week and decision. Add more when something needs it.
