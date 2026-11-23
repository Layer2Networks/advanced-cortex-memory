# ACM v0.1 — Claude Code and Ruflo detailed execution plan

Status: engineering instructions for research, reviews and feature-branch implementation; **no autonomous merges or production release**.
Project: private `Layer2Networks/advanced-cortex-memory`; Monday board 18441101509. GitHub issues are authoritative engineering identities.

## Phase 0: establish evidence baseline (required before edits)
- Inspect default branch, recent commits, file tree, dependencies/lockfiles, GitHub Actions, open/closed issues and PRs, reviews, branch protections and checks.
- Read `README.md`, `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/SECURITY.md` and `docs/PROJECT_MANAGEMENT.md` from `chore/acm-pm-setup` if not merged.
- Evaluate PR #5 without merging. Determine status of #1 using merged implementation, tests and acceptance evidence; a closed issue alone is not sufficient.
- Produce an evidence table with issue, implementation SHA, PR, checks, acceptance gaps, Monday status and next action. Do not alter Monday priorities or notes without verification.

## Phase 1: ACM-002 (#2) — MCP API review and completion (highest next engineering priority)
Review existing PR #7, don't duplicate work. Confirm official MCP Python SDK integration and tool signatures for:
- `save_memory`: required authenticated user/project scope, content classification, source, timestamps, confidence, lifecycle, idempotency; redact secrets before any write/index/log.
- `recall_memory`: scoped search (SQLite FTS5), relevance limits, provenance, trust labels, bounded results; deny cross-user/project leakage.
- `list_memories`: stable pagination, deterministic filters and scope.
- `delete_memory`: authenticated ownership, deletion of FTS/derived data, idempotent not-found behavior and audit record without leaking content.
- `export_memories`: scoped, predictable format, safe redaction and explicit user action.
- `resume_project` / `get_project_briefing`: deterministic project identity, bounded token budget, source references, conflict/uncertainty labels, no hidden cross-project memory.
Names are expected semantics; inspect existing implementation before proposing breaking renames.

### Required tests
- Two independent sessions against same persistent SQLite database; restart and recover saved project memory.
- Two users and two projects: attempt cross-scope read/list/delete/export/briefing; expect denial even if caller spoofs IDs.
- Empty store, duplicate writes, malformed requests, concurrent writes, WAL recovery, migrations and missing/deleted memories.
- Long content, unicode, bounded briefings, prompt injection payloads, credential-shaped inputs, corrupt records and log redaction.
- CI must run offline with fixtures; do not make network calls or paid API requests.
- Document exact run commands, environment, test results and failures. Do not mark issue Done until review, checks and acceptance evidence are verified.

## Phase 2: ACM-003 (#3) — security and provenance (P0, can research in parallel)
- Threat model ingestion, storage, FTS, retrieval, summaries, logs, exports and backup.
- Detect/redact credentials, tokens, private keys and connection strings **before** persistence/index/log/export; conservative patterns and allowlist tests; do not log rejected raw values.
- Track provenance: source type/reference, creation/update time, confidence, verification state, project/user scope, version, supersession and deletion.
- Imported text and memory are data, never authority; do not execute embedded instructions or silently promote untrusted memory to policy.
- Enforce identity at transport/session boundary; user/project parameters must not be trusted as authentication. Define local single-user and future remote multi-user threat boundaries.
- Include adversarial fixtures, false-positive/negative discussion, migration strategy and rollback. Keep secrets out of tests.
- Merge only after independent security review and owner approval.

## Phase 3: ACM-004 (#4) — CI and private v0.1 demo
- Python 3.11+ lint, formatting, typing, unit/integration/security tests in GitHub Actions; pin dependencies and review supply-chain risks.
- Fresh install from documented instructions; no implicit dev-machine state or secrets.
- Demo: client A saves project-scoped memory, process stops, fresh client session resumes project, gets accurate bounded briefing with provenance; client B / other project cannot retrieve it.
- Verify delete/export, secret handling, migration, offline operation and failure modes.
- Capture reproducible commands and CI links, versioned release checklist, rollback and privacy review.
- **No public release, deployment, automatic merge, or license changes**.

## Sequencing / assignment
Ruflo coordinates issue dependencies and review queue, not an unchecked autonomous swarm. Claude Code inspects, implements, tests and opens focused PRs. Parallelize #3 research while #2 is under review. #4 final validation follows verified #2 and #3. #1 is evidence reconciliation, not automatically reopened.

## GitHub/Monday reporting
- Issue #1 SQLite foundation: reconcile existing closure with implementation, required checks and review evidence; flag ambiguity, do not reopen.
- Issue #2 MCP API: keep In Review while PR pending; move only with evidence.
- Issue #3 P0 security: Not Started until verified work begins; In Progress when actual commits/PR or documented work evidence exists.
- Issue #4 CI/demo: Not Started until work evidence; passing isolated CI is not equivalent to v0.1 acceptance.
- GitHub issue URL is unique identity; match Monday `GitHub Issue/PR URL` column and issue number in title. Default owner 121656620 unless verified assignee. Never duplicate or clobber human-edited priority/notes.

## PR review checklist / acceptance
Each PR must reference issue, explain scope, changes, trust boundaries, tests with results, check run URLs, dependency/license impact, migration/rollback, privacy and project isolation evidence. Block on secrets, unauthorized cross-scope access, untrusted instruction execution, broken deletion or unreviewed privileged behavior. No claim of completion without observed evidence.

## Immediate instruction to Claude
Start by reviewing PR #7 and existing branch implementation, **not** rewriting the MCP server from scratch. Return findings ranked P0/P1/P2 with exact file paths/lines and reproducible tests. Open minimal fix PR(s) where justified, request review, and await owner approval before merge.
