---
description: Run a deep research task — KB → NotebookLM → web, then synthesize into $KB_ROOT/kb/research/
argument-hint: <topic or question>
---

The user asked to research: **$ARGUMENTS**

Delegate to the `researcher` agent. Make sure to:
1. Check `$KB_ROOT/kb/research/` and `$KB_ROOT/kb/notebooks/INDEX.md` first for prior coverage.
2. Use NotebookLM if a related notebook exists.
3. Use WebSearch + WebFetch for fresh info.
4. Save the output to `$KB_ROOT/kb/research/$(date +%Y-%m-%d)-<slug>.md`.
5. Reply with the TL;DR table inline + the path.
