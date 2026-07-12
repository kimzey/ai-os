---
name: kb-capture
description: Quick-capture workflow. Trigger when the user says "save this", "เก็บไว้", "note that", "remember", "เก็บ", "เซฟ", "บันทึก" — captures a one-liner to today's inbox without asking permission. Also triggers when they paste a link or quote and want it remembered.
---

# Capture Skill

When the user asks to save / note / remember something casual, append it to today's inbox at `$KB_ROOT/kb/inbox/YYYY-MM-DD.md` (default `$HOME/claude-kb-os/kb/inbox/`).

## Procedure
1. Resolve `KB="${KB_ROOT:-$HOME/claude-kb-os}"`.
2. `TODAY=$(date +%Y-%m-%d)`. Ensure `$KB/kb/inbox/$TODAY.md` exists (create with `# Inbox — $TODAY` header if missing).
3. Append one line: `- [HH:MM] <captured text>`.
4. Reply with ONE line: `📥 $KB/kb/inbox/$TODAY.md`. No other output.

## What counts as "capture"
- Random thought: "note: try Qdrant 2.0 next sprint"
- A link with context: "save this: https://...   for the RAG comparison"
- A quote: "remember: 'idempotency keys are not optional'"
- An idea: "เก็บไว้ — ลองทำ home server แบบ Talos แทน k3s"

## What is NOT capture (don't fire here)
- Explicit `/note` slash command — handled by the command itself
- A full conversation — that auto-logs via hooks
- A code edit — use Write/Edit

## Faster than Claude: the `note` shell function
If the user is at a terminal, the `note "<text>"` shell function (from `scripts/shell-init.sh`) does the same thing and bypasses Claude entirely. This skill is for capture mid-Claude-session.

## Bilingual triggers
Both work:
- EN: "save this", "remember", "note that", "log this"
- TH: "เก็บไว้", "เก็บที", "บันทึก", "เซฟ", "จำไว้"
