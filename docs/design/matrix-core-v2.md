# Matrix core v2: physics, flow and people

TLDR: In today's sim, maintenance cannot prevent a failure, and people only appear when the log is written. This describes a core that carries
a proper maintenance system: **physics** (failures follow from what is done), **flow** (work travels from first sign to lesson learned) and
**people** (who behave like people). Realistic things and people are a main pillar of the Matrix (owner, 2026-12-22).
The Matrix is a platform of enablement and physical limitations: it sets what is possible and what it costs, never what WaterCo should do.
Status: **approved as the direction 2026-12-22** (`decisions/2026-12-22-matrix-core-first.md`). Sim layer only; the company never sees this document.

## 1. What the core does today
Read from `src/wpc/world.py`, `worklog.py` and `kpi.py`:

| Today | Consequence |
|---|---|
| Every pump draws faults at the same constant rate (4.25 per pump and year, about one per 2,060 h) | MTBF is mostly an input. The sim week 2 report showed 1,904 h |
| Preventive jobs are written in the log but do not touch the pump | PM has no effect, good or bad |
| Install year, running hours and starts do not affect faults | A pump from 1994 fails as often as one from 2022 |
| Every fault runs its full course before it is repaired | Nobody can gain from finding it early |
| Every repair removes the fault completely | Nothing comes back; a root cause analysis has nothing to find |
| Parts and people are always available | No waiting for parts; no backlog |
| The repair happens first; a technician is then drawn at random to sign it (`author_for`) | One person can be in two places; skill, shift and workload change nothing |
| A person's traits shape the log text and whether Copilot is believed, not the work | Leif's 28 years make no pump run longer |
| Work has no states: no request, plan, schedule or follow-up | No flow to improve, and nothing to learn from |

The idea to replace the first row with is DuPont's: a figure like MTBF is the result of management decisions, not a fixed parameter [1].

## 1b. The structure: three pillars
Set by the owner, 2026-12-22. It follows the established split of dependability into reliability, maintainability and maintenance support [14]; ours is wider on the
third, because people and ways of working are most of the story.

| Pillar | The question | Shows up as | In this design |
|---|---|---|---|
| **Reliability** | How often does it fail? | time between failures | 2.1–2.3 ageing, work effect, delay time; 2.5 causes that come back |
| **Maintainability** | How hard is it to fix? | working time | access, weight, tools, order of work; from geometry later (sim roadmap) |
| **Organisation** | How well do we get it done? | waiting time, and the quality of the work | 2.4 inspections; 2.6 parts and waiting; 2b flow; 2c people |

Availability is the result of all three, never an input. The pillars meet in the job: a cramped pump (maintainability) and a full day (organisation) make a
rushed repair, which makes the next failure come sooner (reliability). In the sim each pillar has its own code and its own checks, and they meet only there.

## 2. The proposed core
**2.1 Defects arrive with age, per failure mode.** Each pump keeps a *virtual age* v per failure mode. Defects arrive with a Weibull hazard,
h(v) = (β/η)(v/η)^(β−1). β > 1 wears out, β = 1 is random, β < 1 is early-life trouble. Nowlan and Heap found several distinct patterns, most of them
not related to age [2]; their percentages describe one airline's items in 1968 [3], so we borrow the shapes, never the numbers.

**Two clocks: hours and starts** (owner, 2026-12-23). Running wears a pump, and so does starting it. Virtual age grows with both: v rises by the hours run plus w for each start, where
w is set per failure mode. Bearings go mostly by hours; seals, couplings and windings also by starts. How often a pump starts is not physics: it follows from
demand, setpoints and how the company runs its pumps. Standing still is a third clock (built 2026-12-26, `decisions/a-standby-can-fail-acceptance.md`). The weights are
invented and follow from general maintenance experience, not from a source; find one before trusting their size.

**2.2 Work changes the age.** After a job, v becomes a·v: a = 0 is as good as new, a = 1 as bad as old. This is Kijima's general repair
[4], later extended to cover preventive and corrective work together [5]. The factor depends on how the work was done: planned or rushed,
right part or not, who did it.

**2.3 A defect takes time to become a failure.** Delay-time modelling splits the process in two: new to detectable defect, then
defect to failure [6, 7]. This is the P-F interval, and the core already has the second stage. New: an inspection can find the defect in time.

**2.4 Inspections and jobs are done by people.** Published versions cover false alarms, missed defects and shortcuts under pressure [8], and
defects planted by the inspection itself [9]. This is where `log_quality`, morale and "PM done" meet the physics.

**2.5 Causes that come back.** Each defect may carry a root cause (misalignment, wrong seal material, standstill between doses). If only the
part is changed, the cause stays and keeps η short. This part is our own design, not taken from a paper.

**2.6 Parts, people and waiting.** Jobs compete for crew hours and parts. The shelf follows simple order-up-to rules, which one review
recommends over the complicated optimisation models it surveys [10]. Lead times vary and are seeded. **The company sees the
supplier's promise; the true date stays in the sim.** Approval, delivery, a planned stop and installation are separate waits, for spares and new equipment alike.

**2.7 The loops.** Less prevention frees hours now and brings more failures later. Pressure to fix fast crowds out improvement; Repenning
and Sterman describe this for process improvement in general [11]. It should *emerge* from 2.1 to 2.6, not be coded in.

## 2b. The flow
Every job is one work order that moves through states, and each move has a person, a time and a reason:

| State | Who | What can go wrong |
|---|---|---|
| Noticed | operator on a round, tech, alarm, inspection | missed, or noticed and never reported |
| Reported | the person who noticed | vague, late, wrong asset |
| Assessed | duty engineer, tier 1 | wrong priority; safety gate |
| Planned | engineer or tech | no plan, wrong part, wrong estimate |
| Waiting | nobody, and that is the point | part, planned stop, access, approval, people |
| Scheduled | tier 1, with production | moved again and again |
| Done | tech with the right skill, on shift | rushed, half done, new defect planted |
| Closed | the same tech | "fixed" |
| Learned from | engineer | never happens |

The company sees only what gets written down. The true states and times stay in the sim, so the gap between them is measurable. MTTR then has real
parts: noticing, deciding, waiting and working. Which states WaterCo formally *uses* is the company's decision; in chapter 1 it has an Excel log.

## 2c. The people
The cast file stays the only source: the same sheet drives the meetings and the data.

**Amendment 2026-12-23 (owner): general in the Matrix, individual in the package.** The Matrix says which traits exist and what they do to the work, the same for every company. Who
has which traits belongs to WaterCo, or to any other company run later. The company side holds what the company believes; the hidden side holds what is true.

- **Time.** Shifts, working hours, travel to stations, leave and sick days. One person does one job at a time.
- **Skill per kind of work,** not one number. It sets the time a job takes, its quality and the chance of the right diagnosis. Leif hears a bearing early
  and writes "fixed"; Viktor writes well and needs help with the coupling. Doing and writing are separate traits.
- **Judgement and habit.** What someone notices, whether they say so, when they call for help, which corners go when the day is full.
- **State.** Workload, fatigue, morale and floor credibility (already on the roadmap) move slowly and act through the points above.
- **Learning.** Skill grows with practice and with working in pairs, and leaves when a person leaves.
- **Rules first.** Traits and states act through seeded rules. Language models write and speak for the characters; they do not decide how a repair went. In meetings the cast
  may add colour, never facts.
- **Fair people.** Traits come from the person's background and experience in the cast file, never from age, gender or origin as such.

The structure in 2b and 2c is our own design, to be checked by the owner against his experience, not taken from a paper.

## 2d. The ontology and the graph
Two different jobs, kept apart:
- **The ontology says what can exist and connect** (`ontology/sim.yaml`): a pump *has* failure modes; a mode *is caused by* a root cause; a job *needs* a skill,
  a part and a stopped pump; a person *has* skills and *works* a shift; a station *is* so many minutes away. The code reads these links from
  here instead of from tables spread over several files, and a check refuses what does not fit: a failure mode with no part, a job nobody can do.
- **The graph says what happened.** Each run leaves its events linked: cause → defect → noticed by → work order → part, person, wait → result → next
  defect. Check 10 (one fault, end to end) is then one walk through the graph, and "why did this seal fail again?" has a true answer to compare with
  the company's root cause analysis.
- **The graph is written by the core, never read by it.** The next event comes from rules and seeds. That keeps runs reproducible and the core fast.
- **Small first.** The ontology grows with the steps, only with what the step needs. A YAML file and an in-memory graph (e.g. NetworkX) are enough; no
  graph database until a question needs one.
- **It holds the truth,** so it stays on the night host with the rest of the hidden state. ~~The company gets its own ontology later, from its own work.~~ Amended 2026-12-23: the ontology stays in the Matrix (`docs/architecture.md`).

## 3. Does it behave? A sketch
[`matrix_core_sketch.py`](matrix_core_sketch.py): 40 pumps, four failure modes, day steps, 10 years, 20 seeds, invented numbers. It is not
the sim. ± is two standard errors.

**Keeping against cutting PM and inspections after year 3** (difference per year):

| Time after the cut | Failures | Crew hours |
|---|---|---|
| 0–3 months | +13 ±8 | −801 ±128 |
| 12–24 months | +44 ±4 | −243 ±71 |
| 4–7 years | +55 ±2 | −18 ±41 |

The saving is real in the first quarter and gone after four years, while the failures stay. **Behaves as hoped.**

**One policy at a time** (uptime against a purely reactive plant, percentage points):

| Policy | Normal crew (26 h/day) | Stretched crew (8 h/day) |
|---|---|---|
| Inspect more, only | +1.40 ±0.18 | +1.47 ±0.25 |
| Plan, only | 0 | 0 |
| PM, only | +0.85 ±0.18 | +2.08 ±0.29 |
| All together | +1.64 ±0.17 | +3.02 ±0.24 |

All together is best, as in DuPont's model. **But two things are missing.** In DuPont's model, more predictive and preventive work *alone* lowered
uptime by 2.4 %, because inspections took mechanics from repairs and what they found was not scheduled [1]. Here it helps. DuPont also reports
strong synergy; here the whole is not more than the sum of its parts. The likely reason: the sketch always puts repairs before inspections,
so nothing is crowded out. In the real core, priority must be a decision somebody makes. ("Plan, only" is zero by construction: with no
inspections there is nothing to plan.)

**No spare motor on the shelf:** pump-days down per year go from 132 to 349, with about the same number of failures. **Behaves as hoped.**
Lead time shows up in downtime, not in MTBF.

The first run gave wrong answers (80 % uptime) because of an ordering bug in the sketch; the numbers above are after the fix. The
parameters were not tuned towards the DuPont result.

## 4. Acceptance checks, before any code
1. **PM matters.** With the same seeds, removing PM changes the failure count.
2. **The slow slide.** Cutting prevention saves hours in the first quarter, and the saving is gone within a set number of years.
3. **DuPont's puzzle.** With a stretched crew and inspections put first, inspecting more without planning is worse than doing nothing. If this
   cannot be shown, say so in the journal; do not tune until it appears.
4. **Early beats late.** A defect found early costs less in hours and downtime than the same defect run to failure.
5. **Causes return.** Changing a seal without removing its cause gives a new seal failure sooner than removing the cause.
6. **Parts matter.** A missing long-lead part lengthens downtime and leaves the failure count about the same.
7. **Limits.** With β = 1 and a = 1, the failure rate matches today's constant rate, within a tolerance set in advance.
8. **Independent check.** Virtual-age results agree with RePyability [12] on a single-pump case.
9. **History kept.** Replay digests of all weeks before the start week are unchanged.
10. **One fault, end to end.** Any fault can be traced from first sign to closed job, with a person, a time and a reason at each step.
11. **Nobody in two places.** No person works outside their shift (unless called in), on two jobs at once, or without the skill the job needs.
12. **People matter.** The same week with a different crew gives a different result, in the direction the cast file says.
13. **It reads true.** The owner reads a week of traced work orders and marks what would not happen in a real plant. This is a judgement, recorded as one.
14. **The model is whole.** Every asset type, failure mode, job, part and skill the core uses is in the ontology, with the links it needs.
15. **Models off.** With every language model switched off, a week runs to the end and every work order still moves, waits and closes. A model never sets
    the state of a pump, a part or a job. It can only reach them the way it would in a real plant: someone reads what it wrote, or takes its
    advice, and acts on it.
16. **No leaks.** No company report, KPI or dashboard text shows virtual age, root cause or the true delivery date.

## 5. How it gets in
- **Own core, borrowed structure.** WOMBAT [13] (Apache 2.0) simulates wind farm maintenance with Weibull failures, crews, travel and
  mobilisation. In its code we found no spare-part stock or repair quality, and it is built around turbines. Learn from its layout; do not depend on it.
- **In steps,** each with a start week on the list of dated changes: (1) ageing, and PM that works, (2) noticing, inspections and early repair, (3) the
  work-order flow with people, hours, skills and backlog, (4) parts and waiting, (5) root causes that return. The core is done when all five are in.
- **When:** now, step by step. Each step is live from the next sim week after its merge. KPIs before and after are not comparable, so the report
  marks the week.
- **Before Autopilot.** Comparing strategies means little until the core is done.

## 6. Limits
- The equations are published; every parameter is invented. Results show what follows from our assumptions, not how real pumps behave.
- Sources marked (abstract) were not read in full. Read them before building the part that rests on them.

## Sources
1. W. Ledet, *The Manufacturing Game*, talk at the Goal/QPC TQM Conference, Boston, 1994. [reliabilityweb.com](https://reliabilityweb.com/articles/entry/the_manufacturing_game). Also W. Ledet and M. Paich, 1994.
2. F. S. Nowlan and H. F. Heap, *Reliability-Centered Maintenance*, United Airlines / US Department of Defense, 1978, AD-A066579. Read through [3].
3. Reliable Media, *The Six Failure Patterns: Nowlan and Heap Explained*, 2026. [reliamag.com](https://reliamag.com/guides/six-failure-patterns-nowlan-heap/)
4. M. Kijima, "Some results for repairable systems with general repair", *Journal of Applied Probability* 26(1), 89–102, 1989. [cambridge.org](https://cambridge.org/core/journals/journal-of-applied-probability/article/abs/some-results-for-repairable-systems-with-general-repair/5C7C34E2AA37E1908CCFC85FE5921EB4) (abstract)
5. "Imperfect maintenance in a generalized competing risks framework", *Journal of Applied Probability*. [cambridge.org](https://resolve-he.cambridge.org/core/journals/journal-of-applied-probability/article/imperfect-maintenance-in-a-generalized-competing-risks-framework/3361B3EA3AA1328BB84445F4E951AF23) (abstract)
6. A. H. Christer and W. M. Waller, "Delay Time Models of Industrial Inspection Maintenance Problems", *Journal of the Operational Research Society* 35, 401–406, 1984. [doi:10.1057/jors.1984.80](https://doi.org/10.1057/jors.1984.80) (abstract)
7. W. Wang, "An overview of the recent advances in delay-time-based maintenance modelling", *Reliability Engineering & System Safety* 106, 165–178, 2012. [ideas.repec.org](https://ideas.repec.org/a/eee/reensy/v106y2012icp165-178.html) (abstract)
8. J. P. C. Driessen, H. Peng and G. J. van Houtum, "Constrained maintenance optimization under non-constant probabilities of imperfect inspections", draft. [cordis.europa.eu](https://cordis.europa.eu/docs/results/321/321868/final1-20150213paper-driessen-ress.pdf) (the draft has no results section; used for the model only)
9. M. Carr and A. H. Christer, "Incorporating the potential for human error in maintenance models", *Journal of the Operational Research Society* 54(12), 1249–1253, 2003. [research.manchester.ac.uk](https://research.manchester.ac.uk/en/publications/incorporating-the-potential-for-human-error-in-maintenance-models/) (abstract)
10. P. A. Scarf, A. A. Syntetos and R. H. Teunter, "Joint maintenance and spare-parts inventory models: a review and discussion of practical stock-keeping rules", *IMA Journal of Management Mathematics* 35(1), 83–109, 2024. [doi:10.1093/imaman/dpad020](https://doi.org/10.1093/imaman/dpad020)
11. N. P. Repenning and J. D. Sterman, "Nobody Ever Gets Credit for Fixing Problems that Never Happened", *California Management Review* 43(4), 64–88, 2001. [doi:10.2307/41166101](https://doi.org/10.2307/41166101) (abstract)
12. D. Knife, *RePyability*, MIT licence. [pypi.org](https://pypi.org/project/repyability/)
13. R. Hammond and A. Cooperman, *WOMBAT*, NREL/TP-5000-83712, 2022. [doi:10.2172/1894867](https://doi.org/10.2172/1894867), [code](https://github.com/WISDEM/WOMBAT)
14. IEC TC 56, *Dependability standards*: reliability and availability, maintainability and supportability. [tc56.iec.ch](https://tc56.iec.ch/dependability-standards/). Terms in IEC 60050-192:2015 (overview read, not the standard)
