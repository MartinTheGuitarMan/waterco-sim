status: ready
kind: sim
needs: decisions/2026-12-26-readable-log.md, docs/dashboard-design.md, inbox/engineering/2026-12-26-a-company-is-a-file.md

# A maintenance log you can read on the dashboard

TLDR: The dashboard gets a page where the whole maintenance log can be searched, a history per pump and two pictures, because today you have to read every weekly report to find out what was done to one pump.

Asked for by the owner and settled with the team over coffee (`decisions/2026-12-26-readable-log.md`).

## What is there today, read from the code
- **Every entry is already public**, one line each in the weekly shift reports on the `reports` branch: number, asset, name, time and the text. Nothing new has to leave the night host.
- **The log itself has no name column.** The name in the weekly report is put there by the sim, which knows who wrote what. Nobody at WaterCo has chosen to sign anything yet.
- **An entry is written once.** There are no corrections in the log, and the entries as written hold no Copilot text. The Copilot figures in the KPI file are a comparison, not the log.
- The night publishes every `.html` file at the top of the site, so a new page needs no change to what may be published.

## Want
- **A page `log.html`,** linked from the dashboard, built from the published weekly reports and `org/assets.csv` and nothing else. Every entry, newest first: number, asset id and name, time, and the text word for word.
- **Search and filter** by pump, station and date, with one search box. It works at 390 px, at the pump, with a thumb.
- **A history per pump:** its own address (`log.html#` and the asset id) that can be sent to somebody, with all entries for that pump.
- **Two pictures,** counted from the entries' own text:
  1. **Which pumps come back:** repair entries per pump, for pumps with two or more, most first.
  2. **Planned work against repairs,** week by week. Entries where nothing was found are their own colour, not repairs.
- **Names by choice.** An entry shows a name only when the writer chose to sign it. Who signs is WaterCo's to say, from a week on, in an optional company fact. Without it nobody signs. Entries from before that week show no name.
- **The same rule in the weekly shift report** (owner, 2026-12-26). From the start week a log line there shows a name only when the writer signed it. Reports already published keep their names. The page must therefore
  read lines with and without a name, and never pass on a name from a week before the rule. The on-call decisions in the report keep their names: they say who was on call, not who wrote.
- **Corrections and Copilot** have a place: a correction goes under the original and both show, and Copilot's text says so. Today there are none, so the page shows none and does not pretend.

| Where | What |
|---|---|
| **Matrix** | nothing. No physics, no new chance, no change in what people write |
| **Package, company side** | who signs their entries, from which week. WaterCo writes it, not this item |
| **Dashboard and shift report** | the new page, the link and the two pictures; names by choice in the report's log lines |

## Done when
The checks, with their numbers, are in `decisions/log-reader-acceptance.md`, committed before the code, and `decisions/2026-12-21-dashboard-acceptance.md` gets a dated amendment. At least:
1. **All of it, once.** Every entry in the published weekly reports is on the page exactly once, with the text unchanged, letter for letter.
2. **Only published files.** The page is built from the weekly reports and the register. Planted truth files and night-host files are never read.
3. **No spoilers.** No hidden-state words, no on-call decisions, no "tripped" list. A gap in the entry numbers is neither pointed out nor explained.
4. **No names unless signed.** With no company fact, no name from the crew file is on the page or in its source, old entries included. With one, only those people's entries from that week on.
5. **Never per person.** No filter, count, sorting or picture by who wrote it. No repair time and no "running again" time on this page.
6. **The pictures add up.** Planned, repairs and nothing found sum to the number of entries, per week and in total. The per-pump counts equal a count by hand on a fixture.
7. **Search works.** Tested in a browser at 390 and 1280 px: a pump, a station, a date range, a word in the text, and no hits, which says so.
8. **Without JavaScript** the whole list and the pictures are still readable. The front page stays free of scripts, as today.
9. **Read only.** No form sends anything, and the page fetches nothing.
10. **Accessible:** labels on the search and filters, pictures with their numbers in text, contrast 4.5:1, and nothing told apart by colour alone.
11. **A year of entries** loads and filters without a wait you notice. The number is set in the checks.
12. **Unreadable input is not hidden.** A log line the page cannot read stops the build and names the file.
13. **The report follows.** From the start week, a log line in the shift report has a name only for people who sign. Everything else in the report is the same as before.
14. **Finished weeks stay.** No published report is rewritten. The new rule for the report starts at the next sim week that has not run when it is merged, on the list of dated changes.

## Limits
- `org/`, `reportspush.py` and `sitepush.py` are not touched. The pass's guard refuses them.
- The page shows what people wrote, mistakes included. No tidying, no advice and no marking of an entry as wrong.
- The name of who did the job stays inside the sim as today. Only what is shown changes.
- The pull request shows the page with invented entries, plus one screenshot from the published weeks.
