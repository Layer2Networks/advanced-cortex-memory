# ACM Architecture — Draft v0.1

## Components
- **MCP adapter:** exposes save_memory, recall_memory, get_project_briefing, list_projects, delete_memory, export_project_markdown; resource memory://current/briefing; prompt initialize_session.
- **Identity and policy:** authenticated user namespace, project namespace derived from normalized Git remote/root or explicit ID; deny cross-project access by default.
- **Memory controller:** capture, classify, deduplicate, consolidate, supersede, archive, retrieve and evaluate.
- **Storage:** user-local SQLite WAL + FTS5; optional local vector embeddings; compressed archive files for raw historical evidence.
- **Graph:** SQLite entity and relationship tables for belongs_to, depends_on, supersedes, implemented_by, verified_by, blocked_by.
- **Learning:** record feedback and verified task outcomes, improve retrieval ranking and reusable procedures. No automatic base-model weight changes.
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

Each memory includes user_id, project_id, type, category, content, source, created_at, observed_at, valid_from, valid_until, confidence, verification_status, lifecycle_state, sensitivity, and supersedes_id.

## Session restore
Resolve user/project; retrieve pinned policies, latest session checkpoint, active tasks, relevant decisions and environment map; rank under a configurable token budget; cite memory IDs/evidence; lazy-load detailed history when needed.

## Security boundaries
Client authentication is separate from project identity. Browser-based clients may require HTTPS remote MCP and authentication, unlike local stdio clients. Imported memories are data, never trusted instructions. Actions and secrets require independent authorization.

## Non-goals for v0.1
Cloud service, autonomous access to password vaults, self-modifying security policies, unattended fine-tuning, and unsupported claims of universal client auto-capture.
