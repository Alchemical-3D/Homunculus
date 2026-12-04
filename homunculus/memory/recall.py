"""Gravity-weighted recall, preflight, and kickstart packet assembly."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from homunculus.config import DEFAULT_EMBEDDINGS_CONFIG, load_config
from homunculus.memory.embeddings import reciprocal_rank_fusion, search_vectors
from homunculus.memory.fts_index import MemoryIndex
from homunculus.memory.store import read_project_hub_meta

DEFAULT_CHAR_BUDGET = 7200

ARCHETYPE_WEIGHTS: dict[str, float] = {
    "TRAP": 1.25,
    "DEAD-END": 1.15,
    "TRADE-OFF": 1.05,
    "WIN": 1.00,
    "NOTE": 0.95,
}

STATUS_WEIGHTS: dict[str, float] = {
    "pinned": 1.50,
    "active": 1.00,
    "archived": 0.85,
}


def _resolve_embed_cfg(memory_root: Path, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    cfg, _ = load_config(memory_root)
    merged = dict(DEFAULT_EMBEDDINGS_CONFIG)
    if isinstance(cfg.get("embeddings"), dict):
        merged.update(cfg["embeddings"])
    if overrides:
        merged.update(overrides)
    return merged


def _file_overlap_boost(chunk_files: list[str], target_file: str | None) -> float:
    if not target_file or not chunk_files:
        return 1.0
    t_norm = target_file.replace("\\", "/").lower()
    t_base = Path(t_norm).name
    for cf in chunk_files:
        c_norm = cf.replace("\\", "/").lower()
        if c_norm == t_norm or t_norm.endswith("/" + c_norm) or c_norm.endswith("/" + t_norm):
            return 2.4
        if Path(c_norm).name == t_base:
            return 1.8
    return 1.0


def _score_chunk(
    chunk: dict[str, Any],
    base_score: float,
    *,
    project: str | None,
    target_file: str | None = None,
) -> float:
    w_status = STATUS_WEIGHTS.get(chunk.get("status", "active"), 1.0)
    w_arch = ARCHETYPE_WEIGHTS.get(chunk.get("archetype", "NOTE"), 1.0)
    w_file = _file_overlap_boost(chunk.get("files_bound") or [], target_file)
    if project:
        if chunk.get("project") == project:
            w_proj = 1.50
        elif chunk.get("entity") == "shared":
            w_proj = 0.80
        else:
            # Same-entity sibling project.
            w_proj = 0.65
    else:
        w_proj = 1.0
    return base_score * w_status * w_arch * w_file * w_proj


def _format_chunk_entry(chunk: dict[str, Any], score: float | None = None, max_body_chars: int = 900) -> dict[str, Any]:
    body = str(chunk.get("body") or "").strip()
    if len(body) > max_body_chars:
        body = body[: max_body_chars - 3].rstrip() + "..."
    return {
        "chunk_id": chunk["chunk_id"],
        "title": chunk["title"],
        "status": chunk["status"],
        "archetype": chunk["archetype"],
        "project": chunk["project"],
        "entity": chunk["entity"],
        "shelf": chunk["shelf"],
        "scope": chunk["scope"],
        "citation": f"{chunk['rel_path']}#L{chunk['line_start']}-L{chunk['line_end']}",
        "score": round(score, 4) if score is not None else None,
        "body": body,
    }


def _pack_to_budget(items: list[dict[str, Any]], char_budget: int) -> list[dict[str, Any]]:
    packed: list[dict[str, Any]] = []
    used = 0
    for item in items:
        est = len(item["title"]) + len(item["body"]) + len(item["citation"]) + 48
        if packed and used + est > char_budget:
            break
        packed.append(item)
        used += est
    return packed


def recall(
    memory_root: Path,
    query: str,
    *,
    project: str | None = None,
    entity: str | None = None,
    target_file: str | None = None,
    include_shared: bool = True,
    include_archived: bool = False,
    char_budget: int = DEFAULT_CHAR_BUDGET,
    top_k: int = 8,
    embeddings_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run entity-isolated FTS5 (+ opt-in RRF embeddings) gravity-ranked recall."""
    t0 = time.perf_counter()
    root = memory_root.expanduser().resolve()

    resolved_entity = entity
    if not resolved_entity and project:
        hub = read_project_hub_meta(root, project)
        if hub.get("exists"):
            resolved_entity = hub["entity"]
    resolved_entity = resolved_entity or "default"

    embed_cfg = _resolve_embed_cfg(root, embeddings_override)
    retrieval_mode = "fts5"

    if not query or not query.strip():
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "status": "ok",
            "query": query,
            "entity": resolved_entity,
            "project": project,
            "retrieval_mode": retrieval_mode,
            "include_archived": include_archived,
            "sync": {"updated": 0, "removed": 0, "unchanged": 0},
            "elapsed_ms": elapsed_ms,
            "count": 0,
            "results": [],
        }

    with MemoryIndex(root) as idx:
        sync_stats = idx.sync()
        fts_hits = idx.search_fts(
            query,
            entity=resolved_entity,
            include_shared=include_shared,
            include_archived=include_archived,
            limit=30,
        )
        merged_hits = fts_hits
        if embed_cfg.get("enabled"):
            vec_hits = search_vectors(
                idx,
                query,
                entity=resolved_entity,
                endpoint=str(embed_cfg["endpoint"]),
                model=str(embed_cfg["model"]),
                timeout_s=float(embed_cfg.get("timeout_s", 5.0)),
                include_shared=include_shared,
                include_archived=include_archived,
                limit=12,
            )
            if vec_hits is not None:
                merged_hits = reciprocal_rank_fusion(fts_hits, vec_hits)
                retrieval_mode = "fts5+embeddings_rrf"
            else:
                retrieval_mode = "fts5_fallback"

    reranked: list[tuple[dict[str, Any], float]] = []
    for chunk, base_sc in merged_hits:
        sc = _score_chunk(chunk, base_sc, project=project, target_file=target_file)
        reranked.append((chunk, sc))
    reranked.sort(key=lambda x: x[1], reverse=True)

    formatted = [_format_chunk_entry(ch, sc) for ch, sc in reranked[:top_k]]
    packed = _pack_to_budget(formatted, char_budget)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return {
        "status": "ok",
        "query": query,
        "entity": resolved_entity,
        "project": project,
        "retrieval_mode": retrieval_mode,
        "include_archived": include_archived,
        "sync": sync_stats,
        "elapsed_ms": elapsed_ms,
        "count": len(packed),
        "results": packed,
    }


def preflight(
    memory_root: Path,
    project: str,
    target_file: str,
    *,
    char_budget: int = DEFAULT_CHAR_BUDGET,
) -> dict[str, Any]:
    """Pre-edit radar: surface matching pinned SUBSYSTEM-INVARIANTS + file-bound lessons."""
    t0 = time.perf_counter()
    root = memory_root.expanduser().resolve()
    hub = read_project_hub_meta(root, project)
    entity = hub.get("entity", "default") if hub.get("exists") else "default"

    with MemoryIndex(root) as idx:
        sync_stats = idx.sync()
        pinned_raw = idx.get_pinned(entity=entity, project=project)

    # Prioritize invariants/pinned chunks whose file binding or title matches target_file.
    target_base = Path(target_file.replace("\\", "/")).name.lower()
    target_stem = Path(target_file.replace("\\", "/")).stem.lower()

    matched_pinned: list[dict[str, Any]] = []
    other_pinned: list[dict[str, Any]] = []
    for ch in pinned_raw:
        if ch["shelf"] == "profile":
            continue
        boost = _file_overlap_boost(ch.get("files_bound") or [], target_file)
        title_low = ch["title"].lower()
        if boost > 1.0 or target_base in title_low or target_stem in title_low:
            matched_pinned.append(_format_chunk_entry(ch, max(boost, 2.0)))
        elif ch["project"] == project and ch["shelf"] == "invariants":
            other_pinned.append(_format_chunk_entry(ch, 1.0))

    pinned_budget = int(char_budget * 0.55)
    pinned_packed = _pack_to_budget(matched_pinned + other_pinned, pinned_budget)
    pinned_ids = {item["chunk_id"] for item in pinned_packed}

    # Pull active lessons matching the filename/stem via recall.
    rem_budget = max(1200, char_budget - sum(len(i["body"]) + len(i["title"]) for i in pinned_packed))
    rec = recall(
        root,
        f"{target_base} {target_stem}",
        project=project,
        entity=entity,
        target_file=target_file,
        char_budget=rem_budget,
        top_k=6,
    )
    active_hits = [r for r in rec["results"] if r["chunk_id"] not in pinned_ids]
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return {
        "status": "ok",
        "project": project,
        "entity": entity,
        "target_file": target_file,
        "sync": sync_stats,
        "elapsed_ms": elapsed_ms,
        "pinned_invariants": pinned_packed,
        "related_lessons": active_hits,
    }


def kickstart(
    memory_root: Path,
    project: str,
    *,
    query: str | None = None,
    preflight_file: str | None = None,
    char_budget: int = DEFAULT_CHAR_BUDGET,
) -> dict[str, Any]:
    """Turn-1 active project kickoff packet: hub meta + handoff + pinned laws + targeted recall."""
    t0 = time.perf_counter()
    root = memory_root.expanduser().resolve()
    hub = read_project_hub_meta(root, project)
    entity = hub.get("entity", "default") if hub.get("exists") else "default"

    with MemoryIndex(root) as idx:
        sync_stats = idx.sync()
        pinned_raw = idx.get_pinned(entity=entity, project=project)

    pinned_items = _pack_to_budget(
        [_format_chunk_entry(ch, None, max_body_chars=650) for ch in pinned_raw],
        int(char_budget * 0.50),
    )

    preflight_data = None
    recall_data = None
    rem_budget = max(1500, char_budget - sum(len(i["body"]) + len(i["title"]) for i in pinned_items))
    if preflight_file:
        preflight_data = preflight(root, project, preflight_file, char_budget=rem_budget)
    elif query:
        recall_data = recall(root, query, project=project, entity=entity, char_budget=rem_budget, top_k=6)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "status": "ok",
        "project": project,
        "entity": entity,
        "hub": hub,
        "sync": sync_stats,
        "elapsed_ms": elapsed_ms,
        "pinned": pinned_items,
        "preflight": preflight_data,
        "recall": recall_data,
    }
