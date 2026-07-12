---
description: Snapshot the KB to encrypted tarball — for safety / migration / before destructive ops
---

# /backup — KB Backup

Run `bash "$KB_ROOT/scripts/backup.sh"` (encrypted by default, asks for gpg passphrase; works from any dir).

## Use cases

- Before a major refactor (don't trust git alone)
- Before `/reindex` if you've manually edited INDEX.md
- Monthly safety net
- Migrating to a new machine

## Storage location

`~/Library/Backups/claude-kb-os/kb-<hostname>-<timestamp>.tar.gz.gpg`

## Subcommands

- (no flag) — encrypted backup, gpg passphrase prompted
- `--no-encrypt` — plain tarball (faster, less safe — only for trusted local backups)
- `--list` — show existing backups + sizes
- `--restore <file>` — restore from a backup (asks confirmation, moves current KB to `.before-restore-<ts>`)
- `--prune` — keep only last 14 backups

## Auto-rotation

Keeps last 14 backups by default. Older ones deleted on each new backup.

## What's excluded
- `.git/objects` and `.git/logs` (regen-able)
- `paste-cache`, `__pycache__`, `.DS_Store`
- `.venv`, `node_modules`

## Important

- **Encrypted backups need gpg installed.** `brew install gnupg` if missing — script falls back to plain with warning.
- **Don't commit the backup dir** — it's outside `$KB_ROOT`, in `~/Library/Backups/` for a reason.
- **Test restore once** — backups you've never restored are theoretical.
