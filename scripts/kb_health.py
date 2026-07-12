#!/usr/bin/env python3
"""kb_health — comprehensive Knowledge Base integrity check.

Checks performed:
  1. Broken wikilinks ([[slug]] pointing to non-existent files)
  2. Broken relative markdown links ([text](kb/...) targets)
  3. Missing or malformed frontmatter (where required: research/, decisions/, notebooks/)
  4. Duplicate slugs across the KB
  5. Stale notes (inbox/ items older than 30 days — should be processed)
  6. Empty markdown files (size 0 or only whitespace)
  7. Orphan check (informational — files with no inbound links)

Exit code: 0 = clean, 1 = warnings only, 2 = errors (broken links / missing required fm)
Use: scripts/kb_health.py [--strict] [--no-color] [--json]
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

KB_ROOT = Path(os.environ.get("KB_ROOT", Path(__file__).resolve().parent.parent))
KB_DIR = KB_ROOT / "kb"

# Directories whose files MUST carry frontmatter with a `title:` key.
REQUIRES_FRONTMATTER = {"research", "decisions", "notebooks", "learnings", "recipes"}

# Inbox notes older than this should be processed.
STALE_INBOX_DAYS = 30

# ANSI colors
class C:
    RED = "\033[31m"
    YEL = "\033[33m"
    GRN = "\033[32m"
    BLU = "\033[34m"
    DIM = "\033[2m"
    BOLD = "\033[1m"
    OFF = "\033[0m"


def strip_colors() -> None:
    for name in dir(C):
        if not name.startswith("_") and name.isupper():
            setattr(C, name, "")


@dataclass
class Finding:
    kind: str          # error | warn | info
    category: str      # broken-wikilink | broken-link | missing-fm | dupe-slug | stale | empty | orphan
    path: str
    detail: str
    line: int | None = None


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    files_scanned: int = 0
    started: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def add(self, *args, **kw):
        self.findings.append(Finding(*args, **kw))

    @property
    def errors(self):
        return [f for f in self.findings if f.kind == "error"]

    @property
    def warnings(self):
        return [f for f in self.findings if f.kind == "warn"]

    @property
    def infos(self):
        return [f for f in self.findings if f.kind == "info"]


# ---------- helpers ----------

FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)
WIKILINK_RE = re.compile(r"\[\[([^\[\]\|#]+?)(?:\|[^\]]+)?\]\]")
MDLINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except Exception:
        return ""


def iter_kb_md() -> Iterable[Path]:
    if not KB_DIR.exists():
        return []
    # Skip archived/deprecated content + ephemeral state markers so the signal
    # isn't drowned by hundreds of legacy-vault findings.
    skip = {"archive", "MAPS"}
    return [
        p for p in KB_DIR.rglob("*.md")
        if not p.name.startswith(".") and not (skip & set(p.parts))
    ]


def parse_frontmatter(text: str) -> dict | None:
    m = FRONTMATTER_RE.match(text)
    if not m:
        return None
    fm: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            fm[k.strip()] = v.strip()
    return fm


def slug_of(path: Path) -> str:
    return path.stem


def relative_to_kb(path: Path) -> str:
    try:
        return str(path.relative_to(KB_ROOT))
    except ValueError:
        return str(path)


# ---------- checks ----------

def collect_slug_index(files: list[Path]) -> dict[str, list[Path]]:
    idx: dict[str, list[Path]] = defaultdict(list)
    for p in files:
        idx[slug_of(p)].append(p)
    return idx


DUPE_OK = {"INDEX", "README", "MAPS"}


def check_dupes(rep: Report, slugs: dict[str, list[Path]]) -> None:
    for slug, paths in slugs.items():
        if len(paths) > 1 and slug not in DUPE_OK:
            # Date-only slugs (YYYY-MM-DD) are legitimate (inbox + sessions).
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", slug):
                continue
            rep.add(
                "warn",
                "dupe-slug",
                relative_to_kb(paths[0]),
                f"slug `{slug}` shared by {len(paths)} files: "
                + ", ".join(relative_to_kb(p) for p in paths),
            )


def strip_code_blocks(text: str) -> str:
    """Replace fenced code blocks with blank lines so links inside don't match."""
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else line)
    return "\n".join(out)


# Files exempt from frontmatter requirement (navigation/index pages).
FM_EXEMPT = {"README.md", "INDEX.md"}

# Template files contain placeholder wikilinks/links by design.
TEMPLATE_PATTERNS = ("template", "TEMPLATE")


def is_template(path: Path) -> bool:
    name = path.name.lower()
    return "template" in name


def check_file(rep: Report, path: Path, slugs: dict[str, list[Path]]) -> None:
    rel = relative_to_kb(path)
    raw_text = read_text(path)
    text = strip_code_blocks(raw_text)

    # 1. empty file
    if not raw_text.strip():
        rep.add("warn", "empty", rel, "file is empty or whitespace-only")
        return

    parent = path.relative_to(KB_DIR).parts[0] if path.is_relative_to(KB_DIR) else ""

    # 2. missing required frontmatter (skip README/INDEX nav files)
    if parent in REQUIRES_FRONTMATTER and path.name not in FM_EXEMPT:
        fm = parse_frontmatter(raw_text)
        if fm is None:
            rep.add("error", "missing-fm", rel, f"{parent}/ requires YAML frontmatter")
        elif "title" not in fm and "name" not in fm:
            # Accept an H1 heading as a title surrogate.
            has_h1 = any(ln.startswith("# ") for ln in raw_text.splitlines()[:20])
            if not has_h1:
                rep.add("warn", "missing-fm", rel, "no `title:` frontmatter and no H1 heading")

    # Skip link checks inside templates
    if is_template(path):
        return

    # 3 + 4: links
    for line_no, line in enumerate(text.splitlines(), 1):
        for m in WIKILINK_RE.finditer(line):
            target = m.group(1).strip()
            # Skip obvious placeholders
            if target.startswith(("other-", "related-", "example-", "TODO")):
                continue
            if target not in slugs:
                rep.add(
                    "error",
                    "broken-wikilink",
                    rel,
                    f"[[{target}]] does not match any KB slug",
                    line=line_no,
                )
        for m in MDLINK_RE.finditer(line):
            href = m.group(1).strip()
            if href.startswith(("http://", "https://", "mailto:", "#", "tel:", "ftp:")):
                continue
            # Common placeholder hrefs in templates/recipes
            if href in {"url", "link", "path", "TODO"}:
                continue
            href_no_anchor = href.split("#", 1)[0].split("?", 1)[0]
            if not href_no_anchor:
                continue
            candidate = (path.parent / href_no_anchor).resolve()
            if not candidate.exists():
                alt = (KB_ROOT / href_no_anchor).resolve()
                if not alt.exists():
                    rep.add(
                        "error",
                        "broken-link",
                        rel,
                        f"target not found: {href}",
                        line=line_no,
                    )

    # 5. stale inbox notes
    if parent == "inbox":
        try:
            mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
            age_days = (datetime.now(timezone.utc) - mtime).days
            if age_days > STALE_INBOX_DAYS:
                rep.add(
                    "info",
                    "stale",
                    rel,
                    f"inbox note is {age_days}d old — consider processing",
                )
        except OSError:
            pass


def check_orphans(rep: Report, files: list[Path]) -> None:
    """Files that nothing links to."""
    referenced: set[str] = set()
    for p in files:
        text = read_text(p)
        for m in WIKILINK_RE.finditer(text):
            referenced.add(m.group(1).strip())
        for m in MDLINK_RE.finditer(text):
            href = m.group(1).split("#")[0].split("?")[0]
            if href and not href.startswith(("http", "mailto:")):
                referenced.add(Path(href).stem)
    for p in files:
        # skip auto-indexed files and meta files
        rel = relative_to_kb(p)
        if rel.endswith(("INDEX.md", "README.md", "MAPS.md")):
            continue
        if "INDEX.md" in rel or rel.startswith("kb/sessions/") or rel.startswith("kb/inbox/"):
            continue
        if slug_of(p) not in referenced:
            rep.add("info", "orphan", rel, "no inbound links")


# ---------- output ----------

def format_text(rep: Report) -> str:
    out: list[str] = []
    elapsed = (datetime.now(timezone.utc) - rep.started).total_seconds()
    out.append(f"{C.BOLD}KB Health Report{C.OFF}  {C.DIM}({rep.files_scanned} files in {elapsed:.2f}s){C.OFF}")
    out.append("")

    groups = [
        ("error", "Errors",     C.RED),
        ("warn",  "Warnings",   C.YEL),
        ("info",  "Info",       C.BLU),
    ]
    for kind, label, color in groups:
        items = [f for f in rep.findings if f.kind == kind]
        if not items:
            continue
        out.append(f"{color}{C.BOLD}{label} ({len(items)}){C.OFF}")
        by_cat: dict[str, list[Finding]] = defaultdict(list)
        for f in items:
            by_cat[f.category].append(f)
        for cat, fs in by_cat.items():
            out.append(f"  {C.BOLD}{cat}{C.OFF}  {C.DIM}({len(fs)}){C.OFF}")
            for f in fs[:25]:
                loc = f":{f.line}" if f.line else ""
                out.append(f"    {color}•{C.OFF} {f.path}{loc}  {C.DIM}{f.detail}{C.OFF}")
            if len(fs) > 25:
                out.append(f"    {C.DIM}… {len(fs) - 25} more{C.OFF}")
        out.append("")

    if not rep.findings:
        out.append(f"{C.GRN}{C.BOLD}✓ KB is healthy — no issues found.{C.OFF}")
    else:
        out.append(
            f"{C.BOLD}Summary:{C.OFF} "
            f"{C.RED}{len(rep.errors)} errors{C.OFF}  "
            f"{C.YEL}{len(rep.warnings)} warnings{C.OFF}  "
            f"{C.BLU}{len(rep.infos)} info{C.OFF}"
        )
    return "\n".join(out)


def format_json(rep: Report) -> str:
    return json.dumps(
        {
            "files_scanned": rep.files_scanned,
            "elapsed_s": (datetime.now(timezone.utc) - rep.started).total_seconds(),
            "counts": {
                "errors": len(rep.errors),
                "warnings": len(rep.warnings),
                "info": len(rep.infos),
            },
            "findings": [
                {
                    "kind": f.kind,
                    "category": f.category,
                    "path": f.path,
                    "line": f.line,
                    "detail": f.detail,
                }
                for f in rep.findings
            ],
        },
        indent=2,
        ensure_ascii=False,
    )


# ---------- main ----------

def main(argv: list[str]) -> int:
    strict = "--strict" in argv
    as_json = "--json" in argv
    if "--no-color" in argv or as_json or not sys.stdout.isatty():
        strip_colors()

    files = list(iter_kb_md())
    rep = Report(files_scanned=len(files))

    slugs = collect_slug_index(files)
    check_dupes(rep, slugs)
    for f in files:
        check_file(rep, f, slugs)
    if "--orphans" in argv:
        check_orphans(rep, files)

    if as_json:
        print(format_json(rep))
    else:
        print(format_text(rep))

    if rep.errors:
        return 2
    if strict and rep.warnings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
