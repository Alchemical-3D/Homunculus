"""Opt-in local OpenAI-compatible /v1/embeddings client & RRF hybrid ranker.

- 100% Python 3.10+ stdlib (urllib.request + struct + math — zero pip dependencies)
- Strictly opt-in (never probes /v1/models or triggers JIT VRAM loads unless enabled)
- Graceful fallback to pure FTS5 whenever endpoint is disabled, offline, or times out
"""

from __future__ import annotations

import json
import math
import struct
import urllib.error
import urllib.request
from typing import Any

from homunculus.memory.fts_index import MemoryIndex


def pack_vector(vec: list[float]) -> bytes:
    return struct.pack(f"<{len(vec)}f", *vec)


def unpack_vector(blob: bytes, dims: int) -> tuple[float, ...]:
    return struct.unpack(f"<{dims}f", blob)


def cosine_similarity(a: tuple[float, ...] | list[float], b: tuple[float, ...] | list[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    dot = 0.0
    na = 0.0
    nb = 0.0
    for x, y in zip(a, b):
        dot += x * y
        na += x * x
        nb += y * y
    denom = math.sqrt(na) * math.sqrt(nb)
    return (dot / denom) if denom > 0.0 else 0.0


def request_embeddings(
    texts: list[str],
    *,
    endpoint: str,
    model: str,
    timeout_s: float = 5.0,
) -> list[list[float]] | None:
    """Call a local OpenAI-compatible /v1/embeddings endpoint; return None on any error."""
    if not texts:
        return []
    payload = json.dumps({"model": model, "input": texts}).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (OSError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError):
        return None
    items = data.get("data")
    if not isinstance(items, list) or len(items) != len(texts):
        return None
    items_sorted = sorted(items, key=lambda x: int(x.get("index", 0)))
    vectors: list[list[float]] = []
    for item in items_sorted:
        emb = item.get("embedding")
        if not isinstance(emb, list) or not emb:
            return None
        vectors.append([float(v) for v in emb])
    return vectors


def sync_chunk_embeddings(
    index: MemoryIndex,
    *,
    entity: str,
    endpoint: str,
    model: str,
    timeout_s: float = 5.0,
    batch_size: int = 32,
) -> int:
    """Incrementally embed only missing/changed chunks for (entity, 'shared')."""
    rows = index.conn.execute(
        """
        SELECT c.chunk_id, c.title, c.scope, c.body_n1, c.body_sha256
        FROM chunks c
        LEFT JOIN chunks_vec v
          ON v.chunk_id = c.chunk_id AND v.body_sha256 = c.body_sha256 AND v.model_id = ?
        WHERE c.entity IN (?, 'shared')
          AND c.status IN ('pinned', 'active')
          AND v.chunk_id IS NULL
        """,
        (model, entity),
    ).fetchall()
    if not rows:
        return 0

    embedded = 0
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        texts = [f"{r['title']} [{r['scope']}]\n{r['body_n1'][:1500]}" for r in batch]
        vecs = request_embeddings(texts, endpoint=endpoint, model=model, timeout_s=timeout_s)
        if vecs is None:
            return embedded
        for r, vec in zip(batch, vecs):
            index.conn.execute(
                """
                INSERT OR REPLACE INTO chunks_vec (chunk_id, body_sha256, model_id, dims, vec_blob)
                VALUES (?, ?, ?, ?, ?)
                """,
                (r["chunk_id"], r["body_sha256"], model, len(vec), pack_vector(vec)),
            )
            embedded += 1
        index.conn.commit()
    return embedded


def search_vectors(
    index: MemoryIndex,
    query: str,
    *,
    entity: str,
    endpoint: str,
    model: str,
    timeout_s: float = 5.0,
    include_shared: bool = True,
    include_archived: bool = False,
    limit: int = 30,
) -> list[tuple[dict[str, Any], float]] | None:
    """Embed query and rank entity-isolated chunks by cosine similarity. Returns None on offline fallback."""
    sync_chunk_embeddings(index, entity=entity, endpoint=endpoint, model=model, timeout_s=timeout_s)
    q_vecs = request_embeddings([query], endpoint=endpoint, model=model, timeout_s=timeout_s)
    if not q_vecs:
        return None
    q_vec = q_vecs[0]

    entities = (entity, "shared") if include_shared else (entity,)
    ent_ph = ",".join("?" for _ in entities)
    statuses = ("pinned", "active", "archived") if include_archived else ("pinned", "active")
    st_ph = ",".join("?" for _ in statuses)

    rows = index.conn.execute(
        f"""
        SELECT c.*, v.dims, v.vec_blob
        FROM chunks c
        JOIN chunks_vec v ON v.chunk_id = c.chunk_id AND v.model_id = ?
        WHERE c.entity IN ({ent_ph}) AND c.status IN ({st_ph})
        """,
        (model, *entities, *statuses),
    ).fetchall()

    scored: list[tuple[dict[str, Any], float]] = []
    for r in rows:
        vec = unpack_vector(r["vec_blob"], int(r["dims"]))
        sim = cosine_similarity(q_vec, vec)
        if sim > 0.15:
            d = index._row_to_dict(r)
            d.pop("vec_blob", None)
            d.pop("dims", None)
            scored.append((d, sim))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]


def reciprocal_rank_fusion(
    fts_hits: list[tuple[dict[str, Any], float]],
    vec_hits: list[tuple[dict[str, Any], float]] | None,
    *,
    k: int = 60,
) -> list[tuple[dict[str, Any], float]]:
    """Merge FTS5 and vector results using Reciprocal Rank Fusion (RRF)."""
    if not vec_hits:
        return fts_hits
    by_id: dict[str, dict[str, Any]] = {}
    scores: dict[str, float] = {}
    for rank, (chunk, _s) in enumerate(fts_hits, start=1):
        cid = chunk["chunk_id"]
        by_id[cid] = chunk
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
    for rank, (chunk, _s) in enumerate(vec_hits, start=1):
        cid = chunk["chunk_id"]
        by_id.setdefault(cid, chunk)
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
    merged = [(by_id[cid], sc) for cid, sc in scores.items()]
    merged.sort(key=lambda x: x[1], reverse=True)
    return merged
