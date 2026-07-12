#!/usr/bin/env bash
# Auto-commit machine-maintained KB state (SessionEnd, after distill+reindex).
# Scoped to regenerated paths only — commits with an explicit pathspec so any
# unrelated changes the user has staged are never swept into the chore commit.
# Never pushes (that's /sync). Never fails the hook.
set -uo pipefail

KB="${KB_ROOT:-$HOME/claude-kb-os}"
cd "$KB" 2>/dev/null || exit 0
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0
# Don't touch git mid-rebase/merge
[ -d .git/rebase-merge ] || [ -d .git/rebase-apply ] || [ -f .git/MERGE_HEAD ] && exit 0

paths=(kb/INDEX.md kb/MAPS kb/state kb/decisions/_candidates.md)
# Stage per-path: a single atomic add would stage NOTHING if any one pathspec
# no longer matches (e.g. a file gets renamed), silently skipping the rest.
for p in "${paths[@]}"; do git add -- "$p" 2>/dev/null || true; done
# Only pathspecs git actually knows about — a missing target must not
# abort the commit for the rest (git add/commit hard-fail on unmatched pathspecs).
present=()
for p in "${paths[@]}"; do
  [ -n "$(git ls-files -- "$p" | head -n 1)" ] && present+=("$p")
done
[ "${#present[@]}" -eq 0 ] && exit 0
git diff --cached --quiet -- "${present[@]}" && exit 0
git commit --no-verify -m "chore(state): auto-distill $(date '+%Y-%m-%d %H:%M')" \
  -- "${present[@]}" >/dev/null 2>&1 || true
