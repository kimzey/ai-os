---
description: Manage persistent tasks across sessions — add, list, done, drop, note
---

# /task — Task Management

Wraps `$KB_ROOT/scripts/tasks.sh` for in-claude usage (works from any dir).

## Parsing $ARGUMENTS

The first word is the subcommand: `add`, `list`, `done`, `drop`, `note`, `stats`.

### `add <text>`
Add a new task. Look for hints in the text:
- "asap", "ด่วน", "urgent" → `--priority high`
- "next week", "later" → `--priority low`
- Date in text ("by Friday", "พรุ่งนี้", "next Monday") → resolve to YYYY-MM-DD and pass as `--due`
- Tag-like words (#rag, #backend) → `--tags rag,backend`

Then run: `bash "$KB_ROOT/scripts/tasks.sh" add "<cleaned text>" [flags]`

### `list [open|today|done|all]`
Default `open`. Run `bash "$KB_ROOT/scripts/tasks.sh" list <filter>` and reformat output as a numbered list.

### `done <pattern>`
Run `bash "$KB_ROOT/scripts/tasks.sh" done <pattern>`. Confirm "✓ closed: <text>".

### `drop <pattern>`
Run `bash "$KB_ROOT/scripts/tasks.sh" drop <pattern>`. Confirm "🗑 dropped: <text>".

### `note <pattern> <text>`
Append a sub-note under a task. Useful for progress comments.

### `stats`
Show counts: open / overdue / high-priority / completed.

## Smart behaviors

1. **Without arguments** → default to `list open` + show stats footer.
2. **If the user says "I did X"** → parse as `done X` (fuzzy match against open tasks).
3. **If the user says natural language without subcommand** → assume `add` with that text.

## Output

Terse. Numbered list. Show priority as emoji: 🔴 high · 🟡 med · 🟢 low.

Don't dump the raw markdown — reformat for readability.
