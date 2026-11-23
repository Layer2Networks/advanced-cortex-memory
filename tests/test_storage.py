from acm import MemoryStore, project_identity, redact_secrets
import pytest

def test_identity_normalization():
    assert project_identity("git@github.com:Layer2Networks/advanced-cortex-memory.git") == project_identity("https://github.com/layer2networks/advanced-cortex-memory")

def test_scope_and_restart(tmp_path):
    path = tmp_path / "memory.db"
    with MemoryStore(path) as db:
        mid = db.save(user_id="u1", project_id="p1", content="Decision: use SQLite WAL", source="meeting")
        assert len(db.recall(user_id="u1", project_id="p1", query="SQLite")) == 1
        assert db.list(user_id="u1", project_id="p2") == []
        assert db.list(user_id="u2", project_id="p1") == []
        assert not db.delete(user_id="u2", project_id="p1", memory_id=mid)
    with MemoryStore(path) as db:
        assert len(db.list(user_id="u1", project_id="p1")) == 1
        assert db.delete(user_id="u1", project_id="p1", memory_id=mid)
        assert db.recall(user_id="u1", project_id="p1", query="SQLite") == []

def test_secret_redaction(tmp_path):
    with MemoryStore(tmp_path / "m.db") as db:
        db.save(user_id="u",project_id="p",content="password=hunter2 and Bearer abc123",source="test")
        result = db.list(user_id="u",project_id="p")[0]["content"]
        assert "hunter2" not in result
        assert "abc123" not in result

def test_invalid_scope(tmp_path):
    with MemoryStore(tmp_path / "m.db") as db:
        with pytest.raises(ValueError):
            db.list(user_id="", project_id="p")
        with pytest.raises(ValueError):
            db.recall(user_id="u", project_id="p", query="x", limit=0)
