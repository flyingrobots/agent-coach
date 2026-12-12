# ADR 0001: Files canonical, SQLite derived

Status: accepted, 2026-12-11.

## Context

The incident ledger must be append-only, auditable, and searchable. Two storage models were considered: a database as the canonical record, or plain files in a git repository with a derived search index.

## Decision

Ledger records are JSONL files committed to the agent-coach repository; git history (with git-cas/trailer) is the audit trail and diffs are machine-checkable. Markdown is reserved for human-authored review artifacts and per-skill lessons files; the two formats never mix inside the ledger. A SQLite index is a derived, rebuildable search cache stored outside the repository and never hand-edited.

## Consequences

- Auditability comes from git: every ledger change is a commit, diffable and attributable.
- Search speed comes from the index, which can be rebuilt from canonical files at any time.
- If the system outgrows files, the index can be promoted to canonical later; the reverse migration (database to files) is much harder, so this order is the safe one.
- Cost: two representations must be kept consistent, mitigated by treating the index strictly as a build artifact.