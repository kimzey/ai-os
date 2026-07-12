---
name: debugging-loop
type: recipe
tags: [debugging]
---

# Debugging loop — feedback-loop first

For hard bugs (intermittent, regression, perf). Never guess at causes before you have a loop.

## Phase 1 — Build a feedback loop (this IS the skill)

You need **one command** that **goes red on this bug** before forming any theory. Try in order:

1. Failing test at whatever seam reaches the bug (unit/integration/e2e)
2. curl / HTTP script against a dev server
3. CLI + fixture input, diff stdout against a known-good snapshot
4. Headless browser script (Playwright)
5. Replay a captured trace/payload through the code path in isolation
6. Throwaway harness — one service + mocked deps
7. Fuzz 1000 random inputs to find the failure mode
8. Bisection harness → `git bisect run`
9. Differential — same input through two versions, diff outputs

**A good loop is tight:** fast (seconds, not minutes) · deterministic (pin time, seed RNG) · asserts the user's exact symptom, not "didn't crash".

**Flaky bugs:** the goal isn't a clean repro but a **higher reproduction rate** — loop the trigger 100×, add stress, inject sleeps. 50% is debuggable; 1% is not.

**Genuinely can't build a loop →** stop and say so, list what you tried, ask for: an env that reproduces it / a captured artifact (HAR, log dump, core dump) / permission for temporary prod instrumentation. **Never hypothesize without a loop.**

## Phase 2 — Reproduce + minimise

Run the loop red → cut one thing at a time (inputs, config, callers), rerun after each cut, until every remaining element is load-bearing. Small repro = small hypothesis space + a ready-made regression test.

## Phase 3 — Hypothesise (3–5 ranked, before testing any)

One hypothesis = anchoring on the first plausible idea. Each must be **falsifiable**: "if X is the cause, changing Y makes the bug disappear" — can't state the prediction = it's a vibe, discard it. Show the ranked list to the user before testing (they often re-rank instantly).

## Phase 4 — Instrument

One probe per prediction. Change one variable at a time. Debugger/REPL > targeted logs; never "log everything and grep". **Tag every debug log with one prefix** e.g. `[DEBUG-a4f2]` — cleanup becomes a single grep. Perf bugs: measure a baseline first, then bisect — logs usually lie about perf.

## Phase 5 — Fix + regression test

Write the test before the fix — but only at a **correct seam** (one that exercises the real bug pattern as it occurred). **No good seam = that's the finding** — note it; the architecture is preventing the bug from being locked down.

## Phase 6 — Cleanup

- [ ] Original repro no longer reproduces (rerun the full loop)
- [ ] Regression test passes (or absence of seam documented)
- [ ] `grep '[DEBUG-'` → all instrumentation removed
- [ ] The winning hypothesis stated in the commit message — the next debugger learns
