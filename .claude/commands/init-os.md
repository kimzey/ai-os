---
description: First-run onboarding — personalize claude-kb-os, wire the global install, verify health
---

# /init-os — First-Run Setup

Run this **inside the cloned claude-kb-os directory**. It personalizes the system (fills the `{{OWNER_*}}` placeholders), installs the global hooks/commands, builds the index, and health-checks the result. Takes ~2 minutes.

## Step 0 — Idempotency check

```bash
grep -rl '{{OWNER' CLAUDE.md .claude/GLOBAL_CLAUDE.md kb/profile/ kb/state/now.md 2>/dev/null
```

If **no** files match, the system is already initialized. Say so in one line and offer `/interview` (deepen the profile) or `/profile-update` (change a fact) instead. Stop here.

## Step 1 — Welcome + one question round

One-line welcome (e.g. "Setting up your claude-kb-os — 4 quick questions, then I wire everything up."). Then ask **all of these in a single message** — no laddering:

1. **Name** — what should I call you?
2. **Role + tech stack** — e.g. "Backend dev — Go, Postgres, K8s".
3. **Primary language for chat** — English / Thai / other. (Code and docs stay English regardless.)
4. **Location / timezone** — optional, skip is fine.

Wait for the reply. Missing optional answers → use a sensible neutral value (e.g. language `English`, location blank).

## Step 2 — Fill the placeholders

Map answers to placeholders:

| Placeholder | Value |
|---|---|
| `{{OWNER_NAME}}` | name |
| `{{OWNER_ROLE}}` | role (first part of answer 2) |
| `{{OWNER_STACK}}` | tech stack (rest of answer 2) |
| `{{OWNER_LANGUAGE}}` | chat language |
| `{{OWNER_LOCATION}}` | location/timezone (blank if skipped) |

Find every file containing placeholders, then replace with Edit (`replace_all: true` per placeholder per file):

```bash
grep -rl '{{OWNER' CLAUDE.md .claude/GLOBAL_CLAUDE.md kb/profile/ kb/state/now.md
```

Expected locations: `CLAUDE.md`, `.claude/GLOBAL_CLAUDE.md`, `kb/profile/*.md`, `kb/state/now.md` — but trust the grep, not the list.

**Verify:** re-run the grep. It must return nothing. If any remain, fix them before moving on.

## Step 3 — Seed current focus

Ask once: "What are you working on right now? One line — or skip." If given, set it as the current focus in `kb/state/now.md`. If skipped, leave the default.

## Step 4 — Install + index + health check

Run in order, report each result in one line (pass/fail + fix hint):

```bash
bash scripts/install-global.sh
python3 scripts/build_index.py
bash scripts/doctor.sh
```

- `install-global.sh` wires `~/.claude` (global CLAUDE.md, agents, commands, skills, hooks) and prints a `KB_ROOT` export line — **tell the user to add that export to their shell rc** (`~/.zshrc` / `~/.bashrc`) exactly as printed, then restart the shell or `source` it.
- `build_index.py` generates `kb/INDEX.md` + `kb/MAPS/`.
- `doctor.sh` verifies env, deps, hooks, and the core loop. Summarize FAIL/WARN items with a one-line fix each; if all green, say "all green".

Don't lecture. Terse status lines only.

## Step 5 — Next steps

Close with exactly three pointers:

- `/interview` — 10-question session to deepen your profile (recommended next).
- `docs/WORKFLOWS.md` — the day-to-day loop: capture, continue, wrap, research.
- `/nb-login` — only if you want NotebookLM-grounded research (`/deep-doc`); everything else works without it.

Done. The next session starts with your resume brief pushed automatically — that's the memory loop working.
