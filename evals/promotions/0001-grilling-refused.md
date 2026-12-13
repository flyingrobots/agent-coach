---
title: Promotion record 0001: the grilling candidate refused
summary: The first promotion act under the promotion contract: the grilling candidate revision is refused because its generalisation is not demonstrated, and the refusal is the reconciliation point that re-opens the hypothesis.
type: explanation
audience: the person who runs this system, and the next promotion that follows an accepted verdict
visibility: public
created: 2026-12-13T00:00:00-08:00
updated: 2026-12-13T00:00:00-08:00
related: [../../evals/demonstrations/0001-e1-boundary.md, ../../evals/e1/contract.json, ../../docs/adr/0003-two-skill-sets.md]
---

# Promotion record 0001: the grilling candidate refused

## The promotion contract

The promotion contract is settled here for the first time, per RFC 0001 §10's open question "Promotion record format and conflict rule". The unit of promotion is an immutable skill revision, identified by the SHA-256 of its file. A promotion record binds: skill id, previous revision, candidate revision, accepted proposal, evaluation evidence, authoriser, and target scope. Promotion refuses unless the installed revision matches the expected previous revision; rollback is another recorded promotion.

## The refused promotion

| Field | Value |
| --- | --- |
| skill id | grilling |
| previous revision | `a146842ed93ca43d833550fa9adf02e58cb63c83fea9d4b4522995b82242d4e2` |
| candidate revision | `444d36bd9937afddd8ed188d41807620dffba3926d59549abea5cd3289fc02bc` |
| accepted proposal | E1 experiment 0001 (evals/e1/experiment-0001.md) |
| evaluation evidence | evals/e1/contract.json (verdict: inconclusive) |
| authoriser | the person who runs this system |
| target scope | installed set (~/.agents/) |
| **outcome** | **refused** |

_Table 1. The refused promotion record. The contract fields are bound; the outcome is refused because the candidate's generalisation is not demonstrated._

## Why the promotion was refused

The demonstration record (evals/demonstrations/0001-e1-boundary.md) records that generalisation is **not** demonstrated: the E1 verdict for the candidate skill revision is inconclusive, the regression criterion is re-measured and not met, and the holdout cases are empty because the E1 level cannot produce a fair comparison for the context-exhaustion pattern. Issue #6's prerequisite (#5) is satisfied only in the sense that the demonstration record exists and honestly records the failure. The promotion was refused at the contract level: the candidate's generalisation is not demonstrated, so the promotion contract's prerequisite is not met. The installed revision matches the expected previous revision (the baseline), so the code's refuse-on-mismatch check would have passed; the refusal is operator judgment against the contract, not a code-enforced gate. The hypothesis is re-opened.

The refusal is the reconciliation point: the installed set is unchanged, the candidate stays in the working set, and the next promotion follows the same record shape once an accepted verdict exists.

## Post-promotion behaviour observation

The installed set carries the baseline revision `a146842e…` unchanged. No behaviour changed, because no promotion was executed. The observation is recorded here as the evidence that the promotion was refused: the installed set was not touched.

## What the next promotion owes

A demonstrated generalisation. The demonstration record names the two paths: carry the tool-result context into the replay, or re-scope against a pattern the E1 level can test. Until one of them produces an accepted verdict, the promotion stays refused and this record stands as the shape the next promotion follows.