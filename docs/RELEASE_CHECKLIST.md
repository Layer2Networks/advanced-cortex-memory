# ACM v0.1 Release Checklist (private alpha)

A release here means tagging a `v0.1.0aN` pre-release in this **private** repository for owner use. Shipped: `v0.1.0a1`. Next: `v0.1.0a2`, the version on `master`. Public release, a license, packaging to PyPI and deployment are out of scope and need separate owner approval.

## Gates
Mark each gate with evidence (a CI run URL or a test name), not intent.

| # | Gate | Evidence |
|---|---|---|
| 1 | Typed Python 3.11+, official MCP SDK, SQLite WAL + FTS5, migrations | `mypy --strict` in CI; schema v2 and v3 migration tests (`test_v1_database_migrates_with_backup`, `test_v2_database_migrates_and_backfills_chain`) |
| 2 | Deterministic project identity and namespace isolation | `test_identity_normalization`; server-bound user (`test_user_namespace_bound_by_server`); demo step 3 |
| 3 | MCP save, recall, list, delete, briefing, export | `tests/test_mcp_server.py`, `tests/test_export_briefing.py`; demo steps 1–2 |
| 4 | Provenance, lifecycle, corrections, safe supersession | `test_supersede_preserves_history`, `test_untrusted_input_cannot_become_policy` |
| 5 | Secrets redacted before persistence, indexing, logging and export | `tests/test_security.py`; demo "no secret bytes on disk" |
| 6 | Deleted data not recoverable from the DB file | `test_deleted_content_not_recoverable_from_file`; demo "deleted note not recoverable" |
| 7 | Offline automated tests, lint, types and CI green on `master` | `test`, `test-latest` and `fresh-install` jobs |
| 8 | Verified fresh install and two-session resume demo | `fresh-install` job (non-editable install, demo run outside the source tree); plugin smoke test and live Claude Code install ([TESTING.md](TESTING.md) levels 4 and 5, with a report in public-safe test evidence) |
| 9 | Dependencies pinned and hash-verified; actions pinned to SHAs | `requirements/ci-py311-linux.lock`; workflow |
| 10 | No production use, public release, model training or credential execution | owner confirmation |

## Privacy review (owner)
- [ ] The repository is private and its history contains no real secrets. Run a secret scan over the full history before any visibility change.
- [ ] Every credential-shaped test value is synthetic and assembled at runtime.
- [ ] Known limits accepted: no encryption at rest inside ACM (OS disk encryption required), an audit chain that is tamper-evident only against an external head, pattern-only redaction, `ACM_USER_ID` as configuration rather than authentication, and a plugin pinned to a git tag that is not signature-checked or protected. These are tracked in #13, #22 and the threat model.
- [ ] An independent security review is scheduled (#13). It is not a v0.1 gate unless the owner makes it one.

## Release steps
1. Confirm CI is green on the `master` commit being released, and record the run URL.
2. Confirm `version` in `pyproject.toml` matches the tag without its `v` prefix (e.g. `0.1.0a2` for `v0.1.0a2`). `v0.1.0a1` shipped with metadata `0.1.0a0` because this step was missing.
3. `git tag -a v<version> <sha> -m "ACM v<version> private alpha"`, then `git push origin v<version>`. Requires owner approval. Tag before step 4 reaches `master`.
4. Point the plugin launch ref at the tag (and bump versions), in a reviewed PR ([PLUGIN.md](PLUGIN.md#distributing-a-release)); CI's `tests/test_plugin_manifests.py` checks they agree. After merge, run the plugin smoke test against the git ref.
5. Record the tag, commit, CI run and known limits in a GitHub release marked **pre-release**, with no published assets.

## Rollback
- **Code:** check out the previous tag or commit, then `pip install .` from it.
- **Data, schema rollback:** stop every ACM process, then replace `~/.acm/memory.db` with the backup the migration created: `memory.db.bak-v2` (taken before v3) or `memory.db.bak-v1` (taken before v2). Memories written after the upgrade are lost. Remove the `-wal` and `-shm` sidecars before restarting.
- **Client config:** `claude plugin uninstall acm@layer2networks` (or `codex plugin remove acm@layer2networks`), or remove a manual `acm-memory` entry from the MCP client configuration.
- After a successful upgrade, delete the `memory.db.bak-v*` files: they can still hold content deleted before the upgrade.
