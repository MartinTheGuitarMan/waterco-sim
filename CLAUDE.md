# waterco-sim (WaterCo)

Simulated, pre-registered experiments on Water Plant Co, a fictional water utility. First study: virtual pump sensors (can tank
levels alone detect pump degradation at a remote plant?). The follow-up to skylink-station; same method. Status: study 1 pre-registered (2026-10-29), night-host plumbing, simulator, level-only front end, pump attribution and arms (a), (b) and (c) built, arms frozen 2026-11-06, verdict 2026-11-07: not shown (see README).
**Chapter 1 (2026-12-20): WaterCo is also a complete simulated company, told chapter by chapter** (`docs/handoff/2026-12-20-smart-maintenance.md`,
`org/characters.md`, `decisions/`, `inbox/`). The rules about studies 1 and 1b below stay as run. For chapter work: a standalone
sim core (it never depends on ai-henchmen), local first, cloud models allowed as an escalation (Haiku, then Sonnet, then Opus for hard
cases), the sim runs as a night job on the night host (one sim week per night; the owner chose night run only), the day host may be used for compute only after asking the owner first, and Skylink is completed and no longer takes machine time. `decisions/` is what is decided; `inbox/` waits for the owner.
It runs like Skylink: one autonomous daily pass (scheduled on the day host) that runs the compute on the **night host**, in daytime
outside Skylink's night window, following `docs/daily-loop.md`; **offline** (local simulation and analysis, local models only, no
cloud, no internet). Never compute on the day host.

## Who does what
Two sides work on this repo, and they do not see each other's conversations. The repo is the only place both read.

| Work | Who | Branch |
|---|---|---|
| **Company:** meetings, the cast, the company's decisions, what WaterCo orders or writes down (`org/`, `decisions/`, `conversations/`) | Chat | `claude/company-<topic>` |
| **Minor engineering:** test fixes, small bugs, checking pull requests, writing work orders. No result of the sim changes | Chat | `claude/minor-<topic>` |
| **Major engineering:** everything in `inbox/engineering/`, new physics or rules, anything on the hosts | Claude Code | `eng/<date>-<topic>` |

- **One owner per piece of work.** Whoever takes it marks it first: push the branch before the work, with its first commit (the checks, or a line on what is being done). An `eng/` or `claude/` branch on GitHub that is not merged means taken (`claude/miravo-trial` is only kept notes).
- **Look before you start:** `git fetch --prune`, then `git branch -r --no-merged origin/main` and the open pull requests. If the other side is on it, or on the same files, leave it and say so to the owner.
- **A small job that grows** stops and becomes a work order in `inbox/engineering/`. A change to the physics is never small.
- **Dropped it?** Say so in the pull request, or delete your own branch, so the other side can take it.
- The owner can give any job to either side. The owner's yes before a pull request or merge is as under Rules. Since 2026-12-29 `claude/company-*` and `claude/minor-*` branches may be pushed without asking each time, so that the mark is seen.

## Rules
- **Clean-room and generic.** Invented, simulated data only. No real plant, site, client, employer, product or person; no real
  numbers copied from anywhere. If something sounds like a real installation, leave it out.
- **Pre-register before code.** Criteria, thresholds, hypotheses, arms, metrics and seeds go into `docs/success-criteria.md` first,
  in their own commit. After that, changes only in its dated Amendments section, with a reason; never edit a threshold in place.
- **Seeds.** Dev seeds for building and tuning; locked seeds for the verdict only, never read before. Log every locked run in
  `JOURNAL.md`.
- **Every degraded run has a healthy twin** (same seed, no wear). Every model arm has a twin without the model on the same data.
- **Rules first.** Numbers come from scripts against the simulator's truth, never from a model's say-so. Models propose, rules decide.
- **One change at a time**, one logical change per commit, tests green before each commit.
- **Start level-only.** Pump on/off states, current, setpoints or flow meters are later arms, each with its own amendment.
- **The public setup is general**: machines by role, no personal paths, names or emails, no secrets (`.env` is ignored).
- Never push without the owner's go. One standing exception (2026-12-22): `eng/*` branches and their pull requests, after `wpc.pickup guard` and a clean scan (`docs/engineering-pass.md`). `main` is protected on GitHub: changes reach it only by a pull request the owner merges. Public on GitHub (MartinTheGuitarMan/waterco-sim, renamed from water-plant-co on 2026-12-20, MIT) since 2026-11-22: everything committed is public, so keep it generic and invented.
- **Docs live with the company** (chapter 1, 2026-12-20, from `docs/handoff/2026-12-20-smart-maintenance.md`): a change to how WaterCo works is not done until the docs it touches are updated; generated parts (the README status block) sit between markers and belong to the sim; strategy and meeting docs change by dated amendment, not in place; doc drift is flagged, never fixed silently.
- `JOURNAL.md`: one entry per step (why, result, read honestly, decision). `BACKLOG.md`: ranked ideas, five at a time.
