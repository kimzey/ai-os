# claude-kb-os — System Overview (Canonical)

> The single source of truth for "what this system is and what it does." If a claim here disagrees with the code, the code wins — then fix this doc.

---

## 1. What this is

A **personal AI OS / second brain** built entirely on Claude Code. No server, no database, no web app — everything is markdown on disk, versioned with git. It knows who you are, remembers your work across sessions, lets you resume any past project with zero re-explaining, answers from your own accumulated knowledge, and turns research into clean documents.

**The one-line promise:** _Open Claude Code in any directory and it already knows who you are, what you were doing, and where you left off — then it remembers this session too, automatically._

Two mechanisms carry that promise:

| Mechanism | Meaning |
|---|---|
| **Memory that pushes itself** | State is injected into context at session start (`SessionStart` hook) — the model never has to remember to go read it. |
| **Work that continues itself** | Every session is distilled into working memory at session end (`SessionEnd` hook) — deterministically, with no LLM and no discipline required from you. |

First run: `/init-os` fills the identity placeholders (`{{OWNER_NAME}}`, `{{OWNER_ROLE}}`, `{{OWNER_STACK}}`, `{{OWNER_LANGUAGE}}`, `{{OWNER_LOCATION}}`) and wires `KB_ROOT` (default `$HOME/claude-kb-os`).

---

## 2. The 4 layers

| Layer | What it is | Powered by |
|---|---|---|
| **1 · Persona** | Always-loaded identity + standing orders: who you are, your stack, tone, preferences. | `CLAUDE.md` + `kb/profile/{identity,work,tech-stack,preferences}.md` · guarded by `profile-guard.sh` (blocks silent profile edits — change via `/profile-update`) |
| **2 · Working memory** | Current focus + per-project state, **pushed** into context at session start — not waiting to be grepped. | `kb/state/now.md` (focus) · `kb/state/projects/<slug>.md` (goal · where-left-off · next action · key decisions · recent activity) · `kb/state/last-session.md` · pushed by `scripts/resume_brief.py` |
| **3 · Episodic → semantic** | At session end, the transcript is parsed, the touched project detected, and working memory updated deterministically (no LLM). New repos are auto-onboarded; likely decisions are flagged. Durable knowledge graduates out of raw logs. | `scripts/distill_session.py` → writes `kb/state/`, auto-onboards via `path:` match, appends candidates to `kb/decisions/_candidates.md` · `/wrap` adds the qualitative layer (protected by a `<!-- wrap-notes -->` sentinel) · confirmed decisions → `kb/decisions/`, reusable lessons → `kb/learnings/` |
| **4 · Research engine** | One command runs the full loop: gather sources → NotebookLM → grounded answers → one synthesized doc. | `/deep-doc <topic>` + `scripts/notebook_cli.py` (`add` / `ask` / `list` / `check`) → output in `kb/research/` · falls back to web-only synthesis (and says so) if NotebookLM auth is missing |

The split that matters: **layer 2 is push, not pull.** Systems that rely on the model remembering to read state files fail quietly. Here `resume_brief.py` shoves the brief into context unconditionally at `SessionStart`, so memory works even with zero discipline.

---

## 3. The memory loop (the heart)

```
┌──────────────────────────────────────────────────────────────────┐
│  OPEN Claude Code   (any directory — a code repo, /tmp, the KB)  │
└───────────────────────────────┬──────────────────────────────────┘
                                │  SessionStart hook
                                ▼
                     scripts/resume_brief.py
             PUSHES a resume brief into context:
             • current focus                (kb/state/now.md)
             • active projects + where-left-off (kb/state/projects/*)
             • open tasks · active goals
             • last-session resume thread   (kb/state/last-session.md)
             • focus-relevant recent decisions / learnings
             • undocumented-decision warnings
                                │
                                ▼
                           YOU WORK
             (code / research / capture / whatever)
             UserPromptSubmit + Stop hooks log the session
             to kb/sessions/ as it happens
                                │  SessionEnd hook
                                ▼
                   scripts/distill_session.py   (deterministic, NO LLM)
             • detect touched project (cwd/paths → projects/*.md path:)
             • update kb/state/{now,projects,last-session}
             • auto-onboard a brand-new git repo (first time seen)
             • flag likely decisions → kb/decisions/_candidates.md
             + build_index.py rebuilds kb/INDEX.md + kb/MAPS/
                                │
                      (optional, by hand)
                                ▼
                             /wrap
             adds the qualitative layer the distiller can't infer:
             what worked · what didn't · what was decided · next action
             (lives under <!-- wrap-notes --> — survives future distills)
                                │
                                ▼
             real decision → 5-line ADR in kb/decisions/
             reusable lesson → kb/learnings/
             durable fact about you → /profile-update
                                │
                                ▼
             ── NEXT TIME ────────────────────────────────
             /continue [project] → loads that project's working
             memory + live `git status` and picks up exactly
             where you left off.
```

The cycle is self-closing: you don't have to do anything for it to remember. `/wrap` and `/continue` are manual handles on top of an automatic substrate.

---

## 4. Deterministic vs model

Know which part of the system you're trusting. Everything that MUST happen is a hook or script; the model only does what benefits from judgment.

| Deterministic (hooks + scripts, no LLM) | Model-driven (Claude, with judgment) |
|---|---|
| Resume brief assembly + push (`resume_brief.py`) | `/wrap` qualitative notes (what worked / what didn't) |
| Prompt + reply logging to `kb/sessions/` (`log-prompt.sh`, `log-stop.sh`) | `/decide` ADRs, `/learn` lessons, `/profile-update` |
| Session distill → `kb/state/` (`distill_session.py`) | `/deep-doc` + `/research` synthesis |
| `kb/INDEX.md` + `kb/MAPS/` rebuild (`build_index.py`) | Triage of `kb/decisions/_candidates.md` |
| Profile-edit guard (`profile-guard.sh`) | `/process-inbox` routing (keep / promote / discard) |
| Compaction marker (`pre-compact.sh`) | The 8 specialist agents |
| Full-text search (`kb_fts.sh`), tasks (`tasks.sh`), backup (`backup.sh`), health lint (`kb_health.py`) | Weekly synthesis + topic-watch crons (headless `claude -p`) |

**Hooks (6, registered GLOBALLY in `~/.claude/settings.json` by `install-global.sh` — never in project settings, or they double-fire):**

| Event | Hook | Does |
|---|---|---|
| `SessionStart` | `session-start.sh` → `resume_brief.py` | push the resume brief |
| `UserPromptSubmit` | `log-prompt.sh` | log your prompt to `kb/sessions/` |
| `Stop` | `log-stop.sh` | log the assistant reply |
| `SessionEnd` | `session-end.sh` → `distill_session.py` + `build_index.py` | distill + reindex (idempotent per session) |
| `PreCompact` | `pre-compact.sh` | mark the log when context compacts |
| `PreToolUse` (Write\|Edit\|MultiEdit) | `profile-guard.sh` | block silent edits to `kb/profile/*` |

**Optional proactivity crons (launchd, macOS):** installed with `bash scripts/cron/install_crons.sh`, verified with `/doctor`. All output lands in `kb/inbox/` only (local, reviewable, disposable) — nothing autonomous touches existing notes; you promote keepers via `/process-inbox`. Headless runs set a guard env var so the session hooks skip them instead of clobbering `kb/state/`.

| Job | What | When | Engine |
|---|---|---|---|
| `com.kbos.kb-nightly-lint` | KB health report → `kb/inbox/health-report.md` (rolling) | daily 23:45 | Python, no LLM |
| `com.kbos.kb-morning-brief` | brief + notification → `kb/inbox/briefing.md` (rolling) | daily 07:30 | Python, no LLM |
| `com.kbos.kb-weekly-synthesis` | connection note → `kb/inbox/synthesis-DATE.md` | Sun 18:00 | headless `claude -p` |
| `com.kbos.kb-watch-topics` | topic deltas → `kb/inbox/watch-<slug>-DATE.md` (config: `kb/state/watches.md`) | Sat 10:00 | headless `claude -p` + web |

---

## 5. Under the hood

- **25 commands** (incl. `/init-os`) — continuity (`/continue`, `/wrap`), capture (`/note`, `/clip`, `/learn`, `/decide`, `/ingest`), recall (`/recall`, `/find`), research (`/research`, `/deep-doc`, `/notebook-add`, `/notebook-ask`, `/nb-login`), profile (`/profile-update`, `/interview`), work (`/task`, `/standup`, `/init-project`, `/process-inbox`), ops (`/reindex`, `/sync`, `/backup`, `/doctor`).
- **8 agents** — researcher · archivist · dev-architect · dev-frontend · devops · code-reviewer · interviewer · summarizer. All flat leaf specialists: Claude Code sub-agents can't spawn sub-agents, so dispatcher/orchestrator agents were deliberately removed as theater.
- **4 keyword skills** — kb-capture · kb-recall · kb-research · kb-ingest. Trigger on natural phrases ("save this", "what did I say about…", "research X vs Y", pasted URL/PDF) without an explicit command.
- **Key scripts** — `build_index.py` (INDEX + MAPS) · `distill_session.py` · `resume_brief.py` · `notebook_cli.py` · `ingest.py` · `kb_fts.sh` · `kb_health.py` · `tasks.sh` · `backup.sh` · `doctor.sh` · `statusline.sh` · `install-global.sh` / `uninstall.sh` · `shell-init.sh` · cron + launchd automations under `scripts/cron/` and `scripts/launchd/`.

---

## 6. Design principles

1. **Markdown is the wire format.** No hidden state, no second store. Everything is a `.md` file under `kb/` that you can read, grep, diff, and version.
2. **Push, don't pull.** Memory is injected at session start. The system never depends on the model (or you) remembering to fetch it.
3. **Remember by default, not by ritual.** The distill runs on `SessionEnd` whether or not you do anything. Manual commands (`/wrap`, `/decide`, `/learn`) only add quality on top — skipping them degrades nothing critical.
4. **Deterministic core, model on the edges.** Anything that must always happen is a script. LLM calls are reserved for judgment (synthesis, qualitative notes, triage).
5. **Machine-maintained files are off-limits by hand.** `kb/INDEX.md`, `kb/MAPS/*`, and the auto-generated blocks in `kb/state/` are rebuilt by scripts — hand edits get overwritten. Human-owned content in `kb/state/` lives under the `<!-- wrap-notes -->` sentinel and survives every distill.
6. **Files, not infrastructure.** Durability, sync, and history come from git, not from a service you have to babysit.
7. **Never pretend to have layers that can't run.** Ceremony commands and fake orchestrator agents were cut; what remains is only what actually executes.

---

## 7. Directory map

```
$KB_ROOT/                       (default: ~/claude-kb-os)
├── CLAUDE.md                   ← standing orders, loaded every session
├── docs/
│   └── SYSTEM.md               ← you are here
├── kb/
│   ├── INDEX.md                ← auto-generated map (read before grepping)
│   ├── MAPS/                   ← auto-generated topic MOCs
│   ├── state/                  ★ WORKING MEMORY — now.md · projects/ · last-session.md
│   ├── profile/                ← who you are (edit via /profile-update)
│   ├── sessions/               ← daily logs (auto) + distilled digests — local-only
│   ├── research/               ← research output (incl. /deep-doc); .sources/ = raw inputs
│   ├── notebooks/              ← NotebookLM index + cached Q&A
│   ├── decisions/              ← ADRs (+ _candidates.md flagged by the distiller)
│   ├── learnings/              ← what worked / what didn't
│   ├── inbox/                  ← raw capture + cron output — triage via /process-inbox
│   └── concepts/ recipes/ people/ glossary/ tasks/ goals/ reading/
├── .claude/
│   ├── agents/  commands/  hooks/  skills/  settings.json
└── scripts/                    ← build_index · distill_session · resume_brief ·
                                  notebook_cli · ingest · doctor · tasks · backup ·
                                  install-global · cron/ · launchd/
```

**Git sync policy** (private remote, cross-machine):

| Syncs (durable brain) | Stays local |
|---|---|
| profile · decisions · learnings · research · concepts · recipes · people · glossary · tasks · goals · reading · notebooks index · `kb/state/` (minus `.distilled/`) · INDEX · MAPS | secrets / `.env` / tokens / cookies / browser `storage_state` · `kb/sessions/` (raw transcripts) · `kb/inbox/` (raw paste + cron output) · `kb/state/.distilled/` · caches · backups |

**Deploy on a machine:** clone to `$HOME/claude-kb-os` → `bash scripts/install-global.sh` → add to shell rc: `export KB_ROOT="$HOME/claude-kb-os"` + `source $KB_ROOT/scripts/shell-init.sh` → run `/init-os` once → `/nb-login` (optional, NotebookLM) → `bash scripts/doctor.sh` to verify.

---

## 8. What this system deliberately does NOT do

| Not built | Why |
|---|---|
| **Server / web app / dashboard / database** | Markdown + git already gives durability, diffing, grep, and cross-machine sync for free. A web app adds a process to babysit, auth, and a second source of truth. Zero upside for a single user. |
| **Vector DB / semantic search** | Recall is keyword-only (`/recall` grep + `/find` FTS + INDEX + MAPS). Adequate at personal-KB scale; a vector index is the eventual answer if the KB grows to hundreds of dense notes — not worth the moving parts yet. |
| **Background daemon** | The only always-on piece is Claude Code's own hook lifecycle. Periodic jobs are optional launchd plists (macOS's scheduler is the daemon) — nothing of yours runs resident. |
| **Orchestrator agents** | Claude Code sub-agents cannot spawn sub-agents, so a "manager" agent can't actually delegate. All 8 agents are leaf specialists. |
| **Ceremony commands** (`/morning`, `/journal`, `/weekly`, …) | Rituals that depend on you remembering to run them. Auto-distill makes them redundant — memory happens either way. Only handles that earn their keep survived: `/wrap`, `/continue`, `/standup`, `/task`. |
| **Autonomous writes to your notes** | Cron jobs write only to `kb/inbox/`; hooks write only to `kb/sessions/` and the machine-maintained blocks of `kb/state/`. Nothing automated edits content you wrote. |

The throughline: **remember by default, not by ritual; persist as files, not as infrastructure; never pretend to have layers that can't actually run.**
