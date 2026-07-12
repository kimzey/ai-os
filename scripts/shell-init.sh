# claude-kb-os — shell init. Source this from ~/.zshrc to enable shortcuts everywhere.
#
# Add this line to ~/.zshrc:
#   export KB_ROOT="$HOME/claude-kb-os"
#   [ -f "$KB_ROOT/scripts/shell-init.sh" ] && source "$KB_ROOT/scripts/shell-init.sh"

export KB_ROOT="${KB_ROOT:-$HOME/claude-kb-os}"

# Quick aliases (richer commands available as /slash inside Claude Code)
alias kb='cd "$KB_ROOT"'
alias kbn='$KB_ROOT/scripts/new_session.sh && cd "$KB_ROOT"'
alias kbs='bash "$KB_ROOT/scripts/kb_fts.sh"'

# `note` from anywhere — quick capture without launching claude
note() {
  local txt="$*"
  if [ -z "$txt" ]; then
    echo "usage: note <text>" >&2
    return 1
  fi
  local today
  today=$(date +%Y-%m-%d)
  local file="$KB_ROOT/kb/inbox/$today.md"
  mkdir -p "$(dirname "$file")"
  [ -f "$file" ] || printf "# Inbox — %s\n" "$today" > "$file"
  printf -- "- [%s] %s\n" "$(date +%H:%M)" "$txt" >> "$file"
  echo "📥 $file"
}

# `ask` — launch claude from anywhere with KB context preloaded as system addition
ask() {
  (cd "$KB_ROOT" && claude "$@")
}
