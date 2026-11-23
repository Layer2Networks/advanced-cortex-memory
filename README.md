# Advanced Cortex Memory (ACM)

Local-first adaptive cognitive memory for AI agents. Maintained by Layer2Networks.

## Mission
Enable users to move among AI agents without repeating project history. ACM stores user-controlled memories, learns from verified outcomes and corrections, and restores the right context quickly.

## Principles
- Local-first: no hosted account required; user controls storage, export and deletion.
- Project isolation by default; cross-project retrieval requires explicit policy.
- Separate observations, verified facts, preferences, policies, procedures and secrets.
- Never store plaintext passwords, tokens or private keys in memory or embeddings.
- Evidence, provenance, confidence, validity and supersession are first-class.
- Learning means improving memory organization, retrieval and procedures; model training is optional and opt-in.
- AI agents cannot silently change security policy or execute privileged operations.

## Initial roadmap
- v0.1: MCP server, SQLite WAL/FTS5, project identity, CRUD, briefing, export, tests.
- v0.2: local embeddings, hybrid retrieval, lifecycle/consolidation, memory graph.
- v0.3: CLI installers, client-specific integrations, session capture, backups.
- v0.4: learning feedback/evaluation, procedural memory, archive tiers.
- v0.5: authenticated remote access, multi-device sync and optional dashboard.

See [architecture](docs/ARCHITECTURE.md), [agent instructions](AGENTS.md) and [security](docs/SECURITY.md).

## Status
Architecture and planning. No working MCP implementation has been released.

## Licensing
All rights reserved pending selection of an open-source license. Do not assume public redistribution permission.
