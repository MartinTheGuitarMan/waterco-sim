# Architecture

Status: **approved by the owner, 2026-12-23,** together with the [vision](vision.md). When this page and an older document disagree about what belongs where, this page wins. Changes are dated
amendments, except "Where the code is today", which follows the code. Details: `design/matrix-core-v2.md`. Ideas and order: `sim-roadmap.md`.

## Five parts
Five parts. Each knows only what it needs.

| Part | What it holds | It never |
|---|---|---|
| **1. The Matrix** | what is the same everywhere: the laws (what goes in comes out, is stored or is lost), how things age, how work is done, which skills and traits exist and what they do. Engines for how things run right now plug in underneath (WNTR for water) | knows a company, a name or a plant |
| **2. The package** | one company. *Company side:* what it has, believes and has decided. *Hidden side:* how its plant and its people really are | changes a law |
| **3. The run** | what happened: Matrix + package + seed + decisions, week by week, with cause and effect linked | is edited afterwards |
| **4. The window** | what the company can see of it: an instrument, a round, a log entry, a customer calling. One way only | shows the truth itself |
| **5. The people around it** | the one who decides, the cast that talks (played by AI), reports, dashboard, later a plugin and a 3D world | reads anything but the window, or decides how a repair went |

A decision goes back in as a dated change in the company's files, and counts from the next week.

## A company is a file (owner, 2026-12-26)
One short file names a company and says where its tables are. It is the only way in: the night, the replay and every trial take such a file, and without one they take `waterco.yaml`.

```yaml
name: WaterCo
kind: waterworks
first day: 2027-01-04

company side:               # what they have, believe and have decided
  how we work: org/how-we-work.csv
  crew: org/crew.csv
  who they are: org/characters.md
  spares: org/spares.csv
  assets: org/assets.csv
  criticality: org/criticality.csv
  # these exist once the company has decided something
  register: org/register.csv
  pairs: org/pairs.csv
  checks: org/checks.csv
  approved jobs: org/approved-jobs.csv
  maturity: org/maturity.json

hidden side:                # how it really is
  people: hidden/people.csv
  plant: hidden/plant

rules from week: decisions/dated-changes.csv
```

- **It repeats nothing a table says.** The first day is the only value in it that is not a name or a path. The seed belongs to the run.
- **Code that makes something for the company gets the company side only** (`package.CompanySide`), which knows no hidden path.
- **`rules from week` is the company's own history.** Without the line, every rule in the Matrix holds from its week 1.
- **The night remembers whose weeks it has run,** by name, and refuses another company's file.
- **A mistake in the file stops the run,** with every problem at once. So does a table the company has made in its usual place in `org/` but not named: a decision cannot be left out without a word.

**To start a company:**
1. Make a folder with the tables of the company side and the hidden side. WaterCo's in `org/` and `hidden/` show what each needs.
2. Write `yours.yaml` in that folder, as above, with your own name, a Monday and your own paths. Leave out `rules from week`.
3. Run a week: `python -m wpc.nightrun --company yours/yours.yaml --out runs/yours --no-copilot`. It says everything that is missing or wrong.
4. Run the same line with another `--night` for each week after that. The reports land in `runs/yours/reports/`.
5. When the company decides something, add a line to its tables with a week that has not run yet.

## The grid is the top of the ontology (owner, 2026-12-23)
The grid in the [vision](vision.md) says which kinds of things there are; `ontology/sim.yaml` says which things, and how they connect. To grow into, not to rebuild now:
- **Every entry says which level it belongs to:** a worn bearing is physics, chlorine decay is chemistry, a habit of keeping quiet is psychology.
- **Links cross the levels,** and that is where the story is: *postponed PM* → *tired tech* → *crooked seal* → *leak*. The event graph can then answer which levels a failure went through.
- **What exists is the Matrix's, what a company has is the package's.** The ontology knows what a vibration sensor is; the package says where WaterCo has one, if anywhere.
- **Small first,** as before: an entry is added when a run needs it. No empty boxes are filled for the sake of the grid.

| Level | Today |
|---|---|
| Physics | strongest: wear, two clocks, repair quality; water that adds up, stations, pipes that leak |
| Chemistry | chlorine: dose, mixing and decay; corrosion only as pipe ageing |
| Biology | almost empty: nights lower the quality of work. No tiredness, no bacteria. EPANET-MSX may help, not tried |
| Psychology | fixed habits: care, noticing, telling. No learning (queued), no morale or trust |

## Four levels: from the general to one night
**Amendment 2026-12-30 (owner), in one line:**

```
Company                                          Matrix
< Context ------------- Physics and universal theory >
```

**Amendment 2026-12-23 (owner):** companies are specialized instances of the Matrix.

> **A company is a specialized, instantiated knowledge graph of the Matrix's ontology.** The Matrix's rules make it live, and a run is what then happens.


| Level | Example | Adds |
|---|---|---|
| **1. The Matrix** | pumps, bearings, people, work | what is the same everywhere |
| **2. A kind of company** | water utility | which kinds of things it usually has: stations, dosing, customers |
| **3. A company** | WaterCo | these pumps, these people, these decisions |
| **4. A run** | WaterCo with one seed | this bearing, that night |

- **A level may add and choose, never overrule.** A water utility can have dosing pumps; it cannot have its own version of how a bearing wears.
- **Going down is getting specific, going up is learning.** Something seen in one run may be true for the company, for the kind of company, or for all. It moves up one level at a time, and each step
  needs a check that can fail.
- **Level 2 has no files yet, on purpose.** With one company, nobody can tell what is typical of a water utility and what is only WaterCo. The second company shows it.

## Six questions for everything that happens
**Amendment 2026-12-23 (owner):** what, who, when, where, how, why, plus our Matrix. Zachman's framework (1987 and later) uses the same six to describe a company on paper. Here the company runs,
so the questions have true answers. The grid says what kinds of things exist; the six questions are asked of each thing that happens. They are not a third side of the grid.

| Question | Example: a leaking seal |
|---|---|
| **What** | the asset and what is wrong with it |
| **Where** | pump, station, zone |
| **When** | began, noticed, repaired: three different times |
| **Who** | who did the last job, who noticed, who was told |
| **How** | the mechanism: fitted crooked, worn on one side |
| **Why** | asked again and again; each answer may lie on another level of the grid |

- **The test of the event graph:** for anything that happened, the Matrix can answer all six truthfully. A question it cannot answer shows what the core lacks. Today that is mostly *why* above
  the physics.
- **The company gets the same six questions,** but only the answers somebody noticed or wrote down. The difference between the two lists is what a root cause analysis has to work with.

## Graphs keep it together
**Amendment 2026-12-23 (owner):** graphs are a key method. Four of them, joined by using the same name for the same thing in all four:

| Graph | Says | Belongs to | Today |
|---|---|---|---|
| **What can be** | a pump has a bearing, a bearing needs a part and a skill | Matrix | `ontology/sim.yaml` |
| **What is** | this pump feeds that zone, she works that shift | package, one for each side: believed and true | tables, no links between them; the pipe network comes with WNTR |
| **What happened** | cause → defect → seen by → job → person → part → next defect | run, hidden | `src/wpc/graph.py`; to look at, for a demo life only: `src/wpc/graphview.py`, `docs/graph/` |
| **What the company knows** | what it noticed, wrote down and connected | company, seen through the window | none; the log is a list |

- **The core reads the first two and only writes the third.** What happens next comes from rules and seeds, never from the graph of what has happened.
- **Comparing the third with the fourth** shows what the company missed. That is for studies and for looking back, never shown to the company.
- **There is one ontology, and it stays in the Matrix** (owner, 2026-12-23). A company has words, lists, registers and habits. They say what it calls things, not what can exist, and may be wrong.
- **A company gets a knowledge graph only if it decides to build one.** It is built from what the company can see, costs hours, and is one more thing the company has, like its Excel sheet. It is
  checked against nothing, and shares no code or file with the Matrix's graphs.
- **The method is the point, not the product.** Files and a small library are enough. A graph database waits for a question that needs one.
- **Next, when a run needs it:** the level of the grid on every node, so that *why* can be followed from physics to a meeting; decisions as nodes, so that a failure can be traced to one.

## Where does a fact belong?
1. **Is it the same at every company?** The Matrix.
2. **Could the manager change it with a decision, or does the company believe it?** The package, company side.
3. **Is it true about this plant or person, whether anybody knows it or not?** The package, hidden side.
4. **Did it happen?** The run. Nobody writes it in.

| | Matrix | Package, company side | Package, hidden side | The run |
|---|---|---|---|---|
| **Pump** | how bearings wear | which pumps, PM interval | the pump the register forgot | this bearing failed |
| **Pipe** | how pipes leak | pipe list, material, age | what the list has wrong | the leak in zone 3 |
| **Person** | what pump maintenance is, how people learn | role, shift, who works with whom | how good Leif is, whether he tells | he heard it and said nothing |

## Rules that hold it together
1. **Model and enable. Never interfere.** No help, no punishment, no advice nobody asked for.
2. **It adds up.** Conservation is checked in every step, also for engines somebody else wrote.
3. **Rules and chance decide, never a language model.** A run works with every model switched off.
4. **What has happened stays.** New physics counts from the next week. The night checks it: a finished week that comes out differently stops the run (`past.py`).
5. **A claim needs a check that can fail,** written before the code. A miss is reported, not tuned away.
6. **Steal before you build.** Open source first, behind a narrow interface, licence checked.
7. **Physics has priority** in the queue.
8. **Invented data only.**

## The platform is components (owner, 2026-12-23)
Decouplable as far as possible: take what you need, leave the rest, swap what you do not like. The target, not today's state:

| Component | What it gives | Without it |
|---|---|---|
| **Core** | laws, ageing, work, time | nothing runs; the only one everybody needs |
| **Physics engines** | water now, others later | things still age and fail, but nothing flows |
| **People** | skills, habits, learning, shifts | jobs are done by a standard crew |
| **Company package** | a plant, a crew, a problem | bring your own |
| **Theory** | general maintenance theory, as taught at a university: the shared ground and words for the rest | the core still runs, but nobody can look up why |
| **Methods** | TPM, reliability engineering and others as skill files | the company works as it always has |
| **Cast** | AI voices for the people | reports and decisions without conversations |
| **Data outlets** | log, historian, files, later industrial protocols | read the files of the run |
| **Views** | reports, dashboard, map, 3D | build your own |
| **Study kit** | seeds, healthy twins, truth to score against | play without measuring |

Two examples: a researcher takes core, people and study kit, and no cast or views. A maintenance team takes everything and builds only its own package.

- **Each component says** what it needs, what it gives and its version, and has a simple stand-in, so the rest works without it.
- **Still one repository** until somebody outside wants a single component. Splitting it earlier only costs time.

## General maintenance theory (owner, 2026-12-23)
"Like you study in uni." The same for every company, so it belongs to the Matrix. It is used in two ways that must not be mixed:
1. **How things work** is built into the core: how failures come, what a repair does, what waiting costs. It acts whether anybody knows it or not.
2. **What one ought to do** is a library: when to run to failure, how to choose a PM interval, how to plan. It acts only when somebody at the company has learned it and uses it. The Matrix
   does not reward the book. If the advice is good, it shows in the pumps; if it does not, that is a finding to report.

| Subject | In the core today |
|---|---|
| Failure and reliability: patterns, ageing, redundancy | ageing and random failures; a standby that has stood can refuse to start (`standing.py`) |
| Repair and maintainability | repair quality; access, weight and tools missing |
| Strategies: run to failure, by calendar, by condition, by risk | calendar PM and finding faults early; the rest is for the company to choose |
| Planning, spares and queues | parts, lead times and waiting; planned stops missing |
| Causes and learning | causes that come back; people learn and forget |
| Money over a lifetime | spend; life-cycle cost missing |
| Safety and consequence | rules for critical assets; consequence for the water is queued |
| Organisation and people | skill, shifts, travel, and writing the log at work; workload and morale missing |

- **A company may skip the theory** (owner, 2026-12-23), for good reasons, bad ones or none, and it is allowed to screw up its MTBF. No warning, no block, no hint from the Matrix. It can do so in
  two ways: the pumps really get worse, or they are counted wrong. The Matrix keeps the true figure, and the company sees its own.
- The list doubles as a map of what the Matrix still lacks. A gap is filled when a company needs it.
- One short page per subject, in our own words, with sources: what it says, where the Matrix uses it, which check shows it. No copied course material.

## Underneath: where the parts meet
A part can be taken out, tested alone and replaced without opening the others. They meet only at these places:

| Between | What crosses, and nothing else |
|---|---|
| Matrix ← package | the package's files, checked against the ontology when they are read |
| Matrix ↔ engine | in: the network, what runs and how worn it is, how long. Out: flows, pressures, amounts. The Matrix checks that it adds up |
| Matrix → run | events and states, written and never read back to decide what happens next |
| Run → window → company | what an instrument or a person perceived, with time and place |
| Company → package | a dated decision |

- **Inside the Matrix too:** reliability, maintainability and organisation have their own code and meet only in the job.
- **The test:** each part runs in a test with a stand-in for its neighbours, and a check fails if a part imports something it should not know.
- **As far as possible, not further.** Wear changes the flow and the flow changes the wear, so those two exchange values in every step. That is physics, not bad design: they share numbers, never
  code. An interface is made when something real is to be swapped, not in advance.

## What the platform asks of us already now
Cheap to keep to today, expensive to repair later. None of it means building the platform now.
1. **No company in the Matrix,** not a name, a number or a pump.
2. **Narrow, written interfaces** between the five parts, so each can be swapped: another package, another engine, another view.
3. **Versions.** A run says which Matrix, which package and which seed it used, and can be repeated. The night keeps the commit, the ontology, the package files and the libraries for each week it has run.
4. **One window,** so that nobody's company can see the truth by accident.
5. **Plain files** a person can read, for everything a package holds.
6. **Every event has its own luck.** From `luck-1-own` a random draw is named after what it is about (`src/wpc/luck.py`), so two versions of a company differ only by what was decided and what follows from it. A new rule that needs chance asks there, and never
   puts a number that counts the whole plant, or the hour of a visit, in the name.

## Where the code is today (read 2026-12-23)
| Part | State |
|---|---|
| Matrix | ageing, noticing, people, parts and returning causes built; first live week is sim week 4. The law (`balance.py`) and the first engine (`water.py`, WNTR) from sim week 6, the high-lift pumps against the level in the reservoirs (`highlift.py`, ours) from sim week 11, and chlorine with it (`transport.py`, ours, since WNTR's could not be checked step by step) and pipes that leak (`pipes.py`). From sim week 18 a pump can also stop on a dip in the power, its own protection or a drive (`stops.py`; how good the power is stands in the package) |
| Package, company side | named in `waterco.yaml`, as the hidden side is; rota, crew, shifts, stock and pump control are files in `org/`. The company's asset register is the starting list plus its own entries in `org/register.csv` (made when it decides one), and may differ from the plant (`register.py`). It sends people to look at or test one thing with `org/checks.csv` (made when it orders one, `checks.py`). What is true and nobody has written down is on the hidden side; a fact can also hold from a sim week on (`facts-dated.csv`), and one that says a machine is not there takes it out of the sim from that week. New equipment it has approved goes step by step, from paper to use, by `org/approved-jobs.csv` (made when it has decided the steps, `approved.py`). The starting list is `org/assets.csv`. **Still in code:** nothing known |
| Package, hidden side | `hidden/`: true traits, the machines and what a walkdown finds, sizes, demand, travel, prices and deliveries, the pipe network and the doses (`plant.py` and `water.py` read them). An invented second waterworks runs from files alone (`tests/test_elsewhere.py`). **Still in code, on purpose:** the way through a waterworks (intake, high-lift, storage, stations) in `world.py`, and WaterCo's map and texts in the dashboard and the graph page, which are views |
| Run | reproducible, finished weeks protected, events linked in a graph |
| Window | works, but spread over several modules. No single place says what the company can see |
| People around it | dashboard and reports work. Decisions are turned into files by hand |

## The way there
1. Failures reach the water (queued): the laws and the first engine.
2. Traits move to the package, then skills and learning (queued).
3. **The rest of WaterCo out of the code** (built 2026-12-26): plant, demand, storage and hidden surprises in `org/` and `hidden/`, one root with both sides under it. Since the same day a company is one file that points to them (`package.py`).
4. **One window:** a single module that everything the company sees must pass through.
5. **The test: a second, tiny company** in another industry runs without a change in the Matrix's code.

**When step 5 works, it is a platform.** Until then it is a simulation of WaterCo. After it: a template and a guide for building a company, sharing, the plugin and the 3D world. They are views and
packages on top.
