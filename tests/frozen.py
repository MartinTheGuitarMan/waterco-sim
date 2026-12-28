"""The frozen test company (tests/company/README.md)."""
import atexit
import shutil
import tempfile
from pathlib import Path

from wpc import package

ROOT = package.MATRIX
KEPT = ROOT / "tests" / "company"
WATERCO = package.at(ROOT)
# what a company decides as it goes: frozen, or not there at all
DECIDED = {WATERCO.company.path(k).name for k in ("how we work", "crew", "who they are", "spares", *package.OPTIONAL) if k != "maturity"}


def copy_package(root):
    """A company folder: the frozen facts, crew and cast, no later decisions, and WaterCo's plant and start weeks."""
    shutil.copytree(ROOT / "org", Path(root) / "org", ignore=lambda d, names: DECIDED & set(names), dirs_exist_ok=True)
    for f in ("decisions", "hidden"):
        shutil.copytree(ROOT / f, Path(root) / f, dirs_exist_ok=True)
    shutil.copy(WATERCO.file, root)
    shutil.copytree(KEPT / "org", Path(root) / "org", dirs_exist_ok=True)


FROZEN = Path(tempfile.mkdtemp(prefix="wpc-frozen-"))
atexit.register(shutil.rmtree, FROZEN, ignore_errors=True)
copy_package(FROZEN)
