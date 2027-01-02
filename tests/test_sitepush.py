import json
import subprocess
from pathlib import Path

import pytest

from wpc import dashboard, reportspush, sitepush
from tests.test_dashboard import make as make_inputs

NOREPLY = "1234+someone@users.noreply.github.com"


def g(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def env(tmp_path, monkeypatch):
    cfg = tmp_path / "gitconfig"
    cfg.write_text(f"[user]\n\tname = Test Person\n\temail = {NOREPLY}\n[init]\n\tdefaultBranch = main\n[protocol \"file\"]\n\tallow = always\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(cfg))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    remote = tmp_path / "remote.git"
    g(tmp_path, "init", "-q", "--bare", str(remote))
    seed = tmp_path / "seed"
    g(tmp_path, "init", "-q", str(seed))
    (seed / "README.md").write_text("main\n")
    g(seed, "add", "."); g(seed, "commit", "-q", "-m", "main"); g(seed, "branch", "-M", "main")
    g(seed, "push", "-q", str(remote), "main")
    g(seed, "checkout", "-q", "-b", "other"); g(seed, "push", "-q", str(remote), "other")
    rep, repo = make_inputs(tmp_path / "in", weeks=(1,))
    out = tmp_path / "out"
    out.mkdir()
    return {"remote": str(remote), "rep": rep, "repo": repo, "out": out, "tmp": tmp_path}


def push_reports(env):
    assert reportspush.push(env["rep"], env["remote"])["result"] == "pushed"


def tree(remote, b):
    return sorted(g(remote, "ls-tree", "-r", "--name-only", b).splitlines())


def heads(remote, *names):
    return g(remote, "for-each-ref", "--format=%(refname) %(objectname)", *[f"refs/heads/{n}" for n in names])


def page(remote):
    return g(remote, "show", "gh-pages:index.html")


def test_publishes_exactly_the_page(env):  # 1
    push_reports(env)
    r = sitepush.publish(env["repo"], env["remote"])
    assert r["result"] == "pushed" and tree(env["remote"], "gh-pages") == [".nojekyll", "assets.html", "index.html"]
    assert g(env["remote"], "rev-list", "--count", "gh-pages") == "1" and "1,234" in page(env["remote"])


def test_built_from_the_pushed_branch_not_the_output_folder(env):  # 2
    push_reports(env)
    (env["rep"] / "reports/kpi/2027-W02.md").write_text(
        "# k\n\n| KPI | From the truth | From the log |\n|---|---|---|\n| Maintenance cost, total (SEK) | 1 | 9,999,991.0 |\n")  # only in the local folder
    sitepush.publish(env["repo"], env["remote"])
    assert "9,999,991" not in page(env["remote"])


def test_leaky_page_is_refused(env):  # 3, 10
    push_reports(env)
    (env["repo"] / "docs/chronicle.md").write_text("# C\n\n## 2026-12-20 — X\nSee /" + "Users/" + "someone/x.\n")
    r = sitepush.publish(env["repo"], env["remote"])
    assert r["result"] == "refused" and "home path" in r["why"]
    assert "gh-pages" not in g(env["remote"], "branch", "--list")


def test_guard_removed_would_leak(env, monkeypatch):  # 10: the build's own refusal and the page scan are the guards
    push_reports(env)
    (env["repo"] / "docs/chronicle.md").write_text("# C\n\n## 2026-12-20 — X\nSee /" + "Users/" + "someone/x.\n")
    monkeypatch.setattr(reportspush, "leak", lambda p: None)
    monkeypatch.setattr(sitepush.reportspush, "LEAKS", [])
    r = sitepush.publish(env["repo"], env["remote"])
    assert r["result"] == "pushed" and "/" + "Users/someone" in page(env["remote"])


def test_other_branches_untouched(env):  # 4
    push_reports(env)
    before = (heads(env["remote"], "main", "other", "reports"))
    sitepush.publish(env["repo"], env["remote"])
    assert heads(env["remote"], "main", "other", "reports") == before


def test_identity(env, tmp_path, monkeypatch):  # 5
    push_reports(env)
    sitepush.publish(env["repo"], env["remote"])
    assert g(env["remote"], "log", "-1", "--format=%ae", "gh-pages") == NOREPLY
    bad = tmp_path / "bad"
    bad.write_text("[user]\n\temail = me@example.com\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(bad))
    assert sitepush.publish(env["repo"], env["remote"])["result"] == "refused"


def test_failed_push_then_catches_up(env):  # 6
    push_reports(env)
    r = sitepush.publish(env["repo"], str(env["tmp"] / "missing.git"))
    assert r["result"] == "push_failed"
    assert sitepush.main(["--repo", str(env["repo"]), "--remote", str(env["tmp"] / "missing.git"), "--out", str(env["out"])]) == 0
    assert sitepush.publish(env["repo"], env["remote"])["result"] == "pushed"
    assert g(env["remote"], "rev-list", "--count", "gh-pages") == "1"


def test_nothing_new(env):  # 7
    push_reports(env)
    sitepush.publish(env["repo"], env["remote"])
    assert sitepush.publish(env["repo"], env["remote"])["result"] == "nothing_new"
    assert g(env["remote"], "rev-list", "--count", "gh-pages") == "1"


def test_no_reports_branch_means_nothing_built(env):  # 8
    r = sitepush.publish(env["repo"], env["remote"])
    assert r["result"] == "no_reports" and "gh-pages" not in g(env["remote"], "branch", "--list")


def test_result_file(env):  # 9
    push_reports(env)
    assert sitepush.main(["--repo", str(env["repo"]), "--remote", env["remote"], "--out", str(env["out"])]) == 0
    assert json.loads((env["out"] / "site-push.json").read_text())["result"] == "pushed"
    assert "site-push.json" in Path("scripts/morning.sh").read_text()
