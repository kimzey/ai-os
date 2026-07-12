#!/usr/bin/env python3
"""Deterministic session distiller for claude-kb-os.

Runs on SessionEnd. Parses the Claude Code transcript, figures out which
project was touched, and updates the working-memory layer:

  kb/state/last-session.md      (overwritten — rolling digest)
  kb/state/now.md               (focus + recently-active + timestamp)
  kb/state/projects/<slug>.md   ("Where I left off" + "Recent activity")
  kb/sessions/<month>/<date>.md (appends a "Session digest" block)

NO LLM is used — this is pure transcript parsing, so cross-session resume
works even if nobody runs /wrap. /wrap adds the qualitative layer on top.

Input: hook payload JSON on stdin OR in $PAYLOAD (session_id, transcript_path,
cwd, reason). Robust by design: any failure exits 0 so it never breaks the hook.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

from kb_textutil import trunc

ROOT = Path(os.environ.get("KB_ROOT", Path.home() / "claude-kb-os"))
STATE = ROOT / "kb" / "state"
PROJECTS = STATE / "projects"
DISTILLED = STATE / ".distilled"

PATH_RE = re.compile(r"/Users/[^\s\"'`)\]}>,]+")
MAX_ACTIVITY = 15
MAX_RECENT = 6
MAX_CANDIDATES = 20   # unchecked "- [ ]" lines kept in _candidates.md
PASTE_THRESHOLD = 1200  # prompts longer than this are pasted content, not the user deciding
WRAP_KEEP = 3  # /wrap blocks kept in last-session.md; older roll to wrap-archive.md
WRAP_BLOCK_RE = re.compile(r"(?=^## Notes \(/wrap\))", re.M)
MARKER_RETENTION_DAYS = 60
STALE_DAYS = 21  # active project untouched this long → status: paused

# ---- prompt-noise filtering (Phase 2 lead item) ----
SKILL_LOADER_RE = re.compile(r"^base directory for this skill:", re.I)
CMD_TEMPLATE_RE = re.compile(r"^#\s*/\w")      # rendered slash-command: "# /standup — …"
IMAGE_REF_RE = re.compile(r"\[Image:\s*source:[^\]]*\]")
INTERRUPT_RE = re.compile(r"^\[request interrupted by user[^\]]*\]$", re.I)
# Real prompts that make useless resume points: bare acks / continue-verbs
# (with optional politeness tails), handoff chores, and the review-bot's fixed
# templates. Templates are anchored to the full bot phrasing so a hand-typed
# "re-review my plan" stays a valid resume point.
_ACK_CORE = (r"(continue|ok(ay)?|yes|y|โอเค|ครับ|คับ|จัดไป|เอาเลย|ทำเลย|แก้เลย|"
             r"ลุยเลย|ลุยต่อ|ทำต่อ|ต่องาน|ไปต่อ)")
_ACK_TAIL = r"(\s*(เลย|ต่อ|ครับ|คับ|ค่ะ|นะ|จ้า))*"
JUNK_THREAD_RE = re.compile(
    r"^" + _ACK_CORE + _ACK_TAIL + r"$"
    r"|^(stop\s+)?create handoff\b.*$"
    r"|^re-review this merge request\b.*$"
    r"|^review this merge request:?.*$", re.I)


def _clean_prompt(txt: str) -> str:
    """Strip noise from a user turn; return '' if it isn't a real user prompt.

    Non-user turns: tool results, <agent-message>/<command-*> wrappers, local-command
    caveat blocks, Skill-tool loader payloads, rendered slash-command templates,
    image-placeholder-only pastes."""
    t = txt.strip()
    if not t:
        return ""
    if t.startswith("<") or "tool_result" in t[:40]:
        return ""
    if t.lower().startswith("caveat:"):
        return ""
    if INTERRUPT_RE.match(t):
        return ""
    first = t.splitlines()[0].strip()
    if SKILL_LOADER_RE.match(first) or CMD_TEMPLATE_RE.match(first):
        return ""
    t = IMAGE_REF_RE.sub("", t).strip()
    return t


def _load_payload() -> dict:
    raw = os.environ.get("PAYLOAD", "")
    if not raw:
        try:
            raw = sys.stdin.read()
        except Exception:
            raw = ""
    try:
        return json.loads(raw) if raw.strip() else {}
    except Exception:
        return {}


def _today():
    now = dt.datetime.now()
    return now.strftime("%Y-%m-%d"), now.strftime("%H:%M"), now.strftime("%Y-%m")


def _parse_transcript(path: str):
    """Return (prompts, last_reply, edited_files, commands, cwds)."""
    prompts, edited, commands, cwds = [], [], [], []
    last_reply = ""
    if not path or not os.path.exists(path):
        return prompts, last_reply, edited, commands, cwds
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                except Exception:
                    continue
                cwd = msg.get("cwd")
                if cwd:
                    cwds.append(cwd)
                mtype = msg.get("type")
                content = (msg.get("message") or {}).get("content")
                if mtype == "user":
                    txt = _clean_prompt(_text_of(content))
                    if txt:
                        prompts.append(txt)
                elif mtype == "assistant":
                    if isinstance(content, list):
                        for b in content:
                            if not isinstance(b, dict):
                                continue
                            if b.get("type") == "text" and b.get("text", "").strip():
                                last_reply = b["text"].strip()
                            elif b.get("type") == "tool_use":
                                _harvest_tool(b, edited, commands)
                    else:
                        t = _text_of(content)
                        if t.strip():
                            last_reply = t.strip()
    except Exception:
        pass
    return prompts, last_reply, edited, commands, cwds


def _text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for b in content:
            if isinstance(b, dict) and b.get("type") == "text":
                parts.append(b.get("text", ""))
            elif isinstance(b, str):
                parts.append(b)
        return "\n".join(parts)
    return ""


def _harvest_tool(block: dict, edited: list, commands: list) -> None:
    name = block.get("name", "")
    inp = block.get("input") or {}
    if name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        fp = inp.get("file_path") or inp.get("path") or inp.get("notebook_path")
        if fp:
            edited.append(fp)
    elif name == "Bash":
        cmd = (inp.get("command") or "").strip()
        if cmd:
            commands.append(cmd)


def _read_project_paths():
    """Return list of (slug, path, file) for known projects with a path."""
    out = []
    if not PROJECTS.is_dir():
        return out
    for fp in sorted(PROJECTS.glob("*.md")):
        try:
            text = fp.read_text(encoding="utf-8")
        except Exception:
            continue
        slug = fp.stem
        m = re.search(r"^path:\s*(.+)$", text, re.M)
        path = ""
        if m:
            cand = m.group(1).strip()
            if cand.startswith("/"):
                path = cand.rstrip("/")
        out.append((slug, path, fp))
    return out


def _detect_project(cwds, prompts, edited, commands):
    """Best-effort: which known project did this session touch?"""
    known = _read_project_paths()
    if not known:
        return None
    # gather all candidate absolute paths seen this session
    cands = list(cwds) + list(edited)
    blob = "\n".join(prompts + commands)
    cands += PATH_RE.findall(blob)
    cands = [c.rstrip("/") for c in cands if c]

    best, best_score = None, 0
    for slug, ppath, _ in known:
        if not ppath:
            continue
        score = 0
        for c in cands:
            if c == ppath or c.startswith(ppath + "/"):
                score += 2  # strong: under the project tree
            elif slug in c:
                score += 1
        if score > best_score:
            best, best_score = slug, score
    if best:
        return best
    # cwd inside KB root with no external match → this is ai-os work
    kb = str(ROOT).rstrip("/")
    if any(c == kb or c.startswith(kb + "/") for c in cwds):
        for slug, ppath, _ in known:
            if ppath == kb:
                return slug
    return None


ONBOARD_MIN_SESSIONS = 2  # distills seen in a repo before a project stub is created


def _pending_onboards() -> dict:
    pf = DISTILLED / "onboard-pending.json"
    try:
        return json.loads(pf.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_pending_onboards(d: dict) -> None:
    try:
        (DISTILLED / "onboard-pending.json").write_text(
            json.dumps(d, indent=1), encoding="utf-8")
    except Exception:
        pass


def _auto_onboard(cwds, edited, today):
    """If real work happened in a git repo with no project file yet, create a stub
    so the first session in a NEW repo is captured instead of dropped (W2/W5).

    Guarded: a repo must be seen in ONBOARD_MIN_SESSIONS distills before the stub is created — one-off visits don't pollute kb/state/projects/."""
    kb = str(ROOT).rstrip("/")
    # candidate roots: any cwd / edited-file dir outside the KB
    cands = []
    for c in list(cwds) + [str(Path(f).parent) for f in edited]:
        c = c.rstrip("/")
        if c and c != kb and not c.startswith(kb + "/"):
            cands.append(c)
    for c in cands:
        # walk up to the git repo root
        p = Path(c)
        root = None
        for anc in [p, *p.parents]:
            if (anc / ".git").exists():
                root = anc
                break
        if not root:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", root.name.lower()).strip("-") or "project"
        pf = PROJECTS / f"{slug}.md"
        if pf.exists():
            return slug
        pending = _pending_onboards()
        seen = pending.get(str(root), 0) + 1
        if seen < ONBOARD_MIN_SESSIONS:
            pending[str(root)] = seen
            _save_pending_onboards(pending)
            return None
        pending.pop(str(root), None)
        _save_pending_onboards(pending)
        try:
            pf.write_text(
                f"---\nproject: {slug}\npath: {root}\nstatus: active\nupdated: {today}\n"
                f"tags: [auto-onboarded]\n---\n# {slug}\n\n"
                f"**Goal:** _(TBD — set with `/continue {slug}` or edit here)_\n\n"
                f"## Where I left off\n_(auto-onboarded {today} — first session detected in this repo)_\n\n"
                f"## Next action\n- define the goal / next step\n\n"
                f"## Key decisions\n- (none yet)\n\n"
                f"## Recent activity\n<!-- distill appends newest-first below -->\n",
                encoding="utf-8",
            )
            return slug
        except Exception:
            return None
    return None


THAI_Q_TAIL_RE = re.compile(
    r"(มั้ย|ไหม|มั๊ย|เหรอ|หรอ|รึเปล่า|หรือเปล่า|หรือยัง|หรือไม่|อะไร|ยังไง|อย่างไร|ทำไม)$")


def _is_question(line: str) -> bool:
    """Thai questions end in particles, not '?' — check both."""
    s = line.strip()
    if "?" in s:
        return True
    return bool(THAI_Q_TAIL_RE.search(s.rstrip(" !.…")))


def _capture_decision_candidates(prompts, slug, today):
    """Flag likely decisions for /decide follow-up (W3 — capture the WHY).
    Line-level match: records the sentence that sounds like a decision, skips
    paste-sized prompts (articles/logs), and caps the file at MAX_CANDIDATES."""
    sig = re.compile(
        r"(ตัดสินใจ|เลือกใช้|เลือกที่จะ|go with|instead of|decided to|decide to|"
        r"we'?ll use|let'?s use|ใช้ตัวนี้|ไปทาง|เอาแบบ)", re.I)
    hits = []
    for p in prompts:
        if len(p) > PASTE_THRESHOLD:
            continue
        for ln in p.splitlines():
            if sig.search(ln) and not _is_question(ln):
                hits.append(ln)
                break
    if not hits:
        return
    cf = ROOT / "kb" / "decisions" / "_candidates.md"
    head = ("# Decision candidates\n\n"
            "> Auto-flagged by distill when a session sounds like a decision was made.\n"
            "> Promote the real ones with `/decide`; delete the noise.\n")
    existing = cf.read_text(encoding="utf-8") if cf.exists() else head
    body = _first_line(hits[-1], 110)
    if body and body not in existing:
        existing = existing.rstrip() + f"\n- [ ] {today} ({slug or '?'}) — {body}\n"
        cf.write_text(_cap_candidates(existing, MAX_CANDIDATES), encoding="utf-8")


def _cap_candidates(text: str, keep: int) -> str:
    """Drop the OLDEST unchecked '- [ ]' lines beyond `keep`. Checked lines stay."""
    lines = text.splitlines()
    boxes = [i for i, l in enumerate(lines) if l.lstrip().startswith("- [ ]")]
    if len(boxes) <= keep:
        return text if text.endswith("\n") else text + "\n"
    drop = set(boxes[: len(boxes) - keep])
    kept = [l for i, l in enumerate(lines) if i not in drop]
    return "\n".join(kept) + "\n"


def _first_line(s: str, n: int = 120) -> str:
    line = s.strip().splitlines()[0] if s.strip() else ""
    line = re.sub(r"\s+", " ", line)
    return trunc(line, n)


def _pick_open_thread(prompts) -> str:
    """Newest prompt line that works as a resume point — acks/echoes don't.

    Scans lines within each prompt so "ok\n<real instruction>" resumes from
    the instruction, not nothing."""
    for p in reversed(prompts):
        for ln in p.splitlines():
            line = re.sub(r"\s+", " ", ln).strip()
            if not line or JUNK_THREAD_RE.match(line):
                continue
            return trunc(line, 120)
    return ""


STUB_NEXT = "define the goal / next step"


def _extract_next_action(project_text: str) -> str:
    """First real bullet under '## Next action' — placeholders don't count."""
    ms = re.search(r"^##\s+Next action\s*\n(.*?)(?=^##\s|\Z)", project_text, re.S | re.M)
    if not ms:
        return ""
    for ln in ms.group(1).splitlines():
        s = ln.strip().lstrip("-").strip()
        if not s or s.startswith("(") or s.startswith("_("):
            continue
        if s.lower() == STUB_NEXT:
            continue
        return trunc(re.sub(r"\s+", " ", s), 120)
    return ""


def _replace_section(text: str, heading: str, new_body: str) -> str:
    """Replace the body under a '## heading' up to the next '## ' or EOF."""
    pat = re.compile(
        r"(^##\s+" + re.escape(heading) + r"\s*\n)(.*?)(?=^##\s|\Z)",
        re.S | re.M,
    )
    if pat.search(text):
        return pat.sub(lambda m: m.group(1) + new_body, text, count=1)
    return text  # heading not found → leave file untouched


def _bump_frontmatter_date(text: str, today: str) -> str:
    return re.sub(r"^updated:\s*.*$", f"updated: {today}", text, count=1, flags=re.M)


def _set_status(text: str, status: str) -> str:
    return re.sub(r"^status:\s*.*$", f"status: {status}", text, count=1, flags=re.M)


def _auto_pause_stale(today: str) -> None:
    """Flip active projects with updated: > STALE_DAYS ago to paused.
    Touching the project again (distill/. /wrap) reactivates it."""
    try:
        cutoff = dt.date.fromisoformat(today) - dt.timedelta(days=STALE_DAYS)
    except ValueError:
        return
    for fp in PROJECTS.glob("*.md"):
        try:
            t = fp.read_text(encoding="utf-8")
            if not re.search(r"^status:\s*active\s*$", t, re.M):
                continue
            m = re.search(r"^updated:\s*(\d{4}-\d{2}-\d{2})", t, re.M)
            if not m or dt.date.fromisoformat(m.group(1)) >= cutoff:
                continue
            fp.write_text(_set_status(t, "paused"), encoding="utf-8")
        except Exception:
            continue


def _cap_wrap_notes(notes: str, keep: int = WRAP_KEEP):
    """Split /wrap-owned notes into (kept, overflow). Blocks are newest-first."""
    if not notes.strip():
        return notes, ""
    parts = WRAP_BLOCK_RE.split(notes)
    pre, blocks = parts[0], parts[1:]
    if len(blocks) <= keep:
        return notes, ""
    return pre + "".join(blocks[:keep]), "".join(blocks[keep:])


def _prune_markers(days: int = MARKER_RETENTION_DAYS) -> None:
    """Delete .distilled/ session markers older than `days` (mtime).
    Idempotency only needs recent markers; 485 have piled up since May."""
    cutoff = dt.datetime.now().timestamp() - days * 86400
    try:
        for f in DISTILLED.iterdir():
            if f.name == "onboard-pending.json":
                continue
            try:
                if f.is_file() and f.stat().st_mtime < cutoff:
                    f.unlink()
            except Exception:
                continue
    except Exception:
        pass


def main() -> None:
    payload = _load_payload()
    # Never persist a bare 'nosid' marker (it would permanently skip all id-less runs).
    sid = payload.get("session_id") or f"nosid-{int(dt.datetime.now().timestamp())}"
    session_id = sid.replace("/", "_")
    transcript = payload.get("transcript_path", "")

    today, now_hm, month = _today()

    # idempotency: one distill per session_id
    DISTILLED.mkdir(parents=True, exist_ok=True)
    marker = DISTILLED / session_id
    if marker.exists():
        return

    prompts, last_reply, edited, commands, cwds = _parse_transcript(transcript)
    edited_u = list(dict.fromkeys(edited))  # unique, ordered

    if not prompts and not edited_u:
        return  # nothing meaningful happened

    slug = _detect_project(cwds, prompts, edited, commands)
    if not slug and edited_u:
        slug = _auto_onboard(cwds, edited_u, today)  # new repo? capture it instead of dropping
    open_thread = _pick_open_thread(prompts)
    files_short = [Path(f).name for f in edited_u][:8]

    # project goal + next-action (used to keep now.md's body lines in sync)
    proj_goal, proj_next = "", ""
    if slug:
        pf0 = PROJECTS / f"{slug}.md"
        if pf0.exists():
            pt = pf0.read_text(encoding="utf-8", errors="ignore")
            mg = re.search(r"\*\*Goal:\*\*\s*(.+)", pt)
            if mg:
                proj_goal = re.sub(r"\s+", " ", mg.group(1)).strip().replace("**", "")[:100]
            proj_next = _extract_next_action(pt)

    # ---- last-session.md (auto block; preserve the /wrap-owned notes below a sentinel) ----
    try:
        lsf = STATE / "last-session.md"
        SENTINEL = "<!-- wrap-notes -->"
        old_notes = ""
        if lsf.exists():
            prev = lsf.read_text(encoding="utf-8", errors="ignore")
            if SENTINEL in prev:
                old_notes = prev.split(SENTINEL, 1)[1].lstrip("\n")
        digest = [
            "---",
            f"updated: {today}",
            f"session_date: {today}",
            f"project: {slug or 'unknown'}",
            "---",
            "# Last session digest",
            "",
            "> Auto-written by `scripts/distill_session.py` on SessionEnd. SessionStart shows this so you don't re-explain.",
            "> Everything under the wrap-notes marker is owned by `/wrap` and survives every distill.",
            "",
            f"**Date:** {today} · **Project:** {slug or '_unattributed_'} · **Prompts:** {len(prompts)}",
            "",
            "**Files touched:** " + (", ".join(files_short) if files_short else "_none_"),
            "",
            "**Open thread (where to resume):**",
            f"- {open_thread}" if open_thread else "- _n/a_",
            "",
            "**Last reply (head):**",
            ("> " + _first_line(last_reply, 200)) if last_reply else "> _n/a_",
            "",
            SENTINEL,
        ]
        text = "\n".join(digest) + "\n"
        if old_notes:
            kept, overflow = _cap_wrap_notes(old_notes)
            if overflow:
                try:
                    arch = STATE / "wrap-archive.md"
                    prev = arch.read_text(encoding="utf-8") if arch.exists() else (
                        "# Wrap archive\n\n> Older /wrap blocks rolled out of "
                        "last-session.md by distill (newest kept there).\n")
                    arch.write_text(prev.rstrip() + "\n\n" + overflow.strip() + "\n",
                                    encoding="utf-8")
                except Exception:
                    pass
            text += kept
        else:
            text += "## Notes (/wrap)\n_(run `/wrap` to add what worked / didn't / decided)_\n"
        lsf.write_text(text, encoding="utf-8")
    except Exception:
        pass

    # ---- now.md (focus frontmatter + body lines + recently-active) ----
    try:
        nowf = STATE / "now.md"
        if nowf.exists() and slug:
            t = nowf.read_text(encoding="utf-8")
            t = _bump_frontmatter_date(t, today)
            t = re.sub(r"^focus:\s*.*$", f"focus: {slug}", t, count=1, flags=re.M)
            # keep the human-readable body lines in sync (resume_brief reads these first)
            focus_txt = f"[{slug}](projects/{slug}.md)" + (f" — {proj_goal}" if proj_goal else "")
            t = re.sub(r"(\*\*📍 Focus:\*\*).*", lambda m: m.group(1) + " " + focus_txt, t, count=1)
            # Next action may ONLY come from the project file — never the raw last
            # prompt (often a question/done-note). No value → keep the previous line.
            if proj_next:
                t = re.sub(r"(\*\*▶ Next action:\*\*).*", lambda m: m.group(1) + " " + proj_next, t, count=1)
            # update recently-active list under that heading
            recent_line = f"- {slug} — {today}"
            m = re.search(r"(\*\*🗂 Recently active.*?\*\*\n)(.*?)(?=\n\n|\n_|\Z)", t, re.S)
            if m:
                existing = [l for l in m.group(2).splitlines() if l.strip().startswith("- ") and slug not in l]
                merged = ([recent_line] + existing)[:MAX_RECENT]
                t = t[: m.start(2)] + "\n".join(merged) + "\n" + t[m.end(2):]
            t = re.sub(r"\n{3,}", "\n\n", t)  # don't accumulate blank lines
            nowf.write_text(t, encoding="utf-8")
    except Exception:
        pass

    # ---- projects/<slug>.md (where-left-off + recent activity) ----
    try:
        if slug:
            pf = PROJECTS / f"{slug}.md"
            if pf.exists():
                t = pf.read_text(encoding="utf-8")
                t = _bump_frontmatter_date(t, today)
                if not re.search(r"^status:\s*active\s*$", t, re.M):
                    t = _set_status(t, "active")  # touched → reactivate
                left = open_thread or "(see recent activity)"
                files_note = (" · files: " + ", ".join(files_short)) if files_short else ""
                body = f"(auto {today}) {left}{files_note}\n\n"
                t = _replace_section(t, "Where I left off", body)
                # prepend activity bullet, trim
                act_line = f"- {today} — {open_thread or 'worked'}" + (
                    f" ({len(edited_u)} files)" if edited_u else ""
                )
                m = re.search(r"(<!--\s*distill appends.*?-->\n)", t)
                if m:
                    after = t[m.end():]
                    bullets = [l for l in after.splitlines() if l.strip().startswith("- ")]
                    bullets = ([act_line] + bullets)[:MAX_ACTIVITY]
                    t = t[: m.end()] + "\n".join(bullets) + "\n"
                t = re.sub(r"\n{3,}", "\n\n", t)
                pf.write_text(t, encoding="utf-8")
    except Exception:
        pass

    # ---- lifecycle: auto-pause projects idle > STALE_DAYS ----
    try:
        _auto_pause_stale(today)
    except Exception:
        pass

    # ---- flag likely decisions for /decide follow-up (W3) ----
    try:
        _capture_decision_candidates(prompts, slug, today)
    except Exception:
        pass

    # ---- append digest to session log ----
    try:
        log = ROOT / "kb" / "sessions" / month / f"{today}.md"
        if log.exists():
            block = [
                "",
                f"## 🧩 Session digest — {today} {now_hm}",
                f"- **Project:** {slug or '_unattributed_'} · **Prompts:** {len(prompts)} · **Files:** {len(edited_u)}",
            ]
            if files_short:
                block.append("- **Touched:** " + ", ".join(files_short))
            if open_thread:
                block.append(f"- **Resume from:** {open_thread}")
            with open(log, "a", encoding="utf-8") as f:
                f.write("\n".join(block) + "\n")
    except Exception:
        pass

    try:
        marker.write_text(f"{today} {now_hm}\n", encoding="utf-8")
    except Exception:
        pass

    _prune_markers()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass  # never break the hook
