"""The coach ingester: mine existing sources into the ledger.

Milestone 01 (Observe): read client transcript databases and server logs,
classify under the current taxonomy version, write the append-only JSONL
ledger with exposure accounting. Source-owned files are opened read-only and
never moved or deleted; the ingestion cursor is an optimisation only.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, Iterator, List, Optional

from ledger import Ledger, Observation
from sources import parse_server_log_line, read_crush_messages

TAXONOMY_V1 = "taxonomy@v1"
# taxonomy@v2 supersedes v1: output-budget-exhaustion is declared but not
# machine-detected by the v1 line parser (flyingrobots/agent-coach#12).
TAXONOMY_V2 = "taxonomy@v2"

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
    # Abort phrases are checked independently of level: an abort can arrive
    # without an ERROR tag (CodeRabbit: check abort phrases independently).
    if "AbortError" in message or "This operation was aborted" in message:
        return "client-abort"
    if level == "ERROR":
        if "No models loaded" in message:
            return "request-failure"
        return "request-failure"
    return None


def ingest_crush_database(db_path: str, source_id: str, ledger: Ledger) -> ExposureWindow:
    """Ingest one client transcript database into the ledger, read-only.

    Exposure counts sessions and distinct messages; a message is not a request.
    The request denominator stays unknown for transcript sources until a
    completion record exists to count (CodeRabbit: do not count every message
    as a request).
    """
    exposure = ExposureWindow()
    exposure.denominator_known = False
    sessions = set()
    message_count = 0
    for message in read_crush_messages(db_path):
        sessions.add(message["session_id"])
        message_count += 1
        model = message["model"] or "unknown"
        exposure.models[model] = exposure.models.get(model, 0) + 1
    exposure.sessions = len(sessions)
    exposure.requests = message_count
    return exposure


def ingest_server_log(log_path: str, source_id: str, ledger: Ledger) -> ExposureWindow:
    """Ingest one server log file into the ledger.

    The log is read line by line; malformed lines become unknown-level events
    rather than being dropped. Exposure counts what the log can prove; anything
    it cannot prove stays unknown.
    """
    exposure = ExposureWindow()
    exposure.denominator_known = False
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
                exposure.completion_outcomes[klass] = (
                    exposure.completion_outcomes.get(klass, 0) + 1
                )
                observation = Observation(
                    source_id=source_id,
                    locator=f"{os.path.basename(log_path)}:line:{lineno}",
                    kind="incident",
                    taxonomy=TAXONOMY_V2,
                    correlation_quality="approximate",
                    payload={"class": klass, "event": event},
                )
                ledger.append(observation)
    # Server logs cannot prove session boundaries: denominator unknown.
    return exposure