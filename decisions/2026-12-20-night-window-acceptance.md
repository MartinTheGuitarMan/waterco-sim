# 2026-12-20: Later start and retry on a memory skip, what "done" means (set before the code)

TLDR: Moving the nightly start from 22:00 to 23:30 and retrying hourly until 07:00 when the memory gate skips, because the owner said 22:00 is optimistic with the kids playing on the machine; a skipped night no longer costs the whole night.

- **Scope:** `scripts/night_run.sh` and the launchd plist on the night host. Start 23:30. If the run reports a memory skip, wait one hour and try again; give up at 07:00 local time. Any other result (ran, already ran, error) ends the script at once. `nightrun.py` is unchanged.
- **Overrides for testing:** `WATERCO_PY` (the command that runs a night), `WATERCO_RETRY_SECS` (default 3600), `WATERCO_STOP_HOUR` (default 7).
- **Acceptance checks (`tests/test_night_script.py`, stub command, no sim):**
  1. A stub that reports a memory skip twice and then a run: the script calls it three times and stops.
  2. A stub that reports a run: called once.
  3. A stub that reports "already ran this night": called once.
  4. A stub that errors: called once, nonzero exit passed through.
  5. A stub that always reports a memory skip, with the stop hour set to the current hour: called once, no endless loop.
- **Real check:** the plist on the Mini reads 23:30 and is loaded; the first run at the new time is 2026-12-21 23:30.

## Amendment 1 (2026-12-20)
- **Two changes, same day:** (a) the stop hour is 07:00, not 05:00, because the owner said it is school vacation and the kids may play late; (b) my first script version compared the clock with the stop hour alone, so at 23:30 it would have given up after the first skip. The check is now "evening (from 12:00) or before the stop hour", and the tests set the clock explicitly (`WATERCO_HOUR`) instead of reading it.
