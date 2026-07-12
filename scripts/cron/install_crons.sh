#!/usr/bin/env bash
# Install (default) or remove (--uninstall) your KB launchd jobs.
# Idempotent: unload-before-load so re-runs refresh cleanly.
#
# Staged rollout: pass job names (full or short, e.g. "nightly-lint") to limit
# the action to those jobs. No names = all 4.
#   install_crons.sh nightly-lint morning-brief     # the 2 pure-Python jobs
#   install_crons.sh                                # everything
#   install_crons.sh --uninstall [names...]
set -uo pipefail

KB="${KB_ROOT:-$HOME/claude-kb-os}"
LA="$HOME/Library/LaunchAgents"
ALL_JOBS=(com.kbos.kb-nightly-lint com.kbos.kb-morning-brief com.kbos.kb-weekly-synthesis com.kbos.kb-watch-topics)

action="install"
if [ "${1:-}" = "--uninstall" ]; then
  action="uninstall"
  shift
fi

JOBS=()
if [ $# -gt 0 ]; then
  for want in "$@"; do
    case "$want" in
      --*) echo "options must come before job names: $want" >&2; exit 1 ;;
    esac
    matched=""
    for j in "${ALL_JOBS[@]}"; do
      # exact full name or exact short name (com.kbos.kb- prefix optional)
      case "$j" in "$want"|"com.kbos.kb-$want") JOBS+=("$j"); matched=1 ;; esac
    done
    if [ -z "$matched" ]; then
      echo "unknown job: $want (choose from: ${ALL_JOBS[*]})" >&2
      exit 1
    fi
  done
else
  JOBS=("${ALL_JOBS[@]}")
fi

mkdir -p "$LA"
for j in "${JOBS[@]}"; do
  if [ "$action" = "uninstall" ]; then
    launchctl unload "$LA/$j.plist" 2>/dev/null || true
    rm -f "$LA/$j.plist"
    echo "removed  $j"
  else
    launchctl unload "$LA/$j.plist" 2>/dev/null || true
    sed -e "s|__KB_ROOT__|$KB|g" -e "s|__HOME__|$HOME|g" "$KB/scripts/launchd/$j.plist" > "$LA/$j.plist"
    launchctl load "$LA/$j.plist" 2>/dev/null && echo "loaded   $j" || echo "FAILED   $j"
  fi
done
echo "---"
launchctl list 2>/dev/null | grep com.kbos || echo "(no com.kbos jobs loaded)"
