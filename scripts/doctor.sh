#!/usr/bin/env bash
# `/doctor` — comprehensive runtime health check.
# Different from smoke.sh (which checks files exist).
# This checks: env vars, dep installs, auth state, integrations.
set -uo pipefail

KB="${KB_ROOT:-$HOME/claude-kb-os}"
PASS=0 FAIL=0 WARN=0

ok()   { printf "  \033[32m✓\033[0m %s\n" "$1"; PASS=$((PASS+1)); }
bad()  { printf "  \033[31m✗\033[0m %s\n" "$1"; [ $# -gt 1 ] && printf "    \033[2m→ %s\033[0m\n" "$2"; FAIL=$((FAIL+1)); }
warn() { printf "  \033[33m⚠\033[0m %s\n" "$1"; [ $# -gt 1 ] && printf "    \033[2m→ %s\033[0m\n" "$2"; WARN=$((WARN+1)); }
sect() { printf "\n\033[1m── %s ──\033[0m\n" "$1"; }

echo "🩺 claude-kb-os — Doctor"
echo "   KB: $KB"
echo "   Date: $(date +%Y-%m-%d\ %H:%M)"

# ── 1. Environment ──────────────────────────────────────────────────────────
sect "Environment"

if [ -d "$KB" ]; then ok "KB directory exists"; else bad "KB directory missing" "set KB_ROOT or clone repo to $KB"; fi

if [ -n "${KB_ROOT:-}" ]; then
  ok "KB_ROOT exported in this shell ($KB_ROOT)"
else
  warn "KB_ROOT not exported in this shell" "add 'export KB_ROOT=$KB' to ~/.zshrc — or run 'scripts/install-global.sh'"
fi

if grep -q "KB_ROOT" "$HOME/.zshrc" 2>/dev/null; then
  ok "KB_ROOT in ~/.zshrc"
else
  warn "KB_ROOT NOT in ~/.zshrc" "run 'scripts/install-global.sh' to add"
fi

if grep -q "shell-init.sh" "$HOME/.zshrc" 2>/dev/null; then
  ok "shell-init.sh sourced from ~/.zshrc"
else
  warn "shell-init.sh not sourced" "adds completions + nice aliases. run 'scripts/install-global.sh' to wire."
fi

# ── 2. Python / pipx ────────────────────────────────────────────────────────
sect "Python toolchain"

if command -v python3 >/dev/null 2>&1; then
  pyv=$(python3 --version 2>&1 | awk '{print $2}')
  ok "python3 found ($pyv)"
  pymajor=$(echo "$pyv" | cut -d. -f1)
  pyminor=$(echo "$pyv" | cut -d. -f2)
  if [ "$pymajor" -ge 3 ] && [ "$pyminor" -ge 10 ]; then
    ok "python3 ≥ 3.10"
  else
    warn "python3 < 3.10 — notebooklm-py requires 3.10+"
  fi
else
  bad "python3 not found" "install via brew or pyenv"
fi

if command -v pipx >/dev/null 2>&1; then
  ok "pipx found"
else
  warn "pipx not found" "recommended for isolating notebooklm-py — brew install pipx"
fi

# ── 3. NotebookLM bridge ────────────────────────────────────────────────────
sect "NotebookLM bridge"

# Authoritative check: notebook_cli.py re-execs under the pipx venv that actually
# has notebooklm-py, so this is correct even when the system python3 can't import it.
nb=$(python3 "$KB/scripts/notebook_cli.py" check 2>/dev/null || echo '{}')
if echo "$nb" | grep -q '"library_installed":[[:space:]]*true'; then
  ok "notebooklm-py installed (pipx venv)"
  if echo "$nb" | grep -q '"ok":[[:space:]]*true'; then
    cnt=$(echo "$nb" | grep -oE '"count":[[:space:]]*[0-9]+' | grep -oE '[0-9]+' | head -1)
    ok "NotebookLM authenticated (${cnt:-?} notebooks)"
  else
    warn "NotebookLM not authenticated" "run /nb-login (opens browser for Google sign-in)"
  fi
else
  warn "notebooklm-py NOT installed" "run /nb-login to install + authenticate (one-shot)"
fi

# ── 4. Global Claude Code installation ──────────────────────────────────────
sect "Claude Code global install"

if [ -L "$HOME/.claude/CLAUDE.md" ]; then
  target=$(readlink "$HOME/.claude/CLAUDE.md")
  ok "~/.claude/CLAUDE.md symlinked → $(basename "$target")"
elif [ -f "$HOME/.claude/CLAUDE.md" ]; then
  warn "~/.claude/CLAUDE.md exists but is not a symlink" "run scripts/install-global.sh to wire properly"
else
  warn "~/.claude/CLAUDE.md missing" "run scripts/install-global.sh — system won't load profile in other dirs"
fi

agent_count=$(ls "$HOME/.claude/agents/" 2>/dev/null | wc -l | tr -d ' ')
cmd_count=$(ls "$HOME/.claude/commands/" 2>/dev/null | wc -l | tr -d ' ')
skill_count=$(ls "$HOME/.claude/skills/" 2>/dev/null | wc -l | tr -d ' ')

if [ "$agent_count" -gt 0 ]; then ok "$agent_count agent(s) in ~/.claude/agents/"; else warn "no agents in ~/.claude/agents/" "run scripts/install-global.sh"; fi
if [ "$cmd_count" -gt 0 ]; then ok "$cmd_count command(s) in ~/.claude/commands/"; else warn "no commands in ~/.claude/commands/" "run scripts/install-global.sh"; fi
if [ "$skill_count" -gt 0 ]; then ok "$skill_count skill(s) in ~/.claude/skills/"; else warn "no skills in ~/.claude/skills/" "run scripts/install-global.sh"; fi

# ── 5. core scripts + memory loop ────────────────────────────────────────────
sect "core loop"

for s in build_index.py distill_session.py resume_brief.py notebook_cli.py ingest.py; do
  if [ -f "$KB/scripts/$s" ]; then ok "scripts/$s present"; else bad "scripts/$s missing" "core loop depends on it"; fi
done

# Resume brief renders?
if python3 "$KB/scripts/resume_brief.py" >/dev/null 2>&1; then ok "resume_brief.py renders (SessionStart brief OK)"; else bad "resume_brief.py errored" "SessionStart won't push context"; fi

# Working-memory layer present?
if [ -f "$KB/kb/state/now.md" ]; then ok "kb/state/now.md present (working memory)"; else warn "kb/state/now.md missing" "run /wrap or seed kb/state/"; fi

# ── 6. KB integrity ─────────────────────────────────────────────────────────
sect "KB integrity"

if [ -f "$KB/kb/INDEX.md" ]; then
  age=$(( ( $(date +%s) - $(stat -f %m "$KB/kb/INDEX.md" 2>/dev/null || echo 0) ) / 3600 ))
  if [ "$age" -lt 24 ]; then
    ok "INDEX.md fresh (${age}h ago)"
  else
    warn "INDEX.md stale (${age}h ago)" "run /reindex (python3 scripts/build_index.py)"
  fi
else
  bad "kb/INDEX.md missing" "run /reindex (python3 scripts/build_index.py)"
fi

session_today="$KB/kb/sessions/$(date +%Y-%m)/$(date +%Y-%m-%d).md"
if [ -f "$session_today" ]; then ok "today's session log exists"; else warn "no session log for today" "will auto-create on first prompt"; fi

# Git state
if [ -d "$KB/.git" ]; then
  unsync=$(cd "$KB" && git status --porcelain 2>/dev/null | wc -l | tr -d ' ')
  if [ "$unsync" -eq 0 ]; then
    ok "git clean"
  else
    warn "$unsync uncommitted KB file(s)" "run '/sync \"<msg>\"' to commit + push"
  fi
else
  warn "KB not under git" "cd $KB && git init && git add -A && git commit -m 'init'"
fi

# ── 7. Proactivity crons (Phase 2) ─────────────────────────────────────────
sect "Proactivity crons"
# capture once + case-match: `launchctl list | grep -q` under pipefail dies of
# SIGPIPE (grep quits on match, launchctl exits 141 → pipeline "fails")
loaded_jobs=$(launchctl list 2>/dev/null || true)
for j in com.kbos.kb-nightly-lint com.kbos.kb-morning-brief com.kbos.kb-weekly-synthesis com.kbos.kb-watch-topics; do
  case "$loaded_jobs" in
    *"$j"*) ok "launchd: $j loaded" ;;
    *)      warn "launchd: $j not loaded (optional — bash scripts/cron/install_crons.sh)" ;;
  esac
done
for s in scripts/cron/nightly_lint.py scripts/cron/morning_brief.py; do
  python3 -m py_compile "$KB/$s" 2>/dev/null && ok "compiles: $s" || bad "compiles: $s"
done

# ── Summary ─────────────────────────────────────────────────────────────────
echo
printf "\033[1mResult:\033[0m \033[32mPASS=%d\033[0m  \033[33mWARN=%d\033[0m  \033[31mFAIL=%d\033[0m\n" "$PASS" "$WARN" "$FAIL"

if [ "$FAIL" -gt 0 ]; then
  echo "❌ Critical issues found — system won't fully work. Fix red items first."
  exit 1
elif [ "$WARN" -gt 0 ]; then
  echo "⚠️  Some optional things missing. System works but not fully optimized."
  echo "   Quick fixes:  scripts/install-global.sh   (env + zshrc)"
  echo "                 /nb-login  (NotebookLM)"
  exit 0
else
  echo "✅ All systems nominal."
  exit 0
fi
