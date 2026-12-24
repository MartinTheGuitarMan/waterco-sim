"""What people can do, and how it grows and fades. The skill is general, the level and the habits are the person's. Knows no company.

Checks: decisions/skills-and-learning-acceptance.md. Practice closes a fixed share of the gap to the top per hour (the exponential law of practice).
"""
import math


class Skills:
    def __init__(self, onto, people):
        """people = {person: {skill or trait: number}}, as the package's hidden side has it."""
        self.o, self.who = onto["learning"], people
        self.level = {p: {s: t[s] for s in onto["skills"]} for p, t in people.items()}
        self.used = {}   # (person, skill) -> hour of the last practice
        self._day = None

    def practise(self, person, skill, hours, t, beside=None):
        """Hours of work with a skill, alone or beside somebody."""
        mine, me = self.level[person], self.who[person]
        faster = 1.0
        if beside is not None:
            faster += self.o["beside"] * self.who[beside]["shares"] * max(0.0, self.level[beside][skill] - mine[skill])
        mine[skill] = 1 - (1 - mine[skill]) * math.exp(-self.o["per_hour"] * me["learns"] * faster * hours)
        self.used[person, skill] = t

    def fade(self, t):
        """Once a day: what has not been used for a while goes slowly."""
        day = t // 24
        if self._day is None:
            self._day, self._from = day, t
        while self._day < day:
            self._day += 1
            for p, mine in self.level.items():
                for s in mine:
                    if self._day * 24 - self.used.get((p, s), self._from) > 24 * self.o["fades_after_days"]:
                        mine[s] *= math.exp(-self.o["fades_per_year"] / 365)
