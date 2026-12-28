# 2026-12-21: Public dashboard v0, what "done" means (set before the code)

TLDR: Setting the checks for the public dashboard before any code, because the owner decided it (decisions/2026-12-21-public-dashboard-v0.md), the reports push now exists, and Chat's design spec (docs/dashboard-design.md) is the brief; the main risks are invented numbers and spoilers on a public page, so the checks are about what may appear.

- **Scope:** `src/wpc/dashboard.py` builds one static `index.html` (inline CSS, inline SVG, no JavaScript needed to read it) into `site/` from a folder laid out like the `reports` branch plus `org/assets.csv`, `org/maturity.json`, `docs/chronicle.md` and `decisions/`. Nothing is published in this step: enabling GitHub Pages, and pushing the built site anywhere, is the owner's go.
- **Choices:** no web fonts are fetched (the spec's font names come first in the stacks, system fonts follow), so a visitor's browser makes no request but the repo link; the dashboard's colours are the spec's tokens. KPI cards show the "From the log" column only, in SEK (the spec says MSEK/week; one week of one plant's cost is thousands, not millions).
- **Known gaps, stated on the page, not faked:** delivered m³/h and kWh/m³ are not measured yet (chapter 2), MTTR and MTBF read n/a until jobs fail; the grapevine has no "shareable" marker yet, so the coffee-machine section says no quote has been cleared; "Behind the matrix" is left out until its counters exist.
- **Acceptance checks (`tests/test_dashboard.py`, fixtures, no network):**
  1. **Inputs:** only the listed files are read; a planted `.truth.json`, a locked-seed output and a data file in the input folder are never read (checked by making them unreadable or absent from the output).
  2. **No invented numbers:** two fixtures with different report numbers give pages with different numbers; an empty input gives a page with no digits except in dates and structure ("collecting data"), never a sample value.
  3. **KPI cards:** the log column's values appear, a planted truth-column value (a number only in the truth column) never does; "n/a" shows as "no data yet"; under four weeks of data there is no sparkline, from four weeks there is one whose `aria-label` states its numbers.
  4. **No spoilers:** the grapevine's "ground truth is behind this" line, hidden-state words (morale, true wear, floor credibility, ground truth) and every unmarked grapevine line are absent; with no shareable-marked lines the section says none is cleared; a marked line appears with name and role.
  5. **Plant map:** a node for the intake, each treatment line, the high-lift hall, each reservoir or tower and each booster station BS1 to BS7, from `org/assets.csv`; every node carries its class letter or the word "pending" in text (not by colour alone); pending nodes are dashed; counts of A, B, C and pending in the caption equal the register's.
  6. **Maturity radar:** four axes with the values from `org/maturity.json`, an `<svg role="img">` whose `aria-label` states them, and the caption cites Bokrantz et al. (2020).
  7. **Chronicle and decisions:** entries newest first from `docs/chronicle.md`; the latest decisions are listed by their first heading, newest first.
  8. **Accessibility and phone:** `lang`, one `h1`, every SVG has `role="img"` and an `aria-label`, links are real `<a>`, `prefers-reduced-motion` stops the pulse and the flowing pipes, viewport meta present, layout wraps (flex-wrap and auto-fit grids); every text and background colour pair from the tokens passes 4.5:1, computed by script.
  9. **Clean:** no "MOCK-UP" banner, no `/Users/`, no email, no external URL except the repo link; two builds are byte-identical.
  10. **Planted bad input is caught:** a chronicle entry containing a home path or an email makes the build refuse and name the file.
- **Real check:** screenshots at 1280 px and 390 px, read against the mock-up; the owner looks at the result before anything is published.
- **Open for the owner:** turning on GitHub Pages and what it builds from (a `gh-pages` branch or the Pages workflow). Also, for the company side, not mine: the KPI file on the `reports` branch carries a "From the truth" column. The dashboard does not show it, but it is on a public branch, and the owner may want it left out of what the night run publishes.

## Amendment 1 (2026-12-21)
TLDR: The page now keeps the company and the simulation apart, because the owner saw the chronicle mixing them. Company: the chronicle and "Latest company decisions". Simulation: a "Behind the matrix" panel with sim incidents (chronicle entries marked *(sim incident)*) and "Latest engineering decisions". A decision is sim-layer if its title says what "done" means or names its checks, or if its file is listed in `decisions/sim-layer.txt`; everything else is company. The decisions themselves are not edited. New check 11: sim incidents, acceptance decisions and listed files appear only under "Behind the matrix"; company entries and company decisions only above it.

## Amendment 2 (2026-12-21)
TLDR: Long decision lists now show five items and fold the rest into a "Show n more" control instead of cutting them off at a cap, because the owner asked for a "Show more" button; it is the native `<details>` element, so the page still needs no JavaScript. Check 12: with more than five items, five are visible and the rest sit inside one `<details>`; nothing is cut (up to 30 items per list), and the page still contains no `<script>`.

## Amendment 3 (2026-12-21)
TLDR: The plant panel gets one line with the register total and the walkdown's status, because the owner asked for it through the consultancy (`inbox/2026-12-21-dashboard-asset-total.md`); the true plant's numbers stay hidden until the walkdown report exists.
- Check 13: before sim week 2 the line says the register total and that a walkdown is planned; in sim week 2 it says "walkdown in progress (sim week 2)"; from sim week 3 it gives the register total before, the item count after (network valves counted one by one) and the completeness, all computed by script from the two registers; before week 3 none of the true plant's numbers (the after-count, the completeness) appear on the page; the register total equals the count of asset rows in `org/assets.csv`.

## Amendment 4 (2026-12-22, set before the code)
TLDR: Three corrections found while fixing the week 2 findings: the KPI cards read the wrong table, the MTTR card gave the wrong reason for having no number, and the walkdown's numbers would have appeared before its report.
- **Check 14:** when a KPI file holds two tables, the cards show the first ("Log as written"). Until now the second overwrote it, so the page showed the Copilot arm's cost as the log's.
- **Check 15:** an MTTR without a number says it is not measurable from the log yet, not that there were no failures.
- **Check 13, changed:** the true plant's numbers appear when a walkdown report (`reports/walkdown-*.md`) exists, not when sim week 3 begins. That is what amendment 3's TLDR says; the week was a stand-in for it. Until then the line says the walkdown is in progress, with the current week.

## Amendment 5, 2026-12-26 (set before the code)
TLDR: The MTTR card shows a number and how many stops lie behind it once the log can carry it (`decisions/measure-mttr-acceptance.md`, check 10). Check 15 holds for weeks without the column.

## Amendment 6, 2026-12-26 (set before the code)
TLDR: The dashboard gets a second page, `log.html`, with the whole maintenance log, because the owner and the team asked for it (`decisions/log-reader-acceptance.md`). The front page links to it when there are weekly reports, and is otherwise unchanged: it still has no script. The new page has one, for the search only, and can be read without it.
