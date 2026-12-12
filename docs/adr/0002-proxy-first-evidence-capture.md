---
title: ADR 0002: Proxy-first evidence capture
summary: A decision record for agent-coach: the context, the decision, and its consequences.
type: decision
audience: maintainers of agent-coach
visibility: public
status: accepted
created: 2026-12-11T17:30:00-08:00
related: [../GLOSSARY.md, ../docs/rfc/0001-improvement-pipeline.md]
---

# ADR 0002: Proxy-first evidence capture

## Context

The LM Studio server log is the most accessible evidence source but is lossy: request bodies are truncated mid-string, there is no session or conversation id, and usage is recorded for only a fraction of completions. Complete evidence is needed for incident detection and correlation.

## Decision

Capture evidence primarily through a local proxy in front of LM Studio's OpenAI-compatible API: the proxy listens on its own port, forwards to the real server, captures complete request and response bodies, stamps correlation ids, and writes parley-vous receipts. Clients that want evidence point at the proxy; LM Studio itself is untouched. The proxy is v2 infrastructure; v1 mines existing data (Crush SQLite databases and server logs).

## Consequences

- Complete bodies, exact usage and finish reasons, and correlation ids stamped per request become available for API traffic, including cloud models routed through the proxy later. Client sessions are not reconstructed by the proxy alone unless the client propagates correlating metadata; session-level correlation still depends on the client's own identifiers.
- The lossy server log is demoted to a redundant signal.
- Cost: one more process to run, and clients must be pointed at the proxy port. File-I/O interception (containers) and a virtual Fusion disk were considered and set aside as higher-friction alternatives.