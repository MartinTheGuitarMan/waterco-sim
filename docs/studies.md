# Completed studies

Moved here from the README on 2026-12-23, unchanged.

## Study 1 and 1b: virtual pump sensors

**Can changes in tank level alone act as "virtual sensors" that detect pump degradation, early enough to act and without crying wolf?**

The idea in one line: a tank keeps its own accounts. Level change × tank area = inflow − outflow, so every pump start and stop
leaves a mark in the level's slope, and the size of that mark is the pump's flow. A worn pump moves less water against the same lift.

Start with the most basic version: **tank levels only**, no pump on/off signals, no current, no setpoints, and see how far it goes.
Richer signals are later arms, each pre-registered on its own.

Status: **study 1 answered, 2026-11-07: not shown.** On the 15 locked seeds the primary arm detects 63 % of 20 % wear and 47 % of 10 % wear
(bars 90 % and 70 %), with 0.01 false alarms per pump-month and the right pump every time. The same method without the 30 % demand check on the
reference detects every 20 % and 10 % run (100 %), so levels alone can see pump wear when the reference is not starved; as pre-registered,
that is a finding next to the verdict, not the verdict. Numbers: [`reports/verdict-study1.md`](../reports/verdict-study1.md). Criteria, arms and seeds: [`docs/success-criteria.md`](success-criteria.md).

Study 1b answered, 2026-11-14: **Yes with a light check.** A new study on 30 new locked seeds changed one thing: the reference check screens sensor faults only
and no longer rejects runs because demand moved. The primary arm (b-light) detects 100 % of 20 % wear and 100 % of 10 % wear (bars 90 % and 70 %),
65 % of 5 % wear, with 0.03 false alarms per pump-month and the right pump every time, and every pump got a reference (the full check: 54 %, and 52 % and 47 % detected).
The demand check was the cause (C5 supported, 48 points). This does not overturn study 1's verdict, which stays "not shown, as registered". Numbers:
[`reports/verdict-study1b.md`](../reports/verdict-study1b.md). Criteria: [`docs/success-criteria-1b.md`](success-criteria-1b.md).
