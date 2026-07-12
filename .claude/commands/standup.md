---
description: Generate a team-ready standup from recent work — Yesterday / Today / Blockers
---

# /standup — Auto-Generated Standup

Drafts a 3-bullet standup from the owner's recent working memory + session logs, in the owner's standup language (their chat language from `CLAUDE.md` / `kb/profile/preferences.md`, unless they ask otherwise).

## Run sequence

1. **Read inputs** (silent — all paths under `$KB_ROOT`, works from any dir):
   - `$KB_ROOT/kb/state/last-session.md` (what happened last + open thread)
   - `$KB_ROOT/kb/state/now.md` (current focus + next action)
   - the most recent `$KB_ROOT/kb/sessions/<YYYY-MM>/*.md` (yesterday/last weekday) — look for the `## 🧩 Session digest` block
   - `bash "$KB_ROOT/scripts/tasks.sh" list open` (open tasks) + open items in `$KB_ROOT/kb/goals/active.md`

2. **Identify:**
   - **Yesterday** — what was completed (from last-session digest + session log "Files touched" / "Resume from")
   - **Today** — the `▶ Next action` from `now.md`, else top open task
   - **Blockers** — anything flagged as stuck/open in last-session or tasks

3. **Draft this exact format** (terse):
```
📋 Standup — <today YYYY-MM-DD>

Yesterday:
- <bullet 1>
- <bullet 2>

Today:
- <next action from now.md, or top open task>
- <next priority>

Blockers:
- <blocker, or "none">
```

4. **Show to the user** — don't auto-paste anywhere. They copy it to their team chat themselves. Offer `pbcopy` if they want.

## Edge cases
- Weekend / no recent session → use the last weekday's session digest.
- If `now.md` next-action is empty → use top open task from `/task list`.
- If everything's empty → say "not enough data — give me a one-liner on what you did yesterday" and stop.

## Style
Bullet-style. Casual but professional. No emoji except the header 📋. No "Hi team".
