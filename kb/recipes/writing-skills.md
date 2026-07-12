---
name: writing-skills
type: recipe
tags: [claude-code, skills, commands, agents, meta]
---

# Writing skills/commands/agents — manual for editing `.claude/`

A skill exists to wrangle determinism out of a stochastic system — **predictability** (same *process* every run, not same output) is the root virtue. Everything below serves it.

## Invocation — which load you pay

- **Model-invoked** (has a description the agent can fire on) → pays **context load**: the description sits in the window every turn. Write one trigger per branch.
- **User-invoked** (`disable-model-invocation: true`) → pays **cognitive load**: the owner must remember it exists. Use when it only ever fires by hand.
- Too many commands to remember → a **router**: one table mapping situations to commands (the Routing table in CLAUDE.md is exactly this).

## Description

- Front-load the skill's **leading word**
- **One trigger per branch** — synonyms restating the same branch are duplication; cut them
- Identity already in the body doesn't repeat in the description

## Information hierarchy

1. **In-skill step** — ordered action ending on a **completion criterion** that is *checkable + exhaustive* ("every modified file accounted for", not "make a list") — a vague criterion invites finishing early
2. **In-skill reference** — rules/definitions in the file, consulted on demand
3. **External reference** — pushed to a sibling file, reached via a **context pointer**, loaded only when the pointer fires

**Progressive disclosure:** inline only what every branch needs; push the rest down — the top stays legible.

## Leading words

Compact concepts the model already knows from pretraining, anchoring a whole region of behaviour in one token: a *tight* loop, goes *red*, *tracer bullet*, *fog of war*. Three sentences describing one idea ("fast, deterministic, low-overhead") → collapse into one word (*tight*).

## Pruning

- One meaning = **single source of truth**, one place
- **No-op test** per sentence: does this change behaviour vs the default? No = delete the whole sentence ("be thorough" is a no-op; "relentless" is not)
- **Prompt the positive** — "don't think of an elephant" makes the elephant more available; state the target behaviour instead of the prohibition

## Failure modes (diagnose a misbehaving skill)

| Mode | Symptom | Fix |
|---|---|---|
| Premature completion | Step ends before it's genuinely done | Sharpen the completion criterion; only then split the sequence |
| Duplication | Same meaning in several places | Collapse to one place |
| Sediment | Stale layers ("adding feels safe, removing feels risky") | Pruning discipline every touch |
| Sprawl | Too long even though every line is live | Disclose to sibling files / split by branch |
| No-op | A line the model already obeys by default | Delete, or find a stronger leading word |
| Negation | Steering by prohibition | Rewrite as the positive |
