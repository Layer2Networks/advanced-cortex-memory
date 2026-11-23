# Local MCP server (development preview)

Install from this branch with Python 3.11+:

```bash
python -m pip install -e .
acm-memory
```

Configure a supported stdio MCP client to execute `acm-memory` using an absolute executable path. The server speaks MCP on standard input/output; it is not an HTTP endpoint.

Tools: `resolve_project`, `save_memory`, `recall_memory`, `list_memories`, `delete_memory`, `get_project_briefing`, `export_memories`.

- `get_project_briefing(project_id, max_tokens=1500, limit=20)`: for restoring a session. It lists policies, decisions and tasks first, then recent memories. Each line carries trust/status/source/time. Output never exceeds `max_tokens` (200..8000), estimated offline at about 4 characters per token, and a footer reports how many memories were omitted.
- `export_memories(project_id, format="markdown"|"json", include_history=False)`: deterministic export, oldest first, with the format versioned. It is scoped to the bound user and re-redacted on output. It is capped at 5000 rows, and `truncated` reports when the cap was hit. Markdown fences inside memory content are neutralised so content cannot break out of its code block.

**Identity:** the user namespace is fixed when the server starts. It comes from `ACM_USER_ID` in the client's server configuration, falling back to the OS account name, and must match `[A-Za-z0-9._@-]{1,128}`. Tools take no `user_id` argument, so an MCP caller cannot select another user's memories. `project_id` is chosen per call within that user's namespace.

**Security limitations (do not expose to untrusted clients):**
- `ACM_USER_ID` is configuration, not authentication. Anyone who can launch the process with a different value, or read the database file, can reach that namespace. Run only as a trusted single-user local process; multi-tenant use is prohibited until authentication is implemented.
- Redaction is best-effort. Never submit real passwords, API keys or private keys.
- No encryption at rest, audit chain, or backup purge is implemented yet.
- Briefing ranks by category priority and recency, not by relevance to the current task. Token counts are estimates, not tokenizer-exact.
- Do not install as a public or network-accessible service.

Set `ACM_DB_PATH` to a private SQLite database path if the default `~/.acm/memory.db` is unsuitable.
