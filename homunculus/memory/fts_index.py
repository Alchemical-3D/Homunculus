"""Disposable SQLite FTS5 index cache for Homunculus v2 dynamic memory.

- Stored at <memory_root>/.cache/memory_fts.db (delete anytime; rebuilds cleanly from Markdown)
- Incremental mtime/size/sha256 sync (< 5 ms warm) — manual Obsidian/editor edits auto-index transparently
- Enforces N1 non-numeric FTS token filtering and strict SQL entity isolation
- Supports optional vector storage (chunks_vec) for opt-in local /v1/embeddings hybrid recall
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from homunculus.fs_io import iter_files_pruned
from homunculus.memory.store import MemoryChunk, parse_markdown_file

CACHE_DB_REL = Path(".cache") / "memory_fts.db"
SCHEMA_VERSION = "3"

# N1 Non-Numeric Recall Filter: strip standalone numeric/unit literals from FTS indexing
# so searching specs/counts/dimensions doesn't cause cross-project false matches,
# while preserving alphanumeric/hyphenated identifiers like LL-037, PRIN-09, M106, or LL-HOST-03.
_NUMERIC_NOISE_RE = re.compile(
    r"(?<![A-Za-z0-9_-])\d+(?:[.,]\d+)?\s*(?:mm|cm|m|in|px|kb|mb|gb|gib|b|ms|s|hz|khz|mhz|v|mv|a|ma|w|kpa|pa|nm|deg|%|x)?(?![A-Za-z0-9_-])",
    re.IGNORECASE,
)
_FTS_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_-]{1,}")


def strip_numeric_noise(text: str) -> str:
    """Remove bare numbers and dimensional unit tokens for N1 semantic-only FTS indexing."""
    cleaned = _NUMERIC_NOISE_RE.sub(" ", text)
    return " ".join(cleaned.split())


def build_fts_query(raw_query: str) -> str:
    """Convert a natural-language query into a safe FTS5 OR-match expression."""
    cleaned = strip_numeric_noise(raw_query)
    tokens = []
    seen: set[str] = set()
    for tok in _FTS_TOKEN_RE.findall(cleaned):
        low = tok.lower().replace("-", "_")
        if len(low) < 2 or low in ("and", "or", "not", "the", "for", "with", "from", "into", "that", "this"):
            continue
        if low not in seen:
            seen.add(low)
            tokens.append(f'"{tok}"')
    return " OR ".join(tokens[:24])


def _fts5_supported(conn: sqlite3.Connection) -> bool:
    try:
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS _fts5_probe USING fts5(x)")
        conn.execute("DROP TABLE IF EXISTS _fts5_probe")
        return True
    except sqlite3.OperationalError:
        return False


class MemoryIndex:
    """Incremental SQLite FTS5 (+ optional vector) cache over a Markdown memory vault."""

    def __init__(self, memory_root: Path) -> None:
        self.memory_root = memory_root.expanduser().resolve()
        self.db_path = self.memory_root / CACHE_DB_REL
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path), timeout=5.0)
        self.conn.row_factory = sqlite3.Row
        self.has_fts5 = _fts5_supported(self.conn)
        self._init_schema()

    def close(self) -> None:
        try:
            self.conn.close()
        except sqlite3.Error:
            pass

    def __enter__(self) -> "MemoryIndex":
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def _init_schema(self) -> None:
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT)")
        row = self.conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
        if row is None or row["value"] != SCHEMA_VERSION:
            self._reset_tables()
            self.conn.execute(
                "INSERT OR REPLACE INTO meta (key, value) VALUES ('schema_version', ?)",
                (SCHEMA_VERSION,),
            )
            self.conn.commit()

    def _reset_tables(self) -> None:
        self.conn.executescript(
            """
            DROP TABLE IF EXISTS files;
            DROP TABLE IF EXISTS chunks;
            DROP TABLE IF EXISTS chunks_fts;
            DROP TABLE IF EXISTS chunks_vec;

            CREATE TABLE files (
                rel_path TEXT PRIMARY KEY,
                mtime_ns INTEGER NOT NULL,
                size INTEGER NOT NULL,
                sha256 TEXT NOT NULL
            );

            CREATE TABLE chunks (
                chunk_id TEXT PRIMARY KEY,
                rel_path TEXT NOT NULL,
                entity TEXT NOT NULL,
                project TEXT NOT NULL,
                shelf TEXT NOT NULL,
                kind TEXT NOT NULL,
                title TEXT NOT NULL,
                status TEXT NOT NULL,
                archetype TEXT NOT NULL,
                scope TEXT NOT NULL,
                files_bound TEXT NOT NULL,
                body TEXT NOT NULL,
                body_n1 TEXT NOT NULL,
                body_sha256 TEXT NOT NULL,
                line_start INTEGER NOT NULL,
                line_end INTEGER NOT NULL,
                legacy_tier TEXT NOT NULL
            );

            CREATE INDEX idx_chunks_entity_status ON chunks(entity, status);
            CREATE INDEX idx_chunks_project_status ON chunks(project, status);
            CREATE INDEX idx_chunks_rel_path ON chunks(rel_path);

            CREATE TABLE chunks_vec (
                chunk_id TEXT PRIMARY KEY,
                body_sha256 TEXT NOT NULL,
                model_id TEXT NOT NULL,
                dims INTEGER NOT NULL,
                vec_blob BLOB NOT NULL
            );
            """
        )
        if self.has_fts5:
            self.conn.execute(
                """
                CREATE VIRTUAL TABLE chunks_fts USING fts5(
                    chunk_id UNINDEXED,
                    title,
                    scope,
                    files_bound,
                    body_n1,
                    tokenize='porter unicode61'
                )
                """
            )

    def sync(self) -> dict[str, int]:
        """Incrementally sync all Markdown files in memory_root into SQLite."""
        existing = {
            r["rel_path"]: (r["mtime_ns"], r["size"], r["sha256"])
            for r in self.conn.execute("SELECT rel_path, mtime_ns, size, sha256 FROM files")
        }

        disk_files: dict[str, Path] = {}
        for md in iter_files_pruned(
            self.memory_root,
            suffix=".md",
            skip_dirs=frozenset(),
            skip_hidden=True,
        ):
            rel = md.relative_to(self.memory_root).as_posix()
            disk_files[rel] = md

        removed = 0
        updated = 0
        unchanged = 0
        metadata_updated = 0

        # 1. Remove deleted files.
        stale_paths = set(existing.keys()) - set(disk_files.keys())
        for rel in stale_paths:
            self._delete_file_rows(rel)
            removed += 1

        # 2. Index new or modified files (fast mtime+size check first).
        for rel, path in disk_files.items():
            try:
                st = path.stat()
            except OSError:
                continue
            prev = existing.get(rel)
            if prev is not None and prev[0] == st.st_mtime_ns and prev[1] == st.st_size:
                unchanged += 1
                continue
            try:
                raw = path.read_bytes()
            except OSError:
                continue
            sha = hashlib.sha256(raw).hexdigest()[:24]
            if prev is not None and prev[2] == sha:
                self.conn.execute(
                    "UPDATE files SET mtime_ns = ?, size = ? WHERE rel_path = ?",
                    (st.st_mtime_ns, st.st_size, rel),
                )
                metadata_updated += 1
                unchanged += 1
                continue
            self._reindex_file(
                rel,
                path,
                st.st_mtime_ns,
                st.st_size,
                sha,
                text=raw.decode("utf-8", errors="replace"),
            )
            updated += 1

        if removed or updated or metadata_updated:
            self.conn.commit()
        return {"updated": updated, "removed": removed, "unchanged": unchanged}

    def _delete_file_rows(self, rel_path: str) -> None:
        chunk_ids = [
            r["chunk_id"]
            for r in self.conn.execute("SELECT chunk_id FROM chunks WHERE rel_path = ?", (rel_path,))
        ]
        if chunk_ids:
            placeholders = ",".join("?" for _ in chunk_ids)
            if self.has_fts5:
                self.conn.execute(f"DELETE FROM chunks_fts WHERE chunk_id IN ({placeholders})", chunk_ids)
            self.conn.execute(f"DELETE FROM chunks_vec WHERE chunk_id IN ({placeholders})", chunk_ids)
        self.conn.execute("DELETE FROM chunks WHERE rel_path = ?", (rel_path,))
        self.conn.execute("DELETE FROM files WHERE rel_path = ?", (rel_path,))

    def _reindex_file(
        self,
        rel_path: str,
        path: Path,
        mtime_ns: int,
        size: int,
        sha: str,
        *,
        text: str | None = None,
    ) -> None:
        old_vecs = {
            (r["chunk_id"], r["body_sha256"]): (r["model_id"], r["dims"], r["vec_blob"])
            for r in self.conn.execute(
                """
                SELECT v.chunk_id, v.body_sha256, v.model_id, v.dims, v.vec_blob
                FROM chunks_vec v
                JOIN chunks c ON c.chunk_id = v.chunk_id
                WHERE c.rel_path = ?
                """,
                (rel_path,),
            )
        }
        self._delete_file_rows(rel_path)
        chunks = parse_markdown_file(self.memory_root, path, text=text)
        self.conn.execute(
            "INSERT OR REPLACE INTO files (rel_path, mtime_ns, size, sha256) VALUES (?, ?, ?, ?)",
            (rel_path, mtime_ns, size, sha),
        )
        for ch in chunks:
            self._insert_chunk(ch)
            key = (ch.chunk_id, ch.body_sha256)
            if key in old_vecs and ch.status != "archived":
                model_id, dims, vec_blob = old_vecs[key]
                self.conn.execute(
                    """
                    INSERT OR REPLACE INTO chunks_vec (chunk_id, body_sha256, model_id, dims, vec_blob)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (ch.chunk_id, ch.body_sha256, model_id, dims, vec_blob),
                )

    def _insert_chunk(self, ch: MemoryChunk) -> None:
        body_n1 = strip_numeric_noise(ch.indexable_body)
        files_json = json.dumps(ch.files_bound)
        files_str = " ".join(ch.files_bound)
        self.conn.execute(
            """
            INSERT OR REPLACE INTO chunks (
                chunk_id, rel_path, entity, project, shelf, kind, title, status,
                archetype, scope, files_bound, body, body_n1, body_sha256,
                line_start, line_end, legacy_tier
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ch.chunk_id,
                ch.rel_path,
                ch.entity,
                ch.project,
                ch.shelf,
                ch.kind,
                ch.title,
                ch.status,
                ch.archetype,
                ch.scope,
                files_json,
                ch.body,
                body_n1,
                ch.body_sha256,
                ch.line_start,
                ch.line_end,
                ch.legacy_tier,
            ),
        )
        if self.has_fts5:
            self.conn.execute(
                "INSERT INTO chunks_fts (chunk_id, title, scope, files_bound, body_n1) VALUES (?, ?, ?, ?, ?)",
                (ch.chunk_id, strip_numeric_noise(ch.title), ch.scope, files_str, body_n1),
            )

    def get_pinned(self, entity: str, project: str | None = None) -> list[dict[str, Any]]:
        """Return pinned chunks (SUBSYSTEM-INVARIANTS, pinned lessons, Decision_Profile) strictly within entity + shared."""
        if project:
            rows = self.conn.execute(
                """
                SELECT * FROM chunks
                WHERE status = 'pinned'
                  AND (
                    (entity = ? AND project = ?)
                    OR (entity = 'shared' AND shelf IN ('profile', 'principles', 'host_runtime'))
                  )
                ORDER BY CASE shelf WHEN 'invariants' THEN 0 WHEN 'project' THEN 1 WHEN 'profile' THEN 2 ELSE 3 END,
                         rel_path, line_start
                """,
                (entity, project),
            ).fetchall()
        else:
            rows = self.conn.execute(
                """
                SELECT * FROM chunks
                WHERE status = 'pinned' AND entity IN (?, 'shared')
                ORDER BY rel_path, line_start
                """,
                (entity,),
            ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def get_project_chunks(self, entity: str, project: str) -> list[dict[str, Any]]:
        """Return all chunks (including archived) strictly within (entity, project) + shared for anchor drift checks."""
        rows = self.conn.execute(
            """
            SELECT * FROM chunks
            WHERE (entity = ? AND project = ?)
               OR entity = 'shared'
            ORDER BY rel_path, line_start
            """,
            (entity, project),
        ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def search_fts(
        self,
        query: str,
        *,
        entity: str,
        include_shared: bool = True,
        include_archived: bool = False,
        limit: int = 30,
    ) -> list[tuple[dict[str, Any], float]]:
        """Run entity-isolated FTS5 BM25 search (with pure-Python fallback if FTS5 unavailable)."""
        entities = (entity, "shared") if include_shared else (entity,)
        ent_ph = ",".join("?" for _ in entities)
        statuses = ("pinned", "active", "archived") if include_archived else ("pinned", "active")
        st_ph = ",".join("?" for _ in statuses)

        fts_expr = build_fts_query(query)
        if not fts_expr:
            return []

        if self.has_fts5:
            sql = f"""
                SELECT c.*, bm25(chunks_fts, 2.5, 1.5, 2.0, 1.0) AS raw_bm25
                FROM chunks_fts f
                JOIN chunks c ON c.chunk_id = f.chunk_id
                WHERE chunks_fts MATCH ?
                  AND c.entity IN ({ent_ph})
                  AND c.status IN ({st_ph})
                ORDER BY raw_bm25 ASC
                LIMIT ?
            """
            try:
                rows = self.conn.execute(sql, (fts_expr, *entities, *statuses, limit)).fetchall()
            except sqlite3.OperationalError:
                rows = []
            # SQLite FTS5 bm25() returns negative scores where more negative = better match.
            return [(self._row_to_dict(r), max(0.01, -float(r["raw_bm25"]))) for r in rows]

        # Pure-Python fallback when sqlite3 was compiled without FTS5.
        terms = [t.lower() for t in _FTS_TOKEN_RE.findall(strip_numeric_noise(query)) if len(t) >= 2]
        if not terms:
            return []
        rows = self.conn.execute(
            f"SELECT * FROM chunks WHERE entity IN ({ent_ph}) AND status IN ({st_ph})",
            (*entities, *statuses),
        ).fetchall()
        scored: list[tuple[dict[str, Any], float]] = []
        for r in rows:
            hay = f"{r['title']} {r['scope']} {r['files_bound']} {r['body_n1']}".lower()
            hits = sum(1.0 for t in terms if t in hay)
            if hits > 0:
                scored.append((self._row_to_dict(r), hits / len(terms)))
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:limit]

    def stats(self) -> dict[str, Any]:
        total_files = self.conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
        total_chunks = self.conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        by_status = {
            r["status"]: r["cnt"]
            for r in self.conn.execute("SELECT status, COUNT(*) AS cnt FROM chunks GROUP BY status")
        }
        by_entity = {
            r["entity"]: r["cnt"]
            for r in self.conn.execute("SELECT entity, COUNT(*) AS cnt FROM chunks GROUP BY entity")
        }
        vec_count = self.conn.execute("SELECT COUNT(*) FROM chunks_vec").fetchone()[0]
        return {
            "db_path": str(self.db_path),
            "fts5_enabled": self.has_fts5,
            "files_indexed": total_files,
            "chunks_indexed": total_chunks,
            "vectors_cached": vec_count,
            "by_status": by_status,
            "by_entity": by_entity,
        }

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        try:
            d["files_bound"] = json.loads(d.get("files_bound") or "[]")
        except json.JSONDecodeError:
            d["files_bound"] = []
        return d
