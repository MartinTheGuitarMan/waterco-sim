import json
import re
import subprocess
from pathlib import Path

import pytest

from wpc import reportspush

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
    src = tmp_path / "night"
    for rel, txt in {
        "reports/weekly/2027-W01.md": "# Shift report\nSupply 100 %\n",
        "reports/grapevine/2027-W01.md": "Leif says it always sounded like that\n",
        "reports/kpi/2027-W01.md": ("# KPIs, sim week 1\n\n| KPI | From the truth | From the log |\n|---|---|---|\n| MTTR (hours) | 2.5 | 3.2 |\n"
                                    "| Labour cost (SEK) | 2,925.0 | 7,800.0 |\n| of which spares missing / wrong (SEK) | - | 0.0 missing, 0.0 wrong |\n"
                                    "\n3 jobs, 1 failures, 0 trips; spares recorded on 100 % of jobs.\n"),
        "status.md": "week 1\n",
        "inbox/2026-12-21-x.md": "Waiting for the owner\n",
    }.items():
        (src / rel).parent.mkdir(parents=True, exist_ok=True)
        (src / rel).write_text(txt)
    return src, str(remote), tmp_path


def tree(remote, branch):
    return sorted(g(remote, "ls-tree", "-r", "--name-only", branch).splitlines())


def heads(remote):
    return g(remote, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads/main", "refs/heads/other")


GOOD = ["inbox/2026-12-21-x.md", "reports/kpi/2027-W01.md", "reports/weekly/2027-W01.md", "status.md"]  # the rumour log stays home


def test_pushes_exactly_the_allow_listed_files(env):  # 1
    src, remote, _ = env
    r = reportspush.push(src, remote)
    assert r["result"] == "pushed" and tree(remote, "reports") == GOOD
    assert g(remote, "rev-list", "--count", "reports") == "1"


def test_planted_extras_never_leave(env):  # 2, 9
    src, remote, _ = env
    for rel in ["historian.csv", ".env", "creds-company", "night.log", "data/series.csv", "locked/seed-101.md",
                "reports/grapevine/2027-W01.truth.json", "reports/weekly/2027-W01.csv"]:
        (src / rel).parent.mkdir(parents=True, exist_ok=True)
        (src / rel).write_text("x\n")
    reportspush.push(src, remote)
    assert tree(remote, "reports") == GOOD


def test_guard_removed_would_leak(env, monkeypatch):  # 9: the test above fails without the allow-list
    src, remote, _ = env
    (src / "historian.csv").write_text("x\n")
    monkeypatch.setattr(reportspush, "ALLOW", reportspush.ALLOW + [__import__("re").compile(r"^historian\.csv$")])
    reportspush.push(src, remote)
    assert "historian.csv" in tree(remote, "reports")


# The planted leaks are assembled at run time, so the source holds no secret-looking literal for the pre-push scan.
LEAKY = [("see /" + "Users/" + "someone/x", "home path"), ("mail a.b@" + "example.com", "email"),
         ("key " + "gh" + "p_" + "a" * 30, "token"), ("hash " + "".join(f"{i % 16:x}" for i in range(45)), "token")]


@pytest.mark.parametrize("text,why", LEAKY)
def test_leaky_report_is_refused(env, text, why):  # 3
    src, remote, _ = env
    (src / "reports/weekly/2027-W02.md").write_text(text + "\n")
    r = reportspush.push(src, remote)
    assert r["refused"] == {"reports/weekly/2027-W02.md": why}
    assert tree(remote, "reports") == GOOD


def test_main_and_others_untouched(env):  # 4
    src, remote, _ = env
    before = heads(remote)
    reportspush.push(src, remote)
    assert heads(remote) == before


def test_author_is_the_noreply_identity(env):  # 5
    src, remote, _ = env
    reportspush.push(src, remote)
    assert g(remote, "log", "-1", "--format=%ae", "reports") == NOREPLY


def test_other_identity_is_refused(env, tmp_path, monkeypatch):  # 5
    src, remote, _ = env
    cfg = tmp_path / "bad"
    cfg.write_text("[user]\n\temail = me@example.com\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(cfg))
    assert reportspush.push(src, remote)["result"] == "refused"


def test_failed_push_then_backlog_in_one_commit(env):  # 6
    src, remote, tmp = env
    r = reportspush.push(src, str(tmp / "missing.git"))
    assert r["result"] == "push_failed"
    assert reportspush.main(["--src", str(src), "--remote", str(tmp / "missing.git")]) == 0
    (src / "reports/weekly/2027-W02.md").write_text("week 2\n")
    assert reportspush.push(src, remote)["result"] == "pushed"
    assert g(remote, "rev-list", "--count", "reports") == "1"
    assert "reports/weekly/2027-W02.md" in tree(remote, "reports")


def test_nothing_new_makes_no_commit(env):  # 7
    src, remote, _ = env
    reportspush.push(src, remote)
    assert reportspush.push(src, remote)["result"] == "nothing_new"
    assert g(remote, "rev-list", "--count", "reports") == "1"


def test_result_file_is_written(env):  # 8 (the morning script prints it)
    src, remote, _ = env
    assert reportspush.main(["--src", str(src), "--remote", remote]) == 0
    assert json.loads((src / "reports-push.json").read_text())["result"] == "pushed"


def test_kpi_truth_column_and_discrepancies_stay_home(env):  # amendment 2
    src, remote, _ = env
    reportspush.push(src, remote)
    kpi = g(remote, "show", "reports:reports/kpi/2027-W01.md")
    assert "3.2" in kpi and "7,800.0" in kpi
    for hidden in ("2.5", "2,925.0", "From the truth", "missing", "wrong", "failures", "trips"):
        assert hidden not in kpi, hidden


def test_rumour_log_never_leaves(env):  # amendment 2
    src, remote, _ = env
    (src / "reports/rumours").mkdir(parents=True)
    (src / "reports/rumours/2027-W01.md").write_text("## Amir\n- Amir noticed pump 2 is leaking [shareable]\n")
    reportspush.push(src, remote)
    assert not any("rumours" in f for f in tree(remote, "reports"))


def _state(src, **extra):
    (src / "state.json").write_text(json.dumps({"seed": 11, "week": 2, "last_t3": 0, "last_t4": 1, "skipped3": 0, "skipped4": 0,
                                                 "done": ["2026-12-20", "2026-12-21"], **extra}))


def test_sim_state_is_published(env):  # h
    src, remote, _ = env
    _state(src)
    reportspush.push(src, remote)
    st = json.loads(g(remote, "show", "reports:sim-state.json"))
    assert set(st) == {"seed", "week", "done", "last_t3", "last_t4", "skipped3", "skipped4", "nights_done", "commit"}
    assert st["week"] == 2 and st["nights_done"] == 2 and re.fullmatch(r"[0-9a-f]{40}", st["commit"])


def test_extra_state_keys_never_leave(env):  # i
    src, remote, _ = env
    _state(src, true_wear=0.42, morale=3)
    reportspush.push(src, remote)
    txt = g(remote, "show", "reports:sim-state.json")
    assert "true_wear" not in txt and "morale" not in txt and "0.42" not in txt


def test_no_state_no_file_and_leaky_state_refused(env):  # j, k
    src, remote, _ = env
    assert reportspush.push(src, remote)["result"] == "pushed" and "sim-state.json" not in tree(remote, "reports")
    _state(src, done=["a.b@" + "example.com"])
    r = reportspush.push(src, remote)
    assert r["refused"] == {"sim-state.json": "email"} and "sim-state.json" not in tree(remote, "reports")


def test_kpi_subheadings_tell_the_two_tables_apart(env):  # 13 (amendment 3)
    src, remote, _ = env
    t = "| KPI | From the truth | From the log |\n|---|---|---|\n| Spares cost (SEK) | 3,250.0 | {} |\n"
    (src / "reports/kpi/2027-W02.md").write_text("# KPIs, sim week 2\n\n## Log as written\n\n" + t.format("300.0")
                                                 + "\n## With the local Copilot\n\n" + t.format("6,050.0") + "\nCopilot counters: 3 valid\n")
    reportspush.push(src, remote)
    out = g(remote, "show", "reports:reports/kpi/2027-W02.md")
    a, b = out.split("## Log as written")[1].split("## With the local Copilot")
    assert "| 300.0 |" in a and "| 6,050.0 |" in b and "3,250.0" not in out and "counters" not in out
