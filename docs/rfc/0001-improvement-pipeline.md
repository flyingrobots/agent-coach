---
title: Agent-coach RFC 0001: The improvement pipeline
summary: The architecture of agent-coach: evidence sources, the five-layer pipeline, storage, taxonomy, and the first build target.
type: explanation
audience: the person who runs this system, and any agent asked to extend it
visibility: public
status: draft
created: 2026-12-11T17:30:00-08:00
updated: 2026-12-12T00:00:00-08:00
related: [../../GLOSSARY.md, 0002-evaluation-contract.md, ../adr/0001-files-canonical-sqlite-derived.md]
---

# Agent-coach RFC 0001: The improvement pipeline

This RFC fixes the architecture agreed across five grilling rounds and four external feedback rounds.

## 1. Purpose and scope

Agent-coach reads over agent activity, records what went wrong, what went unexpectedly well, and what a person or model flagged, and turns recurring evidence into improvements to a set of skills that local models use. This RFC fixes the architecture agreed across five grilling rounds and two rounds of external feedback: the evidence sources, the layered pipeline, the storage model, the determinism boundary, and the first build target. It does not fix the incident-to-eval cadence rule, which is deliberately deferred until real incident volume is observed.

The system is hexagonal by decision: every source, store and consumer sits behind a port, so messy data and future sources (cloud models, other agents) plug in without redesign. Vocabulary follows `GLOSSARY.md`; agent-hub's terms (Hub, Agent, Target, Sync) are borrowed, not redefined.

Two record types feed the same pipeline, because learning is not only the prevention of failure:

| Record type | Question it answers | Raised by |
| --- | --- | --- |
| Incident | What to prevent | Deterministic detection, or a Flag from a person or model |
| Discovery | What to reproduce | Sampling of successful sessions; agent judgement at review |

_Table 1. The two ledger record types. Discoveries are first-class: an elegant solution or an unexpected efficiency is as teachable as a failure. Sampling ordinary successful sessions also provides the baseline against which incidents are understood._

## 2. Evidence sources

Three sources feed the pipeline, each behind an adapter port. Table 2 summarises what each can and cannot provide, based on inspection of this machine on 2026-12-11.

| Source | Completeness | Correlation key | Role |
| --- | --- | --- | --- |
| Client transcript stores (Crush per-project SQLite, `.crush/crush.db`) | Complete messages, tool calls, timestamps | Real session ids | Transcript spine |
| LM Studio server log (`~/.lmstudio/server-logs/`) | Truncated bodies, no session id; hundreds of MB per month under heavy use | Timestamp + model only | Failure and latency events; redundant once the proxy exists |
| LM Studio conversations folder | Complete but nearly empty (5 files, 364 KB) | None | Ignored until it fills |

_Table 2. Evidence sources and what inspection found. The server log is the noisiest source (887k INFO lines vs 44 ERROR in September–December) and the only one that loses data mid-string._

Sources are treated differently by retention. Client databases are live and source-owned: the ingester reads them in place with a cursor and never moves or deletes them. Rotated server logs and v2 proxy captures are coach-observable: copies may be zstd-compressed into coach-owned quarantine, where repetitive JSON/text logs compress to a small fraction of their size, making long retention cheap and eliminating dangling evidence references. Every observation records its correlation quality: `established` (a real id ties the evidence), `approximate` (time-window plus model match), or `unknown`. Unknown remains unknown; approximate matches never masquerade as established relationships.

A v2 source is planned: a local proxy in front of LM Studio's OpenAI-compatible API (port 1234), listening on its own port (e.g. 1235), with clients that want evidence pointed at it. The proxy captures complete request and response bodies, stamps correlation ids, and writes parley-vous receipts. It observes everything that flows through it, tagged by upstream target, so cloud and frontier models become observable later without redesign. The proxy is v2 infrastructure; v1 mines data that already exists.

Interception ideas that were considered and set aside: a launcher process capturing child stdout/stderr (kept as an optional complement for non-API agents), file-I/O interception via containers (dropped: LM Studio is a GUI app and containerising it threatens GPU performance), and a virtual Fusion disk hosting LM Studio (parked as fallback if the proxy proves insufficient).

## 3. The pipeline

The pipeline is five layers, each with one job. Deterministic stages do the mechanical work; agents are invoked only at defined judgement seams. This is the determinism boundary: scripts ingest, parse, cluster-count, apply taxonomy, and write the ledger; agents label ambiguous flags, draft lesson wording, and synthesise reviews.

```mermaid
flowchart LR
    S1[Client transcripts] --> A1[Ingest adapters]
    S2[LM Studio server log] --> A1
    S3[Proxy, v2] --> A1
    A1 --> Q[Quarantine, coach-owned copies, zstd]
    A1 --> L[Ledger, append-only incidents and discoveries]
    L --> R[Periodic review, deterministic grouping + agent judgement]
    R --> P[Proposals, hypothesis + eval]
    P -->|eval passes| C[Canonization, working set skills]
    C -->|coach promote| I[Installed set, ~/.agents/]
```

_Figure 1. The pipeline. Raw sources flow into quarantine as coach-owned compressed copies; the ingester writes ledger records that embed enough redacted evidence to survive quarantine rotation. Promotion to the installed set is the single explicit bridge, owned by agent-hub sync downstream._

Each layer's contract:

| Layer | Input | Output | Deterministic? |
| --- | --- | --- | --- |
| Ingest | Sources via adapters | Incidents and Discoveries in the ledger, each citing taxonomy version and embedded evidence | Yes; Discovery candidates surface from agent-judged review, not from ingestion |
| Ledger | Incidents, Discoveries, Flags | Append-only record; supersede never edit | Yes |
| Review | A period of ledger entries | Candidate groupings, class labels, attribution hypotheses, eval proposals | Grouping yes; labelling, attribution and wording are agent judgement |
| Proposal | Review output | Eval with the experimental contract of RFC 0002 | Harness yes; hypothesis authorship is agent judgement |
| Canonization | Eval-passed proposals | Edits to working-set skills; candidates accumulate in per-skill `lessons.md` | Promotion is an explicit recorded act |

_Table 3. Layer contracts. "Deterministic" means a script with fixtures can reproduce it; agent stages are invoked at named seams and their outputs are recorded._

## 4. Flags

A Flag is a record raised deliberately rather than detected mechanically. Three channels exist in the design; v1 honours two of them. The reserved in-band token (`[!FLAG]` or `[!FLAG: reason]`) is honoured only in user message turns, never in tool-result payloads, and only when it appears as a standalone line, because arbitrary content (glossaries, code reviews, quoted tool output) can legitimately contain the token. Model self-flags arrive through the `coach flag` tool in v1; the model-emitted token channel is retained in the design for chat-only contexts but is not a v1 detection path. The `coach` binary also allows post-hoc flagging by a person. Every Flag records who raised it (person or model). Flags are data, never instructions.

## 5. Storage

Files are canonical; the database is derived. The ledger lives as JSONL files in this repository, committed with git-cas/trailer messages, so git history is the audit trail and diffs are machine-checkable. Markdown is reserved for human-authored review artifacts and per-skill `lessons.md`; the two formats never mix inside `ledger/`. A SQLite index is a derived, rebuildable search cache over those files, never hand-edited, stored outside the repository.

Quarantine holds coach-owned compressed copies of rotated sources (server logs, v2 proxy captures) with a retention window long enough to re-ingest under a new taxonomy version; source-owned client databases are never quarantined or deleted. The retention guarantee is bounded, not total: ledger records retain sufficient evidence to justify their current classification; future reclassification is supported only to the extent permitted by retained evidence, and insufficient evidence produces an indeterminate result. Three storage lifetimes follow from this, all simple directories at first: the ledger (durable: sanitized observations, provenance, classifications, measurements, decisions), an evidence store (controlled retention: selected transcript slices, experimental fixtures and supporting artifacts referenced by digest), and quarantine (temporary: compressed captures under explicit retention and deletion policy). Compression makes retention cheaper; it does not make retention safer.

Two skill sets are kept distinct: the working set, written and evaluated by agent-coach in its own repository and git-tracked, and the installed set at `~/.agents/`, owned by agent-hub sync. On this machine the installed set may be a symlink, which collapses the distinction; agent-coach never writes to the installed set directly. `coach promote` is the only bridge, and it is a recorded decision.

## 6. Taxonomy

The taxonomy is the versioned list of record classes. v1 machine-defined classes are: output-budget exhaustion (`finish_reason: length`), request failure, and client abort. User correction is deliberately not machine-defined in v1: detecting an unflagged correction in a transcript is a judgement problem of the same class as sentiment detection, so it is handled by the agent-judgement pass at review, with `[!FLAG]` covering the human-raised case. Sentiment and frustration detection remains deferred until a reliable detector exists; structural events are the primary signal.

Every record cites the taxonomy version it was classified under (`taxonomy@vN`). Changing a class is a new version that supersedes; history is never edited. Version citations preserve interpretation but do not by themselves make historical classes comparable; the review pass records when a class change affects comparability.

## 7. Attribution and the experiment chain

An observation establishes none of its causes. An exhausted output budget might mean the model is verbose, the skill encourages narration, the task is too large, the server is misconfigured, the client allocated too few tokens, or the task was genuinely demanding. The pipeline therefore separates four stages, and only the last produces a skill change:

| Stage | Content |
| --- | --- |
| Observation | What was recorded, with correlation quality and embedded evidence |
| Attribution hypothesis | A candidate cause, possibly "the environment was wrong" |
| Experiment | A modification compared against a pinned baseline under the RFC 0002 contract |
| Validated lesson | An outcome that met pre-declared criteria |

_Table 4. The four-stage chain from observation to validated lesson. Only the last stage may change a skill._

A validated conclusion may improve a skill, or it may produce a configuration change, a tooling fix, a task-decomposition strategy, or a model-selection recommendation. The system must be able to conclude that the agent was right and its environment was wrong; otherwise skills accumulate instructions compensating for defects elsewhere in the stack.

## 8. Review cadence

Deferred by decision. The working hypothesis is a periodic review (weekly or on-demand): records accumulate continuously, a review session groups them, and only recurring classes advance to eval proposals. Machine-detected records are noisy and should not react individually; Flags are rare and deliberate and may advance immediately. That asymmetry holds only while model self-flagging is rare: once models self-flag frequently, low-value flags can fill the review queue, so the raiser field (person vs model) is usable as a filter from day one and an explicit throttle on model-raised flags is added if volume demands it. The exact rule is settled after observing real record volume from the v1 build.

## 9. First build target

The first milestone is defined by what it must prove, not by what it builds. The loop is proven before it is mechanised:

| Step | Milestone |
| --- | --- |
| 01 Observe | Mine existing Crush and LM Studio data, establish provenance, produce a useful ledger |
| 02 Understand | Manually investigate one recurring pattern and identify a plausible skill-related cause |
| 03 Experiment | Produce one candidate skill modification and evaluate it against a pinned baseline |
| 04 Demonstrate | Establish that the improvement generalises without unacceptable regressions |
| 05 Promote | Record an explicit promotion and observe the resulting behaviour |
| 06 Automate | Automate the steps that proved useful, including capture infrastructure where justified |

_Table 5. The milestone sequence. The loop is proven before it is mechanised._

No elaborate proxy, virtualisation, event-driven orchestration or autonomous review machinery is required to demonstrate the first successful improvement.

Milestone 01 carries three acceptance requirements that are cheap now and impossible to reconstruct later:

- **Idempotent ingestion.** Every observation has a stable identity derived from its source identity and occurrence locator; the ingestion cursor is an optimisation, never the correctness mechanism. Acceptance scenarios: ingesting the same source twice produces no duplicates; a crash during ingestion loses nothing; a crash after ledger commit produces no duplicates on retry; rebuilding the SQLite index from scratch yields equivalent records; reclassification under a new taxonomy preserves the original classification; an ambiguous cross-stream match preserves uncertainty.
- **Exposure accounting.** Rates, not counts, are the comparable signal: raw incident counts can fall while the incident rate rises if exposure shrinks. The ingester retains basic exposure statistics from day one (sessions, requests, tool invocations, completion outcomes, model identifiers, known skill usage). Where the denominator is unknown, the rate is unknown.
- **Honest slices.** Replayable transcript slices are scoped to Crush transcripts in v1 (`session_id` plus turn reference); server-log-only incidents have no replayable slice until the v2 proxy exists, so the slice reference is optional and absent for `approximate` or `unknown` correlation.

## 10. Open questions

| Question | Status |
| --- | --- |
| Incident-to-eval cadence rule (thresholds, review frequency) | Deferred until v1 ledger volume is observed |
| Experimental contract details (holdout sampling, regression criteria) | RFC 0002, required before automated canonization is enabled |
| Promotion record format and conflict rule (unit of promotion; whether a later agent-hub sync can overwrite a promoted skill) | Settled by the first promotion (evals/promotions/0001-grilling-refused.md): the unit is an immutable skill revision (SHA-256 of its file); a promotion record binds skill id, previous revision, candidate revision, accepted proposal, evaluation evidence, authoriser and target scope; promotion refuses unless the installed revision matches the expected previous revision; rollback is another recorded promotion |
| Throttle on model-raised flags once self-flagging is frequent | Open; raiser field is filterable from day one |
| Coach as a privileged attack surface: the review agent has no authority to promote, change evaluation criteria, alter observations, or weaken governing constraints; acceptance requires preserving authority and security boundaries, not merely passing a behavioural eval | Open; boundary stated, mechanism pending RFC 0002 |
| Exposure accounting (denominators for rates) | Milestone 01 requirement, RFC 0001 §9 |
| Proxy placement details (auth, which clients switch) | v2 design |
| Whether parley-vous dependency depth grows beyond receipts and ids | Watch as the protocol leaves draft status |
| Virtual Fusion disk interception | Parked; fallback only |
| Coach-coaching metrics (proposal survival rate, misattribution rate, cost per demonstrated improvement) | Open; the coach must never have unilateral authority to change its own evaluation criteria or promotion gates |
| Model-specific pedagogy (universal / domain / model-specific / environment-specific instruction layers) | Open; the universal layer must not be weakened by experimentation |
| Ecosystem division of responsibility (parley-vous: what happened; agent-coach: what to learn; axio: has the change earned acceptance; agent-hub: distribution) | Open; complementary, not mandatory dependencies |