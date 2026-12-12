"""The coach ingester: mine existing sources into the ledger.

Milestone 01 (Observe): read client transcript databases and server logs,
classify under taxonomy v1, write the append-only JSONL ledger with
exposure accounting. Source-owned files are opened read-only and never
moved or deleted; the ingestion cursor is an optimisation only.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, Iterator, List, Optional

from ledger import Ledger, Observation
from sources import parse_server_log_line, read_crush_messages

TAXONOMY_V1 = "taxonomy@v1"

# v1 machine-defined incident classes (RFC 0001 §6).
MACHINE_CLASSES = ("output-budget-exhaustion", "request-failure", "client-abort")


@dataclass
class ExposureWindow:
    """Exposure statistics for one observation window.

    Rates need denominators: where the denominator is unknown, the rate is
    unknown, and that unknown is recorded, not guessed.
    """

    sessions: int = 0
    requests: int = 0
    tool_invocations: int = 0
    completion_outcomes: Dict[str, int] = field(default_factory=dict)
    models: Dict[str, int] = field(default_factory=dict)
    denominator_known: bool = True

    def to_payload(self) -> dict:
        return {
            "sessions": self.sessions,
            "requests": self.requests,
            "tool_invocations": self.tool_invocations,
            "completion_outcomes": self.completion_outcomes,
            "models": self.models,
            "denominator_known": self.denominator_known,
        }


def classify_server_log_event(event: dict) -> Optional[str]:
    """Map a parsed server-log event to a v1 machine class, or None.

    Only the three machine-defined v1 classes are classified here; user
    correction and sentiment are judgement-class and are not machine-detected.
    """
    if not event.get("parsed"):
        return None
    message = event.get("message", "")
    level = event.get("level", "")
    if "finish_reason" in message and '"length"' in message:
        return "output-budget-exhaustion"
    if level == "ERROR":
        if "No models loaded" in message:
            return "request-failure"
        if "AbortError" in message or "This operation was aborted" in message:
            return "client-abort"
        return "request-failure"
    return None


def ingest_crush_database(db_path: str, source_id: str, ledger: Ledger) -> ExposureWindow:
    """Ingest one client transcript database into the ledger, read-only."""
    exposure = ExposureWindow()
    sessions = set()
    for message in read_crush_messages(db_path):
        sessions.add(message["session_id"])
        exposure.requests += 1
        exposure.models[message["model"] or "unknown"] = (
            exposure.models.get(message["model"] or "unknown", 0) + 1
        )
        # v1: every message is exposure, not yet an incident. Incident detection
        # for transcripts happens at review (judgement) or via flags.
    exposure.sessions = len(sessions)
    return exposure


def ingest_server_log(log_path: str, source_id: str, ledger: Ledger) -> ExposureWindow:
    """Ingest one server log file into the ledger.

    The log is read line by line; malformed lines become unknown-level events
    rather than being dropped. Exposure counts what the log can prove; anything
    it cannot prove stays unknown.
    """
    exposure = ExposureWindow()
    with open(log_path, "r", encoding="utf-8", errors="replace") as handle:
        for lineno, line in enumerate(handle, start=1):
            event = parse_server_log_line(line)
            if event is None:
                continue
            exposure.requests += 1
            model = event.get("model")
            if model:
                exposure.models[model] = exposure.models.get(model, 0) + 1
            klass = classify_server_log_event(event)
            if klass:
                observation = Observation(
                    source_id=source_id,
                    locator=f"{os.path.basename(log_path)}:line:{lineno}",
                    kind="incident",
                    taxonomy=TAXONOMY_V1,
                    correlation_quality="approximate",
                    payload={"class": klass, "event": event},
                )
                ledger.append(observation)
    # Server logs cannot prove session boundaries: denominator unknown.
    exposure.denominator_known = False
    return exposure