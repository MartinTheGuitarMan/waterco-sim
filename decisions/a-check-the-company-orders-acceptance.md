# 2026-12-26: A check the company orders, what "done" means (set before the code)

TLDR: Setting the checks and every number for sending people to look at or test one thing before the code, because the workshop on 25 December decided several checks and the sim cannot carry out any; when it is built, a check costs people's time and the company hears what they found.

Item: `inbox/engineering/2026-12-25-a-check-the-company-orders.md`.

## How it works
- **The file** is `org/checks.csv`. The company makes it when it decides something; without it nobody is sent. Columns: `check, kind, question, assets, who, trade, every_days, from_week, decision`.
  - `check` is the company's own name for it. A later line with the same name replaces it from that week; `kind` = `stop` ends it, and what has not begun is dropped.
  - `kind` is `start` (does it start?), `load test` (does it start and carry its load?), `look` (does somebody notice anything?) or `fact` (a `question` about the plant that nobody has written down).
  - `assets` one or more, `;` between. Each is a job of its own. `who` is one or two names, or empty for any tech with the trade. `trade` is `mechanical` or `electrical`. `every_days` empty or 0 means once.
- **A job in the ordinary queue,** never urgent, ready when the day shift starts on the day it falls due. Two named people go together and both are taken. If the last one still waits, no new one is added.
- **Time on site,** invented, the same for everybody: start 0.5 h, load test 2 h, look 1 h, fact 1.5 h. Travel comes on top.
- **A test asks the machine** by the rule in `a-standby-can-fail-acceptance.md`. The answer is always told as it was.
- **A look** is one closer look at the machine by each who went, by the noticing rules with hands on. What is reported becomes a job. If nothing is reported they say "nothing noticed", whether there was nothing, they missed it, or kept quiet.
- **A fact** is read from `hidden/plant/facts.csv` when somebody has been there. Drawn once by a rule set here: `random.Random("filter valves")`, one draw per filter in the order line 1 filter 1, 2, line 2 filter 1, 2, from open, closed, stays where it is.
- **The company sees** a list in the weekly report, "Ordered checks": what was done, when, by whom and what they said, and what still waits and since when. The tech also writes an entry in the log. The KPIs from the log do not count such an entry as a failure.

## Checks
1. **No file, no change.** All files of eight weeks on seed 11 are as on the branch before, and so are the digests.
2. **Once and repeated** both work, a new line replaces the old from its week, and a stop stops.
3. **It costs time.** With techs 85 % on other work, 10 seeds, half a year: ten looks a week give a longer mean backlog of other jobs than none, in at least 8 of 10. A check that does not get done waits, and the report says so.
4. **The right people.** Named people go only when at work, both or neither. Two named cost the hours of both. Without names, somebody with the trade goes. Nobody is in two places.
5. **A test tells the truth, a look can be wrong.** A start test always says what the rule says. Over 200 machines with the same growing defect, an observer at 0.9 finds more than one at 0.3. Nobody reports a machine in a place they did not visit.
6. **What is found goes on as today.** A refusal or a reported defect becomes an ordinary job.
7. **The company sees it,** in the report and in the log in the fields it has. Nothing says that something was missed.
8. **What the sim does not model is refused** at loading, by name: a start of something that is no pump or generator, a load test of a pump, a look at a tank, a question without an answer.
9. **Finished weeks stay.** A line that reaches into a week already run is refused before anything is written.
10. **No language model** is needed.

No start week of its own: each line brings one. A start test before `core-6-standing` is live always succeeds.

## Amendment 1 (2026-12-29)
- **Check 8, more exact:** an order that begins later than the run ends is accepted if the sim can answer it then. A load test of the backup generator from sim week 10 made every run that ended before sim week 9 stop, because the generator is only in play from there. An order the sim can never answer is still refused at once, also in a short run.
