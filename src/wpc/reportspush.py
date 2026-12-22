"""Push the night's reports (and only those) to the `reports` branch of the remote.

Only files on a fixed allow-list are ever copied; each is scanned for personal paths, emails and token-shaped
strings first. The branch is built in a throw-away clone, so the checkout, `main` and every other branch are never
touched. A failed push never fails the night: the next run copies the full allow-list again, so the backlog goes
as one commit.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BRANCH = "reports"
ALLOW = [  # relative to the night output dir; matched on the whole path, never on what is forbidden.
    # Named folders only (amendment 2): the shift report and the KPI table. The rumour log and the truth files never match.
    re.compile(r"^reports/(weekly|kpi)/[\w.-]+\.md$"),
    re.compile(r"^minutes/[\w.-]+\.md$"),
    re.compile(r"^inbox/[\w.-]+\.md$"),
    re.compile(r"^status\.md$"),
]
LEAKS = [
    ("home path", re.compile(r"/(Users|home)/[A-Za-z0-9_.-]+")),
    ("email", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("token", re.compile(r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{12,}|[A-Fa-f0-9]{40,}|(?=[A-Za-z0-9+/=]*\d)(?=[A-Za-z0-9+/=]*[A-Za-z])[A-Za-z0-9+/=]{40,})")),
]


def _git(cwd, *args, check=True):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=check)


def candidates(src):
    src = Path(src)
    return sorted(str(p.relative_to(src)) for p in src.rglob("*")
                  if p.is_file() and any(a.match(str(p.relative_to(src))) for a in ALLOW))


KPI_ROWS = ("MTBF", "MTTR", "Labour cost", "Spares cost", "Maintenance cost, total")


def public_text(rel, text):
    """What may leave of a file. A KPI table keeps only the log column and the rows built from the log alone;
    the 'from the truth' column, the discrepancy row and the footer counts stay on the night host."""
    if not rel.startswith("reports/kpi/"):
        return text
    out = []
    for line in text.splitlines():
        if line.startswith(("# ", "## ")):  # the subheadings say which table is which
            out.append(line)
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and (cells[0] == "KPI" or cells[0].startswith(KPI_ROWS)):
            out.append(f"| {cells[0]} | {cells[2]} |")
            if cells[0] == "KPI":
                out.append("|---|---|")
    return "\n".join(out) + "\n"


STATE_KEYS = ("seed", "week", "done", "last_t3", "last_t4", "skipped3", "skipped4")


def sim_state(src, cwd="."):
    """The sim's position for the public branch: only the known keys of state.json, plus the commit the night ran."""
    p = Path(src) / "state.json"
    if not p.exists():
        return None
    st = json.loads(p.read_text())
    out = {k: st[k] for k in STATE_KEYS if k in st}
    out["nights_done"] = len(out.get("done", []))
    out["commit"] = _git(cwd, "rev-parse", "HEAD", check=False).stdout.strip()
    return out


def leak(path):
    try:
        text = Path(path).read_text(errors="strict")
    except (UnicodeDecodeError, OSError):
        return "not text"
    for name, rx in LEAKS:
        if rx.search(text):
            return name
    return None


def push(src, remote, label="reports"):
    """Returns {"result": pushed | nothing_new | push_failed | refused, "files": [...], "refused": {file: why}, ...}."""
    src = Path(src)
    out = {"result": "nothing_new", "files": [], "refused": {}}
    ident = _git(".", "config", "user.email", check=False).stdout.strip()
    if not ident.endswith("users.noreply.github.com"):
        return {**out, "result": "refused", "refused": {"identity": "git email is not the no-reply address"}}
    ok = []
    for rel in candidates(src):
        why = leak(src / rel)
        if why:
            out["refused"][rel] = why
        else:
            ok.append(rel)
    work = Path(tempfile.mkdtemp(prefix="wpc-reports-"))
    try:
        c = _git(".", "clone", "-q", "--branch", BRANCH, "--single-branch", remote, str(work / "w"), check=False)
        if c.returncode != 0:
            ls = _git(".", "ls-remote", "--heads", remote, BRANCH, check=False)
            if ls.returncode != 0:
                return {**out, "result": "push_failed", "error": "cannot reach the remote"}
            _git(".", "init", "-q", "-b", BRANCH, str(work / "w"))
            _git(work / "w", "remote", "add", "origin", remote)
        w = work / "w"
        for old in w.iterdir():          # the branch mirrors the allow-list exactly
            if old.name != ".git":
                shutil.rmtree(old) if old.is_dir() else old.unlink()
        for rel in ok:
            (w / rel).parent.mkdir(parents=True, exist_ok=True)
            (w / rel).write_text(public_text(rel, (src / rel).read_text()))
        state = sim_state(src)
        if state:
            body = json.dumps({k: v for k, v in state.items() if k != "commit"})
            bad = next((n for n, rx in LEAKS if rx.search(body)), None)
            if bad:
                out["refused"]["sim-state.json"] = bad
                state = None
        if state:
            (w / "sim-state.json").write_text(json.dumps(state, indent=1, sort_keys=True) + "\n")
            ok.append("sim-state.json")
        _git(w, "add", "-A")
        if not _git(w, "status", "--porcelain").stdout.strip():
            return {**out, "files": ok}
        _git(w, "commit", "-q", "-m", f"Reports {label}\n\nTLDR: the night run published its reports, because Chat cannot reach the night host; nothing but the allow-listed report files.")
        p = _git(w, "push", "-q", "origin", BRANCH, check=False)
        if p.returncode != 0:
            return {**out, "result": "push_failed", "files": ok, "error": "push rejected or remote unreachable"}
        return {**out, "result": "pushed", "files": ok}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--remote", required=True)
    ap.add_argument("--label", default="reports")
    a = ap.parse_args(argv)
    res = push(a.src, a.remote, a.label)
    Path(a.src, "reports-push.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))
    return 0  # the night counts as done whatever happens here


if __name__ == "__main__":
    sys.exit(main())
