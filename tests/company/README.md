# The test company

A frozen copy of the files that say how a company works, taken on 2026-12-26. Its plant is WaterCo's. The tests of the machinery run on this one, so that a
decision at WaterCo never turns them red. WaterCo's own files are still checked, by the tests that are about WaterCo.

**Never update it to follow WaterCo.** A test that needs another fact makes its own copy and adds the line (see `firm` in
`tests/test_company.py`). Add a line here only when the code needs a new fact to run at all.
