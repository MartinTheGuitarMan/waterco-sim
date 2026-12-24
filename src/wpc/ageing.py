"""How things age, the same for everything: a Weibull hazard over a virtual age. Used by pumps (core) and pipes (pipes)."""


def wear(age, grow, life, shape):
    """(new age, how much hazard this step adds). It does not depend on how the time is cut into steps."""
    new = age + grow
    return new, (new / life) ** shape - (age / life) ** shape
