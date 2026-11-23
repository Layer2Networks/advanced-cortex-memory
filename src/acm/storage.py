"""Local SQLite memory store. No network calls or implicit cross-project reads."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

_SECRET_PATTERNS = (
    re.compile(r"(?i)\\b(?:password|passwd|api[_-]?key|access[_-]?token|secret)\\s*[:=]\\s*[^\\s,;]+"),
    re.compile(r"(?i)\\bBearer\\s+[A-Za-z0-9._~+/-]+"),
    re.compile(r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----[\\s\\S]*?-----END (?:[A-Z ]+ )?PRIVATE KEY-----"),
)

def redact_secrets(text: str) -> str:
    """Best-effort defense in depth; callers must not submit raw credentials."""
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub("[REDACTED]", text)
    return text

def project_identity(remote_or_path: str) -> str:
    """Stable identifier from a normalized Git remote or absolute project path."""
    raw = remote_or_path.strip()
    if not raw:
        raise ValueError("Project identity cannot be empty")
    raw = re.sub(r"^git@([^:]+):", r"https://\\1/", raw)
    raw = re.sub(r"^ssh://git@", "https://", raw)
    raw = re.sub(r"\\.git$", "", raw.rstrip("/"))
    if "://" in raw:
        from urllib.parse import urlsplit
        parts = urlsplit(raw)
        raw = f"{parts.hostname or ''}{parts.path}".lower().rstrip("/")
    else:
        raw = str(Path(raw).expanduser().resolve())
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

class MemoryStore:
    """User and project scope are mandatory on every public data operation."""

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path is not None else Path.home() / ".acm" / "memory.db"
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.path.exists() and self.path.is_symlink():
            raise ValueError("Refusing a symlink database")
        self.db = sqlite3.connect(self.path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA busy_timeout=5000")
        self._migrate()
        if os.name == "posix":
            os.chmod(self.path, 0o600)

    def _migrate(self) -> None:
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)")
            row = self.db.execute("SELECT version FROM schema_version").fetchone()
            if row is None:
                self.db.execute("INSERT INTO schema_version VALUES (0)")
                version = 0
            else:
                version = row["version"]
            if version > 1:
                raise RuntimeError("Database created by a newer ACM version")
            if version < 1:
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
                """)
                self.db.execute("UPDATE schema_version SET version=1")

    @staticmethod
    def _scope(user_id: str, project_id: str) -> None:
        if not user_id or not project_id:
            raise ValueError("User and project IDs are required")

    def save(self, *, user_id: str, project_id: str, content: str,
             source: str, category: str = "fact", confidence: float = 0.5) -> str:
        self._scope(user_id, project_id)
        if not source or not content.strip() or not 0 <= confidence <= 1:
            raise ValueError("Content, source and valid confidence required")
        ident, stamp = str(uuid4()), _now()
        with self.db:
            self.db.execute("""INSERT INTO memories
                (id,user_id,project_id,category,content,source,confidence,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                (ident,user_id,project_id,category,redact_secrets(content),
                 redact_secrets(source),confidence,stamp,stamp))
        return ident

    def list(self, *, user_id: str, project_id: str, limit: int = 50) -> list[dict[str, Any]]:
        self._scope(user_id, project_id)
        if not 1 <= limit <= 500:
            raise ValueError("Limit must be between 1 and 500")
        rows = self.db.execute("""SELECT id,category,content,source,confidence,verification_status,created_at
            FROM memories WHERE user_id=? AND project_id=? AND lifecycle_state='active'
            ORDER BY created_at DESC, id DESC LIMIT ?""", (user_id,project_id,limit))
        return [dict(r) for r in rows]

    def recall(self, *, user_id: str, project_id: str, query: str, limit: int = 20) -> list[dict[str, Any]]:
        self._scope(user_id, project_id)
        if not 1 <= limit <= 100:
            raise ValueError("Limit must be between 1 and 100")
        terms = re.findall(r"[\\w]+", query, flags=re.UNICODE)
        if not terms:
            return []
        expression = " OR ".join('"' + term.replace('"', '""') + '"' for term in terms[:12])
        rows = self.db.execute("""SELECT m.id,m.category,m.content,m.source,m.confidence
            FROM memory_fts f JOIN memories m ON m.rowid=f.rowid
            WHERE memory_fts MATCH ? AND m.user_id=? AND m.project_id=?
            AND m.lifecycle_state='active' ORDER BY bm25(memory_fts) LIMIT ?""",
            (expression,user_id,project_id,limit))
        return [dict(r) for r in rows]

    def delete(self, *, user_id: str, project_id: str, memory_id: str) -> bool:
        self._scope(user_id, project_id)
        with self.db:
            result = self.db.execute(
                "DELETE FROM memories WHERE id=? AND user_id=? AND project_id=?",
                (memory_id,user_id,project_id))
        return result.rowcount == 1

    def close(self) -> None:
        self.db.close()

    def __enter__(self) -> "MemoryStore":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
