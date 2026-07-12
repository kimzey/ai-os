#!/usr/bin/env bash
# clip — capture current clipboard contents into the KB.
# Routes by length: short text → inbox/, long text → research/ via ingest.py.
# URLs get fetched and ingested as research.
set -uo pipefail

KB="${KB_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"

# Read clipboard
if command -v pbpaste >/dev/null 2>&1; then
  content=$(pbpaste)
elif command -v xclip >/dev/null 2>&1; then
  content=$(xclip -selection clipboard -o)
elif command -v wl-paste >/dev/null 2>&1; then
  content=$(wl-paste)
else
  echo "✗ no clipboard reader found (need pbpaste / xclip / wl-paste)" >&2
  exit 2
fi

if [ -z "${content// /}" ]; then
  echo "✗ clipboard is empty" >&2
  exit 1
fi

# Parse args
mode="auto"            # auto | inbox | research | url
tags=""
title=""
while [ $# -gt 0 ]; do
  case "$1" in
    --inbox)    mode="inbox"; shift ;;
    --research) mode="research"; shift ;;
    --url)      mode="url"; shift ;;
    --tags)     tags="$2"; shift 2 ;;
    --title)    title="$2"; shift 2 ;;
    -h|--help)
      echo "usage: clip.sh [--inbox|--research|--url] [--tags a,b] [--title T]"
      exit 0
      ;;
    *) shift ;;
  esac
done

# Word count for auto-routing
wc_w=$(echo "$content" | wc -w | tr -d ' ')

# Detect URL
first_line=$(echo "$content" | head -n1 | tr -d '[:space:]')
is_url=0
case "$first_line" in
  http://*|https://*) is_url=1 ;;
esac

# Resolve mode if auto
if [ "$mode" = "auto" ]; then
  if [ "$is_url" = "1" ] && [ "$wc_w" -le 5 ]; then
    mode="url"
  elif [ "$wc_w" -le 80 ]; then
    mode="inbox"
  else
    mode="research"
  fi
fi

case "$mode" in
  inbox)
    today=$(date +%Y-%m-%d)
    file="$KB/kb/inbox/$today.md"
    mkdir -p "$(dirname "$file")"
    [ -f "$file" ] || printf "# Inbox — %s\n\n" "$today" > "$file"
    # 1-line summary (first 200 chars of first line)
    summary=$(echo "$content" | head -n1 | cut -c1-200)
    [ -n "$tags" ] && summary="$summary  [tags: $tags]"
    printf -- "- [%s] %s\n" "$(date +%H:%M)" "$summary" >> "$file"
    # If multi-line, append the rest as a code block
    if [ "$(echo "$content" | wc -l | tr -d ' ')" -gt 1 ]; then
      printf "\n%s\n  \`\`\`\n%s\n  \`\`\`\n" "  Pasted content:" "$(echo "$content" | sed 's/^/  /')" >> "$file"
    fi
    echo "📥 inbox  → $file  ($wc_w words)"
    ;;
  research|url)
    # Route through ingest.py
    args=()
    [ -n "$tags" ]  && args+=(--tags "$tags")
    [ -n "$title" ] && args+=(--title "$title")
    # ${args[@]+...}: bash 3.2 + set -u treats expanding an EMPTY array as unbound
    python3 "$KB/scripts/ingest.py" ${args[@]+"${args[@]}"} "$content"
    ;;
esac
