---
description: Update the owner's profile based on something they just told you
argument-hint: <new fact about the owner or their preferences>
---

The user just shared: **$ARGUMENTS**

Decide which `$KB_ROOT/kb/profile/*.md` file this belongs in:
- identity.md — name, age, location, languages, fixed personal facts
- work.md — company, role, team, projects, ownership
- tech-stack.md — languages, frameworks, infra, tooling
- preferences.md — communication style, dos/don'ts, work habits
- interests.md — hobbies, gaming, hardware

Edit the right file with a minimal, additive change. If it contradicts existing content, **ask the user** before overwriting (don't silently overwrite identity facts).

Confirm in one line: `👤 updated $KB_ROOT/kb/profile/<file>.md — <what changed>`.
