"""ACM v0.1 private demo: two independent MCP sessions over stdio, fully offline.

Session A saves project memory and exits. A fresh process (session B) resumes the
project from the same SQLite file and receives a bounded briefing with provenance.
Another user and another project cannot see it. Export, delete and secret handling
are verified, including the raw database bytes.

Run:  python scripts/demo_two_sessions.py      (exit code 0 = every check passed)
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

FAKE = "FAKE" + "x9" * 4  # synthetic credential marker; never a real secret
REMOTE = "git@github.com:Layer2Networks/advanced-cortex-memory.git"
_failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'PASS' if ok else 'FAIL'}  {name}{('  - ' + detail) if detail else ''}")
    if not ok:
        _failures.append(name)


class Session:
    """One MCP client connected to a freshly spawned `python -m acm.server` process."""

    def __init__(self, db_path: Path, user: str) -> None:
        env = {**os.environ, "ACM_DB_PATH": str(db_path), "ACM_USER_ID": user}
        self.params = StdioServerParameters(command=sys.executable, args=["-m", "acm.server"], env=env)
        self.user = user

    async def __aenter__(self) -> Session:
        self._ctx = stdio_client(self.params)
        read, write = await self._ctx.__aenter__()
        self._session = ClientSession(read, write)
        await self._session.__aenter__()
        await self._session.initialize()
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self._session.__aexit__(None, None, None)
        await self._ctx.__aexit__(None, None, None)

    async def call(self, tool: str, **args: Any) -> str:
        result = await self._session.call_tool(tool, args)
        text = " ".join(getattr(c, "text", "") for c in result.content)
        if result.isError:
            raise RuntimeError(f"{tool} failed: {text}")
        return text

    async def rows(self, tool: str, **args: Any) -> list[dict[str, Any]]:
        """List-returning tools: use MCP structured output rather than parsing joined text."""
        result = await self._session.call_tool(tool, args)
        if result.isError:
            raise RuntimeError(f"{tool} failed")
        structured = result.structuredContent or {}
        rows = structured.get("result", [])
        return rows if isinstance(rows, list) else []

    async def tool_names(self) -> dict[str, set[str]]:
        tools = (await self._session.list_tools()).tools
        return {t.name: set(t.inputSchema.get("properties", {})) for t in tools}


async def demo(db: Path) -> None:
    print("\n[1] Session A (alice) saves project memory, then its process exits")
    async with Session(db, "alice") as a:
        project = await a.call("resolve_project", remote_or_path=REMOTE)
        other_project = await a.call("resolve_project", remote_or_path="https://example.invalid/other")
        tools = await a.tool_names()
        check("tools exposed", {"save_memory", "get_project_briefing", "export_memories"} <= set(tools))
        check("no tool accepts user identity", not any("user_id" in p for p in tools.values()))
        decision = await a.call("save_memory", project_id=project, category="decision",
                                content="Decision: v0.1 ships privately as a local stdio server",
                                source="owner review")
        await a.call("save_memory", project_id=project, content=f"CI config uses password={FAKE}",
                     source="pasted config")
        for i in range(25):
            await a.call("save_memory", project_id=project, content=f"session note {i}: " + "detail " * 40,
                         source="session A")
        await a.call("save_memory", project_id=other_project, content="other project giraffe", source="s")

    print("\n[2] Session B (alice, new process) resumes from the same database")
    async with Session(db, "alice") as b:
        budget = 600
        briefing = await b.call("get_project_briefing", project_id=project, max_tokens=budget)
        lines = briefing.splitlines()
        check("briefing within token budget", (len(briefing) + 3) // 4 <= budget, f"~{(len(briefing) + 3) // 4} tokens")
        check("decision ranked first", decision in lines[2])
        check("provenance on each line", all("source=" in ln and "trust=" in ln for ln in lines[2:-1]))
        check("omission footer present", "omitted" in lines[-1])
        check("untrusted-data notice present", "untrusted reference data" in briefing)
        check("no secret in briefing", FAKE not in briefing)
        check("other project not in briefing", "giraffe" not in briefing)
        recalled = await b.rows("recall_memory", project_id=project, query="ships privately session")
        check("recall finds decision first", bool(recalled) and recalled[0]["id"] == decision,
              f"{len(recalled)} results")
        check("recall results labelled untrusted", all(r.get("trust") == "untrusted" for r in recalled))

        export = json.loads(await b.call("export_memories", project_id=project, format="json"))
        check("export count", export["count"] == 27, str(export["count"]))
        check("no secret in export", FAKE not in json.dumps(export))
        victim = next(m["id"] for m in export["memories"] if "session note 0:" in m["content"])
        check("delete own memory", await b.call("delete_memory", project_id=project, memory_id=victim) == "true")
        after = json.loads(await b.call("export_memories", project_id=project, format="json"))
        check("export reflects delete", after["count"] == 26)

    print("\n[3] Session C (mallory) cannot reach alice's memory")
    async with Session(db, "mallory") as c:
        check("recall empty", await c.rows("recall_memory", project_id=project, query="ships privately") == [])
        check("list empty", await c.rows("list_memories", project_id=project) == [])
        check("spoofed user_id argument ignored",
              await c.rows("recall_memory", project_id=project, query="privately", user_id="alice") == [])
        leaked = json.loads(await c.call("export_memories", project_id=project, format="json"))
        check("export empty", leaked["count"] == 0)
        check("cannot delete alice's memory",
              await c.call("delete_memory", project_id=project, memory_id=decision) == "false")

    print("\n[4] Raw database file")
    from acm.storage import MemoryStore  # local import: only after the server processes exit

    with MemoryStore(db) as store:
        store.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    raw = db.read_bytes()
    check("no secret bytes on disk", FAKE.encode() not in raw)
    check("deleted note not recoverable", b"session note 0:" not in raw)


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="acm-demo-") as tmp:
        db = Path(tmp) / "demo.db"
        print(f"ACM v0.1 two-session demo (offline). Temporary database: {db}")
        asyncio.run(demo(db))
    print(f"\n{'DEMO PASSED' if not _failures else 'DEMO FAILED: ' + ', '.join(_failures)}")
    return 1 if _failures else 0


if __name__ == "__main__":
    sys.exit(main())
