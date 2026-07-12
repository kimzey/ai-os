---
description: Process the inbox — categorize each capture into research / learning / decision / discard
---

Walk through `$KB_ROOT/kb/inbox/` from oldest unprocessed file forward.

For each bullet item:
1. Read the bullet. Check `$KB_ROOT/kb/archive/out-of-scope.md` first — if this idea was already rejected, flag it ("already rejected <date> because <why>") and suggest discard.
2. Suggest a destination:
   - **research** → `$KB_ROOT/kb/research/<slug>.md` (needs investigation)
   - **learning** → `$KB_ROOT/kb/learnings/<slug>.md` (reusable lesson)
   - **decision** → start an ADR via `/decide`
   - **task** → keep in inbox but tag with `#task`
   - **discard** → strike through, don't move. If it's an idea the user *consciously rejected* (not just noise), also append one line to `$KB_ROOT/kb/archive/out-of-scope.md`: `- <date> — <gist> — rejected because <why>` — so it's never re-litigated.
3. Show the user a 1-line summary + suggested destination. Wait for "ok / change / skip".
4. On "ok": move the item (cut from inbox, paste into target file with date attribution).

Skip files older than 30 days by default unless `--all`.

End with: `📥 processed N items, M skipped, K still in inbox`.

Reduces inbox bloat. Run weekly ideally.
