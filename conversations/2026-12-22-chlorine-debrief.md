# 2026-12-22: Tier 1 debrief, the chlorine pump

Decision: [`decisions/2026-12-22-chlorine-debrief.md`](../decisions/2026-12-22-chlorine-debrief.md)

**From the sim:** the fault on line 2's hypochlorite dosing pump, the on-call decision to wait for the day shift, the mandate that covered cost only, and the text of the work order.
**Colour:** the rest. This was before the rule "colour, never facts", so details such as Helena's check, the old seal, the shaft sleeve and the price of the part are
not evidence. Viktor's line about Copilot was not true; he took it back the next day ([coffee with Viktor](2026-12-23-viktor-coffee.md)). The days are
wrong too: the alarm came on Wednesday 13 January at 18:40, and the repair was logged on Thursday at 14:08.

---

**Manager:** Debrief. I listen.

*Tier 1, Wednesday 07:30, at the board. Sara is leading. Jocke, Viktor, Maria, Linda and Kent from the night shift are here. Helena from the quality lab has invited herself, since this is
about chlorine. The manager is at the back with his coffee.*

**Sara:** Short and factual, no blame. Tuesday 18:40: low flow and high differential pressure on line 2's hypochlorite dosing pump. Jocke, you were on call.

**Jocke:** I got the alarm. The pump was running, the spare was a seal at about 2,000 SEK, well inside the mandate. So I booked it for the day shift. That's what the mandate says: cost.
Nothing in it says dosing is any different from a backwash pump.

**Helena:** It is different. Low flow on hypochlorite means line 2 is under-dosed. I'm checking the residuals for those hours and coming back. Until then I don't know whether we went out of
spec, and I don't like not knowing.

**Kent:** I saw the alarm at night as well. It was acknowledged and booked, so I thought it was handled.

**Linda:** So nobody did anything wrong according to the paperwork, and the paperwork was wrong. That's exactly what worries me.

**Sara:** Viktor, you fixed it the next day.

**Viktor:** Replaced the seal, yes. It looked worn, I think. The text in the log, though… Copilot wrote that. It sounded right, so I took it.

**Maria** *(raises an eyebrow)*: "Checked the shaft sleeve." Did you?

**Viktor:** …Mostly.

*A short silence.*

**Sara** *(at the board)*: Then here's what I have. Five proposals, for the maintenance manager to approve:

1. The on-call mandate gets a safety line: a fault on a class A asset that can affect water quality is acted on immediately, whatever the cost.
2. A short list on the on-call sheet of the safety-gate assets: dosing, analysers, level transmitters, RTUs. So nobody has to guess at 18:40.
3. Helena comes back about the residuals. If we went out of spec, it's a quality deviation and gets handled as one.
4. Maria reviews Copilot-written work orders on class A assets for a while. Not to point fingers, but so we know what's actually true.
5. Alarms on class A assets say so in the alarm text. "Class A – safety" right in the message.

*Everyone looks at the manager. Jocke looks mostly relieved.*

**Manager:** Yes. Add on: Root cause? And does the maintenance program adress it?

*Sara writes two more lines on the board.*

**Sara:** Good questions. Honestly, we've fixed the symptom, not found the cause. What we know: the log says "worn mechanical seal". We don't know that it's true, given the Copilot thing. And
hypochlorite is hard on seals. The usual suspects are crystals forming on the seal faces when the pump stands still, dry running, or the wrong seal material.

**Maria:** Do we still have the old seal? You can see a lot from the faces.

**Viktor:** It's… either in the bin or in my locker.

**Maria:** Go and look. Now, preferably.

**Sara:** And the maintenance programme, no, it doesn't cover it. The PM on the dosing pumps is calendar-based: lubricate and inspect. Nothing about the seal, nothing about checking the dosing
flow. Pelle signed off line 1's dosing pump last week with "PM done". Those two words tell us nothing about what was actually checked.

**Leif** *(who has turned up in the doorway again)*: Line 1 has the same pump. Same age, same seal. If line 2's went, line 1's isn't far behind.

**Sara:** Then I'll add:

6. A root cause analysis of the seal failure. Maria and I, starting with the old seal if Viktor finds it. Material, faces, operating pattern: does the pump stand still between doses?
7. Review the PM programme for the dosing pumps. Add a flow check against the setpoint, and seal inspection at an interval set from what the RCA finds. And start with line 1's twin pump now, before
   it does the same thing.

*She turns to the manager.*

**Sara:** Seven points. Approved?

**Manager:** Approved. Good jobs! Thanks!

*Sara puts down the pen. Jocke looks noticeably relieved, Viktor heads for his locker, and Linda gives a satisfied nod.*
