# claude-kb-os

A file-based personal AI OS / second brain that runs entirely inside [Claude Code](https://claude.com/claude-code). It knows who you are, remembers your work across sessions, resumes any project with zero re-explaining, answers from your own accumulated knowledge, and turns research into clean documents. Everything is markdown on disk — **no server, no database, no web app**. Sync it across machines with a private git repo and you're done.

**The one-line promise:** open Claude Code in any directory and it already knows who you are, what you were doing, and where you left off — then it remembers this session too, automatically.

---

## How it works

### The 4 layers

| Layer | What it is | Lives in |
|---|---|---|
| **1 · Persona** | Always-loaded identity + standing orders — who you are, your stack, your tone. | `CLAUDE.md` + `kb/profile/` (edit-guarded by a hook) |
| **2 · Working memory** | Current focus + per-project state, **pushed** into context at SessionStart — not waiting to be grepped. | `kb/state/now.md` · `kb/state/projects/<slug>.md` · `kb/state/last-session.md` |
| **3 · Episodic → semantic** | SessionEnd auto-distills every session deterministically (no LLM): detects the touched project, updates working memory, flags likely decisions. Durable output → ADRs and lessons. | `kb/state/` · `kb/decisions/` · `kb/learnings/` |
| **4 · Research engine** | One command: gather sources → NotebookLM → grounded answers → one synthesized doc. | `/deep-doc <topic>` → `kb/research/` |

The split that matters: **layer 2 is push, not pull.** A SessionStart hook shoves a resume brief into context unconditionally, so memory works even with zero discipline from you.

### The memory loop

```
SessionStart   → resume brief pushed into context (focus · projects · tasks · last session)
you work       → code, research, capture — prompts/replies logged to kb/sessions/
SessionEnd     → deterministic auto-distill updates kb/state/ + rebuilds kb/INDEX.md
/wrap (opt.)   → adds the qualitative layer: what worked, what didn't, what was decided
next session   → /continue <project> loads its working memory + live git state and resumes
```

Self-closing: you don't have to do anything for it to remember. `/wrap` and `/continue` are manual handles on top of an automatic substrate.

---

## Quickstart

```bash
git clone https://github.com/YOURNAME/claude-kb-os.git ~/claude-kb-os
cd ~/claude-kb-os
bash scripts/install-global.sh   # registers hooks, commands, agents, skills globally
claude                           # open Claude Code in this directory
/init-os                         # one-time interview — fills in your name, role, stack, language
```

Done. From now on, every Claude Code session — in any directory — starts with your resume brief.

Custom install path? Set `KB_ROOT` (default `$HOME/claude-kb-os`) in your shell profile:

```bash
export KB_ROOT="$HOME/somewhere/else/claude-kb-os"
```

## เริ่มเร็ว (ไทย)

- `git clone https://github.com/YOURNAME/claude-kb-os.git ~/claude-kb-os`
- `cd ~/claude-kb-os && bash scripts/install-global.sh` — ติดตั้ง hooks/commands/agents ระดับ global
- เปิด Claude Code ในโฟลเดอร์นี้ แล้วสั่ง `/init-os` — ตอบคำถามสั้น ๆ ครั้งเดียว (ชื่อ, งาน, stack, ภาษา)
- จบ — ทุก session ต่อจากนี้จะจำได้เองว่าค้างงานอะไรไว้ ไม่ต้องเล่าใหม่
- อยากย้ายที่เก็บ → ตั้ง `KB_ROOT` ใน shell profile (ค่า default คือ `$HOME/claude-kb-os`)

---

## What you get

### 25 commands

| Group | Commands |
|---|---|
| **Continuity** | `/continue` (resume a project: working memory + live git state) · `/wrap` (checkpoint the session) |
| **Capture** | `/note` · `/clip` · `/learn` (lesson → `kb/learnings/`) · `/decide` (5-line ADR → `kb/decisions/`) · `/ingest` (doc/URL/PDF, auto-routes by length) |
| **Recall** | `/recall` (grep the KB) · `/find` (full-text search + snippets) |
| **Research** | `/research` (light loop) · `/deep-doc` (full loop → one clean doc in `kb/research/`) · `/notebook-add` · `/notebook-ask` · `/nb-login` |
| **Profile** | `/profile-update` · `/interview` |
| **Work** | `/task add\|list\|done\|drop` · `/standup` · `/init-project` · `/process-inbox` |
| **Ops** | `/init-os` (first-run setup) · `/reindex` · `/sync` (git commit + push) · `/backup` · `/doctor` (health check) |

### 8 agents

`researcher` · `archivist` · `dev-architect` · `dev-frontend` · `devops` · `code-reviewer` · `interviewer` · `summarizer` — flat leaf specialists, no fake orchestration layer.

### 4 keyword skills

Auto-trigger on natural phrasing, no command needed: `kb-capture` ("save this") · `kb-recall` ("what did I say about…") · `kb-research` ("compare X vs Y") · `kb-ingest` (paste a URL/PDF).

### Hooks (registered globally by the installer)

| Hook | Does |
|---|---|
| `SessionStart` | Pushes the resume brief into context (`scripts/resume_brief.py`) |
| `UserPromptSubmit` / `Stop` | Logs prompts + replies to `kb/sessions/` |
| `SessionEnd` | Auto-distills the session into `kb/state/` + rebuilds `kb/INDEX.md` |
| `PreToolUse` on `kb/profile/*` | Blocks silent profile edits (use `/profile-update`) |
| `PreCompact` | Marks the session log when context compacts |

---

## Optional extras

| Extra | What | How |
|---|---|---|
| **NotebookLM bridge** | Grounded research answers from your own sources; `/deep-doc` falls back to web-only if auth dies | `/nb-login` (one-shot browser sign-in) |
| **Scheduled automations** | Nightly KB health report, morning briefing, and friends — output lands in `kb/inbox/`, reviewable and disposable | `bash scripts/cron/install_crons.sh` (launchd jobs `com.kbos.*`, macOS-only) · status via `/doctor` |
| **Encrypted backup** | Snapshot the KB to an encrypted tarball before destructive ops or migration | `/backup` (`scripts/backup.sh`) |

---

## Docs

- [docs/INSTALL.md](docs/INSTALL.md) — install · cross-machine git sync (what syncs vs stays local) · troubleshooting · uninstall
- [docs/SYSTEM.md](docs/SYSTEM.md) — architecture · the 4 layers · the memory loop · design decisions and what was deliberately cut
- [docs/WORKFLOWS.md](docs/WORKFLOWS.md) — day-to-day usage, every flow with examples
- [docs/INGEST.md](docs/INGEST.md) — getting documents in: markdown files, web pages, PDFs, pasted text — every case, where each lands

**Requirements:** Claude Code · git · python3 ≥ 3.10 · macOS or Linux (launchd automations macOS-only).
