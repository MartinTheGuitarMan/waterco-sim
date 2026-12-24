status: ready
kind: sim
needs: decisions/matrix-core-step-3-acceptance.md, inbox/engineering/2026-12-23-failures-reach-the-water-c-pipes.md

# Nobody writes work orders from the sofa

## Want
A log entry is written when the person is at work (owner, 2026-12-24: "No sofa writing"). Today `src/wpc/worklog.py` sets the time in the log to the end of the job plus a delay, and does not ask
whether the person is there. In sim week 4 a day tech wrote an entry on a Sunday at 12:52, and another has one on a Saturday at 16:12.

## Done when
- The checks are in `decisions/no-sofa-writing-acceptance.md`, committed before the code.
- An entry is written while its author is on shift, or called in and still there. Otherwise it waits until that person's next shift begins.
- It is never earlier than the end of the work, and each person's habit of writing late stays as it is.
- Over many seeds, no entry falls outside the author's working time. An entry can land in a later week than the job, and then it is in that week's report, not lost and not counted twice.
- Working time comes from the company's files, not from the code.
- Live from the next sim week that has not run when it is merged, on the list of dated changes. Digests of finished weeks are unchanged, sofa entries included.

## Limits
- Do not add a field, a reminder or a rule to WaterCo's log. That the log has one time field, and that it says when somebody wrote and not when the pump was back, is the company's to find out.
- If writing later should make the text worse, that is another item: report whether the code does it today, do not add it here.
- After the physics in the queue.
