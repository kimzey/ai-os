#!/usr/bin/env python3
"""Nightly KB lint (launchd: com.kbos.kb-nightly-lint, 23:45).

Wraps scripts/kb_health.py --json and renders a ROLLING report to
kb/inbox/health-report.md (local-only dir). Clean KB → report removed.
Deterministic, no LLM. Never raises (cron discipline)."""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("KB_ROOT", Path.home() / "claude-kb-os"))
REPORT = ROOT / "kb" / "inbox" / "health-report.md"
MAX_PER_KIND = 15


def run_health() -> dict:
    try:
        out = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "kb_health.py"), "--json", "--orphans"],
            capture_output=True, text=True, timeout=120)
        return json.loads(out.stdout)
    except Exception:
        return {}


def render(data: dict, today: str) -> str:
    by = {"error": [], "warn": [], "info": []}
    for f in data.get("findings", []):
        by.setdefault(f.get("kind", "info"), []).append(f)
    lines = [
        "---",
        "title: KB health report",
        f"date: {today}",
        "type: report",
        "tags: [ai-os, health, auto]",
        "---",
        f"# 🩺 KB health — {today}",
        "",
        f"**Scanned:** {data.get('files_scanned', '?')} files · "
        f"**Errors:** {len(by['error'])} · **Warnings:** {len(by['warn'])} · "
        f"**Info:** {len(by['info'])}",
        "",
        "> Rolling report, rewritten nightly by `scripts/cron/nightly_lint.py`.",
        "> Fix errors, then delete or leave — it self-updates. Full run: `scripts/kb_health.py`.",
    ]
    for kind, icon in (("error", "❌"), ("warn", "⚠️"), ("info", "ℹ️")):
        items = by[kind]
        if not items:
            continue
        lines += ["", f"## {icon} {kind} ({len(items)})"]
        for f in items[:MAX_PER_KIND]:
            loc = str(f.get("path", "?")) + (f":{f['line']}" if f.get("line") else "")
            lines.append(f"- `{loc}` — {f.get('category', '')}: {f.get('detail', '')}")
        if len(items) > MAX_PER_KIND:
            lines.append(f"- … +{len(items) - MAX_PER_KIND} more (run `scripts/kb_health.py`)")
    return "\n".join(lines) + "\n"


def main() -> None:
    data = run_health()
    if not data:
        return  # health script unavailable — leave whatever report exists
    if not data.get("findings"):
        try:
            REPORT.unlink()
        except FileNotFoundError:
            pass
        except Exception:
            pass
        return
    today = dt.date.today().isoformat()
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(render(data, today), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
