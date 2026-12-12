"""The E1 replay driver: run the baseline and candidate arms of the experiment.

The method is committed so the experiment record's figures are reproducible:
each arm sends the skill revision as a system message followed by the
development-case transcript, and records the completion outcome and the
server-reported prompt-token count.
"""

from __future__ import annotations

import json
import sys
import urllib.request
from typing import Any, Dict, List

sys.path.insert(0, __file__.rsplit("/", 1)[0])

from e1_harness import build_replay_messages


def replay_arm(
    system_prompt: str,
    messages: List[Dict[str, str]],
    model: str,
    trials: int = 3,
    max_tokens: int = 256,
    base_url: str = "http://localhost:1234",
    timeout: int = 180,
) -> List[Dict[str, Any]]:
    """Run one arm `trials` times; return one result record per trial."""
    results = []
    for _ in range(trials):
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": system_prompt}]
            + build_replay_messages(messages),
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
                body = json.loads(response.read().decode("utf-8"))
            results.append(
                {
                    "completed": True,
                    "prompt_tokens": body.get("usage", {}).get("prompt_tokens"),
                }
            )
        except urllib.error.HTTPError as error:
            results.append(
                {
                    "completed": False,
                    "status": error.code,
                    "body": error.read().decode("utf-8", errors="replace")[:200],
                }
            )
    return results


def main():
    import os

    repo = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    baseline = open(os.path.join(repo, "skills", "working", "grilling-baseline.md")).read()
    candidate = open(os.path.join(repo, "skills", "working", "grilling-candidate.md")).read()
    messages = [
        json.loads(line)
        for line in open(os.path.join(repo, "evals", "e1", "development-case.jsonl"))
        if line.strip()
    ]
    model = "qwen/qwen4-35b-a3b"
    baseline_results = replay_arm(baseline, messages, model, trials=3)
    candidate_results = replay_arm(candidate, messages, model, trials=3)
    print(json.dumps({"baseline": baseline_results, "candidate": candidate_results}, indent=2))


if __name__ == "__main__":
    main()