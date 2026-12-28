"""Rewrite the README status block between its markers. Generated parts belong to the sim; nothing else is touched.

Acceptance: decisions/2026-12-20-status-block-acceptance.md.
"""
import json
from pathlib import Path

START, END = "<!-- status:start -->", "<!-- status:end -->"
DIMS = ["data", "human capital", "internal", "external"]


def latest_decisions(root, n=3):
    files = sorted((p for p in (Path(root) / "decisions").glob("20*.md")), key=lambda p: p.name, reverse=True)
    return files[:n]


def open_items(root):
    d = Path(root) / "inbox"
    return sorted(p.name for p in d.glob("*.md")) if d.is_dir() else []


def built(root):
    """One entry per reports/*-check.md, titled by its first heading. A report only exists after its checks ran."""
    out = []
    for p in sorted((Path(root) / "reports").glob("*-check.md")):
        first = p.read_text().splitlines()[0].lstrip("# ").strip() if p.read_text().strip() else p.stem
        out.append(f"[{first.split(' (')[0]}](reports/{p.name})")
    return out


def render(root, sim_week=None, maturity="org/maturity.json"):
    """maturity = the company's scores, or None if it has none."""
    root = Path(root)
    m = json.loads((root / maturity).read_text()) if maturity else None
    sim = "simulation not started yet" if sim_week is None else f"sim week {sim_week}"
    if m:
        mat = " · ".join(f"{d} {m[d]}" for d in DIMS)
        paras = [f"**Status:** chapter {m['chapter']} ({m['chapter_name']}) · {sim} · maturity: {mat}."]
    else:
        paras = [f"**Status:** {sim}."]
    dec = latest_decisions(root)
    if dec:
        paras.append("Latest decisions: " + "; ".join(f"[{p.stem[11:].replace('-', ' ')}](decisions/{p.name})" for p in dec) + ".")
    b = built(root)
    if b:
        paras.append("Built and checked so far: " + "; ".join(b) + ".")
    items = open_items(root)
    paras.append(f"Open for the owner: {len(items)} item{'s' if len(items) != 1 else ''} in `inbox/`.")
    paras.append("*This block is updated by the night run.*")
    return "\n\n".join(paras)


def update_readme(root, sim_week=None, write=True):
    path = Path(root) / "README.md"
    text = path.read_text()
    if text.count(START) != 1 or text.count(END) != 1 or text.index(END) < text.index(START):
        raise ValueError("README needs exactly one status:start before one status:end")
    a = text.index(START) + len(START)
    b = text.index(END)
    new = text[:a] + "\n" + render(root, sim_week) + "\n" + text[b:]
    if write and new != text:
        path.write_text(new)
    return new
