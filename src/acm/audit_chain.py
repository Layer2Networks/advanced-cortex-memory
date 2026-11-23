"""Hash chain over audit_events, making tampering evident.

Each row stores ``hash = sha256(prev_hash || canonical(row))`` where ``prev_hash`` is the
previous row's hash (GENESIS for the first). Editing, deleting, inserting or reordering
any row breaks every later link, and ``verify`` reports the first bad row id.

Limits, which are documented and not hidden:
- Someone who can write the database file can recompute the whole chain. Recording
  ``head()`` somewhere outside the database (a note, a commit, another machine) makes
  such a rewrite detectable: the recorded head will no longer match.
- Truncating the newest rows is only detectable against a recorded head and count.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from typing import Any

GENESIS = "0" * 64
_FIELDS = ("id", "at", "user_id", "project_id", "action", "memory_id", "detail")


def link_hash(prev_hash: str, row: dict[str, Any] | sqlite3.Row) -> str:
    """Deterministic hash of one row chained to its predecessor."""
    canonical = json.dumps([row[f] for f in _FIELDS], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256((prev_hash + canonical).encode("utf-8")).hexdigest()


def append(db: sqlite3.Connection, row_id: int) -> None:
    """Hash a freshly inserted row. Must run in the write transaction that inserted it.

    Every audit insert follows a data write in the same transaction, so SQLite's write lock
    is already held and no other process can append between reading the tail and writing.
    """
    prev = db.execute("SELECT hash FROM audit_events WHERE id < ? AND hash IS NOT NULL "
                      "ORDER BY id DESC LIMIT 1", (row_id,)).fetchone()
    row = db.execute(f"SELECT {','.join(_FIELDS)} FROM audit_events WHERE id=?", (row_id,)).fetchone()
    prev_hash = prev[0] if prev else GENESIS
    db.execute("UPDATE audit_events SET prev_hash=?, hash=? WHERE id=?",
               (prev_hash, link_hash(prev_hash, _as_dict(row)), row_id))


def backfill(db: sqlite3.Connection) -> int:
    """Chain all existing rows in id order (used once by the v3 migration)."""
    prev_hash = GENESIS
    count = 0
    for row in db.execute(f"SELECT {','.join(_FIELDS)} FROM audit_events ORDER BY id").fetchall():
        current = link_hash(prev_hash, _as_dict(row))
        db.execute("UPDATE audit_events SET prev_hash=?, hash=? WHERE id=?", (prev_hash, current, row[0]))
        prev_hash = current
        count += 1
    return count


def verify(db: sqlite3.Connection) -> dict[str, Any]:
    """Recompute the chain. Returns {'ok', 'count', 'head', 'first_bad_id', 'reason'}."""
    prev_hash = GENESIS
    count = 0
    rows = db.execute(f"SELECT {','.join(_FIELDS)}, prev_hash, hash FROM audit_events ORDER BY id")
    for row in rows:
        values = _as_dict(row)
        if row[-2] != prev_hash:
            return _result(False, count, prev_hash, values["id"], "prev_hash does not match preceding row")
        if row[-1] != link_hash(prev_hash, values):
            return _result(False, count, prev_hash, values["id"], "row content does not match its hash")
        prev_hash = row[-1]
        count += 1
    return _result(True, count, prev_hash, None, None)


def head(db: sqlite3.Connection) -> dict[str, Any]:
    """Current chain head and length, to record outside the database as an anchor."""
    row = db.execute("SELECT count(*), (SELECT hash FROM audit_events ORDER BY id DESC LIMIT 1) "
                     "FROM audit_events").fetchone()
    return {"count": row[0], "head": row[1] or GENESIS}


def _as_dict(row: sqlite3.Row | tuple[Any, ...]) -> dict[str, Any]:
    return dict(zip(_FIELDS, tuple(row)[: len(_FIELDS)], strict=True))


def _result(ok: bool, count: int, head_hash: str, bad: int | None, reason: str | None) -> dict[str, Any]:
    return {"ok": ok, "count": count, "head": head_hash, "first_bad_id": bad, "reason": reason}
