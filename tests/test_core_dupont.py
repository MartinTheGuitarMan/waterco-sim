"""DuPont's puzzle, check 3 of the matrix core (decisions/matrix-core-step-5-acceptance.md). It is NOT shown today.

The check stays as it was written. If a later change makes it pass, this file fails, so somebody looks.
"""
import numpy as np
import pytest

from .test_core import YEAR, failures, firm
from .test_core_causes import alone
from .test_core_parts import pump_days_down
from .test_core_people import crew


def busy(*more):
    return crew(firm(("tech time on other work (share)", 0.9, 1), *more), Amir="m", Viktor="e")


def inspect_first(seed, days, weekly):
    """A stretched crew; with `weekly`, every pump is inspected every week before any other work that is not urgent."""
    c = alone(seed, 0, co=busy())
    for h in range(24 * days):
        if weekly and h % 168 == 7:
            for i in range(len(c.pumps)):
                if not any(x["kind"] == "check" and x["i"] == i for x in c.jobs):
                    c.add_job(h, i, "check", 1.0, h - 1e6, "the inspection plan", "every pump, every week")
        c.step(float(h), 1.0)
    return failures(c), pump_days_down(c, days)


@pytest.mark.xfail(strict=True, reason="tried 2026-12-22 and not shown: inspecting first came out better, see JOURNAL.md; nothing was tuned")
@pytest.mark.parametrize("part", range(2))
def test_3_dupont_inspecting_without_planning(part):
    a, b = (np.array([inspect_first(s, 2 * YEAR, w) for s in range(5 * part, 5 * part + 5)]).mean(axis=0) for w in (False, True))
    assert b[0] > a[0] or b[1] > a[1]
