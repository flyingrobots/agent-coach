# agent-coach

An empirical improvement system for agent behaviour: it reads over agent activity, records what went wrong, what went unexpectedly well, and what was flagged, and turns recurring evidence into improvements to the skills local models use.

The short version: agent-coach treats skill improvement as an evidence pipeline, not a prompting exercise. Deterministic scripts own ingestion, taxonomy application, clustering and ledger writes; agents are invoked only at named judgement seams. Improvements are proposed as experiments, evaluated against pinned baselines, and promoted through an explicit, reversible act.

## Status

Design approved 2026-12-11 after four external review rounds; Milestone 01 (Observe: mine existing transcripts and logs into a ledger) is authorised. No code yet.

## Reading order

| Document | Job |
| --- | --- |
| `GLOSSARY.md` | The language of the system; every term used elsewhere is defined here |
| `docs/rfc/0001-improvement-pipeline.md` | The architecture: evidence sources, the five-layer pipeline, storage, taxonomy |
| `docs/rfc/0002-evaluation-contract.md` | The experimental contract for proposals (drafting; required before automated canonisation) |
| `docs/adr/` | The three accepted decisions: files-canonical storage, proxy-first capture, two skill sets |

## The pipeline in one paragraph

Evidence sources (client transcript databases, server logs, and eventually a capture proxy) feed adapters that write append-only ledger records: Incidents (what to prevent) and Discoveries (what to reproduce). A periodic review groups records, forms attribution hypotheses, and packages them as Proposals: falsifiable hypotheses with pinned baselines, holdout cases, and pre-declared success criteria. A Proposal whose evaluation passes is canonised into the working set of skills; `coach promote` moves an accepted revision to the installed set, where agent-hub sync distributes it. Rollback is just another recorded promotion.

## Repository layout

| Path | Holds |
| --- | --- |
| `GLOSSARY.md` | The language, including reserved tokens |
| `docs/rfc/` | RFCs for the design |
| `docs/adr/` | Architecture decision records |
| `taxonomy/` | Versioned incident-class taxonomy (to be created) |
| `ledger/` | Canonical incident and discovery records, JSONL, committed (to be created) |
| `skills/` | The working set: skills agent-coach writes and evaluates (to be created) |
| `evals/` | Proposals, baselines and outcomes (to be created) |
| `src/` | The coach tooling (to be created) |

Derived state (SQLite index, quarantine, evidence store) lives outside the repository, in the platform state directory.

## First build target

Milestone 01 (Observe): mine existing client transcript databases and server logs under taxonomy v1, with idempotent ingestion, exposure accounting, and honest slice references. See RFC 0001 §9 for the acceptance requirements. The design phase is closed; the next artifact is evidence — the first real `ledger/*.jsonl`.

## Working agreement

- Stage and commit all changes made in a turn at the end of that turn.
- Documentation follows the standards in the companion `agents` repository (`DOCUMENTATION_STANDARDS.md`, `MARKDOWN.md`).
- Vocabulary lives in `GLOSSARY.md`; borrowed terms (Hub, Agent, Target, Sync) belong to agent-hub and are not redefined here.