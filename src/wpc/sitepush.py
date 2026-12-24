"""Publish the dashboard: build it from the `reports` branch as pushed, put the page on `gh-pages`.

Never touches `main`, `reports` or any other branch; the checkout's working tree is not used. A failed
push never fails the night. Checks: decisions/2026-12-21-dashboard-publish-acceptance.md.
"""
import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

from . import dashboard, reportspush
from .reportspush import _git

BRANCH = "gh-pages"


def _visible(page):
    t = re.sub(r"<style.*?</style>|<svg.*?</svg>", "", page, flags=re.S)
    return re.sub(r"<[^>]+>", "\n", t)


def publish(repo, remote, label="night"):
    """repo: the checkout holding org/, docs/, decisions/. Returns {"result": ...}."""
    ident = _git(".", "config", "user.email", check=False).stdout.strip()
    if not ident.endswith("users.noreply.github.com"):
        return {"result": "refused", "why": "git email is not the no-reply address"}
    work = Path(tempfile.mkdtemp(prefix="wpc-site-"))
    try:
        r = work / "reports"
        c = _git(".", "clone", "-q", "--branch", reportspush.BRANCH, "--single-branch", "--depth", "1", remote, str(r), check=False)
        if c.returncode != 0:
            ls = _git(".", "ls-remote", "--heads", remote, reportspush.BRANCH, check=False)
            return {"result": "push_failed", "error": "cannot reach the remote"} if ls.returncode != 0 else {"result": "no_reports"}
        shutil.rmtree(r / ".git")
        try:
            dashboard.build(r, repo, work / "site")
        except ValueError as e:
            return {"result": "refused", "why": str(e)}
        pages = {f.name: f.read_text() for f in sorted((work / "site").glob("*.html"))}
        for name, rx in reportspush.LEAKS:
            if any(rx.search(_visible(page)) for page in pages.values()):
                return {"result": "refused", "why": f"the page contains a {name}"}
        w = work / "pages"
        c = _git(".", "clone", "-q", "--branch", BRANCH, "--single-branch", remote, str(w), check=False)
        if c.returncode != 0:
            _git(".", "init", "-q", "-b", BRANCH, str(w))
            _git(w, "remote", "add", "origin", remote)
        for old in w.iterdir():
            if old.name != ".git":
                shutil.rmtree(old) if old.is_dir() else old.unlink()
        for name, page in pages.items():
            (w / name).write_text(page)
        (w / ".nojekyll").write_text("")
        _git(w, "add", "-A")
        if not _git(w, "status", "--porcelain").stdout.strip():
            return {"result": "nothing_new"}
        _git(w, "commit", "-q", "-m", f"Publish the WaterCo dashboard ({label})\n\nTLDR: the night run rebuilt the page from the reports branch, because the owner asked for automatic updates.")
        p = _git(w, "push", "-q", "origin", BRANCH, check=False)
        return {"result": "pushed"} if p.returncode == 0 else {"result": "push_failed", "error": "push rejected or remote unreachable"}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--remote", required=True)
    ap.add_argument("--out", required=True, help="folder for site-push.json")
    ap.add_argument("--label", default="night")
    a = ap.parse_args(argv)
    res = publish(a.repo, a.remote, a.label)
    Path(a.out, "site-push.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
