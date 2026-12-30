# Simulation roadmap

What the simulator and its cast should learn to do, as opposed to what the company plans (`org/maintenance-strategy.md`).
Ideas here are not commitments; each becomes a backlog item, and anything that touches a study gets its own pre-registration.

## How the two roadmaps relate
**The company owns levers; the sim owns states.** Levers are what someone in WaterCo can decide: budgets, processes, tools, the on-call
rota. States are what nobody can set: wear, morale, floor credibility, trust in AI, fatigue. The company can only influence states
indirectly and observe them through proxies. The truth lives in the sim; the company sees its shadows.

Beyond that, the line between how the sim evolves and how the company evolves is not always crisp, and does not need to be.
- **The company pulls the sim.** A company chapter cannot start until the sim can represent it. Each chapter in
  `org/maintenance-strategy.md` lists its sim prerequisites; the matching items here are tagged **[for ch. N]**.
- **The sim has its own track.** Realism and mechanics nobody in the company has decided on (better physics, the grapevine, floor
  credibility) are tagged **[sim]**.
- **Some items are both.** They carry both tags. Next to build: whatever the next company chapter pulls. Pure [sim] items when there is room.

## Sim prerequisites by chapter
- **[for ch. 1]** Plant core, demand, wear and faults; maintenance log with messiness; simulated Copilot helper; MTTR/MTBF/cost; shift
  and weekly reports; on-call engineer; tier 1–2 minutes.
- **[for ch. 2]** Production target and delivery accounting; specific energy (kWh/m³) from pump physics; losses per asset; log with
  better structure as an option.
- **[for ch. 3]** Condition signals per failure mode (vibration summary features, temperature, process); criticality data; partner and
  vendor actors; raw waveforms on demand.
- **[for ch. 4]** Asset register as master data; naming drift and ownership; data quality metrics.
- **[for ch. 5]** Forecasts against ground truth; a digital-twin view; joint maintenance–production planning.
- **[for ch. 6]** Agents that propose work and plans; escalation-rate tracking; trust as a measured quantity.

## Human side
- **[sim] [for ch. 3]** **Floor credibility.** A state, not a lever: it can only be earned. A per-person value (the maintenance manager included) that decides how much techs and operators tell them.
  Goes up with time on the floor, hands-on help and kept promises; goes down with slides, spotless overalls and work orders that vanish.
  Some start with credit (an engineer with years at a paper mill), some have to earn it (startup founders in new safety shoes).
  Steers the grapevine: who hears about pump 3 on Tuesday, and who hears nothing until they have been under it themselves.
  A measurable, story-level proxy for the human capital dimension.
- **[sim]** **Morale.** A per-person state (0–1), never visible to the company. Driven by workload, night callouts, recognition,
  tools that help or hinder, decisions that are explained or not, and how changes are introduced. Shows up only through proxies:
  sick days, log quality and delay, response time to callouts, tone at the coffee machine, willingness to try new things, and in the
  end resignations. The maintenance manager has to read it from the signals.
- **[sim]** **Promises.** A promise made and kept gives a small boost to morale and floor credibility; a promise made and broken gives
  a bigger hit than never promising, and it lingers. Example: cake promised for fixing a long-running problem, then forgotten.
- **[sim]** **Recognition levers have context.** Cake after a real success lifts morale (most for those who did the work); cake instead
  of fixing the broken tool lowers it; cake every Friday fades into the norm; recognition by name often lasts longer than cake.
- **[sim]** **More informal channels.** Beyond the coffee machine: the lunch room, the corner by the loading dock, the after-work beer where the
  CFO says something he should not. Each with its own audience and reliability.

## The world outside
- **[sim] [for ch. 2]** **Weather as structured randomness.** Drive demand, raw water temperature and turbidity, storms and cold from
  open historical weather data (e.g. SMHI open data; check the licence and attribute). Real correlations for free: heatwaves → demand
  peaks and warm raw water; storms → power cuts at stations and telemetry loss; cold snaps → frozen stations and burst pipes; heavy
  rain → turbidity and coagulant dosing.
- **Weather seeds.** A historical year is a scenario: "replay summer 2018" as the July test. Download once and commit (or cache with a
  checksum) so the night run stays offline and the same year gives the same weather.
- **A region, not a place.** Weather from "somewhere in western Sweden" is fine; a named town plus a plant like WaterCo's starts to
  look like a real installation.
- **[sim]** **Other real-world rhythms.** Public holidays and school breaks; big televised football finals (half-time flush: a sharp,
  synchronised demand spike and a pressure dip in the network).

## When the machinery breaks
- **[sim]** **Sim incidents become company events.** Failures in the sim layer are not hidden; where plausible they show up in the story:
  the local model playing Copilot writes nonsense (Maria catches it), the night host reboots (a power cut in the server room), the
  historian crashes (holes in the morning report, Jocke grumbles about IT), a local agent misreads an alarm (first line got it wrong,
  debrief at tier 1), the night run does not start (the night shift never turned up).
- **Log both versions.** The technical incident goes in `JOURNAL.md` as what actually happened; the in-world version goes in
  `docs/chronicle.md`, marked *(sim incident)*. Nobody should mistake a crashed historian for a designed experiment, and studies never
  count a sim incident as a result.

## The rewind button
- **[sim]** **`start_over <sim week>`** — rewind the sim state to a chosen sim week, same seed. Decisions, minutes and the chronicle stay;
  the new attempt runs on its own branch (e.g. `rewind/2027-w12-attempt-2`) so the two timelines can be compared afterwards:
  same plant, same failure, different decision.
- **[sim]** **`start_over blank sheet`** — full reset to day one: a new founding with a fresh seed (a new world, new failures), or the
  original seed to replay the same world from scratch. The old timeline is archived (tag + branch), never deleted.
- **Rules for both:** asks for confirmation first, and says what is lost ("Leif will forget the pump hall visit"); logged in the
  chronicle in character ("Time rewound to week 12. Nobody noticed. Leif had a feeling of déjà vu."); **locked study seeds stay locked**,
  so a rewind can never be used to peek at a study's answer.
- The training-simulator use: replay the July peak until you get it right, then compare the timelines in a debrief.

## Other people's WaterCo
- **[sim]** **Run your own WaterCo.** Forks as parallel universes: anyone can run their own instance as maintenance manager.
- **Same seed, different managers.** Shared seeds put everyone in the same plant, the same July peak and the same failing pump;
  comparing timelines shows how differently maintenance managers decide. Valuable for practitioners, and as research data.
- **Scenario packs.** Named, seeded starting points to share: "Summer 2018", "Leif retires", "Budget cut 10 %".
- **Results back to the mother repo.** Chronicle, KPIs and maturity scores via pull request or discussion, with the seed and the
  decisions taken. Not a leaderboard of who won; a record of who chose what, and what happened.
- **What it takes:** one command to start on an ordinary laptop; a rules-only mode with no local models for people without the
  hardware; any pace (real time, one week per night, or faster); clear docs; the clean-room rules apply to every fork.
- Locked study seeds are never part of a public scenario pack.

### Open runs from many companies
A note, not a plan (owner, 2026-12-30). Behind the core.
- **The idea:** other people run their own companies on the Matrix, and the runs are kept as open data. Dozens of them would be a gold mine for AI. **Any kind of company,** not only a waterworks.
- **What is worth most, probably:** the decisions. Many managers meet the same kind of trouble, and the data shows what each one chose and how it went. Pumps that wear out we can simulate ourselves.
- **Read honestly:** the runs show what follows from the Matrix's rules, not how real plants behave.

**True today** (read from the code on 2026-12-30)
- **Licence:** generated data is open under CC BY 4.0 (`decisions/2026-12-20-cost-cap-and-data-licence.md`).
- **Version, half of it.** For each finished week the night saves the commit, the ontology, the package files and the libraries it ran with (`past.py`). That stays on the night host. In public there is only the commit
  of the latest night, in `sim-state.json` on the `reports` branch. The reports themselves do not say which Matrix made them, and one life can hold weeks from several.
- **Decisions are text.** Nothing a program can read links a decision to what happened after it.
- **One kind of company.** The Matrix knows `waterworks` and refuses anything else (`package.py`).

**What another kind of company needs**
- **Can probably be used as they are:** ageing, people, skills, jobs, parts, the on-call rules, and a company as a file.
- **Missing:** its machines and how they fail in `ontology/sim.yaml`, its own way from input to product (the way through a waterworks is in `world.py`), and an engine if something flows that is not water.
- **The test is already chosen:** a second, tiny company in another industry, without a change in the Matrix's code (step 5 of "The way there" in `docs/architecture.md`).

**Suggested, not decided**
- People choose to share, and names stay out.
- Invented companies only. Somebody will be tempted to type in their real plant.
- A version on every run that is shared, so that runs on an old Matrix are not mixed with new ones. The one to think about early, because it is hard to add afterwards.
- The hidden truth is kept back until a run is finished, so that nobody can peek.

## Community timelines
- **[sim]** **Submit an initiative, see it play out.** No fork needed: anyone opens a pull request with an initiative card, the night run
  plays it on the canon seed as its own timeline (e.g. `community/<handle>-bs4-pdm`), and the dashboard shows it next to canon WaterCo the
  next morning: same plant, same failures, their decision. A counterfactual, not a comment-thread opinion.
- **Cards are data, never code.** A YAML card shaped like the Experiment Card: outcome, success metric, constraints, the levers pulled,
  start sim week. Validated by schema; contributors never touch the engine. "The company owns levers, the sim owns states" holds — nobody
  can PR their way to morale = 100.
- **Every lever has a price.** Money, install time, people's hours, and the cast's reaction (Leif has opinions about new sensors). An
  initiative that costs nothing wins every time and teaches nothing.
- **Owner curates.** The owner merges cards into the queue and decides which results, if any, become canon. Not a leaderboard; a record of
  who proposed what and what happened, same as "Other people's WaterCo". Promoted ideas are credited in the chronicle.
- **Guard rails:** a run budget per night (community timelines queue behind canon and the studies); locked study seeds are never used;
  clean-room rules apply to every card; cards carrying real company data are rejected.
- **Order:** after the owner's run has shaken the sim down, alongside Autopilot WaterCo. On a buggy sim, community timelines would mostly
  measure the bugs.

## Seeing the plant
- **[sim]** **Public dashboard — v0 now, grows with the chapters** (`decisions/2026-12-21-public-dashboard-v0.md`). A static page built every morning from the `reports` branch: KPIs, the plant map by
  criticality, maturity radar, chronicle, coffee-machine quotes, and a separate "Behind the matrix" panel for the sim layer. No hidden
  states (morale, true wear, floor credibility) outside a chapter's director's cut. Mock-up: the WaterCo live dashboard design.
- **[sim] [for ch. 5]** **3D view.** The plant as a navigable model in the browser: click a pump for its history, class and latest work
  order. Comes with decision support and the digital twin, when the register and the data are good enough to deserve a model.
- **[sim] [for ch. 5]** **Telemetry on the map and the model.** Near-live on the public page (updated each morning from the reports
  branch; the historian is never exposed); live in the private Grafana on the night host.
- **[sim]** **Director's cut in 3D.** At a chapter's end, switch on the hidden layer: true wear next to what the organisation believed.

## Autopilot WaterCo
- **[sim]** **An all-agent timeline as a control arm.** Same seed, two managers: the owner's timeline, and one where an agent plays the
  maintenance manager and agents play every other role, management included. Compare who caught what, when, and at what cost — and what
  the agents never do (go to the pump hall, keep a promise of cake). An honest answer to "what do humans add in Smart Maintenance?"
- **Order:** the owner runs WaterCo first; a human-run timeline is what finds the sim's bugs. Autopilot comes after, on a sim that has
  been shaken down.
- **Cost:** local models for most roles (night host; day host only after asking the owner), cloud only for the hard decisions, inside the
  monthly cap. Measure the token use of one sim week before promising a full year.
- **Shown side by side** on the dashboard once both exist ("the owner's WaterCo" and "Autopilot WaterCo"), using the rewind button's
  timelines.
- **Different start states, rerun on auto (owner, 2026-12-22).** Once the owner's run is done, Autopilot WaterCo reruns the company from
  different starting points. Candidates: Leif already retired with no knowledge transfer; low floor credibility from day one; half the
  budget, or double the budget and no plan; a good register from the start; no Copilot.
  - **One change at a time**, same seeds across start states, several seeds per start state, so a difference is not just luck. Start
    states, metrics and seeds are pre-registered before the runs.
  - **Not tied to the nightly pace.** One sim week per night is the owner's choice for the story, not a limit of the machine: the plant
    core runs a sim year in about 17 seconds (see "Efficient first" under Platform). The model calls are what auto runs have to budget
    for: rules and small local models for most roles, larger models only for the hard decisions.
  - **Read honestly.** The runs show what follows from the assumptions built into the sim, not how real plants behave. Good for
    surprises and questions, not proof that a strategy works.

## Matrix core v2: physics, flow and people
- **[sim]** **First in line (owner, 2026-12-22): [`docs/design/matrix-core-v2.md`](design/matrix-core-v2.md).** Other new sim capabilities wait
  until the core is done (`decisions/2026-12-22-matrix-core-first.md`). Today maintenance cannot prevent a
  failure; the new core builds failures from age, work quality, inspections, crew hours, parts and root causes, on published models.
- **Main pillar (owner, 2026-12-22):** things and people in the company are realistic. The core carries a proper maintenance flow, done by people
  with skills, shifts, habits and bad days.
- **Order:** (1) ageing, and PM that works, (2) noticing, inspections and early repair, (3) the work-order flow with people, (4) parts and
  waiting, (5) root causes that return. Each goes live from the next sim week after its merge; no waiting for a chapter.
- **After step 3: maintainability from geometry (owner, 2026-12-22).** How long a job takes, and how well it goes, depends on the machine and the room as well as
  the person. Today a seal takes four hours on every pump.
  - **3D for physics, not for show.** The model gives numbers the sim reads: weight, clearance, the order things come apart, tools, lifting, one person or two.
  - **Types, not assets.** Model each pump type once, then place it in its room. The room decides whether the motor comes out without moving its neighbour.
  - **Start with one:** a booster pump in its station. Go on only if the numbers differ enough to change what happens.
  - Invented geometry only; no real product or drawing. The company does not see the model unless someone in the story makes one.
- **Later:** standby pumps that do not start, secondary damage, waiting for new equipment (approval, delivery, planned stop, IT/OT clearance).
- **[company]** **A real CMMS** ([Atlas](https://github.com/Grashjs/cmms), AGPL, as a separate service), only when someone at WaterCo has
  outgrown the Excel log.

## Two ontologies and a bridge
**Amendment 2026-12-23 (owner): the ontology stays in the Matrix.** There is one, `ontology/sim.yaml`. We do not write an `ontology/company.yaml`; if WaterCo ever builds a knowledge graph, it is
WaterCo's own data. The bridge below lives on as "the window" in `docs/architecture.md`. The text under this line is kept as it was. **Open for the owner:** the idea for chapter 4, that WaterCo discovers
it already has an ontology.

- **[sim] [for ch. 4]** **They are already emerging.** Nobody designed them; they came out of the work. Write them down once, from
  what exists, not from a blank page.
- **Company ontology** (`ontology/company.yaml`): what WaterCo knows about itself — site → area → unit → asset, asset types,
  criticality classes, work orders and log entries, roles and characters, meetings and decisions, KPIs. What a real organisation keeps
  in its maintenance system.
- **Sim ontology** (`ontology/sim.yaml`): how things really are — true wear and faults, hidden states (morale, floor credibility,
  fatigue), seeds and timelines, agents and models, sim incidents.
- **The bridge** (`ontology/bridge.yaml`): how the two connect — *observes* (true wear → a reading, a log entry, a technician's "sounds
  off"), *plays* (agent → character), *represents* (true asset → register row, or a missing row), *leaks* (grapevine: ground truth
  filtered through rumour). A formal description of observability.
- **The dependency runs one way.** The sim may refer to anything in the company; the company never refers to the sim's internals. The
  no-spoiler rule, the dashboard rule and the director's cut, as ontology — and the same relation a real plant has to its maintenance
  system.
- **How:** inventory first (tally the types and links that actually exist in the register, decisions, characters and reports), draft the
  three files from that, then lint gently: flag drift in the morning report (a new asset type without a class, a link to something that
  does not exist), never fix it silently.
- In the story this is chapter 4: WaterCo discovers it already has an ontology — **its own, the company one**. It just never knew.
  The sim ontology and the bridge never enter the story: nobody at WaterCo finds out about the Matrix.
- **Timing (owner, 2026-12-22): the sim first, the company not yet.**
  - **The sim ontology comes with matrix core v2,** a small piece per step (design section 2d). It already exists implicitly in `assets.py` (what exists, what feeds what, what belongs to which
    station). Written down, it becomes the sim's one source of truth: later the network geography, drive times to the remote stations,
    the map and the 3D view are drawn from it, not invented beside it.
  - **The company ontology waits.** WaterCo has nothing to build it from yet: a 44-row register it does not trust and a log with a
    dropdown. It has to grow out of the company's own work (walkdown, work orders, RCAs, Leif's notes by asset ID). Earliest trigger:
    when the company trusts its own register, i.e. after the walkdown and the sim week 3 workshop.
  - **The gap is a measure.** How far the company ontology is from the sim's is measurable, like the walkdown's completeness, and
    closing it is part of the story.

## Learning from the runs
- **[sim]** **Skills from simulated experience.** Distil what WaterCo learns into `SKILL.md` files that agents and people can use, e.g.
  facilitating a criticality workshop, running a walkdown, the on-call engineer's mandate, getting an honest maintenance log, knowledge
  capture before a retirement.
- **Evidence before promotion.** Raw material: decisions, the chronicle, debriefs and director's cuts, across many runs and managers
  (see "Other people's WaterCo"). A lesson seen in one timeline is an anecdote; one that holds across many timelines on the same seed is
  a candidate.
- **A skill is an arm.** Run the agents with and without the skill on the same seed; it ships only if it improves the outcome. Same
  discipline as the studies: criteria set before the test.
- **Labelled honestly:** "derived from simulated experience" — a hypothesis for a real plant, not proven practice. Clean-room rules apply.
- **The loop closes:** skills that pass go back into the sim's own agents, so the next timeline starts a little wiser.

## Company growth
- **[sim] [company]** **More plants**, when demand justifies it. Sister plants with the same pump models in different conditions; benchmarking across sites.
- **[sim]** **Another industry**, once WaterCo's smart maintenance journey has run long enough.

## Platform
- **[sim]** **Miravo as an optional plant layer.** [litmusautomation/miravo](https://github.com/litmusautomation/miravo) (Litmus,
  AGPL-3.0) is an open-source plant simulator: asset physics, wear stages, fault precursors and a maintain/reset action, served over
  OPC UA, Modbus, S7, MQTT and Sparkplug B. It has a water-treatment template with a high-hours duty pump. It has no people, logs or
  organisation, so it could sit under WaterCo's plant core, not replace the sim. Condition signals would then come over real industrial
  protocols (MQTT → Telegraf → InfluxDB). Run it as a separate service and talk to it only over a protocol, never vendor its code
  (AGPL). Not before the ch. 1 baseline has settled; consider it when the plant model starts limiting the story, at the latest for the
  ch. 3 condition signals.
- **[sim] [company]** **WNTR for the water network.** [USEPA/WNTR](https://github.com/USEPA/WNTR) (Revised BSD) is a Python package on the
  EPANET engine: hydraulics, water quality, leaks and repairs. The same tool can sit on both sides, with different data:
  - **Sim:** true pressures, flows and chlorine in every pipe, leaks and breaks as events, the true network with coordinates.
  - **Company:** its own hydraulic model, built from its own drawings and register, errors included; what-if and resilience analysis;
    repair strategies. Only if someone in the story decides they need it.
  - **Bridge:** only what an instrument reads. The company's model never sees the sim's network file, and the gap between the two is
    part of the story.
  - The network is invented here; no real or published network is copied. New hydraulics change every number, so it comes between
    chapters with acceptance checks set first, and with a start week on the list of dated changes.
  - **Decided 2026-12-23 (owner):** WNTR, sim side only, in `inbox/engineering/2026-12-23-failures-reach-the-water.md`. The company side waits for the story.
  - Alternative: [EPyT-Flow](https://github.com/WaterFutures/EPyT-Flow) (MIT), same engine, with ready-made sensor faults. Pick one.
- **[sim]** **Open source first (owner, 2026-12-22).** Before building something general, look for a maintained open-source tool. Check
  the licence (permissive: a dependency; AGPL: a separate service over a protocol), that it runs offline on the night host, and that it
  replaces more code than it adds. WaterCo's own rules, characters and story stay our own code.
- **[sim]** **Efficient first, measured (2026-12-22).** Timed on a small cloud machine, 5-minute steps, seed 1: 1 sim week 0.4 s,
  4 weeks 1.3 s, 26 weeks 7.9 s, 52 weeks 16.9 s. The nightly replay from week 1 is therefore cheap and worth keeping, because it makes
  the truth reproducible. So:
  - **Measure a whole night before optimising**, split into plant core, model calls, historian and reports. Model calls are the likely
    cost, but nobody has measured them yet.
  - **Then the largest part first.** For many auto runs: one process per run across the cores; if the core itself becomes the limit,
    compile its time loop (e.g. Numba) before rewriting anything.
  - **Same answer, faster.** The replay digests must not change because of a speed-up.
- **[sim]** **Phone push for tier 3/4 reminders**, if the morning report is not enough.
- **[sim]** **Inference engine watch**, a periodic check that the local inference stack is still the best available.
- **[sim]** **Engineering picks up its own work.** Inbox items and decisions addressed to engineering are picked up from the repo and
  built automatically, without the owner relaying them to Code: a scheduled pass reads new items, plans, builds on a branch with tests
  green, and leaves the result for the owner's go. Rules as now: one change at a time, nothing pushed to `main` without the owner.

## Someday: WaterCo for people who are not technical
A note, not a plan (owner, 2026-12-23). Nothing here starts before the core is done.
- **What it is:** a morning report, people to talk to, and decisions with consequences next week. Nobody has to learn a tool. Test: could Leif use it?
- **In this order:** (1) the core, so decisions have consequences, (2) an AI plugin: talk and decide from the assistant people already use, with the sim running somewhere else,
  (3) a 3D world to walk into, one room first (BS4).
- **Later: a web front end and an MCP server** (owner's idea, 2026-12-26). Two doors into the same house: the MCP server is one way to build the plugin in step 2, the web page is for those who would rather click.
  - Both open onto the "one window" in `docs/architecture.md`, so they show only what the company can see. The hidden side never goes through, however nicely someone asks.
  - Both sit outside the core. The sim still runs without them, and without a model.
  - Suggested order, not decided: the queue, then the one window, then an MCP server that can only read. Decisions through the door come when the sim can act on them.
- **Later: the same three for every company, not only WaterCo** (owner's idea, 2026-12-26). The Matrix provides the form, the company's package fills it.
  - **A website for the company:** what it shows the world, such as who they are, water quality and planned stops. It says what the company believes, so it can be proudly wrong.
  - **MCP:** the door for AI assistants, as above.
  - **Skill files (`SKILL.md`):** the manual for those assistants. One for how to run a week in the Matrix, and one per method (see "Methods as skills" below).
  - **`/new_company`:** a skill that asks a few questions, writes the company's file and tables, and starts it. It rests on "a company is a file" and on the almost empty file named there as a later item.
- **Sound before graphics.** Pump sounds made from the sim's own vibration values, so a pump that is not right can be heard and not just read about.
- **Missing today:** decisions are turned into files by hand, the sim cannot act on them, and setup takes a night host and a terminal. Theirs should be a link.
- **Working name for the platform: Maintenance Matrix** (owner, 2026-12-23). Someday, not now; nothing is renamed. Not "AI driven": the physics drives it and the AI plays the people.
  Check the name properly before it is used in public; there are maintenance products with similar names.
  **2026-12-23:** the owner uses it in the README, marked as a working name. A quick web search found no product with exactly this name, but two close ones in maintenance software: CMMS Matrix (Industrial
  Matrix) and Matrix Engine. That is not a trademark check. Do one, or pick another name, before a release, a domain or money.

### Packages: WaterCo is the first one
The Matrix is the platform and WaterCo is a package on it (owner, 2026-12-23). Later, others build packages and share them.
- **What a package can be:** a company (its machines, people and problems), a cast, or a scenario to try ("half the budget", "the one who knew everything
  retired yesterday"). Scenarios are the easiest to share.
- **Physics stays in the Matrix** (owner, 2026-12-23). A package says which machines it has, how old they are and how they are run. How a machine wears, fails and is repaired
  comes from the Matrix, the same for everyone. A new machine type, or better physics for an old one, is a contribution to the Matrix and not part of a package.
- **More people, better physics.** Everyone who says "that would never happen" improves it for all packages. A contribution needs a source or a reason, a check set
  before the code, and a review. Experience starts the question; votes do not settle it.
- **"Hey! No aerodynamics?"** (owner, 2026-12-23) One sentence in plain words is enough to ask for better physics. What happens to it:
  1. **Sort it.** Is it the same in every plant? Then it is physics. If not, it belongs in a package. Is it already there?
  2. **Ask what it is for.** Physics comes in when a package needs it (fans, ventilation), not because it could be modelled. No need yet: it waits on a list, with thanks.
  3. **Make it buildable.** A published model or a reason, what should happen, and a check that can fail. The one who asked is not expected to write this.
  4. **Build, test, review,** and it is there for every package from the next version. The one who asked is credited.
- **Bring your own engineer.** The work lives in the repo (rules, queue, checks, tests), so any agent or person who can open a pull request can build it. Missing: one rules file that is not
  named after a tool, and a daily pass where the engineer can be swapped. The same checks decide, whoever built it.
- **Three kinds of users:** those who play need a link, those who build a package need plain words, and those who improve the physics need an engineer.
- **Already on the way:** "no company facts in the code" is what makes it possible. When all of WaterCo is in its own files, those files can be swapped.
- **Plain words.** Someone who knows a plant should be able to describe it without being technical.
- **The test is package number two,** in another industry. If it needs a change in the Matrix's code, the split is not clean yet.
- **Same rules for all:** invented data only, no real plant, company or person; company files may be wrong, physics may not.

### Physics engines plug in
From a talk with the owner, 2026-12-23. Someday, except WNTR, which is decided and queued.
- **The Matrix keeps** the laws (what goes in comes out, is stored or is lost), the ageing and the people. **Engines plug in underneath** and say how a thing runs right now.
- **No single engine for everything.** WNTR for water now. [FMI](https://fmi-standard.org), an open standard for exchanging simulation models, is the candidate for a general plug later.
- **Looked at:** [OpenModelica](https://openmodelica.org), general: water, power, heat and mechanics, with conservation built into every connection, but heavy and with its own language.
  [pandapipes](https://www.pandapipes.org) (BSD), pipe flow with heat. Neither has been tried. Check OpenModelica's licence before any use.
- **The law checks the engine.** Whoever brings one, the Matrix's own balance check decides whether it adds up.
- **Not before** WNTR is not enough, or a second package needs another medium.

### Methods as skills
Ways of working are shared as skill files (`SKILL.md`), one per method (owner, 2026-12-23): TPM, Smart Maintenance, reliability engineering, and more as they are needed.
- **A method is not physics and not a fact.** It is a way of working: what to look at, what to ask, in which order, and when not to use it. The Matrix stays the same with or without it.
- **A company has to learn it.** A skill in the library helps nobody at WaterCo until someone has it, and that takes time, training and somebody who wants to. Then it shapes what that person
  suggests and does. Whether it pays off, the physics decides.
- **It can be tested.** The same company and seeds, with and without the method. This is where skills made from our own runs end up too (see "Learning from the runs").
- **Three users:** the cast (what Sara knows), a player who wants to learn the method, and Autopilot. A player who has not asked for advice does not get any.
- **Written in our own words, with sources.** No copied text from books, papers or courses, and no certificate names used as if they approved it.
- **Small first:** one method, tried on one question.

## The first run is the debug run
The owner's view, 2026-12-23. This run finds what is not realistic, and the core is changed while it goes. When the core is done, a clean run can start from week 1 on finished
physics. This run is then kept as it was, story and mistakes included. When, and whether the people remember anything, is for the owner to decide.
