#!/usr/bin/env bash
# backup.sh — encrypted snapshot of the KB.
# Stores in ~/Library/Backups/claude-kb-os/ (macOS-conventional location).
# Format: .tar.gz.gpg (gpg symmetric) OR .tar.gz (if --no-encrypt).
# Rotation: keep last 14 by default.
set -uo pipefail

KB="${KB_ROOT:-$HOME/claude-kb-os}"
BACKUP_DIR="$HOME/Library/Backups/claude-kb-os"
KEEP=14

bold() { printf "\033[1m%s\033[0m\n" "$*"; }
ok()   { printf "  \033[32m✓\033[0m %s\n" "$*"; }
warn() { printf "  \033[33m⚠\033[0m %s\n" "$*"; }

mode="encrypted"
verb=0
list=0
restore=""
prune=0

while [ $# -gt 0 ]; do
  case "$1" in
    --no-encrypt) mode="plain"; shift;;
    --list)       list=1; shift;;
    --restore)    restore="$2"; shift 2;;
    --prune)      prune=1; shift;;
    -v|--verbose) verb=1; shift;;
    -h|--help)
      cat <<EOF
backup.sh — snapshot the KB

USAGE
  backup.sh                  # default: gpg-encrypted .tar.gz.gpg (asks for passphrase)
  backup.sh --no-encrypt     # plain .tar.gz (no passphrase prompt — less safe)
  backup.sh --list           # list existing backups (path + size + date)
  backup.sh --restore FILE   # restore from a backup file (asks for passphrase if encrypted)
  backup.sh --prune          # delete all but last $KEEP backups

LOCATION
  $BACKUP_DIR

NOTES
  Encrypted backups use gpg --symmetric (AES-256). Passphrase prompted on each run.
  Skips: .git, kb/sessions/* older than 90d, paste-cache, .DS_Store
EOF
      exit 0;;
    *) echo "unknown: $1" >&2; exit 1;;
  esac
done

mkdir -p "$BACKUP_DIR"
ts=$(date +%Y%m%d-%H%M%S)
hostname=$(hostname -s)
base="kb-${hostname}-${ts}"

if [ "$list" -eq 1 ]; then
  bold "📦 Backups in $BACKUP_DIR"
  ls -lh "$BACKUP_DIR"/kb-*.tar.gz* 2>/dev/null | awk '{print "  ", $9, $5, $6, $7, $8}'
  count=$(ls "$BACKUP_DIR"/kb-*.tar.gz* 2>/dev/null | wc -l | tr -d ' ')
  total=$(du -sh "$BACKUP_DIR" 2>/dev/null | cut -f1)
  echo "  Total: $count file(s), $total"
  exit 0
fi

if [ -n "$restore" ]; then
  if [ ! -f "$restore" ]; then
    if [ -f "$BACKUP_DIR/$restore" ]; then
      restore="$BACKUP_DIR/$restore"
    else
      echo "✗ not found: $restore" >&2; exit 1
    fi
  fi
  bold "♻  Restoring from $restore"
  read -r -p "This OVERWRITES $KB. Type 'yes' to continue: " confirm
  [ "$confirm" = "yes" ] || { echo "cancelled"; exit 1; }
  parent=$(dirname "$KB")
  base_name=$(basename "$KB")
  mv "$KB" "$KB.before-restore-$ts" || true
  case "$restore" in
    *.tar.gz.gpg)
      gpg --decrypt "$restore" | tar -xzf - -C "$parent"
      ;;
    *.tar.gz)
      tar -xzf "$restore" -C "$parent"
      ;;
    *) echo "✗ unsupported format: $restore" >&2; exit 1;;
  esac
  ok "restored. Previous KB saved to: $KB.before-restore-$ts"
  exit 0
fi

if [ "$prune" -eq 1 ]; then
  bold "🧹 Pruning — keeping last $KEEP backups"
  ls -1t "$BACKUP_DIR"/kb-*.tar.gz* 2>/dev/null | tail -n +$((KEEP+1)) | while read -r old; do
    rm -f "$old" && echo "  deleted: $(basename "$old")"
  done
  exit 0
fi

# Default: snapshot
bold "📦 Backing up $KB"
cd "$(dirname "$KB")"

EXCLUDES=(
  --exclude='.git/objects'
  --exclude='.git/logs'
  --exclude='paste-cache'
  --exclude='.DS_Store'
  --exclude='__pycache__'
  --exclude='*.pyc'
  --exclude='.venv'
  --exclude='node_modules'
)

tarball="$BACKUP_DIR/$base.tar.gz"
if [ "$mode" = "encrypted" ]; then
  if ! command -v gpg >/dev/null 2>&1; then
    warn "gpg not found — falling back to plain (install: brew install gnupg)"
    mode="plain"
  fi
fi

# Get size estimate first
kb_size=$(du -sh "$KB" 2>/dev/null | cut -f1)
echo "  source size: $kb_size"

if [ "$mode" = "encrypted" ]; then
  tar -czf - "${EXCLUDES[@]}" "$(basename "$KB")" 2>/dev/null \
    | gpg --symmetric --cipher-algo AES256 -o "$tarball.gpg" \
    || { echo "✗ backup failed"; exit 1; }
  ok "encrypted: $tarball.gpg"
  size=$(du -h "$tarball.gpg" | cut -f1)
  ok "size: $size"
else
  tar -czf "$tarball" "${EXCLUDES[@]}" "$(basename "$KB")" 2>/dev/null \
    || { echo "✗ backup failed"; exit 1; }
  ok "plain:     $tarball"
  size=$(du -h "$tarball" | cut -f1)
  ok "size: $size"
fi

# Auto-prune
total=$(ls -1 "$BACKUP_DIR"/kb-*.tar.gz* 2>/dev/null | wc -l | tr -d ' ')
if [ "$total" -gt "$KEEP" ]; then
  ls -1t "$BACKUP_DIR"/kb-*.tar.gz* | tail -n +$((KEEP+1)) | while read -r old; do
    rm -f "$old"
  done
  ok "auto-pruned to last $KEEP"
fi
