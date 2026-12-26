status: ready
kind: sim
needs: docs/architecture.md, decisions/2026-12-22-matrix-core-first.md, inbox/engineering/2026-12-23-company-register.md, inbox/engineering/2026-12-26-every-event-its-own-luck.md

# The rest of WaterCo out of the code

TLDR: Everything that is only WaterCo's moves from the code into WaterCo's package files, because another company cannot use the Matrix while WaterCo's plant lives in it. Nothing that happens at WaterCo changes.

Step 3 of "The way there" in `docs/architecture.md`. Crew, traits, rota, pump rule, stock, pipes and doses have moved already.

## Want
The code knows how a plant works. The package says which plant it is. Read in `src/wpc/` on 2026-12-25:

| Still in the code | Where | Goes to |
|---|---|---|
| The starting asset list: every pump, station and tank, with years | `assets.py`, `build()` | company side: `org/assets.csv`, which already holds exactly this |
| The machines the sim runs | the same function | hidden side, `hidden/plant/` |
| The plant as the walkdown finds it | `assets.py`, `true_plant()` | hidden side, `hidden/plant/` |
| Demand: size, daily peaks, season | `world.py` | hidden side |
| Pump sizes; normal current, vibration and temperature; how hard dosing and backwash run | `world.py` | hidden side |
| Tank volume and each station's share of demand, a second copy | `world.py`, `VMAX`, `SHARES` | gone: `hidden/plant/nodes.csv` has the same numbers |
| Water used in the plant itself (2 %), and how fast the storage is refilled (6 hours) | `world.py` | hidden side, as stand-ins until WaterCo decides, like the doses |
| Travel time to each station | `ontology/sim.yaml` | hidden side |
| Part prices; promised and real delivery times | `kpi.py`, `ontology/sim.yaml` | hidden side (`decisions/2026-12-22-matrix-core-first.md`, amendment) |
| The site's name, and meaning read out of an asset id ("starts with WC1-PL") | `world.py`, `core.py`, `oncall.py`, `worklog.py`, `kpi.py`, `report.py`, `grapevine.py`, `historian.py` | read from the site, area and unit columns |
| "Must have 4 high-lift pumps, 6 to 8 stations" | `assets.py`, `validate()` | a test of WaterCo's files, not a rule for every company |

**Stays in the Matrix:** how things wear, are noticed and are repaired, skills and what traits do, the balance, the water engine, how pipes leak, the *form* of a demand curve, and the one ontology: which kinds
of machines, faults, jobs and parts exist.

**Stays in the code for now, said openly:**
- The way through the plant: intake, high-lift, storage, stations. That is a kind of company, not only WaterCo, and level 2 has no files yet on purpose.
- The dashboard's map and texts. That is a view of WaterCo, not the Matrix.
- Studies 1 and 1b with their own simulator.

Look for more. If it is unclear where a number belongs, leave it and list it in the pull request.

## Order of work
One pull request, one group per commit, checks first.
1. The asset lists, and ids that no longer carry meaning. Everything else hangs on these.
2. Demand, pump sizes, storage.
3. Travel, part prices and delivery times.
4. One package root: all paths come from `package.py`, and pointing it at another folder runs another company.
5. An invented second waterworks, as a test.

**Overlap with the company register (`2026-12-23-company-register.md`), which is built first.** That item decides *who reads what*: the plant or the company's list. It also lets the list change by decision. This item
only moves *where the two are stored*. If the split is not on `main`, stop; do not build it here.

**What follows:** "one window", step 4 in `docs/architecture.md`. Not specified here, and nothing in this item should prepare for it.

## Done when
The checks, with their numbers, are in `decisions/waterco-out-of-the-code-acceptance.md`, committed before the code. At least:
1. **Same history.** On seed 11, replay digests of sim weeks 1 to 8 are the same before and after, and so are the weekly reports and KPI files, byte for byte. The walkdown report is the same too.
2. **The night goes on.** A night state saved by the code before this change is accepted after it, and the next week runs.
3. **Not in the code.** A test finds no WaterCo site, station or asset id in the Matrix's code or in `ontology/`. Exceptions are named in the test, with a reason. It finds a planted one.
4. **Another waterworks.** Invented, with other ids (without dashes), another number of pumps and stations, another demand and other distances. It runs eight weeks with no change to the code, and water and chlorine add up.
5. **The files decide.** For each group moved, a test changes the file and sees the result change.
6. **No hidden default.** A missing file, a missing column, an unknown machine type, a duplicate id or a missing parent stops the run. The message names the file and the row, and all problems come at once.
7. **Finished weeks stay.** A change to a moved file after a week has run with it is refused before anything is written.
8. **Hidden stays hidden.** No path or value from the hidden side reaches a report, KPI, page or the published state, except what already does today: a walkdown report, and a supplier's promised date.
9. **Docs follow.** "Where the code is today" in `docs/architecture.md` and both READMEs under `hidden/` say what is true afterwards.

## Traps seen while reading
- **Row order matters.** Each pump's chance is drawn from its row number, so a sorted file gives another history. Keep the order, and keep the years as written numbers.
- **The night remembers files by name and content.** Renaming `hidden/people.csv`, or adding a column to `nodes.csv` once a week has run with it, stops the next night. Put new facts in new files.
- **A new line in `org/how-we-work.csv` is refused as well,** because the finished weeks did not have it. This item needs none.
- **Some lists are read when the module is imported.** They would keep WaterCo's plant when another package is asked for.

## Limits
- A pure move. No value changes, no machine is added or removed, and no start week is needed. If a digest differs, stop and report it. Do not tune.
- The machines the sim runs and the plant the walkdown finds stay two lists, as today. Do not merge them or make them agree.
- `org/` and `hidden/` keep their names and places. `docs/architecture.md` says "one package folder"; one root with both sides under it does the same job without moving files that many documents link to.
- No change to anything in `org/`, and no decision on WaterCo's behalf.
- The pull request names files and groups, never what a hidden file says about WaterCo.
- No second industry yet; that is step 5 in `docs/architecture.md`. No new tools, no database.
