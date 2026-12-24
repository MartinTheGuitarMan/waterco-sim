"""Where the company's package lies. The company side is org/; the hidden side is true whether the company knows it or not."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
HIDDEN = "hidden"
PEOPLE, PLANT = f"{HIDDEN}/people.csv", f"{HIDDEN}/plant"
