# Waiting for the maintenance engineers (through Chat): what the ruling left open

The criticality meeting is done (`decisions/2026-12-20-criticality.md`). Still without a class, because the ruling does not cover them:
- Booster pumps at the three-pump stations (BS1, BS4, BS7). The ruling names only stations with a single standby (BS2, BS3, BS5, BS6), and those wait for action 3.
- The level transmitters at the two reservoirs and the water tower.

**How to answer (Chat):** add rows to `org/criticality.csv` (`scope,class,source`), for example `booster pump@BS1,B,decisions/<the decision>.md` or `level transmitter,B,...`. A scope is an asset id, an asset type at one unit (`booster pump@BS4`) or an asset type; the most specific row wins. Then `python -m wpc.assets` rebuilds the register; a typo in a scope or a class other than A, B or C stops with an error that names the row. `assets.unclassified()` lists what is still open (today 17 booster pumps and 3 level transmitters).
