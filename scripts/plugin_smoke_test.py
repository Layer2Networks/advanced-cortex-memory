"""Smoke-test the ACM plugin packaging end to end.

Reads the MCP server definition shipped in plugins/acm (Claude Code `.mcp.json`
and portable/Codex `mcp.json`), launches it exactly as a client would, and runs
a two-session check over MCP stdio against a throwaway database:

  session 1 saves a decision; session 2 (a new process) recovers it through
  get_project_briefing and recall_memory; a third session under another user
  sees nothing.

Usage: python scripts/plugin_smoke_test.py [--local]
  --local  replace the git source in the launch args with this checkout, to
           test unpushed changes. Without it the published git ref is used.
Exit code 0 means every check passed.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "acm"
_ENV_REF = re.compile(r"\$\{(\w+)(?::-([^}]*))?\}")


def _expand(value: str, env: dict[str, str]) -> str:
    """Expand ${VAR} and ${VAR:-default} the way Claude Code does."""
    return _ENV_REF.sub(lambda m: env.get(m.group(1)) or (m.group(2) or ""), value)


def load_server(manifest: Path, local: bool) -> tuple[str, list[str], dict[str, str]]:
    spec: dict[str, Any] = json.loads(manifest.read_text())["mcpServers"]["acm"]
    args: list[str] = list(spec.get("args", []))
    if local:
        args = [f"{ROOT}" if a.startswith("git+") else a for a in args]
    return spec["command"], args, dict(spec.get("env", {}))


async def call(params: StdioServerParameters, tool: str, **kwargs: Any) -> str:
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool, kwargs)
            return "\n".join(getattr(c, "text", "") for c in result.content)


async def run(manifest: Path, local: bool) -> list[tuple[str, bool]]:
    command, args, env_spec = load_server(manifest, local)
    db = Path(tempfile.mkdtemp(prefix="acm-plugin-")) / "memory.db"
    base = {**os.environ, "ACM_DB_PATH": str(db), "ACM_USER_ID": "plugin-test"}

    def params(user: str) -> StdioServerParameters:
        env = {**base, "ACM_USER_ID": user}
        env.update({k: _expand(v, env) for k, v in env_spec.items()})
        return StdioServerParameters(command=command, args=args, env=env)

    marker = "Plugin smoke decision: use SQLite WAL for ACM storage"
    pid = await call(params("plugin-test"), "resolve_project",
                     remote_or_path="https://github.com/example/plugin-smoke.git")
    await call(params("plugin-test"), "save_memory", project_id=pid, content=marker,
               source="plugin smoke test", category="decision")
    briefing = await call(params("plugin-test"), "get_project_briefing", project_id=pid)
    recall = await call(params("plugin-test"), "recall_memory", project_id=pid, query="WAL")
    other = await call(params("someone-else"), "recall_memory", project_id=pid, query="WAL")
    return [
        ("server launches from plugin manifest and resolves project", bool(pid)),
        ("new session recovers decision via briefing", marker in briefing),
        ("new session recovers decision via recall", marker in recall),
        ("other user cannot see it", marker not in other),
    ]


def main() -> int:
    local = "--local" in sys.argv
    ok = True
    for manifest in (PLUGIN / ".mcp.json", PLUGIN / "mcp.json"):
        print(f"== {manifest.relative_to(ROOT)} ({'local checkout' if local else 'git ref'})")
        for name, passed in asyncio.run(run(manifest, local)):
            print(f"  {'PASS' if passed else 'FAIL'}  {name}")
            ok &= passed
    print("PLUGIN SMOKE TEST PASSED" if ok else "PLUGIN SMOKE TEST FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
