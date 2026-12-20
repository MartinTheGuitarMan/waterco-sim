# 2026-12-20: README status block generator, what "done" means (set before the code)

- **Who:** Claude Code; the owner approved building the pipeline ("let's build what we have in the pipeline").
- **Scope:** `src/wpc/status.py` rewrites the text between `<!-- status:start -->` and `<!-- status:end -->` in the README: chapter, sim week, maturity per Smart Maintenance dimension (read from `org/maturity.json`), the latest decisions, and the open inbox items. Generated parts belong to the sim; nothing outside the markers is touched.
- **Acceptance checks (in `tests/test_status.py`, all must pass):**
  1. Every byte outside the markers is unchanged, and running it twice gives the same file.
  2. A README without the markers, with two start markers, or with the end before the start is refused with an error and left unwritten.
  3. The block's facts match their sources: chapter and sim week as given, the four maturity numbers from `org/maturity.json`, the three newest decisions by file name with working relative links, and the open inbox items counted from the files (the `.gitkeep` is not an item).
  4. The doc lint finds no dead link in the generated block.
  5. A sim week of none reads "simulation not started yet".
  6. The real README, after a run, differs from before only between the markers.
- **Not in scope:** deciding the maturity numbers (that is a decision by the owner and the engineers), a nightly scheduler.
