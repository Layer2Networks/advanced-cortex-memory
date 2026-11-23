"""Tamper-evident audit log (ACM-005 / #13)."""

from __future__ import annotations

import sqlite3
import threading

import pytest

from acm import MemoryStore, audit_chain


@pytest.fixture
def store(tmp_path):
    with MemoryStore(tmp_path / "audit.db") as db:
        yield db


def _activity(db: MemoryStore) -> None:
    a = db.save(user_id="u", project_id="p", content="first", source="s", category="decision")
    db.save(user_id="u", project_id="p", content="second", source="s")
    db.supersede(user_id="u", project_id="p", memory_id=a, content="first v2", source="s")
    db.delete(user_id="u", project_id="p", memory_id=a)
    db.delete(user_id="other", project_id="p", memory_id="missing")


def test_chain_verifies_after_normal_activity(store):
    assert store.verify_audit_chain() == {"ok": True, "count": 0, "head": audit_chain.GENESIS,
                                          "first_bad_id": None, "reason": None}
    _activity(store)
    result = store.verify_audit_chain()
    assert result["ok"] and result["count"] == 5
    assert result["head"] == store.audit_head()["head"] != audit_chain.GENESIS


def test_head_changes_with_every_event(store):
    heads = {store.audit_head()["head"]}
    for i in range(5):
        store.save(user_id="u", project_id="p", content=f"m{i}", source="s")
        heads.add(store.audit_head()["head"])
    assert len(heads) == 6


@pytest.mark.parametrize("column,value", [("detail", "redactions=9"), ("action", "delete"),
                                          ("user_id", "mallory"), ("memory_id", "forged"),
                                          ("at", "2000-01-01T00:00:00+00:00")])
def test_edited_row_detected(store, column, value):
    _activity(store)
    before = store.db.execute(f"SELECT {column} FROM audit_events WHERE id=3").fetchone()[0]
    assert before != value, "tamper must actually change the row, or the test passes vacuously"
    with store.db:
        store.db.execute(f"UPDATE audit_events SET {column}=? WHERE id=3", (value,))
    result = store.verify_audit_chain()
    assert not result["ok"] and result["first_bad_id"] == 3


def test_deleted_middle_row_detected(store):
    _activity(store)
    with store.db:
        store.db.execute("DELETE FROM audit_events WHERE id=2")
    result = store.verify_audit_chain()
    assert not result["ok"] and result["first_bad_id"] == 3
    assert result["reason"] == "prev_hash does not match preceding row"


def test_appended_forged_row_detected(store):
    _activity(store)
    with store.db:
        store.db.execute("INSERT INTO audit_events (at,user_id,project_id,action) "
                         "VALUES ('t','u','p','delete')")
    assert not store.verify_audit_chain()["ok"]


def test_full_rewrite_only_detectable_against_recorded_head(store):
    """Documented limit: anyone who can write the file can rebuild the chain; an external anchor catches it."""
    _activity(store)
    anchor = store.audit_head()
    with store.db:
        store.db.execute("UPDATE audit_events SET user_id='mallory' WHERE id=1")
        audit_chain.backfill(store.db)
    assert store.verify_audit_chain()["ok"]  # internally consistent again
    assert store.audit_head() != anchor     # ...but no longer matches the recorded anchor


def test_truncated_tail_only_detectable_against_recorded_count(store):
    _activity(store)
    anchor = store.audit_head()
    with store.db:
        store.db.execute("DELETE FROM audit_events WHERE id=(SELECT max(id) FROM audit_events)")
    assert store.verify_audit_chain()["ok"]
    assert store.audit_head()["count"] == anchor["count"] - 1


def test_concurrent_writers_keep_one_chain(tmp_path):
    path = tmp_path / "concurrent.db"
    MemoryStore(path).close()
    errors: list[str] = []

    def writer(n: int) -> None:
        try:
            with MemoryStore(path) as db:
                for k in range(40):
                    db.save(user_id=f"u{n}", project_id="p", content=f"w{n}-{k}", source="t")
        except Exception as exc:
            errors.append(repr(exc))

    threads = [threading.Thread(target=writer, args=(n,)) for n in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    with MemoryStore(path) as db:
        result = db.verify_audit_chain()
    assert result["ok"] and result["count"] == 160


def test_v2_database_migrates_and_backfills_chain(tmp_path):
    path = tmp_path / "v2.db"
    with MemoryStore(path) as db:
        _activity(db)
    conn = sqlite3.connect(path)  # downgrade the file to a genuine v2 layout
    conn.execute("ALTER TABLE audit_events DROP COLUMN prev_hash")
    conn.execute("ALTER TABLE audit_events DROP COLUMN hash")
    conn.execute("UPDATE schema_version SET version=2")
    conn.commit()
    conn.close()
    with MemoryStore(path) as db:
        assert db.db.execute("SELECT version FROM schema_version").fetchone()[0] == 3
        result = db.verify_audit_chain()
        assert result["ok"] and result["count"] == 5
        db.save(user_id="u", project_id="p", content="after upgrade", source="s")
        assert db.verify_audit_chain()["count"] == 6
    backup = tmp_path / "v2.db.bak-v2"
    assert backup.exists()
    with sqlite3.connect(backup) as b:
        assert b.execute("SELECT version FROM schema_version").fetchone()[0] == 2
    b.close()


def test_chain_never_stores_memory_content(store):
    marker = "zebra" + "qq" * 5
    store.save(user_id="u", project_id="p", content=f"secret-ish {marker}", source="s")
    rows = store.db.execute("SELECT * FROM audit_events").fetchall()
    assert marker not in str([tuple(r) for r in rows])
