"""Entity-isolated hybrid recall (Nomic + FTS5 RRF + file-overlap boost), surprisal remember, update, and audit."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from homunculus.memory.embeddings import (
    DOC_PREFIX,
    QUERY_PREFIX,
    EmbedConfig,
    check_embed_health,
    embed_single,
    resolve_embed_config,
    rrf_fuse,
)
from homunculus.memory.index import (
    build_embed_text,
    compute_embed_sha256,
    fetch_scoped_notes,
    fetch_scoped_ref_sheets,
    fts_search,
    get_index_stats,
    ref_fts_search,
    ref_vector_search,
    sync_fts,
    sync_ref_fts,
    sync_ref_vectors,
    sync_vectors,
    upsert_note_vector,
    vector_search,
)
from homunculus.memory.store import (
    GLOBAL_PROJECT_KEY,
    NOTE_ID_RE,
    SHARED_ENTITY,
    MemoryNote,
    assert_no_secrets,
    evaluate_size_advisory,
    find_unlisted_markdown,
    find_workstation_paths,
    load_project_meta,
    parse_note_frontmatter,
    rewrite_memory_note,
    scan_memory_secrets,
    scan_reference_sheets,
    scan_vault_notes,
    truncate_fence_safe,
    validate_entity_name,
    validate_note_status,
    validate_note_type,
    validate_project_name,
    write_memory_note,
)

RECON_ADVISORY_THRESHOLD = 0.80
RECON_CONFLICT_THRESHOLD = 0.86
VECTOR_MIN_SIMILARITY = 0.48
DEFAULT_RECALL_LIMIT = 8
DEFAULT_CHAR_BUDGET = 12000
MAX_CHAR_BUDGET = 64000
MAX_MIXED_REFERENCE_HITS = 2
MAX_MIXED_REFERENCE_BUDGET_RATIO = 0.35
GENERIC_BASENAMES = frozenset({"__init__.py", "index.ts", "index.js", "readme.md", "main.py", "mod.rs"})


def _norm_file_ref(raw: str) -> str:
    s = str(raw or "").strip().replace("\\", "/")
    while s.startswith("./"):
        s = s[2:]
    return s.rstrip("/").lower()


def compute_file_overlap_boost(note_files: list[str] | tuple[str, ...], query_file_path: str) -> tuple[float, str | None]:
    q_norm = _norm_file_ref(query_file_path)
    if not q_norm or not note_files:
        return 0.0, None
    q_parts = [p for p in q_norm.split("/") if p]
    q_base = q_parts[-1] if q_parts else ""
    q_dir = "/".join(q_parts[:-1]) if len(q_parts) > 1 else ""

    best_boost = 0.0
    best_kind: str | None = None
    for raw_nf in note_files:
        nf = _norm_file_ref(raw_nf)
        if not nf:
            continue
        if nf == q_norm or q_norm.endswith("/" + nf) or nf.endswith("/" + q_norm):
            return 0.035, "exact_or_suffix"
        nf_parts = [p for p in nf.split("/") if p]
        nf_base = nf_parts[-1] if nf_parts else ""
        nf_dir = "/".join(nf_parts[:-1]) if len(nf_parts) > 1 else ""
        if q_dir and nf_dir and (q_dir == nf_dir or q_dir.endswith("/" + nf_dir) or nf_dir.endswith("/" + q_dir)):
            if 0.015 > best_boost:
                best_boost = 0.015
                best_kind = "same_directory"
        elif q_base and nf_base == q_base and len(q_base) >= 4 and q_base not in GENERIC_BASENAMES:
            if 0.012 > best_boost:
                best_boost = 0.012
                best_kind = "same_basename"
    return best_boost, best_kind


def _file_overlap_boost(note_files: list[str], query_file_path: str) -> tuple[float, str | None]:
    return compute_file_overlap_boost(note_files, query_file_path)


def _resolve_recall_scope(
    vault_root: Path,
    *,
    project: str | None,
    entity: str | None,
) -> tuple[str | None, tuple[str, ...], str]:
    if project is not None and str(project).strip():
        meta = load_project_meta(vault_root, project)
        if entity is not None and str(entity).strip():
            req_ent = validate_entity_name(entity)
            if req_ent != meta.entity and not (meta.project == GLOBAL_PROJECT_KEY and req_ent == SHARED_ENTITY):
                raise ValueError(
                    f"[ENTITY FIREWALL] Entity mismatch: project {meta.project!r} belongs to "
                    f"entity {meta.entity!r}, not {req_ent!r}."
                )
        allowed = (meta.entity, SHARED_ENTITY) if meta.entity != SHARED_ENTITY else (SHARED_ENTITY,)
        return meta.project, allowed, f"project:{meta.project} (entity:{meta.entity}+shared)"

    if entity is not None and str(entity).strip():
        req_ent = validate_entity_name(entity)
        allowed = (req_ent, SHARED_ENTITY) if req_ent != SHARED_ENTITY else (SHARED_ENTITY,)
        return None, allowed, f"entity:{req_ent}+shared"

    # Fail closed when neither project nor entity is provided: never cross-pollinate private entities.
    return None, (SHARED_ENTITY,), "shared_only"


def recall_memories(
    vault_root: Path,
    query: str,
    *,
    project: str | None = None,
    entity: str | None = None,
    file_path: str | None = None,
    include_archived: bool = False,
    include_references: bool = True,
    limit: int = DEFAULT_RECALL_LIMIT,
    char_budget: int = DEFAULT_CHAR_BUDGET,
    embed_cfg: EmbedConfig | None = None,
) -> dict[str, Any]:
    """Hybrid Nomic + FTS5 RRF recall with file-path overlap boost, priority-capped references, and fence-safe truncation."""
    norm_project, allowed_entities, scope_label = _resolve_recall_scope(
        vault_root, project=project, entity=entity
    )
    clean_query = str(query or "").strip()
    clean_file = str(file_path or "").strip()
    eff_limit = max(1, min(30, int(limit or DEFAULT_RECALL_LIMIT)))
    eff_budget = max(200, min(MAX_CHAR_BUDGET, int(char_budget or DEFAULT_CHAR_BUDGET)))
    cfg = embed_cfg or resolve_embed_config(start_dir=vault_root)

    sync_fts(vault_root)
    scoped_notes = fetch_scoped_notes(
        vault_root,
        allowed_entities=allowed_entities,
        project=norm_project,
        include_archived=include_archived,
    )

    scoped_refs: dict[str, dict[str, Any]] = {}
    if include_references:
        sync_ref_fts(vault_root)
        scoped_refs = fetch_scoped_ref_sheets(
            vault_root,
            allowed_entities=allowed_entities,
            project=norm_project,
            include_archived=include_archived,
        )

    fts_hits = (
        fts_search(
            vault_root,
            clean_query,
            allowed_entities=allowed_entities,
            project=norm_project,
            include_archived=include_archived,
            limit=max(eff_limit * 4, 32),
        )
        if clean_query
        else []
    )
    fts_ranks = {nid: rank for rank, (nid, _score) in enumerate(fts_hits, start=1)}

    ref_fts_hits = (
        ref_fts_search(
            vault_root,
            clean_query,
            allowed_entities=allowed_entities,
            project=norm_project,
            include_archived=include_archived,
            limit=max(eff_limit * 4, 32),
        )
        if (include_references and scoped_refs and clean_query)
        else []
    )
    ref_fts_ranks = {rid: rank for rank, (rid, _score) in enumerate(ref_fts_hits, start=1)}

    search_mode = "fts5"
    vec_ranks: dict[str, int] = {}
    vec_sims: dict[str, float] = {}
    ref_vec_ranks: dict[str, int] = {}
    ref_vec_sims: dict[str, float] = {}
    if cfg.enabled and clean_query:
        # Lock #5: fail-fast single query probe BEFORE any bulk vector sync.
        q_vec = embed_single(clean_query, cfg, prefix=QUERY_PREFIX)
        if q_vec is not None:
            sync_vectors(
                vault_root,
                cfg,
                allowed_entities=allowed_entities,
                project=norm_project,
                include_archived=include_archived,
            )
            vec_hits = vector_search(
                vault_root,
                q_vec,
                cfg.model_key,
                allowed_entities=allowed_entities,
                project=norm_project,
                include_archived=include_archived,
                min_similarity=VECTOR_MIN_SIMILARITY,
                limit=max(eff_limit * 4, 32),
            )
            vec_ranks = {nid: rank for rank, (nid, _sim) in enumerate(vec_hits, start=1)}
            vec_sims = {nid: sim for nid, sim in vec_hits}
            if include_references and scoped_refs:
                # Lock #4: invoke ref vector sync ONLY when scoped reference sheets actually exist.
                sync_ref_vectors(
                    vault_root,
                    cfg,
                    allowed_entities=allowed_entities,
                    project=norm_project,
                    include_archived=include_archived,
                )
                ref_vec_hits = ref_vector_search(
                    vault_root,
                    q_vec,
                    cfg.model_key,
                    allowed_entities=allowed_entities,
                    project=norm_project,
                    include_archived=include_archived,
                    min_similarity=VECTOR_MIN_SIMILARITY,
                    limit=max(eff_limit * 4, 32),
                )
                ref_vec_ranks = {rid: rank for rank, (rid, _sim) in enumerate(ref_vec_hits, start=1)}
                ref_vec_sims = {rid: sim for rid, sim in ref_vec_hits}
            search_mode = "hybrid_nomic_fts5"
        else:
            search_mode = "fts5_fallback"

    rrf_scores = rrf_fuse(fts_ranks, vec_ranks, k=60)
    candidate_scores: dict[str, float] = dict(rrf_scores)
    file_matches: dict[str, str] = {}

    if clean_file:
        for nid, note in scoped_notes.items():
            boost, kind = compute_file_overlap_boost(note["files"], clean_file)
            if boost > 0.0 and kind is not None:
                candidate_scores[nid] = candidate_scores.get(nid, 0.0) + boost
                file_matches[nid] = kind

    # If no query and no file_path were supplied, surface pinned/recent active notes in scope.
    if not clean_query and not clean_file:
        for nid, note in scoped_notes.items():
            candidate_scores[nid] = 0.02 if note["status"] == "pinned" else 0.01

    ranked_ids: list[tuple[str, float]] = []
    for nid, score in candidate_scores.items():
        note = scoped_notes.get(nid)
        if note is None:
            continue
        # Gentle tie-break favoring pinned invariants without polluting unrelated queries.
        final_score = score + (0.003 if note["status"] == "pinned" else 0.0)
        ranked_ids.append((nid, final_score))

    ranked_ids.sort(
        key=lambda item: (item[1], scoped_notes[item[0]]["updated"], item[0]),
        reverse=True,
    )

    ref_candidate_scores: dict[str, float] = {}
    ref_file_matches: dict[str, str] = {}
    ranked_ref_ids: list[tuple[str, float]] = []
    if include_references and scoped_refs:
        ref_candidate_scores = dict(rrf_fuse(ref_fts_ranks, ref_vec_ranks, k=60))
        if clean_file:
            for rid, ref in scoped_refs.items():
                linked = list(ref["files"]) + ([ref["source_file"]] if ref.get("source_file") else [])
                boost, kind = compute_file_overlap_boost(linked, clean_file)
                if boost > 0.0 and kind is not None:
                    ref_candidate_scores[rid] = ref_candidate_scores.get(rid, 0.0) + boost
                    ref_file_matches[rid] = kind
        if not clean_query and not clean_file:
            for rid, ref in scoped_refs.items():
                ref_candidate_scores[rid] = 0.01
        for rid, score in ref_candidate_scores.items():
            if rid in scoped_refs:
                ranked_ref_ids.append((rid, score))
        ranked_ref_ids.sort(
            key=lambda item: (item[1], scoped_refs[item[0]]["updated"], item[0]),
            reverse=True,
        )

    results: list[dict[str, Any]] = []
    omitted_candidates: list[dict[str, Any]] = []
    chars_used = 0
    budget_exhausted = False

    mem_candidates = ranked_ids[:eff_limit]
    for idx, (nid, score) in enumerate(mem_candidates):
        note = scoped_notes[nid]
        meta_overhead = len(note["title"]) + len(note["rel_path"]) + 80
        full_body = note["body"]
        full_item_chars = meta_overhead + len(full_body)
        remaining = eff_budget - chars_used

        if full_item_chars <= remaining:
            trunc_body = full_body
            was_truncated = False
        elif results:
            # Whole-note boundary packing: avoid slicing mid-note once >= 1 full note is returned.
            budget_exhausted = True
            for rem_nid, rem_score in mem_candidates[idx:]:
                rem_note = scoped_notes[rem_nid]
                omitted_candidates.append(
                    {
                        "kind": "memory",
                        "id": rem_note["id"],
                        "title": rem_note["title"],
                        "rel_path": rem_note["rel_path"],
                        "chars": len(rem_note["body"]),
                        "score": round(rem_score, 6),
                    }
                )
            break
        else:
            # Explicit tiny char_budget smaller than Hit #1: fence-safe fallback without overshooting budget.
            body_cap = max(0, remaining - meta_overhead)
            trunc_body, was_truncated = truncate_fence_safe(full_body, body_cap)
            if was_truncated:
                budget_exhausted = True

        chars_used += meta_overhead + len(trunc_body)
        entry: dict[str, Any] = {
            "kind": "memory",
            "id": note["id"],
            "title": note["title"],
            "type": note["type"],
            "status": note["status"],
            "project": note["project"],
            "entity": note["entity"],
            "compartment": note["compartment"],
            "files": note["files"],
            "tags": note["tags"],
            "rel_path": note["rel_path"],
            "updated": note["updated"],
            "score": round(score, 6),
            "truncated": was_truncated,
            "body": trunc_body,
        }
        if nid in vec_sims:
            entry["semantic_similarity"] = round(vec_sims[nid], 4)
        if nid in fts_ranks:
            entry["fts_rank"] = fts_ranks[nid]
        if nid in file_matches:
            entry["file_match"] = file_matches[nid]
        if note.get("supersedes"):
            entry["supersedes"] = note["supersedes"]
        if note.get("superseded_by"):
            entry["superseded_by"] = note["superseded_by"]
        results.append(entry)

    # Priority-capped reference inclusion: when memories hit, cap references at <= 2 hits and <= 35% char_budget.
    if include_references and ranked_ref_ids and len(results) < eff_limit:
        has_memory_hits = bool(ranked_ids)
        remaining_slots = eff_limit - len(results)
        max_ref_slots = min(MAX_MIXED_REFERENCE_HITS, remaining_slots) if has_memory_hits else remaining_slots
        ref_budget_cap = int(eff_budget * MAX_MIXED_REFERENCE_BUDGET_RATIO) if has_memory_hits else eff_budget
        ref_chars_used = 0
        ref_added = 0
        ref_candidates = ranked_ref_ids[:max_ref_slots]

        for idx, (rid, score) in enumerate(ref_candidates):
            ref = scoped_refs[rid]
            meta_overhead = len(ref["title"]) + len(ref["rel_path"]) + 80
            full_body = ref["body"]
            full_item_chars = meta_overhead + len(full_body)
            remaining_total = eff_budget - chars_used
            remaining_ref = ref_budget_cap - ref_chars_used
            eff_remaining = min(remaining_total, remaining_ref)

            if full_item_chars <= eff_remaining:
                trunc_body = full_body
                was_truncated = False
                item_chars = full_item_chars
            elif ref_added > 0:
                budget_exhausted = True
                for rem_rid, rem_score in ref_candidates[idx:]:
                    rem_ref = scoped_refs[rem_rid]
                    omitted_candidates.append(
                        {
                            "kind": "reference",
                            "id": rem_ref["id"],
                            "title": rem_ref["title"],
                            "rel_path": rem_ref["rel_path"],
                            "chars": len(rem_ref["body"]),
                            "score": round(rem_score, 6),
                        }
                    )
                break
            else:
                body_cap = eff_remaining - meta_overhead
                if body_cap < 40:
                    budget_exhausted = True
                    for rem_rid, rem_score in ref_candidates[idx:]:
                        rem_ref = scoped_refs[rem_rid]
                        omitted_candidates.append(
                            {
                                "kind": "reference",
                                "id": rem_ref["id"],
                                "title": rem_ref["title"],
                                "rel_path": rem_ref["rel_path"],
                                "chars": len(rem_ref["body"]),
                                "score": round(rem_score, 6),
                            }
                        )
                    break
                trunc_body, was_truncated = truncate_fence_safe(full_body, body_cap)
                item_chars = meta_overhead + len(trunc_body)
                if item_chars > eff_remaining:
                    tight_body_cap = eff_remaining - meta_overhead
                    if tight_body_cap < 40:
                        budget_exhausted = True
                        break
                    trunc_body, was_truncated = truncate_fence_safe(full_body, tight_body_cap)
                    item_chars = meta_overhead + len(trunc_body)
                if item_chars > eff_remaining:
                    budget_exhausted = True
                    break
                if was_truncated:
                    budget_exhausted = True

            chars_used += item_chars
            ref_chars_used += item_chars
            ref_added += 1
            ref_entry: dict[str, Any] = {
                "kind": "reference",
                "id": ref["id"],
                "title": ref["title"],
                "type": "reference",
                "status": ref["status"],
                "project": ref["project"],
                "entity": ref["entity"],
                "compartment": ref["compartment"],
                "source_file": ref["source_file"],
                "source_sha256": ref["source_sha256"],
                "source_pages": ref["source_pages"],
                "vrf_receipt": ref["vrf_receipt"],
                "files": ref["files"],
                "tags": ref["tags"],
                "rel_path": ref["rel_path"],
                "updated": ref["updated"],
                "score": round(score, 6),
                "truncated": was_truncated,
                "body": trunc_body,
            }
            if rid in ref_vec_sims:
                ref_entry["semantic_similarity"] = round(ref_vec_sims[rid], 4)
            if rid in ref_fts_ranks:
                ref_entry["fts_rank"] = ref_fts_ranks[rid]
            if rid in ref_file_matches:
                ref_entry["file_match"] = ref_file_matches[rid]
            results.append(ref_entry)

    return {
        "status": "ok",
        "query": clean_query,
        "project": norm_project,
        "entity": entity,
        "file_path": clean_file or None,
        "scope": scope_label,
        "search_mode": search_mode,
        "include_archived": include_archived,
        "include_references": include_references,
        "count": len(results),
        "total_candidates": len(ranked_ids) + len(ranked_ref_ids),
        "char_budget": eff_budget,
        "chars_used": chars_used,
        "budget_exhausted": budget_exhausted,
        "omitted_candidates": omitted_candidates,
        "results": results,
    }


def _find_note_by_id(
    vault_root: Path,
    note_id: str,
    *,
    project: str | None = None,
) -> MemoryNote:
    nid = str(note_id or "").strip()
    if not NOTE_ID_RE.match(nid):
        raise ValueError(f"Invalid memory id {nid!r}: expected MEM-<8hex>")
    norm_project = validate_project_name(project) if project and str(project).strip() else None
    notes, _issues = scan_vault_notes(vault_root)
    matches = [n for n in notes if n.id == nid]
    if norm_project is not None:
        matches = [n for n in matches if n.project == norm_project]
    if not matches:
        scope_msg = f" in project {norm_project!r}" if norm_project else ""
        raise ValueError(f"Memory {nid} not found{scope_msg}.")
    return matches[0]


def _find_similar_for_reconsolidation(
    vault_root: Path,
    *,
    project: str,
    entity: str,
    title: str,
    tags: list[str],
    files: list[str],
    body: str,
    exclude_id: str | None,
    embed_cfg: EmbedConfig,
) -> tuple[list[dict[str, Any]], list[float] | None, str]:
    """Run live Nomic doc-to-doc similarity check against active/pinned notes in the same project."""
    sync_fts(vault_root)
    cand_text = build_embed_text(title, tags, files, body)
    cand_vec: list[float] | None = None
    semantic_mode = "fts5_only"

    if embed_cfg.enabled:
        cand_vec = embed_single(cand_text, embed_cfg, prefix=DOC_PREFIX)
        if cand_vec is not None:
            sync_vectors(
                vault_root,
                embed_cfg,
                allowed_entities=(entity,),
                project=project,
                include_archived=False,
            )
            semantic_mode = "nomic"
        else:
            semantic_mode = "fts5_fallback"

    scoped = fetch_scoped_notes(
        vault_root,
        allowed_entities=(entity,),
        project=project,
        include_archived=False,
    )
    same_project_notes = {
        nid: row for nid, row in scoped.items() if row["project"] == project and nid != exclude_id
    }
    if not same_project_notes:
        return [], cand_vec, semantic_mode

    similar: list[dict[str, Any]] = []
    if cand_vec is not None:
        vec_hits = vector_search(
            vault_root,
            cand_vec,
            embed_cfg.model_key,
            allowed_entities=(entity,),
            project=project,
            include_archived=False,
            min_similarity=RECON_ADVISORY_THRESHOLD,
            limit=16,
        )
        for nid, sim in vec_hits:
            note_row = same_project_notes.get(nid)
            if note_row is None:
                continue
            similar.append(
                {
                    "id": nid,
                    "title": note_row["title"],
                    "status": note_row["status"],
                    "type": note_row["type"],
                    "rel_path": note_row["rel_path"],
                    "similarity": round(sim, 4),
                    "level": "conflict" if sim >= RECON_CONFLICT_THRESHOLD else "advisory",
                }
            )
    else:
        # Offline fallback: exact normalized title duplicate advisory (never hard-blocks offline).
        norm_title = " ".join(title.lower().split())
        for nid, note_row in same_project_notes.items():
            if " ".join(str(note_row["title"]).lower().split()) == norm_title:
                similar.append(
                    {
                        "id": nid,
                        "title": note_row["title"],
                        "status": note_row["status"],
                        "type": note_row["type"],
                        "rel_path": note_row["rel_path"],
                        "similarity": None,
                        "level": "exact_title_advisory",
                    }
                )

    return similar[:5], cand_vec, semantic_mode


def remember_memory(
    vault_root: Path,
    *,
    project: str,
    title: str,
    body: str,
    note_type: str,
    status: str = "active",
    files: list[str] | tuple[str, ...] | None = None,
    tags: list[str] | tuple[str, ...] | None = None,
    supersedes: str | None = None,
    force_new: bool = False,
    dry_run: bool = False,
    embed_cfg: EmbedConfig | None = None,
) -> dict[str, Any]:
    """Surprisal-gated atomic memory write with live Nomic reconsolidation check."""
    meta = load_project_meta(vault_root, project)
    v_type = validate_note_type(note_type)
    v_status = validate_note_status(status)
    if v_status not in ("active", "pinned"):
        raise ValueError(
            f"New memories must start as 'active' or 'pinned' (got {v_status!r}); "
            "use supersedes=... or update(status=...) for lifecycle transitions."
        )
    clean_title = str(title or "").strip()
    clean_body = str(body or "").replace("\r\n", "\n").strip()
    if not clean_title:
        raise ValueError("Memory title cannot be empty.")
    if not clean_body:
        raise ValueError("Memory body cannot be empty.")
    clean_files = [str(f).strip() for f in (files or ()) if str(f).strip()]
    clean_tags = [str(t).strip() for t in (tags or ()) if str(t).strip()]

    # Validate secret firewall even on dry_run so unsafe proposals are caught immediately.
    assert_no_secrets(clean_title, label="memory.title")
    assert_no_secrets(clean_body, label="memory.body", files=clean_files)
    if clean_tags:
        assert_no_secrets("\n".join(clean_tags), label="memory.tags")

    prior_note: MemoryNote | None = None
    supersedes_id = str(supersedes).strip() if supersedes else None
    if supersedes_id:
        prior_note = _find_note_by_id(vault_root, supersedes_id, project=meta.project)
        if prior_note.entity != meta.entity:
            raise ValueError(
                f"[ENTITY FIREWALL] Cannot supersede {prior_note.id} (entity {prior_note.entity!r}) "
                f"from project entity {meta.entity!r}."
            )
        if prior_note.status == "superseded":
            hint = f" (superseded_by={prior_note.superseded_by})" if prior_note.superseded_by else ""
            raise ValueError(
                f"Memory {prior_note.id} is already superseded{hint}; supersede its active successor instead."
            )

    cfg = embed_cfg or resolve_embed_config(start_dir=vault_root)
    similar, cand_vec, semantic_mode = _find_similar_for_reconsolidation(
        vault_root,
        project=meta.project,
        entity=meta.entity,
        title=clean_title,
        tags=clean_tags,
        files=clean_files,
        body=clean_body,
        exclude_id=supersedes_id,
        embed_cfg=cfg,
    )

    blocking = [
        m for m in similar if isinstance(m.get("similarity"), (int, float)) and m["similarity"] >= RECON_CONFLICT_THRESHOLD
    ]
    has_conflict = bool(blocking) and not supersedes_id and not bool(force_new)
    size_advisory = evaluate_size_advisory(clean_body, kind=v_status)

    if dry_run:
        return {
            "status": "conflict_preview" if has_conflict else "dry_run_ok",
            "written": False,
            "would_block": has_conflict,
            "project": meta.project,
            "entity": meta.entity,
            "compartment": meta.compartment,
            "type": v_type,
            "note_status": v_status,
            "title": clean_title,
            "supersedes": supersedes_id,
            "semantic_mode": semantic_mode,
            "advisory_threshold": RECON_ADVISORY_THRESHOLD,
            "conflict_threshold": RECON_CONFLICT_THRESHOLD,
            "similar_memories": similar,
            "size_advisory": size_advisory,
            "guidance": (
                f"High overlap (>={RECON_CONFLICT_THRESHOLD:.2f}) with {blocking[0]['id']}. "
                f"Pass supersedes='{blocking[0]['id']}' to replace or force_new=True to keep both."
                if has_conflict
                else None
            ),
        }

    if has_conflict:
        top = blocking[0]
        return {
            "status": "conflict_blocked",
            "written": False,
            "project": meta.project,
            "entity": meta.entity,
            "semantic_mode": semantic_mode,
            "advisory_threshold": RECON_ADVISORY_THRESHOLD,
            "conflict_threshold": RECON_CONFLICT_THRESHOLD,
            "similar_memories": similar,
            "guidance": (
                f"Blocked duplicate/conflicting memory (similarity={top['similarity']} >= {RECON_CONFLICT_THRESHOLD:.2f}) "
                f"matching {top['id']} ({top['title']!r}). Pass supersedes='{top['id']}' to supersede it atomically, "
                f"or force_new=True to keep both."
            ),
        }

    written = write_memory_note(
        vault_root,
        project=meta.project,
        title=clean_title,
        body=clean_body,
        note_type=v_type,
        status=v_status,
        files=clean_files,
        tags=clean_tags,
        supersedes=supersedes_id,
    )

    superseded_rel: str | None = None
    if prior_note is not None:
        updated_prior = rewrite_memory_note(
            vault_root,
            prior_note,
            status="superseded",
            superseded_by=written.id,
        )
        superseded_rel = updated_prior.rel_path

    sync_fts(vault_root)
    if cand_vec is not None:
        upsert_note_vector(vault_root, written.id, compute_embed_sha256(written), cfg.model_key, cand_vec)

    return {
        "status": "ok",
        "written": True,
        "id": written.id,
        "title": written.title,
        "type": written.type,
        "note_status": written.status,
        "project": written.project,
        "entity": written.entity,
        "compartment": written.compartment,
        "rel_path": written.rel_path,
        "supersedes": supersedes_id,
        "superseded_rel_path": superseded_rel,
        "semantic_mode": semantic_mode,
        "similar_memories": similar,
        "size_advisory": size_advisory,
    }


def update_memory(
    vault_root: Path,
    note_id: str,
    *,
    project: str | None = None,
    status: str | None = None,
    body: str | None = None,
    files: list[str] | tuple[str, ...] | None = None,
    tags: list[str] | tuple[str, ...] | None = None,
    embed_cfg: EmbedConfig | None = None,
) -> dict[str, Any]:
    """Direct reconsolidation: edit body/files/tags or pin/unpin/archive in place."""
    if status is None and body is None and files is None and tags is None:
        raise ValueError("update requires at least one of: status, body, files, tags")
    existing = _find_note_by_id(vault_root, note_id, project=project)
    updated = rewrite_memory_note(
        vault_root,
        existing,
        status=status,
        body=body,
        files=files,
        tags=tags,
    )
    sync_fts(vault_root)
    # Refresh vector selectively ONLY for this edited note if Nomic is available & active.
    cfg = embed_cfg or resolve_embed_config(start_dir=vault_root)
    if cfg.enabled and updated.status in ("pinned", "active"):
        if body is not None or files is not None or tags is not None:
            vec = embed_single(
                build_embed_text(updated.title, updated.tags, updated.files, updated.body),
                cfg,
                prefix=DOC_PREFIX,
            )
            if vec is not None:
                upsert_note_vector(vault_root, updated.id, compute_embed_sha256(updated), cfg.model_key, vec)

    return {
        "status": "ok",
        "updated": True,
        "id": updated.id,
        "title": updated.title,
        "project": updated.project,
        "entity": updated.entity,
        "note_status": updated.status,
        "files": list(updated.files),
        "tags": list(updated.tags),
        "rel_path": updated.rel_path,
        "updated_at": updated.updated,
        "size_advisory": evaluate_size_advisory(updated.body, kind=updated.status),
    }


def audit_vault(vault_root: Path, *, embed_cfg: EmbedConfig | None = None) -> dict[str, Any]:
    """Audit vault integrity: entity firewall, symlinks, unlisted files, secrets, links, and embeddings."""
    notes, scan_issues = scan_vault_notes(vault_root)
    ref_sheets, ref_issues = scan_reference_sheets(vault_root)
    unlisted = find_unlisted_markdown(vault_root)
    by_id = {n.id: n for n in notes}

    secret_findings: list[str] = []
    broken_links: list[dict[str, str]] = []
    for n in notes:
        secret_findings.extend(scan_memory_secrets(n.title, label=f"{n.rel_path}:title"))
        secret_findings.extend(scan_memory_secrets(n.body, label=n.rel_path, files=n.files))
        if n.supersedes and n.supersedes not in by_id:
            broken_links.append({"id": n.id, "path": n.rel_path, "issue": f"dangling_supersedes:{n.supersedes}"})
        if n.superseded_by and n.superseded_by not in by_id:
            broken_links.append(
                {"id": n.id, "path": n.rel_path, "issue": f"dangling_superseded_by:{n.superseded_by}"}
            )

    for ref in ref_sheets:
        secret_findings.extend(scan_memory_secrets(ref.title, label=f"{ref.rel_path}:title"))
        secret_findings.extend(scan_memory_secrets(ref.body, label=ref.rel_path, files=ref.files))
        secret_findings.extend(
            scan_memory_secrets(ref.source_file, label=f"{ref.rel_path}:source_file", files=[ref.source_file])
        )
        if ref.source_pages:
            secret_findings.extend(scan_memory_secrets(ref.source_pages, label=f"{ref.rel_path}:source_pages"))
        if ref.tags:
            secret_findings.extend(scan_memory_secrets("\n".join(ref.tags), label=f"{ref.rel_path}:tags"))
        if ref.compartment == "cleanroom":
            ws_hits = find_workstation_paths(ref.title, ref.source_file, ref.body, *ref.files, *ref.tags)
            if ws_hits:
                ref_issues.append({"path": ref.rel_path, "issue": f"workstation_path_in_cleanroom:{ws_hits[0]}"})

    # Also scan handoff Markdown files for leaked secrets or missing entity frontmatter.
    handoff_issues: list[dict[str, str]] = []
    projects_dir = vault_root / "projects"
    if projects_dir.is_dir() and not projects_dir.is_symlink():
        for proj_dir in sorted(projects_dir.iterdir()):
            if not proj_dir.is_dir() or proj_dir.is_symlink():
                continue
            h_dir = proj_dir / "handoffs"
            if not h_dir.is_dir() or h_dir.is_symlink():
                continue
            for hf in sorted(h_dir.iterdir()):
                if hf.suffix.lower() != ".md":
                    continue
                rel = hf.relative_to(vault_root.resolve()).as_posix()
                if hf.is_symlink():
                    handoff_issues.append({"path": rel, "issue": "symlink_blocked"})
                    continue
                try:
                    raw = hf.read_text(encoding="utf-8", errors="replace")
                except OSError as exc:
                    handoff_issues.append({"path": rel, "issue": f"read_error:{exc}"})
                    continue
                fm, body = parse_note_frontmatter(raw)
                if not fm.get("entity"):
                    handoff_issues.append({"path": rel, "issue": "handoff_missing_entity"})
                secret_findings.extend(scan_memory_secrets(body, label=rel))

    cfg = embed_cfg or resolve_embed_config(start_dir=vault_root)
    idx_stats = get_index_stats(vault_root, embed_cfg=cfg)
    emb_health = check_embed_health(cfg)
    all_issues = scan_issues + ref_issues + handoff_issues
    total_problems = len(all_issues) + len(unlisted) + len(secret_findings) + len(broken_links)

    return {
        "status": "ok" if total_problems == 0 else "issues_found",
        "exit_code": 0 if total_problems == 0 else 1,
        "vault_root": str(vault_root.resolve()),
        "note_count": len(notes),
        "reference_count": len(ref_sheets),
        "problem_count": total_problems,
        "issues": all_issues,
        "unlisted_files": unlisted,
        "secret_findings": secret_findings,
        "broken_links": broken_links,
        "index": idx_stats,
        "embeddings": emb_health,
    }
