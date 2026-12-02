"""MCP adapter tests using an isolated temporary database."""
import asyncio

import pytest

from acm import server

PROJECT = server.resolve_project("https://github.com/Layer2Networks/advanced-cortex-memory.git")


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("ACM_DB_PATH", str(tmp_path / "isolated.db"))
    monkeypatch.setenv("ACM_USER_ID", "owner")
    return monkeypatch


def test_mcp_tools_round_trip(env):
    mid = server.save_memory(PROJECT, "Decision: SQLite FTS5", "unit test", "decision")
    assert mid
    assert len(server.recall_memory(PROJECT, "SQLite")) == 1
    assert server.recall_memory("other-project", "SQLite") == []
    briefing = server.get_project_briefing(PROJECT)
    assert mid in briefing and "source=unit test" in briefing and "untrusted" in briefing
    assert server.delete_memory(PROJECT, mid)
    assert server.recall_memory(PROJECT, "SQLite") == []


def test_briefing_limit_validation(env):
    with pytest.raises(ValueError):
        server.get_project_briefing("project", limit=0)


def test_mcp_tool_registration():
    names = {tool.name for tool in asyncio.run(server.mcp.list_tools())}
    assert {"resolve_project", "save_memory", "recall_memory", "list_memories",
            "delete_memory", "get_project_briefing"} <= names


def test_no_tool_accepts_user_identity():
    """Callers must not be able to choose the user namespace."""
    for tool in asyncio.run(server.mcp.list_tools()):
        props = set(tool.inputSchema.get("properties", {}))
        assert not props & {"user_id", "user", "owner", "tenant"}, tool.name


def test_user_namespace_bound_by_server(env):
    env.setenv("ACM_USER_ID", "alice")
    mid = server.save_memory(PROJECT, "alice private zebra", "test")
    env.setenv("ACM_USER_ID", "mallory")  # a different launch configuration
    assert server.recall_memory(PROJECT, "zebra") == []
    assert server.list_memories(PROJECT) == []
    assert "zebra" not in server.get_project_briefing(PROJECT)
    assert not server.delete_memory(PROJECT, mid)
    env.setenv("ACM_USER_ID", "alice")
    assert len(server.recall_memory(PROJECT, "zebra")) == 1


def test_os_account_fallback(env, monkeypatch):
    monkeypatch.delenv("ACM_USER_ID")
    monkeypatch.setattr(server.getpass, "getuser", lambda: "os-user")
    assert server.bound_user_id() == "os-user"


@pytest.mark.parametrize("name", ["Jane Doe", "José", "李明", "dom\\user", "x y" * 100])
def test_invalid_os_account_name_is_normalised(env, name):
    # Issue #20: Windows account names often contain spaces; the server must still start.
    env.delenv("ACM_USER_ID")
    env.setattr(server.getpass, "getuser", lambda: name)
    user_id = server.bound_user_id()
    assert server._USER_ID_PATTERN.fullmatch(user_id)
    assert user_id == server.os_account_user_id(name)  # deterministic across launches
    assert user_id != name


def test_os_account_normalisation_is_collision_free():
    names = ["Jane Doe", "Jane  Doe", "Jane_Doe", "jane doe", "Jane Doe ", "李明", "王芳", "", "user"]
    ids = [server.os_account_user_id(n) for n in names if n]
    assert len(set(ids)) == len(ids)
    assert server.os_account_user_id("Jane_Doe") == "Jane_Doe"  # valid names keep their namespace
    assert server.os_account_user_id("Jane Doe").startswith("Jane_Doe-")


def test_normalised_os_account_is_isolated_from_literal_name(env):
    env.delenv("ACM_USER_ID")
    env.setattr(server.getpass, "getuser", lambda: "Jane Doe")
    mid = server.save_memory(PROJECT, "spaced account quokka", "test")
    assert len(server.recall_memory(PROJECT, "quokka")) == 1
    env.setenv("ACM_USER_ID", "Jane_Doe")
    assert server.recall_memory(PROJECT, "quokka") == []
    assert not server.delete_memory(PROJECT, mid)


def test_explicit_identity_is_never_normalised(env):
    env.setattr(server.getpass, "getuser", lambda: "valid-os-user")
    env.setenv("ACM_USER_ID", "Jane Doe")
    with pytest.raises(RuntimeError, match="ACM_USER_ID is invalid"):
        server.bound_user_id()


def test_missing_os_account_raises_clear_error(env):
    env.delenv("ACM_USER_ID")

    def no_account() -> str:
        raise OSError("no username")

    env.setattr(server.getpass, "getuser", no_account)
    with pytest.raises(RuntimeError, match="set ACM_USER_ID"):
        server.bound_user_id()


@pytest.mark.parametrize("bad", ["", "a b", "x" * 129, "../etc", "u;drop"])
def test_invalid_identity_rejected(env, bad):
    env.setenv("ACM_USER_ID", bad)
    if bad == "":
        env.setattr(server.getpass, "getuser", lambda: "")
    with pytest.raises(RuntimeError):
        server.bound_user_id()


def test_server_reports_acm_version():
    from importlib.metadata import version

    options = server.mcp._mcp_server.create_initialization_options()
    assert options.server_name == "Advanced Cortex Memory"
    assert options.server_version == version("advanced-cortex-memory")
