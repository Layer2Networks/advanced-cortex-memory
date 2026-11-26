# Testing ACM

ACM is tested at five levels, from fastest to most realistic. Levels 1 to 3 run offline and in CI; levels 4 and 5 need git access and Claude Code and are run by hand before a release or after packaging changes. Record each manual run in [test-reports/](test-reports/).

| Level | What it proves | Command | In CI |
|---|---|---|---|
| 1. Static | Lint and strict typing | `python -m ruff check src tests scripts && python -m mypy` | `test` |
| 2. Unit | Storage, identity, MCP tools, redaction, delete, migrations, export, briefing, audit chain | `python -m pytest -q` | `test`, `test-latest` |
| 3. Demo | Two-session restore, budget, provenance, isolation, no secret bytes on disk | `python scripts/demo_two_sessions.py` | `test`, `fresh-install` |
| 4. Plugin packaging | Manifests valid and pinned to the release tag; server launches exactly as the manifests specify; restore and isolation over MCP stdio | `pytest tests/test_plugin_manifests.py` (in CI), `claude plugin validate .`, `claude plugin validate plugins/acm`, `python scripts/plugin_smoke_test.py [--local]` | pin check only |
| 5. Live client | A real Claude Code install from the marketplace, driven by a model | see [Live Claude Code test](#level-5-live-claude-code-test) | no |

## Setup

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"          # Windows: .venv\Scripts\python.exe
```

Level 4 also needs `uvx` on `PATH` (see [INSTALL.md](INSTALL.md), step 1) and, without `--local`, git access to the repository.

**Windows note:** quote interpreter paths. A path with a space (`C:\Users\Jane Doe\...`) left unquoted in a shell variable silently runs nothing and can look like a pass. Check that each command prints its own summary (`All checks passed!`, `Success: no issues found`, `N passed`, `DEMO PASSED`, `PLUGIN SMOKE TEST PASSED`); an exit code alone is not evidence.

## Levels 1 to 3

```bash
python -m ruff check src tests scripts && python -m mypy && python -m pytest -q
python scripts/demo_two_sessions.py
```

Expected: ruff and mypy clean; all tests pass, with the `test_security.py` POSIX permission test skipped on Windows; demo ends `DEMO PASSED`.

## Level 4: plugin packaging

```bash
claude plugin validate .
claude plugin validate plugins/acm
python scripts/plugin_smoke_test.py --local   # the checkout as the manifests would launch it
python scripts/plugin_smoke_test.py           # the git ref users install (the release tag; it must exist)
```

The smoke test runs, for both `.mcp.json` (Claude Code) and `mcp.json` (Codex): save, restore in a new process through briefing and recall, and an other-user check. It always sets `ACM_USER_ID`, so it does **not** cover the OS-account fallback; level 5 does.

## Level 5: live Claude Code test

Use a throwaway database and test-only user IDs. Store only fake data.

1. Install the plugin at local scope, from GitHub, in a test project:
   ```bash
   claude plugin marketplace add Layer2Networks/advanced-cortex-memory --scope local
   claude plugin install acm@layer2networks --scope local
   ```
2. Check the connection twice: first with `ACM_USER_ID` **unset** (the default a new user gets; run this on an account whose name has a space if you can, which is the #20 case), then with it set:
   ```bash
   claude mcp list | grep plugin:acm
   ACM_USER_ID=acm-test-alice ACM_DB_PATH=~/.acm/plugin-test.db claude mcp list | grep plugin:acm
   ```
3. With those two variables set, run headless sessions limited to the plugin's tools. Disallow file and shell tools so the agent cannot fall back to other memory stores:
   ```bash
   claude -p --allowedTools "mcp__plugin_acm_acm__*" --disallowedTools "Write,Edit,NotebookEdit,Bash,PowerShell" \
     -- "Remember this decision for the project: TEST-1234 ..."
   ```
   - Session 1 saves a decision without naming tools (this checks the skill and hook).
   - Session 2, a new process, asks a question about it; expect the memory id and `trust=untrusted`.
   - Session 3 runs with `ACM_USER_ID=acm-test-mallory`; expect no results.
4. Inspect the database: WAL mode, rows only under the test user, audit rows with no content, and no test secret bytes in `*.db`, `-wal` or `-shm`.
5. Clean up: `claude plugin uninstall acm@layer2networks --scope local`, `claude plugin marketplace remove layer2networks`, and delete the test database files.

**Pitfalls seen in practice:** if a manually registered `acm` server (`claude mcp add acm`) is also configured, the model may pick it instead of the plugin's server; remove it first. Without disallowed tools, a blocked model may save to other memory systems instead.

## Reports

| Date | Commit | Platform | Levels | Result | Report |
|---|---|---|---|---|---|
| 2026-11-25 (`v0.1.0a2`) | `9638efc`, server tag `v0.1.0a2` (`da4db86`) | Windows 11, Python 3.14.8, Claude Code 2.1.332 | 1 to 5 | Install, pinned launch, connect and isolation pass; one defect (#27): save and recall sessions picked different project keys | [2026-11-25-v0.1.0a2-release.md](test-reports/2026-11-25-v0.1.0a2-release.md) |
| 2026-11-25 (retest) | `787950d` | Windows 11, Python 3.14.8, Claude Code 2.1.332 | 1 to 5 | Pass; #20 fixed: a default install connects with `ACM_USER_ID` unset | [2026-11-25-windows-plugin.md](test-reports/2026-11-25-windows-plugin.md#retest-after-the-fix-787950d) |
| 2026-11-25 | `33b7f0a` | Windows 11, Python 3.14.8, Claude Code 2.1.332 | 1 to 5 | Pass, with one defect (#20): plugin fails to start when the OS account name has a space and `ACM_USER_ID` is unset | [2026-11-25-windows-plugin.md](test-reports/2026-11-25-windows-plugin.md) |
