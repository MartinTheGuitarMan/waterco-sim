# 2026-12-24: A graph viewer, what "done" means (set before the code)

TLDR: Setting the checks for a page that shows the graphs before the code, because the links between cause, defect and job exist but nobody can look at them; it shows a demo life, never WaterCo's own.

Item: `inbox/engineering/2026-12-23-graph-viewer.md`. A viewer only: nothing in the core reads it.

- **Built once and kept:** `python -m wpc.graphview` writes `docs/graph/graph.html` and the still picture `docs/graph/pump.svg`. They are in the repository, so the owner sees the page before it goes out.
  The dashboard copies the page and links to it under "Behind the matrix". Without the file there is no link, and the dashboard is as before.
- **View 1, what can be:** pump types, causes, failure modes, jobs and parts from `ontology/sim.yaml`.
- **View 2, what happened to one pump:** demo seed 101, one year, everything on from the first day, high-lift pump 4. A switch between what the company sees and the truth. WaterCo is not investigating that pump.
- No library: the drawing is made in Python and the page has a few lines of script.

## Checks
1. **Same graph.** Every node and link in the page is in the graph it was built from, the other way round too, and the counts are equal, in both views. A page with a node or a link taken away or added is caught.
2. **Never the live run.** The build refuses the live seed. The page says which seed it shows, and the dashboard refuses to copy a page that says the live one or none. The page is what a new build from that seed gives, to the letter.
3. **By role.** No first name, family name or nickname of the crew is in the page or the picture.
4. **The company's view has no truth in it:** no cause, defect or link to one is visible in it, and its answers do not name a cause.
5. **Six questions.** Every node answers what, where, when, who, how and why, with "not known" where the graph has nothing.
6. **On a phone.** At 360 pixels wide nothing scrolls sideways and the text in the drawing is at least 11 pixels high. Looked at in a browser too.
7. **Static.** No request to any other address, and the page can be read without its script.
8. **Linked in the right place:** once, under "Behind the matrix", not in the company's part. It is published with the dashboard.
