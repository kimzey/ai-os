#!/usr/bin/env bash
# `pan nb login` — one-shot NotebookLM setup.
# Installs library + Chromium + opens login flow + verifies.
# Idempotent: safe to re-run; skips steps already done.
set -uo pipefail

KB="${KB_ROOT:-$HOME/claude-kb-os}"

bold()  { printf "\033[1m%s\033[0m\n" "$*"; }
note()  { printf "  \033[2m%s\033[0m\n" "$*"; }
ok()    { printf "  \033[32m✓\033[0m %s\n" "$*"; }
step()  { printf "\n\033[36m▶\033[0m %s\n" "$*"; }
fail()  { printf "  \033[31m✗\033[0m %s\n" "$*"; }

bold "🔐 NotebookLM — one-shot setup"
note "This will: install library → install Chromium → open browser for Google sign-in → verify."
note "Press Ctrl-C at any step to bail; re-run safely."

# ── 1. Python check ─────────────────────────────────────────────────────────
step "Step 1/5 — Python 3.10+ check"
# Pick a working python3 — default may be a broken Homebrew bottle (e.g. 3.14 on macOS 26
# ships pyexpat linked to a system libexpat that is missing symbols). Probe candidates
# and prefer one whose stdlib actually loads.
PYTHON_BIN=""
for cand in \
  /opt/homebrew/opt/python@3.13/bin/python3 \
  /opt/homebrew/opt/python@3.12/bin/python3 \
  /opt/homebrew/opt/python@3.11/bin/python3 \
  python3.13 python3.12 python3.11 python3; do
  if command -v "$cand" >/dev/null 2>&1 && "$cand" -c 'import xmlrpc.client, ssl, ctypes' >/dev/null 2>&1; then
    PYTHON_BIN="$(command -v "$cand")"
    break
  fi
done
if [ -z "$PYTHON_BIN" ]; then
  fail "no working python3 found (stdlib import fails). Try: brew reinstall python@3.13"
  exit 1
fi
export PYTHON_BIN
pyv=$("$PYTHON_BIN" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
ok "python3 $pyv  ($PYTHON_BIN)"

# ── 2. Install library (prefer pipx) ────────────────────────────────────────
step "Step 2/5 — install notebooklm-py"
if "$PYTHON_BIN" -c "import notebooklm" 2>/dev/null; then
  ok "notebooklm-py already installed"
else
  if command -v pipx >/dev/null 2>&1; then
    note "using pipx (isolated install, python=$PYTHON_BIN)"
    pipx install --python "$PYTHON_BIN" "notebooklm-py[browser]" || {
      fail "pipx install failed — falling back to pip --user"
      "$PYTHON_BIN" -m pip install --user "notebooklm-py[browser]" || { fail "pip install failed"; exit 1; }
    }
  else
    note "pipx not found — using pip --user (consider: brew install pipx)"
    "$PYTHON_BIN" -m pip install --user "notebooklm-py[browser]" || { fail "pip install failed"; exit 1; }
  fi
  ok "notebooklm-py installed"
fi

# ── 3. Install Chromium for playwright ──────────────────────────────────────
step "Step 3/5 — install Chromium (Playwright)"
# If notebooklm-py was installed via pipx, use the venv's own python+playwright;
# otherwise fall back to the chosen system python.
PIPX_VENV_BIN="$HOME/.local/pipx/venvs/notebooklm-py/bin"
if [ -x "$PIPX_VENV_BIN/playwright" ] && [ -x "$PIPX_VENV_BIN/python" ]; then
  PW="$PIPX_VENV_BIN/playwright"
  PW_PY="$PIPX_VENV_BIN/python"
elif command -v playwright >/dev/null 2>&1 && "$PYTHON_BIN" -c "import playwright" 2>/dev/null; then
  PW=playwright
  PW_PY="$PYTHON_BIN"
elif "$PYTHON_BIN" -c "import playwright" 2>/dev/null; then
  PW="$PYTHON_BIN -m playwright"
  PW_PY="$PYTHON_BIN"
else
  fail "playwright not found after install. Try: pip install playwright"
  exit 1
fi

# Check if Chromium already installed
chrome_check=$("$PW_PY" -c "
from playwright.sync_api import sync_playwright
try:
    with sync_playwright() as p:
        import os
        path = p.chromium.executable_path
        print('yes' if path and os.path.exists(path) else 'no')
except Exception:
    print('no')
" 2>/dev/null)

if [ "$chrome_check" = "yes" ]; then
  ok "Chromium already installed"
else
  note "downloading Chromium (~170MB, takes 30-90s)..."
  $PW install chromium || { fail "chromium install failed"; exit 1; }
  ok "Chromium installed"
fi

# ── 4. Login ────────────────────────────────────────────────────────────────
step "Step 4/5 — Google login (browser will open)"
if ! command -v notebooklm >/dev/null 2>&1; then
  fail "'notebooklm' CLI not in PATH after install. Check pipx ensurepath or restart shell."
  exit 1
fi

# Check if already authenticated
auth_state=$(notebooklm auth check --json 2>/dev/null || echo '{}')
if echo "$auth_state" | grep -q '"status".*"ok"'; then
  ok "already authenticated — skipping login"
else
  note "opening Chromium for Google sign-in..."
  note "(if browser doesn't open, try: notebooklm login --browser msedge)"
  notebooklm login || {
    fail "login failed or cancelled"
    fail "manual alternatives:"
    fail "  notebooklm login --browser-cookies chrome     (reuse Chrome cookies)"
    fail "  notebooklm login --browser msedge             (use Edge instead)"
    exit 1
  }
  ok "login complete"
fi

# ── 5. Verify integration ───────────────────────────────────────────────────
step "Step 5/5 — verify"
if notebooklm auth check --test --json 2>&1 | grep -q '"status".*"ok"'; then
  ok "notebooklm auth check passed"
else
  fail "auth verification failed. Try: notebooklm logout && notebooklm login"
  exit 1
fi

# KB integration check
result=$("$PYTHON_BIN" "$KB/scripts/notebook_cli.py" check 2>&1)
if echo "$result" | grep -q '"ok": *true'; then
  ok "KB ↔ NotebookLM bridge healthy"
  nb_count=$(echo "$result" | grep -o '"count": *[0-9]*' | grep -o '[0-9]*' || echo 0)
  note "$nb_count notebook(s) in your NotebookLM account"
else
  fail "KB bridge check failed:"
  echo "$result" | sed 's/^/    /'
  exit 1
fi

echo
bold "🎉 NotebookLM ready"
note "Try:"
note "  pan nb add ~/Downloads/some-paper.pdf"
note "  pan nb ask 'what's the main argument?'"
note "  pan ingest <long-pdf>    # auto-routes to NotebookLM if large"
