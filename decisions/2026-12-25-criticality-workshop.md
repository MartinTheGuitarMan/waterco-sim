# 2026-12-25 — Criticality workshop: the walkdown's 60 finds and the last 8 booster pumps

Between sim weeks 5 and 6; counts from sim week 6. Decided by: Maintenance Manager (owner), on the workshop's recommendations.
Workshop: Sara Lindqvist, Johan "Jocke" Bergström, Leif Holm, Amir Haddad, Maria Ekström, Per "Pelle" Sjöberg, Helena Strand (quality lab).
Method as in `decisions/2026-12-20-criticality.md`: safety gate first, then ABC. A standby counts only if it is proven to work.

## Classes
| Scope | Number | Class | Why |
|---|---|---|---|
| Chlorine contact tank, clear water tank | 2 | A | Safety gate |
| Analysers: residual chlorine, outlet pH, turbidity | 4 | A | Safety gate |
| Filters | 4 | A | Safety gate |
| Station pressure transmitters | 7 | A | How low pressure is seen, as for the telemetry units |
| Filter valves and their actuators | 8 | **A until we are sure** | Nobody knows which way they fail |
| Main switchgear, motor control centre | 2 | A | One of each, and everything hangs off them |
| Intake UPS cabinet | 1 | **A until we know** what it feeds | No purchase record |
| Backup generator, generator fuel system | 2 | A | A standby nobody has proven |
| Booster pumps at BS2, BS3, BS5, BS6 | 8 | **A until the standby is proven,** then B | One duty, one standby |
| Flocculation mixers | 4 | B | Two per line |
| Transformers, air compressors | 4 | B | One duty, one standby of each |
| High-lift pump drives | 4 | B | Same as their pumps |
| Flow meters | 2 | B | |
| Network valve groups (165 valves) | 4 | B | |
| Station heating | 7 | B | A cold station can take the important things down with it |
| Sludge pumps, raw water sampling pump | 3 | C | |
| Spare booster pump in the store | 1 | none | Not installed; goes on the spares list |
| Unapproved computer in the pump hall | 1 | none | Ola Fransson (IT/OT) decides about it |

## Actions
1. **Amir and Jocke:** find out how the filter valves fail, one filter at a time.
2. **Generator:** a load test on a day agreed with Mikael Norén first, then a monthly start, logged. (Jocke)
3. **Leif and Amir:** condition check of the 8 booster pumps and a start of each standby, BS5 first. Report at the next tier 3, in two weeks (action 3 of the 2026-12-20 decision).
4. **After that, a monthly standby start at all seven stations,** logged. BS1, BS4 and BS7 already had this decision (`decisions/2026-12-21-criticality-workshop.md`); no start is in the log yet.

Nobody was named to find out what the UPS cabinet feeds.

## Review
Criticality is not set in stone and is reviewed regularly (owner). Decided:
1. **At the next tier 3, in two weeks:** only the 17 "A until" assets (8 filter valves and actuators, the UPS cabinet, 8 booster pumps).
2. **The whole list in early June,** before the July peak, **and again in December.**
3. **The same week** if something fails in a way nobody expected.

## For engineering
Nothing in `org/` is changed by this file.
- The finds are not in the starting register, so their classes wait for the company register (`inbox/engineering/2026-12-23-company-register.md`).
- The booster pumps' class (`booster pump@BS2`, `@BS3`, `@BS5`, `@BS6`: A) counts from sim week 6. `org/criticality.csv` has no start week, so check that weeks 1 to 5 stay the same before adding rows.

## Amendment, 2026-12-25 (later the same day)
**The next tier 3 is moved** (owner): it is held when Leif and Amir have something to report on the 8 booster pumps (action 3), not in two weeks. The review of the 17 "A until" assets moves
with it, and they stay A until then. June and December stand.

## Amendment, 2026-12-29
**The classes are on the list from sim week 10,** not 6: weeks that have run do not change. The entries are in `org/register.csv` (`decisions/2026-12-29-asset-list.md`).

Word for word: [`conversations/2026-12-25-criticality-workshop.md`](../conversations/2026-12-25-criticality-workshop.md).
