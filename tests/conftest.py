"""Unless a test says otherwise, the company is the frozen one (tests/company/README.md). Set before any test module is read.

`WPC_DICE=own pytest tests/test_core*.py ...` runs tests of the core with every event's own luck from the first hour (check 8 of
decisions/every-event-its-own-luck-acceptance.md). Without it they run on the dice their start weeks give them."""
import os

from wpc import changes, company, core, luck

from .frozen import FROZEN

company.load.__defaults__ = (FROZEN,)

if os.environ.get("WPC_DICE") == "own":
    _init, _load = core.Core.__init__, changes.load
    core.Core.__init__ = lambda self, *a, starts=None, **kw: _init(self, *a, starts={"luck": 0.0, **(starts or {})}, **kw)   # a run with a list of start weeks says its own
    changes.load = lambda where=None: _load(where) if where is not None else changes.Changes({**_load().weeks, luck.START: 1})   # WaterCo by name keeps its past
