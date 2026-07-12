# kb/state/ — Working Memory

This is the layer that makes the AI **know where you left off** and **continue past work** without re-explaining. Memory here is push-based: SessionStart injects it into context before you type anything.

## Files
| File | What | Maintained by |
|---|---|---|
| `now.md` | Current focus project + next action + recently-active list | `distill_session.py`, `/wrap`, `/continue` |
| `last-session.md` | Rolling digest of the most recent session | `distill_session.py`, `/wrap` |
| `projects/<slug>.md` | Per-project memory: goal, where-left-off, next action, key decisions, recent activity | `distill_session.py`, `/wrap`, you |
| `wrap-archive.md` | Older `/wrap` blocks rolled out of `last-session.md` | `distill_session.py` |
| `watches.md` | Standing research watches (hand-edited config) | you |
| `.distilled/<session_id>` | Marker so SessionEnd doesn't double-distill | `distill_session.py` |

## How it flows
1. **SessionStart** → the hook renders a **resume brief** from these files + tasks + goals + recent decisions/learnings, and pushes it into the model's context. The new chat already knows the state.
2. **You work.** Prompts, replies, and files touched are captured in the transcript + session log.
3. **SessionEnd** → `scripts/distill_session.py` parses the transcript, detects which project you touched (by matching paths against `projects/*.md` frontmatter), and updates `now.md`, `last-session.md`, and the project file — **deterministically, no LLM**. Resume works even if nobody runs `/wrap`.
4. **`/wrap`** (optional, anytime) → the assistant enriches the digest with the qualitative layer (what worked / didn't / decided) using full in-context knowledge.
5. **`/continue [project]`** → loads a project's full state + live repo git state and resumes.

## Project registry
A project is "known" if it has a `projects/<slug>.md` whose frontmatter carries an absolute repo path. The distiller matches the session's cwd (and any paths mentioned) against these to attribute work. Add a project by copying `projects/_template.md` — or just work: after two sessions in a new git repo, a stub is auto-onboarded.
