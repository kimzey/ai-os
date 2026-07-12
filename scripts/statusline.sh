#!/usr/bin/env bash
# your statusline — model · repo:branch(dirty) · context gauge · cost · clock.
# Emoji-free, professional. Reads Claude Code JSON from stdin; degrades gracefully.
# Segments use the session's real cwd (from stdin), so repo/branch are correct
# in ANY project, not just the KB.
set -uo pipefail

INPUT=$(cat 2>/dev/null || true)

# --- One pass over stdin: model, context %, context bar, cost, cwd ---
# Output is TAB-delimited: MODEL \t CTXPCT \t CTXBAR \t COST \t CWD
PY=$(printf '%s' "$INPUT" | python3 -c '
import sys, json, os, glob, re

def emit(model="claude", pct="", bar="", cost="", cwd=""):
    # \x1f (unit separator) is non-whitespace, so bash read keeps empty fields.
    sys.stdout.write(chr(31).join([model, str(pct), bar, cost, cwd]))

try:
    d = json.load(sys.stdin)
except Exception:
    emit(); sys.exit(0)

# model: "Opus 4.8 (1M context)" -> "opus 4.8.1M"
disp = ((d.get("model") or {}).get("display_name") or "").strip()
onem = "1m" in disp.lower()
base = re.sub(r"\s*\(.*?\)\s*", " ", disp).strip()
model = base.lower() or "claude"
if onem and "1m" not in model:
    model += "·1M"  # middle-dot + 1M

# session cwd (so git reflects where the user actually is)
cwd = (d.get("workspace") or {}).get("current_dir") or d.get("cwd") or ""

# context-window usage from the latest main-chain assistant turn
limit = 1_000_000 if onem else 200_000
tp = d.get("transcript_path") or ""
if not tp or not os.path.exists(tp):
    sid = d.get("session_id") or ""
    if sid:
        hits = glob.glob(os.path.expanduser("~/.claude/projects/*/" + sid + ".jsonl"))
        tp = hits[0] if hits else ""
used = 0
if tp and os.path.exists(tp):
    try:
        with open(tp, errors="ignore") as f:
            for ln in f:
                if "\"usage\"" not in ln:
                    continue
                try:
                    o = json.loads(ln)
                except Exception:
                    continue
                if o.get("isSidechain") or o.get("type") != "assistant":
                    continue
                u = (o.get("message", {}) or {}).get("usage") or {}
                cur = ((u.get("input_tokens") or 0)
                       + (u.get("cache_creation_input_tokens") or 0)
                       + (u.get("cache_read_input_tokens") or 0))
                if cur > 0:
                    used = cur
    except Exception:
        pass

pct = ""
bar = ""
if used > 0 and limit > 0:
    p = used * 100.0 / limit
    pct = max(1, min(100, int(round(p))))
    cells = 6
    filled = max(0.0, min(1.0, p / 100.0)) * cells
    full = int(filled)
    eighths = " ▏▎▍▌▋▊▉█"  # 0..8 -> partial blocks
    parts = ["█"] * full
    if full < cells:
        idx = int(round((filled - full) * 8))
        if idx >= 8:
            parts.append("█"); full += 1
        elif idx > 0:
            parts.append(eighths[idx]); full += 1
        parts += ["░"] * (cells - full)  # light shade for the empty track
    bar = "".join(parts)[:cells]
    if len(bar) < cells:
        bar += "░" * (cells - len(bar))

cost = ""
try:
    c = (d.get("cost") or {}).get("total_cost_usd")
    if c is not None and float(c) > 0:
        cost = "$%.2f" % float(c)
except Exception:
    pass

emit(model, pct, bar, cost, cwd)
' 2>/dev/null)

IFS=$'\x1f' read -r MODEL CTX_PCT CTX_BAR COST CWD <<< "$PY"
[ -z "${MODEL:-}" ] && MODEL="claude"

# --- Work from the session's cwd so git reflects the active repo ---
[ -n "${CWD:-}" ] && [ -d "$CWD" ] && cd "$CWD" 2>/dev/null

# --- Repo / branch / dirty ---
REPO=""; BRANCH=""; DIRTY=""
GIT_TOP=$(git rev-parse --show-toplevel 2>/dev/null || true)
if [ -n "$GIT_TOP" ]; then
  REPO=$(basename "$GIT_TOP")
  BRANCH=$(git symbolic-ref --short HEAD 2>/dev/null || git rev-parse --short HEAD 2>/dev/null || true)
  [ -n "$(git status --porcelain 2>/dev/null)" ] && DIRTY="*"
else
  REPO=$(basename "${CWD:-$PWD}")
fi

NOW=$(date +%H:%M)

# --- Palette (256-color) ---
D=$'\033[2m'          # dim
WHT=$'\033[38;5;252m' # model (near-white title)
B=$'\033[38;5;75m'    # repo (blue)
M=$'\033[38;5;176m'   # branch (magenta)
Y=$'\033[38;5;221m'   # warn / dirty (yellow)
G=$'\033[38;5;114m'   # ok (green)
R=$'\033[38;5;203m'   # crit (red)
CST=$'\033[38;5;108m' # cost (muted green)
X=$'\033[0m'
SEP="${D} │ ${X}"

# --- Segments ---
SEG_MODEL="${WHT}${MODEL}${X}"

SEG_REPO="${B}${REPO}${X}"
[ -n "$BRANCH" ] && SEG_REPO="${SEG_REPO}  ${M}${BRANCH}${X}${Y}${DIRTY}${X}"

# Context gauge: bar + % colored by pressure (green < 60 < yellow < 85 < red).
if [ -n "${CTX_PCT:-}" ]; then
  if   [ "$CTX_PCT" -ge 85 ]; then CC="$R"
  elif [ "$CTX_PCT" -ge 60 ]; then CC="$Y"
  else                             CC="$G"; fi
  SEG_CTX="${D}ctx${X} ${CC}${CTX_BAR}${X} ${CC}${CTX_PCT}%${X}"
else
  SEG_CTX="${D}ctx ······${X}"
fi

SEG_COST=""
[ -n "${COST:-}" ] && SEG_COST="${CST}${COST}${X}"

SEG_TIME="${D}${NOW}${X}"

# --- Assemble ---
parts=("$SEG_MODEL" "$SEG_REPO" "$SEG_CTX")
[ -n "$SEG_COST" ] && parts+=("$SEG_COST")
parts+=("$SEG_TIME")

out=""
for i in "${!parts[@]}"; do
  if [ "$i" -eq 0 ]; then out="${parts[$i]}"; else out="${out}${SEP}${parts[$i]}"; fi
done

printf "%s" "$out"
