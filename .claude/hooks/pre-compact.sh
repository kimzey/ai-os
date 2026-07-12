#!/usr/bin/env bash
# PreCompact hook — drop a marker into the session log so we know context was compacted.
set -uo pipefail

KB_ROOT="${KB_ROOT:-$HOME/claude-kb-os}"
cd "$KB_ROOT"

TODAY=$(date +%Y-%m-%d)
MONTH=$(date +%Y-%m)
LOG="kb/sessions/$MONTH/$TODAY.md"
[ -f "$LOG" ] || exit 0

cat >/dev/null 2>&1 || true
printf "\n> ⚡ context compacted @ %s\n" "$(date +%H:%M)" >> "$LOG"
