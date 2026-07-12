#!/usr/bin/env python3
"""Render the SessionStart resume brief for claude-kb-os.

PUSHES real working context into a new chat so it already knows where the user
left off — the fix for the old pull-based memory. Reads the kb/state/ layer
plus tasks/goals/decisions/learnings and prints a compact brief to stdout.

Used by .claude/hooks/session-start.sh. Also reusable by /continue.
Pure stdlib. Never raises (prints what it can).
"""
from __future__ import annotations

import datetime as dt
import os
import re
from pathlib import Path

from kb_textutil import trunc

ROOT = Path(os.environ.get("KB_ROOT", Path.home() / "claude-kb-os"))
STATE = ROOT / "kb" / "state"
PROJECTS = STATE / "projects"


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except Exception:
        return ""


def fm(text: str, key: str) -> str:
    m = re.search(rf"^{key}:\s*(.+)$", text, re.M)
    return m.group(1).strip() if m else ""


def _clean(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)  # md link → label
    s = re.sub(r"<!--.*?-->", "", s)
    s = s.replace("**", "")
    s = re.sub(r"(?<=[)\s])_|_(?=[(\s])", "", s)  # strip italic underscores like _(…)_
    return re.sub(r"\s+", " ", s).strip(" _")


def line_after(text: str, marker: str, n: int = 140) -> str:
    m = re.search(re.escape(marker) + r"\s*(.+)", text)
    if not m:
        return ""
    return trunc(_clean(m.group(1)), n)


def section_first_line(text: str, heading: str, n: int = 130) -> str:
    m = re.search(r"^##\s+" + re.escape(heading) + r"\s*\n(.*?)(?=^##\s|\Z)", text, re.S | re.M)
    if not m:
        return ""
    for ln in m.group(1).splitlines():
        s = _clean(ln.strip().lstrip("-").strip())
        if s and not s.startswith("(none"):
            return trunc(s, n)
    return ""


def newest_titles(d: Path, k: int = 3, focus: str = ""):
    """Newest k titles, but float ones relevant to the focus project to the top
    (W4: ask about an old-but-relevant decision and it still surfaces)."""
    if not d.is_dir():
        return []
    files = [f for f in d.glob("*.md")
             if f.name.lower() not in ("readme.md", "index.md") and not f.name.startswith("_")]
    foc = focus.lower().strip()

    def relevant(f):
        if not foc:
            return 0
        return 1 if foc in (f.stem + " " + read(f)[:600]).lower() else 0

    files.sort(key=lambda f: (relevant(f), f.stat().st_mtime), reverse=True)
    out = []
    for f in files[:k]:
        t = read(f)
        m = re.search(r"^#\s+(.+)$", t, re.M)
        title = m.group(1).strip() if m else f.stem
        out.append(re.sub(r"\s+", " ", title)[:80])
    return out


def unchecked(text: str, limit: int = 5):
    items = []
    for ln in text.splitlines():
        m = re.match(r"\s*-\s*\[ \]\s*(.+)", ln)
        if m:
            s = m.group(1)
            s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)  # strip md link → label
            s = re.sub(r"\s+", " ", s).strip()
            items.append(s[:90])
    return items[:limit]


def render() -> str:
    now = dt.datetime.now()
    out = []
    p = out.append

    p(f"=== claude-kb-os · {now:%Y-%m-%d %H:%M} ===")

    nowmd = read(STATE / "now.md")
    focus = fm(nowmd, "focus")
    focus_line = line_after(nowmd, "**📍 Focus:**")
    next_line = line_after(nowmd, "**▶ Next action:**")
    if focus_line or focus:
        p("")
        p(f"📍 NOW → {focus_line or focus}")
    if next_line:
        p(f"   ▶ next: {next_line}")

    # active projects
    rows, paused = [], 0
    if PROJECTS.is_dir():
        files = sorted(PROJECTS.glob("*.md"), key=lambda f: f.stat().st_mtime, reverse=True)
        for f in files:
            t = read(f)
            st = fm(t, "status")
            if st == "paused":
                paused += 1
            if st and st != "active":
                continue
            slug = f.stem
            left = section_first_line(t, "Where I left off") or line_after(t, "**Goal:**", 90)
            rows.append((slug, left))
    if rows or paused:
        p("")
        if rows:
            p("🗂  Active projects (→ /continue <name>):")
            for slug, left in rows[:6]:
                left = trunc(left, 72)
                p(f"   • {slug:<20} {left}" if left else f"   • {slug}")
        if paused:
            p(f"   (+{paused} paused · /continue <name> reactivates)")

    # tasks
    tasks = unchecked(read(ROOT / "kb/tasks/active.md"))
    p("")
    if tasks:
        p("📋 Open tasks:")
        for t in tasks:
            p(f"   ◦ {t}")
    else:
        p("📋 Open tasks: none (kb/tasks/active.md)")

    # goals
    goals = unchecked(read(ROOT / "kb/goals/active.md"))
    if goals:
        p("🎯 Goals:")
        for g in goals:
            p(f"   ◦ {g}")

    # last session
    last = read(STATE / "last-session.md")
    if last:
        d = fm(last, "session_date")
        proj = fm(last, "project")
        thread = section_first_line(last, "")  # not used
        m = re.search(r"\*\*Open thread.*?\*\*\s*\n-\s*(.+)", last)
        ot = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
        p("")
        p(f"🧠 Last session ({d or '?'} · {proj or '?'}):")
        if ot and ot != "_n/a_":
            p(f"   ↪ resume: {trunc(ot, 140)}")

    # recent decisions / learnings (focus-relevant first)
    decs = newest_titles(ROOT / "kb/decisions", focus=focus)
    lrns = newest_titles(ROOT / "kb/learnings", focus=focus)
    if decs:
        p("🧩 Recent decisions: " + " · ".join(decs))
    if lrns:
        p("💡 Recent learnings: " + " · ".join(lrns))

    # undocumented decisions flagged by distill (W3)
    cand = unchecked(read(ROOT / "kb/decisions/_candidates.md"), limit=3)
    if cand:
        p(f"⚠️  {len(cand)} undocumented decision(s) → /decide: " + " · ".join(c[:50] for c in cand))

    p("")
    p("↪ /continue [project] · /wrap (checkpoint) · /deep-doc <topic> · /recall <q>")

    return "\n".join(out)


def main() -> None:
    print(render())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("=== claude-kb-os ===\n(resume brief unavailable — kb/state/ may be initializing)")
