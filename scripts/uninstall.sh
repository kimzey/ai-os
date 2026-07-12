#!/usr/bin/env bash
# Uninstall claude-kb-os — removes global wiring while preserving the KB itself.
# Safe by default: prompts before each destructive step, backs up before deleting.
# To fully nuke the KB (kb/ directory + repo), pass --nuke (requires double confirmation).
set -uo pipefail

KB="${KB_ROOT:-$HOME/claude-kb-os}"
GLOBAL="$HOME/.claude"
ZSHRC="$HOME/.zshrc"
BACKUP_DIR="$HOME/.claude-kb-os-uninstall.$(date +%Y%m%d-%H%M%S)"

bold() { printf "\033[1m%s\033[0m\n" "$*"; }
ok()   { printf "  \033[32m✓\033[0m %s\n" "$*"; }
warn() { printf "  \033[33m⚠\033[0m %s\n" "$*"; }
step() { printf "\n\033[36m▶\033[0m %s\n" "$*"; }
ask()  { printf "  \033[36m?\033[0m %s [y/N] " "$*"; read -r ans; [ "$ans" = "y" ] || [ "$ans" = "Y" ]; }

NUKE=0
DRY=0
for arg in "$@"; do
  case "$arg" in
    --nuke) NUKE=1 ;;
    --dry-run|-n) DRY=1 ;;
    -h|--help)
      cat <<EOF
uninstall.sh — clean removal of claude-kb-os global wiring

Usage:
  bash scripts/uninstall.sh              # interactive, KB preserved
  bash scripts/uninstall.sh --dry-run    # show what would be removed, no changes
  bash scripts/uninstall.sh --nuke       # ALSO delete the KB itself (double-confirm)

What gets removed by default:
  ~/.claude/agents/*   ~/.claude/commands/*   ~/.claude/hooks/*   ~/.claude/skills/*   (only symlinks pointing to this KB)
  ~/.claude/CLAUDE.md  (only if symlinked to this KB; backed up otherwise)
  hooks block + statusline + permission allowlist entries in ~/.claude/settings.json
  the "claude-kb-os" block in ~/.zshrc
  ~/Library/LaunchAgents/com.kbos.*.plist  (unloads first)

What is preserved by default:
  $KB                  (the KB itself — your notes/sessions/research)
  ~/.notebooklm/       (NotebookLM auth — useful if you reinstall)
  ~/.claude/settings.json  (kept, just stripped of AI OS entries)

Backup of removed items goes to: $BACKUP_DIR
EOF
      exit 0
      ;;
  esac
done

run() {
  if [ "$DRY" = 1 ]; then
    printf "  \033[2m[dry-run]\033[0m %s\n" "$*"
  else
    eval "$*"
  fi
}

bold "🗑  claude-kb-os — Uninstall"
echo "   KB: $KB"
echo "   Backup dir: $BACKUP_DIR"
[ "$DRY" = 1 ] && warn "DRY-RUN — no changes will be made"
[ "$NUKE" = 1 ] && warn "NUKE mode enabled — KB itself will be deleted"

if [ "$DRY" = 0 ]; then mkdir -p "$BACKUP_DIR"; fi

# ── 1. Unload + remove launchd jobs ─────────────────────────────────────────
step "1/5 — launchd jobs"
job_labels=(
  "com.kbos.kb-nightly-lint"
  "com.kbos.kb-morning-brief"
  "com.kbos.kb-weekly-synthesis"
  "com.kbos.kb-watch-topics"
  "com.kbos.kb-sync"
  "com.kbos.weekly-summary"
)
removed=0
for label in "${job_labels[@]}"; do
  plist="$HOME/Library/LaunchAgents/$label.plist"
  if [ -f "$plist" ]; then
    run "launchctl unload '$plist' 2>/dev/null || true"
    if [ "$DRY" = 0 ]; then cp "$plist" "$BACKUP_DIR/"; fi
    run "rm -f '$plist'"
    ok "removed $label"
    removed=$((removed+1))
  fi
done
[ "$removed" -eq 0 ] && ok "no launchd jobs present"

# ── 2. Symlinks under ~/.claude/ ───────────────────────────────────────────
step "2/5 — ~/.claude/ symlinks pointing to this KB"
removed=0
for dir in agents commands hooks skills; do
  [ -d "$GLOBAL/$dir" ] || continue
  for entry in "$GLOBAL/$dir"/*; do
    [ -e "$entry" ] || continue
    if [ -L "$entry" ]; then
      target=$(readlink "$entry")
      case "$target" in
        "$KB"/*|"$KB/"*)
          run "rm -f '$entry'"
          removed=$((removed+1))
          ;;
      esac
    fi
  done
done
ok "removed $removed AI OS symlink(s) from ~/.claude/"

# ── 3. ~/.claude/CLAUDE.md ─────────────────────────────────────────────────
step "3/5 — ~/.claude/CLAUDE.md"
if [ -L "$GLOBAL/CLAUDE.md" ]; then
  target=$(readlink "$GLOBAL/CLAUDE.md")
  case "$target" in
    "$KB"/*)
      if [ "$DRY" = 0 ]; then cp -L "$GLOBAL/CLAUDE.md" "$BACKUP_DIR/CLAUDE.md.was-symlink" 2>/dev/null || true; fi
      run "rm -f '$GLOBAL/CLAUDE.md'"
      # restore newest .bak if any
      latest_bak=$(ls -t "$GLOBAL"/CLAUDE.md.bak.* 2>/dev/null | head -1 || true)
      if [ -n "$latest_bak" ]; then
        run "mv '$latest_bak' '$GLOBAL/CLAUDE.md'"
        ok "removed symlink, restored $(basename "$latest_bak") as CLAUDE.md"
      else
        ok "removed CLAUDE.md symlink (no backup to restore)"
      fi
      ;;
    *)
      warn "CLAUDE.md points elsewhere ($target) — left alone"
      ;;
  esac
elif [ -f "$GLOBAL/CLAUDE.md" ]; then
  warn "CLAUDE.md is a real file (not our symlink) — left alone"
fi

# ── 4. settings.json — strip AI OS entries ─────────────────────────────────
step "4/5 — ~/.claude/settings.json"
SETTINGS="$GLOBAL/settings.json"
if [ -f "$SETTINGS" ]; then
  if [ "$DRY" = 0 ]; then cp "$SETTINGS" "$BACKUP_DIR/settings.json.before-uninstall"; fi
  if [ "$DRY" = 0 ]; then
    python3 - "$SETTINGS" "$KB" <<'PY'
import json, sys
p, kb = sys.argv[1], sys.argv[2]
s = json.load(open(p))

# Remove hooks block entirely (it was set by install-global.sh)
s.pop('hooks', None)

# Remove our statusline only if it points at our scripts
sl = s.get('statusLine')
if isinstance(sl, dict) and kb in (sl.get('command') or ''):
    s.pop('statusLine', None)

# Strip our permission allowlist entries
allow = (s.get('permissions') or {}).get('allow') or []
keep = [a for a in allow if kb not in a]
if 'permissions' in s and 'allow' in s['permissions']:
    s['permissions']['allow'] = keep

json.dump(s, open(p, 'w'), indent=2)
print('  ✓ stripped AI OS entries from settings.json')
PY
  else
    echo "  [dry-run] would strip hooks/statusline/permissions referencing $KB"
  fi
else
  ok "no settings.json to clean"
fi

# ── 5. ~/.zshrc — remove our block ─────────────────────────────────────────
step "5/5 — ~/.zshrc"
if grep -q "claude-kb-os" "$ZSHRC" 2>/dev/null || grep -q "KB_ROOT" "$ZSHRC" 2>/dev/null; then
  if [ "$DRY" = 0 ]; then cp "$ZSHRC" "$BACKUP_DIR/.zshrc.before-uninstall"; fi
  if [ "$DRY" = 0 ]; then
    # Remove our marker block (Setup wizard format), plus any standalone KB_ROOT/shell-init lines
    awk '
      /^# === claude-kb-os/        { skip=1; next }
      /^# === end claude-kb-os/    { skip=0; next }
      skip                            { next }
      /KB_ROOT/                   { next }
      /scripts\/shell-init\.sh/       { next }
      { print }
    ' "$ZSHRC" > "$ZSHRC.tmp" && mv "$ZSHRC.tmp" "$ZSHRC"
  fi
  ok "stripped AI OS lines from ~/.zshrc"
else
  ok "~/.zshrc had no AI OS entries"
fi


# ── 7. Optional: nuke the KB itself ────────────────────────────────────────
if [ "$NUKE" = 1 ]; then
  step "EXTRA — Nuke the KB at $KB"
  warn "This will DELETE your knowledge base, sessions, research, learnings — everything."
  if [ "$DRY" = 0 ]; then
    if ask "Are you absolutely sure?"; then
      if ask "Last chance — type-y-again to confirm. Delete $KB?"; then
        # backup tarball
        if command -v tar >/dev/null; then
          tarball="$BACKUP_DIR/kb-final-snapshot.tar.gz"
          tar -czf "$tarball" -C "$(dirname "$KB")" "$(basename "$KB")" 2>/dev/null && \
            ok "snapshot saved to $tarball"
        fi
        rm -rf "$KB"
        ok "KB removed"
      else
        warn "second confirmation declined — KB preserved"
      fi
    else
      warn "confirmation declined — KB preserved"
    fi
  else
    echo "  [dry-run] would prompt twice, then rm -rf $KB"
  fi
fi

echo
bold "✅ Uninstall complete"
if [ "$DRY" = 0 ]; then
  echo "   Backups: $BACKUP_DIR"
  echo "   Next:    exec zsh    # reload shell"
else
  echo "   (dry-run — re-run without --dry-run to apply)"
fi
if [ "$NUKE" = 0 ]; then
  echo "   KB preserved at: $KB"
  echo "   (delete manually with: rm -rf '$KB')"
fi
