---
title: ADR 0003: Two skill sets with one promotion bridge
summary: A decision record for agent-coach: the context, the decision, and its consequences.
type: decision
audience: maintainers of agent-coach
visibility: public
status: accepted
created: 2026-12-11T17:30:00-08:00
related: [../GLOSSARY.md, ../docs/rfc/0001-improvement-pipeline.md]
---

# ADR 0003: Two skill sets with one promotion bridge

## Context

Agent-coach writes and evaluates skills; agent-hub distributes skills to every agent on a machine. On this machine the installed set (`~/.agents/`) may be a symlink to a git checkout, which makes "where is this skill installed?" ambiguous; on other machines the sets are separate directories and the distinction is clean.

## Decision

Two concepts are kept distinct: the working set (skills agent-coach writes and evaluates, living in the agent-coach repository, git-tracked) and the installed set (what models actually read, at `~/.agents/`, owned by agent-hub sync). `coach promote` is the single explicit, recorded act that moves a canonized skill from working to installed. Agent-coach never writes to the installed set directly.

## Consequences

- The symlink ambiguity becomes irrelevant: coach writes only to its own repository.
- Promotion is a decision with a record, not a side effect of canonization.
- Cost: a deliberate extra step between "eval passed" and "in use everywhere".