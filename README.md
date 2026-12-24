# WaterCo

> *"We postponed the PM for six months. Very busy now. Uh... why is there smoke coming out?"*
>
> **A company may do what it likes. Physics always wins.**

WaterCo is a water utility that does not exist. It has a treatment plant, seven unmanned booster stations, a maintenance department of nine, a coffee machine, and a board that wants "data-driven
maintenance" within twelve months. Its master data is an Excel sheet.

Every night it lives through one week. Pumps wear, people notice things or don't, parts arrive late, and somebody writes "fixed" in the log. In the morning there is a report, and the maintenance
manager has to decide something. Nobody tells him what was right.

**[See how it is going: the dashboard](https://martintheguitarman.github.io/waterco-sim/)** · [The story so far](docs/chronicle.md) · [The conversations](conversations/) ·
[Every decision](decisions/)

<!-- status:start -->
**Now:** chapter 1 (baseline). The latest week, figures and decisions are on the [dashboard](https://martintheguitarman.github.io/waterco-sim/) and in the
[`reports` branch](https://github.com/MartinTheGuitarMan/waterco-sim/tree/reports).
<!-- status:end -->

**WaterCo is the first company to run on the Maintenance Matrix** (a working name): the part underneath that knows how things wear, how work gets done and what it costs, and nothing at all about WaterCo.

## Postpone the PM yourself

You need [uv](https://docs.astral.sh/uv/). It takes a few seconds, with no AI and no internet once it is installed.

```bash
git clone https://github.com/MartinTheGuitarMan/waterco-sim && cd waterco-sim
```

Save this as `try.py` and run `uv run python try.py`:

```python
from wpc import company, core

waterco = company.load()

def failures_a_year(pm_every_days):
    facts = dict(waterco.facts, **{"PM interval (days)": {1: str(pm_every_days)}})   # 0 = never
    firm = company.Company(facts, waterco.crew, waterco.spares)
    lives = [core.alone(seed, days=5 * 365, co=firm) for seed in range(5)]
    return sum(len(life.truth) for life in lives) / (5 * 5)

print(f"PM every 90 days:  {failures_a_year(90):.0f} failures a year")
print(f"PM every 180 days: {failures_a_year(180):.0f} failures a year")
print(f"No PM at all:      {failures_a_year(0):.0f} failures a year")
```

```text
PM every 90 days:  91 failures a year
PM every 180 days: 110 failures a year
No PM at all:      136 failures a year
```

Nobody typed those numbers in. They come out of 34 pumps ageing for five years, five times over. The nasty part is the timing: in our runs, cutting the PM **saved** about 41 crew hours in the
first quarter, and the bill came years later.

## What happened so far

- **The chlorine pump waited for the day shift.** It lost flow one evening. The on-call rule covered cost and said nothing about safety, so it waited. The debrief blamed the paperwork, not the people.
- **It was not the AI.** A technician said Copilot had written the work order. Later, by the coffee machine, he took it back: he wrote it himself, and he does not know that it was the seal.
- **The asset list covered 16 % of the plant.** Four people went out and looked, and came back with a longer list, including a computer in the pump hall that nobody had approved.

Told in full in the [chronicle](docs/chronicle.md). The people are in [`org/characters.md`](org/characters.md).

## How it works

```mermaid
flowchart TD
  M["The Matrix<br/>physics, ageing, how work gets done"] --> R["The run<br/>what really happened"]
  P["WaterCo<br/>its plant, people and decisions"] --> R
  R --> W["The window<br/>only what an instrument or a person noticed"]
  W --> Y["You and the cast<br/>talk, decide, live with it"]
  Y -->|counts from next week| P
```

- **The truth is hidden, and it exists.** The simulation knows why every pump failed. WaterCo only knows what somebody noticed and wrote down. The gap between the two is the interesting part.
- **Rules and chance decide, never a language model.** AI gives the people a voice. It cannot fix a pump, and the whole thing runs with every model switched off.
- **People do the work.** Skill, care, shifts, travel and night work decide how a repair turns out. A bad one wears the pump sooner.
- **Checks come before code,** with a limit that can fail. When one fails, it stays failed and we say so.

More: [how it works](docs/how-it-works.md) · [the core](docs/design/matrix-core-v2.md)

**What it looks like from behind.** One pump, one year, in a demo life that is not WaterCo's own. The company saw four repairs. Three of them were the same misalignment, and nobody found it. [How it is drawn](docs/architecture.md)

<img src="docs/graph/pump.svg" width="360" alt="One pump through a year: a misalignment on the left leads to three of four defects, each repaired by a job, with who did it and the part used">

## The idea behind the Matrix

A leak starts at a seal. Or did it start in a meeting?

> postponed PM → tired technician → crooked seal → leak

To follow it all the way, the Matrix has to deal with more than pumps. **Down the side is what the world is. Across the top is what a company meets it with.**

| | Theory | Technology | Methods | People | Organisation |
|---|---|---|---|---|---|
| **Physics** | why bearings wear | vibration sensor | inspection round | someone who hears it | time to fix it |
| **Chemistry** | how chlorine decays | analyser | sampling plan | someone who trusts the reading | who acts at night |
| **Biology** | what lack of sleep does | lab test | flushing | someone who is tired | the rota |
| **Psychology** | why people keep quiet | a log that is easy to write in | the morning meeting | someone who dares to say it | a boss who asks |

**Limits go up, causes go down.** No decision changes the physics, but a budget meeting can break a seal.

**What belongs where** comes down to four questions:

1. Is it the same at every company? Then it is the Matrix: *how bearings wear*.
2. Can the manager change it, or does the company believe it? Then it is the company: *the PM interval*.
3. Is it true whether anybody knows it or not? Then it is the company's hidden side: *the pump the register forgot*.
4. Did it happen? Then it is the run, and nobody writes it in: *this bearing, that night*.

So a company is a specialized, instantiated knowledge graph of the Matrix's ontology. In plain words: the Matrix says what can exist, WaterCo is one filled-in copy, and a run is what happens to it.

**And everything that happens must answer six questions:** what, where, when, who, how and why. The Matrix knows the true answers. WaterCo has the ones somebody wrote down.

The grid is the map, not the territory: physics is well covered, chemistry is next, biology is almost empty, and psychology is a few fixed habits. [The architecture](docs/architecture.md) says what is built and
what is not.

## Where it is going

**A platform where anyone can build a plant and its people, run it for years, and see what maintenance decisions lead to.** That is the Maintenance Matrix. When a second company, in another industry, runs
without a change underneath, it is a platform. Until then it is a simulation with big plans. [The vision](docs/vision.md)

## What it cannot do

- **Everything is invented.** No real plant, utility, vendor or person. The numbers are plausible, not calibrated against field data.
- **It does not predict your plant.** A result here is a hypothesis for a real one, not a finding about it.
- **People are a handful of numbers,** and the human side is the hardest part to get right.
- **Much is missing.** Leaks take far less water than in real networks, and nobody gets tired or better at their job. We expected overloaded maintenance to spiral, a well-known pattern; our model
  did not show it. We left it untuned and [wrote it down](JOURNAL.md).
- **One plant, one author.** A practitioner's sandbox, not peer-reviewed research.

## Join in

The best contribution is one sentence: **"That would never happen in a real plant."** [Open an issue](https://github.com/MartinTheGuitarMan/waterco-sim/issues) and say why.

You can also pitch a character, a plot twist, a failure mode or a technology, under fictional names. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Behind it

- **[Smart Maintenance](org/maintenance-strategy.md)** is the method WaterCo is trying to learn: data-driven decisions, people's skills, and working together inside the company and outside it
  (Bokrantz et al., 2020). Most demonstrations stop at the first.
- **[Two finished studies](docs/studies.md)** on whether tank levels alone can reveal a worn pump. The first answer was "not shown", the second "yes, with a light check".
- **Find your way:** `decisions/` what is decided · `inbox/` what waits · `org/` the company · `ontology/` what can exist · `src/wpc/` the code · `JOURNAL.md` what was tried, misses included.
- Run by a maintenance manager who is not a developer, with AI assistants as consultants and engineers. MIT licence.

## References

- Bokrantz, J., Skoogh, A., Berlin, C., Wuest, T. & Stahre, J. (2020). Smart Maintenance: an empirically grounded conceptualization.
  *International Journal of Production Economics*, 223, 107534. https://doi.org/10.1016/j.ijpe.2019.107534
- Bokrantz, J., Skoogh, A., Berlin, C., Wuest, T. & Stahre, J. (2020). Smart Maintenance: a research agenda for industrial maintenance
  management. *International Journal of Production Economics*, 107547. https://doi.org/10.1016/j.ijpe.2019.107547
- Bokrantz, J. (2019). *Smart Maintenance – maintenance in digitalised manufacturing*. Doctoral thesis, Chalmers University of Technology.
