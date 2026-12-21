import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "update_code.sh"


def g(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def env(tmp_path, monkeypatch):
    cfg = tmp_path / "gitconfig"
    cfg.write_text("[user]\n\tname = T\n\temail = t@users.noreply.github.com\n[init]\n\tdefaultBranch = main\n[protocol \"file\"]\n\tallow = always\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(cfg))
    remote = tmp_path / "remote.git"
    g(tmp_path, "init", "-q", "--bare", str(remote))
    dev = tmp_path / "dev"
    g(tmp_path, "init", "-q", str(dev))
    (dev / "scripts").mkdir()
    (dev / "scripts/update_code.sh").write_text(SCRIPT.read_text())
    (dev / "a.txt").write_text("1\n")
    g(dev, "add", "."); g(dev, "commit", "-q", "-m", "one"); g(dev, "push", "-q", str(remote), "main")
    night = tmp_path / "night"
    g(tmp_path, "clone", "-q", str(remote), str(night))
    return dev, night, str(remote)


def run(night, remote, smoke="true"):
    e = dict(os.environ, WATERCO_CODE_REMOTE=remote, WATERCO_SMOKE=smoke)
    r = subprocess.run(["sh", str(night / "scripts/update_code.sh")], env=e, capture_output=True, text=True)
    assert r.returncode == 0
    return r.stdout.strip()


def commit(dev, remote, name="b.txt", text="2\n"):
    (dev / name).write_text(text)
    g(dev, "add", "."); g(dev, "commit", "-q", "-m", name); g(dev, "push", "-q", remote, "main")


def test_fast_forwards(env):  # a, g
    dev, night, remote = env
    commit(dev, remote)
    out = run(night, remote)
    assert "updated" in out and (night / "b.txt").exists() and g(night, "rev-parse", "HEAD") == g(dev, "rev-parse", "HEAD")


def test_nothing_new(env):  # b
    dev, night, remote = env
    assert "up to date" in run(night, remote)


def test_dirty_tree(env):  # c
    dev, night, remote = env
    commit(dev, remote)
    (night / "a.txt").write_text("changed\n")
    assert "dirty" in run(night, remote) and not (night / "b.txt").exists()


def test_diverged(env):  # d
    dev, night, remote = env
    commit(dev, remote)
    (night / "local.txt").write_text("x\n")
    g(night, "add", "."); g(night, "commit", "-q", "-m", "local")
    before = g(night, "rev-parse", "HEAD")
    assert "not a fast-forward" in run(night, remote) and g(night, "rev-parse", "HEAD") == before


def test_broken_update_is_rolled_back(env):  # e
    dev, night, remote = env
    before = g(night, "rev-parse", "HEAD")
    commit(dev, remote)
    assert "rolled back" in run(night, remote, smoke="test ! -e b.txt") and g(night, "rev-parse", "HEAD") == before


def test_unreachable_remote(env, tmp_path):  # f
    dev, night, remote = env
    before = g(night, "rev-parse", "HEAD")
    assert "unreachable" in run(night, str(tmp_path / "gone.git")) and g(night, "rev-parse", "HEAD") == before


def test_ahead_of_remote_is_left_alone(env):
    dev, night, remote = env
    (night / "local.txt").write_text("x\n")
    g(night, "add", "."); g(night, "commit", "-q", "-m", "local")
    assert "ahead" in run(night, remote)
