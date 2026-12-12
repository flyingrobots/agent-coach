"""Tests for the ingestion pipeline: classification, exposure, source safety."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ingest import (
    TAXONOMY_V1,
    ExposureWindow,
    classify_server_log_event,
    ingest_crush_database,
    ingest_server_log,
)
from ledger import Ledger


@pytest.fixture
def ledger_path(tmp_path):
    return str(tmp_path / "ledger.jsonl")


@pytest.fixture
def crush_db(tmp_path):
    path = str(tmp_path / "crush.db")
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE messages (id TEXT PRIMARY KEY, session_id TEXT NOT NULL, "
        "role TEXT NOT NULL, parts TEXT DEFAULT '[]', model TEXT, "
        "created_at INTEGER NOT NULL)"
    )
    for i in range(6):
        conn.execute(
            "INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)",
            (f"msg-{i}", f"ses-{i % 2}", "user", "[]", "m1", 1000 + i),
        )
    conn.commit()
    conn.close()
    return path


@pytest.fixture
def server_log(tmp_path):
    path = str(tmp_path / "2026-12-08.1.log")
    lines = [
        "[2026-12-08 22:31:01][INFO][qwen/qwen4-35b-a3b] Streaming response...",
        '[2026-12-08 22:31:02][INFO][qwen/qwen4-35b-a3b] Generated packet: {"finish_reason": "length"}',
        "[2026-12-08 22:31:03][ERROR][google/gemma-4-e4b] The number of tokens to keep from the initial prompt is greater than the context length.",
        "[2026-12-08 22:31:04][ERROR][Server Error] Prediction failed: AbortError: This operation was aborted",
        "garbage line without structure",
        "",
    ]
    with open(path, "w") as handle:
        handle.write("\n".join(lines) + "\n")
    return path


class TestClassification:
    def test_output_budget_exhaustion_not_machine_detected_in_v1(self):
        """CodeRabbit: compare the finish_reason value, not independent substrings.

        Real LM Studio logs put finish_reason in multi-line JSON body lines the
        line parser cannot see (Baker Street F-5); the value-comparison detector
        is the F-5 follow-up issue, so v1 classifies nothing from these lines.
        """
        event = {"parsed": True, "level": "INFO", "message": 'Generated packet: {"finish_reason": "length"}'}
        assert classify_server_log_event(event) is None

    def test_request_failure_detected(self):
        event = {"parsed": True, "level": "ERROR", "message": "No models loaded. Please load a model"}
        assert classify_server_log_event(event) == "request-failure"

    def test_client_abort_detected(self):
        event = {"parsed": True, "level": "ERROR", "message": "Prediction failed: AbortError: This operation was aborted"}
        assert classify_server_log_event(event) == "client-abort"

    def test_client_abort_detected_without_error_level(self):
        """CodeRabbit: check abort phrases independently of ERROR level."""
        event = {"parsed": True, "level": "INFO", "message": "Prediction failed: AbortError: This operation was aborted"}
        assert classify_server_log_event(event) == "client-abort"

    def test_output_budget_exhaustion_not_machine_detected_in_v1(self):
        """CodeRabbit: compare the finish_reason value, not independent substrings.

        Real LM Studio logs put finish_reason in multi-line JSON body lines the
        line parser cannot see (Baker Street F-5); the value-comparison detector
        is the F-5 follow-up issue, so v1 classifies nothing from these lines.
        """
        event = {"parsed": True, "level": "INFO", "message": 'Generated packet: {"finish_reason": "length"}'}
        assert classify_server_log_event(event) is None

    def test_info_line_is_not_an_incident(self):
        event = {"parsed": True, "level": "INFO", "message": "Streaming response..."}
        assert classify_server_log_event(event) is None

    def test_unparsed_line_is_not_classified(self):
        assert classify_server_log_event({"parsed": False, "level": "unknown"}) is None


class TestIngestion:
    def test_server_log_ingestion_writes_incidents(self, server_log, ledger_path):
        ledger = Ledger(ledger_path)
        exposure = ingest_server_log(server_log, "lmstudio:server-log", ledger)
        records = ledger.records()
        classes = [r["payload"]["class"] for r in records]
        assert "request-failure" in classes
        assert "client-abort" in classes
        assert all(r["taxonomy"] == TAXONOMY_V1 for r in records)
        assert all(r["correlation_quality"] == "approximate" for r in records)

    def test_server_log_exposure_records_unknown_denominator(self, server_log, ledger_path):
        ledger = Ledger(ledger_path)
        exposure = ingest_server_log(server_log, "lmstudio:server-log", ledger)
        assert exposure.denominator_known is False
        assert exposure.requests > 0

    def test_double_ingestion_no_duplicates(self, server_log, ledger_path):
        ledger = Ledger(ledger_path)
        ingest_server_log(server_log, "lmstudio:server-log", ledger)
        first = len(ledger.records())
        ingest_server_log(server_log, "lmstudio:server-log", ledger)
        assert len(ledger.records()) == first

    def test_crush_ingestion_counts_exposure(self, crush_db, ledger_path):
        ledger = Ledger(ledger_path)
        exposure = ingest_crush_database(crush_db, "crush:project", ledger)
        assert exposure.sessions == 2
        assert exposure.requests == 6
        # A transcript message is not a request: the denominator stays unknown.
        assert exposure.denominator_known is False

class TestSourceOwnership:
    def test_uri_with_special_characters_opens_correct_database(self, tmp_path, ledger_path):
        """F-3: a source path containing ? or # must not create stray files."""
        db_path = str(tmp_path / "we?ird#name.db")
        conn = sqlite3.connect(db_path)
        conn.execute(
            "CREATE TABLE messages (id TEXT PRIMARY KEY, session_id TEXT NOT NULL, "
            "role TEXT NOT NULL, parts TEXT DEFAULT '[]', model TEXT, "
            "created_at INTEGER NOT NULL)"
        )
        conn.execute("INSERT INTO messages VALUES ('m1', 's1', 'user', '[]', 'm1', 1)")
        conn.commit()
        conn.close()
        before = set(os.listdir(tmp_path))
        exposure = ingest_crush_database(db_path, "crush:weird", Ledger(ledger_path))
        after = set(os.listdir(tmp_path))
        assert after == before, f"stray files created: {after - before}"
        assert exposure.requests == 1

    def test_source_database_untouched(self, crush_db, ledger_path):
        before = hashlib.sha256(open(crush_db, "rb").read()).hexdigest()
        ingest_crush_database(crush_db, "crush:project", Ledger(ledger_path))
        after = hashlib.sha256(open(crush_db, "rb").read()).hexdigest()
        assert before == after

class TestExposureRetention:
    def test_exposure_report_is_persisted(self, tmp_path, monkeypatch):
        """F-4: exposure statistics are retained, not only printed.

        Exercises the CLI handler itself, so deleting --exposure-out fails this test.
        """
        from coach import main

        db_path = str(tmp_path / "crush.db")
        conn = sqlite3.connect(db_path)
        conn.execute(
            "CREATE TABLE messages (id TEXT PRIMARY KEY, session_id TEXT NOT NULL, "
            "role TEXT NOT NULL, parts TEXT DEFAULT '[]', model TEXT, "
            "created_at INTEGER NOT NULL)"
        )
        conn.execute("INSERT INTO messages VALUES ('m1', 's1', 'user', '[]', 'm1', 1)")
        conn.commit()
        conn.close()

        ledger_path = str(tmp_path / "ledger.jsonl")
        exposure_path = str(tmp_path / "exposure.json")
        rc = main([
            "--ledger", ledger_path,
            "--crush-db", db_path,
            "--exposure-out", exposure_path,
        ])
        assert rc == 0
        retained = json.load(open(exposure_path))
        source_id = list(retained.keys())[0]
        assert retained[source_id]["requests"] == 1
        # A transcript message is not a request: the denominator stays unknown.
        assert retained[source_id]["denominator_known"] is False

    def test_exposure_window_payload(self):
        window = ExposureWindow(sessions=1, requests=5)
        window.completion_outcomes["stop"] = 4
        window.completion_outcomes["length"] = 1
        payload = window.to_payload()
        assert payload["requests"] == 5
        assert payload["completion_outcomes"]["length"] == 1
        assert payload["denominator_known"] is True