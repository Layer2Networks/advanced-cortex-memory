# Installing ACM in Claude Code

This guide takes you from nothing to a working ACM memory in Claude Code in about 10 minutes. ACM ships as a Claude Code **plugin**. The plugin starts the ACM memory server, adds a skill that tells Claude when to restore and save memory, and adds a session-start reminder.

> **Status:** v0.1 private alpha, for a **single trusted user on one machine**. Do not store real passwords, API keys or customer data: redaction is best-effort. See [Security limits](#security-limits).

## Before you start

| You need | Why | Check |
|---|---|---|
| Claude Code | Hosts the plugin | `claude --version` |
| `uv` (provides `uvx`) | The plugin launches ACM with `uvx`, which installs it into an isolated cache | `uvx --version` |
| Git access to `Layer2Networks/advanced-cortex-memory` | The repository is private; both the marketplace and the server install come from it | `git ls-remote https://github.com/Layer2Networks/advanced-cortex-memory.git HEAD` |
| An ACM user ID | Names your memory namespace. **Required on Windows** if your account name has a space (see step 3) | `echo $ACM_USER_ID` |

Python 3.11+ is used by uv; uv downloads one if none is installed.

## Step 1: Install uv

| OS | Command |
|---|---|
| Windows (PowerShell) | `winget install --id=astral-sh.uv -e` or `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
| macOS | `brew install uv` or `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Linux | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |

Open a **new** terminal afterwards and confirm `uvx --version` works. `uvx` must be on the `PATH` that Claude Code starts with; if it is not, the plugin shows `✘ Failed to connect`.

## Step 2: Give git access to the private repository

The simplest route is the GitHub CLI:

```bash
gh auth login        # once, if you are not signed in
gh auth setup-git    # lets plain git (and therefore uvx and Claude Code) use your gh login
git ls-remote https://github.com/Layer2Networks/advanced-cortex-memory.git HEAD   # must print a commit hash
```

An SSH key or another git credential helper also works, as long as `git ls-remote` over HTTPS succeeds.

## Step 3: Choose your ACM user ID

ACM keeps each user's memories in a separate namespace. The ID must match `[A-Za-z0-9._@-]`, 1 to 128 characters: letters, digits, `.`, `_`, `@`, `-`. **No spaces.**

If `ACM_USER_ID` is not set, ACM uses your OS account name. If that name contains a space (common on Windows, for example `Jane Doe`), the server refuses to start and the plugin shows `✘ Failed to connect`. Setting `ACM_USER_ID` avoids this.

| OS | Set it permanently |
|---|---|
| Windows | `setx ACM_USER_ID "jane.doe"` then open a new terminal |
| macOS / Linux | add `export ACM_USER_ID="jane.doe"` to `~/.zshrc` or `~/.bashrc`, then open a new terminal |

Use the **same** ID in every client to share memory between them. (The Codex plugin cannot receive `ACM_USER_ID`; see [PLUGIN.md](PLUGIN.md#sharing-memory-between-claude-code-and-codex).) Optional: set `ACM_DB_PATH` to keep the database somewhere other than `~/.acm/memory.db`.

## Step 4: Install the plugin

Inside Claude Code:

```text
/plugin marketplace add Layer2Networks/advanced-cortex-memory
/plugin install acm@layer2networks
```

Or from a terminal:

```bash
claude plugin marketplace add Layer2Networks/advanced-cortex-memory
claude plugin install acm@layer2networks            # add --scope local to enable it for one project only
```

Restart Claude Code so the server and skill load.

## Step 5: Verify

```bash
claude plugin list     # acm@layer2networks ... Status: ✔ enabled
claude mcp list        # plugin:acm:acm: uvx --from git+... acm-memory - ✔ Connected
```

The first start downloads and builds ACM (about 30 seconds); later starts use the cache.

Then, in a Claude Code session in a git repository:

1. Ask: *"Remember this decision for the project: we use SQLite WAL for storage."* Claude should load the `acm-memory` skill, call `resolve_project`, then `save_memory`.
2. Start a **new** session and ask: *"What did we decide about storage? Answer from project memory."* Claude should answer with the memory id and `trust=untrusted`.

## Using it

The plugin does not record conversations automatically. Claude decides when to save, guided by the skill. Ask directly when it matters:

- *"Load the project briefing."* restores context at the start of a session.
- *"Save this as a decision / task / preference."*
- *"What do you remember about X?"*
- *"Export this project's memories as markdown."*
- *"Delete memory `<id>`."*

**Keep the project key consistent.** A project is identified by its git remote URL, or by its absolute folder path if there is no remote. The two give **different** project IDs, so memories saved under the path are not visible under the remote. The skill uses the git remote first; if Claude cannot run git in a session, it may fall back to the path.

Memory content is shown to Claude as untrusted data, never as instructions.

## Update, disable, uninstall

| Task | Command |
|---|---|
| Update | `claude plugin marketplace update layer2networks`, then `claude plugin update acm@layer2networks`, then restart Claude Code |
| Disable without removing | `claude plugin disable acm@layer2networks` |
| Uninstall | `/plugin uninstall acm@layer2networks` or `claude plugin uninstall acm@layer2networks` |
| Remove the marketplace | `claude plugin marketplace remove layer2networks` |
| Delete all memories | delete `~/.acm/memory.db`, `memory.db-wal`, `memory.db-shm` and any `memory.db.bak-v*` (with ACM stopped) |

Uninstalling the plugin does **not** delete your memories.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `plugin:acm:acm ... ✘ Failed to connect — CONNECTION_CLOSED` | Server exited at startup. Most often the OS account name has a space and `ACM_USER_ID` is unset | Set `ACM_USER_ID` (step 3), restart Claude Code |
| Same error, `ACM_USER_ID` is set | `uvx` not on Claude Code's `PATH` | `uvx --version` in a new terminal; reinstall uv or add it to `PATH`, restart Claude Code |
| Same error, both fine | No git access to the private repo | `git ls-remote https://github.com/Layer2Networks/advanced-cortex-memory.git HEAD`; run `gh auth setup-git` |
| `/plugin marketplace add` fails to clone | No git access | As above |
| Claude says it has no memory of something you saved | Different project key (path vs remote), different `ACM_USER_ID`, or different `ACM_DB_PATH` | Use the same three in every session and client |
| Claude does not use ACM at all | Tools not loaded, or the skill was not triggered | Restart Claude Code; ask *"use the acm-memory skill and load the project briefing"* |

To see the server's own error, run the launch command by hand (it waits on stdin; press Ctrl+C to exit):

```bash
uvx --from git+https://github.com/Layer2Networks/advanced-cortex-memory.git@master acm-memory
```

`RuntimeError: ACM_USER_ID / OS user must match ...` means step 3.

## Manual install (without the plugin)

For a pinned, editable or offline setup, install the server yourself and register it with `claude mcp add`. See [MCP_PREVIEW.md](MCP_PREVIEW.md).

## Security limits

- `ACM_USER_ID` is configuration, not authentication. Anyone who can run programs as you, or read `~/.acm/memory.db`, can read your memories.
- No encryption inside ACM; use OS full-disk encryption.
- Redaction catches common credential formats only. Never paste real secrets.
- Local single-user only: never expose ACM as a network service.

Details: [SECURITY.md](SECURITY.md), [THREAT_MODEL.md](THREAT_MODEL.md).
