# Ingest — Getting Documents into the KB

> Every way to feed external material into **claude-kb-os** — markdown files, web pages, PDFs, pasted text, images — what happens in each case, and exactly where things land. One pipeline handles all of it: `scripts/ingest.py`.

---

## TL;DR — pick your case

| You have | Do this | Where it lands |
|---|---|---|
| a `.md` / `.txt` file on disk | `/ingest ~/path/notes.md` | routed by length (table below) |
| a web page | `/ingest https://example.com/post` | routed by length |
| a PDF on disk | `/ingest ~/Downloads/paper.pdf` | routed by length; >30 pages → NotebookLM |
| a PDF **URL** | download it first, then ingest the file — or `/notebook-add <url>` | NotebookLM |
| a block of text you copied | `/ingest "the text…"` — or `/clip` for whatever's on the clipboard | inbox (usually) |
| a one-line thought / link to triage later | `/note <text>` | `kb/inbox/<today>.md` |
| a source you already know you'll research deeply | `/notebook-add <src>` (skips length routing) | NotebookLM + `kb/notebooks/` |

No slash needed either: paste the URL or file path and say **"add this to the KB"** / "ingest this" / "read this and remember" — the **kb-ingest** skill fires the same pipeline. From the shell (no Claude session): `python3 "$KB_ROOT/scripts/ingest.py" <source>`.

---

## How routing works

One pipeline, three outcomes. `/ingest <source>` classifies the source (file / URL / raw text → PDF / HTML / markdown / image / text), extracts the text best-effort, counts words, then routes:

| Length | Route | What gets written |
|---|---|---|
| **≤ 800 words** | → inbox | a bullet in `kb/inbox/<today>.md`: timestamp, title, source, auto-tags, 80-word summary. Triage later with `/process-inbox`. |
| **801 – 8 000 words** | → research | `kb/research/imported-<date>-<slug>.md` with frontmatter + summary + **full content** (capped at ~30 KB to keep grep fast) |
| **> 8 000 words, or PDF > 30 pages** | → NotebookLM | source registered via the NotebookLM bridge + a stub in `kb/research/imported-…` linking to the notebook. Query it later with `/notebook-ask`. |

Every route also: auto-generates a title (first `# H1`, else first line), auto-tags from content, writes frontmatter (`date`, `source`, `kind`, `tags`, `status: ingested`), rebuilds `kb/INDEX.md` + `kb/MAPS/` in the background, and prints a JSON receipt (route · path · tags · word/page count).

> **Non-spaced scripts (Thai, CJK):** word counting is whitespace-based, so these texts under-count and may route "shorter" than they really are. For a long Thai/CJK document, go straight to `/notebook-add`.

---

## Case 1 — Markdown / text files (`.md`, `.markdown`, `.txt`, `.log`)

```
/ingest ~/notes/meeting-2026-07-12.md
/ingest ~/notes/design.md --tags architecture,orders-api --title "Orders API redesign notes"
```

- Read directly, no extra dependencies. The first `# heading` becomes the title.
- Routed purely by length — short notes become an inbox bullet, real documents land in `kb/research/` with full content.
- Already-markdown content survives verbatim (frontmatter is added on top).

**When NOT to ingest:** if the file is something you want to *edit and own* (a recipe, a concept note), copy it into the right `kb/` folder yourself (`kb/recipes/`, `kb/concepts/`, …) and `/reindex`. Ingest is for *imported reference material*, not for authoring.

## Case 2 — Web pages (URLs)

```
/ingest https://go.dev/blog/error-syntax
/ingest https://example.com/long-post --tags golang
```

- Fetched with a 10-second timeout; HTML is stripped to plain text with the stdlib parser (scripts/styles removed). Then routed by length like any text.
- **JS-rendered pages** (SPAs, docs behind client-side rendering) may come back nearly empty → the receipt will show a tiny word count. Fix: copy the readable text and ingest it as quoted text, or use `/notebook-add <url>` (NotebookLM fetches pages with its own browser).
- **Paywalled/login pages** fetch the wall, not the article — same fix.
- A URL pointing at a **PDF** is fetched as raw bytes and turns to mojibake — download first (`curl -LO <url>`), then ingest the local file.

## Case 3 — PDFs

```
/ingest ~/Downloads/rag-survey.pdf --tags rag,reranking
```

- Text extraction needs **pypdf** (optional dep): `python3 -m pip install pypdf`. Without it the pipeline still works but stores a stub noting extraction failed — install pypdf and re-run for real text.
- **> 30 pages** → always the long route: pushed to NotebookLM (if authenticated — see `/nb-login`) + a stub in `kb/research/`. Ask questions against it with `/notebook-ask`.
- **Scanned/image PDFs** have no text layer — extraction yields nothing. Route them to NotebookLM (`/notebook-add`), which handles them natively; there is no built-in OCR.

## Case 4 — Pasted text

```
/ingest "Postgres LISTEN/NOTIFY drops messages when the queue exceeds 8GB — use a job table instead."
```

- Anything that isn't a URL or an existing file path is treated as raw text and routed by length. Short snippets → inbox; a pasted article → `kb/research/`.
- Clipboard shortcut: `/clip` grabs whatever you just copied (stack trace, snippet, quote) straight into the inbox.

## Case 5 — Images (`.png`, `.jpg`, `.gif`, `.webp`)

- No text extraction / OCR. Ingest records a stub (path + note) in the inbox so the artifact isn't lost. If the image contains text you need, screenshot-to-text it yourself or add it to NotebookLM (`/notebook-add`) which accepts images.

---

## Options

| Flag | Effect | Example |
|---|---|---|
| `--title "…"` | override the auto-title (first H1 / first line) | `--title "RAG survey (arXiv 2401.x)"` |
| `--tags a,b` | extra tags on top of auto-detected ones | `--tags rag,reranking` |

Auto-tags come from a small keyword vocabulary (Go, RAG, DDD, K8s, frontend, security, …) — override or extend with `--tags`; edit the vocab in `scripts/ingest.py` (`auto_tags`) to match your domains.

---

## After ingest — the material becomes usable

- **Short → inbox:** `/process-inbox` later promotes keepers to research / learnings / decisions and discards noise. Inbox is local-only (never git-synced) by design — raw paste may contain secrets.
- **Medium → research:** immediately greppable via `/recall` and `/find`; shows up in `kb/INDEX.md` and topic MAPS. Want a distilled take? `/research <topic>` builds on it.
- **Long → NotebookLM:** query with `/notebook-ask <question>` (answers are cached in `kb/notebooks/`), or fold it into a full write-up with `/deep-doc <topic>`.

Rule of thumb: **`/ingest` stores a thing you have; `/deep-doc` produces a doc you don't.**

---

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| PDF ingested but content says `[PDF extraction failed…]` | pypdf not installed → `python3 -m pip install pypdf`, re-run `/ingest`. |
| URL ingested with ~0 words | JS-rendered or paywalled page → paste the text, or `/notebook-add <url>`. |
| Receipt shows `notebooklm: {"error": …}` on the long route | NotebookLM not authenticated. The research stub is still written; run `/nb-login`, then `/notebook-add <source>` to register it. |
| Long Thai/CJK doc landed in inbox | Whitespace word-count undercounts — use `/notebook-add` directly. |
| New file not in `kb/INDEX.md` yet | Index rebuild runs in the background — give it a second, or `/reindex`. |

Related docs: [WORKFLOWS.md](WORKFLOWS.md) (day-to-day flows) · [SYSTEM.md](SYSTEM.md) (architecture) · [INSTALL.md](INSTALL.md) (setup, NotebookLM auth).
