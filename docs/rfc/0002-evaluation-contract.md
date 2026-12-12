---
title: Agent-coach RFC 0002: Evaluation, attribution and the experimental contract
summary: The experimental contract every Proposal must satisfy before canonization; drafting until the first real ledger exists.
type: explanation
audience: the person who runs this system, and any agent asked to extend it
visibility: public
status: draft
created: 2026-12-11T17:30:00-08:00
updated: 2026-12-12T00:00:00-08:00
related: [0001-improvement-pipeline.md, ../../GLOSSARY.md]
---

# Agent-coach RFC 0002: Evaluation, attribution and the experimental contract

This RFC defines the experimental contract that every Proposal must satisfy before canonization. It is a placeholder until the v1 ledger shows real record volume and the first replayable slices exist.

## Contract components (agreed in principle, to be specified)

| Component | Requirement |
| --- | --- |
| Hypothesis | Falsifiable prediction |
| Baseline | Exact existing skill revision |
| Candidate | Exact proposed skill revision |
| Environment | Model, configuration, tools and relevant context |
| Development cases | Cases used to develop the improvement |
| Holdout cases | Unseen cases used to validate generalisation |
| Success criteria | Declared before execution |
| Regression criteria | Existing capabilities that must not deteriorate |
| Evidence | Recorded executions and measured outcomes |
| Verdict | Accepted, rejected, or inconclusive |

_Table 1. The experimental contract components. Every component is declared before execution; the proposing agent is not the sole evaluator._

## Evaluation levels

A transcript is not necessarily a reproducible execution environment: replaying a failed task may require the original repository revision, filesystem state, tool implementations, configuration, skill contents and external responses. Moreover, a candidate skill may have changed decisions that occurred before the failing turn; a fair experiment begins before the intervention could have influenced the measured behaviour. Three levels are recognised, each establishing a different claim:

| Level | Evaluation | Establishes |
| --- | --- | --- |
| E1 | Isolated transcript turn | Local behavioural improvement |
| E2 | Complete task replay in a controlled environment | End-to-end improvement |
| E3 | Prospective observation after promotion | Real-world effectiveness |

_Table 2. The three evaluation levels. Each establishes a different claim; an E1 result is never presented as proof of E2 or E3._

An E1 result is never presented as proof of E2 or E3 effectiveness. Deterministic harness execution does not imply deterministic model output; comparisons may need repeated trials. v1 starts at E1 because it is cheap and achievable with existing data.

## Agreed principles

- The agent proposing an improvement must not be its sole evaluator.
- The starting unit of evaluation is the replayable transcript slice: the conversation up to the failing turn, re-run against the local model with the baseline skill and then the candidate skill. This is an E1 evaluation only; see the evaluation levels above. The v1 ingester snapshots the minimal turn/context reference needed to reconstruct a slice, scoped to Crush transcripts; server-log-only incidents have no slice until the v2 proxy exists.
- Metrics measure outcomes under equivalent constraints, not incident counts in isolation: an agent could achieve zero tool-call failures by never calling tools.
- Skill size and complexity are themselves measured; a shorter skill with equivalent or better results is an improvement worth canonising. The objective is maximum demonstrated competence per unit of context.
- Canonization supports removal, consolidation, simplification, generalisation, contradiction resolution and retirement of obsolete instructions as readily as addition.

## Open

Holdout sampling strategy, regression criteria selection, cost accounting, and whether eval results themselves become ledger records.