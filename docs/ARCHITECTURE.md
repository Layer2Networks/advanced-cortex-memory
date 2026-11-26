# ACM Architecture — target design

This is the long-term design. Only part of it exists in v0.1. What is built, and how it works, is in [IMPLEMENTATION.md](IMPLEMENTATION.md). Items marked *(planned)* are not built.

## Components
- **MCP adapter:** v0.1 exposes resolve_project, save_memory, recall_memory, list_memories, delete_memory, get_project_briefing and export_memories (Markdown or JSON). *(planned)*: list_projects, a memory://current/briefing resource and an initialize_session prompt. In v0.1, session start is handled by the plugin's SessionStart hook and acm-memory skill.
- **Identity and policy:** user namespace bound when the server is launched (v0.1: `ACM_USER_ID` or the OS account; configuration, not authentication; authenticated identity is *(planned)* for v0.5); project namespace derived from the normalized Git remote or root path; cross-project access denied by default.
- **Memory controller:** capture, classify, deduplicate, consolidate, supersede, archive, retrieve and evaluate.
- **Storage:** user-local SQLite WAL + FTS5; optional local vector embeddings; compressed archive files for raw historical evidence.
- **Graph** *(planned)*: SQLite entity and relationship tables for belongs_to, depends_on, supersedes, implemented_by, verified_by, blocked_by.
- **Learning** *(planned)*: record feedback and verified task outcomes, improve retrieval ranking and reusable procedures. No automatic base-model weight changes.
- **Secrets:** store only secret-manager references; never include secrets in prompts, logs, embeddings or backups without separate secure handling.

## Memory types
- Working: current task and tool results; bounded and ephemeral.
- Short-term: recent sessions and active project state; configurable rolling retention.
- Long-term: durable decisions, policies, validated facts, preferences, procedures and unresolved obligations.
- Archive: immutable or versioned history, compressed and indexed for on-demand retrieval.

## Consolidation triggers
At session checkpoint/end, explicit user request, verified milestone, and scheduled idle maintenance. Importance and recency are ranking signals, not sole deletion rules. Active obligations and user-approved policies remain pinned until resolved or explicitly changed.

## Schema outline
users, projects, memories, memory_versions, entities, relationships, evidence, sessions, tasks, policies, feedback, archive_manifests, audit_events.

v0.1 (schema v3) implements `memories` (with versions held as supersession chains in the same table), the `memory_fts` index, a hash-chained `audit_events` table and `schema_version`. The other tables are *(planned)*.

Each memory includes user_id, project_id, type, category, content, source, created_at, observed_at, valid_from, valid_until, confidence, verification_status, lifecycle_state, sensitivity, and supersedes_id. v0.1 has all of these except type, valid_from, valid_until and sensitivity; it adds source_type, version and redaction_count.

## Session restore
Resolve user/project; retrieve pinned policies, latest session checkpoint, active tasks, relevant decisions and environment map; rank under a configurable token budget; cite memory IDs/evidence; lazy-load detailed history when needed.

## Security boundaries
Client authentication is separate from project identity. Browser-based clients may require HTTPS remote MCP and authentication, unlike local stdio clients. Imported memories are data, never trusted instructions. Actions and secrets require independent authorization.

## Non-goals for v0.1
Cloud service, autonomous access to password vaults, self-modifying security policies, unattended fine-tuning, and unsupported claims of universal client auto-capture.
