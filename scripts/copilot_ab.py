"""One simulated year, four log arms: as written, rules Copilot (creativity 0 and 0.3), local-model Copilot.
Run on the night host (needs Ollama on 127.0.0.1:11434). Writes reports/local-copilot-check.md.
Acceptance: decisions/2026-12-20-local-copilot-acceptance.md ("Real run")."""
import sys
import tempfile
import time
from pathlib import Path

from wpc import copilot_local, kpi, spend, worklog, world

SEED = 2
res = world.run(seed=SEED, hours=24 * 364, step_min=60, record_every=24)
cast = worklog.load_cast()
tmp = Path(tempfile.mkdtemp())
ledger = spend.Ledger(tmp / "spend.jsonl")
local = copilot_local.LocalCopilot(ledger, tmp / "cache.jsonl", seed=SEED)
arms = {"as written": None, "rules, creativity 0.0": worklog.Copilot(0.0, SEED),
        "rules, creativity 0.3": worklog.Copilot(0.3, SEED), "local model gemma3:4b": local}
out = []
for name, cp in arms.items():
    t0 = time.time()
    rows, sides = worklog.build_log(res, cast, SEED, copilot=cp, accept_all=cp is not None)
    secs = time.time() - t0
    corr = [s for s in sides if s["kind"] == "corrective"]
    right = sum(1 for s in corr if s["cause_true"] is True)
    wrong = sum(1 for s in corr if s["cause_true"] is False)
    k = kpi.compute(res, rows, sides)
    out.append((name, worklog.completeness(rows), len(corr), right, wrong, k["spares_truth"], k["spares_log"],
                k["spares_missing"], k["spares_wrong"], secs))
st = local.stats
lines = ["# Local-model Copilot check (2026-12-20)", "",
         "Criteria set first: `decisions/2026-12-20-local-copilot-acceptance.md`. One simulated year, seed 2, model `gemma3:4b` through Ollama on the night host, proposals accepted in every arm that has a Copilot.", "",
         "| Arm | Log completeness | Corrective jobs | Cause right | Cause wrong | Spares cost, truth (SEK) | Spares cost, log (SEK) | Missing (SEK) | Wrong (SEK) | Seconds |",
         "|---|---|---|---|---|---|---|---|---|---|"]
for n, c, nc, r, w, t, l, m, wr, sec in out:
    lines.append(f"| {n} | {c:.2f} | {nc} | {r} | {w} | {t:,.0f} | {l:,.0f} | {m:,.0f} | {wr:,.0f} | {sec:.0f} |")
calls = st["calls"] + st["cached"]
lines += ["", f"Local arm: {st['calls']} model calls, {st['valid']} valid answers, {st['rejected']} rejected, {st['down']} failed, {st['fallback']} answered by the rules Copilot instead, {st['circuit_open']} skipped with the server marked down.",
          f"Valid share of corrective jobs: {st['valid'] / max(1, st['valid'] + st['fallback']):.0%} (criterion: at least 90% to count as run).",
          f"Spend ledger: {ledger.summary(__import__('datetime').datetime.now())}."]
Path("reports/local-copilot-check.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
