"""Homunculus v2 optional Obsidian-native Markdown memory pack (Nomic + FTS5 hybrid)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from homunculus.memory.distill import (
    SECTION_OVERLAP_THRESHOLD,
    cross_check_sections,
    distill_document,
    extract_source_text,
    lint_distilled_body,
)
from homunculus.memory.embeddings import (
    DEFAULT_EMBED_MODEL,
    DEFAULT_EMBED_URL,
    DOC_PREFIX,
    QUERY_PREFIX,
    EmbedConfig,
    check_embed_health,
    cosine_similarity,
    embed_single,
    embed_texts,
    resolve_embed_config,
    rrf_fuse,
    validate_vector,
)
from homunculus.memory.handoffs import kickstart_project, write_handoff
from homunculus.memory.index import (
    get_index_stats,
    rebuild_index,
    sanitize_fts5_query,
    sync_fts,
    sync_ref_fts,
    sync_ref_vectors,
    sync_vectors,
)
from homunculus.memory.recall import (
    DEFAULT_CHAR_BUDGET,
    DEFAULT_RECALL_LIMIT,
    MAX_CHAR_BUDGET,
    RECON_ADVISORY_THRESHOLD,
    RECON_CONFLICT_THRESHOLD,
    audit_vault,
    recall_memories,
    remember_memory,
    update_memory,
)
from homunculus.memory.staging import (
    COLD_HOOK_SQLITE_BUSY_MS,
    DEFAULT_STAGING_TTL_DAYS,
    MAX_STAGED_PER_PROJECT,
    clear_staged_candidates,
    count_staged_candidates,
    harvest_git_drift,
    harvest_working_ledger,
    list_staged_candidates,
    resolve_project_by_repo_path,
    stage_candidate,
)
from homunculus.memory.store import (
    GLOBAL_PROJECT_KEY,
    RECOMMENDED_ACTIVE_NOTE_CHARS,
    RECOMMENDED_HANDOFF_CHARS,
    RECOMMENDED_PINNED_NOTE_CHARS,
    REF_ID_RE,
    SHARED_ENTITY,
    VALID_COMPARTMENTS,
    VALID_NOTE_STATUSES,
    VALID_NOTE_TYPES,
    MemoryNote,
    ProjectMeta,
    ReferenceSheet,
    evaluate_size_advisory,
    init_project,
    init_vault,
    load_project_meta,
    resolve_memory_root,
    scan_reference_sheets,
    scan_vault_notes,
    truncate_fence_safe,
    write_reference_sheet,
)

VALID_MEMORY_ACTIONS: tuple[str, ...] = ("kickstart", "recall", "remember", "update", "handoff", "distill")


def memory_status(
    memory_root: str | Path | None = None,
    *,
    start_dir: Path | None = None,
    embed_cfg: EmbedConfig | None = None,
) -> dict[str, Any]:
    """Return quick vault + index + Nomic/FTS5 status for CLI `/memory` and UI footer."""
    cfg = embed_cfg or resolve_embed_config(start_dir=start_dir)
    emb = check_embed_health(cfg)
    try:
        root = resolve_memory_root(memory_root, start_dir=start_dir)
    except ValueError as exc:
        return {
            "status": "unconfigured",
            "configured": False,
            "vault_root": None,
            "message": str(exc),
            "embeddings": emb,
        }
    exists = root.is_dir()
    projects: list[str] = []
    note_count = 0
    reference_count = 0
    if exists:
        proj_dir = root / "projects"
        if proj_dir.is_dir() and not proj_dir.is_symlink():
            projects = sorted(
                p.name for p in proj_dir.iterdir() if p.is_dir() and not p.is_symlink() and (p / "_project.md").is_file()
            )
        notes, _issues = scan_vault_notes(root)
        refs, _ref_issues = scan_reference_sheets(root)
        note_count = len(notes)
        reference_count = len(refs)
    idx = (
        get_index_stats(root, embed_cfg=cfg)
        if exists
        else {"db_exists": False, "indexed_notes": 0, "indexed_references": 0, "cached_vectors": 0, "staged_candidates": 0}
    )
    return {
        "status": "ok" if exists else "uninitialized",
        "configured": True,
        "vault_exists": exists,
        "vault_root": str(root),
        "projects": projects,
        "note_count": note_count,
        "reference_count": reference_count,
        "index": idx,
        "embeddings": emb,
    }


def _req_str(args: dict[str, Any], key: str, action: str) -> str:
    val = args.get(key)
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"homunculus_memory({action}) requires non-empty string '{key}'")
    return val.strip()


def dispatch_memory_action(arguments: dict[str, Any] | None) -> dict[str, Any]:
    """Dispatch the canonical 6-action `homunculus_memory` MCP tool contract."""
    args = dict(arguments or {})
    action = str(args.get("action") or "").strip().lower()
    if action not in VALID_MEMORY_ACTIONS:
        raise ValueError(
            f"Unknown homunculus_memory action: {action!r}. Valid: {', '.join(VALID_MEMORY_ACTIONS)}"
        )

    start_hint = Path(str(args["repo_path"])).expanduser() if args.get("repo_path") else None
    vault_root = resolve_memory_root(args.get("memory_root"), start_dir=start_hint)
    embed_cfg = resolve_embed_config(start_dir=start_hint or vault_root)

    if action == "kickstart":
        return kickstart_project(
            vault_root,
            project=_req_str(args, "project", action),
            repo_path=args.get("repo_path"),
            query=args.get("query"),
            embed_cfg=embed_cfg,
        )

    if action == "recall":
        return recall_memories(
            vault_root,
            str(args.get("query") or ""),
            project=args.get("project"),
            entity=args.get("entity"),
            file_path=args.get("file_path"),
            include_archived=bool(args.get("include_archived", False)),
            include_references=True if args.get("include_references") is None else bool(args.get("include_references")),
            limit=int(args["limit"]) if args.get("limit") is not None else DEFAULT_RECALL_LIMIT,
            char_budget=int(args["char_budget"]) if args.get("char_budget") is not None else DEFAULT_CHAR_BUDGET,
            embed_cfg=embed_cfg,
        )

    if action == "remember":
        return remember_memory(
            vault_root,
            project=_req_str(args, "project", action),
            title=_req_str(args, "title", action),
            body=_req_str(args, "body", action),
            note_type=_req_str(args, "type", action),
            status=str(args.get("status") or "active"),
            files=args.get("files"),
            tags=args.get("tags"),
            supersedes=args.get("supersedes"),
            force_new=bool(args.get("force_new", False)),
            dry_run=bool(args.get("dry_run", False)),
            embed_cfg=embed_cfg,
        )

    if action == "update":
        return update_memory(
            vault_root,
            _req_str(args, "id", action),
            project=args.get("project"),
            status=args.get("status"),
            body=args.get("body"),
            files=args.get("files"),
            tags=args.get("tags"),
            embed_cfg=embed_cfg,
        )

    if action == "handoff":
        return write_handoff(
            vault_root,
            project=_req_str(args, "project", action),
            summary=_req_str(args, "summary", action),
            next_steps=args.get("next_steps"),
            repo_path=args.get("repo_path"),
            vrf_receipt=args.get("vrf_receipt"),
            title=args.get("title"),
            dry_run=bool(args.get("dry_run", False)),
        )

    if action == "distill":
        return distill_document(
            vault_root,
            project=_req_str(args, "project", action),
            title=_req_str(args, "title", action),
            body=_req_str(args, "body", action),
            source_file=_req_str(args, "source_file", action),
            source_sha256=args.get("source_sha256"),
            source_pages=args.get("source_pages"),
            files=args.get("files"),
            tags=args.get("tags"),
            vrf_receipt=args.get("vrf_receipt"),
            force=bool(args.get("force", False)),
            dry_run=True if args.get("dry_run") is None else bool(args.get("dry_run")),
            embed_cfg=embed_cfg,
        )

    raise ValueError(f"Unhandled homunculus_memory action: {action!r}")


__all__ = [
    "COLD_HOOK_SQLITE_BUSY_MS",
    "DEFAULT_CHAR_BUDGET",
    "DEFAULT_EMBED_MODEL",
    "DEFAULT_EMBED_URL",
    "DEFAULT_RECALL_LIMIT",
    "DEFAULT_STAGING_TTL_DAYS",
    "DOC_PREFIX",
    "GLOBAL_PROJECT_KEY",
    "MAX_CHAR_BUDGET",
    "MAX_STAGED_PER_PROJECT",
    "MemoryNote",
    "ProjectMeta",
    "QUERY_PREFIX",
    "RECOMMENDED_ACTIVE_NOTE_CHARS",
    "RECOMMENDED_HANDOFF_CHARS",
    "RECOMMENDED_PINNED_NOTE_CHARS",
    "RECON_ADVISORY_THRESHOLD",
    "RECON_CONFLICT_THRESHOLD",
    "REF_ID_RE",
    "ReferenceSheet",
    "SECTION_OVERLAP_THRESHOLD",
    "SHARED_ENTITY",
    "VALID_COMPARTMENTS",
    "VALID_MEMORY_ACTIONS",
    "VALID_NOTE_STATUSES",
    "VALID_NOTE_TYPES",
    "EmbedConfig",
    "audit_vault",
    "check_embed_health",
    "clear_staged_candidates",
    "cosine_similarity",
    "count_staged_candidates",
    "cross_check_sections",
    "dispatch_memory_action",
    "distill_document",
    "embed_single",
    "embed_texts",
    "evaluate_size_advisory",
    "extract_source_text",
    "get_index_stats",
    "harvest_git_drift",
    "harvest_working_ledger",
    "init_project",
    "init_vault",
    "kickstart_project",
    "lint_distilled_body",
    "list_staged_candidates",
    "load_project_meta",
    "memory_status",
    "recall_memories",
    "rebuild_index",
    "remember_memory",
    "resolve_embed_config",
    "resolve_memory_root",
    "resolve_project_by_repo_path",
    "rrf_fuse",
    "sanitize_fts5_query",
    "scan_reference_sheets",
    "scan_vault_notes",
    "stage_candidate",
    "sync_fts",
    "sync_ref_fts",
    "sync_ref_vectors",
    "sync_vectors",
    "truncate_fence_safe",
    "update_memory",
    "validate_vector",
    "write_handoff",
    "write_reference_sheet",
]
