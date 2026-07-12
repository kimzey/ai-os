#!/usr/bin/env bash
# Persistent task tracker across sessions.
# Storage: kb/tasks/active.md (active list) + kb/tasks/done.md (archive)
# Format: - [ ] (priority|created|due) task text  [#tag #tag2]
#         - [x] (priority|created|done) task text   ← when done
#
# Subcommands:
#   add <text> [--priority high|med|low] [--due YYYY-MM-DD] [--tags a,b]
#   list [open|done|today|all]
#   done <pattern>            (mark done by substring match)
#   drop <pattern>            (remove without archiving)
#   move-day                  (carry incomplete tasks marked 'M' from today to tomorrow's inbox)
#   note <pattern> <text>     (append note under task)
#   stats
set -uo pipefail

KB="${KB_ROOT:-$HOME/claude-kb-os}"
TASKS_DIR="$KB/kb/tasks"
ACTIVE="$TASKS_DIR/active.md"
DONE="$TASKS_DIR/done.md"

mkdir -p "$TASKS_DIR"
[ -f "$ACTIVE" ] || printf "# Active Tasks\n\n" > "$ACTIVE"
[ -f "$DONE" ] || printf "# Completed Tasks\n\n" > "$DONE"

cmd="${1:-list}"; shift 2>/dev/null || true

today=$(date +%Y-%m-%d)
tomorrow=$(date -v+1d +%Y-%m-%d 2>/dev/null || date -d 'tomorrow' +%Y-%m-%d)

case "$cmd" in
  add)
    text=""
    priority="med"
    due=""
    tags=""
    while [ $# -gt 0 ]; do
      case "$1" in
        --priority) priority="$2"; shift 2;;
        --due)      due="$2"; shift 2;;
        --tags)     tags="$2"; shift 2;;
        *) text="$text $1"; shift;;
      esac
    done
    text=$(echo "$text" | sed 's/^ *//;s/ *$//')
    if [ -z "$text" ]; then
      echo "usage: tasks.sh add <text> [--priority high|med|low] [--due YYYY-MM-DD] [--tags a,b]" >&2
      exit 1
    fi
    tagstr=""
    if [ -n "$tags" ]; then
      tagstr=" [$(echo "$tags" | sed 's/,/ #/g; s/^/#/')]"
    fi
    duestr=""
    [ -n "$due" ] && duestr=" due:$due"
    printf -- "- [ ] (%s|%s%s) %s%s\n" "$priority" "$today" "$duestr" "$text" "$tagstr" >> "$ACTIVE"
    echo "✓ added [$priority]: $text"
    ;;

  list)
    filter="${1:-open}"
    case "$filter" in
      open)
        grep -E "^- \[ \]" "$ACTIVE" 2>/dev/null || echo "(no open tasks)"
        ;;
      done)
        tail -n 50 "$DONE"
        ;;
      today)
        # tasks due today or earlier, or untagged
        awk -v today="$today" '
          /^- \[ \]/ {
            if (match($0, /due:[0-9-]+/)) {
              d = substr($0, RSTART+4, 10)
              if (d <= today) print $0
            } else {
              print $0
            }
          }
        ' "$ACTIVE"
        ;;
      all)
        echo "── ACTIVE ──"
        grep -E "^- \[" "$ACTIVE" 2>/dev/null || echo "(none)"
        echo "── DONE (last 20) ──"
        tail -n 20 "$DONE"
        ;;
      *)
        echo "usage: tasks.sh list [open|done|today|all]" >&2; exit 1;;
    esac
    ;;

  done)
    pat="$*"
    [ -z "$pat" ] && { echo "usage: tasks.sh done <pattern>" >&2; exit 1; }
    # Find matching active task, move to done with date stamp
    match=$(grep -nE "^- \[ \].*$pat" "$ACTIVE" | head -1 || true)
    if [ -z "$match" ]; then
      echo "✗ no match: $pat" >&2; exit 1
    fi
    lineno=$(echo "$match" | cut -d: -f1)
    line=$(echo "$match" | cut -d: -f2-)
    # Mark done
    new=$(echo "$line" | sed "s/^- \[ \]/- [x]/; s/) /|done:$today) /")
    # Remove from active
    sed -i.bak "${lineno}d" "$ACTIVE" && rm -f "$ACTIVE.bak"
    # Append to done
    printf "%s\n" "$new" >> "$DONE"
    echo "✓ done: $(echo "$line" | sed 's/^- \[ \] ([^)]*) //; s/ \[.*//')"
    ;;

  drop)
    pat="$*"
    [ -z "$pat" ] && { echo "usage: tasks.sh drop <pattern>" >&2; exit 1; }
    match=$(grep -nE "^- \[ \].*$pat" "$ACTIVE" | head -1 || true)
    if [ -z "$match" ]; then echo "✗ no match: $pat" >&2; exit 1; fi
    lineno=$(echo "$match" | cut -d: -f1)
    line=$(echo "$match" | cut -d: -f2-)
    sed -i.bak "${lineno}d" "$ACTIVE" && rm -f "$ACTIVE.bak"
    echo "🗑  dropped: $(echo "$line" | sed 's/^- \[ \] ([^)]*) //; s/ \[.*//')"
    ;;

  move-day)
    # Roll tasks created on earlier days to today's inbox as bullets
    # Doesn't remove from active list — just surfaces them in inbox
    inbox="$KB/kb/inbox/$today.md"
    mkdir -p "$(dirname "$inbox")"
    [ -f "$inbox" ] || printf "# Inbox — %s\n" "$today" > "$inbox"
    count=0
    {
      printf "\n## Tasks rolled to %s\n" "$today"
      while IFS= read -r line; do
        text=$(echo "$line" | sed 's/^- \[ \] ([^)]*) //')
        printf -- "- [ ] %s\n" "$text"
        count=$((count+1))
      done < <(grep -E "^- \[ \]" "$ACTIVE" 2>/dev/null)
    } >> "$inbox"
    echo "↪ surfaced $count open task(s) in $inbox"
    ;;

  note)
    pat="$1"; shift 2>/dev/null || true
    note="$*"
    [ -z "$pat" ] || [ -z "$note" ] && { echo "usage: tasks.sh note <pattern> <text>" >&2; exit 1; }
    match=$(grep -nE "^- \[ \].*$pat" "$ACTIVE" | head -1 || true)
    if [ -z "$match" ]; then echo "✗ no match: $pat" >&2; exit 1; fi
    lineno=$(echo "$match" | cut -d: -f1)
    insertat=$((lineno + 1))
    sed -i.bak "${insertat}i\\
  - 📝 ${note} _($today)_
" "$ACTIVE" && rm -f "$ACTIVE.bak"
    echo "✎ noted"
    ;;

  stats)
    open=$(grep -cE "^- \[ \]" "$ACTIVE" 2>/dev/null | tr -d '\n ' || echo 0)
    closed=$(grep -cE "^- \[x\]" "$DONE" 2>/dev/null | tr -d '\n ' || echo 0)
    high=$(grep -cE "^- \[ \] \(high\|" "$ACTIVE" 2>/dev/null | tr -d '\n ' || echo 0)
    overdue=$(awk -v today="$today" '/^- \[ \].*due:[0-9-]+/ {
      if (match($0, /due:[0-9-]+/)) {
        d = substr($0, RSTART+4, 10)
        if (d < today) c++
      }
    } END {print c+0}' "$ACTIVE" | tr -d '\n ')
    : "${open:=0}" "${closed:=0}" "${high:=0}" "${overdue:=0}"
    printf "📋 Tasks: %d open (%d high, %d overdue), %d completed\n" "$open" "$high" "$overdue" "$closed"
    ;;

  help|-h|--help|"")
    cat <<EOF
tasks.sh — persistent task tracker

  add <text> [--priority high|med|low] [--due YYYY-MM-DD] [--tags a,b]
  list [open|done|today|all]
  done <pattern>
  drop <pattern>
  note <pattern> <text>
  move-day            (surface open tasks in today's inbox)
  stats

Storage: $TASKS_DIR
EOF
    ;;

  *)
    echo "unknown: $cmd" >&2; exit 1;;
esac
