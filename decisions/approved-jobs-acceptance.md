# 2026-12-26: Approved jobs take time, what "done" means (set before the code)

TLDR: Setting the checks and every number for carrying an approved job from order to use before the code, because the alarms and the station 7 unit were approved on 20 December and the sim knows nothing about them.

Item: `inbox/engineering/2026-12-25-approved-jobs-take-time.md`.

## How it works
- **The company's side** is `org/approved-jobs.csv`, which it makes when it has decided the steps. One line per step: `job, step, kind, goods, places, who, trade, hours, after, low_limit_m, every_days, from_week, decision`. A later line for the same step replaces it from that week for what has
  not begun. A step cannot change kind.
- **Kinds of step.** `paper` (somebody writes; `hours` is how long), `check` (somebody else reads the paper; `hours`), `order`, `install`, `test`.
- **After** names the steps of the same job it waits for. Where a step covers several places, each place goes on by itself, if the step before covers that place too. Otherwise it waits for all of the step before.
- **Order** is placed at the start of the first day shift when its turn comes. The company gets the promise. The goods come when they come, from a stream of their own for each order.
- **Paper, check, install and test** are jobs in the ordinary queue, never urgent. Named people go, both or neither; otherwise any tech with the trade.
- **A test** can fail. Then a new test is made, ready the next day shift. When it passes, the thing is in use from that hour. With `every_days`, a passed test is done again after so many days. Such a later test takes time and always passes, because how this equipment ages is another item.
- **A low-pressure alarm in use** at a station sounds while the pressure at the taps its pumps serve is under the company's `low_limit_m`. The weekly report says where, from when and until when. Nobody is called: what happens then is open.
- **The hidden side** is `hidden/plant/goods.csv`: what the sim can deliver. All numbers invented, set here, and not from anybody's guess in a meeting.

| Goods | Promised | Really, evenly between | Install | Test | First tests that fail |
|---|---|---|---|---|---|
| low-pressure alarm | 28 days | 14 to 70 days | 4 h | 1 h | 15 % |
| telemetry unit | 45 days | 30 to 120 days | 8 h | 2 h | 25 % |

## Checks
1. **No file, no change.** All files of eight weeks on seed 11 are as on the branch before, and so are the digests.
2. **Steps in order.** In 20 seeds nothing is installed before it came, and nothing is in use before a passed test. An install without an order of the same goods for the place before it is refused, and so is a test without an install. A check by the writer is refused.
3. **It costs time.** The hours of two named people count twice, and nobody is on two jobs at once. With techs 85 % on other work, the same job is in use later than at 20 % in at least 18 of 20 seeds.
4. **Late is possible.** Over 400 orders of an alarm, some come before the promise and some after, all within the table. The report shows the promise before delivery, and the delivery once it is there, never the real date in advance.
5. **Station by station.** With three of seven done and all seven dead, exactly those three sound.
6. **The alarm follows the pressure.** A dead station with a tested alarm sounds within one step, and stops when the pressure is back. An installed but untested alarm, and a station without one, say nothing.
7. **It can be followed.** One line per job in the weekly report: which step, where, since when, and the next promised date. No per cent.
8. **Finished weeks stay.** A line that reaches into a finished week is refused before anything is written. So is a change to the goods file once a week has run with an order.
9. **Another job, same code.** An invented second job with goods, steps and places of its own runs from the files alone.
10. **No language model** is needed.

No start week of its own: each line brings one.
