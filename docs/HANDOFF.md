# Handoff — 2026-12-02

Read this first, then `CLAUDE.md`, `docs/RELEASE_CHECKLIST.md` and `docs/PLUGIN.md`.

## Current state (verified 2026-12-02)
- `master` is `0.1.0a2`; tags `v0.1.0a1` and `v0.1.0a2` exist. The plugin pins `v0.1.0a2`.
- Plugin install verified on a clean Linux workspace (`/plugin marketplace add Layer2Networks/advanced-cortex-memory`,
  `/plugin install acm@layer2networks`): enabled, server starts over stdio, MCP handshake OK, 7 tools listed
  (`resolve_project`, `save_memory`, `recall_memory`, `list_memories`, `delete_memory`, `get_project_briefing`,
  `export_memories`).
- Local checks on `master`: ruff clean, mypy clean, 100 tests pass, `scripts/demo_two_sessions.py` passes.

## Open work
1. **PR #34** — server reported the MCP SDK version (`1.30.0`) as `serverInfo.version`; now reports the ACM
   package version. Also fixes the README tag status. CI green, Codex review: no findings.
   **Waiting on owner merge.**
2. **Release `v0.1.0a3`** (after #34 merges), per `docs/RELEASE_CHECKLIST.md`:
   1. PR bumping `version` in `pyproject.toml` to `0.1.0a3`; merge.
   2. Owner-approved: `git tag -a v0.1.0a3 <sha> -m "ACM v0.1.0a3 private alpha"` and push the tag.
   3. Reviewed PR pointing the plugin at `v0.1.0a3` and bumping versions in `plugins/acm/.mcp.json`,
      `plugins/acm/mcp.json`, `plugins/acm/plugin.json` and `plugins/acm/.claude-plugin/plugin.json`
      (`tests/test_plugin_manifests.py` checks they agree). Update version mentions in README/docs.
   4. After merge: `python scripts/plugin_smoke_test.py` against the git ref; GitHub pre-release, no assets.
3. Issue #13 and the follow-ups it tracks remain open.

## Owner's machine
The verified install above was in a cloud workspace, not the owner's computer. On the owner's machine run the two
`/plugin` commands, restart Claude Code, and confirm `acm` is connected in `/mcp`. Requires `uv` and git access
to this private repo.

## Rules reminder
Feature branches only; no direct pushes to `master`, merges, tags or releases without owner approval
(see `CLAUDE.md`). Every PR lists commands run with results, CI links, risk and rollback.

## Related: AI Chat design assets
UI screens, the chat icon set and the launcher icon for the Layer2 AI Chat app are in
`Layer2Networks/Ai-chat` PR #20 (start with `docs/HANDOFF.md` there).
