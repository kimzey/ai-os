---
description: Research a topic end-to-end → gather sources → NotebookLM → pull grounded answers → synthesize ONE clean readable doc in kb/research/
argument-hint: <topic or question>
---

The user wants a researched document on: **$ARGUMENTS**

This is the flagship research loop. Run the WHOLE chain; don't stop halfway and ask "want me to feed this to NotebookLM?" Just do it, then hand over a clean doc.

## The loop

**0. Prior coverage.** `grep -ri "<topic>" $KB_ROOT/kb/research/ $KB_ROOT/kb/notebooks/INDEX.md`. If a recent (<60d) doc exists, build on it (deltas only) instead of redoing.

**1. Check NotebookLM auth:**
```bash
python3 $KB_ROOT/scripts/notebook_cli.py check
```
- `auth.ok = true` → NotebookLM path (primary).
- else → **fallback**: skip to step 5 doing web-only synthesis, and tell the user NotebookLM was unavailable (so the doc isn't silently degraded).

**2. Gather sources (web).** Use WebSearch + WebFetch. **Primary sources only** — official docs, source code, RFCs, papers, first-party APIs. Follow every claim back to the source that *owns* it (a blog summarizing docs is a lead, not a source). Pull the substantive content, not just links.

**3. Build a source brief + push to NotebookLM.** Write the gathered raw material (with source URLs) to a source file, then add it:
```bash
mkdir -p $KB_ROOT/kb/research/.sources
# write the consolidated findings to kb/research/.sources/<slug>.md (raw material + URLs), then:
python3 $KB_ROOT/scripts/notebook_cli.py add "$KB_ROOT/kb/research/.sources/<slug>.md" --title "<topic>" --tags "deep-doc,<slug>"
```
Capture `id` (the kb notebook id) and `stub` from the JSON. If `stub:true` → NotebookLM add failed → fallback to web-only synthesis (step 5) and say so.
> ⚠️ NotebookLM needs a moment to index a new source. **Wait ~25s before asking** (`sleep 25`), and if the first ask returns `stub:true`/empty, sleep again and retry once.

**4. Ask NotebookLM the key questions** (2–4 sharp ones derived from the topic), grounded in the uploaded source:
```bash
python3 $KB_ROOT/scripts/notebook_cli.py ask "<question>" --notebook "<id>"
```
Collect the `answer`s (they include citations). These are cached automatically under `kb/notebooks/<id>/summaries/`.
> ⚠️ **Always pass `--notebook "<id>"`** (the id from step 3). Never let `ask` auto-pick — without `--notebook` it fuzzy-matches the question against ALL indexed notebooks and can silently answer from the wrong source.

**5. Synthesize ONE clean doc** → `$KB_ROOT/kb/research/$(date +%Y-%m-%d)-<slug>.md`:
```markdown
---
name: <slug>
date: <today>
type: research
source: deep-doc
tags: [<topic-tags>]
notebook: <id or "web-only">
---
# <Topic>

## TL;DR
<3–5 lines: the answer / recommendation>

## Key findings
<sectioned synthesis of NotebookLM answers + web + KB — distilled, not pasted; every substantive claim traces to a source (URL or NotebookLM citation) — uncited claims get `(unverified)` or cut>

## Comparison / options   (if relevant)
| Option | Strengths | Weaknesses | Fit |
|---|---|---|---|

## Recommendation
<explicit, opinionated, tailored to the owner's stack/context — see kb/profile/tech-stack.md>

## Sources
- [Title](url) — one-line note
- NotebookLM: kb/notebooks/<id>/summaries/...

## Open questions
- ...
```

**6. Reply to the user:** the TL;DR + recommendation inline + the doc path. Note if it was NotebookLM-grounded or web-only fallback.

After: reindex happens on SessionEnd; no manual step needed.
