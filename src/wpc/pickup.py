"""Find the next piece of engineering work, and check a finished branch before it leaves the machine. Rules only; writes nothing.

    python -m wpc.pickup next [--repo .]
    python -m wpc.pickup guard [--repo .] [--branch eng/...]

Acceptance: decisions/2026-12-22-engineering-pickup-acceptance.md. The pass itself: docs/engineering-pass.md.
"""
import argparse
import json
import re
import subprocess
import sys

from . import reportspush

FOLDER = "inbox/engineering/"
NAME = re.compile(r"^inbox/engineering/(\d{4}-\d{2}-\d{2}-[a-z0-9-]+)\.md$")
PARTS = ("Want", "Done when", "Limits")
GUARDED = re.compile(r"^(docs/success-criteria[^/]*\.md|org/.*|CLAUDE\.md|LICENSE|\.github/.*|src/wpc/(pickup|reportspush|sitepush)\.py|tests/test_pickup\.py)$")
LOCKED = re.compile(r"https://files\.pythonhosted\.org/packages/[0-9a-f]{2}/[0-9a-f]{2}/[0-9a-f]{60}/[\w.+-]+|\bsha256:[0-9a-f]{64}\b")   # what a lock file is made of
NOREPLY = ("@users.noreply.github.com", "noreply@anthropic.com")


def git(repo, *args, check=True) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=check).stdout


def refs(repo, *patterns) -> list[str]:
    return git(repo, "for-each-ref", "--format=%(refname:short)", *patterns).split()


def on_ref(repo, ref: str, path: str) -> bool:
    return subprocess.run(["git", "cat-file", "-e", f"{ref}:{path}"], cwd=repo, capture_output=True).returncode == 0


def parse(text: str) -> dict:
    head, _, body = text.partition("\n#")
    f = dict(m.groups() for m in re.finditer(r"^(\w+):[ \t]*(.*?)[ \t]*$", head, re.M))
    parts = {m.group(1).strip(): m.group(2).strip() for m in re.finditer(r"^## (.+?)\n(.*?)(?=^## |\Z)", "#" + body, re.M | re.S)}
    missing = [p for p in PARTS if not parts.get(p)] + ([] if f.get("kind") in ("sim", "company", "mixed") else ["kind"])
    return {"status": f.get("status", ""), "kind": f.get("kind", ""), "missing": missing,
            "needs": [x.strip() for x in f.get("needs", "").split(",") if x.strip()]}


def items(repo) -> dict:
    """{name: (ref, text)} from origin/main and the owner's chat branches; the newest chat branch wins over older ones and main."""
    out = {}
    for ref in ["origin/main", *sorted(refs(repo, "refs/remotes/origin/chat/"))]:
        base = git(repo, "merge-base", "origin/main", ref).strip()
        for path in git(repo, "ls-tree", "-r", "--name-only", ref, FOLDER).splitlines():
            m = NAME.match(path)
            if not m:
                continue
            text = git(repo, "show", f"{ref}:{path}")
            if ref != "origin/main" and on_ref(repo, base, path) and git(repo, "show", f"{base}:{path}") == text:
                continue   # this branch never touched it: what main says now counts
            out[m.group(1)] = (ref, text)
    return out


def met(repo, need: str) -> bool:
    """A decision has to be on main. Another item has to be built: its file on main says done."""
    if not on_ref(repo, "origin/main", need):
        return False
    return not NAME.match(need) or parse(git(repo, "show", f"origin/main:{need}"))["status"] == "done"


def next_item(repo=".") -> dict:
    taken = {r.split("eng/", 1)[1] for r in refs(repo, "refs/heads/eng/", "refs/remotes/origin/eng/")}
    out: dict = {"item": None, "incomplete": {}, "waiting": {}, "to_owner": [], "in_progress": []}
    for name, (ref, text) in sorted(items(repo).items()):
        p = parse(text)
        if p["status"] != "ready":
            continue
        if name in taken:
            out["in_progress"].append(name)
        elif p["kind"] in ("company", "mixed"):
            out["to_owner"].append(name)
        elif p["missing"]:
            out["incomplete"][name] = p["missing"]
        elif late := [n for n in p["needs"] if not met(repo, n)]:
            out["waiting"][name] = late
        elif out["item"] is None:
            out["item"] = {"name": name, "from": ref, "path": f"{FOLDER}{name}.md", "branch": f"eng/{name}"}
    return out


def appended_only(repo, base: str, tip: str, path: str) -> bool:
    return on_ref(repo, tip, path) and git(repo, "show", f"{tip}:{path}").startswith(git(repo, "show", f"{base}:{path}").rstrip("\n"))


def added_lines(patch: str, sides: int) -> list[str]:
    """The lines that are new against every side. An ordinary commit has one side, a merge one for each parent."""
    out, inside = [], False
    for l in patch.splitlines():
        if l.startswith("diff "):
            inside = False
        elif l.startswith("@@"):
            inside = True
        elif inside and l.startswith("+" * sides):
            out.append(l[sides:])
    return out


def guard(repo=".", branch: str | None = None) -> dict:
    """{"ok", "problems", "checked"}. Every commit is read, so something added and later removed is still found.
    In a merge only what is like none of the sides is the branch's own: the rest is on main already, or in a commit read by itself."""
    branch = branch or git(repo, "branch", "--show-current").strip()
    bad = []
    if not re.fullmatch(r"eng/[a-z0-9][a-z0-9-]*", branch):
        return {"ok": False, "branch": branch, "problems": ["not an eng/ branch"], "checked": {}}
    if int(git(repo, "rev-list", "--count", f"{branch}..origin/main")):
        bad.append("behind main")
    base = git(repo, "merge-base", "origin/main", branch).strip()
    commits = git(repo, "rev-list", "--reverse", f"{base}..{branch}").split()
    if not commits:
        bad.append("no commits")
    files = set(git(repo, "diff", "--name-only", "--no-renames", base, branch).splitlines())   # also finds a merge that dropped main's side
    for c in commits:
        sides = max(1, len(git(repo, "log", "-1", "--format=%P", c).split()))
        short = c[:7]
        for who in git(repo, "log", "-1", "--format=%ae%n%ce", c).split():
            if not who.endswith(NOREPLY):
                bad.append(f"{short}: author or committer is not a no-reply address")
        files |= set(git(repo, "diff-tree", "-c", "--root", "--no-commit-id", "--name-only", "--no-renames", "-r", c).splitlines())
        show = ("show", "-c", "--format=", "--no-ext-diff", "--no-color", c, "--")
        plus = lambda text: added_lines(text, sides)
        added = plus(git(repo, *show, ".", ":(exclude,top)uv.lock")) + [LOCKED.sub("", l) for l in plus(git(repo, *show, ":(top)uv.lock"))]
        for line in added + git(repo, "log", "-1", "--format=%B", c).splitlines():
            for x in NOREPLY:
                line = re.sub(r"[\w.+-]*" + re.escape(x), "", line)
            bad += [f"{short}: {name}" for name, rx in reportspush.LEAKS if rx.search(line)]
    for f in sorted(files):
        if GUARDED.match(f):
            bad.append(f"guarded path: {f}")
        elif f.startswith("decisions/") and on_ref(repo, base, f) and not appended_only(repo, base, branch, f):
            bad.append(f"existing decision edited, not amended: {f}")
    return {"ok": not bad, "branch": branch, "problems": sorted(set(bad)), "checked": {"commits": len(commits), "files": len(files)}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=("next", "guard"))
    ap.add_argument("--repo", default=".")
    ap.add_argument("--branch")
    a = ap.parse_args(argv)
    out = next_item(a.repo) if a.command == "next" else guard(a.repo, a.branch)
    print(json.dumps(out, indent=1))
    return 0 if a.command == "next" or out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
