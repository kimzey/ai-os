#!/usr/bin/env bash
# UserPromptSubmit hook — append each REAL prompt to today's session log.
# Reads JSON from stdin: {"prompt": "...", "session_id": "..."}
# Filter BEFORE any filesystem write so noise turns leave no trace.
set -euo pipefail

# Headless cron runs (claude -p via scripts/cron/run_headless.sh) set this so
# they don't feed the interactive memory layer. Must come before any FS write.
if [ "${KB_CRON:-}" = "1" ]; then
  exit 0
fi

KB_ROOT="${KB_ROOT:-$HOME/claude-kb-os}"

PAYLOAD=$(cat || true)
PROMPT=$(printf '%s' "$PAYLOAD" | python3 -c 'import sys,json
try:
  d=json.loads(sys.stdin.read())
  print(d.get("prompt","").strip())
except Exception:
  pass' 2>/dev/null || true)

[ -z "$PROMPT" ] && exit 0

# Noise that is not the user typing: loop sentinels, subagent reports, skill loads,
# background-task notifications, interrupt markers, review-bot templates.
case "$PROMPT" in
  "<<autonomous-loop>>"*|"<<autonomous-loop-dynamic>>"*) exit 0 ;;
  "<agent-message"*) exit 0 ;;
  "Base directory for this skill:"*) exit 0 ;;
  "<task-notification>"*|"[SYSTEM NOTIFICATION"*) exit 0 ;;
  "[Request interrupted by user"*) exit 0 ;;
  "Review this merge request:"*|"Re-review this merge request"*) exit 0 ;;
esac

cd "$KB_ROOT"
TODAY=$(date +%Y-%m-%d)
MONTH=$(date +%Y-%m)
LOG_DIR="kb/sessions/$MONTH"
LOG_FILE="$LOG_DIR/$TODAY.md"
mkdir -p "$LOG_DIR"

if [ ! -f "$LOG_FILE" ]; then
  {
    echo "# Session log — $TODAY"
    echo ""
  } > "$LOG_FILE"
fi

{
  echo ""
  echo "### $(date +%H:%M) — prompt"
  # Keep first 6 lines so the log doesn't explode
  printf '%s\n' "$PROMPT" | head -6 | sed 's/^/> /'
} >> "$LOG_FILE"
