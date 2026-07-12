# launchd jobs (proactivity layer — roadmap Phase 2)

macOS-native scheduled jobs. Install once: `bash scripts/cron/install_crons.sh`
(remove: `--uninstall`). Verify: `launchctl list | grep com.kbos` or `/doctor`.

## Jobs

| Plist | What | When | Engine |
|---|---|---|---|
| `com.kbos.kb-nightly-lint.plist` | KB health report → `kb/inbox/health-report.md` (rolling) | daily 23:45 | Python, no LLM |
| `com.kbos.kb-morning-brief.plist` | brief + notification → `kb/inbox/briefing.md` (rolling) | daily 07:30 | Python, no LLM |
| `com.kbos.kb-weekly-synthesis.plist` | connection note → `kb/inbox/synthesis-DATE.md` | Sun 18:00 | `claude -p` (sonnet) |
| `com.kbos.kb-watch-topics.plist` | topic deltas → `kb/inbox/watch-<slug>-DATE.md` (config: `kb/state/watches.md`) | Sat 10:00 | `claude -p` (sonnet + web) |

**Write policy (reversibility guard):** jobs only create files under `kb/inbox/`
(local-only) and append logs under `kb/sessions/`. Nothing autonomous touches
existing notes — the user promotes keepers via `/process-inbox`. Enforced two ways:
the `--allowedTools` list passed to `claude -p` scopes `Write` to
`Write(kb/inbox/**)`, and the prompt-text HARD RULES repeat the constraint.

**Hook guard:** headless cron runs (`scripts/cron/run_headless.sh`) set
`KB_CRON=1` before invoking `claude -p`, so the global session hooks
(`log-prompt.sh`, `log-stop.sh`, `session-end.sh` — logging + distill) skip
these runs instead of clobbering `kb/state/` with cron activity. Any future
automation that shells out to `claude -p`/`claude -c` should set `KB_CRON=1`
the same way.

## Test a job on-demand
```bash
launchctl start com.kbos.kb-nightly-lint
tail kb/sessions/.launchd-nightly-lint.log
```

Retired 2026-07-11: `com.kbos.kb-sync.plist` (dead `pan` CLI; auto-commit hook +
manual `/sync` superseded it), `com.kbos.weekly-summary.plist` (→ weekly synthesis).

## Why NOT a real daemon?
- launchd is the daemon — it's macOS's job scheduler. No need to write your own.
- Claude Code is on-demand. A long-running daemon would just consume RAM doing nothing.
- The only periodic needs (git auto-sync, weekly summary) fit launchd perfectly.
- For watch-folder use cases (auto-ingest ~/Downloads/*.pdf), use `fswatch` + a launchd job — still no daemon-of-our-own.

## Tip: Watch ~/Downloads/research/ for new PDFs
```bash
brew install fswatch
# Create a script: scripts/watch_downloads.sh
#   fswatch -0 ~/Downloads/research | while read -d "" f; do
#     pan nb add "$f"
#   done
# Wrap it in a launchd plist with RunAtLoad=true and KeepAlive=true
```

## Path templating (starter build)
The shipped plists use `__KB_ROOT__` / `__HOME__` placeholders because launchd
cannot expand `$HOME`. `scripts/cron/install_crons.sh` renders the real paths
into `~/Library/LaunchAgents/` at install time — never `launchctl load` a plist
straight from `scripts/launchd/`.
