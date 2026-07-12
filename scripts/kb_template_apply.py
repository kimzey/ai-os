#!/usr/bin/env python3
"""Apply a template scaffold to an EXISTING note.

Different from `/new` (creates fresh note from template): /template-apply
overlays a template's section structure onto an existing note, preserving
any content already under matching headings and adding missing headings as
empty stubs.

Templates: any markdown file under `kb/recipes/` with `template:` in name
(e.g. adr-template.md, tech-spec, research-comparison) — or pass --template
with a direct path.

Usage:
  kb_template_apply.py <note-slug> --template adr-template          # dry-run by default
  kb_template_apply.py <note-slug> --template adr-template --write  # apply changes
  kb_template_apply.py <note-slug> --template <path> --diff         # show diff only
  kb_template_apply.py --list-templates
"""
from __future__ import annotations
import argparse
import difflib
import os
import re
import sys
from pathlib import Path

KB_ROOT = Path(os.environ.get("KB_ROOT", Path.home() / "claude-kb-os"))
KB = KB_ROOT / "kb"
RECIPES = KB / "recipes"

FM_RE = re.compile(r"\A---\n(.*?)\n---\n?", re.DOTALL)
H1_RE = re.compile(r"^#\s+(.+)$", re.MULTILINE)
H2_RE = re.compile(r"^##\s+(.+)$", re.MULTILINE)

SKIP_DIRS = {"archive", "MAPS"}


def list_templates() -> list[Path]:
    if not RECIPES.exists():
        return []
    return sorted(RECIPES.glob("*template*.md"))


def resolve_template(name: str) -> Path | None:
    p = Path(name)
    if p.exists() and p.suffix == ".md":
        return p
    candidates = list_templates()
    matches = [t for t in candidates if name.lower() in t.stem.lower()]
    if len(matches) == 1:
        return matches[0]
    # exact stem match
    for t in candidates:
        if t.stem.lower() == name.lower():
            return t
    return None


def resolve_note(slug: str) -> Path | None:
    matches: list[Path] = []
    for p in KB.rglob("*.md"):
        rel = p.relative_to(KB)
        if rel.parts and rel.parts[0] in SKIP_DIRS:
            continue
        if p.stem.lower() == slug.lower():
            return p
        if slug.lower() in p.stem.lower() or slug.lower() in str(rel).lower():
            matches.append(p)
    return matches[0] if len(matches) == 1 else None


def parse_h2_sections(body: str) -> list[tuple[str, str]]:
    """Return [(heading, section_body)] split by H2. First chunk goes under '__pre__' key."""
    sections: list[tuple[str, str]] = []
    parts = re.split(r"(^##\s+.+$)", body, flags=re.MULTILINE)
    if parts and not parts[0].lstrip().startswith("## "):
        sections.append(("__pre__", parts[0]))
        parts = parts[1:]
    for i in range(0, len(parts), 2):
        if i + 1 >= len(parts):
            break
        heading_line = parts[i].strip()
        m = re.match(r"^##\s+(.+)$", heading_line)
        if not m:
            continue
        heading = m.group(1).strip()
        section_body = parts[i + 1]
        sections.append((heading, section_body))
    return sections


def render_sections(sections: list[tuple[str, str]]) -> str:
    parts: list[str] = []
    for h, body in sections:
        if h == "__pre__":
            parts.append(body)
            continue
        parts.append(f"## {h}")
        if body.startswith("\n") or not body:
            parts.append(body)
        else:
            parts.append("\n" + body)
    return "".join(parts)


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("note", nargs="?")
    p.add_argument("--template", help="template name or path")
    p.add_argument("--write", action="store_true")
    p.add_argument("--diff", action="store_true")
    p.add_argument("--list-templates", action="store_true")
    args = p.parse_args(argv)

    if args.list_templates:
        templates = list_templates()
        if not templates:
            print("No templates in kb/recipes/.")
            return 0
        print(f"# Templates ({len(templates)})\n")
        for t in templates:
            print(f"- `{t.stem}` — {t.relative_to(KB_ROOT)}")
        return 0

    if not args.note or not args.template:
        print("Usage: kb_template_apply.py <note-slug> --template <name> [--write|--diff]")
        return 2

    note_path = resolve_note(args.note)
    if not note_path:
        print(f"Cannot resolve note {args.note!r}", file=sys.stderr)
        return 1
    template_path = resolve_template(args.template)
    if not template_path:
        print(f"Cannot resolve template {args.template!r}", file=sys.stderr)
        return 1

    try:
        note_body = note_path.read_text(encoding="utf-8", errors="ignore")
        tmpl_body = template_path.read_text(encoding="utf-8", errors="ignore")
    except OSError as e:
        print(f"Read error: {e}", file=sys.stderr)
        return 1

    # Strip template's frontmatter + H1 (we keep note's own)
    tmpl_body_clean = FM_RE.sub("", tmpl_body, count=1)
    tmpl_body_clean = H1_RE.sub("", tmpl_body_clean, count=1).lstrip("\n")

    tmpl_sections = parse_h2_sections(tmpl_body_clean)
    note_fm_match = FM_RE.match(note_body)
    note_fm = note_fm_match.group(0) if note_fm_match else ""
    note_after_fm = note_body[len(note_fm):] if note_fm else note_body

    # Keep the existing H1 + opening prose
    h1_match = H1_RE.search(note_after_fm)
    if h1_match:
        h1_end = h1_match.end()
        h1_line = h1_match.group(0)
    else:
        h1_line = f"# {note_path.stem}"
        h1_end = 0
    note_pre_h2_end = re.search(r"^##\s+", note_after_fm, re.MULTILINE)
    pre_h2_end_idx = note_pre_h2_end.start() if note_pre_h2_end else len(note_after_fm)
    note_pre_h2 = note_after_fm[h1_end:pre_h2_end_idx]
    note_after_pre = note_after_fm[pre_h2_end_idx:]
    note_sections = parse_h2_sections(note_after_pre)
    note_section_map = {h: b for h, b in note_sections if h != "__pre__"}

    # Merge: walk template order, preserve existing content where headings match
    merged: list[tuple[str, str]] = []
    used_headings: set[str] = set()
    for h, body in tmpl_sections:
        if h == "__pre__":
            continue
        if h in note_section_map:
            merged.append((h, note_section_map[h]))
            used_headings.add(h)
        else:
            # Add empty stub from template (or template content if you want — keep it neutral)
            merged.append((h, "\n_(fill in)_\n\n"))

    # Append note sections that template didn't have
    extra: list[tuple[str, str]] = []
    for h, body in note_sections:
        if h == "__pre__":
            continue
        if h not in used_headings:
            extra.append((h, body))
    if extra:
        merged.append(("Notes (outside template)", "\n"))
        merged.extend(extra)

    new_body = note_fm + h1_line + note_pre_h2 + render_sections(merged)

    if args.diff or not args.write:
        diff = difflib.unified_diff(
            note_body.splitlines(keepends=True),
            new_body.splitlines(keepends=True),
            fromfile=str(note_path.relative_to(KB_ROOT)),
            tofile=f"{note_path.relative_to(KB_ROOT)} (after template-apply: {template_path.stem})",
            lineterm="",
        )
        printed = False
        for line in diff:
            sys.stdout.write(line)
            printed = True
        if not printed:
            print("No changes — note already matches template structure.")
        if not args.write:
            print("\n_(dry-run — pass --write to apply)_")
        return 0

    note_path.write_text(new_body, encoding="utf-8")
    added = [h for h, _ in merged if h not in note_section_map and h != "Notes (outside template)"]
    print(f"✓ applied {template_path.stem} → {note_path.relative_to(KB_ROOT)}")
    if added:
        print(f"  + added sections: {', '.join(added)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
