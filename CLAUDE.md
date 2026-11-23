# Claude Code: ACM v0.1 engineering execution instructions

**Scope:** private repository `Layer2Networks/advanced-cortex-memory` only. Owner: Layer2Networks, LLC. Project manager: ChatGPT; engineering: Claude Code / Ruflo. Monday board: https://epittys-team.monday.com/boards/18441101509.

## Read first
1. `README.md`, `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/SECURITY.md`.
2. `docs/ACM_V01_EXECUTION_PLAN.md` (detailed work packages and acceptance tests).
3. `docs/PROJECT_MANAGEMENT.md` on `chore/acm-pm-setup` if not on master. Review existing PR #5; **do not merge it automatically**.
4. GitHub issues #1–#4, all open PRs including #7, review records, check runs and latest commits. Establish verified state rather than relying on previous status messages.

## First task
Audit PR #7 against issue #2 and security requirements. Check CI, actual tests, API semantics, project/user authorization, restart persistence, token limits, delete/export behavior, and dependency integrity. Publish an evidence-based review with exact failures and a minimal remediation PR if necessary. No merge until owner-approved review and acceptance gates pass.

## Parallel task
Begin issue #3 security research and a separate reviewed feature branch for secret redaction, provenance and untrusted-memory handling. Never treat user-supplied project/user identifiers as sufficient authorization.

## Rules
- Work on feature branches; do not push to master, merge, deploy, publish, change security policies or alter repo visibility.
- Never commit or print credentials, customer data, private memory content or database files.
- Offline-first Python 3.11+, official MCP SDK, SQLite WAL/FTS5, typed APIs and deterministic tests.
- Keep GitHub issue URLs canonical; one Monday item per issue. Do not create duplicate tasks or overwrite human notes/priorities.
- Include commands/results, CI links, risk assessment and rollback in each PR. Clearly distinguish tests observed from tests merely planned.
- Escalate blockers; do not claim a PR approved or CI passing without evidence.

## Deliverables
(1) Current-state inventory; (2) PR #7 review with acceptance matrix; (3) issue #3 security threat model/tests; (4) issue #4 CI and two-session demo plan; (5) linked GitHub issue/PR evidence and concise owner go/no-go recommendation.
