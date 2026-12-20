# Maintenance log and Copilot check, step 4 (2026-12-20)

Criteria set first: `decisions/2026-12-20-maintenance-log-acceptance.md`. All ten checks pass (`tests/test_worklog.py`). Numbers below are from 600 invented jobs per author (seeded), the cast read from `org/characters.md`.

| Author | log_quality | log_delay | Share of content fields filled | Median hours from work to logging | Filled causes that are true |
|---|---|---|---|---|---|
| Maria | 0.95 | 0.05 | 0.97 | 2.1 | 0.98 |
| Sara | 0.90 | 0.10 | 0.94 | 4.1 | 0.97 |
| Viktor | 0.60 | 0.40 | 0.78 | 16.4 | 0.81 |
| Leif | 0.30 | 0.60 | 0.62 | 25.1 | 0.70 |
| Pelle | 0.35 | 0.90 | 0.64 | 37.6 | 0.72 |

Copilot on Leif's entries (900 jobs, everyone accepts):

| Creativity | Cause proposals | Invented share | Fields filled | Filled causes that are true |
|---|---|---|---|---|
| 0.0 | 900 | 0.00 | 1.00 (was 0.62) | 0.70 (was 0.70) |
| 0.3 | 900 | 0.30 | 1.00 | 0.49 |

Read honestly:
- The point of the chapter shows in the numbers: the helper fills every field, but at rate 0 it does not make the causes any truer (0.70 stays 0.70), and at a creativity of 0.3 it makes the log complete and wrong more often (0.49). Completeness went up either way.
- Copilot is a seeded stand-in with simple rules, not a language model. It copies the human's own guess when there is one, so it cannot improve on it. A model-backed Copilot is a later step and must be scored against this one.
- The text is templated: three or four phrases per fault type. Real logs are messier. The wrong calls by low-quality authors are random, not systematic.
- A 120-day run gives 80 entries (33 corrective, 47 routine), about 2 corrective a week, in line with the sim's fault rate.
