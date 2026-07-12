#!/usr/bin/env bash
# Stop hook — append assistant's last reply (truncated) to today's session log.
# Reads JSON from stdin: {"session_id":"...", "transcript_path":"...", ...}
set -euo pipefail

# Headless cron runs (claude -p via scripts/cron/run_headless.sh) set this so
# they don't feed the interactive memory layer. Must come before any FS write.
if [ "${KB_CRON:-}" = "1" ]; then
  exit 0
fi

KB_ROOT="${KB_ROOT:-$HOME/claude-kb-os}"
cd "$KB_ROOT"

TODAY=$(date +%Y-%m-%d)
MONTH=$(date +%Y-%m)
LOG_FILE="kb/sessions/$MONTH/$TODAY.md"
TIMESTAMP=$(date +%H:%M)

if [ ! -f "$LOG_FILE" ]; then
  exit 0
fi

PAYLOAD=$(cat || true)

# Extract last assistant text turn from transcript via python parser.
REPLY=$(PAYLOAD="$PAYLOAD" python3 "$KB_ROOT/.claude/hooks/_extract_last_reply.py" 2>/dev/null) || REPLY=""

if [ -z "$REPLY" ]; then
  printf -- "— %s —\n" "$TIMESTAMP" >> "$LOG_FILE"
  exit 0
fi

{
  echo ""
  echo "#### $TIMESTAMP — reply"
  printf '%s\n' "$REPLY" | head -20 | sed 's/^/> /'
  TOTAL=$(printf '%s\n' "$REPLY" | wc -l | tr -d ' ')
  if [ "$TOTAL" -gt 20 ]; then
    echo "> _… (+$((TOTAL - 20)) more lines)_"
  fi
  echo ""
  echo "— $TIMESTAMP —"
} >> "$LOG_FILE"
