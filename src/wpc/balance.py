"""The law: what goes in comes out, is stored, or is lost under a name. It knows no water and trusts no engine.

Checks: decisions/failures-reach-the-water-acceptance.md. A run that breaks it stops. Nothing is adjusted to make it fit.
"""
import sys

LIMIT = 1e-9   # largest relative error: rounding, nothing else


class ImbalanceError(RuntimeError):
    pass


class Books:
    """Everything that crossed the border of one store of something conserved, by name."""

    def __init__(self, what, stored):
        self.what, self.first, self.stored = what, stored, stored
        self.came, self.went, self.steps = {}, {}, 0

    def step(self, t, came, went, stored):
        """came, went = {name: amount} during the step; stored = what is there after it."""
        self._check(f"at hour {t:g}", came, went, self.stored, stored)
        for total, part in ((self.came, came), (self.went, went)):
            for name, x in part.items():
                total[name] = total.get(name, 0.0) + x
        self.stored, self.steps = stored, self.steps + 1

    def close(self):
        """The same question for the whole run."""
        self._check("over the whole run", self.came, self.went, self.first, self.stored, self.steps)

    def error(self):
        i, o = sum(self.came.values()), sum(self.went.values())
        return abs(i - o - (self.stored - self.first)) / max(i, o, 1e-300)

    def _check(self, when, came, went, before, after, steps=1):
        if low := [n for part in (came, went) for n, x in part.items() if not x >= 0]:
            raise ImbalanceError(f"{self.what} {when}: a negative or missing amount for {', '.join(low)}")
        i, o = sum(came.values()), sum(went.values())
        # a large store can only be written down to its own last digit; that is the one thing added to the limit
        digit = 4 * steps * sys.float_info.epsilon * max(abs(before), abs(after))
        gap = i - o - (after - before)
        if not abs(gap) <= LIMIT * max(i, o) + digit:
            raise ImbalanceError(f"{self.what} {when}: does not add up. In {i:.9g}, out {o:.9g}, stored {after - before:+.9g}: {gap:+.3g} has no name")
