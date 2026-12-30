status: draft
kind: sim
needs: docs/architecture.md, decisions/failures-reach-the-water-acceptance.md, decisions/failures-reach-the-water-b-acceptance.md, inbox/engineering/2026-12-30-more-reasons-to-stop.md

# What a failure costs, beyond the repair

TLDR: Customers notice and call, a boil-water notice can follow and an authority can act, because today a zone can lose its water and all it costs is a spare part.

The owner asked for this on 2026-12-30, after asking what the point of Smart Maintenance is when everything runs just fine.

## What is there today, read from the code and tried on 2026-12-30
- **The water already suffers.** The sim knows how much water, what pressure and how much chlorine each zone gets (`world.Zones`). All of it is hidden truth.
- **It happens often enough.** I ran 20 invented companies for a little over a year. In 15 of them at least one zone got less than half its water for an hour or more. In 7 of them the chlorine in a zone was under half its usual level for more than two days in all.
- **Almost nothing of it reaches the company.** The weekly report has the total delivered, the storage level and the stopped pumps. The low-pressure alarms tell more once they are in place. Nobody calls, nobody takes a sample, no notice goes out and no authority exists.
- **It costs nothing.** The KPIs count labour and spares only.

## What real waterworks do
- **Customers call.** English water companies got 70,507 calls about the look, taste or smell of the water in 2024, 1.21 per 1,000 people ([DWI](https://www.dwi.gov.uk/what-we-do/annual-report/drinking-water-2024/drinking-water-2024-summary-of-the-chief-inspectors-report-for-drinking-water-in-england/consumer-contacts)). Calls about no water or low pressure are not in that number.
- **Low pressure can lead to a boil-water notice.** Texas and Indiana use 20 psi, about 14 metres of water ([Texas](https://www.tceq.texas.gov/downloads/drinking-water/notices/boil-water/tceq-bwn-quick-guide), [Indiana](https://www.in.gov/localhealth/blackfordcounty/files/dw_boil_water_guidance.pdf)). Indiana recommends two good sets of samples 24 hours apart before it is lifted.
- **No good figure was found for fines.** Look for one, or let the invented rule say that it is invented.

## Want
1. **Customers notice.** No water, weak pressure or a change in taste can make somebody call. More people, a longer time and a worse fault mean more calls, and few call at night. A caller says where they live and what they notice, never why. A few call about nothing.
2. **Samples, if the company takes them.** A sample gives the chlorine at one place at one time, with a small error, and the answer comes later. Where and how often is WaterCo's decision. Until it decides, nobody takes one.
3. **A boil-water notice.** It goes out by the company's written rule, from what the company knows: a call, a sample or an alarm. It has a zone, a start and an end, and it ends only when the rule says so.
4. **An authority.** It acts by its own written rules, on what has been reported to it or what customers tell it: a question, then an order, then a fine. Hiding something it later learns about costs more than reporting it.
5. **The bill, on its own line.** Compensation, notices, extra samples and fines are counted apart from maintenance cost. Each krona points to the event it came from.

| Where | What |
|---|---|
| **Matrix** | how people notice and when they call, how a sample is taken, that a notice and an authority can exist. No limit for water quality |
| **Package, company side** | WaterCo's limits, its sampling plan, its rule for a notice, what it pays customers. WaterCo writes it, not this item |
| **Package, outside the company** | how many people live in each zone, and the authority's rules and fines. Invented, marked as invented |
| **Run** | one line on the list of dated changes, `outside-1-customers` |

## Done when
The checks, with their numbers, are in `decisions/what-a-failure-costs-acceptance.md`, committed before the code. At least:
1. **Same history.** Every finished week is identical. The start week is the first that has not run when this is merged.
2. **The water does not move.** Flow, pressure, chlorine and faults are the same with and without this item, in every step. Later, when the company acts on a call, they may differ.
3. **No fault, few calls.** With every pump healthy for a year, there are only the calls about nothing. Their number is set beforehand.
4. **Worse means more.** Calls never fall as a loss gets longer, deeper or hits more people. One zone without water gives calls from that zone and from no other.
5. **The caller does not know why.** No call names a pump, a cause or anything else hidden. Tested with the words the dashboard already refuses.
6. **No plan, no sample.** Without WaterCo's own files there are calls, and no samples, no notice, no compensation, and nothing breaks.
7. **Only what is known.** A notice, a report to the authority and a fine each point to a call, a sample, an alarm or a report. None points to hidden truth. A low residual that nobody noticed has no consequence.
8. **A notice begins and ends by the rule,** also when the fault is mended long before, and two faults in the same zone do not make two notices.
9. **The bill adds up.** Each cost has one event, no event is paid for twice, and the maintenance cost in the KPIs is the same as before.
10. **It shows.** The weekly report gets calls per zone, open notices and the bill. No names or addresses of customers.
11. **Own luck.** Each call and each sample has its own dice and moves no other event.
12. **Another plant, same code.** The invented second waterworks runs with its own people, limits and authority.
13. The week runs with every language model switched off.

## Limits
- **No pH, coagulant or turbidity.** A stopped pH or coagulant pump still changes nothing in the water. That is chemistry, not consequences, and gets an item of its own.
- **Nobody falls ill.** That is biology, and a later item.
- Limits for water quality are the company's and the authority's. Put none in the code.
- `org/` is not touched. The pull request lists what WaterCo has to decide before samples, notices and compensation can begin.
- The authority is invented. No real authority, law or amount is named as the source of a rule.
- If the pull request gets too big, split it: customers and samples first, then the notice, the authority and the bill.
- If a check fails, report it. Do not tune the numbers until it passes.
- The pull request says nothing about what WaterCo's own weeks would have looked like.

## Place in the queue
After `2026-12-30-more-reasons-to-stop.md`.
