import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "night_run.sh"
MEM = '{"ran": false, "reason": "memory low", "week": 1}'
RAN = '{"ran": true, "week": 1}'
DONE = '{"ran": false, "reason": "already ran this night", "week": 1}'


def run(tmp_path, outputs, rc=0, hour="23"):
    """A stub 'night' prints the given outputs in turn (the last one repeats); returns (calls, exit code)."""
    stub = tmp_path / "stub.sh"
    stub.write_text("#!/bin/sh\nn=$(cat %s/n 2>/dev/null || echo 0)\nn=$((n+1)); echo $n > %s/n\ncase $n in\n%s\nesac\nexit %d\n" % (
        tmp_path, tmp_path, "\n".join(f"{i + 1}) echo '{o}';;" for i, o in enumerate(outputs[:-1])) + f"\n*) echo '{outputs[-1]}';;", rc))
    stub.chmod(0o755)
    env = dict(os.environ, WATERCO_UPDATE_CMD="true", WATERCO_PUSH_CMD="true", WATERCO_SITE_CMD="true", WATERCO_PY=str(stub), WATERCO_RETRY_SECS="0", WATERCO_LOG=str(tmp_path / "log"))
    env["WATERCO_HOUR"] = hour  # pretend the clock
    r = subprocess.run(["sh", str(SCRIPT)], env=env, timeout=30)
    n = int((tmp_path / "n").read_text())
    return n, r.returncode


def test_retries_then_runs(tmp_path):
    assert run(tmp_path, [MEM, MEM, RAN]) == (3, 0)


def test_one_call_when_it_ran(tmp_path):
    assert run(tmp_path, [RAN]) == (1, 0)


def test_one_call_when_already_ran(tmp_path):
    assert run(tmp_path, [DONE]) == (1, 0)


def test_error_passes_through(tmp_path):
    assert run(tmp_path, ['{"ran": false, "reason": "boom"}'], rc=1) == (1, 1)


def test_no_endless_loop_past_the_stop_hour(tmp_path):
    assert run(tmp_path, [MEM], hour="8") == (1, 0)  # 08:00 is outside the window: one call, then stop
    assert run(tmp_path / "x", [MEM, MEM, RAN], hour="3") == (3, 0) if (tmp_path / "x").mkdir() is None else None  # 03:00 is inside
