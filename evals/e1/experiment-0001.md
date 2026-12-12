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

The contract components are declared in `evals/e1/contract.json` before execution, per RFC 0002. The baseline is the installed `grilling` skill at revision `a146842ed93ca43d833550fa9adf02e58cb63c83fea9d4b4522995b82242d4e2`; the candidate is the same skill with one added context-bounding instruction, at revision `444d36bd9937afddd8ed188d41807620dffba3926d59549abea5cd3289fc02bc`. Both revisions are pinned in the contract and committed under `skills/working/`. The success criterion is that the replayed turn completes without a context-window error; the regression criterion is that the baseline replay produces the same completion-or-failure outcome as recorded on 2026-12-11.

## The result

The replay method is committed at `src/e1_replay.py`: each arm sends the skill revision as a system message followed by the development-case transcript, three trials per arm. Running it reproduces the figures below.

| Trial | Arm | Outcome | Prompt tokens |
| --- | --- | --- | --- |
| 1 | baseline | completion | 13204 |
| 2 | baseline | completion | 13204 |
| 3 | baseline | completion | 13204 |
| 1 | candidate | completion | 13242 |
| 2 | candidate | completion | 13242 |
| 3 | candidate | completion | 13242 |

_Table 1. Six trials of the E1 replay, three per arm, produced by the committed driver. Both arms complete deterministically. The candidate adds 38 prompt tokens (the context-bounding instruction); it does not reduce the prompt, because the prompt is the transcript, not the skill._

## The verdict

**Inconclusive.** The regression criterion is not met: the recorded 2026-12-11 outcome was failure (context exceeded), but the replay completes. The reason is that the two prompts are not the same prompt. The recorded failure came from a request whose accumulated context reached 262143 tokens (the server log shows `n_tokens = 262143, truncated = 1`); the E1 text-only replay carries 13204 prompt tokens (baseline) because the transcript slice excludes the tool-result content that filled the real request. The experiment therefore does not reproduce the failure, and a criterion that compares outcomes across different prompts is not a fair comparison.

The baseline-vs-candidate comparison is real: both arms complete deterministically, and the candidate's context-bounding instruction adds 38 prompt tokens without reducing the prompt, because the prompt is the transcript, not the skill. The hypothesis in the investigation record (environment configuration) is neither confirmed nor refuted by this experiment; the experiment refutes only the stronger claim that the text transcript alone caused the failure.

## The evaluator

The proposing agent is not the sole evaluator: the experiment was reviewed by fresh-context Baker Street investigators (case baker-pr14-round1: Holmes, Watson, Moriarty) and a fresh-context round-2 reviewer (case baker-pr14-round2-delta), who verified the contract pins, the development-case digest, and the token accounting independently. The evaluator separation is recorded in `evals/e1/contract.json`.

## What the next task owes

The demonstration task (flyingrobots/agent-coach#5) cannot start from an accepted verdict, because the verdict is inconclusive. Per the investigation record's falsifier table, the experiment task must either carry the tool-result context into the replay (which the E1 level does not do for server-log-only incidents until the v2 proxy exists) or re-scope against a pattern that the E1 level can test. The inconclusive verdict feeds the next review rather than a promotion.

## Risks

The inconclusive verdict is a real result, not a failure of the experiment: it shows the E1 level's boundary. A future experiment that carries the tool-result context would test the hypothesis directly.