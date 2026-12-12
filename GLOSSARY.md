# agent-coach

The language of agent-coach: the layered system that reads over agent activity,
identifies lessons, and improves the skills local models use to carry out tasks.

## Language

### What is observed

**Source**:
One place agent activity is recorded and read from: a client transcript store (Crush's per-project SQLite), the LM Studio server log, the LM Studio conversations folder.
_Avoid_: log, data source, input

**Transcript**:
The complete, ordered record of one conversation between a person and an agent: messages, tool calls, tool results.
_Avoid_: log, session dump

**Session**:
One continuous run of conversation, identified by the source that owns the identifier (Crush session id, LM Studio run id).
_Avoid_: chat, conversation, thread

**Incident**:
One observed event worth learning from, recorded in the ledger with evidence. Classes in v1 are machine-defined: output-budget exhaustion, request failure, client abort. User correction is judgement-defined, not machine-defined.
_Avoid_: event, bug, error (unless it is literally one of those)

**Discovery**:
A ledger record of something that went unexpectedly well and is worth reproducing: an effective strategy, an elegant solution, an exceptional efficiency. Feeds the same Lesson → Proposal → Eval pipeline as an Incident.
_Avoid_: success case, win

**Observation**:
What was recorded: an incident, a discovery, or a flag, with its embedded evidence and correlation quality. An observation establishes none of its causes.
_Avoid_: fact (unless literally one)

**Attribution hypothesis**:
A candidate cause for an observation, which may conclude that the environment was wrong rather than the agent. Attribution precedes experiment; only a validated lesson may change a skill.
_Avoid_: diagnosis, root cause (until validated)

**Correlation quality**:
The recorded strength of the tie between an observation and its evidence: established (a real id), approximate (time-window plus model match), or unknown. Unknown remains unknown.
_Avoid_: confidence, linkage

**Flag**:
A record raised deliberately rather than detected mechanically: an incident or a discovery, raised by a person (in-band marker or CLI) or by the model itself (self-flag).
_Avoid_: annotation, note

**Lesson**:
A candidate improvement proposed from one or more records (incidents, discoveries, or flags), not yet applied to any skill.
_Avoid_: tip, insight, takeaway

**Proposal**:
A Lesson packaged as an experiment: a hypothesis, an eval, and measured outcomes.
_Avoid_: suggestion, idea

**Canonization**:
The act of accepting a Proposal and writing the improvement into a skill, after its eval passes.
_Avoid_: commit, merge, apply

### What is improved

**Skill**:
A portable instruction document a model reads to carry out a class of tasks.
_Avoid_: prompt, plugin

**Meta-skill**:
A skill in agent-coach's own set, written for use by any local model, distributed through agent-hub.
_Avoid_: coach skill

**Eval**:
A measurement attached to a Proposal: a hypothesis, a baseline, and outcomes that can be compared against the baseline.
_Avoid_: test, benchmark (unless literally one)

**Taxonomy**:
The versioned list of incident classes the system recognises. Every Incident cites the taxonomy version it was classified under; changes supersede, never edit.
_Avoid_: categories, labels (unless literally one)

**Working set**:
The skills agent-coach writes and evaluates, kept in its own repository and git-tracked.
_Avoid_: source skills, draft skills

**Installed set**:
The skills a machine actually uses, at `~/.agents/` (possibly a symlink), managed by agent-hub sync.
_Avoid_: deployed skills, active skills

**Promotion**:
The single explicit, recorded act of moving a canonized skill from the working set to the installed set.
_Avoid_: deploy, sync (that is agent-hub's word)

### What stores what

**Ledger**:
The append-only record of incidents and discoveries. Canonical form: JSONL files in this repository, committed; git history is the audit trail. Markdown is reserved for human-authored review artifacts and lessons files; the two formats never mix inside the ledger.
_Avoid_: database (as canonical storage)

**Index**:
A derived, rebuildable search cache over the ledger (SQLite). Never hand-edited; rebuilt from canonical files.
_Avoid_: database (as the record of truth)

**Quarantine**:
The holding area for coach-owned compressed copies of rotated sources (server logs, proxy captures), retained long enough to re-ingest under a new taxonomy version. Source-owned client databases are never quarantined or deleted.
_Avoid_: archive, backup

### Borrowed from agent-hub (do not redefine)

**Hub**, **Agent**, **Target**, **Sync**: see `~/git/agent-hub/GLOSSARY.md`. agent-coach consumes those terms; it does not add to them.

### Reserved tokens

**`[!FLAG]` / `[!FLAG: reason]`**:
The in-band marker a person uses mid-conversation to raise a Flag. Reserved; content must never emit it accidentally. The v1 ingester honours it only in user message turns, only as a standalone line, and never in tool-result payloads.
_Avoid_: variants not listed here