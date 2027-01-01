# 2027-01-01: The asset list on the dashboard, what "done" means (set before the code)

TLDR: Setting the checks for a public page with WaterCo's asset list before the code, because the owner asked for it on 2026-12-29; the main risks are a page that differs from the list, one that shows a week not yet published, and one that says more than the company knows.

Item: `inbox/engineering/2026-12-29-asset-list-on-the-dashboard.md`.

## Choices
- **Built from** what the front page already reads: `org/assets.csv`, `org/register.csv`, the published weekly reports and the status copy. Nothing else.
- **The week** is the sim week in the status copy, as on the front page. With no status there is no published week and no page.
- **A group per place** (the unit an asset stands in), the plant before the network, each in the order of the list. All groups start closed, on every width.
- **Taken off** means an asset that was on the list in an earlier week and is not in this one. It stands with its last cells, outside the counts per class.
- **Entries per asset** counts every entry on `log.html`, corrections too. An entry about an id that was never an asset on the list is counted in one line at the foot of the page, so that the numbers still add up.
- **The way back from the log:** the entry that carries the asset's address on `log.html` links to `assets.html#` and the id.
- **Search** takes words; all must be found. A single letter a, b or c means the class, and a bare number must be a whole word (so that pump 9 is not every year with a 9).

## Checks (`tests/test_assetpage.py`)
1. **All of it, once.** For the published week, every asset `register.at()` gives is on the page exactly once, with name, id, class, type, place, duty, rotating and year as on the list. No other asset is on it, except in the group of those taken off.
2. **The right week.** With an entry from week 10, the pages for weeks 9, 10 and 11 show it not, then, then. Its decision and "taken off" follow the same rule.
3. **Only what the company knows.** Planted hidden-side and truth files beside the inputs never reach the page. The code reads no file of its own and imports neither the walkdown nor the plant.
4. **No spoilers and no people.** No hidden-state word and no name from `org/crew.csv` is on the page. A hidden-state word in a cell of the list stops the build.
5. **The numbers agree.** A, B, C and not classified are as on the front page, the groups add up to the total, and the entries per asset (with the line at the foot) add up to the entries on `log.html`.
6. **The links lead somewhere.** Each link to the log names an asset that has entries there, each link from the log names an asset on the list page, each decision link names a file that exists. No entries, no link: "Nothing in the log yet".
7. **Search works,** in Chrome, at 390 and 1280 px: a name, an id, a place, a class, a type, the filters, an asset's own address, and no hits, which says so. Nothing is wider than the screen.
8. **Without JavaScript** every asset is in the page inside a group that opens by itself (`<details>`). The front page has no script.
9. **Read only.** No form, no fetch, no address outside the repository.
10. **Accessible.** Every control has a label, text is at least 4.5:1, and the class is written as a letter.
11. **Room to grow.** 500 assets: the page is under 1 MB, ready within 1 second and a search takes under 100 ms, in Chrome on the day host.
12. **An empty start.** No `org/register.csv`: built from the starting list. No published week: no page and no link, and the front page is built. A second invented company: built from its own list.
13. **Nothing else moves.** Apart from the links, `index.html` and `log.html` are byte for byte as before (compared with `main` on the published reports). No sim code changes, so no finished week changes.
