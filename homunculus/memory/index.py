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
    ReferenceSheet,
    ensure_safe_vault_path,
    scan_reference_sheets,
    scan_vault_notes,
)

INDEX_SCHEMA_VERSION = "3"
FTS_BOOLEAN_OPERATORS = frozenset({"AND", "OR", "NOT", "NEAR"})
FTS_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+")
YEAR_NOISE_RE = re.compile(r"^20[2-3]\d$")
_INDEX_LOCK = threading.RLock()


def index_db_path(vault_root: Path) -> Path:
    return ensure_safe_vault_path(vault_root, vault_root / ".cache" / "index.db")


def _build_embed_text(
    title: str,
    tags: list[str] | tuple[str, ...],
    files: list[str] | tuple[str, ...],
    body: str,
    *,
    source_file: str = "",
) -> str:
    parts = [str(title or "").strip()]
    if source_file:
        parts.append("source: " + str(source_file).strip())
    if tags:
        parts.append("tags: " + ", ".join(str(t) for t in tags))
    if files:
        parts.append("files: " + ", ".join(str(f) for f in files))
    parts.append(str(body or "").strip())
    return "\n".join(p for p in parts if p).strip()


def build_embed_text(
    title: str,
    tags: list[str] | tuple[str, ...],
    files: list[str] | tuple[str, ...],
    body: str,
) -> str:
    """Build deterministic semantic embedding text combining title, metadata, and body."""
    return _build_embed_text(title, tags, files, body)


def compute_embed_text(note: MemoryNote) -> str:
    return build_embed_text(note.title, note.tags, note.files, note.body)


def compute_embed_sha256(note: MemoryNote) -> str:
    return hashlib.sha256(compute_embed_text(note).encode("utf-8")).hexdigest()


def build_ref_embed_text(
    title: str,
    tags: list[str] | tuple[str, ...],
    files: list[str] | tuple[str, ...],
    source_file: str,
    body: str,
) -> str:
    """Build deterministic semantic embedding text for a distilled reference sheet."""
    return _build_embed_text(title, tags, files, body, source_file=source_file)


def compute_ref_embed_text(sheet: ReferenceSheet) -> str:
    return build_ref_embed_text(sheet.title, sheet.tags, sheet.files, sheet.source_file, sheet.body)


def compute_ref_embed_sha256(sheet: ReferenceSheet) -> str:
    return hashlib.sha256(compute_ref_embed_text(sheet).encode("utf-8")).hexdigest()


def _upsert_item_vector(
    vault_root: Path,
    *,
    is_ref: bool,
    item_id: str,
    embed_sha256: str,
    model_key: str,
    vec: list[float],
) -> None:
    vec_table = "ref_sheet_vectors" if is_ref else "note_vectors"
    id_col = "ref_id" if is_ref else "note_id"
    with _INDEX_LOCK:
        conn = open_index_db(vault_root)
        try:
            conn.execute(
                f"INSERT OR REPLACE INTO {vec_table}({id_col}, body_sha256, model_key, dim, vec) VALUES (?, ?, ?, ?, ?)",
                (item_id, embed_sha256, model_key, len(vec), pack_vector(vec)),
            )
            conn.commit()
        finally:
            conn.close()


def upsert_ref_vector(
    vault_root: Path,
    ref_id: str,
    embed_sha256: str,
    model_key: str,
    vec: list[float],
) -> None:
    """Store a single validated packed float32 reference vector in .cache/index.db."""
    _upsert_item_vector(vault_root, is_ref=True, item_id=ref_id, embed_sha256=embed_sha256, model_key=model_key, vec=vec)


def upsert_note_vector(
    vault_root: Path,
    note_id: str,
    embed_sha256: str,
    model_key: str,
    vec: list[float],
) -> None:
    """Store a single validated packed float32 vector in .cache/index.db."""
    _upsert_item_vector(vault_root, is_ref=False, item_id=note_id, embed_sha256=embed_sha256, model_key=model_key, vec=vec)


def _init_schema(conn: sqlite3.Connection, *, busy_timeout_ms: int = 5000) -> None:
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute(f"PRAGMA busy_timeout={max(50, int(busy_timeout_ms))}")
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
        CREATE TABLE IF NOT EXISTS ref_sheets (
            id TEXT PRIMARY KEY,
            rel_path TEXT UNIQUE NOT NULL,
            project TEXT NOT NULL,
            entity TEXT NOT NULL,
            compartment TEXT NOT NULL,
            status TEXT NOT NULL,
            title TEXT NOT NULL,
            source_file TEXT NOT NULL,
            source_sha256 TEXT NOT NULL,
            source_pages TEXT,
            files_json TEXT NOT NULL,
            tags_json TEXT NOT NULL,
            vrf_receipt TEXT,
            created TEXT NOT NULL,
            updated TEXT NOT NULL,
            body TEXT NOT NULL,
            body_sha256 TEXT NOT NULL,
            embed_sha256 TEXT NOT NULL,
            mtime_ns INTEGER NOT NULL,
            size_bytes INTEGER NOT NULL
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS ref_sheets_fts USING fts5(
            id UNINDEXED,
            title,
            tags,
            files,
            source_file,
            body,
            tokenize='porter unicode61'
        );
        CREATE TABLE IF NOT EXISTS ref_sheet_vectors (
            ref_id TEXT NOT NULL,
            body_sha256 TEXT NOT NULL,
            model_key TEXT NOT NULL,
            dim INTEGER NOT NULL,
            vec BLOB NOT NULL,
            PRIMARY KEY (ref_id, model_key)
        );
        CREATE TABLE IF NOT EXISTS staged_candidates (
            id TEXT PRIMARY KEY,
            project TEXT NOT NULL,
            entity TEXT NOT NULL,
            provenance_key TEXT NOT NULL,
            provenance_keys_json TEXT NOT NULL DEFAULT '[]',
            origin TEXT NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            note_type TEXT NOT NULL,
            files_json TEXT NOT NULL,
            tags_json TEXT NOT NULL,
            proof_count INTEGER NOT NULL DEFAULT 1,
            created_ts REAL NOT NULL,
            expires_ts REAL NOT NULL,
            UNIQUE(project, entity, provenance_key)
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


def open_index_db(vault_root: Path, *, busy_timeout_ms: int = 5000) -> sqlite3.Connection:
    """Open disposable .cache/index.db; auto-recreate cleanly if schema mismatch or DB corrupt."""
    eff_timeout_ms = max(50, int(busy_timeout_ms))
    connect_timeout_s = max(0.1, eff_timeout_ms / 1000.0)
    with _INDEX_LOCK:
        db_path = index_db_path(vault_root)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(2):
            conn: sqlite3.Connection | None = None
            try:
                existed = db_path.is_file() and db_path.stat().st_size > 0
                conn = sqlite3.connect(str(db_path), timeout=connect_timeout_s)
                conn.row_factory = sqlite3.Row
                conn.execute(f"PRAGMA busy_timeout={eff_timeout_ms}")
                if existed:
                    meta_tbl = conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table' AND name='meta'"
                    ).fetchone()
                    cur_ver = (
                        conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
                        if meta_tbl is not None
                        else None
                    )
                    if cur_ver is None or str(cur_ver["value"]) != INDEX_SCHEMA_VERSION:
                        conn.close()
                        conn = None
                        _unlink_db_files(db_path)
                        continue
                _init_schema(conn, busy_timeout_ms=eff_timeout_ms)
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
                if attempt == 0 and not (is_transient_lock and eff_timeout_ms <= 1000):
                    if not is_transient_lock:
                        _unlink_db_files(db_path)
                    continue
                raise
        raise RuntimeError(f"Failed to initialize SQLite index at {db_path}")


_TABLE_SPECS: dict[bool, dict[str, Any]] = {
    False: {
        "table": "notes",
        "fts_table": "notes_fts",
        "vec_table": "note_vectors",
        "vec_id_col": "note_id",
        "total_key": "total_notes",
        "compare_cols": (
            "rel_path", "project", "entity", "compartment", "type", "status", "title",
            "files_json", "tags_json", "supersedes", "superseded_by",
            "body_sha256", "embed_sha256", "mtime_ns", "size_bytes",
        ),
        "insert_cols": (
            "id", "rel_path", "project", "entity", "compartment", "type", "status", "title",
            "files_json", "tags_json", "supersedes", "superseded_by", "created", "updated",
            "body", "body_sha256", "embed_sha256", "mtime_ns", "size_bytes",
        ),
        "fts_cols": ("id", "title", "tags", "files", "body"),
        "fetch_cols": (
            "id", "rel_path", "project", "entity", "compartment", "type", "status",
            "title", "files_json", "tags_json", "supersedes", "superseded_by",
            "created", "updated", "body", "body_sha256", "embed_sha256",
        ),
        "bm25_sql": "bm25(notes_fts, 4.0, 2.0, 2.5, 1.0)",
    },
    True: {
        "table": "ref_sheets",
        "fts_table": "ref_sheets_fts",
        "vec_table": "ref_sheet_vectors",
        "vec_id_col": "ref_id",
        "total_key": "total_references",
        "compare_cols": (
            "rel_path", "project", "entity", "compartment", "status", "title",
            "source_file", "source_sha256", "source_pages", "files_json", "tags_json",
            "vrf_receipt", "body_sha256", "embed_sha256", "mtime_ns", "size_bytes",
        ),
        "insert_cols": (
            "id", "rel_path", "project", "entity", "compartment", "status", "title",
            "source_file", "source_sha256", "source_pages", "files_json", "tags_json",
            "vrf_receipt", "created", "updated", "body", "body_sha256", "embed_sha256",
            "mtime_ns", "size_bytes",
        ),
        "fts_cols": ("id", "title", "tags", "files", "source_file", "body"),
        "fetch_cols": (
            "id", "rel_path", "project", "entity", "compartment", "status",
            "title", "source_file", "source_sha256", "source_pages",
            "files_json", "tags_json", "vrf_receipt", "created", "updated",
            "body", "body_sha256", "embed_sha256",
        ),
        "bm25_sql": "bm25(ref_sheets_fts, 0.0, 4.0, 2.0, 2.5, 2.0, 1.0)",
    },
}


def _sync_items_locked(vault_root: Path, *, is_ref: bool) -> dict[str, Any]:
    spec = _TABLE_SPECS[is_ref]
    table, fts_table, vec_table, vec_id_col = (
        spec["table"], spec["fts_table"], spec["vec_table"], spec["vec_id_col"]
    )
    items: list[Any]
    items, issues = scan_reference_sheets(vault_root) if is_ref else scan_vault_notes(vault_root)
    conn = open_index_db(vault_root)
    added = updated = removed = 0
    try:
        sel_cols = ", ".join(("id", *spec["compare_cols"]))
        existing = {str(r["id"]): dict(r) for r in conn.execute(f"SELECT {sel_cols} FROM {table}").fetchall()}
        current_ids = {item.id for item in items}

        for stale_id in [cid for cid in existing if cid not in current_ids]:
            conn.execute(f"DELETE FROM {table} WHERE id = ?", (stale_id,))
            conn.execute(f"DELETE FROM {fts_table} WHERE id = ?", (stale_id,))
            conn.execute(f"DELETE FROM {vec_table} WHERE {vec_id_col} = ?", (stale_id,))
            removed += 1

        insert_cols = spec["insert_cols"]
        insert_sql = f"INSERT OR REPLACE INTO {table}({', '.join(insert_cols)}) VALUES ({', '.join('?' for _ in insert_cols)})"
        fts_cols = spec["fts_cols"]
        fts_sql = f"INSERT INTO {fts_table}({', '.join(fts_cols)}) VALUES ({', '.join('?' for _ in fts_cols)})"

        for item in items:
            files_json = json.dumps(list(item.files), ensure_ascii=False)
            tags_json = json.dumps(list(item.tags), ensure_ascii=False)
            embed_sha = compute_ref_embed_sha256(item) if is_ref else compute_embed_sha256(item)
            row_map: dict[str, Any] = {
                "id": item.id, "rel_path": item.rel_path, "project": item.project, "entity": item.entity,
                "compartment": item.compartment, "status": item.status, "title": item.title,
                "files_json": files_json, "tags_json": tags_json, "created": item.created,
                "updated": item.updated, "body": item.body, "body_sha256": item.body_sha256,
                "embed_sha256": embed_sha, "mtime_ns": item.mtime_ns, "size_bytes": item.size_bytes,
            }
            if is_ref:
                row_map.update(
                    source_file=item.source_file, source_sha256=item.source_sha256,
                    source_pages=item.source_pages, vrf_receipt=item.vrf_receipt,
                )
            else:
                row_map.update(type=item.type, supersedes=item.supersedes, superseded_by=item.superseded_by)

            prev = existing.get(item.id)
            if prev is not None and all(prev[c] == row_map[c] for c in spec["compare_cols"]):
                continue
            if prev is None:
                added += 1
            else:
                updated += 1
                if prev["embed_sha256"] != embed_sha:
                    conn.execute(f"DELETE FROM {vec_table} WHERE {vec_id_col} = ?", (item.id,))

            conn.execute(f"DELETE FROM {table} WHERE rel_path = ? AND id != ?", (item.rel_path, item.id))
            conn.execute(insert_sql, tuple(row_map[c] for c in insert_cols))
            conn.execute(f"DELETE FROM {fts_table} WHERE id = ?", (item.id,))
            fts_vals = (
                (item.id, item.title, " ".join(item.tags), " ".join(item.files), item.source_file, item.body)
                if is_ref
                else (item.id, item.title, " ".join(item.tags), " ".join(item.files), item.body)
            )
            conn.execute(fts_sql, fts_vals)
        conn.commit()
    finally:
        conn.close()

    return {spec["total_key"]: len(items), "added": added, "updated": updated, "removed": removed, "skipped_issues": issues}


def sync_fts(vault_root: Path) -> dict[str, Any]:
    """Incrementally sync Markdown vault notes into SQLite notes + notes_fts tables."""
    with _INDEX_LOCK:
        return _sync_items_locked(vault_root, is_ref=False)


def sync_ref_fts(vault_root: Path) -> dict[str, Any]:
    """Incrementally sync distilled Markdown reference sheets into ref_sheets + ref_sheets_fts."""
    with _INDEX_LOCK:
        return _sync_items_locked(vault_root, is_ref=True)


def _sync_item_vectors(
    vault_root: Path,
    embed_cfg: EmbedConfig,
    *,
    is_ref: bool,
    allowed_entities: tuple[str, ...] | None = None,
    project: str | None = None,
    include_archived: bool = False,
) -> dict[str, Any]:
    if not embed_cfg.enabled:
        return {"embedded": 0, "cached": 0, "failed": 0, "model_key": embed_cfg.model_key}
    spec = _TABLE_SPECS[is_ref]
    table, vec_table, vec_id_col = spec["table"], spec["vec_table"], spec["vec_id_col"]
    extra_sel = "t.source_file, " if is_ref else ""

    conn = open_index_db(vault_root)
    try:
        where_clauses: list[str] = []
        params: list[Any] = []
        if not include_archived:
            where_clauses.append("t.status IN (?, ?)")
            params.extend(ACTIVE_STATUSES)
        if allowed_entities is not None:
            if not allowed_entities:
                return {"embedded": 0, "cached": 0, "failed": 0, "model_key": embed_cfg.model_key}
            where_clauses.append(f"t.entity IN ({','.join('?' for _ in allowed_entities)})")
            params.extend(allowed_entities)
        if project is not None:
            where_clauses.append("(t.project = ? OR t.project = '_global')")
            params.append(project)

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        rows = conn.execute(
            f"""
            SELECT t.id, t.title, {extra_sel}t.files_json, t.tags_json, t.body, t.embed_sha256,
                   v.body_sha256 AS cached_sha, v.dim AS cached_dim, v.vec AS cached_vec
            FROM {table} t
            LEFT JOIN {vec_table} v
              ON v.{vec_id_col} = t.id AND v.model_key = ?
            {where_sql}
            """,
            [embed_cfg.model_key, *params],
        ).fetchall()

        to_embed: list[tuple[str, str, str]] = []
        cached = 0
        for r in rows:
            if (
                r["cached_sha"] == r["embed_sha256"]
                and isinstance(r["cached_dim"], int)
                and r["cached_vec"] is not None
                and unpack_vector(r["cached_vec"], r["cached_dim"]) is not None
            ):
                cached += 1
                continue
            files = json.loads(r["files_json"]) if r["files_json"] else []
            tags = json.loads(r["tags_json"]) if r["tags_json"] else []
            src = str(r["source_file"] or "") if is_ref else ""
            text = _build_embed_text(str(r["title"] or ""), tags, files, str(r["body"] or ""), source_file=src)
            to_embed.append((str(r["id"]), str(r["embed_sha256"]), text))

        if not to_embed:
            return {"embedded": 0, "cached": cached, "failed": 0, "model_key": embed_cfg.model_key}

        vectors = embed_texts([t[2] for t in to_embed], embed_cfg, prefix=DOC_PREFIX)
        embedded = failed = 0
        for (item_id, sha, _text), vec in zip(to_embed, vectors):
            if vec is None:
                failed += 1
                continue
            conn.execute(
                f"INSERT OR REPLACE INTO {vec_table}({vec_id_col}, body_sha256, model_key, dim, vec) VALUES (?, ?, ?, ?, ?)",
                (item_id, sha, embed_cfg.model_key, len(vec), pack_vector(vec)),
            )
            embedded += 1
        conn.commit()
    finally:
        conn.close()

    return {"embedded": embedded, "cached": cached, "failed": failed, "model_key": embed_cfg.model_key}


def sync_vectors(
    vault_root: Path,
    embed_cfg: EmbedConfig,
    *,
    allowed_entities: tuple[str, ...] | None = None,
    project: str | None = None,
    include_archived: bool = False,
) -> dict[str, Any]:
    """Selectively compute and cache Nomic vectors ONLY for missing/changed notes."""
    return _sync_item_vectors(
        vault_root, embed_cfg, is_ref=False,
        allowed_entities=allowed_entities, project=project, include_archived=include_archived,
    )


def sync_ref_vectors(
    vault_root: Path,
    embed_cfg: EmbedConfig,
    *,
    allowed_entities: tuple[str, ...] | None = None,
    project: str | None = None,
    include_archived: bool = False,
) -> dict[str, Any]:
    """Selectively compute and cache Nomic vectors ONLY for missing/changed reference sheets."""
    return _sync_item_vectors(
        vault_root, embed_cfg, is_ref=True,
        allowed_entities=allowed_entities, project=project, include_archived=include_archived,
    )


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


def _fetch_scoped_items(
    vault_root: Path,
    *,
    is_ref: bool,
    allowed_entities: tuple[str, ...],
    project: str | None = None,
    include_archived: bool = False,
) -> dict[str, dict[str, Any]]:
    spec = _TABLE_SPECS[is_ref]
    where_sql, params = _build_scope_where(
        allowed_entities=allowed_entities, project=project, include_archived=include_archived, table_alias="t",
    )
    cols_sql = ", ".join(f"t.{c}" for c in spec["fetch_cols"])
    conn = open_index_db(vault_root)
    try:
        rows = conn.execute(f"SELECT {cols_sql} FROM {spec['table']} t WHERE {where_sql}", params).fetchall()
    finally:
        conn.close()

    out: dict[str, dict[str, Any]] = {}
    for r in rows:
        item = dict(r)
        if is_ref:
            item["type"] = "reference"
        item["files"] = json.loads(item.pop("files_json") or "[]")
        item["tags"] = json.loads(item.pop("tags_json") or "[]")
        out[str(item["id"])] = item
    return out


def fetch_scoped_notes(
    vault_root: Path,
    *,
    allowed_entities: tuple[str, ...],
    project: str | None = None,
    include_archived: bool = False,
) -> dict[str, dict[str, Any]]:
    """Load note metadata rows matching strict entity/project/status scope."""
    return _fetch_scoped_items(
        vault_root, is_ref=False, allowed_entities=allowed_entities, project=project, include_archived=include_archived,
    )


def fetch_scoped_ref_sheets(
    vault_root: Path,
    *,
    allowed_entities: tuple[str, ...],
    project: str | None = None,
    include_archived: bool = False,
) -> dict[str, dict[str, Any]]:
    """Load reference sheet rows matching strict entity/project/status scope."""
    return _fetch_scoped_items(
        vault_root, is_ref=True, allowed_entities=allowed_entities, project=project, include_archived=include_archived,
    )


def _fts_search_items(
    vault_root: Path,
    query: str,
    *,
    is_ref: bool,
    allowed_entities: tuple[str, ...],
    project: str | None = None,
    include_archived: bool = False,
    limit: int = 32,
) -> list[tuple[str, float]]:
    fts_q = sanitize_fts5_query(query)
    if not fts_q or not allowed_entities:
        return []
    spec = _TABLE_SPECS[is_ref]
    where_sql, params = _build_scope_where(
        allowed_entities=allowed_entities, project=project, include_archived=include_archived, table_alias="t",
    )
    conn = open_index_db(vault_root)
    try:
        rows = conn.execute(
            f"""
            SELECT t.id, {spec['bm25_sql']} AS score
            FROM {spec['fts_table']}
            JOIN {spec['table']} t ON t.id = {spec['fts_table']}.id
            WHERE {spec['fts_table']} MATCH ? AND {where_sql}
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
    return _fts_search_items(
        vault_root, query, is_ref=False, allowed_entities=allowed_entities,
        project=project, include_archived=include_archived, limit=limit,
    )


def ref_fts_search(
    vault_root: Path,
    query: str,
    *,
    allowed_entities: tuple[str, ...],
    project: str | None = None,
    include_archived: bool = False,
    limit: int = 32,
) -> list[tuple[str, float]]:
    """Run sanitized SQLite FTS5 BM25 search over ref_sheets scoped by entity/project/status."""
    return _fts_search_items(
        vault_root, query, is_ref=True, allowed_entities=allowed_entities,
        project=project, include_archived=include_archived, limit=limit,
    )


def _vector_search_items(
    vault_root: Path,
    query_vec: list[float],
    model_key: str,
    *,
    is_ref: bool,
    allowed_entities: tuple[str, ...],
    project: str | None = None,
    include_archived: bool = False,
    min_similarity: float = 0.45,
    limit: int = 32,
) -> list[tuple[str, float]]:
    if not query_vec or not allowed_entities:
        return []
    spec = _TABLE_SPECS[is_ref]
    q_dim = len(query_vec)
    where_sql, params = _build_scope_where(
        allowed_entities=allowed_entities, project=project, include_archived=include_archived, table_alias="t",
    )
    conn = open_index_db(vault_root)
    try:
        rows = conn.execute(
            f"""
            SELECT t.id, v.dim, v.vec
            FROM {spec['vec_table']} v
            JOIN {spec['table']} t ON t.id = v.{spec['vec_id_col']}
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
    return _vector_search_items(
        vault_root, query_vec, model_key, is_ref=False, allowed_entities=allowed_entities,
        project=project, include_archived=include_archived, min_similarity=min_similarity, limit=limit,
    )


def ref_vector_search(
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
    """Score cached reference sheet vectors with corruption-safe unpack and entity/status filtering."""
    return _vector_search_items(
        vault_root, query_vec, model_key, is_ref=True, allowed_entities=allowed_entities,
        project=project, include_archived=include_archived, min_similarity=min_similarity, limit=limit,
    )


def find_ref_by_source(
    vault_root: Path,
    project: str,
    source_sha256: str | None,
    source_file: str | None,
    *,
    body_sha256: str | None = None,
) -> tuple[str | None, str | None]:
    """Read SHA-256 and source_file dedup truth directly from ref_sheets synced from canonical Markdown."""
    clean_sha = str(source_sha256 or "").strip().lower()
    clean_src = str(source_file or "").strip()
    exact_rel: str | None = None
    prior_rel: str | None = None
    conn = open_index_db(vault_root)
    try:
        if clean_sha:
            row = conn.execute(
                """
                SELECT rel_path FROM ref_sheets
                WHERE project = ? AND status IN (?, ?) AND source_sha256 = ?
                ORDER BY updated DESC LIMIT 1
                """,
                (project, *ACTIVE_STATUSES, clean_sha),
            ).fetchone()
            if row is not None:
                exact_rel = str(row["rel_path"])
        if clean_src:
            rows = conn.execute(
                """
                SELECT rel_path, source_sha256, body_sha256 FROM ref_sheets
                WHERE project = ? AND status IN (?, ?) AND source_file = ?
                ORDER BY updated DESC LIMIT 4
                """,
                (project, *ACTIVE_STATUSES, clean_src),
            ).fetchall()
            for r in rows:
                rel = str(r["rel_path"])
                if exact_rel is None and not clean_sha and body_sha256 and str(r["body_sha256"]) == body_sha256:
                    exact_rel = rel
                    continue
                if rel != exact_rel and prior_rel is None:
                    prior_rel = rel
    finally:
        conn.close()
    return exact_rel, prior_rel


def rebuild_index(vault_root: Path, *, embed_cfg: EmbedConfig | None = None) -> dict[str, Any]:
    """Delete and cleanly rebuild disposable .cache/index.db from Markdown sources."""
    db_path = index_db_path(vault_root)
    _unlink_db_files(db_path)
    fts_res = sync_fts(vault_root)
    ref_fts_res = sync_ref_fts(vault_root)
    cfg = embed_cfg or resolve_embed_config(start_dir=vault_root)
    vec_res: dict[str, Any] = {"embedded": 0, "cached": 0, "failed": 0, "mode": "fts5"}
    if cfg.enabled:
        probe = embed_single("rebuild index probe", cfg)
        if probe is not None:
            vec_sync = sync_vectors(vault_root, cfg, include_archived=True)
            ref_vec_sync = (
                sync_ref_vectors(vault_root, cfg, include_archived=True)
                if ref_fts_res["total_references"] > 0
                else {"embedded": 0, "cached": 0, "failed": 0}
            )
            vec_res = {
                **vec_sync,
                "ref_embedded": ref_vec_sync["embedded"],
                "ref_cached": ref_vec_sync["cached"],
                "mode": "nomic",
            }
        else:
            vec_res["mode"] = "fts5_fallback"
    return {
        "status": "ok",
        "db_path": str(db_path),
        "fts": fts_res,
        "ref_fts": ref_fts_res,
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
            "indexed_references": 0,
            "cached_vectors": 0,
            "staged_candidates": 0,
            "model_key": cfg.model_key,
        }
    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(str(db_path), timeout=5.0)
        n_count = int(conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0])
        v_count = int(
            conn.execute("SELECT COUNT(*) FROM note_vectors WHERE model_key = ?", (cfg.model_key,)).fetchone()[0]
        )
        tables = {
            str(r[0])
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        r_count = int(conn.execute("SELECT COUNT(*) FROM ref_sheets").fetchone()[0]) if "ref_sheets" in tables else 0
        s_count = (
            int(conn.execute("SELECT COUNT(*) FROM staged_candidates").fetchone()[0])
            if "staged_candidates" in tables
            else 0
        )
        return {
            "db_exists": True,
            "db_path": str(db_path),
            "indexed_notes": n_count,
            "indexed_references": r_count,
            "cached_vectors": v_count,
            "staged_candidates": s_count,
            "model_key": cfg.model_key,
        }
    except sqlite3.Error as exc:
        return {
            "db_exists": True,
            "db_path": str(db_path),
            "indexed_notes": 0,
            "indexed_references": 0,
            "cached_vectors": 0,
            "staged_candidates": 0,
            "model_key": cfg.model_key,
            "error": str(exc),
        }
    finally:
        if conn is not None:
            conn.close()
