# 2026-12-21: Automatic dashboard publishing, what "done" means (set before the code)

TLDR: Setting the checks for publishing the dashboard automatically after each night, because the owner said "Yes, automate the dashboard update" after the page went live by hand; it is a new automatic push to a public site, so the checks are about what may leave and about never touching `main`.

- **Scope:** `src/wpc/sitepush.py` and one call in `scripts/night_run.sh`, right after the reports push. On the night host: take the `reports` branch as it is on GitHub, build the page from it with the checkout's public company files, and publish the result to the `gh-pages` branch. It runs under the same switch as the reports push (`~/waterco-data/reports-push.on`), so one switch publishes reports and page. It never touches `main`, `reports` or other branches, and never runs inside the checkout's working tree.
- **Order and source:** the page is built from the `reports` branch as pushed (a fresh clone), never from the night's output folder, so the page can only show what the allow-list let out.
- **What goes on `gh-pages`:** exactly `index.html` and an empty `.nojekyll`; the branch mirrors that set, nothing else.
- **Acceptance checks (`tests/test_sitepush.py`, local bare repos, no network, no sim):**
  1. After a night: `gh-pages` on the remote has exactly `index.html` and `.nojekyll`, one new commit, and the page shows the numbers from the `reports` branch fixture.
  2. The page is built from the remote `reports` branch, not from the local output folder: a planted extra file in the output folder (a number only there) never appears.
  3. A page whose text contains a home path, an email or a token-shaped string is refused: nothing is pushed and the result names why.
  4. `main`, `reports` and every other branch are byte-identical before and after.
  5. The author is the no-reply identity; any other git email is refused.
  6. A failed push (remote missing) gives `push_failed` and exit code 0; the night still counts; the next run publishes the latest page as one commit.
  7. Nothing new (same page): no empty commit; the result says `nothing_new`.
  8. If the `reports` branch does not exist or cannot be fetched, nothing is built or pushed (`no_reports`).
  9. The result line is written to `site-push.json`, and `scripts/morning.sh` prints it next to the reports push result.
  10. Planted-bad-output proof: with the page scan removed, the planted leak from check 3 reaches the remote (the test fails if the guard goes).
- **Real check:** the first night after the switch is on: `gh-pages` has a new commit and the live page shows the new sim week; the owner looks at it.
- **Known limits:** the company files (org, docs, decisions) come from the night host's checkout, so they are only as fresh as the last `night-sync.sh push`; the page's chronicle and decisions lag until I sync. The switch is the owner's, as before.
