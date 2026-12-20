"""Cloud spend counter and gate. Standalone, no network, never calls a model.

Acceptance: decisions/2026-12-20-spend-acceptance.md. Cap: decisions/2026-12-20-cost-cap-and-data-licence.md.
"""
import json
from datetime import datetime
from pathlib import Path

CAP_USD = 20.0
# list prices, USD per million tokens (input, output), Claude docs 2026-12-20; Haiku has a long-prompt tier
PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0), "claude-opus-5-5": (4.0, 20.0)}
HAIKU_LONG = ("claude-haiku-5-5", 100_000, (0.50, 2.50))
FIELDS = ("ts", "month", "model", "tokens_in", "tokens_out", "usd", "purpose", "blocked")


class LedgerError(Exception):
    pass


def is_local(model):
    return model.startswith("local:")


def cost(model, tokens_in, tokens_out):
    if tokens_in < 0 or tokens_out < 0:
        raise LedgerError("negative token count")
    if is_local(model):
        return 0.0
    if model not in PRICES:
        raise LedgerError(f"unknown model {model!r}: no price, so no call")
    p_in, p_out = PRICES[model]
    if model == HAIKU_LONG[0] and tokens_in > HAIKU_LONG[1]:
        p_in, p_out = HAIKU_LONG[2]
    return (tokens_in * p_in + tokens_out * p_out) / 1e6


def month_of(now):
    return now.strftime("%Y-%m")


class Ledger:
    def __init__(self, path, cap=CAP_USD):
        self.path, self.cap = Path(path), cap

    def entries(self):
        if not self.path.exists():
            return []
        out = []
        for i, line in enumerate(self.path.read_text().splitlines(), 1):
            if not line.strip():
                continue
            try:
                e = json.loads(line)
                assert set(e) == set(FIELDS) and e["usd"] >= 0 and e["tokens_in"] >= 0 and e["tokens_out"] >= 0
            except Exception:
                raise LedgerError(f"{self.path.name} line {i} is not a valid entry") from None
            out.append(e)
        return out

    def total(self, now):
        m = month_of(now)
        return sum(e["usd"] for e in self.entries() if e["month"] == m)

    def blocked(self, now):
        m = month_of(now)
        return sum(1 for e in self.entries() if e["month"] == m and e["blocked"])

    def _append(self, now, model, tin, tout, usd, purpose, blocked):
        e = dict(ts=now.isoformat(timespec="seconds"), month=month_of(now), model=model, tokens_in=int(tin),
                 tokens_out=int(tout), usd=round(usd, 6), purpose=str(purpose)[:60], blocked=blocked)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a") as f:
            f.write(json.dumps(e) + "\n")

    def allowed(self, model, est_in, max_out, now):
        """True if the worst case for this call stays within the month's cap. Fails closed on a bad ledger."""
        worst = cost(model, est_in, max_out)
        if worst == 0.0:
            return True
        try:
            return self.total(now) + worst <= self.cap
        except LedgerError:
            return False

    def record(self, model, tokens_in, tokens_out, purpose, now):
        """Book what the call actually used (tokens as the API reports them)."""
        usd = cost(model, tokens_in, tokens_out)
        self._append(now, model, tokens_in, tokens_out, usd, purpose, False)
        return usd

    def guarded(self, model, est_in, max_out, purpose, now, cloud, fallback):
        """Run cloud() -> (result, tokens_in, tokens_out) if allowed, else fallback(). Content is never stored."""
        if self.allowed(model, est_in, max_out, now):
            result, tin, tout = cloud()
            self.record(model, tin, tout, purpose, now)
            return result
        try:
            self._append(now, model, 0, 0, 0.0, purpose, True)
        except OSError:
            pass
        return fallback()

    def summary(self, now):
        try:
            return f"{self.total(now):.2f} of {self.cap:.2f} USD used in {month_of(now)}; {self.blocked(now)} calls fell back to the rules stand-ins"
        except LedgerError as e:
            return f"ledger unreadable ({e}); cloud calls are blocked until it is fixed"
