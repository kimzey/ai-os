---
description: Resume a project — load its working memory + repo state and pick up where you left off
argument-hint: "[project name or path] (blank = current focus)"
---

The user wants to **continue work**: **$ARGUMENTS**

This is the core continuity feature — get the user back into flow with zero re-explaining.

## Steps
1. **Resolve the project:**
   - If `$ARGUMENTS` is empty → read `focus:` from `$KB_ROOT/kb/state/now.md`.
   - Else fuzzy-match `$ARGUMENTS` against slugs in `$KB_ROOT/kb/state/projects/*.md`.
   - If it's a path or a new project with no state file → offer to create one (copy the shape of an existing `projects/*.md`), then proceed.
   - If ambiguous/not found → list known projects (`ls "$KB_ROOT/kb/state/projects/"`) and ask which.

2. **Load working memory** — read `$KB_ROOT/kb/state/projects/<slug>.md` fully: Goal, **Where I left off**, **Next action**, **Key decisions**, **Recent activity** — plus **Not yet specified** / **Out of scope** if present (big efforts). Never re-open an item listed in Out of scope; if the user brings one up, remind them it was ruled out and why.

3. **Load live repo state** (if the project has a real `path:` that exists):
   ```bash
   git -C "<path>" status -s && git -C "<path>" log --oneline -5
   ```
   (Use `git -C` — don't `cd`, which can trigger a permission prompt.) So you reflect the ACTUAL current state of the code, not just the KB memory.

4. **Pull related KB context** (cheap): `grep -rl "<slug>" "$KB_ROOT/kb/decisions/" "$KB_ROOT/kb/learnings/" "$KB_ROOT/kb/research/"` and the last session digest mentioning it.

5. **Brief the user** (terse, conclusion-first):
   - `▶ Resuming <project>` — one line on where they left off
   - **Next action** — the concrete next step
   - Any open decisions/blockers
   - Then ask: *proceed with `<next action>`?* — and if yes, start.

Keep it tight. The point is to be working again in 10 seconds, not to recite the whole file.
