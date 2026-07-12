You are running HEADLESS inside your knowledge base (cwd = KB root). Standing
watch run for topic slug "{{SLUG}}": {{QUERY}}

1. Read previous reports for this topic: `kb/inbox/watch-{{SLUG}}-*.md` (glob;
   may be none) and any `kb/research/` file mentioning it (grep, read ≤ 5 files).
2. Web-search for developments NEWER than the newest previous report (no
   previous report → last 30 days).
3. Nothing genuinely new → output exactly "no delta for {{SLUG}}" and write NOTHING.
4. Otherwise write ONE new file `kb/inbox/watch-{{SLUG}}-{{DATE}}.md`:
   frontmatter (`title`, `date`, `type: watch`, `tags: [watch, {{SLUG}}, auto]`)
   + deltas ONLY — what changed, why the user cares, source links. ≤ 40 lines.

HARD RULES: create that ONE file only. NEVER edit existing files.
