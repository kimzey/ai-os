#!/usr/bin/env bash
# Create today's session log file if missing and print its path.
set -euo pipefail
KB_ROOT="${KB_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$KB_ROOT"
TODAY=$(date +%Y-%m-%d)
MONTH=$(date +%Y-%m)
DIR="kb/sessions/$MONTH"
FILE="$DIR/$TODAY.md"
mkdir -p "$DIR"
if [ ! -f "$FILE" ]; then
  {
    echo "# Session log — $TODAY"
    echo ""
  } > "$FILE"
fi
echo "$FILE"
