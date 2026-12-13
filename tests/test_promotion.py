"""Tests for the promotion act: the contract binds, refuses on mismatch, and
records the promotion."""

from __future__ import annotations

import hashlib
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from promotion import PromotionRecord, PromotionRefused, promote, revision_of


@pytest.fixture
def skill_files(tmp_path):
    installed = tmp_path / "installed" / "SKILL.md"
    installed.parent.mkdir(parents=True)
    installed.write_text("baseline revision\n")
    working = tmp_path / "working" / "candidate.md"
    working.parent.mkdir(parents=True)
    working.write_text("candidate revision\n")
    return str(installed), str(working)


def _record(previous, candidate):
    return PromotionRecord(
        skill_id="grilling",
        previous_revision=previous,
        candidate_revision=candidate,
        accepted_proposal="E1 experiment 0001",
        evaluation_evidence="evals/e1/contract.json",
        authoriser="the person who runs this system",
        target_scope="installed set",
    )


class TestPromotion:
    def test_promotion_refuses_on_previous_revision_mismatch(self, skill_files, tmp_path):
        installed, working = skill_files
        wrong = hashlib.sha256(b"some other revision\n").hexdigest()
        record = _record(wrong, revision_of(working))
        with pytest.raises(PromotionRefused):
            promote(record, installed, working, str(tmp_path / "ledger.jsonl"))

    def test_promotion_refuses_when_installed_skill_absent(self, tmp_path):
        record = _record("a" * 64, "b" * 64)
        with pytest.raises(PromotionRefused):
            promote(record, str(tmp_path / "missing.md"), str(tmp_path / "working.md"), str(tmp_path / "ledger.jsonl"))

    def test_successful_promotion_records_every_contract_field(self, skill_files, tmp_path):
        installed, working = skill_files
        record = _record(revision_of(installed), revision_of(working))
        promote(record, installed, working, str(tmp_path / "ledger.jsonl"))
        assert revision_of(installed) == record.candidate_revision
        records = [json.loads(line) for line in open(tmp_path / "ledger.jsonl") if line.strip()]
        assert len(records) == 1
        payload = records[0]["payload"]
        for field_name in ("skill_id", "previous_revision", "candidate_revision",
                           "accepted_proposal", "evaluation_evidence", "authoriser", "target_scope"):
            assert field_name in payload

    def test_promotion_is_reversible_by_another_record(self, skill_files, tmp_path):
        """Rollback is another recorded promotion: the previous revision is restored."""
        installed, working = skill_files
        previous = revision_of(installed)
        candidate = revision_of(working)
        ledger_path = str(tmp_path / "ledger.jsonl")
        promote(_record(previous, candidate), installed, working, ledger_path)
        assert revision_of(installed) == candidate
        # Rollback: promote the previous revision back. The installed set now
        # carries the candidate, so the expected previous revision is the
        # candidate; the rollback's candidate is the previous revision, which
        # must be restored into the working set first.
        rollback_working = tmp_path / "working" / "rollback.md"
        rollback_working.write_text("baseline revision\n")
        rollback = _record(candidate, revision_of(str(rollback_working)))
        promote(rollback, installed, str(rollback_working), ledger_path)
        assert revision_of(installed) == previous