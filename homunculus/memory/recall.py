"""Gravity-weighted recall, preflight, and kickstart packet assembly."""

from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path
from typing import Any

from homunculus.config import DEFAULT_EMBEDDINGS_CONFIG, load_config
from homunculus.memory.embeddings import reciprocal_rank_fusion, search_vectors
from homunculus.memory.fts_index import MemoryIndex
from homunculus.memory.store import (
    extract_memory_anchors,
    extract_referenced_files,
    list_handoffs,
    read_handoff_file,
    read_project_hub_meta,
    resolve_handoff_file,
)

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


def _format_chunk_entry(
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


def _format_id_sample(items: list[dict[str, Any]], *, limit: int = 4) -> str:
    if not items:
        return ""
    labels = [_short_chunk_label(it) for it in items[:limit]]
    rem = len(items) - len(labels)
    if rem > 0:
        labels.append(f"+{rem}")
    return f" [{', '.join(labels)}]"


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
    top_k: int | None = None,
    compact: bool = False,
    embeddings_override: dict[str, Any] | None = None,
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

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    scope_label = project or resolved_entity or "global"

    if compact:
        top_slice = reranked[:effective_k]
        handles = [_format_compact_handle(ch, sc) for ch, sc in top_slice]
        sample_items = [{"chunk_id": ch["chunk_id"]} for ch, _ in top_slice]
        ledger_line = (
            f"{scope_label} (recall, {retrieval_mode}, compact): "
            f"{len(handles)} handles{_format_id_sample(sample_items)}"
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

    formatted = [_format_chunk_entry(ch, sc) for ch, sc in reranked[:effective_k]]
    packed = _pack_to_budget(formatted, char_budget)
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

    ledger_line = f"{scope_label} (recall, {retrieval_mode}): {len(packed)} hits{_format_id_sample(packed)}"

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
    sample_items = pinned_packed + active_hits
    ledger_line = (
        f"{project} (preflight: {target_base}, {rec.get('retrieval_mode', 'fts5')}): "
        f"{len(pinned_packed)} pinned, {len(active_hits)} related{_format_id_sample(sample_items)}"
    )

    return {
        "status": "ok",
        "project": project,
        "entity": entity,
        "target_file": target_file,
        "sync": sync_stats,
        "elapsed_ms": elapsed_ms,
        "ledger_memory_line": ledger_line,
        "pinned_invariants": pinned_packed,
        "related_lessons": active_hits,
    }


_TITLE_DATE_RE = re.compile(r"\(`?(\d{4}-\d{2}-\d{2})`?\)")


def _run_git(repo_path: Path, args: list[str], timeout_s: float = 2.0) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_path), *args],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            check=False,
        )
        return proc.returncode, proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return -1, ""


def _compute_interim_changes(
    root: Path,
    hub: dict[str, Any],
    handoff_obj: dict[str, Any],
    project_chunks: list[dict[str, Any]],
) -> dict[str, Any]:
    """Cross-check a handoff's embedded SHA, memory anchors, and referenced files against live state."""
    handoff_sha = str(handoff_obj.get("head_sha") or "").strip()
    handoff_created = str(handoff_obj.get("created") or "").strip()
    handoff_date = handoff_created[:10] if len(handoff_created) >= 10 else ""
    anchors = list(handoff_obj.get("memory_anchors") or [])
    ref_files = list(handoff_obj.get("referenced_files") or [])

    # 1. Live Git repository drift check.
    git_info: dict[str, Any] = {
        "status": "UNAVAILABLE",
        "handoff_head_sha": handoff_sha,
        "live_head_sha": "",
        "commits_since_handoff": None,
        "recent_commits": [],
        "dirty_files_count": None,
    }
    modified_since_sha: set[str] = set()
    local_path_raw = str(hub.get("local_path") or "").strip()
    repo_dir = Path(local_path_raw).expanduser() if local_path_raw else None
    if repo_dir is not None and repo_dir.is_dir():
        rc_head, live_sha = _run_git(repo_dir, ["rev-parse", "--short=12", "HEAD"])
        if rc_head == 0 and live_sha:
            git_info["live_head_sha"] = live_sha
            rc_st, st_out = _run_git(repo_dir, ["status", "--short"])
            if rc_st == 0:
                git_info["dirty_files_count"] = len([ln for ln in st_out.splitlines() if ln.strip()])
            if handoff_sha:
                if live_sha.startswith(handoff_sha) or handoff_sha.startswith(live_sha):
                    git_info["status"] = "VERIFIED_MATCH"
                    git_info["commits_since_handoff"] = 0
                else:
                    git_info["status"] = "DRIFT_DETECTED"
                    rc_cnt, cnt_out = _run_git(repo_dir, ["rev-list", "--count", f"{handoff_sha}..HEAD"])
                    if rc_cnt == 0 and cnt_out.isdigit():
                        git_info["commits_since_handoff"] = int(cnt_out)
                    rc_log, log_out = _run_git(repo_dir, ["log", "--oneline", "-n", "10", f"{handoff_sha}..HEAD"])
                    if rc_log == 0 and log_out:
                        git_info["recent_commits"] = [ln.strip() for ln in log_out.splitlines() if ln.strip()]
                    rc_diff, diff_out = _run_git(repo_dir, ["diff", "--name-only", f"{handoff_sha}..HEAD"])
                    if rc_diff == 0 and diff_out:
                        modified_since_sha = {ln.strip().replace("\\", "/") for ln in diff_out.splitlines() if ln.strip()}

    # 2. Embedded memory anchor status reconciliation.
    anchored_status: list[dict[str, Any]] = []
    changed_or_missing: list[dict[str, Any]] = []
    proj_name = str(hub.get("project") or "")
    proj_dir = root / "Projects" / proj_name if proj_name else None
    for anchor in anchors:
        matched_chunk = None
        for ch in project_chunks:
            cid = ch["chunk_id"]
            title = ch["title"]
            rel = ch["rel_path"]
            if (
                cid == anchor
                or cid.startswith(anchor + ":")
                or title.startswith(anchor + " ")
                or title.startswith(anchor + " —")
                or title == anchor
                or Path(rel).stem == anchor
            ):
                matched_chunk = ch
                break
        if matched_chunk is not None:
            entry = {
                "anchor": anchor,
                "status": matched_chunk["status"],
                "chunk_id": matched_chunk["chunk_id"],
                "title": matched_chunk["title"],
                "citation": f"{matched_chunk['rel_path']}#L{matched_chunk['line_start']}-L{matched_chunk['line_end']}",
            }
            anchored_status.append(entry)
            if matched_chunk["status"] == "archived":
                changed_or_missing.append({**entry, "flag": "ARCHIVED_SINCE_HANDOFF"})
        elif proj_dir is not None and (proj_dir / f"{anchor}.md").is_file():
            anchored_status.append({"anchor": anchor, "status": "note_exists", "file": f"Projects/{proj_name}/{anchor}.md"})
        else:
            miss = {"anchor": anchor, "status": "missing", "flag": "MISSING_OR_RENAMED"}
            anchored_status.append(miss)
            changed_or_missing.append(miss)

    # 3. Newly dated lessons/principles added strictly after handoff_date (active project first, newest first).
    new_memories: list[dict[str, Any]] = []
    if handoff_date:
        for ch in project_chunks:
            if ch["status"] == "archived":
                continue
            dm = _TITLE_DATE_RE.search(ch["title"])
            if dm and dm.group(1) > handoff_date:
                new_memories.append(
                    {
                        "chunk_id": ch["chunk_id"],
                        "project": ch["project"],
                        "title": ch["title"],
                        "status": ch["status"],
                        "date": dm.group(1),
                        "citation": f"{ch['rel_path']}#L{ch['line_start']}-L{ch['line_end']}",
                    }
                )
        # Keep active project first, and within each group sort newest date first.
        new_memories.sort(key=lambda item: (item["project"] != proj_name, -int(item["date"].replace("-", ""))))

    # 4. Referenced file drift / missing file check (against repo_dir when available).
    modified_refs: list[str] = []
    missing_refs: list[str] = []
    if repo_dir is not None and repo_dir.is_dir():
        for rf in ref_files:
            rf_norm = rf.replace("\\", "/")
            if any(m == rf_norm or m.endswith("/" + rf_norm) for m in modified_since_sha):
                modified_refs.append(rf)
            if "/" in rf_norm and not (repo_dir / rf_norm).exists():
                # Only flag missing for repo-relative paths (skip memory/vault filenames).
                if not (root / rf_norm).exists() and (proj_dir is None or not (proj_dir / rf_norm).exists()):
                    missing_refs.append(rf)

    return {
        "git": git_info,
        "anchored_memories": anchored_status,
        "changed_or_missing_anchors": changed_or_missing,
        "new_memories_since_handoff": new_memories[:20],
        "modified_referenced_files": modified_refs,
        "missing_referenced_files": missing_refs,
    }


def kickstart(
    memory_root: Path,
    project: str,
    *,
    query: str | None = None,
    preflight_file: str | None = None,
    handoff_file: str | None = None,
    char_budget: int = DEFAULT_CHAR_BUDGET,
) -> dict[str, Any]:
    """Turn-1 active project kickoff packet: dated handoff + interim drift + pinned manifest + targeted recall."""
    t0 = time.perf_counter()
    root = memory_root.expanduser().resolve()
    hub = read_project_hub_meta(root, project)
    entity = hub.get("entity", "default") if hub.get("exists") else "default"

    # Resolve selected dated handoff (latest by default, or specific file for forking/rewinding).
    available_handoffs = list_handoffs(root, project)
    selected_path = resolve_handoff_file(root, project, handoff_file=handoff_file)
    if selected_path is not None:
        handoff_obj = read_handoff_file(root, selected_path)
    elif hub.get("handoff"):
        inline_text = str(hub["handoff"])
        sha_m = re.search(r"\*\*HEAD SHA:\*\*\s*`([^`]+)`", inline_text)
        upd_m = re.search(r"\*\*Updated:\*\*\s*`([^`]+)`", inline_text)
        handoff_obj = {
            "source": "hub_inline",
            "file": Path(hub["hub_path"]).name,
            "rel_path": f"Projects/{project}/{project}.md",
            "path": hub["hub_path"],
            "project": project,
            "entity": entity,
            "created": upd_m.group(1) if upd_m else hub.get("last_synced", ""),
            "title": f"{project} Inline Session Handoff",
            "head_sha": sha_m.group(1) if sha_m else hub.get("repo_head_sha", ""),
            "tree_hash": hub.get("tree_hash", ""),
            "vrf_receipt": "",
            "memory_anchors": extract_memory_anchors(inline_text),
            "referenced_files": extract_referenced_files(inline_text),
            "content": inline_text,
        }
    else:
        handoff_obj = {
            "source": "none",
            "file": "",
            "rel_path": "",
            "path": "",
            "project": project,
            "entity": entity,
            "created": "",
            "title": "",
            "head_sha": "",
            "tree_hash": "",
            "vrf_receipt": "",
            "memory_anchors": [],
            "referenced_files": [],
            "content": "",
        }

    with MemoryIndex(root) as idx:
        sync_stats = idx.sync()
        pinned_raw = idx.get_pinned(entity=entity, project=project)
        project_chunks = idx.get_project_chunks(entity=entity, project=project)

    # Give pinned chunks the full char_budget when no query/preflight is requested; 55% otherwise.
    pinned_budget = char_budget if (not preflight_file and not query) else int(char_budget * 0.55)
    formatted_pinned = [_format_chunk_entry(ch, None, max_body_chars=650) for ch in pinned_raw]
    pinned_items = _pack_to_budget(formatted_pinned, pinned_budget)
    included_map = {item["chunk_id"]: item for item in pinned_items}

    # Complete manifest of ALL pinned items so zero invariants are ever silently dropped.
    pinned_index = [
        {
            "chunk_id": ch["chunk_id"],
            "title": ch["title"],
            "shelf": ch["shelf"],
            "citation": f"{ch['rel_path']}#L{ch['line_start']}-L{ch['line_end']}",
            "included_full": ch["chunk_id"] in included_map,
            "truncated": bool(included_map[ch["chunk_id"]]["truncated"]) if ch["chunk_id"] in included_map else False,
        }
        for ch in pinned_raw
    ]

    interim_changes = (
        _compute_interim_changes(root, hub, handoff_obj, project_chunks)
        if handoff_obj["source"] != "none"
        else None
    )

    preflight_data = None
    recall_data = None
    rem_budget = max(1500, char_budget - sum(len(i["body"]) + len(i["title"]) for i in pinned_items))
    if preflight_file:
        preflight_data = preflight(root, project, preflight_file, char_budget=rem_budget)
    elif query:
        recall_data = recall(root, query, project=project, entity=entity, char_budget=rem_budget, top_k=6)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    handoff_file = handoff_obj.get("file")
    handoff_src = handoff_obj.get("source")
    handoff_tag = (
        f"handoff: {handoff_file}"
        if handoff_file
        else (f"handoff: {handoff_src}" if handoff_src and handoff_src != "none" else "no handoff")
    )
    extra_parts: list[str] = []
    if preflight_data is not None:
        extra_parts.append(
            f"preflight: {len(preflight_data.get('pinned_invariants', []))}p/{len(preflight_data.get('related_lessons', []))}r"
        )
    elif recall_data is not None:
        extra_parts.append(f"recall: {recall_data.get('count', 0)} hits ({recall_data.get('retrieval_mode', 'fts5')})")
    extra_suffix = f" | {'; '.join(extra_parts)}" if extra_parts else ""
    ledger_line = f"{project} (kickstart, {handoff_tag}): {len(pinned_items)}/{len(pinned_raw)} pinned{extra_suffix}"
    result: dict[str, Any] = {
        "status": "ok",
        "project": project,
        "entity": entity,
        "hub": hub,
        "handoff": handoff_obj,
        "available_handoffs": available_handoffs[:10],
        "total_handoffs": len(available_handoffs),
        "interim_changes": interim_changes,
        "sync": sync_stats,
        "elapsed_ms": elapsed_ms,
        "ledger_memory_line": ledger_line,
        "pinned": pinned_items,
        "pinned_index": pinned_index,
        "pinned_total": len(pinned_raw),
        "pinned_included": len(pinned_items),
        "pinned_omitted": max(0, len(pinned_raw) - len(pinned_items)),
        "preflight": preflight_data,
        "recall": recall_data,
    }
    if not hub.get("exists"):
        result["warning"] = f"Project hub not found for '{project}'"
    return result
