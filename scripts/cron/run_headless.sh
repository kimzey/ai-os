#!/usr/bin/env bash
# Run a claude -p prompt file headless inside the KB.
# Usage: run_headless.sh <prompt-file> <logname> [allowed-tools]
# Default tools are read-only + Write (cron write policy: new files in kb/inbox/ only —
# enforced by the prompt text; the allowlist keeps Bash & friends off the table entirely).
set -uo pipefail

KB="${KB_ROOT:-$HOME/claude-kb-os}"
PROMPT_FILE="${1:?usage: run_headless.sh <prompt-file> <logname> [tools]}"
LOG="$KB/kb/sessions/.cron-${2:-job}.log"
TOOLS="${3:-Read,Grep,Glob,Write(kb/inbox/**)}"

cd "$KB" 2>/dev/null || exit 0
mkdir -p "$(dirname "$LOG")"

if ! command -v claude >/dev/null 2>&1; then
  echo "$(date '+%F %T') SKIP: claude CLI not on PATH" >> "$LOG"
  exit 0
fi

# Headless cron runs must not feed the interactive memory layer: the same
# global hooks (log-prompt/log-stop/session-end) fire under claude -p, so
# tell them to skip via KB_CRON (see scripts/launchd/README.md).
export KB_CRON=1

{
  echo "=== $(date '+%F %T') run: $PROMPT_FILE (tools: $TOOLS) ==="
  claude -p --output-format text --allowedTools "$TOOLS" --model claude-sonnet-5 \
    "$(cat "$PROMPT_FILE")"
  STATUS=$?
  echo "=== $(date '+%F %T') done (exit $STATUS) ==="
} >> "$LOG" 2>&1 || true
