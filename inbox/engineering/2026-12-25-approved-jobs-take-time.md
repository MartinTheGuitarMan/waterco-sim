status: ready
kind: sim
needs: decisions/2026-12-20-criticality.md, decisions/2026-12-22-matrix-core-first.md, inbox/engineering/2026-12-23-company-register.md, inbox/engineering/2026-12-26-every-event-its-own-luck.md

# An approved job takes time, and then it is there

TLDR: The sim learns to carry a job the company has approved, from order to tested and in use, because the alarms and the station 7 telemetry unit were approved on 20 December and the sim knows nothing about them.

## Want
The maintenance manager approved two things (`decisions/2026-12-20-criticality.md`): a separate low-pressure alarm at all seven stations, outside SCADA, and a new telemetry unit at station 7. The same decision
asks for the station 7 integration on paper, checked by somebody else, and function tests every quarter. In the sim nothing has been ordered, nothing arrives and nobody spends an hour on it.

The core has parts, delivery times and jobs for *repairs*. No item in the queue covers *new* equipment. The design already says that approval, delivery, a planned stop and installation are separate waits, for new equipment too
(`docs/design/matrix-core-v2.md`, 2.6).

| Where | What |
|---|---|
| **Matrix** | a job in steps: ordered, delivered, installed, tested, in use. Each step waits for the one before, for goods and for people. A test can fail and be done again |
| **Package, company side** | which jobs are approved, by which decision, which steps, in which order, who does them, from which week. What pressure counts as low, and how often the alarm is tested |
| **Package, hidden side** | when the supplier really delivers. The company only gets the promise |

**What the company gets at the end:** a station with a tested alarm tells the company when the pressure there is low, through that alarm and nothing else. A station without one tells nothing new.

## Done when
The checks, with their numbers, are in `decisions/approved-jobs-acceptance.md`, committed before the code. At least:
1. **No file, no change.** Without approved jobs, replay digests and reports are the same as before.
2. **Steps in order.** Nothing is installed before it has arrived, or in use before a test has passed. "On paper and checked" can be a step that others wait for, and the checker is another person than the writer.
3. **It costs time.** Installation takes hours from people who are at work and have the trade, and those hours are not free for repairs. With a stretched crew it finishes later.
4. **Late is possible.** The real delivery can differ from the promise, over many seeds. The company sees the promise, and the delivery when it comes.
5. **Station by station.** With three of seven done, exactly those three can raise an alarm.
6. **The alarm follows the pressure.** In a test where a station is forced dead, a tested alarm goes off there and an untested or missing one does not.
7. **It can be followed.** The weekly report has one line per approved job: which step, since when, and the next promised date. No percentages, and no true delivery date.
8. **Finished weeks stay.** A job or a change that reaches into a week already run is refused before anything is written.
9. **Another job, same code.** An invented second job with other steps runs from the file alone.
10. The week runs with every language model switched off.

## Limits
- Jocke's guesses in the meeting (two weeks, six weeks, three months) are his opinion. Do not use them as numbers, and do not tune the sim to meet them.
- Delivery times and hours are invented, set before the first run, and say so. Do not tell the owner the real delivery dates.
- Do not enter WaterCo's job. The order of the steps, who does what, the pressure limit and the start week are WaterCo's, and
  come from `decisions/2026-12-25-tier3.md`, item 5. Still open there: the pressure limit, what happens when an alarm comes, and which station is first. Leave them open.
- New equipment does not enter the company's asset register by itself. That is an entry the company makes.
- How telemetry units age and fail is physics and another item. So is a budget for investments.
- No reminders, warnings or advice when a job stands still. The report line says where it is, and that is all.
