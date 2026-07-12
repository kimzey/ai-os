---
description: Run runtime health check on the AI OS (env vars, deps, auth, integrations)
---

# /doctor — System Health Check

Run `bash "$KB_ROOT/scripts/doctor.sh"` via the Bash tool and report results (works from any dir).

The script checks:
1. **Environment** — `KB_ROOT`, `~/.zshrc` integration
2. **Python toolchain** — python3 version, pipx
3. **NotebookLM bridge** — library, playwright, Chromium, auth state
4. **Claude Code global install** — `~/.claude/CLAUDE.md` symlink, agents, commands, skills
5. **core loop** — distill_session / resume_brief / notebook_cli present, brief renders, `kb/state/` present
6. **KB integrity** — INDEX.md freshness, session log, git state

After running, summarize any FAIL/WARN items with a one-line fix suggestion each. Don't lecture — the user reads fast.

If nothing is wrong, just say "✅ all green" and stop.
