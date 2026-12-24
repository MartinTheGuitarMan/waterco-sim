# 2026-12-22 — Tier 1 debrief: line 2 hypochlorite dosing waited for the day shift

Decided by: Maintenance Manager (owner), approving the debrief's seven proposals.
Present: Sara Lindqvist (lead), Johan "Jocke" Bergström (on call), Viktor Nyberg (repair), Maria Ekström, Linda Karlsson, Kent Olsson
(night shift), Helena Strand (quality lab); Leif Holm in the doorway. No blame: the paperwork was followed, and the paperwork was wrong.

## What happened (sim week 2)
- Tue 18:40: low flow and high differential pressure on WC1-PL-L2-DOS02 (line 2 hypochlorite dosing, class A, safety gate).
- On call booked it for the day shift: the pump ran and the spare was well inside the 20,000 SEK mandate. The mandate covered cost only.
- Wed 14:08: Viktor replaced the mechanical seal. The log text was written by Copilot; what was actually checked is not certain.

## Approved actions
1. **Safety line in the on-call mandate:** a fault on a class A asset that can affect water quality is acted on immediately, whatever
   the cost. (Owner: Maintenance Manager. Engineering: `inbox/2026-12-22-matrix-findings-week-2.md`, item 1.)
2. **Safety-gate list on the on-call sheet:** dosing pumps, analysers, level transmitters, station RTUs. (Sara)
3. **Residual chlorine for those hours:** Helena checks the lab and online data; if out of spec, it is handled as a quality deviation. (Helena)
4. **Copilot-written work orders on class A assets** are reviewed by Maria for a period — to know what is true, not to blame. (Maria)
5. **Alarm text on class A assets** says "Class A – safety". (Jocke)
6. **Root cause analysis of the seal failure:** seal faces, material, operating pattern (standstill between doses, crystallisation, dry
   running). Starts with the old seal, if Viktor finds it. (Maria, Sara)
7. **PM review for the dosing pumps, after the RCA:** the programme is judged against the failure mode the RCA finds, not before.
   Until then, check line 1's twin pump (WC1-PL-L1-DOS02) now, since it has the same seal and age. (Sara, Leif)

## Notes
- The approval came with an explicit "good job" to the team.
- This is also a sim incident (`JOURNAL.md`): the on-call logic had no safety rule.

## Amendment, 2026-12-23
Viktor has corrected himself (`decisions/2026-12-23-viktor-coffee.md`): he wrote the entry on WO-00008, not Copilot, and he cannot swear that the seal was the cause. For the
root cause analysis (action 6), the cause is open; only the symptoms stand. Action 4, Maria's review of Copilot-written work orders, was partly based on
the earlier account; whether it stays is the manager's to decide.

The days above are wrong: the alarm came on Wednesday 13 January at 18:40 and the repair was logged on Thursday 14 January at 14:08 (shift report, sim week 2).

Word for word: [`conversations/2026-12-22-chlorine-debrief.md`](../conversations/2026-12-22-chlorine-debrief.md).

## Amendment, 2026-12-24
This is a company event, not a sim incident (owner). A sim incident is when the machinery behind WaterCo fails. Here a pump failed, people followed WaterCo's own mandate, and WaterCo changed it.
