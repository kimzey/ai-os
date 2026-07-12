---
description: Rebuild kb/INDEX.md + kb/MAPS/* from frontmatter tags
---

Rebuild the KB claude-kb-os.

```bash
python3 "$KB_ROOT/scripts/build_index.py"
```

Then echo:
- File count + MOC count from the script's output
- 1-line note: "Open kb/INDEX.md to see the new map"

Use this after big ingest batches or when tags change.
