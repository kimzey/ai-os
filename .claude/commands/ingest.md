---
description: Ingest a document/URL/text into the KB — auto-triages to inbox/research/notebook by length
argument-hint: <path-or-url-or-quoted-text> [--tags t1,t2] [--title "..."]
---

Run the ingest pipeline on: **$ARGUMENTS**

```bash
python3 "$KB_ROOT/scripts/ingest.py" $ARGUMENTS
```

The script:
1. Classifies source (file/URL/text) and type (PDF/HTML/MD/image/text)
2. Extracts text (best-effort, with pypdf if available for PDFs)
3. Routes by length:
   - **<800 words** → `kb/inbox/<today>.md` as a bullet
   - **<8000 words** → `kb/research/imported-<date>-<slug>.md` with full content
   - **>8000 words / PDF >30 pages** → NotebookLM + `kb/research/` stub
4. Auto-generates frontmatter (date, tags, source kind)
5. Auto-rebuilds `kb/INDEX.md` + `kb/MAPS/*.md` in the background

After running, show the user:
- Route taken (short → inbox / medium → research / long → notebook)
- Path to the new file
- Top 3 auto-tags so they can override if needed
- 1-line suggestion: "Run /reindex to refresh map" (or trust the background job)

If the source was a long PDF or article, offer to run `/research` on it next to extract a TL;DR.
