"""Turn-1 kickstart packet assembly, interim drift reconciliation, and pre-edit preflight radar."""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

from homunculus.memory.fts_index import MemoryIndex
from homunculus.memory.handoffs import list_handoffs, read_handoff_file, resolve_handoff_file
from homunculus.memory.recall import (
    DEFAULT_CHAR_BUDGET,
    file_overlap_boost,
    format_chunk_entry,
    format_id_sample,
    pack_to_budget,
    recall,
)
from homunculus.memory.store import (
    extract_memory_anchors,
    extract_referenced_files,
    read_project_hub_meta,
)
from homunculus.proc_utils import run_git

_TITLE_DATE_RE = re.compile(r"\(`?(\d{4}-\d{2}-\d{2})`?\)")


def _run_git(repo_path: Path, args: list[str], timeout_s: float = 2.0) -> tuple[int, str]:
    return run_git(repo_path, args, timeout_s=timeout_s)


def preflight(
    memory_root: Path,
    project: str,
    target_file: str,
    *,
    char_budget: int = DEFAULT_CHAR_BUDGET,
    index: MemoryIndex | None = None,
) -> dict[str, Any]:
    """Pre-edit radar: surface matching pinned SUBSYSTEM-INVARIANTS + file-bound lessons."""
    t0 = time.perf_counter()
    root = memory_root.expanduser().resolve()
    hub = read_project_hub_meta(root, project)
    entity = hub.get("entity", "default") if hub.get("exists") else "default"

    def _run_preflight_with(idx: MemoryIndex, *, sync_now: bool) -> tuple[dict[str, int], list[dict[str, Any]], dict[str, Any]]:
        s_stats = idx.sync() if sync_now else {"updated": 0, "removed": 0, "unchanged": 0}
        p_raw = idx.get_pinned(entity=entity, project=project)

        # Prioritize invariants/pinned chunks whose file binding or title matches target_file.
        t_base = Path(target_file.replace("\\", "/")).name.lower()
        t_stem = Path(target_file.replace("\\", "/")).stem.lower()

        matched_p: list[dict[str, Any]] = []
        other_p: list[dict[str, Any]] = []
        for ch in p_raw:
            if ch["shelf"] == "profile":
                continue
            boost = file_overlap_boost(ch.get("files_bound") or [], target_file)
            title_low = ch["title"].lower()
            if boost > 1.0 or t_base in title_low or t_stem in title_low:
                matched_p.append(format_chunk_entry(ch, max(boost, 2.0)))
            elif ch["project"] == project and ch["shelf"] == "invariants":
                other_p.append(format_chunk_entry(ch, 1.0))

        p_budget = int(char_budget * 0.55)
        p_packed = pack_to_budget(matched_p + other_p, p_budget)

        # Pull active lessons matching the filename/stem via recall (reusing already-synced index).
        rem_b = max(1200, char_budget - sum(len(i["body"]) + len(i["title"]) for i in p_packed))
        rec_res = recall(
            root,
            f"{t_base} {t_stem}",
            project=project,
            entity=entity,
            target_file=target_file,
            char_budget=rem_b,
            top_k=6,
            index=idx,
        )
        return s_stats, p_packed, rec_res

    if index is not None:
        sync_stats, pinned_packed, rec = _run_preflight_with(index, sync_now=False)
    else:
        with MemoryIndex(root) as idx:
            sync_stats, pinned_packed, rec = _run_preflight_with(idx, sync_now=True)

    target_base = Path(target_file.replace("\\", "/")).name.lower()
    pinned_ids = {item["chunk_id"] for item in pinned_packed}
    active_hits = [r for r in rec["results"] if r["chunk_id"] not in pinned_ids]
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    sample_items = pinned_packed + active_hits
    ledger_line = (
        f"{project} (preflight: {target_base}, {rec.get('retrieval_mode', 'fts5')}): "
        f"{len(pinned_packed)} pinned, {len(active_hits)} related{format_id_sample(sample_items)}"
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

    # Resolve selected dated handoff without re-reading all handoffs twice when selecting newest.
    available_handoffs = list_handoffs(root, project)
    if handoff_file:
        selected_path = resolve_handoff_file(root, project, handoff_file=handoff_file)
    else:
        selected_path = Path(available_handoffs[0]["path"]) if available_handoffs else None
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
        formatted_pinned = [format_chunk_entry(ch, None, max_body_chars=650) for ch in pinned_raw]
        pinned_items = pack_to_budget(formatted_pinned, pinned_budget)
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

        preflight_data = None
        recall_data = None
        rem_budget = max(1500, char_budget - sum(len(i["body"]) + len(i["title"]) for i in pinned_items))
        if preflight_file:
            preflight_data = preflight(root, project, preflight_file, char_budget=rem_budget, index=idx)
        elif query:
            recall_data = recall(
                root, query, project=project, entity=entity, char_budget=rem_budget, top_k=6, index=idx
            )

    interim_changes = (
        _compute_interim_changes(root, hub, handoff_obj, project_chunks)
        if handoff_obj["source"] != "none"
        else None
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    handoff_file_name = handoff_obj.get("file")
    handoff_src = handoff_obj.get("source")
    handoff_tag = (
        f"handoff: {handoff_file_name}"
        if handoff_file_name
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
