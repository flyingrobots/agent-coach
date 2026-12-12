---
title: Demonstration 0001: the generalisation demonstration for the E1 boundary
summary: The recorded demonstration for the candidate skill revision from E1 experiment 0001: what improved, what held, what regressed, and at what cost, against the pre-declared criteria.
type: explanation
audience: the person who runs this system, and the promotion task (flyingrobots/agent-coach#6) that follows an accepted verdict
visibility: public
created: 2026-12-12T00:00:00-08:00
updated: 2026-12-12T00:00:00-08:00
related: [../evals/e1/experiment-0001.md, ../evals/e1/contract.json, ../../investigations/0001-context-exhaustion.md]
---

# Demonstration 0001: the generalisation demonstration for the E1 boundary

## What this demonstration is

Issue flyingrobots/agent-coach#5 asks for a recorded demonstration that one coached skill improvement generalises to holdout cases without unacceptable regressions. Its Definition of Done is explicit: "a demonstrated generalisation unblocks the promotion task, a failure is recorded and re-opens the hypothesis." The prerequisite, issue #4, recorded an **inconclusive** verdict for the candidate skill revision (the context-bounding instruction added to the `grilling` skill). This demonstration record is the honest consequence of that verdict: the generalisation is **not** demonstrated, and the record states exactly what the evidence shows.

## The candidate revision

The candidate is the `grilling` skill with one added context-bounding instruction, at revision `444d36bd9937afddd8ed188d41807620dffba3926d59549abea5cd3289fc02bc`; the baseline is the installed skill at revision `a146842ed93ca43d833550fa9adf02e58cb63c83fea9d4b4522995b82242d4e2`. Both revisions are pinned in `evals/e1/contract.json` and committed under `skills/working/`.

## What improved, what held, what regressed

| Measure | Baseline | Candidate | Verdict |
| --- | --- | --- | --- |
| E1 replay outcome (3 trials) | completion | completion | held |
| Prompt tokens (3 trials) | 13204 | 13242 | the candidate adds 38 tokens |
| Holdout cases | none | none | not measured |
| Task success | not measurable at E1 | not measurable at E1 | not measured |
| Corrections | not measurable at E1 | not measurable at E1 | not measured |
| Tool calls | not measurable at E1 | not measurable at E1 | not measured |
| Skill size | baseline bytes | candidate bytes | the candidate is larger by the instruction |

_Table 1. The demonstration measures. The E1 level replays a text transcript slice; it does not carry the tool-result context that filled the real request, so task success, corrections, tool calls and skill size are not measurable at this level._

## The regression criterion, re-measured not assumed

The pre-declared regression criterion is: "the baseline replay of the same turn produces the same completion-or-failure outcome as recorded on 2026-12-11." It was re-measured, not assumed: the E1 replay of the text transcript slice completes in both arms (baseline 13204, candidate 13242 prompt tokens), while the recorded 2026-12-11 failure came from a request carrying accumulated tool-result context to 262143 tokens. The criterion compares outcomes across different prompts, so it is not met. This is the same reason the E1 verdict is inconclusive: the E1 level's text-only replay does not reproduce the failure, and a comparison across different prompts is not a fair comparison.

## The holdout cases

The contract's `holdout_cases` field is empty. There are no holdout cases for this candidate revision, because the E1 level cannot produce a fair comparison for the context-exhaustion pattern: the failure requires the tool-result context that the E1 text-only replay excludes. The absence of holdout cases is recorded as evidence, not hidden: the hypothesis is re-opened, and the next experiment must carry the tool-result context into the replay (which the E1 level does not do for server-log-only incidents until the v2 proxy exists) or re-scope against a pattern that the E1 level can test.

## The verdict

**Not demonstrated.** The candidate skill revision does not generalise in a way the E1 level can measure, because the E1 level cannot measure the generalisation for this pattern. The promotion task (flyingrobots/agent-coach#6) is not unblocked by this demonstration: a demonstrated generalisation unblocks it, and this is a recorded failure that re-opens the hypothesis. Installed skills are unchanged.

## What the next task owes

The investigation record's falsifier table (flyingrobots/agent-coach#3) names the two paths: carry the tool-result context into the replay, or re-scope against a pattern the E1 level can test. Until one of them produces an accepted verdict, the promotion task stays blocked and this record stands as the evidence that the E1 boundary is real.