from wpc import replay


def test_same_inputs_same_digest():  # l
    assert replay.digest(11, 0) == replay.digest(11, 0)


def test_other_seed_or_week_changes_it():  # m
    base = replay.digest(11, 0)
    assert replay.digest(12, 0) != base and replay.digest(11, 1) != base


def test_physics_change_changes_it():  # n: a planted change (no faults) must show
    assert replay.digest(11, 0, faults=False) != replay.digest(11, 0)
