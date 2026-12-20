# Grapevine check, the last pipeline step (2026-12-20)

Criteria set first: `decisions/2026-12-20-grapevine-acceptance.md`. All seven checks pass (`tests/test_grapevine.py`). Counts below: 3 seeds, 52 weeks each, the cast from `org/characters.md`.

| Label | Lines |
|---|---|
| true (a real, developed fault) | 4,967 |
| ahead (a real fault still under 30 % developed) | 1,180 |
| false (a rumour about an asset with no active fault) | 181 |

Rumours heard: 818, of which 181 false, 22 % (configured 20 %, tolerance 10 points).

Faults noticed, over the three years: Nadia 829, Sara 751, Linda 757, Amir 743, Erik 666, Kent 624, Pelle 422, Leif 359, Jocke 71, Maria 90, Viktor 64. Nadia (observation 0.9) notices more than Kent (0.6); Amir (0.85) twice as many as Leif (0.3). Jocke, Maria and Viktor cover only winding faults, which are rare.

"Not yet logged" lines: Pelle 61, Leif 37, Linda 19, Viktor 11, Amir 6, Maria none: Pelle's Friday-from-memory logging shows up as the most unlogged work.

Read honestly:
- **Too chatty.** A mechanical tech notices about five faults a week on average, because many faults are active at once and the notice chance per fault is 15 to 75 %. A real grapevine would be sparser. A cap per person per week is the obvious next knob; I did not add one because the criteria did not ask for it.
- **The truth label `ahead` is common (19 %).** Early faults are active for days before the data shows them, so a character's hunch is often early by design. Whether that matches real life is not something this check can say.
- **The text is templated** (three sentence forms), not in the characters' voices.
- **The guard works, but only inside this repo.** `read_grapevine` refuses a caller without a named pre-registered arm, and a test confirms that no other module under `src/wpc` mentions the grapevine. Nothing stops someone opening the file by hand, which is why the files carry a warning at the top.
