"""Ledger record model and idempotent append for agent-coach.

An observation has a stable identity derived from its source identity and
occurrence locator. The ingestion cursor is an optimisation, never the
mechanism that guarantees correctness: appending checks identity against
what the ledger already holds.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


def observation_identity(source_id: str, locator: str) -> str:
    """Stable identity: SHA-256 of source identity plus occurrence locator."""
    material = f"{source_id}\x00{locator}".encode("utf-8")
    return hashlib.sha256(material).hexdigest()


@dataclass(frozen=True)
class Observation:
    source_id: str
    locator: str
    kind: str  # incident | discovery | flag
    taxonomy: str  # taxonomy@vN citation
    correlation_quality: str  # established | approximate | unknown
    payload: Dict[str, Any] = field(default_factory=dict)
    identity: str = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "identity", observation_identity(self.source_id, self.locator)
        )

    def to_record(self) -> Dict[str, Any]:
        return {
            "identity": self.identity,
            "source_id": self.source_id,
            "locator": self.locator,
            "kind": self.kind,
            "taxonomy": self.taxonomy,
            "correlation_quality": self.correlation_quality,
            "payload": self.payload,
        }


class Ledger:
    """Append-only JSONL ledger with identity-based deduplication."""

    def __init__(self, path: str) -> None:
        self.path = path
        self._identities: Optional[set] = None

    def _load_identities(self) -> set:
        if self._identities is not None:
            return self._identities
        identities = set()
        if os.path.exists(self.path):
            with open(self.path, "r", encoding="utf-8") as handle:
                for line in handle:
                    line = line.strip()
                    if not line:
                        continue
                    record = json.loads(line)
                    # Dedup key is (identity, taxonomy): the same source occurrence
                    # reclassified under a new taxonomy version is a new record,
                    # and the original classification is preserved.
                    identities.add((record["identity"], record["taxonomy"]))
        self._identities = identities
        return identities

    def append(self, observation: Observation) -> bool:
        """Append one observation. Returns True if written, False if duplicate.

        Duplicate identity means the same source occurrence was already recorded
        under the same taxonomy citation. A reclassification under a new taxonomy
        version is a new record, not an edit: the ledger keeps both, and the
        original classification is preserved (acceptance: reclassification under
        a new taxonomy preserves the original classification).
        """
        key = (observation.identity, observation.taxonomy)
        identities = self._load_identities()
        if key in identities:
            return False
        self._ensure_parent()
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(observation.to_record(), sort_keys=True) + "\n")
        # Only mark the observation as recorded after the write succeeds: a
        # failed write must not swallow the observation for this process (F-1).
        identities.add(key)
        return True

    def _ensure_parent(self) -> None:
        parent = os.path.dirname(self.path)
        if parent:
            os.makedirs(parent, exist_ok=True)

    def append_many(self, observations: List[Observation]) -> Dict[str, int]:
        written = 0
        duplicates = 0
        for observation in observations:
            if self.append(observation):
                written += 1
            else:
                duplicates += 1
        return {"written": written, "duplicates": duplicates}

    def records(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        if not os.path.exists(self.path):
            return out
        with open(self.path, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    # A torn final line (crash mid-write) is quarantined, not
                    # allowed to fail the whole read (CodeRabbit: recover an
                    # incomplete final record before retrying ingestion).
                    torn_path = self.path + ".torn"
                    with open(torn_path, "a", encoding="utf-8") as torn:
                        torn.write(line + "\n")
        return out