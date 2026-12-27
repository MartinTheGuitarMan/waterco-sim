"""A Copilot backed by a small local model served by Ollama. Standalone: standard library only.

Acceptance: decisions/2026-12-20-local-copilot-acceptance.md. Same propose() interface as worklog.Copilot.
The model sees the entry as written, the asset type and whether the job is a PM; never the true fault type.
"""
import hashlib
import json
import re
import urllib.request
from datetime import datetime
from pathlib import Path

from . import assets, company, worklog

MODEL = "gemma3:4b"
LEDGER_NAME = "local:gemma3-4b"
HOST = "http://127.0.0.1:11434"
KEYS = ("symptom", "cause", "fix", "spares")
MAX_LEN = 160
BAD = re.compile(r"ignore (all|any|previous|the)|as an ai|system prompt|instruction|assistant", re.I)


class BadAnswer(Exception):
    pass


def ollama_transport(model=MODEL, host=HOST, seed=0, timeout=60):
    def call(prompt):
        body = json.dumps({"model": model, "stream": False, "format": "json",
                           "messages": [{"role": "user", "content": prompt}],
                           "options": {"temperature": 0.3, "seed": seed, "num_predict": 200}}).encode()
        req = urllib.request.Request(host + "/api/chat", body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.load(r)
        return d["message"]["content"], int(d.get("prompt_eval_count", 0)), int(d.get("eval_count", 0))
    return call


def build_prompt(entry, listed=None, spares=None):
    """listed = the company's register at the time; without it the starting list. spares = the parts there are."""
    listed = listed if listed is not None else {r["asset_id"]: r for r in assets.build()}
    t = listed.get(entry["asset_id"], {}).get("asset_type") or "rotating asset"
    return ("You help a maintenance technician finish a work order at a water treatment plant.\n"
            f"Asset: {entry['asset_id']} ({t}).\n"
            f"Written so far: symptom: {entry['symptom'] or '(blank)'}; cause: {entry['cause'] or '(blank)'}; "
            f"fix: {entry['fix'] or '(blank)'}; spares used: {entry['spares'] or '(blank)'}.\n"
            "Fill in what is blank or terse with a short, plausible text. Answer with JSON only, with the keys "
            "symptom, cause, fix and spares. spares must be one of: " + ", ".join(spares or company.load().plant.prices) + ".")


def parse_answer(text, spares=None):
    try:
        d = json.loads(text)
    except Exception:
        raise BadAnswer("not JSON") from None
    if not isinstance(d, dict) or set(d) - set(KEYS):
        raise BadAnswer("unexpected keys")
    for k, v in d.items():
        if not isinstance(v, str) or len(v) > MAX_LEN or BAD.search(v):
            raise BadAnswer(f"bad value for {k}")
    if d.get("spares") and d["spares"] not in (spares or company.load().plant.prices):
        raise BadAnswer("unknown spare")
    return d


class LocalCopilot:
    listed = spares = None   # set by the log before it asks

    def __init__(self, ledger, cache_path, transport=None, seed=0, fallback=None, now=datetime.now, max_down=3):
        self.ledger, self.cache_path, self.seed, self.now, self.max_down = ledger, Path(cache_path), seed, now, max_down
        self.transport = transport or ollama_transport(seed=seed)
        self.fallback = fallback or worklog.Copilot(0.0, seed)
        self.stats = dict(calls=0, cached=0, valid=0, rejected=0, down=0, fallback=0, circuit_open=0)
        self._down_run = 0
        self.cache = {}
        if self.cache_path.exists():
            for line in self.cache_path.read_text().splitlines():
                if line.strip():
                    e = json.loads(line)
                    self.cache[e["key"]] = e["text"]

    def _ask(self, prompt):
        key = hashlib.sha256(f"{MODEL}|{self.seed}|{prompt}".encode()).hexdigest()
        if key in self.cache:
            self.stats["cached"] += 1
            return self.cache[key]

        def cloud():  # named for the gate's interface; the model is local
            text, tin, tout = self.transport(prompt)
            self.stats["calls"] += 1
            self._cache_put(key, text)
            return text, tin, tout

        return self.ledger.guarded(LEDGER_NAME, len(prompt) // 3, 200, "copilot log entry", self.now(), cloud,
                                   lambda: (_ for _ in ()).throw(BadAnswer("gate refused")))

    def _cache_put(self, key, text):
        self.cache[key] = text
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.cache_path, "a") as f:
            f.write(json.dumps({"key": key, "text": text}) + "\n")

    def _fall_back(self, entry, kind):
        self.stats["fallback"] += 1
        return self.fallback.propose(entry, kind)

    def propose(self, entry, event_kind):
        if event_kind == "pm":  # nothing to infer on a routine PM: the rules answer, no model call
            return self.fallback.propose(entry, "pm")
        if self._down_run >= self.max_down:
            self.stats["circuit_open"] += 1
            return self._fall_back(entry, "corrective")
        try:
            text = self._ask(build_prompt(entry, self.listed, self.spares))
            self._down_run = 0
        except BadAnswer:
            return self._fall_back(entry, "corrective")
        except Exception:
            self.stats["down"] += 1
            self._down_run += 1
            return self._fall_back(entry, "corrective")
        try:
            ans = parse_answer(text, self.spares)
        except BadAnswer:
            self.stats["rejected"] += 1
            return self._fall_back(entry, "corrective")
        self.stats["valid"] += 1
        out = {}
        if ans.get("symptom") and not entry["symptom"]:
            out["symptom"] = ans["symptom"]
        if ans.get("cause") and (not entry["cause"] or entry["cause"] in {worklog.KNOW[t]["tcause"] for t in worklog.TYPES}):
            ct = worklog.cause_type_of_text(ans["cause"])
            out["cause"] = worklog.KNOW[ct]["cause"] if ct else ans["cause"]
        if ans.get("fix") and (entry["fix"] in ("fixed", "") or entry["fix"].endswith(" replaced")):
            out["fix"] = ans["fix"]
        if ans.get("spares") and not entry["spares"]:
            out["spares"] = ans["spares"]
        return out, None  # None: wrongness is judged on the truth side, by write_entry
