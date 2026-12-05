# ACM plugin for Claude Code and Codex

> **Users:** follow the step-by-step [installation guide](INSTALL.md). This page is the maintainer reference for the packaging.

`plugins/acm` packages the ACM MCP server so a user installs it once instead of editing client config by hand. One folder serves both clients:

| File | Read by | Purpose |
|---|---|---|
| `.claude-plugin/plugin.json` | Claude Code | Plugin manifest |
| `.mcp.json` | Claude Code | Launches `acm-memory` over stdio; forwards `ACM_USER_ID` / `ACM_DB_PATH` if set |
| `hooks/hooks.json`, `hooks/session-start.sh` | Claude Code | SessionStart: prints the project key (git remote, or the folder path when there is no remote) and a reminder to load the briefing. Needs `sh` and `git`, which Claude Code on Windows gets from Git for Windows (#27) |
| `plugin.json` | Codex (portable Agent Plugins format) | Plugin manifest |
| `mcp.json` | Codex (portable, declares `type: stdio`) | Launches `acm-memory` |
| `skills/acm-memory/SKILL.md` | both | When and how to restore and save memory |

Marketplaces: `.claude-plugin/marketplace.json` (Claude Code) and `.agents/plugins/marketplace.json` (Codex), both named `layer2networks`.

## Requirements
- `uv` installed (`uvx` on PATH). The plugin runs `uvx --from git+https://github.com/Layer2Networks/advanced-cortex-memory.git@<ref> acm-memory`, which installs ACM into a cached, isolated environment on first launch (first start can take ~30 s).
- Git access to this private repository from the machine (credential helper or SSH config that git over HTTPS can use).
- Python 3.11+ available to uv (uv can fetch one if missing).

## Install
```text
# Claude Code
/plugin marketplace add Layer2Networks/advanced-cortex-memory
/plugin install acm@layer2networks

# Codex
codex plugin marketplace add Layer2Networks/advanced-cortex-memory
codex plugin add acm@layer2networks
```
Uninstall: `/plugin uninstall acm@layer2networks` or `codex plugin remove acm@layer2networks`. Memories stay in `~/.acm/memory.db` until you delete that file.

## Sharing memory between Claude Code and Codex
Both default to `~/.acm/memory.db` and to the OS account name as the user namespace, so the same person on the same machine shares memory across both clients with no configuration. If you set `ACM_USER_ID`, Claude Code forwards it from your environment; Codex plugin servers do not, so leave it unset or use the OS default in both.

An OS account name that is not a valid ACM ID (for example `Jane Doe` on Windows) is mapped to a stable ID (`Jane_Doe-<8 hex>`) since #21. Both clients compute the same mapping, so they still share memory with no configuration. Before #21 such users could not start the server without `ACM_USER_ID` ([2026-11-25 test report](test-reports/2026-11-25-windows-plugin.md)).

## Version pinning
Both launch manifests are pinned to the release tag (`@v0.1.0a2`), so every install of a plugin version runs the same server code (#22). `tests/test_plugin_manifests.py` fails CI if a manifest goes back to `@master`, or if the ref or either plugin `version` does not match `pyproject.toml`.

**Order when releasing:** the tag must exist before the manifests point at it. Otherwise new installs fail until the tag is pushed. Tag the reviewed commit first, then merge the pin, or do both back to back.

## Distributing a release
The marketplace is this repository, so distribution is a reviewed change on `master` plus a tag. Owner approval is needed for the tag ([RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md)).

1. Bump `version` in `pyproject.toml`, and in step with it the plugin `version` in `plugins/acm/.claude-plugin/plugin.json` and `plugins/acm/plugin.json` (`0.1.0a2` maps to `0.1.0-alpha.2`).
2. Point the launch ref in `plugins/acm/.mcp.json` and `plugins/acm/mcp.json` at the new tag. `tests/test_plugin_manifests.py` checks all four values agree. Tag before this change reaches `master` (see the order above).
3. Run every level of [TESTING.md](TESTING.md), including the live Claude Code install, and add a report under `docs/test-reports/`.
4. Merge the PR, tag the commit, and note in the release how users update: `claude plugin marketplace update layer2networks`, then `claude plugin update acm@layer2networks`.

Users need read access to this private repository: add them to the repository or organisation. A public or third-party marketplace listing needs a license decision and owner approval first.

## Testing
See [TESTING.md](TESTING.md) for all levels. Packaging checks:
```bash
claude plugin validate .                          # marketplace + plugin manifests
claude plugin validate plugins/acm
python scripts/plugin_smoke_test.py --local       # launches the server exactly as the manifests specify, from this checkout
python scripts/plugin_smoke_test.py               # same, from the git ref users will install
```
The smoke test runs four MCP stdio sessions against a temporary database for each manifest: save a decision, recover it in a new process through `get_project_briefing` and `recall_memory`, and confirm another user cannot see it.

## Limits
- Session capture is not automatic: the SessionStart hook and skill instruct the agent to brief and save, but the agent decides. Codex has no plugin hook here; it relies on the skill.
- Same trust model as the server: single trusted local user; see [MCP_PREVIEW.md](MCP_PREVIEW.md).
