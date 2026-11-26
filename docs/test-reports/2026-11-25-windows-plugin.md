# Test report: 2026-11-25, Windows, plugin install

**Result:** every level passed. One defect was found: a default plugin install fails to start for Windows users whose account name contains a space (#20). It was fixed in #21 and confirmed by a full retest on `787950d` ([retest](#retest-after-the-fix-787950d)).

| Item | Value |
|---|---|
| Commit | `master` at `33b7f0a` (merge of #18), package `0.1.0a2`, plugin `0.1.0-alpha.2` |
| Platform | Windows 11 Pro, Git Bash and PowerShell 7 |
| Python | 3.14.8 (CI targets 3.11 and 3.12; this run is not CI evidence) |
| Claude Code | 2.1.332 |
| uv | 0.13.10, installed into the test venv |
| Data | Throwaway databases under `~/.acm/` with test-only user IDs; one fake key; no real credentials or customer data |
| CI | Not checked in this run |

## Results

| Level | Command | Observed |
|---|---|---|
| 1. Static | `ruff check src tests scripts`; `mypy` | `All checks passed!`; `Success: no issues found in 8 source files` |
| 2. Unit | `pytest -q -rs` | `86 passed, 1 skipped` (`test_security.py:218`, POSIX permissions) |
| 3. Demo | `scripts/demo_two_sessions.py` | 23 PASS, 0 FAIL, `DEMO PASSED` |
| 4a. Manifests | `claude plugin validate .`; `claude plugin validate plugins/acm` | `✔ Validation passed` (both) |
| 4b. Smoke, local | `scripts/plugin_smoke_test.py --local` | 8/8 PASS (`.mcp.json` and `mcp.json`), `PLUGIN SMOKE TEST PASSED` |
| 4c. Smoke, git ref | `scripts/plugin_smoke_test.py` | uv built from git at `33b7f0a`; 8/8 PASS |
| 5a. Marketplace install | `claude plugin marketplace add Layer2Networks/advanced-cortex-memory --scope local`; `claude plugin install acm@layer2networks --scope local` | Cloned and validated; `acm@layer2networks 0.1.0-alpha.2, local, ✔ enabled` |
| 5b. Connect, defaults | `claude mcp list`, `ACM_USER_ID` unset | **`✘ Failed to connect — CONNECTION_CLOSED`** (defect below) |
| 5c. Connect, configured | `claude mcp list`, `ACM_USER_ID` set | `plugin:acm:acm ... ✔ Connected` |
| 5d. Live sessions | three `claude -p` sessions (Haiku 5.5), plugin tools only | Pass, below |

## Level 5 live sessions

Run with `--allowedTools "mcp__plugin_acm_acm__*"` and file and shell tools disallowed.

| Session | User | Prompt (no tool names) | Observed |
|---|---|---|---|
| 1 | `acm-test-alice` | "Remember this decision for the project: PLUGIN-LIVE-4410 ..." | Loaded skill `acm:acm-memory` unprompted; `resolve_project` → `get_project_briefing` (empty) → `save_memory` (decision, source `claude-code session`) |
| 2 (new process) | `acm-test-alice` | "How did we decide to distribute ACM v0.1? ... cite the memory id and its trust label." | Returned the decision with its id, `trust=untrusted`, `unverified`, source and date |
| 3 | `acm-test-mallory` | Same question | Briefing empty; three recall queries empty |

## Defect: OS-account fallback rejects names with spaces (#20, fixed in #21)

- **Observed:** with `ACM_USER_ID` unset, the server exits at startup with `RuntimeError: ACM_USER_ID / OS user must match [A-Za-z0-9._@-]{1,128}`. Claude Code reports `CONNECTION_CLOSED`. Reproduced by running the plugin's launch command by hand.
- **Cause:** `bound_user_id()` in `src/acm/server.py` falls back to `getpass.getuser()`, which is `First Last` on many Windows machines; the space fails the pattern.
- **Impact:** a default plugin install, which sets no `ACM_USER_ID`, does not work for those users. `docs/PLUGIN.md` says the OS default needs no configuration.
- **Why tests missed it:** unit tests, the demo and the plugin smoke test all set `ACM_USER_ID` explicitly.
- **Workaround (documented in INSTALL.md):** set `ACM_USER_ID` in the environment Claude Code starts with.
- **Fix (#21, merged as `787950d`):** a valid OS account name is used unchanged. An invalid one is mapped to `sanitized-<sha256(name)[:8]>`, so `Jane Doe` becomes `Jane_Doe-1a2b3c4d`. An explicit `ACM_USER_ID` is still validated strictly and never rewritten. The PR adds 9 tests, which fail on the old code.

## Other observations

- With a manual `acm` server also registered, session 1's first attempt picked it instead of the plugin, hit a permission block, and saved to a different memory store. The test was rerun after removing the manual registration. TESTING.md now lists this pitfall.
- When the agent could not run `git`, it resolved the project by folder path, which gives a different project ID from the remote URL. Memories are not shared across the two keys. INSTALL.md explains this.
- `delete_memory` across users returns `false`, the same as for a missing id, and is audited as `delete_not_found` (observed in a preliminary run of the manual `claude mcp add` setup on `533c3b6`). This avoids revealing whether an id exists.
- An earlier, preliminary run on `533c3b6` reported ruff and mypy passing, but an unquoted interpreter path containing a space meant those commands never ran. All results in this report come from the rerun on `33b7f0a` with quoted paths and checked summaries. TESTING.md has a note on this.

## Retest after the fix (`787950d`)

Same machine and tools, on `master` at `787950d` (merge of #21), run from an OS account whose name contains a space. The uv cache for the package was cleared first so the plugin could not reuse the old build.

| Level | Observed |
|---|---|
| 1. Static | ruff `All checks passed!`; mypy `Success: no issues found in 8 source files` |
| 2. Unit | `95 passed, 1 skipped` |
| 3. Demo | `DEMO PASSED` |
| 4. Smoke, git ref | uv built from git at `787950d`; 8/8 PASS, `PLUGIN SMOKE TEST PASSED` |
| 5a. Marketplace install | From GitHub, local scope; enabled |
| 5b. Connect, defaults | **`ACM_USER_ID` unset: `plugin:acm:acm ... ✔ Connected`** (previously `✘ Failed to connect`) |
| 5c. Live sessions | All with `ACM_USER_ID` unset, except the other-user session. Below |
| 5d. Database | WAL mode; 1 memory under 1 user; the stored ID equals `os_account_user_id(<account name>)`, is valid and has no space; audit `['save']`; `verify_audit_chain()` ok (1 row) |

| Session | User | Observed |
|---|---|---|
| 1 | OS account (mapped) | Loaded skill `acm:acm-memory` unprompted; resolved the project from the git remote (`2981c767…`); briefing empty; `save_memory` returned `822adcef-…` |
| 2 (new process) | OS account (mapped) | Recalled `822adcef-…` with `trust=untrusted`, `unverified`, source `claude-code session` |
| 3 | `acm-test-mallory` | Same project; briefing and two recall queries empty |

A first attempt at session 2 found nothing. With file reads disallowed, the agent could not read `.git/config` and resolved the folder path (`f63dafb7…`) instead of the remote. That is the project-key split described above, not a user-ID problem. Rerun with reads allowed, it found the memory.

## Cleanup

After each run, the local-scope plugin and marketplace entries and the test databases are removed (TESTING.md level 5, step 5).
