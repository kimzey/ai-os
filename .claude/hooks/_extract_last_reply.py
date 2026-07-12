#!/usr/bin/env python3
"""Extract last assistant text turn from Claude Code transcript.

Reads the hook payload from env var PAYLOAD (JSON string with transcript_path).
Prints the last assistant text content to stdout. Silent on any error.
"""
import json
import os
import sys


def main() -> None:
    raw = os.environ.get("PAYLOAD", "")
    if not raw:
        return
    try:
        payload = json.loads(raw)
    except Exception:
        return

    path = payload.get("transcript_path", "")
    if not path or not os.path.exists(path):
        return

    last_text = ""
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
                if msg.get("type") != "assistant":
                    continue
                content = (msg.get("message") or {}).get("content") or []
                if isinstance(content, str):
                    last_text = content
                    continue
                parts = []
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        parts.append(block.get("text", ""))
                if parts:
                    last_text = "\n".join(parts).strip()
    except Exception:
        return

    if last_text:
        sys.stdout.write(last_text)


if __name__ == "__main__":
    main()
