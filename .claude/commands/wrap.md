---
description: Checkpoint the current session — distill what happened into working memory (the qualitative layer the auto-distiller can't infer)
argument-hint: "[optional note about what to emphasize]"
---

Checkpoint this session into working memory. Extra emphasis: **$ARGUMENTS**

The SessionEnd hook auto-distills *deterministically* (files touched, open thread). YOUR job here is the **qualitative layer** it can't infer — what worked, what didn't, what was decided, what's next — using your full in-context knowledge of this session.

## Steps
1. **Identify the project** worked on this session (cwd / files touched). Match to `$KB_ROOT/kb/state/projects/<slug>.md` (create if a genuinely new project).

2. **Update `$KB_ROOT/kb/state/projects/<slug>.md`:**
   - **Where I left off** → 1–2 lines, concrete (what's done, what state the code/work is in).
   - **Next action** → the next concrete step **+ how to resume it** — which command/agent picks it up (`/deep-doc <topic>`, dev-architect, `/research …`) so `/continue` starts working, not re-deciding.
   - **Key decisions** → append any real decision made this session (with the why).
   - **Recent activity** → prepend `- <today> — <what happened>` (keep ≤15 lines).
   - **Big multi-session effort?** Maintain two extra sections (fog-of-war): **Not yet specified** — in-scope questions too fuzzy to act on yet; graduate an item into *Next action* the moment it gets sharp. **Out of scope** — consciously ruled out (gist + why); never resurfaces unless the goal changes.
   - bump `updated:`.

   **Handoff rules for everything you write here:**
   - **Reference, don't duplicate.** Artifacts this session produced (ADR, research doc, commits, MR) → cite their path/URL; never restate their content in the state file.
   - **Redact.** No tokens, keys, or PII in state files.

3. **Update `$KB_ROOT/kb/state/now.md`** → set `focus:` + `**📍 Focus:**` + `**▶ Next action:**` to this project, and move it to the top of *Recently active*.

4. **Update `$KB_ROOT/kb/state/last-session.md`** → rewrite the rolling digest: Date · Project · What happened · Worked · Didn't · Decided · Open thread.

5. **Promote durable knowledge** (only if warranted, don't force it):
   - A real architectural/tooling decision → also write a 5-line ADR to `kb/decisions/` (or suggest `/decide`).
   - A reusable lesson ("X worked / Y was a trap") → `kb/learnings/`.

6. Reply with a 3-line confirmation: project · next action · what (if anything) was promoted to decisions/learnings.

Then it's safe to close the session — `/continue` (or next SessionStart) will pick up exactly here.
