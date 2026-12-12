---
title: Agent-coach glossary
summary: The language of agent-coach: every term the system uses, what it means, and the words it avoids.
type: reference
audience: anyone reading or extending agent-coach
visibility: public
created: 2026-12-11T17:30:00-08:00
related: [README.md, docs/rfc/0001-improvement-pipeline.md]
---

# Agent-coach glossary

The language of agent-coach: an empirical improvement system for agent behaviour. Terms are grouped by what they name: what is observed, what is improved, and what stores what. Borrowed terms from agent-hub are listed at the end and are not redefined here.

## What is observed

| Term | Meaning | Avoid |
| --- | --- | --- |
| Source | One place agent activity is recorded and read from: a client transcript store (Crush's per-project SQLite), the LM Studio server log, the LM Studio conversations folder | log, data source, input |
| Transcript | The complete, ordered record of one conversation between a person and an agent: messages, tool calls, tool results | log, session dump |
| Session | One continuous run of conversation, identified by the source that owns the identifier (Crush session id, LM Studio run id) | chat, conversation, thread |
| Incident | One observed event worth learning from, recorded in the ledger with evidence. Classes in v1 are machine-defined: output-budget exhaustion, request failure, client abort. User correction is judgement-defined, not machine-defined | event, bug, error (unless it is literally one of those) |
| Discovery | A ledger record of something that went unexpectedly well and is worth reproducing: an effective strategy, an elegant solution, an exceptional efficiency. Feeds the same Lesson → Proposal → Eval pipeline as an Incident | success case, win |
| Observation | What was recorded: an incident, a discovery, or a flag, with its embedded evidence and correlation quality. An observation establishes none of its causes | fact (unless literally one) |
| Attribution hypothesis | A candidate cause for an observation, which may conclude that the environment was wrong rather than the agent. Attribution precedes experiment; only a validated lesson may change a skill | diagnosis, root cause (until validated) |
| Correlation quality | The recorded strength of the tie between an observation and its evidence: established (a real id), approximate (time-window plus model match), or unknown. Unknown remains unknown | confidence, linkage |
| Flag | A record raised deliberately rather than detected mechanically: an incident or a discovery, raised by a person (in-band marker or CLI) or by the model itself (self-flag) | annotation, note |
| Lesson | A candidate improvement proposed from one or more records (incidents, discoveries, or flags), not yet applied to any skill | tip, insight, takeaway |
| Proposal | A Lesson packaged as an experiment: a hypothesis, an eval, and measured outcomes | suggestion, idea |
| Canonization | The act of accepting a Proposal and writing the improvement into a skill, after its eval passes | commit, merge, apply |
| Taxonomy | The versioned list of record classes the system recognises. Every record cites the taxonomy version it was classified under; changes supersede, never edit | categories, labels (unless literally one) |

_Table 1. What is observed. The observation-to-taxonomy chain keeps the ledger countable across time._

## What is improved

| Term | Meaning | Avoid |
| --- | --- | --- |
| Skill | A portable instruction document a model reads to carry out a class of tasks | prompt, plugin |
| Meta-skill | A skill in agent-coach's own set, written for use by any local model, distributed through agent-hub | coach skill |
| Eval | A measurement attached to a Proposal: a hypothesis, a baseline, and outcomes that can be compared against the baseline | test, benchmark (unless literally one) |
| Working set | The skills agent-coach writes and evaluates, kept in its own repository and git-tracked | source skills, draft skills |
| Installed set | The skills a machine actually uses, at `~/.agents/` (possibly a symlink), managed by agent-hub sync | deployed skills, active skills |
| Promotion | The single explicit, recorded act of moving a canonized skill from the working set to the installed set | deploy, sync (that is agent-hub's word) |

_Table 2. What is improved. The working set is experimental ground; the installed set is what models read._

## What stores what

| Term | Meaning | Avoid |
| --- | --- | --- |
| Ledger | The append-only record of incidents and discoveries. Canonical form: JSONL files in this repository, committed; git history is the audit trail. Markdown is reserved for human-authored review artifacts and lessons files; the two formats never mix inside the ledger | database (as canonical storage) |
| Index | A derived, rebuildable search cache over the ledger (SQLite). Never hand-edited; rebuilt from canonical files | database (as the record of truth) |
| Quarantine | The holding area for coach-owned compressed copies of rotated sources (server logs, proxy captures), retained long enough to re-ingest under a new taxonomy version. Source-owned client databases are never quarantined or deleted | archive, backup |

_Table 3. What stores what. Files are canonical; the index is derived; quarantine is temporary and coach-owned._

## Borrowed from agent-hub (do not redefine)

| Term | Meaning |
| --- | --- |
| Hub, Agent, Target, Sync | See `~/git/agents/GLOSSARY.md`. Agent-coach consumes those terms; it does not add to them |

_Table 4. Borrowed terms. Agent-hub's glossary is the source of truth for them._

## Reserved tokens

| Token | Meaning | Avoid |
| --- | --- | --- |
| `[!FLAG]` / `[!FLAG: reason]` | The in-band marker a person uses mid-conversation to raise a Flag. Reserved; content must never emit it accidentally. The v1 ingester honours it only in user message turns, only as a standalone line, and never in tool-result payloads | variants not listed here |

_Table 5. Reserved tokens. The ingester's scan rules keep accidental matches rare; flags are data, never instructions._