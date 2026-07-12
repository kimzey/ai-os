#!/usr/bin/env bash
# kb_fts — fast full-text search across the KB with snippet previews.
# Uses ripgrep if available, falls back to grep. Groups hits by file and shows
# 1 line of context above/below each match. Path filters via --in <subdir>.
# Case-insensitive and kb/archive/-excluded by default; ranked summary at the end.
#
# Usage:
#   kb_fts.sh <pattern>                    # search everywhere (case-insensitive)
#   kb_fts.sh -s <pattern>                 # case-sensitive
#   kb_fts.sh --archive <pattern>          # include kb/archive/ (excluded by default)
#   kb_fts.sh --in research <pattern>      # only kb/research/
#   kb_fts.sh --tag golang <pattern>       # only files tagged golang in frontmatter
#   kb_fts.sh --files-only <pattern>       # filenames only
#   kb_fts.sh --json <pattern>             # ripgrep JSON output (machine-readable)
set -euo pipefail

KB_ROOT="${KB_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$KB_ROOT" || exit 1

# defaults
case_flag="-i"
in_dir=""
tag_filter=""
files_only=""
as_json=""
include_archive=""
extra_args=()

while [ $# -gt 0 ]; do
  case "$1" in
    -i|--ignore-case)   case_flag="-i"; shift ;;
    -s|--case-sensitive) case_flag=""; shift ;;
    --archive)          include_archive="1"; shift ;;
    --in)               in_dir="$2"; shift 2 ;;
    --tag)              tag_filter="$2"; shift 2 ;;
    --files-only|-l)    files_only="1"; shift ;;
    --json)             as_json="1"; shift ;;
    -h|--help)
      # print the header comment block (stops at the first non-# line)
      awk 'NR > 1 { if (!/^#/) exit; sub(/^# ?/, ""); print }' "$0"
      exit 0
      ;;
    --)                 shift; extra_args+=("$@"); break ;;
    *)                  extra_args+=("$1"); shift ;;
  esac
done

if [ "${#extra_args[@]}" -eq 0 ]; then
  echo "usage: kb_fts.sh [-s] [--archive] [--in <subdir>] [--tag <tag>] [--files-only] [--json] <pattern>" >&2
  exit 1
fi
pattern="${extra_args[*]}"

# pick engine
if command -v rg >/dev/null 2>&1; then
  engine="rg"
else
  engine="grep"
fi

# determine search paths
search_root="kb"
if [ -n "$in_dir" ]; then
  candidate="kb/$in_dir"
  if [ -d "$candidate" ]; then
    search_root="$candidate"
    case "$in_dir" in archive|archive/*) include_archive="1" ;; esac
  else
    echo "✗ --in: directory not found: $candidate" >&2
    exit 2
  fi
fi

# Pre-filter by tag using ripgrep on frontmatter, then pass file list to main search
file_list=""
if [ -n "$tag_filter" ]; then
  # find .md files whose frontmatter mentions the tag
  if [ "$engine" = "rg" ]; then
    # --no-ignore-vcs: kb/inbox/ + kb/sessions/ are gitignored (privacy from the
    # REMOTE, not from local search) — without this rg silently skips them.
    file_list=$(rg -l --no-ignore-vcs "tags:.*\b${tag_filter}\b" --type md "$search_root" 2>/dev/null || true)
  else
    file_list=$(grep -rl "tags:.*\b${tag_filter}\b" --include='*.md' "$search_root" 2>/dev/null || true)
  fi
  if [ -z "$include_archive" ] && [ -n "$file_list" ]; then
    file_list=$(printf '%s\n' "$file_list" | grep -v '^kb/archive/' || true)
  fi
  if [ -z "$file_list" ]; then
    echo "(no files tagged: $tag_filter)"
    exit 0
  fi
fi

run_rg() {
  local args=(--no-heading --color always -nC1 --type md)
  [ -n "$files_only" ] && args=(-l --type md)
  [ -n "$as_json" ] && args=(--json --type md)
  [ -n "$case_flag" ] && args+=(-i)
  # kb/inbox/ + kb/sessions/ are gitignored (kept off the remote) but MUST be
  # searchable locally — they're the captures /recall exists for.
  args+=(--no-ignore-vcs)
  [ -z "$include_archive" ] && args+=(-g '!kb/archive/**')
  if [ -n "$file_list" ]; then
    # shellcheck disable=SC2086
    echo "$file_list" | tr '\n' '\0' | xargs -0 rg "${args[@]}" -- "$pattern" 2>/dev/null || true
  else
    rg "${args[@]}" -- "$pattern" "$search_root" 2>/dev/null || true
  fi
}

run_grep() {
  local args=(-rn --include='*.md' --color=always -C1)
  [ -n "$files_only" ] && args=(-rl --include='*.md')
  [ -n "$case_flag" ] && args+=(-i)
  [ -z "$include_archive" ] && args+=(--exclude-dir=archive)
  if [ -n "$file_list" ]; then
    # shellcheck disable=SC2086
    echo "$file_list" | tr '\n' '\0' | xargs -0 grep "${args[@]}" -- "$pattern" 2>/dev/null || true
  else
    grep "${args[@]}" -- "$pattern" "$search_root" 2>/dev/null || true
  fi
}

if [ "$engine" = "rg" ]; then
  out=$(run_rg)
else
  out=$(run_grep)
fi

if [ -z "$out" ]; then
  echo "(no matches for: $pattern${in_dir:+  in $in_dir}${tag_filter:+  tag=$tag_filter})"
  exit 1
fi

echo "$out"

# Ranked summary (best-effort — strip ANSI, count hits per file, mtime shown)
if [ -z "$as_json" ] && [ -z "$files_only" ]; then
  set +o pipefail
  # LC_ALL=C: raw bytes so Thai filenames don't trip sed. Count ONLY match
  # lines (".md:N:") — context lines (".md-N-") would inflate counts ~3x.
  hit_files=$(printf '%s\n' "$out" \
    | LC_ALL=C sed -E $'s/\x1b\\[[0-9;]*[mK]//g' \
    | awk '{ p = match($0, /\.md:[0-9]+:/); if (p) print substr($0, 1, p + 2) }')
  n_files=$(printf '%s\n' "$hit_files" | sort -u | wc -l | tr -d ' ')
  echo ""
  echo "── ${n_files:-?} file(s) match: '$pattern' — top by hits ──"
  printf '%s\n' "$hit_files" | sort | uniq -c | sort -rn | head -5 \
    | while read -r cnt f; do
        [ -z "${f:-}" ] && continue
        mt=$(stat -f '%Sm' -t '%Y-%m-%d' "$f" 2>/dev/null || echo '?')
        echo "   ${cnt}x $f  ($mt)"
      done
  set -o pipefail
fi
