import copy

import numpy as np
import pytest

from wpc import replay


def test_same_inputs_same_digest():  # l
    assert replay.digest(11, 0) == replay.digest(11, 0)


def test_other_seed_or_week_changes_it():  # m
    base = replay.digest(11, 0)
    assert replay.digest(12, 0) != base and replay.digest(11, 1) != base


def test_physics_change_changes_it():  # n: a planted change (no faults) must show
    assert replay.digest(11, 0, faults=False) != replay.digest(11, 0)


@pytest.fixture(scope="module")
def run():
    return replay.life(101, 3)


def changed(run, key=None, by=0.0, fault=None):
    """A copy of the run with one series moved, or one time of one fault."""
    res = copy.copy(run)
    res.series, res.truth = {k: list(v) for k, v in run.series.items()}, [dict(e) for e in run.truth]
    if key:
        res.series[key][7] += by
    if fault:
        e = next(e for e in res.truth if e[fault] is not None)
        e[fault] += by
    return res


def test_another_library_does_not_change_the_fingerprint(run):
    rng, res = np.random.default_rng(1), copy.copy(run)
    res.series = {k: list(np.array(v) + 2e-10 * rng.uniform(-1, 1, len(v))) for k, v in run.series.items()}   # as large as measured
    assert replay.fingerprint(res) == replay.fingerprint(run) == replay.fingerprint(changed(run))


def test_a_real_change_does(run):
    base = replay.fingerprint(run)
    for key in list(run.series)[::20] + [("WC1", "storage_pct")]:
        assert replay.fingerprint(changed(run, key, 0.001)) != base   # one value, once
    for time in ("onset_h", "fail_h", "repair_h"):
        assert replay.fingerprint(changed(run, by=0.01, fault=time)) != base
