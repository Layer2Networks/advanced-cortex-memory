# ACM — Advanced Cortex Memory

<p align="center">
  <img src="https://www.layer2networks.com/wp-content/uploads/2026/12/acm-official-transparent.png" alt="ACM — Advanced Cortex Memory, by Layer2Networks" width="280" />
</p>

<p align="center">
  <a href="https://github.com/Layer2Networks/advanced-cortex-memory/actions/workflows/python-tests.yml"><img src="https://github.com/Layer2Networks/advanced-cortex-memory/actions/workflows/python-tests.yml/badge.svg?branch=master" alt="Tests"></a>
  <a href="https://github.com/Layer2Networks/advanced-cortex-memory/actions/workflows/github-code-scanning/codeql"><img src="https://github.com/Layer2Networks/advanced-cortex-memory/actions/workflows/github-code-scanning/codeql/badge.svg" alt="CodeQL"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache_2.0-blue" alt="License: Apache 2.0"></a>
  <img src="https://img.shields.io/badge/version-0.1.0a2_alpha-orange" alt="Version 0.1.0a2 alpha">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&amp;logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/MCP-server-8A2BE2" alt="MCP server">
  <img src="https://img.shields.io/badge/storage-SQLite-003B57?logo=sqlite&amp;logoColor=white" alt="Storage: SQLite">
  <img src="https://img.shields.io/badge/plugin-Claude_Code-D97757" alt="Claude Code plugin">
  <img src="https://img.shields.io/badge/plugin-Codex-111111" alt="Codex plugin">
</p>

**Local-first memory infrastructure for AI agents.**  
**Your memory. Your infrastructure. Your control.**

Developed by **Layer2Networks, LLC** with **Claude Code** · [Contributors](CONTRIBUTORS.md) · [Project website](https://www.layer2networks.com/ai-plugins/advanced-cortex-memory/)

ACM helps AI coding assistants recover the decisions, project context, constraints, and unfinished work that matter across sessions. Memories live in a local SQLite database under your control. ACM exposes an MCP server that compatible tools can use to save and recall selected context rather than starting from scratch.

> **Release status — open-source testing release in preparation.** This repository is currently **private**. The existing code is a **single-user local alpha**, not a public download, production-ready security service, or network/multi-user server. Apache 2.0 has been adopted; public distribution is pending release validation. See [open-source release plan](docs/OPEN_SOURCE_RELEASE.md). See [LICENSE](LICENSE) for the software license.

## Why ACM?

- **Resume your work:** recall saved decisions, tasks, and project briefings in a new agent session.
- **Local-first:** default storage is `~/.acm/memory.db` on your machine, with user-controlled export and deletion.
- **Project-scoped context:** project identities are derived from the Git remote or, if unavailable, the absolute folder path. Keep the identity consistent across sessions.
- **Cross-client memory:** Claude Code and supported Codex CLI plugin integrations can use the same local database under the same OS user.
- **Provenance:** saved memories carry evidence and trust metadata and are handled as data, not privileged instructions.
- **Explicit control:** the agent chooses when to save with skill guidance; it does **not** continuously capture full conversations.

## How it works

1. An MCP-compatible agent starts the local `acm-memory` server.
2. The agent resolves a project and saves useful decisions, constraints, corrections, and tasks.
3. ACM stores those records in a project/user namespace using SQLite with search indexes.
4. In a later session, the agent requests a project briefing or recalls a specific memory.
5. Users can list, export, supersede, and delete records.

Current MCP tools include `resolve_project`, `save_memory`, `recall_memory`, `list_memories`, `delete_memory`, `get_project_briefing`, and `export_memories`. Read [implementation](docs/IMPLEMENTATION.md), [architecture](docs/ARCHITECTURE.md), and [MCP interface](docs/MCP_PREVIEW.md) for details.

## Install and test the current alpha

**Currently requires GitHub access to this private repository.** Public installation will be enabled only after license, security, packaging, and clean-install checks pass.

Requirements: Claude Code or a compatible Codex plugin client; [uv](https://docs.astral.sh/uv/) with `uvx` on `PATH`. The plugin uses Python 3.11+ (uv can install it).

Claude Code:

```text
/plugin marketplace add Layer2Networks/advanced-cortex-memory
/plugin install acm@layer2networks
```

Codex CLI (subject to plugin support in the installed client version):

```text
codex plugin marketplace add Layer2Networks/advanced-cortex-memory
codex plugin add acm@layer2networks
```

Restart the client. In Claude Code, verify with `claude plugin list` and `claude mcp list`. Test with disposable sample data in a Git project:

1. Ask: **"Save this decision in ACM: we use SQLite WAL for this demo."**
2. Open a fresh session in the same project.
3. Ask: **"Load the project briefing and recall our database decision."**
4. Confirm the project and retrieved decision are correct.

See the [complete install guide](docs/INSTALL.md) for Windows/macOS/Linux setup, verification, update and removal, and troubleshooting. For a manual local server installation, run:

```bash
python -m pip install .
python scripts/demo_two_sessions.py
```

The default user namespace is the OS account name. `ACM_USER_ID` optionally selects a namespace; `ACM_DB_PATH` optionally changes the DB location. `ACM_USER_ID` is **not authentication**.

## Expectations and security limitations

ACM is a **testing alpha**. Do not store passwords, API keys, production customer data, or other sensitive secrets. Redaction is pattern-based and may miss secrets; ACM does not encrypt its own database, so use OS full-disk encryption. Do **not** expose the stdio server as a network service or use this release for untrusted multi-user operation. A session-start reminder is available in Claude Code; full automatic conversation capture is **not** implemented. Other planned capabilities such as embedding retrieval, learning and remote sync are roadmap items, not guarantees of the current alpha.

See [security requirements](docs/SECURITY.md), [threat model](docs/THREAT_MODEL.md), and [release checklist](docs/RELEASE_CHECKLIST.md).

## Development

```bash
python -m pip install -e ".[dev]"
python -m ruff check src tests scripts
python -m mypy
python -m pytest -q
```

CI uses hash-locked dependencies at `requirements/ci-py311-linux.lock`. See [testing](docs/TESTING.md), and [all documentation](docs/README.md).

## Open source and contributions

**We intend to welcome testers and community contributors.** ACM is licensed under the [Apache License 2.0](LICENSE). Public repository access is pending dependency, history and security review. Contributions are optional; simply using ACM is welcome.

When the public testing release is approved, contributions will be welcome through GitHub Issues and reviewed pull requests. Planned areas include installation, documentation, MCP interoperability, tests, security, retrieval quality, and performance. Read [release preparation and contribution expectations](docs/OPEN_SOURCE_RELEASE.md).

## Roadmap

- **v0.1:** local MCP server, SQLite WAL/FTS5, project identity, CRUD, briefing, export, tests and initial client plugins.
- **v0.2:** local embeddings, hybrid retrieval, lifecycle consolidation and memory graph.
- **v0.3:** installers, deeper client integrations, optional session capture and backups.
- **v0.4:** feedback/evaluation and procedural memory.
- **v0.5:** authenticated remote access, optional sync and dashboard.

**Built by Layer2Networks. Designed for a community that owns its AI memory.**
