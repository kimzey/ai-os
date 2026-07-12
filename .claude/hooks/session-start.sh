#!/usr/bin/env bash
# SessionStart hook — PUSH a real resume brief into the model's context.
# Replaces the old "tail -25 of a noisy log". Reads the kb/state/ working-memory
# layer + tasks/goals/decisions/learnings and prints a compact brief to stdout,
# which Claude Code surfaces to the model so a new chat already knows where the user
# left off (the fix for the old pull-based memory).
set -uo pipefail

KB_ROOT="${KB_ROOT:-$HOME/claude-kb-os}"
cd "$KB_ROOT" 2>/dev/null || exit 0

# Drain any stdin payload (we don't need it).
cat >/dev/null 2>&1 || true

python3 "$KB_ROOT/scripts/resume_brief.py" 2>/dev/null || {
  echo "=== claude-kb-os ==="
  echo "(resume brief unavailable — check scripts/resume_brief.py)"
}
