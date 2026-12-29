# Waiting for the maintenance engineers (through Chat): what is still open after the workshop

TLDR: Cutting this item down to what is still open, because the 2026-12-21 workshop classified the three-pump stations and the level transmitters (`decisions/2026-12-21-criticality-workshop.md`, rows added to `org/criticality.csv`).

Still without a class: the 8 booster pumps at the single-standby stations (BS2, BS3, BS5, BS6), waiting for Leif and Amir's review (action 3 of `decisions/2026-12-20-criticality.md`).

**How to answer (Chat):** add rows to `org/criticality.csv` (`scope,class,source`), for example `booster pump@BS2,B,decisions/<the decision>.md`. The most specific row wins; `python -m wpc.assets` rebuilds the register, and the three tests in `tests/test_assets.py` that pin the open list move with the new rows (engineering updates them). `assets.unclassified()` lists what is still open.

Also coming: the walkdown's 60 found assets start unclassified and get their own workshop in sim week 3.

**Owner, 2026-12-22:** the 8 booster pumps go into the same workshop as the walkdown's found assets in sim week 3. Fewer meetings, more effective ones.

**Decided 2026-12-25:** the workshop was held between sim weeks 5 and 6 (`decisions/2026-12-25-criticality-workshop.md`). What is left is for engineering: getting the classes into the register.

**Entered 2026-12-29:** the classes and the finds are in `org/register.csv`, from sim week 10 (`decisions/2026-12-29-asset-list.md`).
