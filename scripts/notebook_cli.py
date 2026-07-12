#!/usr/bin/env python3
"""NotebookLM bridge for claude-kb-os.

Wraps the unofficial library notebooklm-py:
  https://github.com/teng-lin/notebooklm-py

Commands:
  add <source>           — register a source (PDF path, URL, or raw text).
  ask <question>         — query a notebook (auto-pick by tags/title, or --notebook ID).
  list                   — print kb/notebooks/INDEX.md

Auth (one-time, runs in a terminal):
  pip install "notebooklm-py[browser]"
  playwright install chromium
  notebooklm login                    # opens browser, Google sign-in
  notebooklm auth check --test --json # verify "status": "ok"

After login, credentials sit in a local storage_state.json the library reads via
NotebookLMClient.from_storage(). No env var needed.

Without auth, this CLI writes local stub entries to kb/notebooks/<id>/ so the
KB still works — the user can sync later by re-running with the same args.
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path

# If invoked with a python that can't import notebooklm (e.g. broken Homebrew
# python@3.14 on macOS 26, or any interpreter that doesn't share the pipx venv),
# re-exec under the pipx-installed venv's interpreter which definitely has it.
def _maybe_reexec_with_pipx_python() -> None:
    if os.environ.get("KB_NB_REEXEC") == "1":
        return  # already re-exec'd; don't loop
    try:
        import notebooklm  # type: ignore  # noqa: F401
        return  # current interpreter is fine
    except Exception:
        pass
    candidates = [
        Path.home() / ".local/pipx/venvs/notebooklm-py/bin/python",
        Path.home() / ".local/pipx/venvs/notebooklm-py/bin/python3",
    ]
    for py in candidates:
        if py.exists() and os.access(py, os.X_OK):
            env = {**os.environ, "KB_NB_REEXEC": "1"}
            os.execve(str(py), [str(py), __file__, *sys.argv[1:]], env)


_maybe_reexec_with_pipx_python()


ROOT = Path(os.environ.get("KB_ROOT", Path.home() / "claude-kb-os"))
KB_NOTEBOOKS = ROOT / "kb" / "notebooks"
INDEX_FILE = KB_NOTEBOOKS / "INDEX.md"


# ─── Optional library detection ──────────────────────────────────────────────
def _has_notebooklm() -> bool:
    try:
        import notebooklm  # type: ignore  # noqa
        return True
    except Exception:
        return False


async def _make_client():
    """Returns a NotebookLMClient inside an async context manager.

    In notebooklm-py >=0.4, `from_storage()` is an async coroutine; await it.
    Earlier versions returned the client synchronously — `inspect.isawaitable`
    handles both cases.
    """
    import inspect
    from notebooklm import NotebookLMClient  # type: ignore
    obj = NotebookLMClient.from_storage()
    if inspect.isawaitable(obj):
        obj = await obj
    return obj


# ─── Helpers ────────────────────────────────────────────────────────────────
def slugify(text: str, max_len: int = 50) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    text = re.sub(r"[\s_-]+", "-", text)
    return text[:max_len].strip("-") or "untitled"


def short_id(source: str) -> str:
    return hashlib.sha1(source.encode("utf-8")).hexdigest()[:10]


def detect_source_kind(s: str) -> str:
    if s.startswith(("http://", "https://")):
        return "url"
    p = Path(s).expanduser()
    if p.exists() and p.is_file():
        return "file"
    return "text"


def ensure_index() -> None:
    KB_NOTEBOOKS.mkdir(parents=True, exist_ok=True)
    if not INDEX_FILE.exists():
        INDEX_FILE.write_text(
            "# NotebookLM Index\n\n"
            "| ID | Title | Kind | Added | Tags | NotebookLM ID |\n"
            "|---|---|---|---|---|---|\n",
            encoding="utf-8",
        )


def write_meta(nb_id: str, title: str, kind: str, source: str,
               notebooklm_id: str | None, tags: list[str]) -> Path:
    nb_dir = KB_NOTEBOOKS / nb_id
    nb_dir.mkdir(parents=True, exist_ok=True)
    (nb_dir / "summaries").mkdir(exist_ok=True)
    meta = nb_dir / "meta.md"
    today = dt.date.today().isoformat()
    meta.write_text(
        "---\n"
        f"id: {nb_id}\n"
        f"title: {title}\n"
        f"kind: {kind}\n"
        f"source: {source!r}\n"
        f"notebooklm_id: {notebooklm_id or ''}\n"
        f"tags: [{', '.join(tags)}]\n"
        f"added: {today}\n"
        "---\n\n"
        f"# {title}\n\n"
        f"**Source:** `{source}`\n"
        f"**Kind:** {kind}\n"
        f"**NotebookLM ID:** {notebooklm_id or '_(local stub — not synced yet; re-run `pan nb add` after `notebooklm login`)_'}\n\n"
        "## Notes\n\n_Q&A summaries cached under `summaries/`._\n",
        encoding="utf-8",
    )
    return meta


def append_index(nb_id: str, title: str, kind: str, tags: list[str],
                 notebooklm_id: str | None) -> None:
    ensure_index()
    today = dt.date.today().isoformat()
    line = (f"| {nb_id} | {title} | {kind} | {today} | "
            f"{','.join(tags) or '-'} | {notebooklm_id or '_stub_'} |\n")
    with INDEX_FILE.open("a", encoding="utf-8") as f:
        f.write(line)


# ─── Live API helpers (async) ───────────────────────────────────────────────
async def _live_add(source: str, kind: str, title: str) -> str | None:
    """Call NotebookLMClient.notebooks.create + sources.add_*. Returns notebook id or None."""
    async with await _make_client() as client:
        nb = await client.notebooks.create(title)
        if kind == "url":
            await client.sources.add_url(nb.id, source, wait=True)
        elif kind == "file":
            await client.sources.add_file(nb.id, str(Path(source).expanduser()))
        else:
            await client.sources.add_text(nb.id, source)
        return nb.id


async def _live_ask(notebooklm_id: str, question: str) -> str | None:
    async with await _make_client() as client:
        r = await client.chat.ask(notebooklm_id, question)
        # Library API can return either a string or a result object — be lenient.
        return getattr(r, "answer", None) or (str(r) if r else None)


# ─── Commands ───────────────────────────────────────────────────────────────
def cmd_add(args: argparse.Namespace) -> int:
    source = args.source
    kind = detect_source_kind(source)
    title = args.title or (Path(source).stem if kind == "file" else source[:80])
    tags = [t.strip() for t in (args.tags or "").split(",") if t.strip()]
    nb_id = short_id(source) + "-" + slugify(title, 20)

    notebooklm_id: str | None = None
    err: str | None = None
    if _has_notebooklm() and not args.local_only:
        try:
            notebooklm_id = asyncio.run(_live_add(source, kind, title))
        except Exception as e:
            err = f"{type(e).__name__}: {e}"
            notebooklm_id = None
    else:
        err = "library_not_installed" if not _has_notebooklm() else "skipped_per_local_only"

    meta = write_meta(nb_id, title, kind, source, notebooklm_id, tags)
    append_index(nb_id, title, kind, tags, notebooklm_id)

    print(json.dumps({
        "id": nb_id,
        "title": title,
        "kind": kind,
        "notebooklm_id": notebooklm_id,
        "stub": notebooklm_id is None,
        "error": err,
        "meta_path": str(meta.relative_to(ROOT)),
    }, ensure_ascii=False, indent=2))
    return 0


def find_notebook_by_query(query: str) -> str | None:
    if not INDEX_FILE.exists():
        return None
    q = query.lower()
    best, best_score = None, 0
    for line in INDEX_FILE.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or "---" in line or "ID |" in line:
            continue
        cols = [c.strip() for c in line.strip("|").split("|")]
        if len(cols) < 5:
            continue
        nb_id, title, kind, added, tags = cols[0], cols[1], cols[2], cols[3], cols[4]
        hay = f"{title} {tags}".lower()
        score = sum(1 for w in q.split() if w in hay)
        if score > best_score:
            best_score = score
            best = nb_id
    return best


def get_notebooklm_id_for(nb_id: str) -> str | None:
    meta_path = KB_NOTEBOOKS / nb_id / "meta.md"
    if not meta_path.exists():
        return None
    m = re.search(r"^notebooklm_id:\s*(\S+)", meta_path.read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else None


def cmd_ask(args: argparse.Namespace) -> int:
    question = args.question
    nb_id = args.notebook or find_notebook_by_query(question)
    if not nb_id:
        print(json.dumps({"error": "no_notebook_found",
                          "hint": "Run /research first or pass --notebook <id>"}))
        return 1

    nb_dir = KB_NOTEBOOKS / nb_id
    if not nb_dir.exists():
        print(json.dumps({"error": f"notebook_dir_missing: {nb_dir}"}))
        return 2

    answer: str | None = None
    err: str | None = None
    if _has_notebooklm():
        nlid = get_notebooklm_id_for(nb_id)
        if nlid:
            try:
                answer = asyncio.run(_live_ask(nlid, question))
            except Exception as e:
                err = f"{type(e).__name__}: {e}"
        else:
            err = "no_notebooklm_id_in_meta_(stub_entry)"
    else:
        err = "library_not_installed"

    today = dt.date.today().isoformat()
    cache = nb_dir / "summaries" / f"{today}-{slugify(question, 30)}.md"
    cache.write_text(
        "---\n"
        f"name: {today}-{slugify(question, 30)}\n"
        f"notebook: {nb_id}\n"
        f"asked: {today}\n"
        "type: qa-cache\n"
        "tags: [notebooklm, qa]\n"
        "---\n\n"
        f"# Q: {question}\n\n"
        f"**Asked:** {today}\n"
        f"**Notebook:** {nb_id}\n\n"
        f"## A\n\n{answer or '_(NotebookLM unavailable — paste an answer manually or re-run after `notebooklm login`)_'}\n",
        encoding="utf-8",
    )

    print(json.dumps({
        "notebook": nb_id,
        "question": question,
        "answer": answer,
        "cached_at": str(cache.relative_to(ROOT)),
        "stub": answer is None,
        "error": err,
    }, ensure_ascii=False, indent=2))
    return 0 if answer else 3


def cmd_list(_: argparse.Namespace) -> int:
    if not INDEX_FILE.exists():
        print("(no notebooks indexed)")
        return 0
    print(INDEX_FILE.read_text(encoding="utf-8"))
    return 0


def cmd_check(_: argparse.Namespace) -> int:
    """Diagnose: is the library installed, is auth ok, can we ping?"""
    out = {"library_installed": _has_notebooklm(), "auth": None, "error": None}
    if not _has_notebooklm():
        out["hint"] = "pip install 'notebooklm-py[browser]' && playwright install chromium"
    else:
        try:
            async def _ping():
                async with await _make_client() as client:
                    # cheap call — list notebooks (assume client.notebooks.list exists)
                    try:
                        nbs = await client.notebooks.list()
                        return {"ok": True, "count": len(list(nbs)) if nbs is not None else 0}
                    except Exception as e:
                        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
            out["auth"] = asyncio.run(_ping())
        except Exception as e:
            out["error"] = f"{type(e).__name__}: {e}"
            out["hint"] = "Run: notebooklm login  (opens browser for Google sign-in)"
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if (out["library_installed"] and (out.get("auth") or {}).get("ok")) else 1


# ─── Entrypoint ─────────────────────────────────────────────────────────────
def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="notebook_cli", description="NotebookLM bridge for the KB")
    sub = p.add_subparsers(dest="cmd", required=True)

    a = sub.add_parser("add", help="add a source to NotebookLM and the KB index")
    a.add_argument("source", help="file path, URL, or raw text")
    a.add_argument("--title")
    a.add_argument("--tags", help="comma-separated")
    a.add_argument("--local-only", action="store_true",
                   help="skip live NotebookLM call, write stub only")
    a.set_defaults(func=cmd_add)

    q = sub.add_parser("ask", help="ask a notebook")
    q.add_argument("question")
    q.add_argument("--notebook", help="notebook id (auto-detected if omitted)")
    q.set_defaults(func=cmd_ask)

    l = sub.add_parser("list", help="list all indexed notebooks")
    l.set_defaults(func=cmd_list)

    c = sub.add_parser("check", help="diagnose library install + auth")
    c.set_defaults(func=cmd_check)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
