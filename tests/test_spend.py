import json
from datetime import datetime

import pytest

from wpc import spend

NOW = datetime(2026, 12, 21, 22, 0)


def led(tmp_path, cap=20.0):
    return spend.Ledger(tmp_path / "spend.jsonl", cap)


def test_prices():
    assert spend.cost("claude-sonnet-5-5", 1_000_000, 1_000_000) == pytest.approx(12.0)
    assert spend.cost("claude-haiku-5-5", 1_000_000 // 10, 1_000_000) == pytest.approx(0.51)
    assert spend.cost("claude-opus-5-5", 500_000, 100_000) == pytest.approx(4.0)
    assert spend.cost("claude-haiku-5-5", 200_000, 10_000) == pytest.approx(0.125)  # long-prompt tier
    with pytest.raises(spend.LedgerError):
        spend.cost("claude-mystery-9", 1, 1)


def test_local_is_free(tmp_path):
    L = led(tmp_path, cap=0.0)
    assert spend.cost("local:qwen", 10**9, 10**9) == 0 and L.allowed("local:qwen", 10**9, 10**9, NOW)


def test_cap_and_month(tmp_path):
    L = led(tmp_path, cap=1.0)
    assert L.allowed("claude-sonnet-5-5", 10_000, 10_000, NOW)  # worst case 0.12
    L.record("claude-sonnet-5-5", 40_000, 40_000, "t", NOW)  # 0.48
    assert L.allowed("claude-sonnet-5-5", 10_000, 10_000, NOW)  # 0.48 + 0.12 <= 1
    L.record("claude-sonnet-5-5", 40_000, 40_000, "t", NOW)  # 0.96
    assert not L.allowed("claude-sonnet-5-5", 10_000, 10_000, NOW)
    assert L.allowed("claude-sonnet-5-5", 10_000, 10_000, datetime(2027, 1, 1, 22))


def test_persistence(tmp_path):
    led(tmp_path).record("claude-haiku-5-5", 1000, 1000, "t", NOW)
    assert led(tmp_path).total(NOW) == pytest.approx(0.0006)


def test_fail_closed(tmp_path):
    L = led(tmp_path)
    L.path.write_text("not json\n")
    with pytest.raises(spend.LedgerError):
        L.total(NOW)
    assert not L.allowed("claude-haiku-5-5", 10, 10, NOW) and "unreadable" in L.summary(NOW)
    bad = dict(ts="x", month="2026-12", model="claude-haiku-5-5", tokens_in=-5, tokens_out=1, usd=0.0, purpose="p", blocked=False)
    L.path.write_text(json.dumps(bad) + "\n")
    with pytest.raises(spend.LedgerError):
        L.entries()
    with pytest.raises(spend.LedgerError):
        L.record("claude-haiku-5-5", -1, 5, "t", NOW)


def test_fallback(tmp_path):
    L = led(tmp_path, cap=0.01)
    called = []
    out = L.guarded("claude-sonnet-5-5", 10_000, 10_000, "log entry", NOW, lambda: called.append(1) or ("cloud", 1, 1), lambda: "rules")
    assert out == "rules" and not called
    e = L.entries()[-1]
    assert e["blocked"] and e["usd"] == 0 and L.blocked(NOW) == 1
    ok = led(tmp_path, cap=5.0)
    assert ok.guarded("claude-haiku-5-5", 100, 100, "x", NOW, lambda: ("cloud", 100, 100), lambda: "rules") == "cloud"


def test_actual_not_estimate(tmp_path):
    L = led(tmp_path)
    L.guarded("claude-sonnet-5-5", 50_000, 50_000, "x", NOW, lambda: ("r", 1000, 100), lambda: "rules")
    assert L.total(NOW) == pytest.approx((1000 * 2 + 100 * 10) / 1e6)


def test_no_content_stored(tmp_path):
    L = led(tmp_path)
    L.guarded("claude-haiku-5-5", 10, 10, "log entry", NOW, lambda: ("SECRET REPLY TEXT", 10, 10), lambda: "r")
    raw = L.path.read_text()
    assert "SECRET" not in raw and set(json.loads(raw)) == set(spend.FIELDS)
