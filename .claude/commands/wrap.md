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
   - **Next action** → the next concrete step (so `/continue` resumes cleanly).
   - **Key decisions** → append any real decision made this session (with the why).
   - **Recent activity** → prepend `- <today> — <what happened>` (keep ≤15 lines).
   - bump `updated:`.

3. **Update `$KB_ROOT/kb/state/now.md`** → set `focus:` + `**📍 Focus:**` + `**▶ Next action:**` to this project, and move it to the top of *Recently active*.

4. **Update `$KB_ROOT/kb/state/last-session.md`** → rewrite the rolling digest: Date · Project · What happened · Worked · Didn't · Decided · Open thread.

5. **Promote durable knowledge** (only if warranted, don't force it):
   - A real architectural/tooling decision → also write a 5-line ADR to `kb/decisions/` (or suggest `/decide`).
   - A reusable lesson ("X worked / Y was a trap") → `kb/learnings/`.

6. Reply with a 3-line confirmation: project · next action · what (if anything) was promoted to decisions/learnings.

Then it's safe to close the session — `/continue` (or next SessionStart) will pick up exactly here.
