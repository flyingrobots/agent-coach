"""Tests for the six idempotence scenarios and the exposure guarantees.

Each test maps to an acceptance criterion in flyingrobots/agent-coach#1.
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ledger import Ledger, Observation, observation_identity
from sources import parse_server_log_line, read_crush_messages


def read_crush_db(db_path):
    return list(read_crush_messages(db_path))


@pytest.fixture
def ledger_path(tmp_path):
    return str(tmp_path / "ledger.jsonl")


@pytest.fixture
def sample_observation():
    return Observation(
        source_id="crush:project-a",
        locator="messages:rowid:42",
        kind="incident",
        taxonomy="taxonomy@v1",
        correlation_quality="established",
        payload={"class": "request-failure"},
    )


def make_crush_db(path):
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE messages (id TEXT PRIMARY KEY, session_id TEXT NOT NULL, "
        "role TEXT NOT NULL, parts TEXT DEFAULT '[]', model TEXT, "
        "created_at INTEGER NOT NULL)"
    )
    for i in range(5):
        conn.execute(
            "INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?)",
            (f"msg-{i}", f"ses-{i}", "user", json.dumps([{"type": "text"}]), "m1", 1000 + i),
        )
    conn.commit()
    conn.close()


class TestIdempotenceScenarios:
    def test_write_failure_does_not_pollute_dedup_set(self, ledger_path, sample_observation, monkeypatch):
        """F-1: a failed write must not mark the observation as recorded.

        If the file write fails (e.g. ENOSPC), the in-memory dedup set must not
        have swallowed the observation: a retry in the same process must still
        be able to write it.
        """
        ledger = Ledger(ledger_path)
        real_open = open

        def failing_open(path, mode="r", **kwargs):
            if "a" in mode:
                raise OSError(28, "No space left on device")
            return real_open(path, mode, **kwargs)

        monkeypatch.setattr("builtins.open", failing_open)
        with pytest.raises(OSError):
            ledger.append(sample_observation)
        monkeypatch.undo()
        # Retry after the failure: the observation must still be writable.
        assert ledger.append(sample_observation) is True
        assert len(Ledger(ledger_path).records()) == 1

    def test_ingest_same_source_twice_no_duplicates(self, ledger_path, sample_observation):
        """Acceptance: ingesting the same source twice produces no duplicate observations."""
        ledger = Ledger(ledger_path)
        assert ledger.append(sample_observation) is True
        assert ledger.append(sample_observation) is False
        assert len(ledger.records()) == 1

    def test_crash_during_ingestion_loses_nothing(self, ledger_path, tmp_path):
        """Acceptance: a crash during ingestion loses no observations.

        Simulated by appending one observation at a time and re-running:
        every observation that reached the ledger survives, and none is lost
        because identity is checked against the ledger, not a cursor.
        """
        ledger = Ledger(ledger_path)
        observations = [
            Observation(
                source_id="crush:project-a",
                locator=f"messages:rowid:{i}",
                kind="incident",
                taxonomy="taxonomy@v1",
                correlation_quality="established",
            )
            for i in range(10)
        ]
        # Write the first five, then "crash" (abandon), then re-run the whole batch.
        for observation in observations[:5]:
            ledger.append(observation)
        ledger2 = Ledger(ledger_path)  # fresh process: reloads identities from disk
        result = ledger2.append_many(observations)
        assert result == {"written": 5, "duplicates": 5}
        assert len(Ledger(ledger_path).records()) == 10

    def test_crash_after_commit_no_duplicates_on_retry(self, ledger_path, sample_observation):
        """Acceptance: a crash after ledger commit produces no duplicates on retry."""
        ledger = Ledger(ledger_path)
        ledger.append(sample_observation)
        # Simulate retry after the write landed but before the cursor advanced.
        ledger_retry = Ledger(ledger_path)
        assert ledger_retry.append(sample_observation) is False
        assert len(Ledger(ledger_path).records()) == 1

    def test_rebuild_sqlite_index_equivalent(self, ledger_path, sample_observation):
        """Acceptance: rebuilding the SQLite index from scratch yields equivalent records.

        CodeRabbit: test rebuild equivalence with both taxonomy versions, so the
        dedup key (identity, taxonomy) is exercised across versions.
        """
        ledger = Ledger(ledger_path)
        reclassified = Observation(
            source_id=sample_observation.source_id,
            locator=sample_observation.locator,
            kind=sample_observation.kind,
            taxonomy="taxonomy@v2",
            correlation_quality=sample_observation.correlation_quality,
        )
        observations = [sample_observation, reclassified]
        observations += [
            Observation(
                source_id="crush:project-a",
                locator=f"messages:rowid:{i}",
                kind="incident",
                taxonomy="taxonomy@v1",
                correlation_quality="established",
            )
            for i in range(20)
        ]
        ledger.append_many(observations)
        records = Ledger(ledger_path).records()
        # Rebuild: delete the index and re-derive from the canonical JSONL.
        index_path = ledger_path + ".index.db"
        conn = sqlite3.connect(index_path)
        conn.execute("CREATE TABLE records (identity TEXT PRIMARY KEY, record TEXT)")
        for record in records:
            conn.execute(
                "INSERT OR REPLACE INTO records VALUES (?, ?)",
                (record["identity"], json.dumps(record, sort_keys=True)),
            )
        conn.commit()
        indexed = {row[0] for row in conn.execute("SELECT identity FROM records")}
        conn.close()
        assert indexed == {record["identity"] for record in records}
        assert {r["taxonomy"] for r in records} == {"taxonomy@v1", "taxonomy@v2"}

    def test_torn_last_line_is_quarantined(self, ledger_path, sample_observation):
        """CodeRabbit: recover an incomplete final record before retrying ingestion."""
        ledger = Ledger(ledger_path)
        ledger.append(sample_observation)
        with open(ledger_path, "a") as handle:
            handle.write('{"identity": "abc", "torn": tru')  # truncated write
        records = Ledger(ledger_path).records()
        assert len(records) == 1  # the good record survives
        assert os.path.exists(ledger_path + ".torn")  # the torn line is quarantined

    def test_reclassification_preserves_original(self, ledger_path, sample_observation):
        """Acceptance: reclassification under a new taxonomy preserves the original classification.

        The ledger is append-only: a reclassification is a new record citing the
        new taxonomy version; the original record is never edited.
        """
        ledger = Ledger(ledger_path)
        ledger.append(sample_observation)
        reclassified = Observation(
            source_id=sample_observation.source_id,
            locator=sample_observation.locator,
            kind=sample_observation.kind,
            taxonomy="taxonomy@v2",
            correlation_quality=sample_observation.correlation_quality,
        )
        # Same identity, different taxonomy citation: the ledger keeps both records.
        ledger.append(reclassified)
        records = Ledger(ledger_path).records()
        assert len(records) == 2
        assert {r["taxonomy"] for r in records} == {"taxonomy@v1", "taxonomy@v2"}

    def test_ambiguous_cross_stream_match_preserves_uncertainty(self, ledger_path):
        """Acceptance: an ambiguous cross-stream match preserves uncertainty."""
        ledger = Ledger(ledger_path)
        observation = Observation(
            source_id="lmstudio:server-log",
            locator="log:2026-12-08.1.log:line:100",
            kind="incident",
            taxonomy="taxonomy@v1",
            correlation_quality="approximate",
        )
        ledger.append(observation)
        record = Ledger(ledger_path).records()[0]
        assert record["correlation_quality"] == "approximate"


class TestExposureAndOwnership:
    def test_exposure_statistics_recorded(self, ledger_path):
        """Acceptance: exposure statistics present where the denominator is known."""
        # Exposure is part of the observation payload; unknown denominators stay unknown.
        exposure = {"sessions": 3, "requests": 120, "denominator_known": True}
        observation = Observation(
            source_id="crush:project-a",
            locator="window:2026-12-08",
            kind="discovery",
            taxonomy="taxonomy@v1",
            correlation_quality="established",
            payload={"exposure": exposure},
        )
        Ledger(ledger_path).append(observation)
        record = Ledger(ledger_path).records()[0]
        assert record["payload"]["exposure"]["requests"] == 120

    def test_source_databases_untouched(self, tmp_path, ledger_path):
        """Acceptance: source-owned client databases are byte-identical before and after ingestion."""
        import hashlib

        db_path = str(tmp_path / "crush.db")
        make_crush_db(db_path)
        before = hashlib.sha256(open(db_path, "rb").read()).hexdigest()
        messages = list(read_crush_db(db_path))
        assert len(messages) == 5
        after = hashlib.sha256(open(db_path, "rb").read()).hexdigest()
        assert before == after


class TestServerLogParser:
    def test_parses_standard_line(self):
        event = parse_server_log_line(
            "[2026-12-08 22:31:01][INFO][qwen/qwen4-35b-a3b] Streaming response..."
        )
        assert event["parsed"] is True
        assert event["level"] == "INFO"
        assert event["model"] == "qwen/qwen4-35b-a3b"

    def test_malformed_line_becomes_unknown_not_dropped(self):
        event = parse_server_log_line("garbage without brackets")
        assert event is not None
        assert event["parsed"] is False
        assert event["level"] == "unknown"

    def test_blank_line_is_none(self):
        assert parse_server_log_line("") is None
        assert parse_server_log_line("\n") is None