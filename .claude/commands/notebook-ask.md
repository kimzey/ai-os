---
description: Ask a NotebookLM-backed question. Checks KB summary cache first, then NotebookLM, then caches the answer.
argument-hint: <question>
---

Answer this using NotebookLM: **$ARGUMENTS**

Steps:
1. Search `$KB_ROOT/kb/notebooks/*/summaries/` for a cached Q&A matching the question. If a recent (<30 day) match exists, lead with it and tag `[cached]`.
2. Otherwise: `uv run "$KB_ROOT/scripts/notebook_cli.py" ask "$ARGUMENTS"` — let the script pick the most relevant notebook by tags / title, or pick one yourself by reading `$KB_ROOT/kb/notebooks/INDEX.md` and pass `--notebook <id>`.
3. The script ALREADY caches the answer under `kb/notebooks/<id>/summaries/` — don't write a second copy. Read `cached_at` from the JSON receipt.
4. Return the answer inline + the cache path from the receipt.

If no notebook is relevant, fall back to `/research $ARGUMENTS` and offer to feed sources into NotebookLM after.
