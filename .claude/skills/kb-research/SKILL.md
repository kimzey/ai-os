---
name: kb-research
description: Research workflow. Trigger when the user asks to research, compare, evaluate, "หาข้อมูล", "เทียบ", "research X vs Y", "what's the state of", "best library for", "ตัวไหนดี". Searches KB cache first, then NotebookLM, then web — writes structured output to kb/research/.
---

# Research Skill

Every research task should compound — past research must be cheaper to recall than redo.

## Order of operations (DO NOT SKIP)
0. Resolve `KB="${KB_ROOT:-$HOME/claude-kb-os}"`.
1. **KB first.** `bash "$KB/scripts/kb_fts.sh" "<topic>" --in research` (+ variants; also try `--in learnings`, `--in notebooks`). If a recent (≤60 day) hit exists, lead with it and only add deltas.
2. **NotebookLM second.** Read `$KB/kb/notebooks/INDEX.md`. If a relevant notebook is indexed, query it via `python3 "$KB/scripts/notebook_cli.py" ask "<question>" --notebook <id>` (ALWAYS pass `--notebook`; the script caches the Q&A itself).
3. **Web third.** WebSearch / WebFetch. Prefer primary sources (official docs, GitHub repos, RFCs) over blog spam.
4. **Synthesize, don't paste.** No raw quote dumps.

## Output (write to `$KB/kb/research/YYYY-MM-DD-<slug>.md`)
Use the template at `$KB/kb/recipes/research-comparison.md` for any "A vs B" question.

For open-ended questions:
```markdown
---
date: YYYY-MM-DD
status: draft
tags: [research, <domain>]
---

# <topic>

## TL;DR
<3 lines max>

## Findings
<sectioned writeup>

## Sources
- [Title](url) — note
- $KB/kb/notebooks/<id>/... — cached

## Open questions
- ...
```

## Reply inline
- TL;DR (3 lines)
- Comparison table (if applicable)
- Path to the full file
- Suggest: "want me to feed source X into NotebookLM?" if a source is dense/long

## Output bias
- Always include a **Fit** column judged against the owner's stack — read `kb/profile/tech-stack.md`, don't guess.
- Flag opinion vs fact.
- Mark uncertainty `[?]` or `[unconfirmed]`.

## Bilingual triggers
- EN: "research", "compare", "best", "evaluate", "what's the state of", "should I use"
- TH: "หาข้อมูล", "เทียบ", "เปรียบเทียบ", "ตัวไหนดี", "ลองดูเรื่อง"
