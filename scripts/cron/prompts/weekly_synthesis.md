You are running HEADLESS inside your knowledge base (cwd = KB root). Weekly synthesis pass — find connections nobody asked for (roadmap Phase 2.3).

1. Look at the last 7 days only: `kb/state/last-session.md`, this week's dated
   entries in `kb/state/projects/*.md`, and files changed this week in
   `kb/learnings/`, `kb/decisions/`, `kb/research/` (use `ls -t`, read at most
   10 files total).
2. Find 2–4 NON-OBVIOUS connections: a recurring theme, a contradiction between
   notes, a learning from one project that applies to another active project, a
   decision whose consequences touch other work.
3. If there are no real connections, output exactly "no synthesis this week"
   and write NOTHING.
4. Otherwise write ONE new file: `kb/inbox/synthesis-<today YYYY-MM-DD>.md` with
   frontmatter (`title`, `date`, `type: synthesis`, `tags: [ai-os, synthesis, auto]`)
   then one `##` section per connection — 2–4 sentences each, citing the exact
   KB paths involved. Total file ≤ 60 lines. Thai/English mixed, terse, the user's style.

HARD RULES: create that ONE file only. NEVER edit existing files. If
`kb/inbox/synthesis-<today>.md` already exists, stop without writing.
