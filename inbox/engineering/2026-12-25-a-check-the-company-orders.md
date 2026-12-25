status: draft
kind: sim
needs: decisions/2026-12-22-matrix-core-first.md, inbox/engineering/2026-12-23-company-register.md, inbox/engineering/2026-12-25-a-standby-can-fail.md

# A check the company orders

TLDR: The company can send people to check or test something, once or every month, and gets back what they found, because the workshop on 25 December decided several checks and the sim cannot carry out any of them.

## Want
Today a pump gets its calendar PM, an operator's round and repairs. Nobody can be sent to look at one particular thing. WaterCo has decided to do exactly that (criticality workshop, 2026-12-25; `decisions/2026-12-21-criticality-workshop.md`):

| Decided | Kind of check |
|---|---|
| A start of each standby, then every month at all seven stations | a test: does it start? |
| A load test of the backup generator, then a monthly start | a test: does it start and carry its load? |
| Condition check of the booster pumps at four stations | a look: does somebody notice anything? |
| Which way the filter valves go when they fail, one filter at a time | a fact about the plant that nobody has written down |

- **A check is a job.** It waits for a person with the trade, takes travel and hours, and those hours are not free for repairs.
- **A test asks the machine,** by the rule in `2026-12-25-a-standby-can-fail.md`.
- **A look uses the person.** What they find follows from the machine's state, their skill and their habits, by the noticing rules that exist. They can miss it, and they can find it and say nothing.
- **A fact is read from the hidden side of the package** and becomes known when somebody has checked. Which way a valve fails is invented, in a file under `hidden/plant/`.
- **What to check is the company's:** a file of its own in `org/`, with what, who, how often, from which week and which decision. Without the file nobody is sent anywhere, as `org/pairs.csv` works today.

## Done when
The checks, with their numbers, are in `decisions/a-check-the-company-orders-acceptance.md`, committed before the code. At least:
1. **No file, no change.** Replay digests and reports are the same as before.
2. **Once and repeated** both work, and stop when the company says so.
3. **It costs time.** With a stretched crew, more checks mean a longer repair queue. A check that does not fit in the week waits, and the report says it is waiting.
4. **The right people.** Named people do it if they are at work and have the trade. Two named people cost two people's hours.
5. **A test tells the truth, a look can be wrong.** Over many seeds, a better observer finds more. Nobody finds anything at a place they did not visit.
6. **What is found goes on as today:** a refusal to start or a reported defect becomes an ordinary job.
7. **The company sees** that the check was done, when, by whom, and what they said. It goes in the log in the fields WaterCo has. No list of what was missed.
8. **What the sim does not model is refused.** A check on a machine without behaviour stops at loading, with a message that names it. It never comes back as "all fine".
9. **Finished weeks stay.** A line that reaches into a week already run is refused before anything is written.
10. The week runs with every language model switched off.

## Limits
- Do not enter WaterCo's checks. Which, when and by whom come from its decision files.
- No new log fields, no reminders, and no advice about how often is right.
- Finding out *why* something failed (the motor on high-lift pump 3) is not a check. The sim has causes, but an investigation is an item of its own.
- The intake UPS cabinet: nobody has been named to find out what it feeds, so it is not in the table.
- The pull request never says what a check at WaterCo would find.
