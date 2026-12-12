"""Tests for the body-aware output-budget detector: the multi-line JSON body
pass that the v1 line parser cannot see."""

from __future__ import annotations

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ingest import ingest_server_log
from ledger import Ledger


@pytest.fixture
def body_log(tmp_path):
    """A server log with multi-line Generated packet bodies, one length finish."""
    path = str(tmp_path / "2026-12-08.1.log")
    lines = [
        "[2026-12-08 22:19:30][INFO][qwen/qwen4-35b-a3b] Streaming response...",
        "[2026-12-08 22:19:30][INFO][qwen/qwen4-35b-a3b] Generated packet: {",
        '  "id": "chatcmpl-abc",',
        '  "object": "chat.completion.chunk",',
        '  "choices": [',
        "    {",
        '      "index": 0,',
        '      "delta": {},',
        '      "finish_reason": "length"',
        "    }",
        "  ]",
        "}",
        "[2026-12-08 22:19:31][INFO][qwen/qwen4-35b-a3b] Generated packet: {",
        '  "id": "chatcmpl-def",',
        '  "object": "chat.completion.chunk",',
        '  "choices": [',
        "    {",
        '      "index": 0,',
        '      "delta": {},',
        '      "finish_reason": "stop"',
        "    }",
        "  ]",
        "}",
        "[2026-12-08 22:19:32][ERROR][Server Error] Prediction failed: AbortError: This operation was aborted",
    ]
    with open(path, "w") as handle:
        handle.write("\n".join(lines) + "\n")
    return path


class TestBodyAwareDetector:
    def test_length_finish_is_detected(self, body_log, tmp_path):
        """A completion record carrying finish_reason: "length" is an incident."""
        ledger = Ledger(str(tmp_path / "ledger.jsonl"))
        ingest_server_log(body_log, "lmstudio:server-log", ledger)
        records = ledger.records()
        classes = [r["payload"]["class"] for r in records]
        assert classes.count("output-budget-exhaustion") == 1

    def test_stop_finish_is_not_an_incident(self, body_log, tmp_path):
        ledger = Ledger(str(tmp_path / "ledger.jsonl"))
        ingest_server_log(body_log, "lmstudio:server-log", ledger)
        records = ledger.records()
        classes = [r["payload"]["class"] for r in records]
        # The fixture carries one length body and one stop body: exactly one
        # incident, and the stop body contributes none.
        assert classes.count("output-budget-exhaustion") == 1

    def test_truncated_body_is_unknown_never_misclassified(self, tmp_path):
        """A body truncated in the log becomes unknown, never a false incident."""
        path = str(tmp_path / "truncated.log")
        lines = [
            "[2026-12-08 22:19:30][INFO][qwen/qwen4-35b-a3b] Generated packet: {",
            '  "id": "chatcmpl-abc",',
            '  "choices": [',
            "    {",
            '      "finish_reason": "length"',
            # The body is truncated here: no closing brace, no end of choices.
        ]
        with open(path, "w") as handle:
            handle.write("\n".join(lines) + "\n")
        ledger = Ledger(str(tmp_path / "ledger.jsonl"))
        ingest_server_log(path, "lmstudio:server-log", ledger)
        records = ledger.records()
        classes = [r["payload"]["class"] for r in records]
        # A truncated body must not produce an output-budget-exhaustion incident.
        assert "output-budget-exhaustion" not in classes

    def test_double_ingestion_no_duplicates(self, body_log, tmp_path):
        ledger = Ledger(str(tmp_path / "ledger.jsonl"))
        ingest_server_log(body_log, "lmstudio:server-log", ledger)
        first = len(ledger.records())
        ingest_server_log(body_log, "lmstudio:server-log", ledger)
        assert len(ledger.records()) == first

    def test_real_december_log_yields_at_least_one_incident(self, tmp_path):
        """Issue #12 acceptance: a real December log yields at least one incident."""
        real_log = os.path.expanduser("~/.lmstudio/server-logs/2026-12/2026-12-08.1.log")
        if not os.path.exists(real_log):
            pytest.skip("real December log not available")
        ledger = Ledger(str(tmp_path / "ledger.jsonl"))
        ingest_server_log(real_log, "lmstudio:real", ledger)
        records = ledger.records()
        classes = [r["payload"]["class"] for r in records]
        assert classes.count("output-budget-exhaustion") >= 1

    def test_brace_inside_string_value_does_not_break_scanner(self, tmp_path):
        """A string value containing an unbalanced brace must not defeat the scanner.

        Pins the string-aware scanner: a mutant that ignores string state would
        count the brace inside the value, never balance the body, and miss the
        incident (Moriarty M-F-2).
        """
        path = str(tmp_path / "stringy.log")
        lines = [
            "[2026-12-08 22:19:30][INFO][m] Generated packet: {",
            '  "id": "chatcmpl-abc",',
            '  "content": "a { brace that never closes inside a string",',
            '  "choices": [',
            "    {",
            '      "finish_reason": "length"',
            "    }",
            "  ]",
            "}",
        ]
        with open(path, "w") as handle:
            handle.write("\n".join(lines) + "\n")
        ledger = Ledger(str(tmp_path / "ledger.jsonl"))
        ingest_server_log(path, "lmstudio:server-log", ledger)
        records = ledger.records()
        classes = [r["payload"]["class"] for r in records]
        assert classes.count("output-budget-exhaustion") == 1

    def test_length_finish_in_a_stop_body_is_not_a_length_incident(self, tmp_path):
        """A body whose only finish reason is "stop" yields no incident.

        Pins the length-matches-stop mutant: a mutant that treats any non-null
        finish reason as a length would produce a false incident here.
        """
        path = str(tmp_path / "stop.log")
        lines = [
            "[2026-12-08 22:19:30][INFO][m] Generated packet: {",
            '  "id": "chatcmpl-abc",',
            '  "choices": [',
            "    {",
            '      "finish_reason": "stop"',
            "    }",
            "  ]",
            "}",
        ]
        with open(path, "w") as handle:
            handle.write("\n".join(lines) + "\n")
        ledger = Ledger(str(tmp_path / "ledger.jsonl"))
        ingest_server_log(path, "lmstudio:server-log", ledger)
        records = ledger.records()
        classes = [r["payload"]["class"] for r in records]
        assert "output-budget-exhaustion" not in classes

    def test_truncated_body_returns_none_from_scanner(self):
        """A body that never balances yields None from the scanner.

        Pins the truncate-never-returns-none mutant: a mutant that returns the
        partial text instead of None would still yield no incident here (the
        partial text fails to parse), but the contract is that an unbalanced
        body is unknown, which the scanner expresses as None.
        """
        from ingest import _scan_json_body

        lines = [
            "[2026-12-08 22:19:30][INFO][m] Generated packet: {",
            '  "id": "chatcmpl-abc",',
            '  "choices": [',
            "    {",
            '      "finish_reason": "length"',
        ]
        assert _scan_json_body(lines, 0) is None