---
description: Recall — search the Knowledge Base for anything the user has previously captured
argument-hint: <keyword or phrase>
---

Recall everything in the KB about: **$ARGUMENTS**

Steps:
1. Run `bash "$KB_ROOT/scripts/kb_fts.sh" "$ARGUMENTS"` — case-insensitive with snippets by default; `kb/archive/` excluded; ranked file summary at the bottom.
2. If Thai/English spelling could differ, run 1-2 variant queries too.
3. Group hits by directory (state / sessions / research / inbox / learnings / decisions), newest first — the ranked summary shows which files matter.
4. Show top 3-5 hits as `path:line` + 1-line excerpt, then a 1-line synthesis of what the user apparently knows/thinks.
5. End with: "Open which one?" — let the user pick.

If nothing matches, say so in one line, suggest variant spellings, and offer `/research`.
