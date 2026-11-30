# Installing ACM locally

The steps below install the current private alpha. Begin with the prerequisites and private Git access. Then choose [Claude Code](#step-4-install-the-plugin), [Codex CLI](#codex-cli), or [manual stdio setup](#manual-install-without-the-plugin). ACM ships as a Claude Code **plugin**. The plugin starts the ACM memory server, adds a skill that tells Claude when to restore and save memory, and adds a session-start reminder.

> **Status:** v0.1 private alpha, for a **single trusted user on one machine**. Do not store real passwords, API keys or customer data: redaction is best-effort. See [Security limits](#security-limits).

## Before you start

| You need | Why | Check |
|---|---|---|
| Claude Code | Hosts the plugin | `claude --version` |
| `uv` (provides `uvx`) | The plugin launches ACM with `uvx`, which installs it into an isolated cache | `uvx --version` |
| Git access to `Layer2Networks/advanced-cortex-memory` | The repository is private; both the marketplace and the server install come from it | `git ls-remote https://github.com/Layer2Networks/advanced-cortex-memory.git HEAD` |
| An ACM user ID (optional) | Names your memory namespace; defaults to your OS account name. Set one to select the same namespace across local clients (see step 3) | `echo $ACM_USER_ID` |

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

## Step 3 (optional): Choose your ACM user ID

ACM keeps each user's memories in a separate namespace. **You can skip this step**: if `ACM_USER_ID` is not set, ACM uses your OS account name. A name that is not a valid ID (one with a space, such as `Jane Doe`, or with non-ASCII letters) is mapped to a stable ID such as `sanitized-1a2b3c4d`.

Set `ACM_USER_ID` if you want a readable ID, or the same ID across clients using the same local database. The ID alone does not synchronize databases across machines. It must be 1 to 128 characters from letters, digits, `.`, `_`, `@`, `-`, with **no spaces**. An invalid `ACM_USER_ID` stops the server with `ACM_USER_ID is invalid`; it is never rewritten.

If you already have memories from a mapped ID and later set `ACM_USER_ID`, you start with a new, empty namespace. Your old memories are still in the database under the old ID.

| OS | Set it permanently |
|---|---|
| Windows | `setx ACM_USER_ID "jane.doe"` then open a new terminal |
| macOS / Linux | add `export ACM_USER_ID="jane.doe"` to `~/.zshrc` or `~/.bashrc`, then open a new terminal |

To share memory between clients, either leave `ACM_USER_ID` unset everywhere, so every client uses the same OS-account ID, or set the same value in every client. The Codex plugin cannot receive `ACM_USER_ID`, so if you use both Claude Code and the Codex plugin, leaving it unset is simplest ([PLUGIN.md](PLUGIN.md#sharing-memory-between-claude-code-and-codex)). Optional: set `ACM_DB_PATH` to keep the database somewhere other than `~/.acm/memory.db`.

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
| `plugin:acm:acm ... ✘ Failed to connect — CONNECTION_CLOSED` | `uvx` not on Claude Code's `PATH` | `uvx --version` in a new terminal; reinstall uv or add it to `PATH`, restart Claude Code |
| Same error, `uvx` works | `ACM_USER_ID` is set to an invalid value, or (versions before #21) the OS account name has a space | Fix or unset `ACM_USER_ID` (step 3); update the plugin; restart Claude Code |
| Same error, both fine | No git access to the private repo | `git ls-remote https://github.com/Layer2Networks/advanced-cortex-memory.git HEAD`; run `gh auth setup-git` |
| `/plugin marketplace add` fails to clone | No git access | As above |
| Claude says it has no memory of something you saved | Different project key (path vs remote), different `ACM_USER_ID`, or different `ACM_DB_PATH` | Use the same three in every session and client |
| Claude does not use ACM at all | Tools not loaded, or the skill was not triggered | Restart Claude Code; ask *"use the acm-memory skill and load the project briefing"* |

To see the server's own error, run the launch command by hand (it waits on stdin; press Ctrl+C to exit):

```bash
uvx --from git+https://github.com/Layer2Networks/advanced-cortex-memory.git@v0.1.0a2 acm-memory
```

`RuntimeError: ACM_USER_ID is invalid` means step 3. `ACM_USER_ID / OS user must match ...` is the pre-#21 message: update the plugin.

## Codex CLI

Complete the uv and Git access steps above. From the terminal:

```sh
codex --version
uvx --version
codex plugin marketplace add Layer2Networks/advanced-cortex-memory
codex plugin add acm@layer2networks
```

Restart Codex. Open the same Git project you will use in other clients, and ask Codex to load ACM's project briefing and save a disposable test note. In a new session in that project, ask it to recall that note. Keep the OS account, database location and project key consistent for the test. The Codex plugin uses the default identity and database behavior documented in [the plugin guide](PLUGIN.md#sharing-memory-between-claude-code-and-codex).

To remove the Codex plugin, run `codex plugin remove acm@layer2networks`. The database is retained.

## Manual install (without the plugin)

For a pinned, editable or offline setup, install the server yourself and register it with `claude mcp add`. See [MCP_PREVIEW.md](MCP_PREVIEW.md).

## Security limits

- `ACM_USER_ID` is configuration, not authentication. Anyone who can run programs as you, or read `~/.acm/memory.db`, can read your memories.
- No encryption inside ACM; use OS full-disk encryption.
- Redaction catches common credential formats only. Never paste real secrets.
- Local single-user only: never expose ACM as a network service.

Details: [SECURITY.md](SECURITY.md), [THREAT_MODEL.md](THREAT_MODEL.md).
