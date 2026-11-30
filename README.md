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
- v0.3: CLI installers, client-specific integrations, session capture, backups. (The Claude Code and Codex plugin landed early, in v0.1: #18.)
- v0.4: learning feedback/evaluation, procedural memory, archive tiers.
- v0.5: authenticated remote access, multi-device sync and optional dashboard.

See [installation](docs/INSTALL.md), [implementation](docs/IMPLEMENTATION.md), [testing](docs/TESTING.md), [architecture](docs/ARCHITECTURE.md), [agent instructions](AGENTS.md), [security](docs/SECURITY.md), [threat model](docs/THREAT_MODEL.md), [MCP server](docs/MCP_PREVIEW.md) and [plugin packaging](docs/PLUGIN.md). The full list is in [docs/README.md](docs/README.md).

## Status
v0.1 private alpha: a local stdio MCP server, packaged as a Claude Code and Codex plugin, for a **single trusted user**. `v0.1.0a1` has a GitHub prerelease. `v0.1.0a2` is tagged and has no GitHub release entry. Not publicly released, and not for network or multi-user use. See [release checklist](docs/RELEASE_CHECKLIST.md).

## Install as a plugin (recommended)
Requires [uv](https://docs.astral.sh/uv/) (`uvx` on PATH) and git access to this private repository. The plugin launches the ACM MCP server and, in Claude Code, loads the project briefing at session start. **Step-by-step guide, verification and troubleshooting: [docs/INSTALL.md](docs/INSTALL.md).**

```text
# Claude Code
/plugin marketplace add Layer2Networks/advanced-cortex-memory
/plugin install acm@layer2networks

# Codex CLI (then restart Codex)
codex plugin marketplace add Layer2Networks/advanced-cortex-memory
codex plugin add acm@layer2networks
```

## Quick start (Python 3.11+, offline after install)
```bash
python -m pip install .
python scripts/demo_two_sessions.py   # two-session restart demo; exit code 0 = all checks passed
```
To use it from an MCP client, configure the client to launch `acm-memory` over stdio, using an absolute path. Both environment variables are optional: `ACM_USER_ID` names the user namespace and defaults to the OS account name; `ACM_DB_PATH` defaults to `~/.acm/memory.db`. See [MCP server](docs/MCP_PREVIEW.md).

## Development
```bash
python -m pip install -e ".[dev]"
python -m ruff check src tests scripts && python -m mypy && python -m pytest -q
```
CI installs from the hash-locked `requirements/ci-py311-linux.lock`. To regenerate it after a dependency change, run this on Linux with Python 3.11: `pip-compile --generate-hashes --allow-unsafe --extra dev --strip-extras --no-emit-index-url -o requirements/ci-py311-linux.lock pyproject.toml`

## Licensing
Copyright © 2026 Layer2Networks, LLC for the original ACM work. The repository is in private alpha. See the [public release review](docs/PUBLIC_RELEASE_READINESS.md) for the proposed source-available and commercial licensing model, and [contributing](CONTRIBUTING.md) for the review process. No public license is in effect.
