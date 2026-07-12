---
description: Extract a reusable lesson from the current session and save to $KB_ROOT/kb/learnings/
argument-hint: <one-liner describing the lesson>
---

The user wants to record a lesson: **$ARGUMENTS**

1. Generate a kebab-case slug from the lesson.
2. Write or append to `$KB_ROOT/kb/learnings/<slug>.md` with:
   ```markdown
   # <Lesson title>
   **First captured:** YYYY-MM-DD

   ## Context
   <what was happening when this surfaced>

   ## The lesson
   <2-3 lines, actionable>

   ## When to apply
   <triggers that should remind future-you to use this>

   ## Counter-example
   <if applicable — when NOT to apply>
   ```
3. Add to the bottom of CLAUDE.md if the lesson is foundational (ask first).
4. Confirm one line.
