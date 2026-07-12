---
description: Process the inbox — categorize each capture into research / learning / decision / discard
---

Walk through `$KB_ROOT/kb/inbox/` from oldest unprocessed file forward.

For each bullet item:
1. Read the bullet.
2. Suggest a destination:
   - **research** → `$KB_ROOT/kb/research/<slug>.md` (needs investigation)
   - **learning** → `$KB_ROOT/kb/learnings/<slug>.md` (reusable lesson)
   - **decision** → start an ADR via `/decide`
   - **task** → keep in inbox but tag with `#task`
   - **discard** → strike through, don't move
3. Show the user a 1-line summary + suggested destination. Wait for "ok / change / skip".
4. On "ok": move the item (cut from inbox, paste into target file with date attribution).

Skip files older than 30 days by default unless `--all`.

End with: `📥 processed N items, M skipped, K still in inbox`.

Reduces inbox bloat. Run weekly ideally.
