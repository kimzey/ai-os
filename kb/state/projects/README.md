---
status: doc
---
# kb/state/projects/ — per-project working memory

One file per project: goal, where-you-left-off, next action, key decisions, recent activity. Written mostly by `scripts/distill_session.py` on SessionEnd and enriched by `/wrap`; you can edit freely. To register a project, copy `_template.md` to `<slug>.md` and set its frontmatter repo path (absolute) — that path is how sessions get auto-attributed. `/init-os` seeds the first entry; new git repos auto-onboard a stub after two sessions of real work.
