---
title: E1 experiment 0001: Context-window exhaustion on the 262144-context model
summary: The first E1 experiment: the transcript-turn replay of the failing turn, its contract, and its recorded verdict.
type: investigation
audience: the person who runs this system, and the demonstration task (flyingrobots/agent-coach#5) that follows an accepted verdict
visibility: public
status: accepted
created: 2026-12-12T00:00:00-08:00
related: [../investigations/0001-context-exhaustion.md, ../rfc/0002-evaluation-contract.md, ../../ledger/incidents.jsonl]
---

# E1 experiment 0001: Context-window exhaustion on the 262144-context model

## The experiment

The E1 experiment replays the isolated transcript turn that failed on 2026-12-11 against the pinned environment (model `qwen/qwen4-35b-a3b`, context 262144). The development case is the text transcript slice of session `ff31fae0-0a7f-46cc-abd8-36c0bde8b98b` up to the first context-exhaustion failure, extracted read-only from the client transcript database: 58 messages, 53510 bytes, SHA-256 `a324ffc35c429d3dbea042daa62e8a02cadd4a97661fb50d198bd2b3db2ad2c4`.

## The contract

The contract components are declared in `evals/e1/contract.json` before execution, per RFC 0002. The success criterion is that the replayed turn completes without a context-window error; the regression criterion is that the baseline replay produces the same completion-or-failure outcome as recorded on 2026-12-11.

## The result

| Trial | Outcome | Prompt tokens |
| --- | --- | --- |
| 1 | completion | 12741 |
| 2 | completion | 12741 |
| 3 | completion | 12741 |

_Table 1. Three trials of the E1 replay. The turn completes deterministically at 12741 prompt tokens, well within the 262144 context._

## The verdict

**Inconclusive.** The regression criterion is not met: the recorded 2026-12-11 outcome was failure (context exceeded), but the replay completes. The reason is that the two prompts are not the same prompt. The recorded failure came from a request whose accumulated context reached 262143 tokens (the server log shows `n_tokens = 262143, truncated = 1`); the E1 text-only replay carries 12741 prompt tokens because the transcript slice excludes the tool-result content that filled the real request. The experiment therefore does not reproduce the failure, and a criterion that compares outcomes across different prompts is not a fair comparison.

The inconclusive verdict is the honest result: the E1 level establishes local behavioural improvement for the text transcript turn, and it shows the text turn alone does not exhaust the context. The exhaustion is a property of the accumulated tool-result context, which the E1 slice does not carry. The hypothesis in the investigation record (environment configuration) is neither confirmed nor refuted by this experiment; the experiment refutes only the stronger claim that the text transcript alone caused the failure.

## What the next task owes

The demonstration task (flyingrobots/agent-coach#5) cannot start from an accepted verdict, because the verdict is inconclusive. Per the investigation record's falsifier table, the experiment task must either carry the tool-result context into the replay (which the E1 level does not do for server-log-only incidents until the v2 proxy exists) or re-scope against a pattern that the E1 level can test. The inconclusive verdict feeds the next review rather than a promotion.

## Risks

The inconclusive verdict is a real result, not a failure of the experiment: it shows the E1 level's boundary. A future experiment that carries the tool-result context would test the hypothesis directly.