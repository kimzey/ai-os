---
description: Start a personal ADR (Architecture Decision Record) — captures a decision and its rationale
argument-hint: <decision title or question>
---

The user wants to record a decision: **$ARGUMENTS**

1. Slugify the title.
2. Create `$KB_ROOT/kb/decisions/$(date +%Y-%m-%d)-<slug>.md` with this template:
```markdown
---
date: YYYY-MM-DD
status: deciding
tags: []
---

# $ARGUMENTS

## Context
<what situation forced this decision>

## Options considered
- **A.** ... — pros: ... · cons: ...
- **B.** ... — pros: ... · cons: ...
- **C.** ... — pros: ... · cons: ...

## Decision
_<TBD — the owner will fill or dictate>_

## Rationale
_<TBD>_

## Consequences
_<accepted tradeoffs>_

## Reversibility
- [ ] Easy to reverse
- [ ] Hard to reverse / costly
- [ ] One-way door
```

3. Walk the user through filling the Context + Options sections (ask 2-3 short questions to gather them).
4. Once decided, update Status → `decided`, fill Decision + Rationale, and append a 1-line backlink to `$KB_ROOT/kb/learnings/decisions-index.md` (create if missing).
