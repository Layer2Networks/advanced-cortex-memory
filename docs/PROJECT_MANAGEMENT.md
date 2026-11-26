# ACM Program Management

Project: Advanced Cortex Memory (ACM) — Layer2Networks LLC
Visibility: Private until explicit approval for public release.
GitHub repository: https://github.com/Layer2Networks/advanced-cortex-memory

## Accountability
- Project owner and final approvals: Ezequiel Pitty.
- Overall PM: ChatGPT — scope, priorities, dependencies, intake, weekly reviews and release recommendations.
- Engineering: Claude Code / Ruflo / Copilot — implementation, tests, documentation and PRs.
- GitHub: the only tracker. It is the authoritative source for issues, branches, PRs, reviews, CI and technical evidence, and for planning, milestones, ownership, blockers and progress reporting.

## One-task identity
One GitHub issue per engineering task. PRs reference the issue using GitHub closing keywords. Never create duplicates when an issue already exists. Reconcile existing issues and commits before creating work. Do not treat a merged PR as a verified deployment.

## Workflow
Backlog -> Ready -> In Progress -> In Review -> Code Complete -> Verified -> Done.
Close an issue only after acceptance criteria and relevant tests pass; mark deployment verification separately where applicable.
P0: security/privacy or critical correctness; P1: MVP blockers; P2: improvements; P3: optional.
Every issue includes scope, acceptance criteria, tests, risks, dependencies and evidence links.

## v0.1 release gates
- Typed Python 3.11+ with official MCP SDK; SQLite WAL + FTS5 and migrations.
- Project namespace isolation and deterministic identity.
- MCP save, recall, list, delete, briefing and export.
- Provenance, lifecycle, corrections and safe supersession.
- Secrets redacted before persistence, indexing, logging and export.
- Offline automated tests, CI and a verified fresh-install/resume demo.
- No production, public release, model training or credential execution without explicit approval.

## Reviews and notifications
Weekly review, Mondays 08:00 America/Chicago: check open GitHub issues, PRs and CI against the release gates and priorities, identify stale/blocked work, publish concise status and next actions. A project-specific 15-minute poller may be implemented later using isolated queues/locks and idempotent reconciliation; it is NOT enabled by this document. No autonomous merges or deployments. Completion alerts only after verified evidence, and never claim alerts are configured until tested.

## Private-first rule
Keep repository private. Do not publish or add an open-source license until owner approval and a secret/history/license review.
