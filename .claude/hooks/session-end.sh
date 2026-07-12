#!/usr/bin/env bash
# SessionEnd hook — distill the session into working memory, then rebuild index.
# The old footer ("### session ended") double-fired and polluted logs; it's gone.
# distill_session.py is idempotent per session_id, so multiple SessionEnd fires
# (other/resume/clear) produce exactly one digest.
set -uo pipefail

# Headless cron runs (claude -p via scripts/cron/run_headless.sh) set this so
# they don't feed the interactive memory layer. Must come before any FS write.
if [ "${KB_CRON:-}" = "1" ]; then
  exit 0
fi

KB_ROOT="${KB_ROOT:-$HOME/claude-kb-os}"
cd "$KB_ROOT" 2>/dev/null || exit 0

PAYLOAD=$(cat || true)

# Deterministic distill into kb/state/ (now.md, last-session.md, project file,
# session digest). Fast + idempotent. Never breaks the hook.
PAYLOAD="$PAYLOAD" python3 "$KB_ROOT/scripts/distill_session.py" >/dev/null 2>&1 || true

# Rebuild KB index (foreground — the auto-commit below must see the result),
# then commit the machine-maintained state so the tree stays clean.
# (state/MAPS/INDEX are tracked deliberately — git IS the sync layer.)
python3 "$KB_ROOT/scripts/build_index.py" >/dev/null 2>&1 || true
bash "$KB_ROOT/scripts/auto_commit_state.sh" >/dev/null 2>&1 || true
