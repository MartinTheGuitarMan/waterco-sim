# Miravo, a hands-on trial

TLDR: Miravo 0.20.0 ran as its own service for a short trial. It is good at speaking plant protocols and weak at water. If it ever joins the
Matrix, it should carry our numbers out, not make its own.
Status: **trial, 2026-12-25; nothing adopted.** Sim layer only; the company never sees this document. Asked for by the owner. The order in
`decisions/2026-12-22-matrix-core-first.md` still stands. No Miravo code or model file is in this repository.

## How it was run
The npm package `@litmusio/miravo` 0.20.0, on one machine, bound to localhost, with an MQTT client listening from outside. Everything was
invented for the trial. No seed or week from WaterCo's run was used. Miravo was stopped afterwards.

## One pump with a bearing fault
A 150 m3/h pump at 1,184 rpm, 30 times real speed. The fault `bearing_wear` was started with its gradual lead-in.

| Simulated minutes after the start | Radial vibration, mean (mm/s) | What the messages say |
|---|---|---|
| before | 1.32 | healthy |
| 0 to 20 | 1.21 | healthy; the lead-in is running and nothing announces it |
| 20 to 30 | 1.81 | healthy |
| 30 to 40 | 2.08 (peak 3.03) | `bearing_wear` |
| 40 to 60 | 1.49 | `none`: the fault ended by itself |
| 66 | 0 after the trip | `bearing_seizure`, triggered by hand |

- "Slow" is 30 minutes. The lead-in adds at most 15 % and drowns in the noise until late.
- The slower road is the wear stages, thousands of running hours each. Three pumps at 0, 5,800 and 9,200 hours showed 1.3, 4.2 and 6.4 mm/s.
- A slow fault of our own worked too: a drift from 1.3 to 4.8 mm/s over a simulated day, sent in from outside.

## The four questions
1. **Licence.** `LICENSE` is the GNU AGPL version 3, and the package files say `AGPL-3.0-only`. It was relicensed on 2026-12-12; the oldest
   version looked at (0.16.0, 2026-11-20) was Apache 2.0. The label in its `Dockerfile` still says Apache and LGPL, which looks forgotten.
2. **Does it hang together?** Flow and level do, pressure does not.
   - Pump, tank, pump, wired in a template: the level followed flow in minus flow out within 0.9 m3 over a swing of 29 m3. The outlet pump
     was stopped and the level rose; the inlet pump was stopped and it fell.
   - The tank went from 50 to 79 % and back. The suction pressure of the pump drawing from it is a fixed number, 2 bar, and its discharge
     pressure stayed at 3.7 to 3.8 bar whenever it ran. In the model, pressure is suction plus head, and head depends on speed alone.
   - The pump at 5,800 hours gave 8 % less flow at the same speed, pressure and nearly the same current. There is no pipe network that answers.
   - Machines added one by one are not connected to anything.
3. **Can it take our values?** Yes, with a model file of our own where the values are writable. An invented network was solved with WNTR, and
   49 half-hour steps of flow, pressure, level and vibration were sent in over its HTTP interface. Every value came out on MQTT within a second.
   - Its own pump and tank refuse: writing `flow_rate` or `level_percent` gives "not an available control".
   - MQTT is outward only, so our values go in by HTTP, one value per call.
   - The time stamp is Miravo's clock, not ours, and the interface has no field for it.
4. **Can equipment be added while it runs?** Yes. A single pump, then a pump and tank wired to each other, appeared on MQTT within about a
   second and a half, and the machines already running did not miss a step. Removing the pump cleared its topics.
   - New equipment cannot be wired to what already runs: a template that tried was refused. It has to arrive together with its neighbours.

## Checked again the same evening
- Pressure, with a clearer test: a 20 m tank went from 52 to 87 %, which is 7 m of water or about 0.7 bar. The pump drawing from it stayed at
  2.46 bar. The tank in the first test was only 3 m high, so its level could have moved the pressure by less than 0.1 bar.
- The fault that ends by itself is by design (`duration_s: 600`) and documented, and so is the pressure formula. A pump left in `early_wear`
  had the same fault seven times in ten simulated hours, ten minutes each.

## Verdict
Not now, and not as the physics. WNTR and our own core already do that part better. It could later be the wire between the Matrix and a plant
system, at the chapter 3 condition signals, and it earns that place only if we want OPC UA or Modbus too. For MQTT alone, a plain broker
and a short script are enough.

## Not tested
OPC UA, Modbus and S7; a long run; many machines; Miravo's own faults on top of values that we send in.

## Doc drift, flagged and not fixed
`docs/sim-roadmap.md` says Miravo has "asset physics" and "could sit under WaterCo's plant core". This trial says the opposite for the
hydraulics. The owner decides if that line changes.
