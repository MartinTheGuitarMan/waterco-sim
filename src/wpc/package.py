"""Where a company's package lies. The company side is org/; the hidden side is true whether the company knows it or not.

Every default path comes from here. `company.load(folder)` runs the company in another folder. The Matrix's own files are not in a package.
"""
from pathlib import Path

ROOT = MATRIX = Path(__file__).resolve().parent.parent.parent   # WaterCo lies in the same repository as the Matrix
ORG, HIDDEN = "org", "hidden"
PEOPLE, PLANT = f"{HIDDEN}/people.csv", f"{HIDDEN}/plant"
