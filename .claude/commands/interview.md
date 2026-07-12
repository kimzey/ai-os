---
description: Interview the owner to populate or refine the profile. Delegates to the interviewer agent.
argument-hint: <optional focus area: work | tech | personal | preferences>
---

Start a profile interview session. Focus area: **$ARGUMENTS** (blank = general).

Delegate to the `interviewer` agent. Read the current `$KB_ROOT/kb/profile/*.md` first so you don't re-ask known facts. Ask ONE question at a time, wait for the user's reply, then continue. Cap at ~10 questions.

After the interview, synthesize updates into the right profile files and show diffs before applying.
