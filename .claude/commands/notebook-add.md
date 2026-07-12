---
description: Add a source (PDF / URL / idea text / image) to NotebookLM and index it in the KB
argument-hint: <path-or-url-or-quoted-text>
---

Add this to NotebookLM and create a KB entry: **$ARGUMENTS**

Steps:
1. Determine source type:
   - Starts with `http(s)://` → URL
   - Ends in `.pdf` / `.txt` / `.md` and exists locally → file
   - Otherwise → treat as raw text/idea
2. Call the wrapper:
   ```bash
   uv run "$KB_ROOT/scripts/notebook_cli.py" add "$ARGUMENTS"
   ```
   (Falls back to `python3 "$KB_ROOT/scripts/notebook_cli.py" add ...` if uv missing.)
3. The script ALREADY writes `kb/notebooks/<id>/meta.md` and appends to `kb/notebooks/INDEX.md` itself — don't re-create them. Read the JSON receipt it prints (`id`, `meta_path`) and verify.
4. Reply with: `📚 added → $KB_ROOT/kb/notebooks/<id>/` — `<id>` is the KB entry id from the receipt; quote the separate NotebookLM notebook id only if the receipt has one (stub entries don't).

If NotebookLM auth isn't configured, the script writes a stub entry locally. Tell the user and link the stub file so they can sync later.
