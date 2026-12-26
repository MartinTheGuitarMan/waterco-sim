# 2026-12-26: A maintenance log you can read, what "done" means (set before the code)

TLDR: Setting the checks for a public page with the whole maintenance log before the code, because the owner and the team asked for it (`decisions/2026-12-26-readable-log.md`); the main risks are a name nobody chose to show, an entry that gets lost, and a page that says more than the log.

Item: `inbox/engineering/2026-12-26-log-reader-on-the-dashboard.md`.

## Choices
- **Built from** the weekly shift reports on the `reports` branch and the asset register. From `decisions/dated-changes.csv` it takes one number: the week the rule about names starts.
- **Who signs** is an optional fact in `org/how-we-work.csv`, `signs their log entries`: names separated by `;`, or `nobody`. Without it nobody signs. WaterCo writes it, not this item.
- **The rule about names** is `log-2-signed` on the list of dated changes. It starts in sim week 9, the first week that can still be un-run when this is merged.
- **What kind of entry it is** comes from its own text, with the same words the KPIs use: *planned* is a PM or an ordered check, *nothing found* says so, and everything else is a *repair*.
- **The week** in the pictures is the week of the report the entry stands in: the week it was written.
- **A correction** would be written `(time, corrects WO-00012)` and Copilot's text `(time, written by Copilot)`. Nobody writes either today. The page can read them, so that they have a place.
- **An address for each pump:** `log.html#` and the asset id. Without JavaScript it leads to the pump's newest entry.

## Checks (`tests/test_logpage.py`)
1. **All of it, once.** Every entry in the reports is on the page once, letter for letter. The number of entries in each report's heading is the number read. The same number in two reports stops the build.
2. **Only published files.** Planted truth files, data files and night-host files beside the reports never reach the page.
3. **No spoilers.** No hidden-state word, on-call decision or line from the list of stopped pumps is on the page. A gap in the numbers is not mentioned.
4. **No names unless signed.** Without the fact, no name from `org/crew.csv` is on the page or in its source, though the old reports have them. With it, only those people's entries, from the rule's week.
5. **Never per person.** No filter, count, order or picture by who wrote. No "running again" and no repair time.
6. **The pictures add up.** Planned, repairs and nothing found are together the number of entries, for each week and in all. On a fixture they equal a count by hand, and so do the repairs for each pump with two or more.
7. **Search works,** in Chrome, at 390 and 1280 px: a pump, a station, dates, a word, a pump's own address, and no hits, which says so. Nothing is wider than the screen.
8. **Without JavaScript** every entry and both pictures can be read. The front page has no script.
9. **Read only.** No form, no fetch, no address outside the repository.
10. **Accessible.** Every control has a label, each picture has its numbers in text, all text is at least 4.5:1, and the three kinds differ in pattern as well as colour.
11. **A year.** 1,000 entries, three times what a year gives today: the page is under 1 MB, ready within 1 second, and a search takes under 100 ms, in Chrome on the day host.
12. **Unreadable input is not hidden.** A line in the log section that cannot be read, a count that is wrong, a hidden-state word, a path or an email stops the build and names the file.
13. **The report follows.** From the rule's week a log line has a name only for those who sign. All else in the report is byte for byte the same.
14. **Finished weeks stay.** Eight nights on seed 11 give the same files as before.
