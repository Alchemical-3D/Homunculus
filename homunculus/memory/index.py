"""Disposable SQLite FTS5 + packed float32 Nomic vector index under <memory_root>/.cache/index.db."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import threading
from pathlib import Path
from typing import Any

from homunculus.memory.embeddings import (
    DOC_PREFIX,
    EmbedConfig,
    cosine_similarity,
    embed_single,
    embed_texts,
    pack_vector,
    resolve_embed_config,
    unpack_vector,
)
from homunculus.memory.store import (
    ACTIVE_STATUSES,
    MemoryNote,
    ensure_safe_vault_path,
    scan_vault_notes,
)

INDEX_SCHEMA_VERSION = "2"
FTS_BOOLEAN_OPERATORS = frozenset({"AND", "OR", "NOT", "NEAR"})
FTS_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+")
YEAR_NOISE_RE = re.compile(r"^20[2-3]\d$")
_INDEX_LOCK = threading.RLock()


def index_db_path(vault_root: Path) -> Path:
    return ensure_safe_vault_path(vault_root, vault_root / ".cache" / "index.db")


def build_embed_text(
    title: str,
    tags: list[str] | tuple[str, ...],
    files: list[str] | tuple[str, ...],
    body: str,
) -> str:
    """Build deterministic semantic embedding text combining title, metadata, and body."""
    parts = [str(title or "").strip()]
    if tags:
        parts.append("tags: " + ", ".join(str(t) for t in tags))
    if files:
        parts.append("files: " + ", ".join(str(f) for f in files))
    parts.append(str(body or "").strip())
    return "\n".join(p for p in parts if p).strip()


def compute_embed_text(note: MemoryNote) -> str:
    return build_embed_text(note.title, note.tags, note.files, note.body)


def compute_embed_sha256(note: MemoryNote) -> str:
    return hashlib.sha256(compute_embed_text(note).encode("utf-8")).hexdigest()


def upsert_note_vector(
    vault_root: Path,
    note_id: str,
    embed_sha256: str,
    model_key: str,
    vec: list[float],
) -> None:
    """Store a single validated packed float32 vector in .cache/index.db."""
    with _INDEX_LOCK:
        conn = open_index_db(vault_root)
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO note_vectors(note_id, body_sha256, model_key, dim, vec)
                VALUES (?, ?, ?, ?, ?)
                """,
                (note_id, embed_sha256, model_key, len(vec), pack_vector(vec)),
            )
            conn.commit()
        finally:
            conn.close()


def _init_schema(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS notes (
            id TEXT PRIMARY KEY,
            rel_path TEXT UNIQUE NOT NULL,
            project TEXT NOT NULL,
            entity TEXT NOT NULL,
            compartment TEXT NOT NULL,
            type TEXT NOT NULL,
            status TEXT NOT NULL,
            title TEXT NOT NULL,
            files_json TEXT NOT NULL,
            tags_json TEXT NOT NULL,
            supersedes TEXT,
            superseded_by TEXT,
            created TEXT NOT NULL,
            updated TEXT NOT NULL,
            body TEXT NOT NULL,
            body_sha256 TEXT NOT NULL,
            embed_sha256 TEXT NOT NULL,
            mtime_ns INTEGER NOT NULL,
            size_bytes INTEGER NOT NULL
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(
            id UNINDEXED,
            title,
            tags,
            files,
            body,
            tokenize='porter unicode61'
        );
        CREATE TABLE IF NOT EXISTS note_vectors (
            note_id TEXT NOT NULL,
            body_sha256 TEXT NOT NULL,
            model_key TEXT NOT NULL,
            dim INTEGER NOT NULL,
            vec BLOB NOT NULL,
            PRIMARY KEY (note_id, model_key)
        );
        """
    )
    conn.execute(
        "INSERT OR REPLACE INTO meta(key, value) VALUES ('schema_version', ?)",
        (INDEX_SCHEMA_VERSION,),
    )


def _unlink_db_files(db_path: Path) -> None:
    for suffix in ("", "-wal", "-shm"):
        p = Path(str(db_path) + suffix)
        try:
            p.unlink(missing_ok=True)
        except OSError:
            pass


def open_index_db(vault_root: Path) -> sqlite3.Connection:
    """Open disposable .cache/index.db; auto-recreate cleanly if schema mismatch or DB corrupt."""
    with _INDEX_LOCK:
        db_path = index_db_path(vault_root)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(2):
            conn: sqlite3.Connection | None = None
            try:
                conn = sqlite3.connect(str(db_path), timeout=10.0)
                conn.row_factory = sqlite3.Row
                _init_schema(conn)
                row = conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
                if row is None or str(row["value"]) != INDEX_SCHEMA_VERSION:
                    conn.close()
                    conn = None
                    _unlink_db_files(db_path)
                    continue
                return conn
            except sqlite3.DatabaseError as exc:
                if conn is not None:
                    try:
                        conn.close()
                    except sqlite3.Error:
                        pass
                msg = str(exc).lower()
                is_transient_lock = isinstance(exc, sqlite3.OperationalError) and (
                    "locked" in msg or "busy" in msg
                )
                if attempt == 0:
                    if not is_transient_lock:
                        _unlink_db_files(db_path)
                    continue
                raise
        raise RuntimeError(f"Failed to initialize SQLite index at {db_path}")


def sync_fts(vault_root: Path) -> dict[str, Any]:
    """Incrementally sync Markdown vault notes into SQLite notes + notes_fts tables."""
    with _INDEX_LOCK:
        return _sync_fts_locked(vault_root)


def _sync_fts_locked(vault_root: Path) -> dict[str, Any]:
    notes, issues = scan_vault_notes(vault_root)
    conn = open_index_db(vault_root)
    added = 0
    updated = 0
    removed = 0
    try:
        existing_rows = conn.execute(
            "SELECT id, rel_path, project, entity, compartment, type, status, title, "
            "files_json, tags_json, supersedes, superseded_by, body_sha256, embed_sha256, mtime_ns, size_bytes "
            "FROM notes"
        ).fetchall()
        existing = {str(r["id"]): dict(r) for r in existing_rows}
        current_ids = {n.id for n in notes}

        stale_ids = [nid for nid in existing if nid not in current_ids]
        for nid in stale_ids:
            conn.execute("DELETE FROM notes WHERE id = ?", (nid,))
            conn.execute("DELETE FROM notes_fts WHERE id = ?", (nid,))
            conn.execute("DELETE FROM note_vectors WHERE note_id = ?", (nid,))
            removed += 1

        for note in notes:
            files_json = json.dumps(list(note.files), ensure_ascii=False)
            tags_json = json.dumps(list(note.tags), ensure_ascii=False)
            embed_sha = compute_embed_sha256(note)
            prev = existing.get(note.id)
            unchanged = (
                prev is not None
                and prev["rel_path"] == note.rel_path
                and prev["project"] == note.project
                and prev["entity"] == note.entity
                and prev["compartment"] == note.compartment
                and prev["type"] == note.type
                and prev["status"] == note.status
                and prev["title"] == note.title
                and prev["files_json"] == files_json
                and prev["tags_json"] == tags_json
                and prev["supersedes"] == note.supersedes
                and prev["superseded_by"] == note.superseded_by
                and prev["body_sha256"] == note.body_sha256
                and prev["embed_sha256"] == embed_sha
                and prev["mtime_ns"] == note.mtime_ns
                and prev["size_bytes"] == note.size_bytes
            )
            if unchanged:
                continue

            if prev is None:
                added += 1
            else:
                updated += 1
                # Evict stale vector only if embedded content changed.
                if prev["embed_sha256"] != embed_sha:
                    conn.execute("DELETE FROM note_vectors WHERE note_id = ?", (note.id,))

            # Guard against rel_path collision if a file was recreated with a new ID.
            conn.execute("DELETE FROM notes WHERE rel_path = ? AND id != ?", (note.rel_path, note.id))
            conn.execute(
                """
                INSERT OR REPLACE INTO notes(
                    id, rel_path, project, entity, compartment, type, status, title,
                    files_json, tags_json, supersedes, superseded_by, created, updated,
                    body, body_sha256, embed_sha256, mtime_ns, size_bytes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    note.id,
                    note.rel_path,
                    note.project,
                    note.entity,
                    note.compartment,
                    note.type,
                    note.status,
                    note.title,
                    files_json,
                    tags_json,
                    note.supersedes,
                    note.superseded_by,
                    note.created,
                    note.updated,
                    note.body,
                    note.body_sha256,
                    embed_sha,
                    note.mtime_ns,
                    note.size_bytes,
                ),
            )
            conn.execute("DELETE FROM notes_fts WHERE id = ?", (note.id,))
            conn.execute(
                "INSERT INTO notes_fts(id, title, tags, files, body) VALUES (?, ?, ?, ?, ?)",
                (note.id, note.title, " ".join(note.tags), " ".join(note.files), note.body),
            )

        conn.commit()
    finally:
        conn.close()

    return {
        "total_notes": len(notes),
        "added": added,
        "updated": updated,
        "removed": removed,
        "skipped_issues": issues,
    }


def sync_vectors(
    vault_root: Path,
    embed_cfg: EmbedConfig,
    *,
    allowed_entities: tuple[str, ...] | None = None,
    project: str | None = None,
    include_archived: bool = False,
) -> dict[str, Any]:
    """Selectively compute and cache Nomic vectors ONLY for missing/changed notes."""
    if not embed_cfg.enabled:
        return {"embedded": 0, "cached": 0, "failed": 0, "model_key": embed_cfg.model_key}

    conn = open_index_db(vault_root)
    try:
        where_clauses: list[str] = []
        params: list[Any] = []
        if not include_archived:
            where_clauses.append("n.status IN (?, ?)")
            params.extend(ACTIVE_STATUSES)
        if allowed_entities is not None:
            if not allowed_entities:
                return {"embedded": 0, "cached": 0, "failed": 0, "model_key": embed_cfg.model_key}
            placeholders = ",".join("?" for _ in allowed_entities)
            where_clauses.append(f"n.entity IN ({placeholders})")
            params.extend(allowed_entities)
        if project is not None:
            where_clauses.append("(n.project = ? OR n.project = '_global')")
            params.append(project)

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        rows = conn.execute(
            f"""
            SELECT n.id, n.title, n.files_json, n.tags_json, n.body, n.embed_sha256,
                   v.body_sha256 AS cached_sha, v.dim AS cached_dim, v.vec AS cached_vec
            FROM notes n
            LEFT JOIN note_vectors v
              ON v.note_id = n.id AND v.model_key = ?
            {where_sql}
            """,
            [embed_cfg.model_key, *params],
        ).fetchall()

        to_embed: list[tuple[str, str, str]] = []
        cached = 0
        for r in rows:
            cached_sha = r["cached_sha"]
            cached_dim = r["cached_dim"]
            cached_vec = r["cached_vec"]
            if (
                cached_sha == r["embed_sha256"]
                and isinstance(cached_dim, int)
                and cached_vec is not None
                and unpack_vector(cached_vec, cached_dim) is not None
            ):
                cached += 1
                continue
            files = json.loads(r["files_json"]) if r["files_json"] else []
            tags = json.loads(r["tags_json"]) if r["tags_json"] else []
            text = build_embed_text(str(r["title"] or ""), tags, files, str(r["body"] or ""))
            to_embed.append((str(r["id"]), str(r["embed_sha256"]), text))

        if not to_embed:
            return {"embedded": 0, "cached": cached, "failed": 0, "model_key": embed_cfg.model_key}

        vectors = embed_texts([t[2] for t in to_embed], embed_cfg, prefix=DOC_PREFIX)
        embedded = 0
        failed = 0
        for (nid, sha, _text), vec in zip(to_embed, vectors):
            if vec is None:
                failed += 1
                continue
            conn.execute(
                """
                INSERT OR REPLACE INTO note_vectors(note_id, body_sha256, model_key, dim, vec)
                VALUES (?, ?, ?, ?, ?)
                """,
                (nid, sha, embed_cfg.model_key, len(vec), pack_vector(vec)),
            )
            embedded += 1
        conn.commit()
    finally:
        conn.close()

    return {
        "embedded": embedded,
        "cached": cached,
        "failed": failed,
        "model_key": embed_cfg.model_key,
    }


def sanitize_fts5_query(raw_query: str) -> str:
    """Sanitize FTS5 operators and numeric noise into safe quoted OR query terms."""
    raw_tokens = FTS_TOKEN_RE.findall(str(raw_query or ""))
    if not raw_tokens:
        return ""
    lexical: list[str] = []
    numeric: list[str] = []
    seen: set[str] = set()
    for tok in raw_tokens:
        if tok in FTS_BOOLEAN_OPERATORS:
            continue
        low = tok.lower()
        if low in seen:
            continue
        if tok.isdigit():
            if len(tok) >= 3 and not YEAR_NOISE_RE.match(tok):
                numeric.append(tok)
                seen.add(low)
        else:
            if len(tok) >= 2:
                lexical.append(tok)
                seen.add(low)

    selected = lexical[:20]
    if lexical:
        # Keep only compact non-noise numbers alongside lexical words to avoid BM25 numeric spikes.
        selected.extend(numeric[:4])
    elif numeric:
        selected = numeric[:8]
    else:
        # Fallback if query consisted solely of operators or 1-char tokens.
        fallback = [t for t in raw_tokens if t not in FTS_BOOLEAN_OPERATORS]
        selected = fallback[:8]

    if not selected:
        return ""
    return " OR ".join(f'"{tok}"' for tok in selected)


def _build_scope_where(
    *,
    allowed_entities: tuple[str, ...],
    project: str | None,
    include_archived: bool,
    table_alias: str = "n",
) -> tuple[str, list[Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    if not allowed_entities:
        return "1 = 0", []
    ent_placeholders = ",".join("?" for _ in allowed_entities)
    clauses.append(f"{table_alias}.entity IN ({ent_placeholders})")
    params.extend(allowed_entities)
    if project is not None:
        clauses.append(f"({table_alias}.project = ? OR {table_alias}.project = '_global')")
        params.append(project)
    if not include_archived:
        clauses.append(f"{table_alias}.status IN (?, ?)")
        params.extend(ACTIVE_STATUSES)
    return " AND ".join(clauses), params


def fetch_scoped_notes(
    vault_root: Path,
    *,
    allowed_entities: tuple[str, ...],
    project: str | None = None,
    include_archived: bool = False,
) -> dict[str, dict[str, Any]]:
    """Load note metadata rows matching strict entity/project/status scope."""
    where_sql, params = _build_scope_where(
        allowed_entities=allowed_entities,
        project=project,
        include_archived=include_archived,
        table_alias="n",
    )
    conn = open_index_db(vault_root)
    try:
        rows = conn.execute(
            f"""
            SELECT n.id, n.rel_path, n.project, n.entity, n.compartment, n.type, n.status,
                   n.title, n.files_json, n.tags_json, n.supersedes, n.superseded_by,
                   n.created, n.updated, n.body, n.body_sha256, n.embed_sha256
            FROM notes n
            WHERE {where_sql}
            """,
            params,
        ).fetchall()
    finally:
        conn.close()

    out: dict[str, dict[str, Any]] = {}
    for r in rows:
        item = dict(r)
        item["files"] = json.loads(item.pop("files_json") or "[]")
        item["tags"] = json.loads(item.pop("tags_json") or "[]")
        out[str(item["id"])] = item
    return out


def fts_search(
    vault_root: Path,
    query: str,
    *,
    allowed_entities: tuple[str, ...],
    project: str | None = None,
    include_archived: bool = False,
    limit: int = 32,
) -> list[tuple[str, float]]:
    """Run sanitized SQLite FTS5 BM25 search strictly scoped by entity/project/status."""
    fts_q = sanitize_fts5_query(query)
    if not fts_q or not allowed_entities:
        return []
    where_sql, params = _build_scope_where(
        allowed_entities=allowed_entities,
        project=project,
        include_archived=include_archived,
        table_alias="n",
    )
    conn = open_index_db(vault_root)
    try:
        rows = conn.execute(
            f"""
            SELECT n.id, bm25(notes_fts, 4.0, 2.0, 2.5, 1.0) AS score
            FROM notes_fts
            JOIN notes n ON n.id = notes_fts.id
            WHERE notes_fts MATCH ? AND {where_sql}
            ORDER BY score ASC
            LIMIT ?
            """,
            [fts_q, *params, max(1, limit)],
        ).fetchall()
        return [(str(r["id"]), float(r["score"])) for r in rows]
    except sqlite3.OperationalError:
        return []
    finally:
        conn.close()


def vector_search(
    vault_root: Path,
    query_vec: list[float],
    model_key: str,
    *,
    allowed_entities: tuple[str, ...],
    project: str | None = None,
    include_archived: bool = False,
    min_similarity: float = 0.45,
    limit: int = 32,
) -> list[tuple[str, float]]:
    """Score cached Nomic vectors with corruption-safe unpack + strict entity/status filtering."""
    if not query_vec or not allowed_entities:
        return []
    q_dim = len(query_vec)
    where_sql, params = _build_scope_where(
        allowed_entities=allowed_entities,
        project=project,
        include_archived=include_archived,
        table_alias="n",
    )
    conn = open_index_db(vault_root)
    try:
        rows = conn.execute(
            f"""
            SELECT n.id, v.dim, v.vec
            FROM note_vectors v
            JOIN notes n ON n.id = v.note_id
            WHERE v.model_key = ? AND {where_sql}
            """,
            [model_key, *params],
        ).fetchall()
    finally:
        conn.close()

    scored: list[tuple[str, float]] = []
    for r in rows:
        dim = int(r["dim"] or 0)
        if dim != q_dim:
            continue
        vec = unpack_vector(r["vec"], dim)
        if vec is None:
            continue
        sim = cosine_similarity(query_vec, vec)
        if sim >= min_similarity:
            scored.append((str(r["id"]), sim))
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[: max(1, limit)]


def rebuild_index(vault_root: Path, *, embed_cfg: EmbedConfig | None = None) -> dict[str, Any]:
    """Delete and cleanly rebuild disposable .cache/index.db from Markdown sources."""
    db_path = index_db_path(vault_root)
    _unlink_db_files(db_path)
    fts_res = sync_fts(vault_root)
    cfg = embed_cfg or resolve_embed_config(start_dir=vault_root)
    vec_res: dict[str, Any] = {"embedded": 0, "cached": 0, "failed": 0, "mode": "fts5"}
    if cfg.enabled:
        probe = embed_single("rebuild index probe", cfg)
        if probe is not None:
            vec_sync = sync_vectors(vault_root, cfg, include_archived=True)
            vec_res = {**vec_sync, "mode": "nomic"}
        else:
            vec_res["mode"] = "fts5_fallback"
    return {
        "status": "ok",
        "db_path": str(db_path),
        "fts": fts_res,
        "vectors": vec_res,
    }


def get_index_stats(vault_root: Path, *, embed_cfg: EmbedConfig | None = None) -> dict[str, Any]:
    """Read-only index telemetry without mutating disk if index does not yet exist."""
    db_path = index_db_path(vault_root)
    cfg = embed_cfg or resolve_embed_config(start_dir=vault_root)
    if not db_path.is_file():
        return {
            "db_exists": False,
            "db_path": str(db_path),
            "indexed_notes": 0,
            "cached_vectors": 0,
            "model_key": cfg.model_key,
        }
    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(str(db_path), timeout=5.0)
        n_count = int(conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0])
        v_count = int(
            conn.execute("SELECT COUNT(*) FROM note_vectors WHERE model_key = ?", (cfg.model_key,)).fetchone()[0]
        )
        return {
            "db_exists": True,
            "db_path": str(db_path),
            "indexed_notes": n_count,
            "cached_vectors": v_count,
            "model_key": cfg.model_key,
        }
    except sqlite3.Error as exc:
        return {
            "db_exists": True,
            "db_path": str(db_path),
            "indexed_notes": 0,
            "cached_vectors": 0,
            "model_key": cfg.model_key,
            "error": str(exc),
        }
    finally:
        if conn is not None:
            conn.close()
