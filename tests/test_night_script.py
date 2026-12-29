import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from wpc import nightrun

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "night_run.sh"
with tempfile.TemporaryDirectory() as _d:  # the night's own words, not ours: a made-up wording hid a retry that never worked
    MEM = json.dumps(nightrun.run_night(SCRIPT.parent.parent, _d, "2026-12-28", free=lambda: 0.32))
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


def test_the_memory_skip_is_a_real_one():
    r = json.loads(MEM)
    assert r["ran"] is False and "32%" in r["reason"]


def test_a_refusal_that_mentions_memory_is_not_tried_again(tmp_path):
    no = '{"ran": false, "reason": "the night is refused: free memory of a pump is unknown"}'
    assert run(tmp_path, [no, RAN], rc=1) == (1, 1)


def test_a_try_after_midnight_belongs_to_the_evening_before(tmp_path):
    """The script's own command, with a stand-in python and a clock that passes midnight; an update restarts the script once."""
    root, bin_ = tmp_path / "repo", tmp_path / "bin"
    for d in (root / "scripts", root / ".venv" / "bin", bin_):
        d.mkdir(parents=True)
    shutil.copy(SCRIPT, root / "scripts")

    def tool(path, body):
        path.write_text("#!/bin/sh\n" + body)
        path.chmod(0o755)

    # the date moves on after the first reading; the hour is set by WATERCO_HOUR
    tool(bin_ / "date", f'if [ -e {tmp_path}/late ]; then echo 2026-12-29; else touch {tmp_path}/late; echo 2026-12-28; fi\n')
    # the update brings a new commit, so the script starts itself again
    commit = "git -c user.name=t -c user.email=t -c commit.gpgsign=false commit -q --allow-empty -m x"
    subprocess.run(f"git init -q . && {commit}", shell=True, cwd=root, check=True)
    tool(bin_ / "update", f"echo x >> {tmp_path}/updates\n{commit}\n")
    tool(root / ".venv" / "bin" / "python",
         f"echo \"$*\" >> {tmp_path}/calls\nif [ $(wc -l < {tmp_path}/calls) -lt 3 ]; then echo '{MEM}'; else echo '{RAN}'; fi\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith("WATERCO_")}
    env |= dict(HOME=str(tmp_path), PATH=f"{bin_}:{env['PATH']}", WATERCO_UPDATE_CMD=str(bin_ / "update"), WATERCO_PUSH_CMD="true",
                WATERCO_SITE_CMD="true", WATERCO_RETRY_SECS="0", WATERCO_HOUR="23", WATERCO_LOG=str(tmp_path / "log"))
    r = subprocess.run(["sh", str(root / "scripts" / SCRIPT.name)], env=env, timeout=30)
    calls = (tmp_path / "calls").read_text().splitlines()
    assert r.returncode == 0 and (tmp_path / "updates").read_text().count("x") == 1
    assert len(calls) == 3 and all(c.endswith("--night 2026-12-28") for c in calls)
