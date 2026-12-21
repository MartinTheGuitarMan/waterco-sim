# 2026-12-21 — Criticality workshop: three-pump stations and level transmitters

Decided by: Maintenance Manager (owner), approving the workshop's recommendation ("Approved. I trust them.").
Workshop: Sara Lindqvist, Johan "Jocke" Bergström, with Leif Holm and Amir Haddad (pumps), Maria Ekström (instruments) and Per "Pelle"
Sjöberg (night callouts). Method as in `decisions/2026-12-20-criticality.md`: safety gate first, then ABC.

## Classifications
| Scope | Class | Why |
|---|---|---|
| Booster pumps at BS1, BS4, BS7 (two duty + one standby each) | B | Real redundancy, but only if the standby works |
| Level transmitters (reservoirs 1–2, water tower 3) | A | Safety gate: a frozen transmitter reads "full" while the reservoir empties; pumps do not start, pressure drops, intrusion risk. The function is critical, not the instrument |

Booster pumps at the single-standby stations (BS2, BS3, BS5, BS6) stay unclassified until action 3 of the criticality decision returns.

## Maintenance consequences
1. **Standby proven, not assumed.** Monthly standby start at BS1, BS4 and BS7, logged. Old units noted: BS1 pump 1 (1994), BS7 standby (1998).
2. **Level transmitters:** calibration programme owned by Maria; plausibility check of level against pump runs (the level-only logic from
   study 1).
3. **BS4 pump 2** is the one that "sounds off" (Pelle, Leif) — covered by the pump hall morning already scheduled.

## For engineering
Add these rows to `org/criticality.csv` and rebuild the register:
```
booster pump@BS1,B,decisions/2026-12-21-criticality-workshop.md
booster pump@BS4,B,decisions/2026-12-21-criticality-workshop.md
booster pump@BS7,B,decisions/2026-12-21-criticality-workshop.md
level transmitter,A,decisions/2026-12-21-criticality-workshop.md
```
Afterwards 8 assets stay unclassified (booster pumps at BS2, BS3, BS5, BS6). The tests in `tests/test_assets.py` pin the 2026-12-20
state (`test_criticality_follows_the_ruling`, `test_open_list`, and the seed rows in `test_chats_case`), so they move with this
decision. The consultancy tried the rows on a branch: the rebuild works; those three tests fail until updated, which is engineering's call.
