status: draft
kind: sim
needs: decisions/2026-12-29-asset-list.md, docs/dashboard-design.md, inbox/engineering/2026-12-26-log-reader-on-the-dashboard.md, inbox/engineering/2026-12-27-high-lift-pumps-feel-the-level.md

# The asset list on the dashboard

TLDR: The dashboard gets a page with everything WaterCo has on its asset list, one tap from the maintenance log, because today you have to read two CSV files to see what the plant consists of and how critical each thing is.

The owner asked for the asset list on the dashboard on 2026-12-29. **What the page holds is a proposal,** to be changed before this says `ready`.

## What is there today, read from the code on 2026-12-29
- **The list is two files.** `org/assets.csv` is the starting list and `org/register.csv` holds what the company has decided since, each line with its week and its decision. `register.at()` puts them together for any week, and `dashboard.build_model` already does that for the front page.
- **How long it is:** 44 assets in sim week 9. With `decisions/2026-12-29-asset-list.md` in, 102 from sim week 10: 54 A, 41 B and 7 C, and 7 without a year.
- **The log page has an address for each asset,** `log.html#` and the asset id, but only for assets with an entry: 29 of them after sim week 8. For any other id it shows the whole log and does not say why.
- **Every `.html` file at the top of the site is published,** so a new page needs no change to `sitepush.py`.

## Want
- **A page `assets.html`,** linked from the front page under the plant map. Every asset on the list as it was in the last published sim week: name, id, class, type, place, duty or standby, year installed, and how many log entries it has.
- **Grouped by place,** in the order of the plant: intake, treatment lines, high-lift hall and so on to the stations and zones. Closed groups on a phone, with the number of assets and how many are in A, B and C on each.
- **Search and filter** by place, class and type, with one search box. It works at 390 px, at the pump, with a thumb.
- **An address for each asset:** `assets.html#` and the asset id. It opens the group and shows that asset, so that it can be sent to somebody.
- **History, in two parts, kept apart:** what the company decided about it (added, changed or taken off, from which week, with a link to the decision), and a link to its entries in the log. With no entries it says "Nothing in the log yet" and has no link.
- **One tap back.** On `log.html` each asset's history links to its line on the asset list.
- **What is not known is said.** No year is "year not known", no class is "not classified yet".
- **Taken off the list?** It stands in a group of its own at the end, with the week and the decision, because its log entries are still there.

| Where | What |
|---|---|
| **Matrix** | nothing. No physics, no chance, no week changes |
| **Package** | nothing. The page reads what WaterCo has written |
| **Dashboard** | the new page, the link from the front page and the links between list and log |

## Done when
The checks, with their numbers, are in `decisions/asset-list-page-acceptance.md`, committed before the code, and `docs/dashboard-design.md` gets a section on the page. At least:
1. **All of it, once.** Every asset `register.at()` gives for the last published week is on the page exactly once, with every cell as it stands on the list. No asset is on the page that is not on the list, except in the group of those taken off.
2. **The right week.** An entry in `org/register.csv` for a later week changes nothing on the page until that week is published. Tested on the week before, the week itself and the week after.
3. **Only what the company knows.** The page is built from the company's own files and the published weekly reports. Files on the hidden side, planted beside them, are never read. The list is never compared with the real plant, and nothing hints that something is missing or wrong.
4. **No spoilers and no people.** No hidden-state words, no name from the crew file, nothing about who did or wrote what.
5. **The numbers agree.** Assets per class are the same as on the front page, the groups add up to the total, and the entries per asset add up to the number of entries on `log.html`.
6. **The links lead somewhere.** Every link between the two pages opens the right asset, and every decision link names a file that exists. An asset without entries has no link to the log.
7. **Search works,** in a browser at 390 and 1280 px: a name, an id, a place, a class, a type, an asset's own address, and no hits, which says so. Nothing is wider than the screen.
8. **Without JavaScript** the whole list can be read and the groups can be opened. The front page stays free of scripts.
9. **Read only.** No form sends anything, and the page fetches nothing.
10. **Accessible:** labels on the search and filters, contrast 4.5:1, and the class always as a letter, never by colour alone.
11. **Room to grow.** A list of 500 assets, five times today's, loads and filters without a wait you notice. The number is set in the checks.
12. **An empty start.** No `org/register.csv`, no published week, or a second invented company: the page is built or left out, and the front page still works.
13. **Nothing else moves.** The front page and `log.html` are the same as before, apart from the new links. Every finished week is the same.

## Limits
- `org/`, `reportspush.py` and `sitepush.py` are not touched. The pass's guard refuses them.
- No failure rate, MTBF, cost, health or ranking per asset. Which pumps come back is already on the log page.
- No editing, no export and no QR codes. The page shows what is on the list, mistakes included, and gives no advice.
- The pull request shows the page at 390 and 1280 px.

## Place in the queue
After `2026-12-27-high-lift-pumps-feel-the-level.md`: the core comes first, views after.
