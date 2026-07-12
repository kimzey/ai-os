---
description: Fast full-text KB search with snippets and filters
---

Run `bash "$KB_ROOT/scripts/kb_fts.sh" $ARGUMENTS` and present results.

Defaults: case-insensitive, `kb/archive/` excluded, ranked top-5 file summary at the end.

Flags supported:
- `-s` / `--case-sensitive` exact case
- `--archive` include `kb/archive/`
- `--in <subdir>` limit to `kb/<subdir>/`
- `--tag <tag>` only files with that frontmatter tag
- `--files-only` list filenames only
- `--json` machine-readable

Group matches by file when summarizing in chat. Cite hits as `kb/path:line`.
