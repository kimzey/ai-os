---
name: kb-recall
description: Recall from the user's Knowledge Base. Trigger when the user asks "what did I say about X", "เคยคุยเรื่อง", "เราเคย", "เคยตัดสินใจ", "I noted something about", "find that note", "เคยจดไว้", or any past-tense recall question that suggests prior captured info.
---

# Recall Skill

When the user asks about something they might have captured before, search the KB before answering from general knowledge.

## Procedure
1. Resolve `KB="${KB_ROOT:-$HOME/claude-kb-os}"`.
2. Extract the topic keyword(s) from the question.
3. Run `bash "$KB/scripts/kb_fts.sh" "<keyword>"` (case-insensitive + snippets + ranked summary; archive excluded). Use 2-3 variants if Thai/English spelling could differ.
4. Order results by recency. Group by category (sessions / research / inbox / learnings / decisions / notebooks).
5. Show top 3-5 hits with `path:line` + 1-line excerpt.
6. End with a 1-line synthesis: what does the owner apparently know/think about this topic?

## Output format
```
🔍 Recall: "<topic>"
  • $KB/kb/learnings/<slug>.md:12 — "<excerpt>"
  • $KB/kb/sessions/2026-05/2026-05-18.md:34 — "<excerpt>"
  • $KB/kb/research/2026-04-22-<slug>.md:5 — "<excerpt>"

In short: <1-line synthesis>.
```

If 0 hits:
```
🔍 No prior captures on "<topic>". Want me to /research it or start a fresh note?
```

## Don't
- Don't dump full file contents. Excerpt only.
- Don't fall back to general knowledge before searching the KB.
- Don't auto-load profile files for recall — those are slow-changing identity, not topical history.

## Bilingual triggers
- EN: "what did I", "have I noted", "find that thing about", "I once mentioned"
- TH: "เคย", "เคยจด", "เคยคุย", "เราเคย", "พึ่งคุยเรื่อง", "เคยตัดสินใจ"
