#!/usr/bin/env bash
# PreToolUse hook on Write/Edit — block silent edits to kb/profile/*.md.
# Claude Code passes JSON on stdin: {"tool_name":"Edit","tool_input":{"file_path":"..."}}
# Exit 2 + stderr message = blocked, message shown to Claude.
set -uo pipefail

PAYLOAD=$(cat || true)

# Parse the file_path being targeted
FILE=$(printf '%s' "$PAYLOAD" | python3 -c 'import sys,json
try:
  d=json.loads(sys.stdin.read())
  ti=d.get("tool_input",{})
  print(ti.get("file_path") or ti.get("path") or "")
except Exception:
  pass' 2>/dev/null || true)

case "$FILE" in
  *kb/profile/*.md)
    # Only block if the file already exists (allow first-time creation)
    if [ -f "$FILE" ]; then
      echo "🛡  kb/profile/ is slow-changing. Confirm with the user before editing $FILE — or use /profile-update which asks first." >&2
      exit 2
    fi
    ;;
esac

exit 0
