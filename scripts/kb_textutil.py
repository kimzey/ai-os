"""Shared text helpers for AI OS scripts. Pure stdlib, safe to import from hooks."""
from __future__ import annotations


def trunc(s: str, n: int) -> str:
    """Truncate to ≤ n chars + ellipsis, preferring a word boundary.

    Falls back to a hard cut when the last space is before 60% of the limit
    (e.g. Thai text, which has no spaces, or one long token)."""
    s = s.strip()
    if len(s) <= n:
        return s
    cut = s[:n]
    sp = cut.rfind(" ")
    if sp >= int(n * 0.6):
        cut = cut[:sp]
    return cut.rstrip() + "…"
