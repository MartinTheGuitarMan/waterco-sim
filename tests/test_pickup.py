"""The engineering pickup (decisions/2026-12-22-engineering-pickup-acceptance.md). Test numbers follow that list."""
import re
import subprocess

import pytest

from wpc import pickup

ME = "1+me@" + "users.noreply.github.com"


def g(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def item(status="ready", kind="sim", needs="", want="A thing."):
    return f"status: {status}\nkind: {kind}\n" + (f"needs: {needs}\n" if needs else "") + f"\n# T\n\n## Want\n{want}\n\n## Done when\nIt works.\n\n## Limits\nnone\n"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    cfg = tmp_path / "cfg"
    cfg.write_text(f"[user]\n\tname = T\n\temail = {ME}\n[init]\n\tdefaultBranch = main\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(cfg))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    g(tmp_path, "init", "-q", "--bare", "remote.git")
    r = tmp_path / "r"
    g(tmp_path, "clone", "-q", str(tmp_path / "remote.git"), "r")
    put(r, "decisions/2026-01-01-a.md", "# A\nold text\n")
    put(r, "docs/success-criteria.md", "bars\n")
    save(r, "main")
    return r


def put(r, path, text):
    (r / path).parent.mkdir(parents=True, exist_ok=True)
    (r / path).write_text(text)


def save(r, push=None, msg="x"):
    g(r, "add", "-A")
    g(r, "commit", "-q", "-m", msg)
    if push:
        g(r, "push", "-q", "origin", f"HEAD:{push}")
        g(r, "fetch", "-q")


def add(r, name, text, ref="main"):
    g(r, "checkout", "-q", "-B", "tmp", "origin/main")
    put(r, f"inbox/engineering/{name}.md", text)
    save(r, ref)
    g(r, "checkout", "-q", "main")
    g(r, "reset", "-q", "--hard", "origin/main")


def test_1_only_complete_ready_items(repo):
    add(repo, "2026-01-01-draft", item("draft"))
    add(repo, "2026-01-02-thin", item(want=""))
    add(repo, "2026-01-03-good", item())
    out = pickup.next_item(repo)
    assert out["item"]["name"] == "2026-01-03-good" and out["item"]["branch"] == "eng/2026-01-03-good"
    assert out["incomplete"] == {"2026-01-02-thin": ["Want"]} and "draft" not in str(out)


def test_2_only_main_and_chat_branches_count(repo):
    add(repo, "2026-01-01-stranger", item(), "patch-1")
    put(repo, "inbox/engineering/2026-01-01-local.md", item())
    assert pickup.next_item(repo)["item"] is None
    add(repo, "2026-01-02-chat", item(), "chat/2026-01-02")
    assert pickup.next_item(repo)["item"]["from"] == "origin/chat/2026-01-02"


def test_2_an_old_chat_branch_does_not_undo_what_main_says(repo):
    add(repo, "2026-01-01-x", item())
    g(repo, "push", "-q", "origin", "main:chat/2026-01-01")
    g(repo, "fetch", "-q")
    add(repo, "2026-01-01-x", item("hold"))
    assert pickup.next_item(repo)["item"] is None


@pytest.mark.parametrize("where", ("local", "remote"))
def test_3_started_items_are_not_offered_again(repo, where):
    add(repo, "2026-01-02-b", item())
    add(repo, "2026-01-01-a", item())
    assert pickup.next_item(repo)["item"]["name"] == "2026-01-01-a"
    if where == "local":
        g(repo, "branch", "eng/2026-01-01-a")
    else:
        g(repo, "push", "-q", "origin", "main:eng/2026-01-01-a")
        g(repo, "fetch", "-q")
    out = pickup.next_item(repo)
    assert out["item"]["name"] == "2026-01-02-b" and out["in_progress"] == ["2026-01-01-a"]


def test_4_waits_for_its_decision(repo):
    add(repo, "2026-01-01-a", item(needs="decisions/2026-01-01-a.md, decisions/2026-02-02-later.md"))
    out = pickup.next_item(repo)
    assert out["item"] is None and out["waiting"] == {"2026-01-01-a": ["decisions/2026-02-02-later.md"]}


def test_9_10_11_waits_until_the_other_item_is_done_on_main(repo):
    first = "inbox/engineering/2026-01-02-first.md"
    add(repo, "2026-01-01-second", item(needs=first))
    assert pickup.next_item(repo)["waiting"] == {"2026-01-01-second": [first]}   # not there at all
    add(repo, "2026-01-02-first", item())
    out = pickup.next_item(repo)
    assert out["item"]["name"] == "2026-01-02-first" and out["waiting"] == {"2026-01-01-second": [first]}
    g(repo, "push", "-q", "origin", "main:eng/2026-01-02-first")   # started is not done
    add(repo, "2026-01-02-first", item("done"), "chat/2026-01-02")
    assert pickup.next_item(repo)["item"] is None
    add(repo, "2026-01-02-first", item("done"))
    out = pickup.next_item(repo)
    assert out["item"]["name"] == "2026-01-01-second" and out["in_progress"] == [] and out["waiting"] == {}


def test_12_the_real_queue_comes_out_in_order(repo):
    from pathlib import Path
    src = Path(__file__).parent.parent / "inbox/engineering"
    texts = {f.stem: f.read_text() for f in src.glob("2026-*.md")}
    # done items and decisions may have moved on since: start from a queue where nothing is built, with every decision in place
    texts = {n: re.sub(r"^status: done$", "status: ready", t, flags=re.M) for n, t in texts.items() if n >= "2026-12-23"}
    g(repo, "checkout", "-q", "-B", "tmp", "origin/main")
    for n, t in texts.items():
        put(repo, f"inbox/engineering/{n}.md", t)
        for need in pickup.parse(t)["needs"]:
            if not pickup.NAME.match(need):
                put(repo, need, "x\n")
    save(repo, "main")
    order = []
    while (nxt := pickup.next_item(repo)["item"]) is not None:
        order.append(nxt["name"])
        put(repo, nxt["path"], re.sub(r"^status: ready$", "status: done", texts[nxt["name"]], flags=re.M))
        save(repo, "main")
    pos = {n[11:]: i for i, n in enumerate(order)}
    physics = [pos["failures-reach-the-water"], pos["failures-reach-the-water-b-chlorine"], pos["failures-reach-the-water-c-pipes"]]
    assert physics == [0, 1, 2]
    assert pos["traits-belong-to-the-package"] < pos["skills-and-learning"]
    assert pickup.next_item(repo)["waiting"] == {}


@pytest.mark.parametrize("kind", ("company", "mixed"))
def test_5_company_matters_go_back(repo, kind):
    add(repo, "2026-01-01-a", item(kind=kind))
    out = pickup.next_item(repo)
    assert out["item"] is None and out["to_owner"] == ["2026-01-01-a"]


def start(repo, name="eng/work"):
    g(repo, "checkout", "-q", "-b", name, "origin/main")


def test_6_7_clean_branch_passes_and_a_wrong_name_does_not(repo):
    start(repo)
    put(repo, "src/new.py", "x = 1\n")
    put(repo, "decisions/2026-01-01-a.md", "# A\nold text\n\n## Amendment\nmore\n")
    save(repo, msg="Add x\n\nCo-Authored-By: C <noreply@" + "anthropic.com>")
    out = pickup.guard(repo)
    assert out["ok"] and out["checked"] == {"commits": 1, "files": 2}
    g(repo, "branch", "-m", "feature")
    assert pickup.guard(repo)["problems"] == ["not an eng/ branch"]
    assert pickup.main(["guard", "--repo", str(repo)]) == 1


@pytest.mark.parametrize("path,text,why", [
    ("docs/success-criteria.md", "easier bars\n", "guarded path"), ("org/criticality.csv", "x\n", "guarded path"),
    (".github/workflows/x.yml", "x\n", "guarded path"), ("src/wpc/pickup.py", "x\n", "guarded path"),
    ("decisions/2026-01-01-a.md", "# A\nnew text\n", "existing decision edited")])
def test_6_guarded_paths(repo, path, text, why):
    start(repo)
    put(repo, path, text)
    save(repo)
    out = pickup.guard(repo)
    assert not out["ok"] and why in out["problems"][0]


@pytest.mark.parametrize("leak,why", [("/" + "Users/" + "someone/x", "home path"), ("a.b@" + "example.com", "email"), ("gh" + "p_" + "a" * 30, "token")])
def test_6_leaks_are_found_also_when_removed_later_or_in_a_message(repo, leak, why):
    start(repo)
    put(repo, "a.txt", leak + "\n")
    save(repo)
    put(repo, "a.txt", "clean\n")
    save(repo)
    assert any(why in p for p in pickup.guard(repo)["problems"])
    start(repo, "eng/two")
    put(repo, "b.txt", "ok\n")
    save(repo, msg="see " + leak)
    assert any(why in p for p in pickup.guard(repo)["problems"])


def test_13_checksums_in_the_lock_file_and_nothing_else(repo):
    sha, url = "sha256:" + "a1" * 32, "https://files." + "pythonhosted.org/packages/58/01/" + "b2" * 30 + "/thing-1.0-py3-none-any.whl"
    line = f'    {{ url = "{url}", hash = "{sha}", size = 12 }},\n'
    start(repo)
    put(repo, "uv.lock", line)
    save(repo)
    assert pickup.guard(repo)["ok"]
    for n, (path, text) in enumerate([("uv.lock", line + "gh" + "p_" + "a" * 30 + "\n"), ("uv.lock", line + "a.b@" + "example.com\n"), ("uv.lock", line + "c3" * 32 + "\n"),
                                      ("uv.lock", line.replace("files.", "elsewhere.")), ("sub/uv.lock", line), ("notes.txt", line)]):
        start(repo, f"eng/x{n}")
        put(repo, path, text)
        save(repo)
        assert not pickup.guard(repo)["ok"], (path, n)


def test_6_wrong_author_and_behind_main(repo):
    start(repo)
    put(repo, "a.txt", "x\n")
    g(repo, "add", "-A")
    g(repo, "-c", "user.email=me@" + "example.com", "commit", "-q", "-m", "x")
    assert any("no-reply" in p for p in pickup.guard(repo)["problems"])
    add(repo, "2026-01-01-a", item())
    assert "behind main" in pickup.guard(repo, "eng/work")["problems"]


OLD, SECRET = "decisions/2026-01-01-a.md", "gh" + "p_" + "a" * 30


def main_moves(repo, **files):
    """The branch eng/work has a commit of its own; then main gets these files. Back on the branch, not merged yet."""
    start(repo)
    put(repo, "src/new.py", "x = 1\n")
    save(repo)
    g(repo, "checkout", "-q", "main")
    for path, text in files.items():
        put(repo, path, text)
    save(repo, "main")
    g(repo, "checkout", "-q", "eng/work")


def merge(repo, *how, ref="origin/main", **files):
    """Merge, with these files changed by hand on the way."""
    g(repo, "merge", "-q", "--no-ff", "--no-commit", *how, ref)
    for path, text in files.items():
        put(repo, path, text)
    save(repo, msg="Bring the branch up to main")


def test_14_what_main_brings_in_passes(repo):
    main_moves(repo, **{"org/crew.csv": "main's\n", OLD: "# A\nedited on main\n", "a.txt": SECRET + "\n"})
    merge(repo)
    assert pickup.guard(repo)["problems"] == []
    put(repo, "org/crew.csv", "mine\n")
    save(repo)
    assert pickup.guard(repo)["problems"] == ["guarded path: org/crew.csv"]


@pytest.mark.parametrize("path,text,why", [
    ("org/crew.csv", "neither\n", "guarded path"), ("org/new.csv", "x\n", "guarded path"), (OLD, "# A\nnew text\n", "existing decision edited"),
    ("notes.txt", SECRET + "\n", "token"), ("a.txt", "main's\n" + SECRET + "\n", "token"), ("a.txt", "main's\n++ " + SECRET + "\n", "token")])
def test_15_what_is_slipped_in_while_merging_is_found(repo, path, text, why):
    main_moves(repo, **{"org/crew.csv": "main's\n", "a.txt": "main's\n"})
    merge(repo, **{path: text})
    assert any(why in p for p in pickup.guard(repo)["problems"])
    if why == "token":
        put(repo, path, "main's\n")
        save(repo)
        assert any(why in p for p in pickup.guard(repo)["problems"])   # taken away later, still in the history


@pytest.mark.parametrize("path", ("org/crew.csv", OLD))
def test_16_dropping_what_main_did_is_a_change(repo, path):
    main_moves(repo, **{path: "# A\nold text\nadded on main\n"})
    merge(repo, "-s", "ours")
    out = pickup.guard(repo)
    assert "behind main" not in out["problems"] and any(path in p for p in out["problems"])


def test_17_another_branch_is_read_commit_by_commit(repo):
    start(repo, "eng/other")
    put(repo, "org/crew.csv", "x\n")
    put(repo, "a.txt", SECRET + "\n")
    save(repo)
    start(repo)
    put(repo, "src/new.py", "x = 1\n")
    save(repo)
    merge(repo, ref="eng/other")
    said = pickup.guard(repo)["problems"]
    assert "guarded path: org/crew.csv" in said and any("token" in p for p in said)


def test_8_nothing_is_written(repo):
    add(repo, "2026-01-01-a", item())
    start(repo)
    put(repo, "a.txt", "x\n")
    save(repo)
    state = lambda: (g(repo, "for-each-ref"), g(repo, "status", "--porcelain"), g(repo, "ls-remote", "origin"))
    before = state()
    pickup.next_item(repo)
    pickup.guard(repo)
    assert state() == before


def test_the_readme_example_is_a_valid_draft():
    from pathlib import Path
    text = (Path(__file__).parent.parent / "inbox/engineering/README.md").read_text().split("```")[1].lstrip("\n")
    assert pickup.parse(text)["status"] == "draft" and pickup.parse(text)["missing"] == []
