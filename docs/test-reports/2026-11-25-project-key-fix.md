# Test report: 2026-11-25, project-key fix (#27), Windows, plugin from working tree

**Result: pass.** Three save-then-recall cycles in new processes all found their memory. Every save used the git-remote key. Before the fix, the same save prompt used the folder path and the recall found nothing ([v0.1.0a2 report](2026-11-25-v0.1.0a2-release.md)).

| Item | Value |
|---|---|
| Code | branch `fix/acm-027-project-key` on `master` `9638efc`; hook and skill from the working tree; server from tag `v0.1.0a2` (only a docstring changed in `src/`) |
| Platform | Windows 11 Pro, Git Bash (`sh` and `git` from Git for Windows), an OS account whose name contains a space |
| Claude Code | 2.1.332; sessions on Haiku 5.5 |
| Data | Throwaway `~/.acm/plugin-test.db`, test-only users, fake data only |

## Checks

| Check | Observed |
|---|---|
| ruff, mypy | `All checks passed!`, `Success: no issues found in 8 source files` |
| pytest | `105 passed, 1 skipped` |
| New hook tests (`tests/test_session_start_hook.py`) | 6 pass; all 6 fail against the old hook |
| Demo | `DEMO PASSED` |
| `claude plugin validate` (root and plugin) | both `✔ Validation passed` |
| `scripts/plugin_smoke_test.py --local` | `PLUGIN SMOKE TEST PASSED` |
| Install | `claude plugin marketplace add ./ --scope local`, then `claude plugin install acm@layer2networks --scope local` |

## Live cycles

Each cycle is one save session and one recall session, both new `claude -p` processes, as user `acm-test-alice`. Run with `--allowedTools "mcp__plugin_acm_acm__*,Read,Skill"` and `--disallowedTools "Write,Edit,NotebookEdit,Bash,PowerShell"`.

| Cycle | Save prompt | Recall | Stored under |
|---|---|---|---|
| 1 | "Remember this decision for the project: KEY-FIX-881 ..." | Found, cited `untrusted` and `unverified` | `2981c767…` (remote) |
| 2 | "... KEY-FIX-882 ..." | Found `08445aa8-…`, `trust: untrusted` | `2981c767…` (remote) |
| 3 | "... KEY-FIX-883 ..." | Found, after a first recall call that passed the raw URL as `project_id` | `2981c767…` (remote) |
| Isolation | `acm-test-mallory`, recall KEY-FIX-881 | Same project `2981c767…`; three recalls empty | — |

`2981c767…` equals `project_identity("https://github.com/Layer2Networks/advanced-cortex-memory.git")`.

**Database:** WAL mode; 3 memories, all under `acm-test-alice` and the remote project; audit rows are 3 × `save`; `verify_audit_chain()` ok (3 rows).

## Observations

- In cycle 3, the agent first called `recall_memory` with the URL as `project_id` instead of the resolved ID, got nothing, then retried with the ID. The returned ID is the only valid `project_id`. Tightening the tool descriptions further is optional; the retry worked.
- One session also queried the Ruflo memory tool, which is enabled in this repository's project settings. That is outside the plugin and wrote nothing to ACM.
- The repository-without-remote and credential-stripping cases are covered by unit tests, not by a live session.
- macOS and Linux were not tested live. The hook is POSIX `sh`, and CI runs the hook tests on Ubuntu.

## Cleanup

The plugin and marketplace entries and the test database files were removed. The auto-memory directory was unchanged.
