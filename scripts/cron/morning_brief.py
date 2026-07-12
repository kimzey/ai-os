#!/usr/bin/env python3
"""Morning briefing (launchd: com.kbos.kb-morning-brief, 07:30 daily).

Pushes the day's context instead of waiting to be asked (roadmap Phase 2.2):
rolling kb/inbox/briefing.md = resume brief + last night's health summary,
plus a macOS notification. No LLM. Never raises."""
from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # scripts/ for resume_brief

ROOT = Path(os.environ.get("KB_ROOT", Path.home() / "claude-kb-os"))
OUT = ROOT / "kb" / "inbox" / "briefing.md"
HEALTH = ROOT / "kb" / "inbox" / "health-report.md"


def brief_body() -> str:
    import resume_brief
    return resume_brief.render()


def notify(msg: str) -> None:
    try:
        subprocess.run(
            ["osascript", "-e",
             f'display notification "{msg}" with title "the user AI OS ☀️"'],
            capture_output=True, timeout=10)
    except Exception:
        pass


def main() -> None:
    today = dt.date.today().isoformat()
    body = brief_body()
    lines = [f"# ☀️ Morning brief — {today}", "", "```", body, "```"]
    if HEALTH.exists():
        try:
            summary = next((l for l in HEALTH.read_text(encoding="utf-8").splitlines()
                            if l.startswith("**Scanned:")), "")
            lines += ["", f"🩺 {summary or 'health report waiting'} → kb/inbox/health-report.md"]
        except Exception:
            pass
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    notify("Brief ready → kb/inbox/briefing.md")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
