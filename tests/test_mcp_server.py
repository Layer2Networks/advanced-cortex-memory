"""MCP adapter smoke tests using an isolated temporary database."""
import pytest
from acm import server


def test_mcp_tools_round_trip(tmp_path, monkeypatch):
    monkeypatch.setenv("ACM_DB_PATH", str(tmp_path / "isolated.db"))
    project = server.resolve_project("https://github.com/Layer2Networks/advanced-cortex-memory.git")
    mid = server.save_memory("owner", project, "Decision: SQLite FTS5", "unit test", "decision")
    assert mid
    assert len(server.recall_memory("owner", project, "SQLite")) == 1
    assert server.recall_memory("other", project, "SQLite") == []
    assert server.recall_memory("owner", "other-project", "SQLite") == []
    assert mid in server.get_project_briefing("owner", project)
    assert server.delete_memory("owner", project, mid)
    assert server.recall_memory("owner", project, "SQLite") == []


def test_briefing_limit_validation(tmp_path, monkeypatch):
    monkeypatch.setenv("ACM_DB_PATH", str(tmp_path / "isolated.db"))
    with pytest.raises(ValueError):
        server.get_project_briefing("owner", "project", limit=0)


def test_mcp_tool_registration():
    import asyncio
    names = {tool.name for tool in asyncio.run(server.mcp.list_tools())}
    assert {"resolve_project", "save_memory", "recall_memory", "list_memories",
            "delete_memory", "get_project_briefing"} <= names
