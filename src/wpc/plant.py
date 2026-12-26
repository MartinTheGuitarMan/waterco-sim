"""The plant as it really is, read from the hidden side of a company's package. Which plant it is stands in the files, never here.

Acceptance: decisions/waterco-out-of-the-code-acceptance.md. Every problem is reported at once, with the file and the row.
"""
from pathlib import Path

from . import assets, ontology, package, water

MACHINES, FOUND, NOTES = "machines.csv", "as-found.csv", "asset-notes.csv"
MACHINE_FIELDS = [f for f in assets.FIELDS if f != "criticality"]
FOUND_FIELDS = [*MACHINE_FIELDS, "count", "status", "note"]
FILES = (MACHINES, FOUND)   # what every week has run with
GROUP = "network valve group"   # many small things in one row, with a count
_cache = {}


class Plant:
    """machines = what the sim runs, in the order that decides their chances. found = what a walkdown finds."""

    def __init__(self, machines, found, notes):
        self.machines, self.found, self.notes = machines, found, notes
        self.site = next(r["asset_id"] for r in machines if r["level"] == "site")
        self.rows = {r["asset_id"]: r for r in (*found, *machines)}
        self.things = {i: r for i, r in self.rows.items() if r["level"] == "asset"}   # what really stands there, whatever a register says
        self.names = {i: r["name"] for i, r in self.rows.items()}   # what people call them when they talk
        self.rotating = [r for r in machines if r["level"] == "asset" and r["rotating"] == "yes"]
        self.installed = {r["asset_id"]: int(r["installed"]) for r in machines if r["installed"]}

    def unit(self, asset_id):
        """The unit an asset stands in. A unit stands in itself, and so does what no list has."""
        r = self.rows.get(asset_id)
        return r["parent_id"] if r is not None and r["level"] == "asset" else asset_id

    def kind(self, asset_id):
        return self.things[asset_id]["asset_type"] if asset_id in self.things else None

    def area(self, asset_id):
        return self.rows[asset_id]["area"] if asset_id in self.rows else None


def _rows(root, name, fields, bad):
    try:
        return assets.read(root, f"{package.PLANT}/{name}", fields)
    except assets.ListError as e:
        bad.append(str(e))


def load(root=package.ROOT):
    root = Path(root)
    paths = [root / package.PLANT / f for f in (*FILES, NOTES)]
    key = tuple((str(p), p.stat().st_mtime_ns, p.stat().st_size) if p.is_file() else str(p) for p in paths)
    if key in _cache:
        return _cache[key]
    bad, types = [], ontology.load()["pump_types"]
    machines, found = _rows(root, MACHINES, MACHINE_FIELDS, bad), _rows(root, FOUND, FOUND_FIELDS, bad)
    for r in machines or ():
        if r["rotating"] == "yes" and r["level"] == "asset" and r["asset_type"] not in types:
            bad.append(f"{package.PLANT}/{MACHINES}: {r['asset_id']}: the Matrix knows no machine {r['asset_type']!r}")
    for r in found or ():
        if (r["asset_type"] == GROUP) != bool(r["count"]) or r["count"] and not (r["count"].isdigit() and int(r["count"]) >= 2):
            bad.append(f"{package.PLANT}/{FOUND}: {r['asset_id']}: a {GROUP} has a count of at least 2, and nothing else has one")
    notes = {r["asset_id"]: r["note"] for r in water._rows(root / package.PLANT / NOTES, ["asset_id", "note"], NOTES)}
    if bad:
        raise water.NetworkError("; ".join(bad))
    found = [dict(r, note=r["note"] or notes.get(r["asset_id"], "")) for r in found]
    _cache[key] = Plant(machines, found, notes)
    return _cache[key]


def true_plant(root=package.ROOT):
    """What a walkdown finds, as an asset list with the classes the company has given."""
    rows = [dict(r, criticality="") for r in load(root).found]
    assets.classify(rows, Path(root) / assets.CRITICALITY)
    return rows


def fingerprint(root=package.ROOT):
    """{file: short name for what is in it}, for what every week has run with. The class in the company's list comes from elsewhere and is left out."""
    listed = "\n".join("|".join(r[c] for c in MACHINE_FIELDS) for r in assets.read(root, assets.FILE, assets.FIELDS))
    return {**water.fingerprint(root, FILES), assets.FILE: water.short(listed.encode())}
