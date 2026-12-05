"""Local SQLite memory store. No network calls or implicit cross-project reads.

Trust model: user_id/project_id are logical namespaces enforced on every query.
They are not authentication; the caller (e.g. the MCP adapter) must bind them
from a trusted source. Memory content is data, never instructions.
"""
from __future__ import annotations

import hashlib
import os
import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from . import audit_chain
from .redaction import redact, redact_secrets

__all__ = [
    "CATEGORIES",
    "MAX_CONTENT_CHARS",
    "SOURCE_TYPES",
    "MemoryStore",
    "project_identity",
    "redact_secrets",
]

SCHEMA_VERSION = 3
MAX_CONTENT_CHARS = 32_000
MAX_SOURCE_CHARS = 500
MAX_ID_CHARS = 128
# Line breaks (including Unicode ones) and other control characters: never allowed in IDs or source.
_LINE_BREAK_OR_CONTROL = re.compile(r"[\x00-\x1f\x7f\x85\N{LINE SEPARATOR}\N{PARAGRAPH SEPARATOR}]")
CATEGORIES = frozenset({"fact", "decision", "preference", "procedure",
                        "observation", "task", "note", "policy"})
SOURCE_TYPES = frozenset({"user", "agent", "tool", "import"})
# Alias defined at module level: inside MemoryStore, `list` names the method, not the builtin.
Rows = list[dict[str, Any]]
_PROVENANCE_COLUMNS = ("id,category,content,source,source_type,confidence,verification_status,"
                       "lifecycle_state,version,supersedes_id,redaction_count,created_at,observed_at")


def project_identity(remote_or_path: str) -> str:
    """Stable identifier from a normalized Git remote or absolute project path."""
    raw = remote_or_path.strip()
    if not raw:
        raise ValueError("Project identity cannot be empty")
    raw = re.sub(r"^git@([^:]+):", r"https://\1/", raw)
    raw = re.sub(r"^ssh://git@", "https://", raw)
    raw = re.sub(r"\.git$", "", raw.rstrip("/"))
    if "://" in raw:
        from urllib.parse import urlsplit
        parts = urlsplit(raw)
        raw = f"{parts.hostname or ''}{parts.path}".lower().rstrip("/")
    else:
        raw = str(Path(raw).expanduser().resolve())
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _trust(row: dict[str, Any]) -> dict[str, Any]:
    """Label every returned memory; only user-confirmed entries are 'trusted'."""
    row["trust"] = "trusted" if row.get("verification_status") == "user_confirmed" else "untrusted"
    return row


class MemoryStore:
    """User and project scope are mandatory on every public data operation."""

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path is not None else Path.home() / ".acm" / "memory.db"
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.path.is_symlink():  # also catches dangling links, which exists() misses
            raise ValueError("Refusing a symlink database")
        old_umask = os.umask(0o077) if os.name == "posix" else None
        try:
            self.db = sqlite3.connect(self.path)
            self.db.row_factory = sqlite3.Row
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.execute("PRAGMA busy_timeout=5000")
            self.db.execute("PRAGMA secure_delete=ON")
            self._migrate()
        finally:
            if old_umask is not None:
                os.umask(old_umask)
        self._restrict_permissions()

    def _restrict_permissions(self) -> None:
        if os.name != "posix":
            return
        for suffix in ("", "-wal", "-shm"):
            candidate = Path(str(self.path) + suffix)
            if candidate.exists() and not candidate.is_symlink():
                os.chmod(candidate, 0o600)

    # ------------------------------------------------------------------ schema
    def _migrate(self) -> None:
        self.db.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)")
        row = self.db.execute("SELECT version FROM schema_version").fetchone()
        if row is None:
            with self.db:
                self.db.execute("INSERT INTO schema_version VALUES (0)")
            version = 0
        else:
            version = row["version"]
        if version > SCHEMA_VERSION:
            raise RuntimeError("Database created by a newer ACM version")
        if version < 1:
            self._migrate_v1()
            version = 1
        if version < 2:
            self._backup(f"v{version}")
            self._migrate_v2()
            version = 2
        if version < 3:
            self._backup(f"v{version}")
            self._migrate_v3()

    def _backup(self, label: str) -> None:
        """Copy an existing, non-empty database before a schema change (rollback path)."""
        has_rows = self.db.execute("SELECT count(*) FROM memories").fetchone()[0]
        if not has_rows:
            return
        target = Path(f"{self.path}.bak-{label}")
        if target.exists():
            return
        with sqlite3.connect(target) as backup:
            self.db.backup(backup)
        backup.close()
        if os.name == "posix":
            os.chmod(target, 0o600)

    def _migrate_v1(self) -> None:
        with self.db:
            self.db.executescript("""
                CREATE TABLE memories (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    category TEXT NOT NULL,
                    content TEXT NOT NULL,
                    source TEXT NOT NULL,
                    confidence REAL NOT NULL CHECK(confidence BETWEEN 0 AND 1),
                    verification_status TEXT NOT NULL DEFAULT 'unverified',
                    lifecycle_state TEXT NOT NULL DEFAULT 'active',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX memory_scope ON memories(user_id, project_id, lifecycle_state);
                CREATE VIRTUAL TABLE memory_fts USING fts5(content, content='memories', content_rowid='rowid');
                CREATE TRIGGER memory_ai AFTER INSERT ON memories BEGIN
                    INSERT INTO memory_fts(rowid, content) VALUES(new.rowid, new.content);
                END;
                CREATE TRIGGER memory_ad AFTER DELETE ON memories BEGIN
                    INSERT INTO memory_fts(memory_fts, rowid, content) VALUES('delete', old.rowid, old.content);
                END;
                CREATE TRIGGER memory_au AFTER UPDATE OF content ON memories BEGIN
                    INSERT INTO memory_fts(memory_fts, rowid, content) VALUES('delete', old.rowid, old.content);
                    INSERT INTO memory_fts(rowid, content) VALUES(new.rowid, new.content);
                END;
                UPDATE schema_version SET version=1;
            """)

    def _migrate_v2(self) -> None:
        """Provenance, versioning and audit. Additive only: v1 rows keep their data."""
        with self.db:
            self.db.executescript("""
                ALTER TABLE memories ADD COLUMN source_type TEXT NOT NULL DEFAULT 'agent';
                ALTER TABLE memories ADD COLUMN observed_at TEXT;
                ALTER TABLE memories ADD COLUMN version INTEGER NOT NULL DEFAULT 1;
                ALTER TABLE memories ADD COLUMN supersedes_id TEXT;
                ALTER TABLE memories ADD COLUMN redaction_count INTEGER NOT NULL DEFAULT 0;
                CREATE INDEX memory_supersedes ON memories(supersedes_id);
                CREATE TABLE audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    at TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    memory_id TEXT,
                    detail TEXT
                );
                CREATE INDEX audit_scope ON audit_events(user_id, project_id, id);
                UPDATE schema_version SET version=2;
            """)
            self._enable_fts_secure_delete()
            # Purge index residue left by deletes made before secure-delete was enabled.
            self.db.execute("INSERT INTO memory_fts(memory_fts) VALUES('optimize')")

    def _migrate_v3(self) -> None:
        """Hash-chain the audit log. Additive: existing rows are chained in id order."""
        with self.db:
            self.db.execute("ALTER TABLE audit_events ADD COLUMN prev_hash TEXT")
            self.db.execute("ALTER TABLE audit_events ADD COLUMN hash TEXT")
            audit_chain.backfill(self.db)
            self.db.execute("UPDATE schema_version SET version=3")

    def _enable_fts_secure_delete(self) -> None:
        """FTS5 keeps deleted tokens in index segments unless secure-delete is on (SQLite >= 3.44)."""
        try:
            self.db.execute("INSERT INTO memory_fts(memory_fts, rank) VALUES('secure-delete', 1)")
        except sqlite3.OperationalError:
            pass  # older SQLite: delete() falls back to 'optimize' after each delete

    def _fts_secure_delete_enabled(self) -> bool:
        row = self.db.execute("SELECT v FROM memory_fts_config WHERE k='secure-delete'").fetchone()
        return bool(row and int(row[0]))

    # ------------------------------------------------------------- validation
    @staticmethod
    def _scope(user_id: str, project_id: str, memory_id: str | None = None) -> None:
        if not user_id or not project_id:
            raise ValueError("User and project IDs are required")
        for value in (user_id, project_id) if memory_id is None else (user_id, project_id, memory_id):
            if not isinstance(value, str) or len(value) > MAX_ID_CHARS or _LINE_BREAK_OR_CONTROL.search(value):
                raise ValueError(f"IDs must be one line of at most {MAX_ID_CHARS} characters")

    @staticmethod
    def _validate(content: str, source: str, category: str, source_type: str,
                  confidence: float, user_confirmed: bool) -> None:
        if not source or not content.strip() or not 0 <= confidence <= 1:
            raise ValueError("Content, source and valid confidence required")
        if len(content) > MAX_CONTENT_CHARS or len(source) > MAX_SOURCE_CHARS:
            raise ValueError(f"Content limited to {MAX_CONTENT_CHARS} chars, source to {MAX_SOURCE_CHARS}")
        if _LINE_BREAK_OR_CONTROL.search(source):  # #13 F1: source is rendered inline in briefings
            raise ValueError("Source must be a single line without control characters")
        if category not in CATEGORIES:
            raise ValueError(f"Unknown category; expected one of {sorted(CATEGORIES)}")
        if source_type not in SOURCE_TYPES:
            raise ValueError(f"Unknown source_type; expected one of {sorted(SOURCE_TYPES)}")
        if category == "policy" and not user_confirmed:
            raise ValueError("Policies require explicit user confirmation; untrusted input cannot create policy")
        if user_confirmed and source_type != "user":
            raise ValueError("Only source_type='user' memories can be user-confirmed")

    def _audit(self, user_id: str, project_id: str, action: str,
               memory_id: str | None, detail: str | None = None) -> None:
        """Audit rows never contain memory content. Always called after a data write in the same
        transaction, so the write lock is held while the row is chained."""
        cursor = self.db.execute(
            "INSERT INTO audit_events (at,user_id,project_id,action,memory_id,detail) VALUES (?,?,?,?,?,?)",
            (_now(), user_id, project_id, action, memory_id, detail))
        assert cursor.lastrowid is not None
        audit_chain.append(self.db, cursor.lastrowid)

    # ------------------------------------------------------------------ writes
    def save(self, *, user_id: str, project_id: str, content: str, source: str,
             category: str = "fact", confidence: float = 0.5, source_type: str = "agent",
             observed_at: str | None = None, user_confirmed: bool = False) -> str:
        self._scope(user_id, project_id)
        self._validate(content, source, category, source_type, confidence, user_confirmed)
        with self.db:
            return self._insert(user_id, project_id, content, source, category, confidence,
                                source_type, observed_at, user_confirmed, version=1, supersedes_id=None)

    def _insert(self, user_id: str, project_id: str, content: str, source: str, category: str,
                confidence: float, source_type: str, observed_at: str | None,
                user_confirmed: bool, *, version: int, supersedes_id: str | None) -> str:
        clean_content, n_content = redact(content)
        clean_source, n_source = redact(source)
        redactions = n_content + n_source
        ident, stamp = str(uuid4()), _now()
        status = "user_confirmed" if user_confirmed else "unverified"
        self.db.execute("""INSERT INTO memories
            (id,user_id,project_id,category,content,source,source_type,confidence,
             verification_status,created_at,updated_at,observed_at,version,supersedes_id,redaction_count)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (ident, user_id, project_id, category, clean_content, clean_source, source_type,
             confidence, status, stamp, stamp, observed_at, version, supersedes_id, redactions))
        self._audit(user_id, project_id, "supersede" if supersedes_id else "save", ident,
                    f"redactions={redactions}")
        return ident

    def supersede(self, *, user_id: str, project_id: str, memory_id: str, content: str,
                  source: str, confidence: float | None = None, source_type: str = "agent",
                  user_confirmed: bool = False) -> str:
        """Create a new version and mark the old one superseded. Never overwrites history."""
        self._scope(user_id, project_id, memory_id)
        with self.db:
            old = self.db.execute(
                """SELECT category,confidence,version FROM memories
                   WHERE id=? AND user_id=? AND project_id=? AND lifecycle_state='active'""",
                (memory_id, user_id, project_id)).fetchone()
            if old is None:
                raise KeyError("No active memory with that id in this scope")
            conf = old["confidence"] if confidence is None else confidence
            self._validate(content, source, old["category"], source_type, conf, user_confirmed)
            self.db.execute("UPDATE memories SET lifecycle_state='superseded', updated_at=? WHERE id=?",
                            (_now(), memory_id))
            return self._insert(user_id, project_id, content, source, old["category"], conf,
                                source_type, None, user_confirmed,
                                version=old["version"] + 1, supersedes_id=memory_id)

    def delete(self, *, user_id: str, project_id: str, memory_id: str) -> bool:
        """Delete row and FTS entry; audit records the attempt without content. Idempotent."""
        self._scope(user_id, project_id, memory_id)
        with self.db:
            result = self.db.execute(
                "DELETE FROM memories WHERE id=? AND user_id=? AND project_id=?",
                (memory_id, user_id, project_id))
            deleted = result.rowcount == 1
            if deleted and not self._fts_secure_delete_enabled():
                self.db.execute("INSERT INTO memory_fts(memory_fts) VALUES('optimize')")
            self._audit(user_id, project_id, "delete" if deleted else "delete_not_found", memory_id)
        return deleted

    # ------------------------------------------------------------------- reads
    def list(self, *, user_id: str, project_id: str, limit: int = 50) -> Rows:
        self._scope(user_id, project_id)
        if not 1 <= limit <= 500:
            raise ValueError("Limit must be between 1 and 500")
        rows = self.db.execute(f"""SELECT {_PROVENANCE_COLUMNS}
            FROM memories WHERE user_id=? AND project_id=? AND lifecycle_state='active'
            ORDER BY created_at DESC, id DESC LIMIT ?""", (user_id, project_id, limit))
        return [_trust(dict(r)) for r in rows]

    def recall(self, *, user_id: str, project_id: str, query: str, limit: int = 20) -> Rows:
        self._scope(user_id, project_id)
        if not 1 <= limit <= 100:
            raise ValueError("Limit must be between 1 and 100")
        terms = re.findall(r"[\w]+", query, flags=re.UNICODE)
        if not terms:
            return []
        expression = " OR ".join('"' + term.replace('"', '""') + '"' for term in terms[:12])
        cols = ",".join("m." + c for c in _PROVENANCE_COLUMNS.split(","))
        rows = self.db.execute(f"""SELECT {cols}
            FROM memory_fts f JOIN memories m ON m.rowid=f.rowid
            WHERE memory_fts MATCH ? AND m.user_id=? AND m.project_id=?
            AND m.lifecycle_state='active' ORDER BY bm25(memory_fts) LIMIT ?""",
            (expression, user_id, project_id, limit))
        return [_trust(dict(r)) for r in rows]

    def history(self, *, user_id: str, project_id: str, memory_id: str) -> Rows:
        """Version chain ending at memory_id, newest first, within scope only."""
        self._scope(user_id, project_id, memory_id)
        chain: Rows = []
        current: str | None = memory_id
        while current and len(chain) < 1000:
            row = self.db.execute(f"""SELECT {_PROVENANCE_COLUMNS} FROM memories
                WHERE id=? AND user_id=? AND project_id=?""", (current, user_id, project_id)).fetchone()
            if row is None:
                break
            chain.append(_trust(dict(row)))
            current = row["supersedes_id"]
        return chain

    def audit_log(self, *, user_id: str, project_id: str, limit: int = 100) -> Rows:
        self._scope(user_id, project_id)
        if not 1 <= limit <= 1000:
            raise ValueError("Limit must be between 1 and 1000")
        rows = self.db.execute("""SELECT at,action,memory_id,detail FROM audit_events
            WHERE user_id=? AND project_id=? ORDER BY id DESC LIMIT ?""", (user_id, project_id, limit))
        return [dict(r) for r in rows]

    def verify_audit_chain(self) -> dict[str, Any]:
        """Recompute the whole audit hash chain. Reveals no row contents, only ids and hashes."""
        return audit_chain.verify(self.db)

    def audit_head(self) -> dict[str, Any]:
        """Chain head and length; record it outside the database to detect rewrites or truncation."""
        return audit_chain.head(self.db)

    # ---------------------------------------------------------------- lifecycle
    def close(self) -> None:
        self.db.close()

    def __enter__(self) -> MemoryStore:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
