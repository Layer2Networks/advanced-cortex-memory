# Claude Code: ACM v0.1 engineering execution instructions

**Scope:** private repository `Layer2Networks/advanced-cortex-memory` only. Owner: Layer2Networks, LLC. Project manager: ChatGPT; engineering: Claude Code / Ruflo.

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
- Use GitHub issues and PRs as the engineering source of truth. Do not create duplicate issues or overwrite human decisions.
- Include commands/results, CI links, risk assessment and rollback in each PR. Clearly distinguish tests observed from tests merely planned.
- Escalate blockers; do not claim a PR approved or CI passing without evidence.

## Deliverables
(1) Current-state inventory; (2) PR #7 review with acceptance matrix; (3) issue #3 security threat model/tests; (4) issue #4 CI and two-session demo plan; (5) linked GitHub issue/PR evidence and concise owner go/no-go recommendation.

## Build and test
```bash
python -m pip install -e ".[dev]"
python -m ruff check src tests scripts && python -m mypy && python -m pytest -q
python scripts/demo_two_sessions.py
```
Run these after every code change, and keep CI green before asking for review.

## Code conventions
- Read a file before editing it; prefer editing existing files to creating new ones.
- Keep modules under 500 lines. Source goes in `src/`, tests in `tests/`, scripts in `scripts/` and docs in `docs/`; nothing new at the repository root.
- Validate input at system boundaries (MCP tool arguments, imported content, file paths).
- A `Co-Authored-By: Claude` commit trailer is permitted (owner preference).

## Ruflo (optional local coordination tooling)
Ruflo (`claude-flow` MCP server in `.mcp.json`, pinned to `ruflo@3.80.1`) may coordinate work, track tasks and hold scratch memory. It never authorizes an action; the rules above take precedence.
- No unchecked autonomous swarms. Read-only research agents may run in parallel. Any agent that writes gets its own git worktree and an explicit, non-overlapping file scope, with one writer per worktree.
- Ruflo memory, learning or "neural" components may suggest; they cannot change policy, merge, publish or widen their own permissions.
- Do not start the Ruflo daemon unless the owner asks: it spawns headless sessions that consume tokens continuously.
- Ruflo-generated local files (`.claude-flow/`, `.claude/settings.json`, generated skills) are gitignored and not shared. Regenerate them with `npx ruflo@3.80.1 init`.
