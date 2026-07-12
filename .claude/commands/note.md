---
description: Quick capture — append a one-liner to today's inbox
argument-hint: <thought, link, or idea>
---

Capture this to inbox: **$ARGUMENTS**

Run:
```bash
TODAY=$(date +%Y-%m-%d)
FILE="$KB_ROOT/kb/inbox/${TODAY}.md"
if [ ! -f "$FILE" ]; then
  echo "# Inbox — ${TODAY}" > "$FILE"
fi
printf -- "- [%s] %s\n" "$(date +%H:%M)" "$ARGUMENTS" >> "$FILE"
```

Then reply with one line confirming: `📥 saved to $KB_ROOT/kb/inbox/<date>.md`. (no other output)
