"""Extract the E1 development case: the transcript slice up to the first
context-exhaustion failure on 2026-12-11, from the client transcript database.

The slice is the conversation the model actually saw when the engine refused
the request. It is written as JSONL so the experiment record can cite it by
digest. Source-owned databases are opened read-only and never modified.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import sqlite3
import sys


def extract_slice(db_path: str, session_id: str, before: datetime.datetime) -> list:
    """Return the OpenAI-style messages the model saw before `before`."""
    uri = f"file:{db_path}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    cut = before.timestamp()
    rows = conn.execute(
        "SELECT id, role, created_at, parts FROM messages "
        "WHERE session_id = ? AND created_at < ? ORDER BY created_at",
        (session_id, cut),
    ).fetchall()
    conn.close()
    messages = []
    for _id, role, _created, parts_json in rows:
        parts = json.loads(parts_json)
        if role == "user":
            texts = [p["data"].get("text", "") for p in parts if p.get("type") == "text"]
            content = "\n".join(t for t in texts if t.strip())
            if content.strip():
                messages.append({"role": "user", "content": content})
        elif role == "assistant":
            texts = [p["data"].get("text", "") for p in parts if p.get("type") == "text"]
            content = "\n".join(t for t in texts if t.strip())
            if content.strip():
                messages.append({"role": "assistant", "content": content})
    return messages


def main():
    db = os.path.expanduser("~/git/devcontainers/.crush/crush.db")
    session_id = "ff31fae0-0a7f-46cc-abd8-36c0bde8b98b"
    before = datetime.datetime(2026, 12, 11, 17, 37, 14)
    messages = extract_slice(db, session_id, before)
    out = os.path.join(os.path.dirname(__file__), "..", "evals", "e1", "development-case.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as handle:
        for message in messages:
            handle.write(json.dumps(message, sort_keys=True) + "\n")
    material = "".join(json.dumps(m, sort_keys=True) + "\n" for m in messages)
    digest = hashlib.sha256(material.encode("utf-8")).hexdigest()
    print(f"messages: {len(messages)}")
    print(f"sha256: {digest}")
    print(f"path: {out}")


if __name__ == "__main__":
    main()