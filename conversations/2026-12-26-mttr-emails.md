# 2026-12-26: Emails about MTTR

Decision: [`decisions/2026-12-26-mttr.md`](../decisions/2026-12-26-mttr.md)

**From the sim:** that the log has one time field, the trip on line 1's chlorine pump and when its entry was written, that alarms carry a time to the minute, and that two pumps have tripped in six weeks.
**Colour:** the rest, including Amir's ten seconds. Whether the control system also keeps when a pump starts again is not known; Jocke says so himself.

---

*Between sim weeks 6 and 7. An email from the manager to the whole maintenance team.*

**Manager:**

> Hi Team,
>
> I’d like your thoughts and ideas on Mean Time To Repair (MTTR) and how we measure it today and how we should measure it in the future.
>
> BR
> /Martin

**Sara:** Today we don't. The log has one time per job, and you need two to measure anything. I'd want: stopped, work started, running again. Then we see waiting and repairing separately. If it's slow, I want to know *why* it's slow.

**Amir:** Agree with Sara. Where I came from, we had those three. It took ten seconds to fill in.

**Pelle:** Ten seconds times three, at 03:00, with wet hands. The time in the log is when I got round to writing. It's running, that's what counts.

**Maria:** Then the log time isn't a repair time. Line 1's chlorine pump tripped 29 January at 10:53. The entry is from 31 January, 12:52. Was it down for two days? The log can't tell me.

**Jocke:** The control system already has the alarm time, to the minute. Nobody needs to type that one. I have to check if it also keeps when a pump starts again. And no cloud.

**Viktor:** If the alarm time comes by itself, I could scr… I'd be happy to help Jocke, if he wants.

**Linda:** Please don't make it a race. If people get measured on minutes, somebody will drive out alone at night. Measure the waiting, not the person.

**Leif:** Most of them never stop. They leak, and they run. What's the repair time on that?

*The summary the manager got: all agree on the start time from the alarm, on the tech writing when the pump runs again, on never showing it per person, and on counting pumps that never stopped
separately. Sara and Amir also want the time the work started. Pelle and Leif think one new field is enough.*

**Manager:** Let’s run this tomorrow as part of the nightly run

*Does the tech also write when the work started?*

**Manager:** Waiting is next step. Maybe after the workshop
