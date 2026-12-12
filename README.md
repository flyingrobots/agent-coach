---
title: Agent-coach
subtitle: An empirical improvement system for agent behaviour
summary: What agent-coach is, how its evidence pipeline works, and where each part of the design lives.
type: explanation
audience: a reader with no prior context, including agents asked to extend the system
visibility: public
created: 2026-12-11T17:20:00-08:00
updated: 2026-12-12T00:00:00-08:00
related: [GLOSSARY.md, docs/rfc/0001-improvement-pipeline.md, docs/rfc/0002-evaluation-contract.md]
---

# Agent-coach

An empirical improvement system for agent behaviour: it reads over agent activity, records what went wrong, what went unexpectedly well, and what was flagged, and turns recurring evidence into improvements to the skills local models use.

The short version: agent-coach treats skill improvement as an evidence pipeline, not a prompting exercise. Deterministic scripts own ingestion, taxonomy application, clustering and ledger writes; agents are invoked only at named judgement seams. Improvements are proposed as experiments, evaluated against pinned baselines, and promoted through an explicit, reversible act.

```mermaid
flowchart TD
    subgraph Sources["Evidence sources"]
        S1[Client transcript databases]
        S2[Server logs]
        S3[Capture proxy, v2]
    end
    Sources --> Ingest[Ingest adapters]
    Ingest --> Ledger["Ledger: incidents and discoveries"]
    Ledger --> Review[Periodic review]
    Review --> Proposal[Proposal: hypothesis + eval]
    Proposal -->|eval passes| Canonize[Canonize into working set]
    Canonize -->|coach promote| Installed["Installed set (~/.agents/)"]
```

_Figure 1. The evidence pipeline at a glance. Evidence flows one way; the ledger is the only canonical store; promotion to the installed set is the single explicit bridge. RFC 0001 §3 shows the full layer contracts._

## Reading order

| Document | Job |
| --- | --- |
| `GLOSSARY.md` | The language of the system; every term used elsewhere is defined here |
| `docs/rfc/0001-improvement-pipeline.md` | The architecture: evidence sources, the five-layer pipeline, storage, taxonomy |
| `docs/rfc/0002-evaluation-contract.md` | The experimental contract for proposals (drafting; required before automated canonisation) |
| `docs/adr/` | The three accepted decisions: files-canonical storage, proxy-first capture, two skill sets |

_Table 1. The reading order. Start here, then the glossary, then the RFC for the part you need._

## Status

Design approved after four external review rounds; Milestone 01 (Observe: mine existing transcripts and logs into a ledger) is complete: the ingestion pipeline, the body-aware output-budget detector, and the first real ledger are in place.

## Repository layout

| Path | Holds |
| --- | --- |
| `GLOSSARY.md` | The language, including reserved tokens |
| `docs/rfc/` | RFCs for the design |
| `docs/adr/` | Architecture decision records |
| `docs/dag.md` | The rendered issue DAG view (generated) |
| `taxonomy/` | Versioned incident-class taxonomy |
| `ledger/` | Canonical incident and discovery records, JSONL, committed |
| `skills/` | The working set: skills agent-coach writes and evaluates |
| `evals/` | Proposals, baselines and outcomes |
| `src/` | The coach tooling |
| `tests/` | The test suite |

_Table 2. Repository layout. Derived state (SQLite index, quarantine, evidence store) lives outside the repository, in the platform state directory._

## First build target

Milestone 01 (Observe): mine existing client transcript databases and server logs under taxonomy v1, with idempotent ingestion, exposure accounting, and honest slice references. See RFC 0001 §9 for the acceptance requirements. The design phase is closed; the first real `ledger/*.jsonl` is committed.

## Working agreement

| Rule | Detail |
| --- | --- |
| Commit discipline | Stage and commit all changes made in a turn at the end of that turn |
| Documentation | Follow the standards in the companion `agents` repository (`DOCUMENTATION_STANDARDS.md`, `MARKDOWN.md`) |
| Vocabulary | Lives in `GLOSSARY.md`; borrowed terms (Hub, Agent, Target, Sync) belong to agent-hub and are not redefined here |

_Table 3. The working agreement. The same rules are recorded in `AGENTS.md` for agent sessions._