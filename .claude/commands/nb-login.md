---
description: One-shot NotebookLM setup — install library + Chromium + Google sign-in + verify
---

# /nb-login — NotebookLM One-Shot Setup

Run `bash "$KB_ROOT/scripts/nb_login.sh"` via the Bash tool (works from any dir).

**What this does (5 steps):**
1. Verify Python 3.10+
2. Install `notebooklm-py[browser]` (via pipx if available, else pip --user)
3. Install Chromium for Playwright (~170MB)
4. Open browser for Google sign-in (`notebooklm login`)
5. Verify auth + KB integration

**Important caveat:** Step 4 opens a real Chromium window — the user needs to interact (Google sign-in). This is interactive, not headless. The script will prompt if browser doesn't open.

After running, if successful, suggest:
- `/notebook-add ~/Downloads/some-paper.pdf`
- `/notebook-ask "..."`
- `/deep-doc <topic>` for the full research→doc loop
- JSON auth readout: `python3 $KB_ROOT/scripts/notebook_cli.py check`
