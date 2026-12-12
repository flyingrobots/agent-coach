"""Tests for the E1 experiment harness: the contract components are checked
before execution, and the replay is reproducible."""

from __future__ import annotations

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from e1_harness import (
    build_replay_messages,
    load_contract,
    validate_contract,
    check_criteria,
)


@pytest.fixture
def contract_path(tmp_path):
    path = str(tmp_path / "contract.json")
    contract = {
        "hypothesis": "The context-window exhaustion is caused by the environment configuration, not the agent.",
        "baseline": {"skill": "baseline", "revision": "abc123"},
        "candidate": {"skill": "candidate", "revision": "def456"},
        "environment": {"model": "qwen/qwen4-35b-a3b", "context": 262144},
        "development_cases": ["case-1"],
        "holdout_cases": ["case-2"],
        "success_criteria": ["the replayed turn completes without a context error"],
        "regression_criteria": ["no regression on the pinned baseline behaviour"],
        "evidence": [],
        "verdict": "pending",
        "trials": 1,
    }
    with open(path, "w") as handle:
        json.dump(contract, handle)
    return path


class TestContract:
    def test_contract_carries_every_rfc0002_component(self, contract_path):
        """Issue #4 acceptance: the experiment record carries every RFC 0002 component."""
        contract = load_contract(contract_path)
        missing = validate_contract(contract)
        assert missing == [], f"contract is missing components: {missing}"

    def test_validate_contract_flags_a_missing_component(self, contract_path):
        contract = load_contract(contract_path)
        del contract["success_criteria"]
        missing = validate_contract(contract)
        assert "success_criteria" in missing

    def test_criteria_declared_before_execution(self, contract_path):
        """Issue #4 acceptance: success and regression criteria are declared before execution.

        The harness refuses to run an experiment whose criteria are empty: a criterion
        declared after the fact is not a pre-declared criterion.
        """
        contract = load_contract(contract_path)
        contract["success_criteria"] = []
        contract["regression_criteria"] = []
        with pytest.raises(ValueError):
            check_criteria(contract, {"success": True, "regression": False})


class TestReplayMessages:
    def test_build_replay_messages_preserves_order_and_roles(self):
        messages = [
            {"role": "user", "content": "first"},
            {"role": "assistant", "content": "second"},
            {"role": "user", "content": "third"},
        ]
        built = build_replay_messages(messages)
        assert [m["role"] for m in built] == ["user", "assistant", "user"]
        assert [m["content"] for m in built] == ["first", "second", "third"]

    def test_build_replay_messages_drops_empty_content(self):
        messages = [
            {"role": "user", "content": ""},
            {"role": "user", "content": "real"},
        ]
        built = build_replay_messages(messages)
        assert len(built) == 1
        assert built[0]["content"] == "real"


class TestCriteria:
    def test_check_criteria_accepts_when_all_met(self):
        contract = {"success_criteria": ["a"], "regression_criteria": ["b"]}
        outcome = {"success": True, "regression": False}
        assert check_criteria(contract, outcome) == "accepted"

    def test_check_criteria_rejects_on_regression(self):
        contract = {"success_criteria": ["a"], "regression_criteria": ["b"]}
        outcome = {"success": True, "regression": True}
        assert check_criteria(contract, outcome) == "rejected"

    def test_check_criteria_rejects_on_failure(self):
        contract = {"success_criteria": ["a"], "regression_criteria": ["b"]}
        outcome = {"success": False, "regression": False}
        assert check_criteria(contract, outcome) == "rejected"

    def test_check_criteria_inconclusive_when_undetermined(self):
        contract = {"success_criteria": ["a"], "regression_criteria": ["b"]}
        outcome = {"success": None, "regression": None}
        assert check_criteria(contract, outcome) == "inconclusive"