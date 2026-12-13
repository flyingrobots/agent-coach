"""The promotion act: move one demonstrated skill revision from the working
set to the installed set through a recorded promotion.

Promotion is the single explicit, recorded act that moves a canonized skill
from the working set to the installed set (ADR 0003). It is reversible by
construction: the installed revision must match the expected previous
revision, and rollback is another recorded promotion.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


def revision_of(path: str) -> str:
    """SHA-256 of a skill file: the immutable skill revision identity."""
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


@dataclass(frozen=True)
class PromotionRecord:
    """One recorded promotion: every field of the promotion contract."""

    skill_id: str
    previous_revision: str
    candidate_revision: str
    accepted_proposal: str
    evaluation_evidence: str
    authoriser: str
    target_scope: str

    def to_record(self) -> Dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "previous_revision": self.previous_revision,
            "candidate_revision": self.candidate_revision,
            "accepted_proposal": self.accepted_proposal,
            "evaluation_evidence": self.evaluation_evidence,
            "authoriser": self.authoriser,
            "target_scope": self.target_scope,
        }


class PromotionRefused(Exception):
    """Raised when the installed revision does not match the expected previous
    revision: promotion refuses, and the refusal is the reconciliation point."""


def promote(
    record: PromotionRecord,
    installed_path: str,
    working_path: str,
    ledger_path: str,
) -> PromotionRecord:
    """Execute one promotion and record it.

    Refuses when the installed revision does not match the expected previous
    revision. On success, copies the candidate into the installed set and
    appends the promotion record to the ledger.
    """
    if not os.path.exists(installed_path):
        raise PromotionRefused(
            f"installed skill not found at {installed_path}; promotion refuses "
            "because the expected previous revision cannot be verified"
        )
    installed_revision = revision_of(installed_path)
    if installed_revision != record.previous_revision:
        raise PromotionRefused(
            f"installed revision {installed_revision} does not match the expected "
            f"previous revision {record.previous_revision}; promotion refuses and "
            "the mismatch is the reconciliation point"
        )
    if not os.path.exists(working_path):
        raise PromotionRefused(
            f"working-set skill not found at {working_path}; promotion refuses"
        )
    candidate_revision = revision_of(working_path)
    if candidate_revision != record.candidate_revision:
        raise PromotionRefused(
            f"working-set revision {candidate_revision} does not match the expected "
            f"candidate revision {record.candidate_revision}; promotion refuses"
        )
    shutil.copyfile(working_path, installed_path)
    from ledger import Ledger, Observation

    ledger = Ledger(ledger_path)
    observation = Observation(
        source_id=f"promotion:{record.skill_id}",
        # The locator includes the previous revision, so a legitimately repeated
        # promotion (rollback then re-promote, or an agent-hub sync overwrite)
        # is a distinct record, not a silent dedup (Moriarty M-F-1).
        locator=f"promotion:{record.previous_revision}->{record.candidate_revision}",
        kind="promotion",
        taxonomy="taxonomy@v2",
        correlation_quality="established",
        payload=record.to_record(),
    )
    ledger.append(observation)
    return record