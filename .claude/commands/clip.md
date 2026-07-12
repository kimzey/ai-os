---
description: Capture current clipboard contents into the KB
---

Run `bash $KB_ROOT/scripts/clip.sh $ARGUMENTS`.

Auto-routes by content:
- URL (single-line, ≤5 words) → ingest as research/notebook
- Short text (≤80 words) → kb/inbox/<today>.md
- Long text → ingest as research with full extraction

Flags:
- `--inbox` / `--research` / `--url` — force destination
- `--tags a,b` — add tags (passed to ingest)
- `--title "T"` — title override (for research)

Reads from pbpaste (macOS) / xclip (X11) / wl-paste (Wayland).
