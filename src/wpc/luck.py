"""Where chance comes from: every draw has a name, and the name says what it is about. Sim layer only.

Acceptance: decisions/every-event-its-own-luck-acceptance.md. The same event gets the same luck in two versions of a company, whatever else
happened in between. So a name never holds a number that counts the whole plant ("job 214"), nor the hour a visit happened to take place.
"""
import json
import random
from collections import Counter

START = "luck-1-own"   # its start week is in the company's list of dated changes; before it, the shared dice


class Luck:
    heard = None   # tests put a list here, and every name that is asked for ends up in it

    def __init__(self, seed):
        self.seed = seed

    def draw(self, *name):
        """The dice for one event. A name may hold text, whole numbers and other names. Text as the seed: hash() differs between processes."""
        key = json.dumps(["luck", self.seed, *name])
        if Luck.heard is not None:
            Luck.heard.append(key)
        return random.Random(key)

    def pick(self, options, *name):
        """One of several, evenly. Each has a draw of its own, so an option that was not chosen can be missing without changing the choice."""
        return max(options, key=lambda o: self.draw(*name, o).random())


def clashes(names):
    """Names that were asked for more than once: two events would share their luck."""
    return sorted(n for n, times in Counter(names).items() if times > 1)
