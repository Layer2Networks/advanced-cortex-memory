# Local MCP server (development preview)

Install from this branch with Python 3.11+:

```bash
python -m pip install -e .
acm-memory
```

Configure a supported stdio MCP client to execute `acm-memory` using an absolute executable path. The server speaks MCP on standard input/output; it is not an HTTP endpoint.

Tools: `resolve_project`, `save_memory`, `recall_memory`, `list_memories`, `delete_memory`, `get_project_briefing`.

**Identity:** the user namespace is fixed when the server starts. It comes from `ACM_USER_ID` in the client's server configuration, falling back to the OS account name, and must match `[A-Za-z0-9._@-]{1,128}`. Tools take no `user_id` argument, so an MCP caller cannot select another user's memories. `project_id` is chosen per call within that user's namespace.

**Security limitations (do not expose to untrusted clients):**
- `ACM_USER_ID` is configuration, not authentication. Anyone who can launch the process with a different value, or read the database file, can reach that namespace. Run only as a trusted single-user local process; multi-tenant use is prohibited until authentication is implemented.
- Redaction is best-effort. Never submit real passwords, API keys or private keys.
- No encryption at rest, audit chain, or backup purge is implemented yet.
- Briefing is a recent-memory summary, not relevance-ranked or policy-aware.
- Do not install as a public or network-accessible service.

Set `ACM_DB_PATH` to a private SQLite database path if the default `~/.acm/memory.db` is unsuitable.
