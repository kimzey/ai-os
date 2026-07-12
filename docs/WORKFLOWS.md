# WORKFLOWS — Day-to-Day Usage

> How you actually use **claude-kb-os**. Every flow is a real walkthrough: the command, what fires, what lands on disk. Copy-pasteable.
>
> Mental model: **Persona** (knows you) → **Working memory** (`kb/state/`) → **Auto-distill** (remembers without effort) → **Research engine** (`/deep-doc`). The thread tying them together is **the memory loop** — open a chat, get a resume brief, work, close, auto-distilled into state, resume next time with zero re-explaining.

---

## The memory loop (the one diagram to keep in your head)

```
  open Claude Code (any dir)
        │
        ▼
  ┌──────────────────────────┐
  │ SessionStart hook         │  resume_brief.py PUSHES a brief into context:
  │ → resume brief            │  focus · active projects · open tasks · goals
  └──────────────────────────┘  · last-session resume thread · recent decisions/
        │                        learnings · ⚠ undocumented-decision warnings
        ▼
  /continue [project]   ──────►  loads project working memory + LIVE git status
        │
        ▼
  ……… you work, capture as you go (/note /decide /learn /clip) …………
        │
        ▼
  close the tab  (or /wrap first)
        │
        ▼
  ┌──────────────────────────┐
  │ SessionEnd hook           │  distill_session.py (NO LLM, deterministic):
  │ → distill + reindex       │  detects project by path → updates kb/state/
  └──────────────────────────┘  · auto-onboards new repos · flags decisions
        │
        ▼
  next session → brief already knows where you left off → loop
```

The loop runs **whether or not you have any discipline**. Distill is automatic. `/wrap` is the optional quality upgrade.

---

## A. Start of session

**Nothing to type.** Open Claude Code in any directory. The `SessionStart` hook runs `resume_brief.py` and pushes a brief into the model's context. You'll see something like:

```
=== claude-kb-os · 2026-07-12 09:02 ===

📍 NOW → orders-api — migrating handlers to Clean Arch layout
   ▶ next: move payment handler into internal/usecase, kill the fat controller

🗂  Active projects (→ /continue <name>):
   • orders-api        migrating handlers to Clean Arch layout…
   • dashboard         React admin — table virtualization spike
   • kb-os             tuning the KB automation (cron lint + briefing)

📋 Open tasks:
   ◦ add retry middleware to the payments client
🎯 Goals:
   ◦ ship orders-api v2 by end of quarter

🧠 Last session (2026-07-11 · orders-api):
   ↪ resume: usecase layer extracted; handler wiring half-done

🧩 Recent decisions: repository interfaces live in usecase, not infra
💡 Recent learnings: project settings.json double-fires hooks — global only

⚠️  1 undocumented decision(s) → /decide: chose sqlc over an ORM

↪ /continue [project] · /wrap (checkpoint) · /deep-doc <topic> · /recall <q>
```

**How to read it (top → bottom = most → least urgent):**
- `📍 NOW` + `▶ next` — what you were last on and the literal next step. Usually start here.
- `🗂 Active projects` — pick a different track with `/continue <name>`.
- `📋 / 🎯` — open tasks + goals, so nothing silently drops.
- `🧠 Last session ↪ resume` — the open thread from last time; this is the "pick up mid-sentence" line.
- `🧩 / 💡` — recent decisions/learnings, **focus-relevant ones surfaced first**.
- `⚠️ undocumented decision(s)` — distill noticed you decided something but never wrote an ADR. Run `/decide` to capture it (or ignore).

**Dive in:**
```
/continue              # resume current focus (the 📍 NOW project)
/continue dashboard    # resume a specific project
```

---

## B. Continue work on a real repo

### Resuming a tracked repo
```
/continue orders-api
```
What happens:
1. Fuzzy-matches `orders-api` against `kb/state/projects/*.md`.
2. Reads `kb/state/projects/orders-api.md` fully — Goal · Where I left off · Next action · Key decisions · Recent activity.
3. Runs **live git** on the repo's `path:` (no `cd`, uses `-C`):
   ```bash
   git -C $HOME/code/orders-api status -s
   git -C $HOME/code/orders-api log --oneline -5
   ```
   So you get the *actual* code state, not just the KB's memory of it.
4. Greps `kb/decisions/ kb/learnings/ kb/research/` for related context.
5. Briefs you, terse:
   ```
   ▶ Resuming orders-api
   Left off: usecase layer extracted; handler wiring half-done
   Next action: move payment handler into internal/usecase
   Git: 3 modified, branch refactor/clean-arch — proceed with next action?
   ```

The project file shape (so you know what feeds the brief) — `kb/state/projects/orders-api.md`:
```yaml
---
project: orders-api
path: /Users/you/code/orders-api
status: active
horizon: week
updated: 2026-07-12
---
**Goal:** …
## Where I left off
## Next action
## Key decisions
## Recent activity   ← distill prepends newest-first
```

### Working in a NEW repo (auto-onboard)
Just `cd` into a fresh git repo and work normally. On `SessionEnd`, `distill_session.py` notices the cwd is a git repo with **no matching `projects/*.md`** and **auto-creates one** — slug, `path:`, initial activity from the commits/files touched. Next session it shows up under `🗂 Active projects` and `/continue <newrepo>` just works. No manual setup.

If you want to scaffold a *brand-new* project (not just track an existing one), use `/init-project`.

---

## C. Capture while working

Fire-and-forget, never breaks flow. All land as markdown.

```
/note redis pipeline cut p99 by 40% on the orders API      # → kb/inbox/2026-07-12.md
/clip                                                      # clipboard → kb/inbox/ (paste a stack trace / snippet)
/decide use deterministic distill over an LLM summarizer   # → starts an ADR in kb/decisions/
/learn project settings.json double-fires hooks — register globally only
                                                           # → kb/learnings/
```

| Command | Goes to | When |
|---|---|---|
| `/note` | `kb/inbox/YYYY-MM-DD.md` | a thought/link/idea, triage later |
| `/clip` | `kb/inbox/` | whatever's on the clipboard right now |
| `/decide <title>` | `kb/decisions/` | you picked A over B — captures the **why** |
| `/learn <lesson>` | `kb/learnings/` | "X worked / Y is a trap" — so future-you doesn't repeat it |

No slash needed either — the **kb-capture** skill auto-fires on "save this" / "note that" / "remember this" and appends to today's inbox without asking permission.

**Auto decision-candidates:** even if you forget `/decide`, distill scans the session and appends likely decisions to `kb/decisions/_candidates.md`. They resurface as the `⚠️ undocumented decision(s)` line in your next brief — one `/decide` away from being permanent. The KB keeps you honest.

> You don't *have* to capture. The point of auto-distill is that closing the tab already preserves the mechanical facts. `/note /decide /learn` are for the things only you know — the rationale.

---

## D. End of session

### Option 1 — just close the tab
`SessionEnd` fires `distill_session.py` + `build_index.py`. Deterministically (no LLM):
- Detects the project worked on (matches cwd/file paths to `projects/*.md` `path:`).
- Updates `kb/state/projects/<slug>.md` — prepends to **Recent activity**, refreshes **Where I left off**, bumps `updated:`.
- Rewrites `kb/state/now.md` (focus) and `kb/state/last-session.md` (rolling digest + open thread).
- Auto-onboards a new repo if seen for the first time.
- Flags decision-candidates.
- Rebuilds `kb/INDEX.md` + `kb/MAPS/*`.

That alone makes `/continue` work next time. Zero effort.

### Option 2 — `/wrap` first (recommended for real work)
```
/wrap
/wrap emphasize the migration ordering is the risky bit
```
`/wrap` adds the **qualitative layer distill can't infer**, using the model's full in-context knowledge of the session:
- **Where I left off** — concrete, 1–2 lines.
- **Next action** — the literal next step (so `/continue` resumes clean).
- **Key decisions** — appended with the *why*.
- **Recent activity** — prepended.
- Updates `now.md` + `last-session.md`.
- Promotes a real decision → `kb/decisions/` ADR, a reusable lesson → `kb/learnings/`.

Replies with a 3-line confirmation (project · next action · what was promoted). Then close.

> `/wrap` survives the later auto-distill via a `<!-- wrap-notes -->` sentinel — distill won't clobber your hand-written notes. So `/wrap` then closing the tab is safe; they compose, not collide.

**Rule of thumb:** trivial session → just close. Session where you decided something or left work half-done → `/wrap`.

---

## E. Research → document

### `/deep-doc <topic>` — the full loop (flagship)
```
/deep-doc pgvector vs Qdrant for the search service reranker
```
Runs the whole chain, doesn't stop to ask permission mid-way:
1. **Prior coverage** — greps `kb/research/` + `kb/notebooks/INDEX.md`; builds on a recent (<60d) doc instead of redoing.
2. **Auth check** — `notebook_cli.py check`. `auth.ok` → NotebookLM path; else web-only fallback (and tells you, so the doc isn't silently degraded).
3. **Gather** — WebSearch + WebFetch, primary sources over blog spam; writes consolidated raw material to `kb/research/.sources/<slug>.md`.
4. **Push to NotebookLM** — `notebook_cli.py add … --title … --tags deep-doc,<slug>`, waits ~25s for indexing.
5. **Ask** — 2–4 sharp grounded questions, always `--notebook <id>` (never auto-pick — it'd fuzzy-match the wrong source). Answers cached under `kb/notebooks/<id>/summaries/`.
6. **Synthesize ONE clean doc** → `kb/research/2026-07-12-<slug>.md`: TL;DR · Key findings · Comparison table · **Recommendation (opinionated, tailored to your stack)** · Sources · Open questions.
7. Replies with TL;DR + recommendation inline + the doc path, noting NotebookLM-grounded vs web-only.

### Lighter touch
```
/research best Go job-queue library for the orders API   # KB → NotebookLM → web, structured output to kb/research/, less ceremony
/notebook-add https://arxiv.org/abs/2312.xxxxx           # add one source to NotebookLM, index in KB
/notebook-ask what chunk size did that RAG paper recommend?
                                                         # cache-first → NotebookLM → caches answer
/nb-login                                                # one-time NotebookLM setup (install + Google sign-in + verify)
```

Decision tree: **one source to stash** → `/notebook-add`. **a question against existing notebooks** → `/notebook-ask`. **a quick comparison** → `/research`. **a publishable, opinionated doc** → `/deep-doc`.

The **kb-research** skill routes plain-language asks too — "compare X vs Y", "best library for Z", "what's the state of W" — no slash needed.

---

## F. Recall

```
/recall redis pipeline                # search everything captured (notes, decisions, learnings, research)
/find "asyncio.run"                    # fast full-text search w/ snippets + filters
```
Or just ask in plain language — the **kb-recall** skill auto-fires on past-tense phrasing:
```
what did I decide about memory pull vs push?
what did I conclude about hook double-firing?
```
That greps `kb/decisions/` etc. and answers with the rationale + the file path. Recall is grep + FTS + INDEX/MAPS + the focus-relevant decisions already in your brief — no vector search, which is plenty for a KB this size.

---

## G. Work rhythms

```
/standup                  # standup draft from recent sessions → Yesterday / Today / Blockers
/task add wire auth middleware on the orders API
/task list                # persists across sessions; shows in the resume brief 📋
/task done 2
/ingest ~/Downloads/rag-paper.pdf --tags rag,reranking
                          # auto-triages by length: short→inbox, medium→kb/research/imported-*, long→NotebookLM
/process-inbox            # categorize each inbox capture → research / learning / decision / discard
/sync "checkpoint: orders-api layout migration"
                          # git commit + push the durable brain to your private remote
```

`/ingest` vs `/deep-doc`: ingest is **store a thing you have**; deep-doc is **produce a doc you don't**. Pasting a URL/PDF path with "keep this" triggers the **kb-ingest** skill — same triage, no slash. Per-format details (markdown files, web pages, PDFs, images, pasted text, and the length-routing rules) → [INGEST.md](INGEST.md).

`/sync` pushes only the **durable brain** (profile, decisions, goals, learnings, research, recipes, people, glossary, tasks, notebooks-index, `kb/state/` minus `.distilled`, MAPS, INDEX). **Stays local:** secrets/tokens, `kb/sessions/` (raw logs, may contain work-internal content), `kb/inbox/` (raw paste), caches, backups.

Maintenance: `/reindex` (rebuild INDEX+MAPS), `/backup` (encrypted tarball), `/doctor` (health check: env vars, deps, auth, integrations), `/profile-update`, `/interview`.

---

## H. A full realistic day

1. **09:05** — Open Claude Code in the `orders-api` repo. The resume brief auto-appears: `📍 NOW → kb-os`, but `🗂 Active projects` lists `orders-api` with `↪ resume: usecase layer extracted; handler wiring half-done`.
2. **09:06** — `/continue orders-api`. Loads working memory + live `git status` (3 files dirty, branch `refactor/clean-arch`). Brief: next action = "move payment handler into `internal/usecase`, kill the fat controller".
3. **09:10** — Work the migration with Claude. Halfway through, decide to keep a thin legacy-handler shim for back-compat. → `/decide keep legacy handler shim for one release to avoid breaking the mobile client`.
4. **10:30** — Hit a gotcha: middleware ordering matters for the DB pool. → `/learn open the DB pool before router include, else the first request races the pool`.
5. **11:00** — Realize you need to settle the vector-store choice before finishing the search feature. → `/deep-doc pgvector vs Qdrant for the search reranker`. It gathers sources, pushes to NotebookLM, asks 3 questions, drops `kb/research/2026-07-12-pgvector-vs-qdrant.md` with a recommendation (pgvector — already in the stack, good enough at this scale). TL;DR returned inline.
6. **11:40** — `/task add migrate reranker to pgvector once orders-api layout lands`. Shows in tomorrow's brief.
7. **12:30** — Standup time. `/standup` → drafts Yesterday/Today/Blockers from the session logs. Paste into your team chat.
8. **15:00** — Paste a stack trace you want to remember → `/clip`. Lands in `kb/inbox/2026-07-12.md`.
9. **17:45** — Wrapping. `/wrap emphasize the DB pool ordering is the landmine`. Updates `orders-api.md` (where-left-off, next action, the shim decision), `now.md`, `last-session.md`; confirms it promoted the pool-ordering lesson to learnings.
10. **17:50** — `/sync "orders-api: layout migration + pool fix, deep-doc on vector store"`. Durable brain pushed; sessions/inbox stay local.
11. **17:51** — Close the tab. `SessionEnd` distill runs anyway — harmless, your `/wrap` notes are protected by the sentinel — and rebuilds INDEX/MAPS.
12. **Next morning** — New chat. Brief opens with `↪ resume: pool fix done; reranker migration queued` and the `⚠️` is gone because you ran `/decide`. Ten seconds to flow.

---

## Command cheat-sheet (all 25)

| Command | One line |
|---|---|
| `/init-os` | First-run setup — fills owner name/role/stack/language/location into the templates |
| `/continue [project]` | Resume a project — working memory + live git status |
| `/wrap [note]` | Checkpoint session — qualitative layer into kb/state/ |
| `/deep-doc <topic>` | Full research loop → web → NotebookLM → one clean doc in kb/research/ |
| `/research <q>` | Lighter research — KB → NotebookLM → web, structured output |
| `/note <text>` | One-liner → today's inbox |
| `/clip` | Clipboard contents → inbox |
| `/learn <lesson>` | Reusable lesson → kb/learnings/ |
| `/decide <title>` | Start an ADR → kb/decisions/ |
| `/ingest <src>` | Triage a doc/URL/text → inbox / research / NotebookLM by length |
| `/recall <q>` | Search the KB for anything captured |
| `/find <q>` | Fast full-text search w/ snippets + filters |
| `/notebook-add <src>` | Add a source to NotebookLM + index it |
| `/notebook-ask <q>` | Ask NotebookLM (cache-first, then caches answer) |
| `/nb-login` | One-shot NotebookLM setup + Google sign-in + verify |
| `/profile-update <fact>` | Update your profile (guarded write) |
| `/interview` | Interview to populate/refine the profile |
| `/task add\|list\|done\|drop\|note` | Persistent tasks across sessions |
| `/standup` | Standup draft — Yesterday / Today / Blockers |
| `/init-project` | Scaffold a new code project with your defaults |
| `/process-inbox` | Categorize inbox → research / learning / decision / discard |
| `/reindex` | Rebuild kb/INDEX.md + kb/MAPS/* |
| `/sync [msg]` | Git commit + push the durable brain |
| `/backup` | Encrypted tarball snapshot of the KB |
| `/doctor` | Runtime health check (env, deps, auth, integrations) |

---

## Which agent fires when

8 agents, auto-delegated by topic (you rarely name them — the command/skill routes):

| Trigger | Agent |
|---|---|
| `/research`, `/deep-doc`, "research X / compare / best lib for" | **researcher** |
| Heavy KB digging, "what did I think about X", session logging | **archivist** |
| Go / Clean Arch / DDD / microservice question | **dev-architect** |
| Svelte / React / Next / component question | **dev-frontend** |
| K8s / Docker / CI / deploy | **devops** |
| "review this" / PR / diff review | **code-reviewer** |
| `/interview`, profile building | **interviewer** |
| "summarize this" (single source) | **summarizer** |

> There is deliberately no `manager`/`planner` agent — Claude Code sub-agents can't spawn sub-agents, so a manager that delegates is a dead end. Routing lives in `CLAUDE.md` instead.

**4 skills auto-trigger by keyword** (no slash needed): **kb-capture** ("save this / note that / remember"), **kb-recall** ("what did I say about… / did I ever decide…"), **kb-research** ("compare X vs Y / best library for"), **kb-ingest** (paste a URL/PDF + "keep this").

---

## Setup / new machine (reference)

```bash
git clone git@github.com:YOURNAME/claude-kb-os.git "$HOME/claude-kb-os"
cd "$HOME/claude-kb-os"
bash scripts/install-global.sh        # symlinks agents/commands/hooks/skills → ~/.claude,
                                       # registers GLOBAL hooks, prunes dangling links
# add to your shell rc (~/.zshrc or ~/.bashrc):
export KB_ROOT="$HOME/claude-kb-os"
source "$KB_ROOT/scripts/shell-init.sh"
# then, inside the repo, in Claude Code:
/init-os                               # first-run: fills your name/role/stack/language/location
/nb-login                              # NotebookLM (optional)
bash scripts/doctor.sh                 # verify
```

> Hooks are registered in **`~/.claude/settings.json` only** (global), never in the project `settings.json` — duplicating them double-fires every hook. That's an enforced learning, not a style choice.
