---
name: kb-ingest
description: Auto-ingest documents into the KB. Trigger when the user pastes a URL, file path (especially .pdf/.md/.html/.txt), or quoted text and signals they want it remembered — phrases like "ingest this", "add this to KB", "read this and remember", "เพิ่มเอกสารนี้", "อ่านอันนี้แล้วเก็บไว้", "เก็บลิงก์นี้". Routes by length: short → inbox, medium → research, long → NotebookLM.
---

# Ingest Skill

When the user provides a document/URL/text and wants it stored, run the universal ingest pipeline.

## Signal recognition
Trigger on ANY of:
- URL (http/https) + intent to remember ("save this", "add to KB", "ingest", "อ่านแล้วเก็บ")
- File path ending `.pdf`, `.md`, `.html`, `.txt` + intent
- Pasted block of text + "read this and remember" / "อ่านนี้แล้วเก็บ"

Don't fire on a bare URL in a question ("does X support Y? https://...") — only when intent is to store.

## How to ingest

Always use the pipeline (never write to inbox/research yourself for ingest tasks — the script handles routing):

```bash
python3 "$KB_ROOT/scripts/ingest.py" "<source>" --tags "<auto-tags>" --title "<title>"
```

Where:
- `<source>` is the URL, file path, or quoted text the user provided
- `--tags` is optional — pre-tag from context (e.g., if conversation is about Go, add `golang`)
- `--title` is optional — provide a clearer title than the script's heuristic

## After ingest

Read the JSON receipt and reply in this format:
```
📥 ingested → <route>
  📄 <path>
  🏷  tags: <comma-list>
  📊 <words> words, <pages> pages
```

Then suggest:
- If long: "want me to /research it for a TL;DR?"
- If medium: "want me to add it to NotebookLM too?"
- If short: nothing (it's just an inbox bullet)

## What NOT to do
- Don't ingest content the user is actively editing in the conversation (they can /note it explicitly).
- Don't ingest a URL that's clearly part of a citation, not a study target.
- Don't fall back to inbox if the script fails — surface the error so the user can fix it.

## Bilingual triggers
- EN: "ingest", "save this PDF", "read this and remember", "add to KB", "feed this in"
- TH: "เพิ่มเอกสาร", "อ่านแล้วเก็บ", "ใส่ใน KB", "feed อันนี้เข้าระบบ"
