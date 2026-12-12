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

# The header line that opens a multi-line JSON completion body in an LM
# Studio server log. The body spans the rest of the header line and the
# following lines until its braces balance.
_BODY_HEADER = "Generated packet: "


def _scan_json_body(lines: List[str], start: int) -> Optional[str]:
    """Return the JSON body text opening at lines[start], or None.

    The body starts at the first '{' on the header line and ends when the
    braces balance, tracked with a string-aware scanner so braces inside
    string values do not count. A body that never balances (a log truncated
    mid-record) returns None: the caller abandons it at the next header line
    and re-scans, so a truncated body's finish reasons are never classified
    (issue #12 risk note: truncated bodies become unknown, never
    misclassified).
    """
    header = lines[start]
    brace_idx = header.find("{")
    if brace_idx < 0:
        return None
    depth = 0
    in_string = False
    escaped = False
    text: List[str] = []
    index = start
    while index < len(lines):
        line = lines[index]
        for char in line:
            if escaped:
                escaped = False
                continue
            if char == "\\":
                escaped = True
                continue
            if char == '"':
                in_string = not in_string
                continue
            if in_string:
                continue
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
        if index == start:
            text.append(line[brace_idx:])
        else:
            text.append(line)
        if depth == 0:
            return "".join(text)
        index += 1
    return None


def _finish_reasons(body: str) -> List[Optional[str]]:
    """Extract each choice's finish_reason from a completion body, or [] on failure.

    A body that fails to parse yields no finish reasons: an unparseable body
    is unknown, never a false incident.
    """
    try:
        parsed = json.loads(body)
    except json.JSONDecodeError:
        return []
    reasons: List[Optional[str]] = []
    for choice in parsed.get("choices", []) or []:
        if isinstance(choice, dict):
            reasons.append(choice.get("finish_reason"))
    return reasons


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
    """Map a parsed server-log event to a machine class, or None.

    The line parser classifies request-failure and client-abort; it never
    returns output-budget-exhaustion, which the body-aware pass detects from
    the multi-line JSON completion bodies (flyingrobots/agent-coach#12). User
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

    A second, body-aware pass reads the multi-line JSON completion bodies the
    line parser cannot see, so a completion record carrying
    `finish_reason: "length"` becomes an output-budget-exhaustion incident
    (flyingrobots/agent-coach#12). The line parser stays as-is; the body pass
    is additive.
    """
    exposure = ExposureWindow()
    exposure.denominator_known = False
    with open(log_path, "r", encoding="utf-8", errors="replace") as handle:
        lines = handle.readlines()
    for lineno, line in enumerate(lines, start=1):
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
    # Body-aware pass: multi-line JSON completion bodies. Each header line
    # opens a fresh body scan; a truncated body whose braces never balance is
    # abandoned at the next header line, so a truncation cannot swallow a
    # later body (issue #12 risk note: truncated bodies become unknown, never
    # misclassified).
    index = 0
    while index < len(lines):
        line = lines[index]
        if _BODY_HEADER in line:
            body = _scan_json_body(lines, index)
            if body is not None:
                for reason in _finish_reasons(body):
                    if reason == "length":
                        exposure.completion_outcomes["output-budget-exhaustion"] = (
                            exposure.completion_outcomes.get("output-budget-exhaustion", 0) + 1
                        )
                        observation = Observation(
                            source_id=source_id,
                            locator=f"{os.path.basename(log_path)}:line:{index + 1}",
                            kind="incident",
                            taxonomy=TAXONOMY_V2,
                            correlation_quality="approximate",
                            payload={
                                "class": "output-budget-exhaustion",
                                "event": {"level": "INFO", "message": "Generated packet"},
                            },
                        )
                        ledger.append(observation)
            index += 1
        else:
            index += 1
    # Server logs cannot prove session boundaries: denominator unknown.
    return exposure