"""Which company: one short YAML file names it and points to its tables. Every path to a company's files comes from here.

Acceptance: decisions/a-company-is-a-file-acceptance.md. The company side is what they have, believe and have decided. The hidden side is
how it really is, whether the company knows it or not. Code that makes something for the company is given `Package.company` only.
The Matrix's own files are not in a package.
"""
from datetime import date, datetime, time
from pathlib import Path

import yaml

MATRIX = Path(__file__).resolve().parent.parent.parent
ROOT, DEFAULT = MATRIX, "waterco.yaml"   # WaterCo lies in the same repository as the Matrix, and is what runs when nothing else is asked for
KINDS = ("waterworks",)
KEYS = ("name", "kind", "first day", "company side", "hidden side")
RULES = "rules from week"
NEEDED = ("how we work", "crew", "who they are", "spares", "assets", "criticality")
OPTIONAL = {"register": "org/register.csv", "pairs": "org/pairs.csv", "checks": "org/checks.csv", "approved jobs": "org/approved-jobs.csv", "maturity": "org/maturity.json"}   # and where they usually lie
PEOPLE, PLANT = "people", "plant"
FIRST = "WaterCo"   # a night's state from before companies had names belongs to it
_cache = {}


class PackageError(ValueError):
    pass


class CompanySide:
    """What the company itself may be shown: its name, its first day and where its own tables lie."""

    def __init__(self, name, root, first_day, tables):
        self.name, self.root, self.first_day, self.tables = name, root, first_day, tables   # {key: path as written in the file}

    def path(self, key):
        """The table, whether it is there yet or not. None if the company's file does not name it."""
        return self.root / self.tables[key] if key in self.tables else None

    def label(self, key):
        return self.tables.get(key, key)

    def has(self, key):
        return key in self.tables and self.path(key).is_file()


class Package:
    def __init__(self, file, said):
        self.file, self.root, self.name, self.kind = file, file.parent, said["name"], said["kind"]
        self.first_day = datetime.combine(said["first day"], time())
        self.company = CompanySide(self.name, self.root, self.first_day, said["company side"])
        self.people, self.plant = (self.root / said["hidden side"][k] for k in (PEOPLE, PLANT))
        self.rules = said.get(RULES)   # as written; None means every rule from week 1

    def label(self, path):
        """A path as the company's file would write it, for messages and for the night's memory."""
        return Path(path).relative_to(self.root).as_posix()


class _Once(yaml.SafeLoader):
    """The safe loader, and a key may stand only once."""

    def construct_mapping(self, node, deep=False):
        seen = set()
        for k, _ in node.value:
            if k.value in seen:
                raise PackageError(f"{k.value!r} is there twice")
            seen.add(k.value)
        return super().construct_mapping(node, deep)


def _check(file, said):
    bad, root = [], file.parent
    if not isinstance(said, dict):
        return ["needs the keys " + ", ".join(KEYS)]
    bad += [f"{k!r}: unknown key" for k in said if k not in (*KEYS, RULES)] + [f"{k!r} is missing" for k in KEYS if k not in said]
    if "name" in said and (not isinstance(said["name"], str) or not said["name"].strip()):
        bad.append(f"'name' must be text, got {said['name']!r}")
    if "kind" in said and said["kind"] not in KINDS:
        bad.append(f"'kind': the Matrix knows {', '.join(KINDS)}, not {said['kind']!r}")
    if "first day" in said and (type(said["first day"]) is not date or said["first day"].weekday() != 0):
        bad.append(f"'first day' must be the date of a Monday, got {said['first day']}")
    used = {}

    def place(where, key, path, folder=False, may_miss=False):
        if not isinstance(path, str) or not path:
            return bad.append(f"{where}: {key!r} must be a path, got {path!r}")
        full = (root / path).resolve()
        if not full.is_relative_to(root.resolve()):
            return bad.append(f"{where}: {key!r}: {path} is outside the package")
        if full in used:
            bad.append(f"{where}: {key!r}: {path} is {used[full]} too")
        used[full] = f"{where}: {key!r}"
        if not may_miss and not (full.is_dir() if folder else full.is_file()):
            bad.append(f"{where}: {key!r}: there is no {'folder' if folder else 'file'} {path}")

    for side, needed, more in (("company side", NEEDED, OPTIONAL), ("hidden side", (PEOPLE, PLANT), {})):
        got = said.get(side)
        if side not in said:
            continue
        if not isinstance(got, dict):
            bad.append(f"{side!r} must be a list of tables, got {got!r}")
            continue
        bad += [f"{side}: {k!r}: unknown key" for k in got if k not in needed and k not in more] + [f"{side}: {k!r} is missing" for k in needed if k not in got]
        for k, path in got.items():
            place(side, k, path, k == PLANT, k in more)
        bad += [f"{side}: {k!r}: {usual} is there, but the file does not name it" for k, usual in more.items() if k not in got and (root / usual).is_file()]
    if RULES in said:
        place("the file", RULES, said[RULES])
    hidden = said.get("hidden side")
    if isinstance(hidden, dict) and isinstance(hidden.get(PLANT), str):
        inside = (root / hidden[PLANT]).resolve()
        bad += [f"{where}: lies inside the hidden plant" for p, where in used.items() if where.startswith("company side") and p != inside and p.is_relative_to(inside)]
    return bad


def side(where=None):
    """The company side alone, for code that needs no more."""
    return where if isinstance(where, CompanySide) else at(where).company


def at(where=None):
    """The company in a file, or in a folder that holds `waterco.yaml`. Without either, WaterCo."""
    if isinstance(where, Package):
        return where
    file = Path(where) if where is not None else ROOT
    file = (file / DEFAULT if file.is_dir() else file).absolute()
    if not file.is_file():
        raise PackageError(f"{file.name} is missing")
    key = str(file), file.stat().st_mtime_ns, file.stat().st_size
    try:
        said = _cache[key] if key in _cache else yaml.load(file.read_text(), _Once)
    except yaml.YAMLError as e:
        raise PackageError(f"{file.name}: is not readable as YAML: {' '.join(str(e).split())}") from None
    except PackageError as e:
        raise PackageError(f"{file.name}: {e}") from None
    if bad := _check(file, said):   # every time: a table can go away while the file stays the same
        raise PackageError(f"{file.name}: " + "; ".join(bad))
    _cache[key] = said
    return Package(file, said)
