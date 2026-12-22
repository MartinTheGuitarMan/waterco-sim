# 2026-12-21: Reports branch push, what "done" means (set before the code)

TLDR: Setting the checks for the night run's push of reports to a `reports` branch before writing any code, because the owner decided "Yes" to the reports branch (decisions/2026-12-21-reports-branch.md) so Chat can read the shift reports; the push goes from the night host to a public repo, so the checks focus on what must never leave.

- **Scope:** a new module `wpc/reportspush.py` and one call at the end of `scripts/night_run.sh`, after a night that ran. It copies a fixed allow-list of report files into a clean worktree of the `reports` branch, commits, pushes. It never touches `main`, never runs inside the repo's working tree, and never reads the historian or the data directory.
- **Allow-list (only these may be copied):** `reports/weekly/*.md`, `reports/grapevine/*.md` (not the `.truth.json` files: they hold what really happened, so the cast and Chat would read spoilers; the owner decides), `reports/kpi/*`, `status.md`, `inbox/*.md` raised by the night, tier 1-2 minutes. Anything else is refused by name, not by pattern of what is forbidden.
- **Overrides for testing:** `WATERCO_REPORTS_REMOTE` (default `origin`), `WATERCO_REPORTS_SRC` (default the night output dir).
- **Acceptance checks (`tests/test_reportspush.py`, a local bare repo as remote, no network, no sim):**
  1. A night with an allow-listed report set: `reports` on the remote gets exactly one new commit with exactly those files.
  2. Planted extras (a historian CSV, a `.env`, a creds file, a log containing a home path, a file under `data/`, a locked-seed output): none reach the remote; the push is refused or the file skipped, and the result names it.
  3. A report whose text contains a home path (`/Users/...`), an email or a token-shaped string: the file is not pushed and the result says why. Clean-room rule, checked by script, not by a model.
  4. `main` and every other branch on the remote are byte-identical before and after.
  5. The author is the global git identity (no-reply address); no personal email in any commit.
  6. Push failure (remote missing): result `push_failed`, exit code 0, the night still counts as done; the next run pushes the backlog as one commit, with no duplicates.
  7. Nothing new to push: no empty commit.
  8. The result line (`pushed`, `nothing_new`, `push_failed`, `refused:<file>`) is written into the next morning's report.
  9. Planted-bad-output proof: a deliberately leaking variant of the allow-list is caught by check 2 (the test fails when the guard is removed).
- **Real check:** the first night after the build (2026-12-22 or later, not tonight's 23:30 run unless it is merged and synced first): `reports` on GitHub holds only the allow-listed files, and Chat can read them. Pushing the code to the night host needs the owner's go.
- **Open for the owner:** the Mini needs a way to push (a deploy key or its own login) that is limited to this repo. That is a credential on the night host; I will not set it up without the owner.

## Amendment 1 (2026-12-21)
TLDR: The allow-list matches `.md` files one folder below `reports/` instead of naming the rumour-log folder, because the existing guard test (`test_the_guard`) forbids that word in any module except the two it names, and the owner's rule is that the sim code never reads that log; the truth files are `.json`, so they still never match. The token scan also ignores hyphens, because it flagged the status page's decision links. Result file and morning report: the night writes `reports-push.json`; `scripts/morning.sh` prints it. The push stays off until the owner creates `~/waterco-data/reports-push.on` and `~/waterco-data/reports-remote` on the night host (the credential step).

## Amendment 2 (2026-12-21)
TLDR: Taking the rumour log and the KPI truth column out of what the night run publishes, because the owner agreed with the recommendation: the dashboard rule says only lines marked shareable and no ground truth may be public, and the raw files broke it.
- **Allow-list:** `reports/weekly/*.md` and `reports/kpi/*.md` by folder name; the rumour log no longer matches. A later step may publish its `[shareable]` lines only, through the same kind of filter.
- **KPI filter (`public_text`):** the published KPI table has two columns (KPI, from the log) and only the rows MTBF, MTTR, labour, spares and total cost; the "from the truth" column, the spares missing / wrong row and the footer counts (failures, trips) stay on the night host.
- **New checks (`tests/test_reportspush.py`):** (11) a planted truth value, the discrepancy row and the footer never reach the remote while the log values do; (12) a planted rumour file with a `[shareable]` line is not pushed. Check 1's file set no longer contains the rumour log. The week 1 versions already on the branch stay in its history (invented data; public history is not rewritten); the next push removes the files from the branch's tip.
- **Dashboard:** its KPI reader accepts the two-column table (the log column is the last one).

## Amendment 3 (2026-12-22, set before the code)
TLDR: The published KPI file keeps its `## ` subheadings, because without them the two tables ("Log as written", "With the local Copilot") look like one table printed twice (`inbox/2026-12-22-matrix-findings-week-2.md`, item 3). Check 13: a file with both tables is published with both subheadings, each above its own table; the truth column, the discrepancy row and the counters still stay home.
