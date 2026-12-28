"""Unless a test says otherwise, the company is the frozen one (tests/company/README.md). Set before any test module is read."""
from wpc import company

from .frozen import FROZEN

company.load.__defaults__ = (FROZEN,)
