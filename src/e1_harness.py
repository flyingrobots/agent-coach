"""The E1 experiment harness: replay an isolated transcript turn against a
pinned baseline skill and a candidate skill, under the RFC 0002 contract.

E1 is the isolated transcript turn level (RFC 0002): it establishes local
behavioural improvement only, never end-to-end or prospective effectiveness.
The harness refuses to run an experiment whose contract is incomplete or whose
criteria are empty, because a criterion declared after the fact is not a
pre-declared criterion.
"""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any, Dict, List, Optional

RFC0002_COMPONENTS = (
    "hypothesis",
    "baseline",
    "candidate",
    "environment",
    "development_cases",
    "holdout_cases",
    "success_criteria",
    "regression_criteria",
    "evidence",
    "verdict",
)

# Components that must be declared before execution. The verdict and evidence
# are recorded after the run; everything else is pre-declared.
PRE_EXECUTION_COMPONENTS = (
    "hypothesis",
    "baseline",
    "candidate",
    "environment",
    "development_cases",
    "holdout_cases",
    "success_criteria",
    "regression_criteria",
)


def load_contract(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def validate_contract(contract: Dict[str, Any]) -> List[str]:
    """Return the RFC 0002 components the contract is missing."""
    missing = []
    for component in RFC0002_COMPONENTS:
        if component not in contract:
            missing.append(component)
    return missing


def check_criteria(contract: Dict[str, Any], outcome: Dict[str, Any]) -> str:
    """Map a run outcome to the RFC 0002 verdict.

    Raises ValueError when the contract declares no criteria: an experiment with
    no pre-declared criteria cannot produce a verdict, and the harness must not
    invent one after the fact.
    """
    if not contract.get("success_criteria") and not contract.get("regression_criteria"):
        raise ValueError("contract declares no success or regression criteria")
    success = outcome.get("success")
    regression = outcome.get("regression")
    if success is None or regression is None:
        return "inconclusive"
    if regression:
        return "rejected"
    if success:
        return "accepted"
    return "rejected"


def build_replay_messages(messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Normalise transcript messages for replay: preserve order, drop empties."""
    built = []
    for message in messages:
        content = message.get("content", "")
        if not content or not content.strip():
            continue
        built.append({"role": message["role"], "content": content})
    return built


def replay_turn(
    messages: List[Dict[str, str]],
    model: str,
    base_url: str = "http://localhost:1234",
    max_tokens: int = 512,
    timeout: int = 120,
) -> Dict[str, Any]:
    """Send the replay messages to the model and return the raw response.

    The harness measures whether the turn completes without a context error; it
    does not judge the content. Content judgement belongs to the criteria the
    experiment pre-declared.
    """
    payload = {
        "model": model,
        "messages": build_replay_messages(messages),
        "max_tokens": max_tokens,
        "stream": False,
    }
    request = urllib.request.Request(
        base_url + "/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        return {"error": {"status": error.code, "body": body}}


def context_exceeded(response: Dict[str, Any]) -> bool:
    """True when the response is a context-window failure."""
    error = response.get("error")
    if not error:
        return False
    body = error.get("body", "") if isinstance(error, dict) else str(error)
    return "context" in body.lower() and ("exceed" in body.lower() or "size" in body.lower())