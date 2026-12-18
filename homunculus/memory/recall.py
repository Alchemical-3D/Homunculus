"""Gravity-weighted FTS5+Nomic RRF recall and Markdown-safe budget formatting."""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

from homunculus.config import DEFAULT_EMBEDDINGS_CONFIG, load_config
from homunculus.memory.embeddings import reciprocal_rank_fusion, search_vectors
from homunculus.memory.fts_index import MemoryIndex
from homunculus.memory.store import read_project_hub_meta

DEFAULT_CHAR_BUDGET = 8000
_PREVIEW_SHELVES: frozenset[str] = frozenset({"hub", "standards", "profile"})
_DEFAULT_ACTION_BODY_CHARS = 1200
_DEFAULT_PREVIEW_BODY_CHARS = 900
_OVERFLOW_MAX_ITEMS = 6
_OVERFLOW_MIN_SCORE_RATIO = 0.35
_COMPACT_MAX_ITEMS = 20
_PIPE_SANITIZE_RE = re.compile(r"[\r\n\t\u202a-\u202e\u2066-\u2069]+")
_FENCE_LINE_RE = re.compile(r"(?m)^[ \t]*(```+|~~~+)")
_FENCE_BLOCK_RE = re.compile(r"(?ms)^[ \t]*(?:```+|~~~+).*?^[ \t]*(?:```+|~~~+)[^\n]*")
_DANGLING_LINK_RE = re.compile(r"\[[^\]]*(?:\]\([^)]*)?$")
_TRAILING_INCOMPLETE_UNICODE_RE = re.compile(r"[\u200d\ufe0e\ufe0f]+$")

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


def file_overlap_boost(chunk_files: list[str], target_file: str | None) -> float:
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
    w_file = file_overlap_boost(chunk.get("files_bound") or [], target_file)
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


def _truncate_inline(text: str, cap: int) -> str:
    """Word-boundary single-line truncation strictly <= cap."""
    if len(text) <= cap:
        return text
    if cap <= 3:
        return text[: max(0, cap)]
    limit = cap - 3
    cut = text[:limit]
    if limit < len(text) and not text[limit].isspace():
        ws = cut.rfind(" ", max(1, limit - 24))
        if ws > 0:
            cut = cut[:ws]
    cut = cut.rstrip()
    if len(cut) < len(text) and text[len(cut)] in ("\ufe0f", "\ufe0e", "\u200d"):
        cut = cut[:-1].rstrip()
    cut = _TRAILING_INCOMPLETE_UNICODE_RE.sub("", cut).rstrip()
    return cut + "..."


def _truncate_markdown_body(raw_body: str, cap: int) -> tuple[str, bool]:
    """Markdown-aware, strictly <= cap truncation (zero mid-word, link, table, or fence breaks)."""
    if len(raw_body) <= cap:
        return raw_body, False
    if cap <= 3:
        return raw_body[: max(0, cap)], True

    limit = cap - 3
    cut = raw_body[:limit]

    # 1. Prefer clean newline/whitespace boundary in the final 18% window (40..160 chars).
    window = min(160, max(40, int(limit * 0.18)))
    floor_idx = max(1, limit - window)
    nl_pos = cut.rfind("\n", floor_idx)
    if nl_pos > floor_idx:
        cut = cut[:nl_pos]
    elif limit < len(raw_body) and not raw_body[limit].isspace():
        ws_pos = cut.rfind(" ", floor_idx)
        if ws_pos > floor_idx:
            cut = cut[:ws_pos]

    cut = cut.rstrip()

    # 2. Drop partial trailing Markdown table row (starts with `|` without closing `|`).
    last_nl = cut.rfind("\n")
    last_line = cut[last_nl + 1 :]
    if last_line.lstrip().startswith("|") and not last_line.rstrip().endswith("|") and last_nl > 0:
        cut = cut[:last_nl].rstrip()

    # 3. Strip dangling incomplete Markdown link (`[label](url` or `[label`).
    m_link = _DANGLING_LINK_RE.search(cut)
    if m_link and (len(cut) - m_link.start()) <= 180 and m_link.start() > 0:
        cut = cut[: m_link.start()].rstrip()

    # 4. Track line-leading code fences (```+, ~~~+) so prose ``` never false-triggers.
    open_fence: str | None = None
    for f in _FENCE_LINE_RE.findall(cut):
        if open_fence is None:
            open_fence = f[0] * len(f)
        elif f[0] == open_fence[0] and len(f) >= len(open_fence):
            open_fence = None

    if open_fence is not None:
        closing = f"\n{open_fence}"
        max_core = max(1, cap - len(closing) - 3)
        if len(cut) > max_core:
            sub = cut[:max_core]
            sub_nl = sub.rfind("\n", max(1, max_core - 120))
            cut = (sub[:sub_nl] if sub_nl > 0 else sub).rstrip()
        cut = cut.rstrip("`~").rstrip()
        return cut + closing + "...", True

    # 5. Balance dangling inline backtick outside fenced code blocks.
    stripped_fences = _FENCE_BLOCK_RE.sub("", cut)
    if stripped_fences.count("`") % 2 == 1:
        bt_pos = cut.rfind("`")
        if bt_pos > 0 and (len(cut) - bt_pos) <= 180:
            cut = cut[:bt_pos].rstrip()
        elif len(cut) + 4 <= cap:
            cut = cut + "`"

    # 6. Guard multi-codepoint emoji / variation-selector / ZWJ splits.
    if len(cut) < len(raw_body) and raw_body[len(cut)] in ("\ufe0f", "\ufe0e", "\u200d"):
        cut = cut[:-1].rstrip()
    cut = _TRAILING_INCOMPLETE_UNICODE_RE.sub("", cut).rstrip()

    if len(cut) + 3 > cap:
        cut = cut[: max(0, cap - 3)].rstrip()
    return cut + "...", True


def format_chunk_entry(
    chunk: dict[str, Any],
    score: float | None = None,
    max_body_chars: int | None = None,
) -> dict[str, Any]:
    cap = (
        max_body_chars
        if max_body_chars is not None
        else (_DEFAULT_PREVIEW_BODY_CHARS if chunk.get("shelf") in _PREVIEW_SHELVES else _DEFAULT_ACTION_BODY_CHARS)
    )
    raw_body = str(chunk.get("body") or "").strip()
    body, truncated = _truncate_markdown_body(raw_body, cap)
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
        "truncated": truncated,
        "body": body,
    }


def _format_compact_handle(chunk: dict[str, Any], score: float) -> str:
    """Format a sanitized 1-line pipe handle: short_id|ARCH|status|score|citation|title."""
    short = _short_chunk_label(chunk).replace("|", "/")
    arch = str(chunk.get("archetype") or "NOTE").replace("|", "/")
    status = str(chunk.get("status") or "active").replace("|", "/")
    citation = f"{chunk['rel_path']}#L{chunk['line_start']}-L{chunk['line_end']}".replace("|", "/")
    title_clean = _PIPE_SANITIZE_RE.sub(" ", str(chunk.get("title") or "")).replace("|", "/").strip()
    title_clean = _truncate_inline(title_clean, 65)
    return f"{short}|{arch}|{status}|{round(score, 2)}|{citation}|{title_clean}"


def _short_chunk_label(item: dict[str, Any]) -> str:
    """Return a compact, human-readable ID label for Project State Ledger memory lines."""
    cid = str(item.get("chunk_id") or "").strip()
    if not cid:
        return "item"
    parts = cid.split(":")
    if parts[0] in ("LESSON", "PRINCIPLE") and len(parts) >= 3:
        return parts[2]
    if parts[0] == "INV" and len(parts) >= 3:
        return f"INV:{parts[2]}"
    if parts[0] in ("HUB", "STD", "PROFILE") and len(parts) >= 2:
        return f"{parts[0]}:{parts[1][:24]}"
    return cid[:24]


def format_id_sample(items: list[dict[str, Any]], *, limit: int = 4) -> str:
    if not items:
        return ""
    labels = [_short_chunk_label(it) for it in items[:limit]]
    rem = len(items) - len(labels)
    if rem > 0:
        labels.append(f"+{rem}")
    return f" [{', '.join(labels)}]"


def pack_to_budget(items: list[dict[str, Any]], char_budget: int) -> list[dict[str, Any]]:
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
    top_k: int | None = None,
    compact: bool = False,
    embeddings_override: dict[str, Any] | None = None,
    index: MemoryIndex | None = None,
) -> dict[str, Any]:
    """Run entity-isolated FTS5 (+ opt-in RRF embeddings) gravity-ranked recall."""
    t0 = time.perf_counter()
    root = memory_root.expanduser().resolve()
    effective_k = top_k if (top_k is not None and top_k > 0) else (_COMPACT_MAX_ITEMS if compact else 8)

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
        scope_label = project or resolved_entity or "global"
        empty_res: dict[str, Any] = {
            "status": "ok",
            "query": query,
            "entity": resolved_entity,
            "project": project,
            "retrieval_mode": retrieval_mode,
            "include_archived": include_archived,
            "compact": compact,
            "sync": {"updated": 0, "removed": 0, "unchanged": 0},
            "elapsed_ms": elapsed_ms,
            "count": 0,
            "ledger_memory_line": f"{scope_label} (recall, {retrieval_mode}): 0 hits",
            "results": [],
            "overflow_index": [],
        }
        if compact:
            empty_res["index"] = []
        return empty_res

    def _query_index(idx: MemoryIndex, sync_now: bool) -> tuple[dict[str, int], list[tuple[dict[str, Any], float]], str]:
        s_stats = idx.sync() if sync_now else {"updated": 0, "removed": 0, "unchanged": 0}
        fts_hits = idx.search_fts(
            query,
            entity=resolved_entity,
            include_shared=include_shared,
            include_archived=include_archived,
            limit=30,
        )
        m_hits = fts_hits
        r_mode = "fts5"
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
                m_hits = reciprocal_rank_fusion(fts_hits, vec_hits)
                r_mode = "fts5+embeddings_rrf"
            else:
                r_mode = "fts5_fallback"
        return s_stats, m_hits, r_mode

    if index is not None:
        sync_stats, merged_hits, retrieval_mode = _query_index(index, sync_now=False)
    else:
        with MemoryIndex(root) as idx:
            sync_stats, merged_hits, retrieval_mode = _query_index(idx, sync_now=True)

    reranked: list[tuple[dict[str, Any], float]] = []
    for chunk, base_sc in merged_hits:
        sc = _score_chunk(chunk, base_sc, project=project, target_file=target_file)
        reranked.append((chunk, sc))
    reranked.sort(key=lambda x: x[1], reverse=True)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    scope_label = project or resolved_entity or "global"

    if compact:
        top_slice = reranked[:effective_k]
        handles = [_format_compact_handle(ch, sc) for ch, sc in top_slice]
        sample_items = [{"chunk_id": ch["chunk_id"]} for ch, _ in top_slice]
        ledger_line = (
            f"{scope_label} (recall, {retrieval_mode}, compact): "
            f"{len(handles)} handles{format_id_sample(sample_items)}"
        )
        return {
            "status": "ok",
            "query": query,
            "entity": resolved_entity,
            "project": project,
            "retrieval_mode": retrieval_mode,
            "include_archived": include_archived,
            "compact": True,
            "sync": sync_stats,
            "elapsed_ms": elapsed_ms,
            "count": len(handles),
            "ledger_memory_line": ledger_line,
            "results": [],
            "index": handles,
            "overflow_index": [],
        }

    formatted = [format_chunk_entry(ch, sc) for ch, sc in reranked[:effective_k]]
    packed = pack_to_budget(formatted, char_budget)
    packed_ids = {item["chunk_id"] for item in packed}
    # Anchor overflow floor to the lowest packed hit (not #1) so power-law BM25 spikes
    # on pinned/TRAP #1 never starve valid #8..#13 overflow handles.
    anchor_score = (
        float(packed[-1]["score"])
        if (packed and packed[-1].get("score") is not None)
        else (reranked[0][1] if reranked else 0.0)
    )
    min_overflow_score = anchor_score * _OVERFLOW_MIN_SCORE_RATIO
    overflow_index = [
        _format_compact_handle(ch, sc)
        for ch, sc in reranked
        if ch["chunk_id"] not in packed_ids and sc >= min_overflow_score
    ][:_OVERFLOW_MAX_ITEMS]

    ledger_line = f"{scope_label} (recall, {retrieval_mode}): {len(packed)} hits{format_id_sample(packed)}"

    return {
        "status": "ok",
        "query": query,
        "entity": resolved_entity,
        "project": project,
        "retrieval_mode": retrieval_mode,
        "include_archived": include_archived,
        "compact": False,
        "sync": sync_stats,
        "elapsed_ms": elapsed_ms,
        "count": len(packed),
        "ledger_memory_line": ledger_line,
        "results": packed,
        "overflow_index": overflow_index,
    }
