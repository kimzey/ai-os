---
description: Git commit + push the KB. Use to checkpoint progress or sync across machines.
argument-hint: <optional commit message>
---

Sync the KB to git.

1. Check if `.git` exists. If not, ask the user: "Initialize git repo here?" (yes → `git init && git branch -M main`).
2. `git status --short` to see changes.
3. If no changes: echo `✓ nothing to sync` and stop.
4. Otherwise:
   - `git add -A`
   - Commit message: use `$ARGUMENTS` if provided; else generate from changed files (`docs: weekly review + 3 inbox items` style).
   - `git commit -m "<message>"`
5. If a remote `origin` exists: `git push origin main`. Otherwise tell the user: "no remote set — add one with `git remote add origin <url>` then re-run /sync".

Output: 1-line summary (`✓ synced 5 files: <message>`).

NEVER force-push. NEVER amend. NEVER skip hooks.
