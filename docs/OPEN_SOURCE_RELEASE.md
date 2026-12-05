# ACM — Open-source testing release plan

**Status: preparation only.** The repository remains private and its current README says all rights reserved. This document is not a license or a release announcement.

## Product identity

**ACM — Advanced Cortex Memory**  
*Open-source memory infrastructure for AI agents.*  
**Your memory. Your infrastructure. Your control.**

Developed by Layer2Networks, LLC. Official product site: https://www.layer2networks.com/ai-plugins/advanced-cortex-memory/

The approved brand asset is an ACM square icon with the product name prominent and a smaller plain-text attribution `by Layer2Networks`. Use the supplied final image byte-for-byte; never recreate, stylize, or modify the corporate Layer2Networks logo. The official icon is hosted at https://www.layer2networks.com/wp-content/uploads/2026/12/acm-official-by-layer2networks.png and needs to be committed as a binary asset once the repository publishing path supports verified binary uploads.

## Release posture

Goal: a **public alpha for testing and community contributions**, not a production-security-certified release.

Before toggling public visibility:
- [ ] Scan **all git history**, not just the working tree, for secrets, customer information, IP/host inventory disclosure, and inappropriate proprietary content. Remediate and rotate anything exposed.
- [ ] Perform dependency, license compatibility, source code, packaging, and build reviews.
- [ ] Obtain corporate approval for the copyright holder and chosen license. **Apache License 2.0** is the proposed default, not yet applied. Add the actual LICENSE and any required notices only after approval.
- [ ] Add `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, public issue/PR templates, and a contributor review process.
- [ ] Verify clean installation from an **anonymous clone** on Windows, macOS, and Linux, with explicit version pinning.
- [ ] Verify GitHub Actions tests, plugin manifest versions, installer steps, and release artifacts/tags; publish a documented alpha release with tested install instructions.
- [ ] Document the supported clients and avoid claiming ChatGPT Marketplace public availability until independently verified.
- [ ] Change private-only instructions, install guidance, and readme positioning together with the visibility change.
- [ ] Add an explicit user-data warning: local single-user testing only; no encryption in ACM itself, best-effort credential redaction, no independent security audit, no network/multi-user deployment.
- [ ] Enable forking and contribution workflows after licensing and security review.

## What ACM currently does

ACM runs as a local MCP stdio server. It stores user/project-scoped records in a local SQLite database (default `~/.acm/memory.db`). Its MCP tools support resolving a project, saving and recalling memories, listing and deleting memories, project briefings, and Markdown/JSON export. A project's Git remote URL and its absolute directory path yield different IDs, so keep the key consistent across sessions.

The Claude Code plugin includes a session-start reminder; **conversation recording is not automatic**. The agent uses the skill or the user asks explicitly to store important decisions, corrections, constraints, or tasks. Codex integration uses plugin skills without that session hook. ACM remembers saved facts, not the full conversation by default. `ACM_USER_ID` is namespace configuration rather than authentication.

## Testing install and use

Current private-alpha directions (these require private repository access today) are in [INSTALL.md](INSTALL.md). They must be retested after public visibility.

Requirements: `uv`/`uvx` in `PATH`; Claude Code or a compatible Codex plugin client; git access to the repository. Python 3.11+ is provisioned by uv.

Claude Code:
```text
/plugin marketplace add Layer2Networks/advanced-cortex-memory
/plugin install acm@layer2networks
```
Restart and verify with `claude plugin list` and `claude mcp list`.

Codex CLI, subject to client version and current plugin support:
```text
codex plugin marketplace add Layer2Networks/advanced-cortex-memory
codex plugin add acm@layer2networks
```
Restart the client.

Test with disposable data only:
1. Open an existing Git repository.
2. Ask the agent: `Save this decision in ACM: use SQLite WAL for this demo.`
3. Close and reopen a fresh agent session in the same project.
4. Ask: `Load the project briefing and recall our database decision.`
5. Verify the retrieved value and project scope; export or delete the test memory.

Expect limitations and direct feedback. Report installation issues, missing memories, client compatibility, OS, versions, reproducible steps, and scrubbed logs on GitHub Issues.

## Contributing

The intended workflow after public release is: fork, create a focused branch, run tests, open a pull request, pass CI, and receive maintainer review. A formal license, contribution guide, security disclosure procedure, and test matrix are prerequisites to inviting redistribution/forks publicly.

Community contributions and feedback are welcome **once the repository is safely released**. Proposed areas: installation, documentation, compatibility, security, memory retrieval quality, performance and testing.

## Release gates and project tracker

See [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md), [PLUGIN.md](PLUGIN.md), [TESTING.md](TESTING.md), and [THREAT_MODEL.md](THREAT_MODEL.md). Track public readiness separately from private `v0.1.0a1` prerelease. The existing GitHub release has no downloadable binary assets.
