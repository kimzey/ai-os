---
description: Interview the owner to populate or refine the profile. Delegates to the interviewer agent.
argument-hint: <optional focus area: work | tech | personal | preferences>
---

Start a profile interview session. Focus area: **$ARGUMENTS** (blank = general).

Delegate to the `interviewer` agent. Grilling protocol applies:

- Read `$KB_ROOT/kb/profile/*.md` + `kb/state/now.md` + recent sessions first — **facts get looked up, only decisions get asked**. A known fact becomes a one-word confirmation, not a question.
- ONE question at a time, **each with a recommended answer** so the user can reply in one word.
- Dependency order — the previous answer shapes the next question.
- Cap at ~10 questions.

After the interview: synthesize a recap, confirm shared understanding, then update profile files showing diffs before applying.
