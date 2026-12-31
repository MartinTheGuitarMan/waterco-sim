"""The plant as it really is, read from the hidden side of a company's package. Which plant it is stands in the files, never here.

Acceptance: decisions/waterco-out-of-the-code-acceptance.md. Every problem is reported at once, with the file and the row.
"""
import math
from dataclasses import dataclass
from functools import cached_property

from . import assets, checks, ontology, package, water

MACHINES, FOUND, NOTES = "machines.csv", "as-found.csv", "asset-notes.csv"
MACHINE_FIELDS = [f for f in assets.FIELDS if f != "criticality"]
FOUND_FIELDS = [*MACHINE_FIELDS, "count", "status", "note"]
TYPES, WORKS, TRAVEL, PARTS = "machine-types.csv", "works.csv", "travel.csv", "parts.csv"
TYPE_FIELDS = ["asset_type", "nominal_m3h", "load", "current_a", "vibration_mm_s", "temperature_c", "note"]
PART_FIELDS = ["part", "price_sek", "promised_days", "lead_from_days", "lead_to_days", "note"]
FILES = (MACHINES, FOUND, TYPES, WORKS, TRAVEL, PARTS)   # what every week has run with
BY_NEED, BY_LOAD = ("raw water pump", "high-lift pump"), ("booster pump", "dosing pump", "backwash pump", "blower")   # run as much as is needed, or at a load of their own
ALSO = ("none", "grease")   # in the log as spares, but never ordered
GROUP = "network valve group"   # many small things in one row, with a count
_cache = {}


@dataclass(frozen=True)
class Works:
    """How much water people want and when, and how the plant works. The form of the curve is the Matrix's, the numbers are the plant's."""
    mean: float
    night: float
    morning: float
    morning_h: float
    morning_w: float
    evening: float
    evening_h: float
    evening_w: float
    season: float
    top_day: float
    process: float   # share of the raw water used in the plant itself
    refill_h: float

    def day(self, h):
        return self.night + self.morning * math.exp(-((h - self.morning_h) / self.morning_w) ** 2) + self.evening * math.exp(-((h - self.evening_h) / self.evening_w) ** 2)

    @cached_property
    def day_mean(self):
        return sum(self.day(i / 12) for i in range(288)) / 288


# {name in the file: (field, above or from, up to)}
WORKS_ROWS = {"mean demand (m3/h)": ("mean", ">", 1e6), "demand at night (share)": ("night", ">", 10), "morning peak (share)": ("morning", ">=", 10),
              "morning peak (hour)": ("morning_h", ">=", 24), "morning peak (width in hours)": ("morning_w", ">", 24), "evening peak (share)": ("evening", ">=", 10),
              "evening peak (hour)": ("evening_h", ">=", 24), "evening peak (width in hours)": ("evening_w", ">", 24), "season (share up and down)": ("season", ">=", 0.99),
              "season's top (day of the year)": ("top_day", ">=", 366), "water used in the plant (share of raw water)": ("process", ">=", 0.9),
              "hours to fill the storage back to its setpoint": ("refill_h", ">", 1e4)}


def _number(text, low=">", high=1e6):
    """The number, or None if it is not one or outside its range."""
    try:
        x = float(text)
    except ValueError:
        return None
    return x if (x > 0 if low == ">" else x >= 0) and x <= high else None


def _works(pkg, bad):
    out, where = {}, pkg.label(pkg.plant / WORKS)
    for r in water._rows(pkg.plant / WORKS, ["what", "value", "note"], WORKS):
        if r["what"] not in WORKS_ROWS or r["what"] in out:
            bad.append(f"{where}: {r['what']!r}: " + ("there twice" if r["what"] in out else "the Matrix does not know it"))
            continue
        _, low, high = WORKS_ROWS[r["what"]]
        out[r["what"]] = _number(r["value"], low, high)
        if out[r["what"]] is None:
            bad.append(f"{where}: {r['what']!r} must be a number {'above' if low == '>' else 'from'} 0 up to {high:g}, got {r['value']!r}")
    bad += [f"{where}: {k!r} is missing" for k in WORKS_ROWS if k not in out]
    return Works(**{WORKS_ROWS[k][0]: v for k, v in out.items()}) if len(out) == len(WORKS_ROWS) else None


def _types(pkg, machines, bad):
    out, where = {}, pkg.label(pkg.plant / TYPES)
    for r in water._rows(pkg.plant / TYPES, TYPE_FIELDS, TYPES):
        t = r["asset_type"]
        if t in out:
            bad.append(f"{where}: {t}: there twice")
        need = ["current_a", "vibration_mm_s", "temperature_c"] + (["nominal_m3h"] if t in BY_NEED else ["load"])
        out[t] = {c: _number(r[c], ">", 1 if c == "load" else 1e6) for c in need}
        bad += [f"{where}: {t}: {c} must be a number above 0{' up to 1' if c == 'load' else ''}, got {r[c]!r}" for c in need if out[t][c] is None]
    for t in dict.fromkeys(r["asset_type"] for r in machines or () if r["level"] == "asset" and r["rotating"] == "yes"):
        if t not in out:
            bad.append(f"{where}: no row for {t}")
    return out


def _travel(pkg, rows, bad):
    out, where = {}, pkg.label(pkg.plant / TRAVEL)
    places = {r["asset_id"]: r["level"] for r in rows if r["level"] != "asset"}
    for r in water._rows(pkg.plant / TRAVEL, ["place", "hours", "note"], TRAVEL):
        p = r["place"]
        if p in out:
            bad.append(f"{where}: {p}: there twice")
        if p not in places:
            bad.append(f"{where}: {p}: no such site, area or unit")
        out[p] = _number(r["hours"], ">=", 24)
        if out[p] is None:
            bad.append(f"{where}: {p}: hours must be a number from 0 to 24, got {r['hours']!r}")
    bad += [f"{where}: no row for the site {p}" for p, level in places.items() if level == "site" and p not in out]
    return out


def _parts(pkg, bad):
    out, where, known = {}, pkg.label(pkg.plant / PARTS), ontology.load()["parts"]
    for r in water._rows(pkg.plant / PARTS, PART_FIELDS, PARTS):
        p = r["part"]
        if p in out:
            bad.append(f"{where}: {p}: there twice")
        if p not in (*known, *ALSO):
            bad.append(f"{where}: {p}: the Matrix knows no such part")
        d = out[p] = dict(price=_number(r["price_sek"], ">=", 1e9))
        if d["price"] is None:
            bad.append(f"{where}: {p}: price_sek must be a number from 0 up, got {r['price_sek']!r}")
        if p in known:
            days = [_number(r[c], ">=", 1e4) for c in PART_FIELDS[2:5]]
            if None in days or days[1] > days[2]:
                bad.append(f"{where}: {p}: needs promised_days, and lead_from_days not above lead_to_days")
            d.update(promised_days=days[0], lead_days=days[1:])
    bad += [f"{where}: no row for {p}" for p in (*known, *ALSO) if p not in out]
    return out


class Plant:
    """machines = what the sim runs, in the order that decides their chances. found = what a walkdown finds."""

    def __init__(self, machines, found, notes, types, works, travel, parts):
        self.machines, self.found, self.notes, self.types, self.works, self.travel, self.parts = machines, found, notes, types, works, travel, parts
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

    def hours_to(self, place):
        """Travel time, one way: the nearest place above this one that has a row."""
        while place not in self.travel:
            place = self.rows[place]["parent_id"] if place in self.rows else self.site
        return self.travel[place]

    @property
    def prices(self):
        """{part: SEK}, in the order of the file."""
        return {p: d["price"] for p, d in self.parts.items()}

    def kind(self, asset_id):
        return self.things[asset_id]["asset_type"] if asset_id in self.things else None

    def area(self, asset_id):
        return self.rows[asset_id]["area"] if asset_id in self.rows else None


def _rows(pkg, name, fields, bad):
    try:
        return assets.read(pkg.root, pkg.label(pkg.plant / name), fields)
    except assets.ListError as e:
        bad.append(str(e))


def load(where=None):
    pkg = package.at(where)
    paths = [pkg.plant / f for f in (*FILES, NOTES)]
    key = tuple((str(p), p.stat().st_mtime_ns, p.stat().st_size) if p.is_file() else str(p) for p in paths)
    if key in _cache:
        return _cache[key]
    bad, known = [], ontology.load()["pump_types"]
    machines, found = _rows(pkg, MACHINES, MACHINE_FIELDS, bad), _rows(pkg, FOUND, FOUND_FIELDS, bad)
    for r in machines or ():
        if r["rotating"] == "yes" and r["level"] == "asset" and r["asset_type"] not in known:
            bad.append(f"{pkg.label(pkg.plant / MACHINES)}: {r['asset_id']}: the Matrix knows no machine {r['asset_type']!r}")
    for r in found or ():
        if (r["asset_type"] == GROUP) != bool(r["count"]) or r["count"] and not (r["count"].isdigit() and int(r["count"]) >= 2):
            bad.append(f"{pkg.label(pkg.plant / FOUND)}: {r['asset_id']}: a {GROUP} has a count of at least 2, and nothing else has one")
    notes = {r["asset_id"]: r["note"] for r in water._rows(pkg.plant / NOTES, ["asset_id", "note"], NOTES)}
    types, works = _types(pkg, machines, bad), _works(pkg, bad)
    travel, parts = _travel(pkg, [*(found or ()), *(machines or ())], bad), _parts(pkg, bad)
    if bad:
        raise water.NetworkError("; ".join(bad))
    found = [dict(r, note=r["note"] or notes.get(r["asset_id"], "")) for r in found]
    _cache[key] = Plant(machines, found, notes, types, works, travel, parts)
    return _cache[key]


def true_plant(where=None, week=None):
    """What a walkdown finds, as an asset list with the classes the company has given. week = the sim week it walks in,
    from 1: from the week a fact says whether a machine is there, the walkdown agrees. Without it, the plant as it was first described."""
    pkg = package.at(where)
    real = load(pkg)
    rows = [dict(r, criticality="") for r in real.found]
    for (asset, question), r in checks.dated(pkg).items() if week else ():
        if question != checks.IT or int(r["from_week"]) > week:
            continue
        rows = [x for x in rows if x["asset_id"] != asset] if r["answer"] == "no" else rows
        if r["answer"] == "yes" and all(x["asset_id"] != asset for x in rows):
            rows.append(dict(real.things[asset], count="", status="", note="", criticality=""))
    assets.classify(rows, pkg.company.path("criticality"))
    return rows


def fingerprint(where=None):
    """{file: short name for what is in it}, for what every week has run with. The class in the company's list comes from elsewhere and is left out."""
    pkg = package.at(where)
    name = pkg.company.tables["assets"]
    listed = "\n".join("|".join(r[c] for c in MACHINE_FIELDS) for r in assets.read(pkg.root, name, assets.FIELDS))
    return {**water.fingerprint(pkg.plant, FILES), name: water.short(listed.encode())}
