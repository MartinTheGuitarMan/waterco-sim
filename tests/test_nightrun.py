import os
import time
from pathlib import Path

import numpy as np
import pytest

from wpc import grapevine, historian, nightrun, worklog

ROOT = Path(__file__).resolve().parent.parent
OK = lambda: 0.9


def night(out, n, **kw):
    return nightrun.run_night(ROOT, out, f"n{n}", free=kw.pop("free", OK), **kw)


def files(out):
    return {str(p.relative_to(out)): p.read_bytes() for p in sorted(Path(out).rglob("*")) if p.is_file() and p.name not in ("lock",)}


def test_continuity_equals_a_direct_run(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for n in range(3):
        assert night(a, n)["ran"]
    st = nightrun.load_state(b)
    st["week"] = 2
    b.mkdir()
    nightrun.save_state(b, st)
    assert night(b, 9)["ran"]
    fa, fb = files(a), files(b)
    for sub in ("weekly", "grapevine", "kpi"):
        ka = sorted(k for k in fa if k.startswith(f"reports/{sub}/"))
        kb = sorted(k for k in fb if k.startswith(f"reports/{sub}/"))
        assert len(kb) >= 1 and fa[ka[-1]] == fb[kb[-1]], sub
    assert fa["status.md"] == fb["status.md"]


def test_idempotent(tmp_path):
    assert night(tmp_path, 1)["ran"]
    before = files(tmp_path)
    r = night(tmp_path, 1)
    assert not r["ran"] and "already" in r["reason"]
    assert files(tmp_path) == before and nightrun.load_state(tmp_path)["week"] == 1


def test_atomic_on_failure_then_retry(tmp_path, monkeypatch):
    real = grapevine.write_week
    monkeypatch.setattr(grapevine, "write_week", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("planted")))
    with pytest.raises(RuntimeError):
        night(tmp_path, 1)
    assert nightrun.load_state(tmp_path)["week"] == 0
    assert not (tmp_path / "reports").exists() and not (tmp_path / "status.md").exists()
    assert not list(tmp_path.glob(".tmp-*"))
    monkeypatch.setattr(grapevine, "write_week", real)
    assert night(tmp_path, 2)["ran"] and nightrun.load_state(tmp_path)["week"] == 1


def test_memory_gate(tmp_path):
    r = night(tmp_path, 1, free=lambda: 0.2)
    assert not r["ran"] and "memory" in r["reason"] and nightrun.load_state(tmp_path)["week"] == 0
    assert not (tmp_path / "reports").exists()


def test_lock(tmp_path):
    with nightrun.lock(tmp_path):
        with pytest.raises(nightrun.Locked):
            night(tmp_path, 1)
    (tmp_path / "lock").write_text("999999")  # a process that is not running
    assert night(tmp_path, 1)["ran"]
    assert not (tmp_path / "lock").exists()


def test_historian_points_are_exactly_the_week(tmp_path):
    got = []
    r1 = night(tmp_path, 1, writer=lambda b: got.append(list(b)))
    first = [l for b in got for l in b]
    got.clear()
    r2 = night(tmp_path, 2, writer=lambda b: got.append(list(b)))
    second = [l for b in got for l in b]
    assert r1["points"] > 0 and r2["points"] > 0
    ts = lambda ls: {int(l.rsplit(" ", 1)[1]) for l in ls}
    assert max(ts(first)) < min(ts(second))
    assert len(first) == len(set(first)) and not set(first) & set(second)
    n_fields = sum(len(l.split(" ")[1].split(",")) for l in first)
    assert n_fields == r1["points"]
    assert len(ts(first)) == 168 * 12


def test_reminders_get_stronger_and_ack_resets(tmp_path):
    texts = []
    for n in range(5):
        night(tmp_path, n)
        texts.append(sorted((tmp_path / "reports" / "weekly").glob("*.md"))[-1].read_text())
    t3 = [next((l for l in t.splitlines() if "Tier 3" in l), None) for t in texts]
    assert t3[0] is None and t3[1] is None
    assert t3[2] and t3[3] and t3[4] and len({t3[2], t3[3], t3[4]}) == 3
    nightrun.ack(tmp_path, "tier3")
    st = nightrun.load_state(tmp_path)
    assert st["skipped3"] == 0 and st["last_t3"] == st["week"]
    night(tmp_path, 5)
    assert "Tier 3" not in sorted((tmp_path / "reports" / "weekly").glob("*.md"))[-1].read_text()


def test_speed(tmp_path):
    t0 = time.time()
    for n in range(10):
        night(tmp_path, n)
    assert time.time() - t0 < 60


def test_standalone_source():
    src = Path(nightrun.__file__).read_text().lower() + Path(historian.__file__).read_text().lower()
    for word in ("minion", "henchmen", "anthropic", "openai", "import mcp"):
        assert word not in src


def test_oncall_in_the_night_run(tmp_path, monkeypatch):
    from wpc import changes, company, core, oncall, world
    co = company.load()
    low = {**co.facts, "on-call mandate (SEK)": {1: "1000"}}   # so a costly job turns up soon whatever the history
    co = company.Company(low, co.crew, co.spares)
    monkeypatch.setattr(company, "load", lambda *a, **k: co)
    dated = changes.load()
    live = max(core.start_h(dated, s) for s in core.STEPS) / 168   # with every core step on
    oc = oncall.OnCall(nightrun.SEED)
    world.run(seed=nightrun.SEED, start=nightrun.START, hours=168 * 20, step_min=5, repair_delay=oc, dated=dated)
    first = next((int(d["hour"] // 168) for d in oc.decisions if d["escalated"] and d["hour"] // 168 >= live), None)
    assert first is not None
    st = nightrun.load_state(tmp_path)
    st["week"] = first
    st["last_t3"] = first  # so the weekly interval does not fire; only the inbox can
    tmp_path.mkdir(exist_ok=True)
    nightrun.save_state(tmp_path, st)
    assert night(tmp_path, 1)["ran"]
    items = list((tmp_path / "inbox").glob("*.md"))
    assert items and all("Above mandate: yes" in p.read_text() for p in items)
    text = sorted((tmp_path / "reports" / "weekly").glob("*.md"))[-1].read_text()
    assert "Tier 3" in text and "## On-call decisions" in text
    assert not (tmp_path / "_open_inbox").exists() and not list(tmp_path.glob(".tmp-*"))
    nightrun.ack(tmp_path, "tier3")
    assert not list((tmp_path / "inbox").glob("*.md")) and list((tmp_path / "inbox" / "handled").glob("*.md"))


def test_spend_in_the_report(tmp_path):
    from datetime import datetime
    from wpc import spend
    spend.Ledger(tmp_path / "spend.jsonl").record("claude-haiku-5-5", 1000, 1000, "t", datetime.now())
    assert night(tmp_path, 1)["ran"]
    text = sorted((tmp_path / "reports" / "weekly").glob("*.md"))[-1].read_text()
    assert "## Cloud spend" in text and "of 20.00 USD used" in text and "0 calls fell back" in text
    (tmp_path / "spend.jsonl").write_text("garbage\n")
    assert night(tmp_path, 2)["ran"]
    assert "unreadable" in sorted((tmp_path / "reports" / "weekly").glob("*.md"))[-1].read_text()


def fake_factory(transport, calls=None):
    from wpc import copilot_local, spend

    def make(out):
        return copilot_local.LocalCopilot(spend.Ledger(Path(out) / "spend.jsonl"), Path(out) / "copilot-cache.jsonl", transport, seed=nightrun.SEED)
    return make


GOODJ = '{"symptom": "noisy", "cause": "worn bearing", "fix": "swapped it", "spares": "bearing set"}'


def at_week(out, w):
    out.mkdir(parents=True, exist_ok=True)
    st = nightrun.load_state(out)
    st["week"] = w
    nightrun.save_state(out, st)


def test_copilot_second_arm(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    at_week(a, 20)
    at_week(b, 20)
    assert night(a, 1)["ran"]
    n = []
    assert night(b, 1, copilot_factory=fake_factory(lambda p: (n.append(1), GOODJ, 50, 10)[1:]))["ran"]
    ka = sorted((a / "reports" / "kpi").glob("*.md"))[0].read_text()
    kb = sorted((b / "reports" / "kpi").glob("*.md"))[0].read_text()
    assert "## Log as written" in kb and "## With the local Copilot" in kb and "Copilot counters" in kb
    assert ka.split("\n", 2)[2].strip() in kb  # the first arm equals the run without the factory
    for p in (b / "spend.jsonl").read_text().splitlines():
        e = __import__("json").loads(p)
        assert e["model"] == "local:gemma3-4b" and e["usd"] == 0
    cache = (b / "copilot-cache.jsonl").read_text().splitlines()
    assert all(set(__import__("json").loads(c)) == {"key", "text"} for c in cache)


def test_copilot_cache_survives_a_fresh_output_folder(tmp_path):
    import shutil
    a, b = tmp_path / "a", tmp_path / "b"
    n = []
    t = lambda p: (n.append(1), GOODJ, 5, 5)[1:]
    at_week(a, 20)
    assert night(a, 1, copilot_factory=fake_factory(t))["ran"]
    first = len(n)
    at_week(b, 20)
    assert first > 0
    shutil.copy(a / "copilot-cache.jsonl", b / "copilot-cache.jsonl")
    assert night(b, 1, copilot_factory=fake_factory(t))["ran"]
    assert len(n) == first


def test_copilot_down_still_gives_a_night(tmp_path):
    def boom(p):
        raise TimeoutError("down")
    at_week(tmp_path, 20)
    assert night(tmp_path, 1, copilot_factory=fake_factory(boom))["ran"]
    k = sorted((tmp_path / "reports" / "kpi").glob("*.md"))[0].read_text()
    assert "## With the local Copilot" in k and "failed calls" in k and not list(tmp_path.glob(".tmp-*"))


def incident_kinds(out):
    p = Path(out) / "incidents.jsonl"
    return [__import__("json").loads(l)["kind"] for l in p.read_text().splitlines()] if p.exists() else []


def test_incidents_from_the_night_run(tmp_path):
    low = tmp_path / "low"
    assert not night(low, 1, free=lambda: 0.1)["ran"]
    assert incident_kinds(low) == ["memory_skip"]
    night(low, 1, free=lambda: 0.1)
    assert incident_kinds(low) == ["memory_skip"]  # same night, same kind: once
    ok = tmp_path / "ok"
    assert night(ok, 1)["ran"] and incident_kinds(ok) == []
    down = tmp_path / "down"
    at_week(down, 20)

    def boom(p):
        raise TimeoutError("down")
    assert night(down, 1, copilot_factory=fake_factory(boom))["ran"] and incident_kinds(down) == ["copilot_down"]
    rej = tmp_path / "rej"
    at_week(rej, 20)
    assert night(rej, 1, copilot_factory=fake_factory(lambda p: ("not json", 1, 1)))["ran"] and incident_kinds(rej) == ["copilot_rejected"]
