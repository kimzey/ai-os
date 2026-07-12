# Install & Cross-Machine Sync — claude-kb-os

> claude-kb-os is all markdown + shell/python — no server, no DB. "Install" means wiring this repo into `~/.claude/` and exporting one env var. "Sync" is a **private** git remote you own, carrying the durable brain and leaving machine-local / sensitive data behind.

---

## 0. TL;DR

```bash
# New machine, from scratch:
git clone git@github.com:YOURNAME/claude-kb-os.git ~/claude-kb-os
cd ~/claude-kb-os
bash scripts/install-global.sh          # symlinks + global hooks
# add the 2 lines below to ~/.zshrc, then:
exec zsh
bash scripts/doctor.sh                  # verify
claude                                  # open Claude Code, then:
#   /init-os                            # first-run setup — fills in who YOU are
#   /nb-login                           # optional: NotebookLM auth
```

```bash
# Daily cross-machine loop:
# machine A:  /sync           (commit + push)
# machine B:  git pull && bash scripts/install-global.sh   (re-run install only if commands/hooks/agents changed)
```

---

## 1. Prerequisites

| Tool | Why | Install |
|---|---|---|
| **Claude Code** | the runtime — agents/commands/hooks/skills all run here | `npm i -g @anthropic-ai/claude-code` (or your existing install) |
| **git** | cross-machine sync via your own private remote | `brew install git` (macOS) / your package manager |
| **python3 ≥ 3.10** | core loop: `build_index.py`, `distill_session.py`, `resume_brief.py`, `notebook_cli.py`, `ingest.py` | `brew install python` or pyenv. Doctor WARNs if < 3.10 (notebooklm-py needs 3.10+) |
| **pipx** | isolates `notebooklm-py` in its own venv — **only needed for NotebookLM** | `brew install pipx && pipx ensurepath` |
| **zsh** (or bash) | shell-init + aliases target `~/.zshrc` | default on macOS. bash works — put the rc lines in `~/.bashrc` instead (doctor's rc checks look at `~/.zshrc`, so expect two cosmetic WARNs) |

Everything except NotebookLM (research synthesis, memory loop, capture) works with just python3 + git. Scheduled automations use launchd and are macOS-only.

---

## 2. First-time install

### 2.1 Get the repo to the canonical path

Everything defaults to `KB_ROOT=$HOME/claude-kb-os`. Clone there to avoid overriding anything:

```bash
git clone git@github.com:YOURNAME/claude-kb-os.git ~/claude-kb-os
cd ~/claude-kb-os
```

(Different path? `export KB_ROOT=/your/path` first — every script reads it.)

### 2.2 Run the installer

```bash
bash scripts/install-global.sh
```

Idempotent — safe to re-run anytime. See [§3](#3-what-install-globalsh-does-exactly) for exactly what it touches.

### 2.3 Wire your shell rc

The installer **does not** auto-edit your rc file (it only prints the snippet). Add these two lines to `~/.zshrc` (or `~/.bashrc`):

```bash
export KB_ROOT="$HOME/claude-kb-os"
[ -f "$KB_ROOT/scripts/shell-init.sh" ] && source "$KB_ROOT/scripts/shell-init.sh"
```

Then reload:

```bash
exec zsh
```

`shell-init.sh` gives you, from any directory:
- `kb` → cd to the KB
- `note <text>` → quick-capture to `kb/inbox/<today>.md` without launching Claude
- `ask <args>` → launch `claude` from the KB dir with context preloaded
- `kbs` → full-text search; `kbn` → new session log

### 2.4 First run — `/init-os`

Open Claude Code (any directory) and run:

```
/init-os
```

The starter ships with placeholders — `{{OWNER_NAME}}`, `{{OWNER_ROLE}}`, `{{OWNER_STACK}}`, `{{OWNER_LANGUAGE}}`, `{{OWNER_LOCATION}}` — in the persona files. `/init-os` interviews you briefly and fills them in, so the system knows who it serves. Until you run it, the resume brief and profile are generic.

### 2.5 NotebookLM auth (optional — only for `/deep-doc` grounded research)

Inside Claude Code:

```
/nb-login
```

One-shot: installs `notebooklm-py` via pipx + Chromium, opens Google sign-in, verifies. Skip it and `/deep-doc` / `/research` fall back to **web-only** — still functional, just not grounded in your NotebookLM notebooks. Auth (cookies / storage_state) stays **local** and is gitignored.

### 2.6 Verify

```bash
bash scripts/doctor.sh
```

Green across the board (or only optional WARNs) = done. Open Claude Code in any directory and the SessionStart hook pushes your resume brief.

---

## 3. What `install-global.sh` does exactly

Single source of truth = this repo. The installer wires `~/.claude/` to point at it, so editing a command here updates it everywhere.

1. **Symlinks** every file from the repo into the global Claude config (so they load in any directory):
   - `.claude/agents/*.md` → `~/.claude/agents/` (8 agents)
   - `.claude/commands/*.md` → `~/.claude/commands/` (25 commands)
   - `.claude/hooks/*.sh` → `~/.claude/hooks/`
   - `.claude/skills/*/` → `~/.claude/skills/` (kb-capture · kb-recall · kb-research · kb-ingest)
2. **Prunes dangling symlinks** in those four dirs — removed/renamed items leave broken links that Claude Code would otherwise try to load. (This is why you re-run install after deleting commands.)
3. **Symlinks `~/.claude/CLAUDE.md` → `.claude/GLOBAL_CLAUDE.md`** so global persona updates flow through automatically. Backs up any pre-existing real file to `CLAUDE.md.bak.<ts>`.
4. **Registers the 6 hooks GLOBALLY** in `~/.claude/settings.json` (backs up to `settings.json.bak.<ts>` first):

   | Event | Hook |
   |---|---|
   | `SessionStart` | `session-start.sh` (pushes resume brief via `resume_brief.py`) |
   | `UserPromptSubmit` | `log-prompt.sh` (appends prompt to today's session log) |
   | `Stop` | `log-stop.sh` (timestamp + summary) |
   | `SessionEnd` | `session-end.sh` (`distill_session.py` → updates `kb/state/`, then `build_index.py`) |
   | `PreCompact` | `pre-compact.sh` (drops a marker) |
   | `PreToolUse(Write\|Edit\|MultiEdit)` | `profile-guard.sh` (blocks silent `kb/profile/` edits) |

   > **Hooks are registered globally ONLY — never in project `settings.json`.** If they're in both, they double-fire (two session logs, double distill). Don't add them to project settings.

5. Sets the **statusline** (`scripts/statusline.sh`) and adds **permission allow-rules** for `scripts/*` so the helper scripts run without prompts.
6. **Prints** (does not write) the rc snippet from [§2.3](#23-wire-your-shell-rc).

---

## 4. Cross-machine sync

**You create your own PRIVATE remote.** The KB is your working memory, decisions, research, profile — **personal data. Never make the remote public.**

```bash
# once, on any machine (GitHub example — any private git host works):
gh repo create YOURNAME/claude-kb-os --private
cd ~/claude-kb-os
git remote add origin git@github.com:YOURNAME/claude-kb-os.git   # or `set-url` if origin exists
git push -u origin main
```

### 4.1 The `.gitignore` policy — what syncs vs. what stays local, and WHY

The rule: **the durable brain syncs; ephemeral, machine-local, and sensitive data stays put.**

**SYNCS (the durable brain — tracked & pushed):**
- `kb/profile/` — who you are
- `kb/decisions/`, `kb/goals/`, `kb/learnings/` — the knowledge-as-brain layer
- `kb/research/`, `kb/concepts/`, `kb/recipes/`, `kb/people/`, `kb/glossary/`, `kb/reading/`
- `kb/notebooks/` — NotebookLM **index + summaries** (not the auth)
- `kb/state/` — working memory: `now.md`, `last-session.md`, `projects/*.md` (**minus** `.distilled/`)
- `kb/MAPS/`, `kb/INDEX.md`
- everything under `.claude/` except local overrides

**STAYS LOCAL (gitignored — never pushed):**
- **Secrets:** `.env*`, `*.token`, `*.pem`, `*.key`, `*secret*`, `*credential*`, `cookies.json`, `*storage_state*`, `chromium-profile/`, `.claude/settings.local.json`, `.claude/.credentials*`, `.claude/auth*` — *credentials never leave the machine, even in a private repo.*
- **`kb/sessions/`** — raw daily logs capture whatever crossed your terminal: employer-internal hosts, tokens, IDs. Sensitive even in a private repo. Their **durable signal is already promoted** into `kb/state/`, `kb/decisions/`, `kb/learnings/` (which DO sync) — you lose nothing useful by keeping raw logs local.
- **`kb/inbox/`** — raw unreviewed capture, may contain pasted secrets/PII. `/process-inbox` promotes the keepers into the synced durable dirs.
- **`kb/state/.distilled/`** — per-session markers regenerated every SessionEnd; pure per-machine churn.
- **`kb/archive/`** — deprecated/dead content. Recoverable on the origin machine; not worth shipping everywhere.
- **Caches & backups:** `__pycache__/`, `.venv/`, `node_modules/`, `*.log`, `backups/`, `*.tar.gz*`.

> Net effect: machine B gets your decisions, learnings, research, profile, working memory, and the resume brief — everything needed to continue work with zero re-explaining — without ever shipping a secret or a raw log off the originating machine.

### 4.2 The flow

**Machine A (where you did the work):**

Inside Claude Code:
```
/sync                        # commit + push (auto-generates message)
/sync "refactor gateway notes"   # or pass your own message
```
Or from the shell:
```bash
cd ~/claude-kb-os && git add -A && git commit -m "..." && git push origin main
```
`/sync` never force-pushes, never amends, never skips hooks. Nothing to commit → it just says so.

**Machine B (picking up the work):**
```bash
cd ~/claude-kb-os
git pull origin main
bash scripts/install-global.sh   # ONLY if commands/agents/hooks/skills changed (re-link + prune)
```
Pulled only KB content (decisions, research, state)? No re-install needed — open Claude Code; the SessionStart brief reflects the pulled `kb/state/`. Re-run install when the **tooling** changed (new/renamed/deleted commands, hooks, agents, skills) so the symlinks and prune stay correct.

> Because `kb/sessions/`, `kb/inbox/`, and `kb/state/.distilled/` are local, each machine keeps independent raw logs — intentional. The synced `kb/state/projects/*.md` is the shared continuity layer; `/continue <project>` on machine B resumes from it plus live git status.

---

## 5. Updating / redeploying after changes

After editing/adding/removing commands, hooks, agents, or skills **in this repo**:

```bash
bash scripts/install-global.sh   # re-link new ones, prune dangling old ones
```

After editing KB content (markdown), nothing to do — it's read live. To rebuild the index/MAPS by hand (normally automatic at SessionEnd):

```bash
/reindex                          # or:
python3 scripts/build_index.py
```

To propagate tooling changes to another machine: `/sync` on A → `git pull && bash scripts/install-global.sh` on B.

---

## 6. Optional: scheduled automations (macOS)

launchd jobs that keep the KB fresh without you asking:

```bash
bash scripts/cron/install_crons.sh
```

| Job (launchd label) | What it does |
|---|---|
| `com.kbos.kb-nightly-lint` | nightly KB health lint → rolling `kb/inbox/health-report.md` |
| `com.kbos.kb-morning-brief` | morning briefing → `kb/inbox/briefing.md` + notification |
| `com.kbos.kb-weekly-synthesis` | weekly synthesis pass over recent captures |
| `com.kbos.kb-watch-topics` | watches your tracked topics for updates |

All optional — `doctor.sh` WARNs (not FAILs) if they're not loaded. `scripts/uninstall.sh` unloads and removes them.

---

## 7. Troubleshooting

First move, always:

```bash
bash scripts/doctor.sh
```

It checks env vars, python toolchain, NotebookLM auth, the global install, the core memory loop, and KB integrity. `FAIL` (red) = broken, fix first. `WARN` (yellow) = works but suboptimal. Common WARNs:

| WARN | Meaning / Fix |
|---|---|
| `KB_ROOT not exported in this shell` | You didn't `exec zsh` after editing the rc file, or the line is missing. Add the [§2.3](#23-wire-your-shell-rc) export and reload. |
| `KB_ROOT NOT in ~/.zshrc` | The export line isn't in your rc file → run `bash scripts/install-global.sh` then add the printed snippet. |
| `shell-init.sh not sourced` | Add the `source` line to your rc file (loses `note`/`ask`/`kb` aliases otherwise). |
| `python3 < 3.10` | notebooklm-py needs 3.10+. `brew install python` / pyenv. |
| `pipx not found` | Only matters for NotebookLM. `brew install pipx`. |
| `NotebookLM not authenticated` | Run `/nb-login` (opens browser for Google sign-in). Until then research is web-only. |
| `notebooklm-py NOT installed` | `/nb-login` installs + authenticates in one shot. |
| `~/.claude/CLAUDE.md exists but is not a symlink` / `missing` | A real file is shadowing the link, or it was never wired. Run `bash scripts/install-global.sh` (it backs up the old file). |
| `no agents/commands/skills in ~/.claude/...` | Install never ran on this machine → `bash scripts/install-global.sh`. |
| `INDEX.md stale (>24h)` | `/reindex` or `python3 scripts/build_index.py`. |
| `<N> uncommitted KB file(s)` | Run `/sync "<msg>"` to commit + push. |
| `KB not under git` | `cd $KB_ROOT && git init && git branch -M main`, then add your private remote ([§4](#4-cross-machine-sync)). |
| `launchd: com.kbos.* not loaded` | Optional automations ([§6](#6-optional-scheduled-automations-macos)). `bash scripts/cron/install_crons.sh` if you want them. |

Other quick checks:
- **Commands missing in a non-KB directory** → hooks/commands aren't symlinked globally → re-run `install-global.sh`.
- **Session log written twice / distill double-fires** → hooks got added to project `settings.json`. Remove them; hooks belong in `~/.claude/settings.json` only ([§3](#3-what-install-globalsh-does-exactly)).
- **`git pull` conflict on `kb/INDEX.md` or `kb/MAPS/*`** → these are generated; take either side and run `/reindex` to regenerate cleanly.

### NotebookLM auth won't open / stalls

`/nb-login` drives a real Chromium window for Google sign-in (no API key — it stores browser cookies in `storage_state.json`, which is gitignored). If the default flow stalls, the underlying CLI supports alternatives:

```bash
notebooklm login --browser msedge                      # use Edge instead of Chromium
notebooklm login --browser-cookies chrome              # reuse your daily Chrome cookies
notebooklm login --browser-cookies 'chrome::Profile 1' # a specific Chrome profile
notebooklm auth check --json                           # verify → {"status":"ok"}
```

Cookies expire after a few weeks — when `/deep-doc` silently drops to web-only, re-run `/nb-login`. Auth lives in the pipx venv (`~/.local/pipx/venvs/notebooklm-py/`); `scripts/notebook_cli.py` re-execs into it automatically, so `python3 scripts/notebook_cli.py check` is the authoritative status (what `/doctor` uses).

---

## 8. Uninstall

Remove the global wiring (symlinks, hooks, rc lines, launchd jobs) while **preserving the KB itself**:

```bash
bash scripts/uninstall.sh              # interactive, KB preserved
bash scripts/uninstall.sh --dry-run    # preview, no changes
bash scripts/uninstall.sh --nuke       # ALSO delete the KB (double confirmation + final tarball snapshot)
```

Safe by default — prompts before destructive steps and backs up everything it removes to a timestamped directory in `$HOME` (path printed at start). What it touches:

| Removed | Preserved |
|---|---|
| `~/.claude/{agents,commands,hooks,skills}` symlinks pointing into this KB | `$KB_ROOT` — your notes/sessions/research |
| `~/.claude/CLAUDE.md` symlink (restores your latest `.bak` if one exists) | `~/.notebooklm/` auth (useful if you reinstall) |
| hooks block + statusline + permission entries in `~/.claude/settings.json` | `~/.claude/settings.json` itself (kept, just stripped) |
| KB lines in `~/.zshrc` | everything else in your rc file |
| `~/Library/LaunchAgents/com.kbos.*.plist` (unloaded first) | |

NotebookLM library itself: `pipx uninstall notebooklm-py` if you want it gone too.
