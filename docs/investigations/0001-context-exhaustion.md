---
title: Investigation 0001: Context-window exhaustion on the 262144-context model
summary: The first manual investigation of the real ledger: one recurring incident pattern, its attribution hypothesis, and the experiment that would falsify it.
type: investigation
audience: the person who runs this system, and the experiment task (flyingrobots/agent-coach#4) that starts from this record
visibility: public
status: accepted
created: 2026-12-12T00:00:00-08:00
related: [../rfc/0001-improvement-pipeline.md, ../rfc/0002-evaluation-contract.md, ../../ledger/incidents.jsonl]
---

# Investigation 0001: Context-window exhaustion on the 262144-context model

## The pattern

One recurring pattern dominates the first real ledger: context-window exhaustion on `qwen/qwen4-35b-a3b`, the model whose context length was reconfigured to 262144 during 2026-12-11. Thirteen incidents across six server-log files all fall on that one day, all carry that one model, and all are the same failure at two depths: the engine refuses the request ("Context size has been exceeded", 9 incidents) or the request completes but its tool-call JSON is cut at the context boundary ("Unterminated string in JSON", 4 incidents, each immediately after a slot release at `n_tokens = 262143, truncated = 1`).

| Ledger reference | File:line | Depth |
| --- | --- | --- |
| fbfe375dbbed | 2026-12-11.22.log:223066 | Context size exceeded |
| 7115723632e1 | 2026-12-11.22.log:223985 | Context size exceeded |
| e0f1a5252658 | 2026-12-11.26.log:218441 | Context size exceeded |
| 91ad2a0e67fc | 2026-12-11.26.log:235888 | Context size exceeded |
| ca73f815de9f | 2026-12-11.26.log:236807 | Context size exceeded |
| 1b58d53f4a62 | 2026-12-11.29.log:126947 | Context size exceeded |
| fbcbe1d62683 | 2026-12-11.32.log:166262 | Context size exceeded |
| dccd33fe65d3 | 2026-12-11.35.log:119433 | Context size exceeded |
| 7932918647da | 2026-12-11.35.log:148108 | Context size exceeded |
| 2f4610be9ff2 | 2026-12-11.36.log:100036 | Unterminated string (truncated at 262143) |
| 635c01d79fe3 | 2026-12-11.36.log:109337 | Unterminated string (truncated at 262143) |
| 92e84091641d | 2026-12-11.36.log:81434 | Unterminated string (truncated at 262143) |
| cf23e459e421 | 2026-12-11.36.log:90735 | Unterminated string (truncated at 262143) |

_Table 1. The thirteen ledger records of the pattern, cited by identity prefix and source locator. All carry `correlation_quality: approximate` and `taxonomy@v2`._

## The attribution hypothesis

The hypothesis is that the environment was wrong, not the agent: the context length was raised to 262144 while the client kept sending prompts whose accumulated context exceeded what the engine could serve, and no skill instruction told the agent to bound its context use. Under this hypothesis the failure is a configuration and task-decomposition problem; the skill layer has nothing to fix until an experiment shows otherwise.

The hypothesis is falsified if, under the RFC 0002 contract, an E1 experiment holds the context configuration pinned at 262144 and the failures still occur at the same rate with a skill that explicitly bounds context use; then the cause is the model's behaviour under load, not the configuration, and the lesson points at the skill or the model instead.

## What would falsify it

The v1 evaluation level is E1 (isolated transcript turn, RFC 0002), and server-log-only incidents have no replayable slice until the v2 proxy exists. Each falsifier below is therefore stated as something the E1 experiment can actually test: a replayed transcript turn whose prompt exceeds the configured context, compared against a pinned baseline.

| Falsifier | What it would show |
| --- | --- |
| An E1 replay of a transcript turn whose prompt exceeds 262144 still fails with a context-bounding skill | The environment was not the cause; the skill or model is |
| An E1 replay at a context the engine can serve succeeds where the 262144 replay fails | The configuration was the cause; the lesson is a configuration change, not a skill change |
| Several E1 replayed turns run concurrently and fail where each alone succeeds | The cause is resource contention, which is neither skill nor configuration |

_Table 2. The falsifiers the experiment task (flyingrobots/agent-coach#4) must test, each stated as an E1-testable comparison under the RFC 0002 contract. The denominator question is #4's own obligation: the ledger carries no exposure statistics, so "the same rate" is not measurable until #4 declares its baseline and case set. Only a validated lesson may change a skill (RFC 0001 §7)._

## The full ledger inventory

The first real ledger holds 66 incidents from 15 December server-log sources: 59 request-failure and 7 client-abort, all citing `taxonomy@v2`. The recurring patterns, by frequency:

| Pattern | Count | Attribution reading |
| --- | --- | --- |
| Channel Error | 13 | Environment: backend channel failures, mostly one model family |
| No models loaded (two log forms) | 19 | Environment: requests arrived before any model was loaded |
| Context size exceeded / truncated JSON | 13 | This investigation: environment configuration |
| EADDRINUSE burst | 8 | Environment: one log day with a port conflict |
| client-abort burst | 7 | Client: five aborts 12 lines apart on 2026-12-04, two more on 2026-12-10 |
| Other request-failure (insufficient-memory load stops, tokens-to-keep, user unload) | 6 | Environment: model-load and context-length limits |

_Table 3. The December ledger inventory: 13 + 19 + 13 + 8 + 7 + 6 = 66 records. Every pattern except the abort burst reads as environment or configuration; that is itself a finding: the first real evidence says the stack, not the agent, produced the failures._

## Risks

The pattern is one day of one model's logs; a single day is not a distribution. The experiment task must treat the falsifiers as the decision, not the hypothesis.