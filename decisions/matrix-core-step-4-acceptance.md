# 2026-12-22: Matrix core step 4, parts and waiting: what "done" means (set before the code)

TLDR: Setting the checks for spare parts and lead times before the code, because today every part is always there and nobody ever waits for one.

No inbox item was written; the owner asked for all core steps (2026-12-22, "Do all core steps"). Design: `docs/design/matrix-core-v2.md`, section 2.6.

- **Model.** A repair needs its part. If one is on the shelf it is set aside for the job at once; if not, the job waits for the next delivery, urgent jobs first. Every part used is ordered again, up to the level the company keeps.
  The supplier promises a date. The true date is drawn when the order is placed and stays in the sim.
- **Company fact, never written down before:** what is kept on the shelf, `org/spares.csv`: 2 bearing sets, 3 seal kits, 1 motor. The one motor is the "workshop spare" already in the log's texts. The others are a guess for the owner.
- **Matrix facts, invented:** true lead times (bearing set and seal kit 3 to 20 days, promised in 7; motor 40 to 110 days, promised in 60). Prices stay as they are. Grease and cleaning need no waiting.
- **What the company sees:** the shift report gets "Waiting for parts": the pump, the part and the supplier's promise. Never the true date.
- **Left out:** approval of an order as a wait of its own (the on-call mandate already makes dear jobs wait), planned stops, framework agreements, stock counting errors.
- **Start:** `core-4-parts`, sim week 4, as steps 1 to 3.
- **Checks (`tests/test_core_parts.py`):**
  6. No motor on the shelf against one, same seeds, 10 seeds, 5 years: pump-days out of service at least 50 % higher, failures within 5 %.
  4a. With 99 of everything on the shelf the result equals step 3 alone, same seeds.
  4b. At every moment: on the shelf + on order - jobs waiting = the level kept; the shelf never goes below zero; no repair that needs a part finishes before it had one.
  4c. Some deliveries come later than promised and some earlier. The report shows the promise; the true date is in no report, KPI or published file.
  4d. Another level in `org/spares.csv` from a later week changes what is ordered from that week, and a finished week is protected as for the other company facts.
  9, 15. As before: replay digests and report files of sim weeks 1 to 3 unchanged; no model involved.
  14. A job whose part is not in the ontology is refused, and so is a part without a lead time or a level on the shelf.
- **If a check fails, it is reported. Nothing is tuned to pass.**

## Amendment 2026-12-22, before any check had been run
TLDR: The supplier now promises 14 days for bearing sets and seal kits and 75 for a motor, because with 7 and 60 three deliveries in four came late, which would not happen in a real plant. True lead times and all checks are unchanged.
