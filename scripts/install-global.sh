#!/usr/bin/env bash
# Install the AI OS globally — wires ~/.claude/ + ~/.zshrc.
# Idempotent. Backs up existing settings.json before modifying.
# the user runs this manually (we don't auto-modify global config).
set -euo pipefail

KB="${KB_ROOT:-$HOME/claude-kb-os}"
[ -d "$KB" ] || { echo "✗ KB not found at $KB. Set KB_ROOT and retry." >&2; exit 1; }

GLOBAL="$HOME/.claude"
mkdir -p "$GLOBAL/agents" "$GLOBAL/commands" "$GLOBAL/hooks" "$GLOBAL/skills"

echo "── claude-kb-os — global install ──"

# 1. Symlink agents / commands / hooks (single source of truth = KB)
for f in "$KB"/.claude/agents/*.md; do
  [ -f "$f" ] && ln -sfn "$f" "$GLOBAL/agents/$(basename "$f")"
done
for f in "$KB"/.claude/commands/*.md; do
  [ -f "$f" ] && ln -sfn "$f" "$GLOBAL/commands/$(basename "$f")"
done
for f in "$KB"/.claude/hooks/*.sh; do
  [ -f "$f" ] && ln -sfn "$f" "$GLOBAL/hooks/$(basename "$f")"
done
echo "✓ symlinked $(ls "$GLOBAL/agents" | wc -l | tr -d ' ') agents, $(ls "$GLOBAL/commands" | wc -l | tr -d ' ') commands, $(ls "$GLOBAL/hooks" | wc -l | tr -d ' ') hooks"

# 2. Symlink skills (dirs). If a REAL dir squats on the name (not a symlink),
# remove it first — `ln -sfn` against an existing dir nests the link INSIDE it
# (that bug shipped broken kb-capture/kb-recall/kb-research once already).
for d in "$KB"/.claude/skills/*/; do
  [ -d "$d" ] || continue
  tgt="$GLOBAL/skills/$(basename "$d")"
  if [ -d "$tgt" ] && [ ! -L "$tgt" ]; then
    rm -rf "$tgt"
  fi
  ln -sfn "${d%/}" "$tgt"
done
echo "✓ skills linked"

# 2b. Prune dangling symlinks — removed/archived agents, commands, hooks, skills.
# (Without this, archived items leave broken symlinks that Claude Code tries to load.)
pruned=0
for d in agents commands hooks skills; do
  while IFS= read -r link; do
    [ -n "$link" ] || continue
    rm -f "$link" && pruned=$((pruned + 1))
  done < <(find "$GLOBAL/$d" -maxdepth 1 -type l ! -exec test -e {} \; -print 2>/dev/null)
done
echo "✓ pruned $pruned dangling symlink(s)"

# 3. Global CLAUDE.md — symlink to project's GLOBAL_CLAUDE.md so updates flow through
if [ -f "$KB/.claude/GLOBAL_CLAUDE.md" ]; then
  # Back up any existing real file before clobbering with symlink
  if [ -f "$GLOBAL/CLAUDE.md" ] && [ ! -L "$GLOBAL/CLAUDE.md" ]; then
    cp "$GLOBAL/CLAUDE.md" "$GLOBAL/CLAUDE.md.bak.$(date +%s)"
  fi
  ln -sfn "$KB/.claude/GLOBAL_CLAUDE.md" "$GLOBAL/CLAUDE.md"
  echo "✓ CLAUDE.md → $KB/.claude/GLOBAL_CLAUDE.md"
else
  echo "⚠ $KB/.claude/GLOBAL_CLAUDE.md missing. Skipping global CLAUDE.md link."
fi

# 4. Merge settings.json
SETTINGS="$GLOBAL/settings.json"
if [ ! -f "$SETTINGS" ]; then
  echo '{}' > "$SETTINGS"
fi
cp "$SETTINGS" "$SETTINGS.bak.$(date +%s)"
python3 - <<PY
import json
p = "$SETTINGS"
s = json.load(open(p))
s.setdefault('hooks', {})
hooks = {
  "SessionStart": [{"hooks": [{"type": "command", "command": "bash \$HOME/.claude/hooks/session-start.sh"}]}],
  "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "bash \$HOME/.claude/hooks/log-prompt.sh"}]}],
  "Stop": [{"hooks": [{"type": "command", "command": "bash \$HOME/.claude/hooks/log-stop.sh"}]}],
  "SessionEnd": [{"hooks": [{"type": "command", "command": "bash \$HOME/.claude/hooks/session-end.sh"}]}],
  "PreCompact": [{"hooks": [{"type": "command", "command": "bash \$HOME/.claude/hooks/pre-compact.sh"}]}],
  "PreToolUse": [{"matcher": "Write|Edit|MultiEdit", "hooks": [{"type": "command", "command": "bash \$HOME/.claude/hooks/profile-guard.sh"}]}]
}
s['hooks'] = hooks
s['statusLine'] = {
  "type": "command",
  "command": "bash \$HOME/claude-kb-os/scripts/statusline.sh",
  "padding": 0
}
allow = s.setdefault('permissions', {}).setdefault('allow', [])
adds = [
  "Bash(bash \$HOME/claude-kb-os/scripts/*:*)",
  "Bash(python3 \$HOME/claude-kb-os/scripts/*:*)",
]
for a in adds:
  if a not in allow:
    allow.append(a)
json.dump(s, open(p, 'w'), indent=2)
print('✓ wrote', p)
PY

# 5. Suggest zshrc addition (don't auto-write)
if ! grep -q "KB_ROOT" "$HOME/.zshrc" 2>/dev/null; then
  cat <<EOFMSG

🔧 To make scripts work from any directory, add this to ~/.zshrc:

  export KB_ROOT="$KB"
  [ -f "\$KB_ROOT/scripts/shell-init.sh" ] && source "\$KB_ROOT/scripts/shell-init.sh"

Then:  exec zsh

EOFMSG
fi

echo "✓ global install complete. Open Claude Code in any dir and use /commands."
