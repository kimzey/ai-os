#!/usr/bin/env bash
# Run standing research watches from kb/state/watches.md.
# Line format: "- [ ] slug — query" (em-dash separator). Checked boxes are paused.
# WATCH_DRY_RUN=1 prints planned runs without invoking claude.
set -uo pipefail

KB="${KB_ROOT:-$HOME/claude-kb-os}"
WATCHES="$KB/kb/state/watches.md"
RUNNER="$KB/scripts/cron/run_headless.sh"
TEMPLATE="$KB/scripts/cron/prompts/watch_topic.md"
TODAY=$(date +%Y-%m-%d)

[ -f "$WATCHES" ] && [ -f "$TEMPLATE" ] || exit 0

grep -E '^- \[ \] ' "$WATCHES" | sed 's/^- \[ \] //' | while IFS= read -r line; do
  slug="${line%% — *}"
  query="${line#* — }"
  # need both parts; slug == whole line means the ' — ' separator was missing
  [ -n "$slug" ] && [ -n "$query" ] || continue
  [ "$slug" = "$line" ] && continue
  [ "$slug" = "example" ] && continue
  case "$slug" in */*|*..*) continue ;; esac
  if [ "${WATCH_DRY_RUN:-}" = "1" ]; then
    echo "would run watch: $slug — $query"
    continue
  fi
  PROMPT_FILE=$(mktemp)
  python3 - "$TEMPLATE" "$slug" "$query" "$TODAY" > "$PROMPT_FILE" <<'EOF'
import sys
tpl, slug, query, date = sys.argv[1:5]
text = open(tpl, encoding="utf-8").read()
print(text.replace("{{SLUG}}", slug).replace("{{QUERY}}", query).replace("{{DATE}}", date))
EOF
  bash "$RUNNER" "$PROMPT_FILE" "watch-$slug" "Read,Grep,Glob,Write(kb/inbox/**),WebSearch,WebFetch"
  rm -f "$PROMPT_FILE"
done || true   # grep matching nothing must not fail the cron under pipefail
