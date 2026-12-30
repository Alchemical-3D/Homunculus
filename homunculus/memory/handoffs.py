"""Dated session handoffs with live git capture and zero-boomerang kickstart."""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any

from homunculus.fs_io import atomic_write_text, is_symlink_or_junction
from homunculus.memory.embeddings import EmbedConfig, resolve_embed_config
from homunculus.memory.index import fetch_scoped_notes, fetch_scoped_ref_sheets, sync_fts, sync_ref_fts
from homunculus.memory.recall import recall_memories
from homunculus.memory.staging import count_staged_candidates, harvest_git_drift
from homunculus.memory.store import (
    GLOBAL_PROJECT_KEY,
    SHARED_ENTITY,
    assert_no_secrets,
    ensure_safe_vault_path,
    load_project_meta,
    parse_note_frontmatter,
    serialize_frontmatter,
    slugify,
    truncate_fence_safe,
    utc_now_iso,
)
from homunculus.proc_utils import git_head_sha, run_git
from homunculus.text_utils import decode_file_text, is_blocked_credential_filename

MEM_ID_REF_RE = re.compile(r"\bMEM-[0-9a-f]{8}\b")
VRF_RECEIPT_RE = re.compile(r"^VRF-[0-9a-fA-F]{8,32}$")
GIT_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")


def _resolve_existing_dir(raw: str | Path | None) -> Path | None:
    text = str(raw).strip() if raw is not None else ""
    if not text:
        return None
    try:
        resolved = Path(text).expanduser().resolve()
    except OSError:
        return None
    return resolved if resolved.is_dir() else None


def _git_toplevel(repo_dir: Path | None) -> Path | None:
    if repo_dir is None:
        return None
    rc, out = run_git(repo_dir, ["rev-parse", "--show-toplevel"])
    if rc != 0 or not out:
        return None
    try:
        return Path(out).resolve()
    except OSError:
        return None


def _has_commit(repo_dir: Path | None, sha: str) -> bool:
    if repo_dir is None or not sha or not GIT_SHA_RE.match(sha):
        return False
    rc, _ = run_git(repo_dir, ["rev-parse", "--verify", f"{sha}^{{commit}}"])
    return rc == 0


def _select_project_repo(
    explicit_repo: str | Path | None,
    meta_repo: str,
    *,
    handoff_repo: str = "",
    handoff_sha: str = "",
) -> tuple[Path | None, str | None]:
    """Select canonical project git repo, preferring _project.md over mismatched or non-git caller paths."""
    meta_dir = _resolve_existing_dir(meta_repo)
    handoff_dir = _resolve_existing_dir(handoff_repo)
    explicit_dir = _resolve_existing_dir(explicit_repo)

    meta_top = _git_toplevel(meta_dir)
    explicit_top = _git_toplevel(explicit_dir)
    handoff_top = _git_toplevel(handoff_dir)

    if meta_top is not None and meta_dir is not None:
        if explicit_dir is None:
            return meta_dir, None
        if explicit_top is None:
            # Non-git caller CWD (e.g., ~ when invoking /kickstart or /handoff): silently use project repo.
            return meta_dir, None
        if explicit_top == meta_top:
            return meta_dir, None
        if handoff_sha and _has_commit(explicit_dir, handoff_sha):
            # Legitimate moved clone or worktree sharing project commit history.
            return explicit_dir, None
        return (
            meta_dir,
            f"Ignored mismatched repo_path ({explicit_dir}); using registered project repo_path ({meta_dir}).",
        )

    if explicit_top is not None and explicit_dir is not None:
        return explicit_dir, None
    if handoff_top is not None and handoff_dir is not None:
        return handoff_dir, None
    return explicit_dir or meta_dir or handoff_dir, None


def _capture_git_snapshot(repo_dir: Path | None) -> dict[str, Any]:
    if repo_dir is None:
        return {"available": False, "head_sha": "", "branch": "", "dirty_files": [], "dirty_count": 0}
    head = git_head_sha(repo_dir, short=12)
    if not head:
        return {"available": False, "head_sha": "", "branch": "", "dirty_files": [], "dirty_count": 0}
    rc_br, branch = run_git(repo_dir, ["rev-parse", "--abbrev-ref", "HEAD"])
    rc_st, st_out = run_git(repo_dir, ["status", "--short"])
    dirty: list[str] = []
    if rc_st == 0 and st_out:
        for line in st_out.splitlines():
            clean = line.rstrip()
            if not clean:
                continue
            path_part = clean[3:].strip().strip('"') if len(clean) > 3 else clean
            base = path_part.replace("\\", "/").rsplit("/", 1)[-1]
            if is_blocked_credential_filename(base):
                dirty.append(f"{clean[:2]} [REDACTED_CREDENTIAL_FILE]")
            else:
                dirty.append(clean)
    return {
        "available": True,
        "head_sha": head,
        "branch": branch if rc_br == 0 else "",
        "dirty_files": dirty[:30],
        "dirty_count": len(dirty),
    }


def _compute_git_drift(repo_dir: Path | None, handoff_sha: str) -> dict[str, Any]:
    snap = _capture_git_snapshot(repo_dir)
    result: dict[str, Any] = {
        "repo_available": snap["available"],
        "handoff_sha": handoff_sha,
        "current_head_sha": snap["head_sha"],
        "branch": snap["branch"],
        "dirty_count": snap["dirty_count"],
        "dirty_files": snap["dirty_files"],
        "commits_since_handoff": [],
        "drift_detected": False,
        "drift_note": None,
    }
    if not snap["available"] or repo_dir is None:
        return result
    if snap["dirty_count"] > 0:
        result["drift_detected"] = True
    if not handoff_sha:
        return result
    if not GIT_SHA_RE.match(handoff_sha):
        result["drift_note"] = "invalid_handoff_sha"
        return result
    if snap["head_sha"].startswith(handoff_sha) or handoff_sha.startswith(snap["head_sha"]):
        return result
    rc_v, _ = run_git(repo_dir, ["rev-parse", "--verify", f"{handoff_sha}^{{commit}}"])
    if rc_v != 0:
        result["drift_detected"] = True
        result["drift_note"] = f"handoff_sha_unreachable:{handoff_sha}"
        return result
    rc_log, log_out = run_git(repo_dir, ["log", "--oneline", f"{handoff_sha}..HEAD", "-n", "25"])
    commits = [line.strip() for line in log_out.splitlines() if line.strip()] if rc_log == 0 else []
    result["commits_since_handoff"] = commits
    result["drift_detected"] = bool(commits) or snap["head_sha"] != handoff_sha or snap["dirty_count"] > 0
    return result


def write_handoff(
    vault_root: Path,
    *,
    project: str,
    summary: str,
    next_steps: list[str] | str | None = None,
    repo_path: str | Path | None = None,
    vrf_receipt: str | None = None,
    title: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Write a dated session handoff capturing live HEAD SHA and dirty file summary."""
    meta = load_project_meta(vault_root, project)
    if meta.project == GLOBAL_PROJECT_KEY:
        raise ValueError("Handoffs must target an initialized project (not 'global').")

    clean_summary = str(summary or "").replace("\r\n", "\n").strip()
    if not clean_summary:
        raise ValueError("Handoff summary cannot be empty.")

    if isinstance(next_steps, str):
        steps_list = [s.strip() for s in next_steps.replace("\r\n", "\n").splitlines() if s.strip()]
    elif isinstance(next_steps, (list, tuple)):
        steps_list = [str(s).strip() for s in next_steps if str(s).strip()]
    else:
        steps_list = []

    clean_title = str(title or "").strip() or f"{meta.project} checkpoint"
    clean_vrf = str(vrf_receipt or "").strip() or None
    if clean_vrf is not None and not VRF_RECEIPT_RE.match(clean_vrf):
        raise ValueError(f"Invalid vrf_receipt {clean_vrf!r}: expected VRF-<hex>")

    assert_no_secrets(clean_title, label="handoff.title")
    assert_no_secrets(clean_summary, label="handoff.summary")
    if steps_list:
        assert_no_secrets("\n".join(steps_list), label="handoff.next_steps")

    repo_dir, repo_warning = _select_project_repo(repo_path, meta.repo_path)
    git_snap = _capture_git_snapshot(repo_dir)
    now_dt = dt.datetime.now(dt.timezone.utc)
    now_iso = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    ts_prefix = now_dt.strftime("%Y-%m-%d_%H%M")
    slug = slugify(clean_title, max_len=44)

    handoff_dir = ensure_safe_vault_path(vault_root, vault_root / "projects" / meta.project / "handoffs")
    handoff_dir.mkdir(parents=True, exist_ok=True)
    candidate = handoff_dir / f"{ts_prefix}_{slug}.md"
    if candidate.exists() or is_symlink_or_junction(candidate):
        candidate = handoff_dir / f"{ts_prefix}_{now_dt.strftime('%S')}_{slug}.md"
    if candidate.exists() or is_symlink_or_junction(candidate):
        candidate = handoff_dir / f"{ts_prefix}_{now_dt.strftime('%S%f')[:6]}_{slug}.md"
    safe_target = ensure_safe_vault_path(vault_root, candidate)

    fm = serialize_frontmatter(
        [
            ("type", "handoff", True),
            ("title", clean_title, False),
            ("project", meta.project, True),
            ("entity", meta.entity, True),
            ("compartment", meta.compartment, True),
            ("created", now_iso, False),
            ("head_sha", git_snap["head_sha"] or None, True),
            ("branch", git_snap["branch"] or None, False),
            ("dirty_count", git_snap["dirty_count"], True),
            ("vrf_receipt", clean_vrf, True),
            ("repo_path", str(repo_dir) if repo_dir is not None else "", False),
        ]
    )

    body_parts = [f"# {clean_title}", "", "## Summary", clean_summary]
    if steps_list:
        body_parts.extend(["", "## Next Steps"])
        for step in steps_list:
            prefix = "" if step.startswith(("- ", "* ")) else "- "
            body_parts.append(f"{prefix}{step}")
    if git_snap["available"]:
        body_parts.extend(
            [
                "",
                "## Working Tree Snapshot",
                f"- Branch: `{git_snap['branch']}`",
                f"- HEAD: `{git_snap['head_sha']}`",
                f"- Dirty files: `{git_snap['dirty_count']}`",
            ]
        )
        if git_snap["dirty_files"]:
            body_parts.append("")
            body_parts.append("```text")
            body_parts.extend(git_snap["dirty_files"])
            body_parts.append("```")
    if clean_vrf:
        body_parts.extend(["", f"Verification Receipt: `{clean_vrf}`"])

    content = f"{fm}\n" + "\n".join(body_parts).strip() + "\n"
    rel_path = safe_target.relative_to(vault_root.resolve()).as_posix()
    if not dry_run:
        atomic_write_text(safe_target, content)

    return {
        "status": "dry_run_ok" if dry_run else "ok",
        "written": not dry_run,
        "project": meta.project,
        "entity": meta.entity,
        "compartment": meta.compartment,
        "title": clean_title,
        "created": now_iso,
        "rel_path": rel_path,
        "repo_path": str(repo_dir) if repo_dir is not None else meta.repo_path,
        "repo_path_warning": repo_warning,
        "head_sha": git_snap["head_sha"],
        "branch": git_snap["branch"],
        "dirty_count": git_snap["dirty_count"],
        "dirty_files": git_snap["dirty_files"],
        "vrf_receipt": clean_vrf,
    }


def _load_latest_handoff(vault_root: Path, project: str, expected_entity: str) -> dict[str, Any] | None:
    handoff_dir = vault_root / "projects" / project / "handoffs"
    if not handoff_dir.exists() or is_symlink_or_junction(handoff_dir) or not handoff_dir.is_dir():
        return None
    candidates = sorted(
        (p for p in handoff_dir.iterdir() if p.suffix.lower() == ".md" and not is_symlink_or_junction(p)),
        key=lambda p: p.name,
        reverse=True,
    )
    for fp in candidates:
        try:
            safe_fp = ensure_safe_vault_path(vault_root, fp)
            raw = decode_file_text(safe_fp.read_bytes())
        except (ValueError, OSError):
            continue
        fields, body = parse_note_frontmatter(raw)
        ent = str(fields.get("entity") or "").strip()
        if ent != expected_entity:
            continue
        rel_path = safe_fp.relative_to(vault_root.resolve()).as_posix()
        return {
            "rel_path": rel_path,
            "title": str(fields.get("title") or safe_fp.stem),
            "created": str(fields.get("created") or ""),
            "head_sha": str(fields.get("head_sha") or "").strip(),
            "branch": str(fields.get("branch") or "").strip(),
            "vrf_receipt": str(fields.get("vrf_receipt") or "").strip() or None,
            "repo_path": str(fields.get("repo_path") or "").strip(),
            "body": body.strip(),
        }
    return None


def kickstart_project(
    vault_root: Path,
    *,
    project: str,
    repo_path: str | Path | None = None,
    query: str | None = None,
    embed_cfg: EmbedConfig | None = None,
) -> dict[str, Any]:
    """Hydrate latest handoff + live git drift + active pinned invariants (zero anchor boomerang) + optional recall."""
    meta = load_project_meta(vault_root, project)
    cfg = embed_cfg or resolve_embed_config(start_dir=vault_root)

    sync_fts(vault_root)
    sync_ref_fts(vault_root)
    allowed_entities = (meta.entity, SHARED_ENTITY) if meta.entity != SHARED_ENTITY else (SHARED_ENTITY,)
    all_notes = fetch_scoped_notes(
        vault_root,
        allowed_entities=allowed_entities,
        project=meta.project,
        include_archived=True,
    )
    scoped_refs = fetch_scoped_ref_sheets(
        vault_root,
        allowed_entities=allowed_entities,
        project=meta.project,
        include_archived=False,
    )

    latest = _load_latest_handoff(vault_root, meta.project, meta.entity)
    handoff_payload: dict[str, Any] | None = None
    stale_handoff_refs: list[dict[str, Any]] = []
    handoff_sha = ""
    handoff_repo = ""
    if latest is not None:
        handoff_sha = latest["head_sha"]
        handoff_repo = latest["repo_path"]
        trunc_body, was_trunc = truncate_fence_safe(latest["body"], 2400)
        handoff_payload = {
            "rel_path": latest["rel_path"],
            "title": latest["title"],
            "created": latest["created"],
            "head_sha": latest["head_sha"],
            "branch": latest["branch"],
            "vrf_receipt": latest["vrf_receipt"],
            "truncated": was_trunc,
            "body": trunc_body,
        }
        # Lock #3 (Zero Anchor Boomerang): detect superseded/archived IDs mentioned in old handoffs WITHOUT reviving them.
        for ref_id in sorted(set(MEM_ID_REF_RE.findall(latest["body"]))):
            ref_note = all_notes.get(ref_id)
            if ref_note is not None and ref_note["status"] in ("superseded", "archived"):
                stale_handoff_refs.append(
                    {
                        "id": ref_id,
                        "status": ref_note["status"],
                        "superseded_by": ref_note.get("superseded_by"),
                    }
                )

    repo_dir, repo_warning = _select_project_repo(
        repo_path,
        meta.repo_path,
        handoff_repo=handoff_repo,
        handoff_sha=handoff_sha,
    )
    git_drift = _compute_git_drift(repo_dir, handoff_sha)
    if git_drift["commits_since_handoff"] and meta.project != GLOBAL_PROJECT_KEY:
        harvest_git_drift(vault_root, project=meta.project, commits=git_drift["commits_since_handoff"])
    staged_count = (
        count_staged_candidates(vault_root, project=meta.project, entity=meta.entity)
        if meta.project != GLOBAL_PROJECT_KEY
        else 0
    )

    # Lock #3: surface ONLY live `pinned` notes (never superseded or archived).
    pinned_notes: list[dict[str, Any]] = []
    unpinned_active_count = 0
    for note in sorted(all_notes.values(), key=lambda r: (r["project"] != meta.project, r["updated"]), reverse=False):
        if note["status"] == "active":
            unpinned_active_count += 1
            continue
        if note["status"] != "pinned":
            continue
        p_body, p_trunc = truncate_fence_safe(note["body"], 800)
        pinned_notes.append(
            {
                "id": note["id"],
                "title": note["title"],
                "type": note["type"],
                "status": note["status"],
                "project": note["project"],
                "entity": note["entity"],
                "files": note["files"],
                "rel_path": note["rel_path"],
                "truncated": p_trunc,
                "body": p_body,
            }
        )

    query_recall: dict[str, Any] | None = None
    if query and str(query).strip():
        query_recall = recall_memories(
            vault_root,
            str(query).strip(),
            project=meta.project,
            include_archived=False,
            limit=5,
            char_budget=3000,
            embed_cfg=cfg,
        )

    return {
        "status": "ok",
        "project": meta.project,
        "entity": meta.entity,
        "compartment": meta.compartment,
        "repo_path": str(repo_dir) if repo_dir is not None else meta.repo_path,
        "repo_path_warning": repo_warning,
        "latest_handoff": handoff_payload,
        "stale_handoff_refs": stale_handoff_refs,
        "git_drift": git_drift,
        "pinned_count": len(pinned_notes),
        "unpinned_active_count": unpinned_active_count,
        "reference_count": len(scoped_refs),
        "staged_count": staged_count,
        "pinned_invariants": pinned_notes,
        "query_recall": query_recall,
        "generated_at": utc_now_iso(),
    }
