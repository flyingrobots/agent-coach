"""Source adapters: read client transcript databases and server logs in place.

Source-owned files are never moved or deleted. Adapters open databases
read-only and parse logs as append-only streams; the ingestion cursor is
an optimisation only.
"""

from __future__ import annotations

import json
import os
import sqlite3
from dataclasses import dataclass
from typing import Iterator, List, Optional
from urllib.parse import quote

from ledger import Observation, observation_identity


@dataclass(frozen=True)
class SourceCursor:
    """Where an incremental ingestion left off. An optimisation, not a guarantee."""

    source_id: str
    position: int = 0


def read_crush_messages(db_path: str, after_rowid: int = 0) -> Iterator[dict]:
    """Yield messages from a client transcript database, read-only.

    The database is opened with a read-only URI; the caller's file is never
    modified. Rows are yielded in rowid order so a cursor can resume.
    """
    uri = "file:" + quote(db_path, safe="/") + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        cur = conn.execute(
            "SELECT rowid, id, session_id, role, model, created_at, parts "
            "FROM messages WHERE rowid > ? ORDER BY rowid",
            (after_rowid,),
        )
        for row in cur:
            yield {
                "rowid": row[0],
                "id": row[1],
                "session_id": row[2],
                "role": row[3],
                "model": row[4],
                "created_at": row[5],
                "parts": json.loads(row[6]) if row[6] else [],
            }
    finally:
        conn.close()


def parse_server_log_line(line: str) -> Optional[dict]:
    """Parse one LM Studio server log line into a structured event, if recognisable.

    Format: [YYYY-MM-DD HH:MM:SS][LEVEL][optional model] message. Returns None
    for blank lines; unrecognisable content becomes an unknown-level event
    rather than being dropped, so malformed lines are visible, never silent.
    """
    stripped = line.rstrip("\n")
    if not stripped:
        return None
    if not stripped.startswith("["):
        return {"level": "unknown", "message": stripped, "parsed": False}
    # Split off the timestamp and level, which are always bracketed first.
    head = stripped[1:]
    ts_end = head.find("]")
    if ts_end < 0:
        return {"level": "unknown", "message": stripped, "parsed": False}
    timestamp = head[:ts_end]
    rest = head[ts_end + 1:]
    if not rest.startswith("["):
        return {"level": "unknown", "message": stripped, "parsed": False}
    level_end = rest.find("]")
    if level_end < 0:
        return {"level": "unknown", "message": stripped, "parsed": False}
    level = rest[1:level_end]
    rest = rest[level_end + 1:]
    model = None
    message = rest
    # An optional model tag is a third bracketed segment: [ts][LEVEL][model] message
    if rest.startswith("["):
        model_end = rest.find("]")
        if model_end >= 0:
            model = rest[1:model_end]
            message = rest[model_end + 1:]
    return {
        "timestamp": timestamp,
        "level": level,
        "model": model,
        "message": message,
        "parsed": True,
    }