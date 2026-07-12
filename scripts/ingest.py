#!/usr/bin/env python3
"""Universal ingest pipeline.

Usage:
  pan ingest <path-or-url-or-quoted-text> [--tags tag1,tag2] [--title "..."]

What it does:
  1. Classifies the source (file/url/text) and the type (PDF/HTML/MD/image/text)
  2. Extracts text (best-effort, with optional deps)
  3. Estimates length → decides destination:
       short (<800 words)   → kb/inbox/YYYY-MM-DD.md as a bullet + summary
       medium (≤8000 words) → kb/research/imported-YYYY-MM-DD-<slug>.md with full text
       long (>8000 words or PDF >30 pages) → kb/notebooks/<id>/ (NotebookLM-bound) +
                                              kb/research/imported-* (stub with link)
  4. Auto-generates a slug, frontmatter (date, tags, source kind, length)
  5. Asks NotebookLM bridge to register the source (graceful stub if no creds)
  6. Triggers `build_index.py` so INDEX/MAPS are fresh
  7. Prints a JSON receipt

No required external deps. Optional:
  - `pypdf` for PDF text extraction
  - `markdownify` or `beautifulsoup4` for HTML → markdown
  - `pillow` for image metadata
If unavailable, falls back to a stub entry — the user can paste the actual content later.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

KB_ROOT = Path(os.environ.get("KB_ROOT", Path.home() / "claude-kb-os"))
KB = KB_ROOT / "kb"
INBOX_DIR = KB / "inbox"
RESEARCH_DIR = KB / "research"
NOTEBOOKS_DIR = KB / "notebooks"

# Length thresholds (in words)
SHORT_WORD_THRESHOLD = 800
MEDIUM_WORD_THRESHOLD = 8000


# ─── Source detection ───────────────────────────────────────────────────────
def detect_kind(source: str) -> str:
    if source.startswith(("http://", "https://")):
        return "url"
    p = Path(source).expanduser()
    if p.exists() and p.is_file():
        ext = p.suffix.lower()
        if ext == ".pdf":
            return "pdf"
        if ext in {".md", ".markdown"}:
            return "markdown"
        if ext in {".txt", ".log"}:
            return "textfile"
        if ext in {".png", ".jpg", ".jpeg", ".gif", ".webp"}:
            return "image"
        if ext in {".html", ".htm"}:
            return "html"
        return "file"
    return "text"  # treat as raw quoted text


# ─── Extractors (best-effort) ───────────────────────────────────────────────
def extract_pdf(path: Path) -> tuple[str, int]:
    """Returns (text, page_count). Falls back to ('', 0) if pypdf missing."""
    try:
        from pypdf import PdfReader  # type: ignore

        r = PdfReader(str(path))
        pages = [(p.extract_text() or "") for p in r.pages]
        return ("\n\n".join(pages), len(r.pages))
    except Exception as e:
        return (f"[PDF extraction failed: {e}. Install pypdf for text extraction.]", 0)


def extract_html(text: str) -> str:
    """Best-effort HTML → text. Strips tags."""
    try:
        from html.parser import HTMLParser

        class T(HTMLParser):
            def __init__(self):
                super().__init__()
                self.buf = []
                self.skip = False

            def handle_starttag(self, tag, attrs):
                if tag in {"script", "style", "noscript"}:
                    self.skip = True

            def handle_endtag(self, tag):
                if tag in {"script", "style", "noscript"}:
                    self.skip = False

            def handle_data(self, data):
                if not self.skip:
                    self.buf.append(data)

        t = T()
        t.feed(text)
        return re.sub(r"\n{3,}", "\n\n", "".join(t.buf).strip())
    except Exception:
        return text


def fetch_url(url: str) -> tuple[str, str]:
    """Returns (text, content_type)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PanAI-OS/1.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            ctype = r.headers.get("content-type", "")
            data = r.read()
            try:
                body = data.decode("utf-8", errors="replace")
            except Exception:
                body = ""
            if "text/html" in ctype:
                body = extract_html(body)
            return (body, ctype)
    except Exception as e:
        return (f"[URL fetch failed: {e}]", "error")


# ─── Helpers ────────────────────────────────────────────────────────────────
def word_count(text: str) -> int:
    return len(re.findall(r"\S+", text))


def slugify(text: str, max_len: int = 50) -> str:
    text = re.sub(r"[^\w\s-]", "", text.lower(), flags=re.UNICODE)
    text = re.sub(r"[\s_-]+", "-", text)
    return (text[:max_len].strip("-") or "untitled")


def short_id(s: str) -> str:
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:10]


def auto_title(text: str, source: str, kind: str) -> str:
    # Use first H1 if markdown, first non-empty line otherwise, fallback to filename/URL
    m = re.search(r"^# (.+)$", text, re.M)
    if m:
        return m.group(1).strip()
    for line in text.splitlines():
        if line.strip():
            return line.strip()[:120]
    if kind == "url":
        return source
    p = Path(source)
    if p.exists():
        return p.stem
    return source[:80]


def auto_tags(text: str) -> list[str]:
    """Very simple — pick from a known dictionary of user-relevant terms found in text."""
    vocab = {
        "golang": ["golang", "go ", "goroutine", "channel"],
        "rag": ["rag", "retrieval-augmented", "embedding", "vector db"],
        "ddd": ["ddd", "domain-driven", "aggregate", "bounded context"],
        "clean-arch": ["clean architecture", "usecase", "handler", "infra/"],
        "kubernetes": ["kubernetes", "k8s ", "pod", "deployment"],
        "kafka": ["kafka", "consumer group", "producer"],
        "svelte": ["svelte", "sveltekit", "runes"],
        "react": ["react", "next.js", "rsc"],
        "ai": ["llm", "chatgpt", "anthropic", "openai"],
        "security": ["security", "vulnerability", "owasp", "csrf", "xss"],
        "devops": ["ci/cd", "docker", "argocd", "helm"],
    }
    found = []
    lower = text.lower()
    for tag, kws in vocab.items():
        if any(kw in lower for kw in kws):
            found.append(tag)
    return found


def write_summary_stub(target: Path, title: str, source: str, kind: str, tags: list[str], summary: str, body: str | None = None):
    today = dt.date.today().isoformat()
    fm = [
        "---",
        f"date: {today}",
        f"source: {source}",
        f"kind: {kind}",
        f"tags: [{', '.join(['imported'] + tags)}]",
        "status: ingested",
        "---",
        "",
        f"# {title}",
        "",
        f"**Imported:** {today} · **Source:** `{source}` · **Kind:** {kind}",
        "",
        "## Summary",
        "",
        summary or "_(no summary — paste one or run /research to expand)_",
        "",
    ]
    if body:
        fm += ["## Content", "", body[:30000], ""]  # cap to 30KB to keep grep fast
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(fm), encoding="utf-8")


def first_n_words(text: str, n: int = 80) -> str:
    words = re.findall(r"\S+", text)
    return " ".join(words[:n]) + ("..." if len(words) > n else "")


# ─── Main ingest ────────────────────────────────────────────────────────────
def ingest(source: str, title_override: str | None = None, tags_extra: list[str] | None = None) -> dict:
    kind = detect_kind(source)
    today = dt.date.today().isoformat()
    body = ""
    page_count = 0
    content_type = ""

    if kind == "url":
        body, content_type = fetch_url(source)
    elif kind == "pdf":
        body, page_count = extract_pdf(Path(source).expanduser())
    elif kind in {"markdown", "textfile", "html", "file"}:
        try:
            body = Path(source).expanduser().read_text(encoding="utf-8", errors="replace")
            if kind == "html":
                body = extract_html(body)
        except Exception as e:
            body = f"[Read failed: {e}]"
    elif kind == "image":
        body = f"(image — no text extraction; describe later or run OCR)\nPath: {source}"
    else:  # text
        body = source

    title = title_override or auto_title(body, source, kind)
    wc = word_count(body)
    tags = auto_tags(body)
    if tags_extra:
        tags = list(dict.fromkeys(tags + tags_extra))
    summary = first_n_words(body, 80)

    # Decide route
    is_long = (kind == "pdf" and page_count > 30) or wc > MEDIUM_WORD_THRESHOLD
    is_medium = (not is_long) and wc > SHORT_WORD_THRESHOLD

    receipt: dict = {
        "source": source,
        "kind": kind,
        "title": title,
        "words": wc,
        "pages": page_count,
        "tags": tags,
        "route": None,
        "paths": [],
        "notebooklm": None,
    }

    if is_long:
        # Route: NotebookLM + research stub
        receipt["route"] = "long → notebook + research"
        # Trigger notebook bridge
        try:
            res = subprocess.run(
                ["python3", str(KB_ROOT / "scripts" / "notebook_cli.py"), "add", source,
                 "--title", title, "--tags", ",".join(tags)],
                capture_output=True, text=True, check=True,
            )
            nb_info = json.loads(res.stdout)
            receipt["notebooklm"] = nb_info
        except Exception as e:
            receipt["notebooklm"] = {"error": str(e)}

        slug = slugify(title)
        target = RESEARCH_DIR / f"imported-{today}-{slug}.md"
        receipt["paths"].append(str(target.relative_to(KB_ROOT)))
        nb_link = ""
        if isinstance(receipt["notebooklm"], dict) and receipt["notebooklm"].get("meta_path"):
            nb_link = f"\n\n📚 **Notebook:** [{receipt['notebooklm']['id']}]({KB_ROOT / receipt['notebooklm']['meta_path']})"
        write_summary_stub(target, title, source, kind, tags, summary + nb_link, body=None)

    elif is_medium:
        # Route: research with full content
        receipt["route"] = "medium → research"
        slug = slugify(title)
        target = RESEARCH_DIR / f"imported-{today}-{slug}.md"
        receipt["paths"].append(str(target.relative_to(KB_ROOT)))
        write_summary_stub(target, title, source, kind, tags, summary, body=body)

    else:
        # Route: inbox
        receipt["route"] = "short → inbox"
        target = INBOX_DIR / f"{today}.md"
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_text(f"# Inbox — {today}\n", encoding="utf-8")
        with target.open("a", encoding="utf-8") as f:
            stamp = dt.datetime.now().strftime("%H:%M")
            tag_str = " " + " ".join(f"#{t}" for t in tags) if tags else ""
            f.write(f"\n## [{stamp}] {title}{tag_str}\n")
            f.write(f"- **Source:** `{source}` ({kind})\n")
            if wc:
                f.write(f"- **Words:** {wc}\n")
            f.write(f"- **Summary:** {summary}\n")
        receipt["paths"].append(str(target.relative_to(KB_ROOT)))

    # Rebuild index in background
    try:
        subprocess.Popen(
            ["python3", str(KB_ROOT / "scripts" / "build_index.py")],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass

    return receipt


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="ingest")
    p.add_argument("source", help="file path / URL / quoted text")
    p.add_argument("--title")
    p.add_argument("--tags", help="comma-separated extra tags")
    args = p.parse_args(argv)

    extra_tags = [t.strip() for t in (args.tags or "").split(",") if t.strip()]
    r = ingest(args.source, args.title, extra_tags or None)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
