"""Dated session handoff storage, listing, resolution, and hub pointer management."""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any

from homunculus.memory.store import (
    HANDOFF_END,
    HANDOFF_START,
    extract_memory_anchors,
    extract_referenced_files,
    parse_frontmatter,
    parse_markdown_file,
    read_project_hub_meta,
)
from homunculus.proc_utils import git_head_sha, run_git
from homunculus.text_utils import (
    replace_last_marker_block,
    update_frontmatter_fields,
    yaml_quote,
)

_HANDOFF_STAMP_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}(?:_\d{4})?)")
_HANDOFF_SHA_RE = re.compile(r"\*\*HEAD SHA:\*\*\s*`([^`]+)`")
_HANDOFF_UPD_RE = re.compile(r"\*\*Updated:\*\*\s*`([^`]+)`")


def _detect_git_head_sha(repo_path: str | Path | None) -> str:
    return git_head_sha(repo_path, short=12, timeout_s=2.0)


def _slugify_handoff_topic(text: str, max_len: int = 44) -> str:
    raw = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    if not raw:
        return "handoff"
    if len(raw) <= max_len:
        return raw
    cut = raw[:max_len]
    if "-" in cut:
        cut = cut.rsplit("-", 1)[0]
    return cut.strip("-") or raw[:max_len]


def _collect_archived_anchor_tokens(memory_root: Path, project: str) -> set[str]:
    """Return anchor tokens (chunk_ids and short IDs) already archived in project or shared shelves."""
    archived: set[str] = set()
    scan_dirs = [
        memory_root / "Projects" / project,
        memory_root / "Host_Runtime",
        memory_root / "Principles",
    ]
    for sdir in scan_dirs:
        if not sdir.is_dir():
            continue
        for md in sdir.rglob("*.md"):
            for ch in parse_markdown_file(memory_root, md):
                if ch.status != "archived":
                    continue
                archived.add(ch.chunk_id)
                parts = ch.chunk_id.split(":")
                if parts[0] in ("LESSON", "PRINCIPLE") and len(parts) >= 3:
                    archived.add(parts[2])
    return archived


def _parse_csv_list(raw: str) -> list[str]:
    if not raw:
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]


def _handoff_sort_key(path: Path, created: str = "") -> tuple[str, str, int, str]:
    """Chronological sort key prioritizing YYYY-MM-DD_HHMM prefix, ISO created timestamp, and mtime_ns over slug."""
    m = _HANDOFF_STAMP_RE.match(path.name)
    stamp = m.group(1) if m else ""
    try:
        mtime_ns = path.stat().st_mtime_ns
    except OSError:
        mtime_ns = 0
    return (stamp, created or "", mtime_ns, path.name)


def _normalize_summary(raw: Any, max_chars: int = 140) -> str:
    """Collapse whitespace and word-boundary truncate a 1-line handoff summary strictly <= max_chars."""
    clean = re.sub(r"\s+", " ", str(raw or "")).strip()
    if len(clean) <= max_chars:
        return clean
    if max_chars <= 3:
        return clean[: max(0, max_chars)]
    limit = max_chars - 3
    cut = clean[:limit]
    if limit < len(clean) and not clean[limit].isspace():
        ws = cut.rfind(" ", max(1, limit - 24))
        if ws > 0:
            cut = cut[:ws]
    return cut.rstrip() + "..."


def _normalize_bullet_item(step: str) -> str:
    s = str(step).strip()
    if s.startswith("- "):
        s = s[2:].strip()
    elif s.startswith("* "):
        s = s[2:].strip()
    return f"- {s}"


def list_handoffs(memory_root: Path, project: str, *, limit: int | None = None) -> list[dict[str, Any]]:
    """List dated Markdown handoffs under <memory_root>/Handoffs/<project>/ sorted newest-first."""
    root = memory_root.expanduser().resolve()
    hdir = root / "Handoffs" / project
    if not hdir.is_dir():
        return []
    files = [p for p in hdir.iterdir() if p.is_file() and p.suffix.lower() == ".md"]
    ranked: list[tuple[tuple[str, str, int, str], dict[str, Any]]] = []
    for p in files:
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        meta, _, _ = parse_frontmatter(text)
        created = meta.get("created", "")
        summary_val = _normalize_summary(meta.get("summary"))
        ranked.append(
            (
                _handoff_sort_key(p, created=created),
                {
                    "file": p.name,
                    "rel_path": p.relative_to(root).as_posix(),
                    "path": str(p),
                    "created": created,
                    "title": meta.get("title", p.stem),
                    "summary": summary_val,
                    "head_sha": meta.get("head_sha", ""),
                    "tree_hash": meta.get("tree_hash", ""),
                    "vrf_receipt": meta.get("vrf_receipt", ""),
                    "entity": meta.get("entity", ""),
                },
            )
        )
    ranked.sort(key=lambda pair: pair[0], reverse=True)
    items = [item for _, item in ranked]
    if limit is not None and limit > 0:
        return items[:limit]
    return items


def resolve_handoff_file(
    memory_root: Path,
    project: str,
    handoff_file: str | None = None,
) -> Path | None:
    """Resolve the newest dated handoff for project, or a specific earlier file for forking/rewinding."""
    root = memory_root.expanduser().resolve()
    hdir = (root / "Handoffs" / project).resolve()
    if not hdir.is_dir():
        if handoff_file:
            raise FileNotFoundError(f"No Handoffs directory found for project '{project}': {hdir}")
        return None
    raw_files = [p for p in hdir.iterdir() if p.is_file() and p.suffix.lower() == ".md"]
    ranked_files: list[tuple[tuple[str, str, int, str], Path]] = []
    for p in raw_files:
        created = ""
        try:
            meta, _, _ = parse_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
            created = meta.get("created", "")
        except OSError:
            pass
        ranked_files.append((_handoff_sort_key(p, created=created), p))
    ranked_files.sort(key=lambda pair: pair[0], reverse=True)
    files = [p for _, p in ranked_files]
    if not handoff_file:
        return files[0] if files else None

    raw = handoff_file.strip()
    if ".." in Path(raw).parts:
        raise ValueError(f"Invalid handoff_file path traversal: {handoff_file}")
    # Exact filename match first (or basename match inside hdir).
    target_name = Path(raw).name
    for p in files:
        if p.name == target_name or p.relative_to(root).as_posix() == raw.replace("\\", "/"):
            return p
    # Unique case-insensitive substring match for convenient forking (e.g. "2026-12-04" or slug).
    needle = raw.lower()
    matches = [p for p in files if needle in p.name.lower()]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        names = ", ".join(m.name for m in matches[:8])
        raise ValueError(f"Ambiguous handoff_file '{handoff_file}' matched {len(matches)} files: {names}")
    raise FileNotFoundError(f"Handoff file '{handoff_file}' not found under {hdir}")


def read_handoff_file(memory_root: Path, file_path: Path) -> dict[str, Any]:
    """Read a dated handoff Markdown file and parse its frontmatter, anchors, and full body."""
    root = memory_root.expanduser().resolve()
    text = file_path.read_text(encoding="utf-8", errors="replace")
    meta, body, _ = parse_frontmatter(text)
    if "memory_anchors" in meta:
        anchors = _parse_csv_list(meta.get("memory_anchors", ""))
    else:
        anchors = extract_memory_anchors(body)
    if "referenced_files" in meta:
        ref_files = _parse_csv_list(meta.get("referenced_files", ""))
    else:
        ref_files = extract_referenced_files(body)
    return {
        "source": "dated_file",
        "file": file_path.name,
        "rel_path": file_path.resolve().relative_to(root).as_posix(),
        "path": str(file_path.resolve()),
        "project": meta.get("project", ""),
        "entity": meta.get("entity", ""),
        "created": meta.get("created", ""),
        "title": meta.get("title", file_path.stem),
        "summary": _normalize_summary(meta.get("summary")),
        "head_sha": meta.get("head_sha", ""),
        "tree_hash": meta.get("tree_hash", ""),
        "vrf_receipt": meta.get("vrf_receipt", ""),
        "memory_anchors": anchors,
        "referenced_files": ref_files,
        "content": body.strip(),
    }


def save_handoff(
    memory_root: Path,
    project: str,
    summary: str = "",
    next_steps: list[str] | None = None,
    repo_head_sha: str | None = None,
    *,
    body: str | None = None,
    title: str | None = None,
    memory_anchors: list[str] | None = None,
    referenced_files: list[str] | None = None,
    vrf_receipt: str | None = None,
    update_hub_pointer: bool = True,
) -> dict[str, Any]:
    """Write a dated Markdown handoff under Handoffs/<Project>/ and update the hub pointer cleanly.

    Supports both:
    - Rich skill-authored Markdown via `body` (written verbatim with zero regex escaping hazards), and
    - Concise `summary` + `next_steps` calls (backward-compatible).
    """
    root = memory_root.expanduser().resolve()
    hub = root / "Projects" / project / f"{project}.md"
    if not hub.is_file():
        raise FileNotFoundError(f"Project hub not found: {hub}")

    body_clean = (body or "").strip()
    summary_clean = (summary or "").strip()
    if not body_clean and not summary_clean:
        raise ValueError("save_handoff requires either non-empty 'body' or 'summary'")

    hub_text = hub.read_text(encoding="utf-8", errors="replace")
    hub_meta, _, _ = parse_frontmatter(hub_text)
    entity = hub_meta.get("entity", "default")
    compartment = hub_meta.get("compartment", "private")
    tree_hash = hub_meta.get("tree_hash", "")
    resolved_sha = (repo_head_sha or "").strip() or _detect_git_head_sha(hub_meta.get("local_path", ""))

    now = dt.datetime.now()
    today = now.date().isoformat()
    created_iso = now.isoformat(timespec="seconds")
    stamp = now.strftime("%Y-%m-%d_%H%M")

    handoff_title = (title or "").strip()
    if not handoff_title:
        first_line = (summary_clean or body_clean).splitlines()[0].lstrip("#").strip()
        handoff_title = first_line[:90] if first_line else f"{project} Session Handoff"
    slug = _slugify_handoff_topic(handoff_title)

    if body_clean:
        md_body = body_clean
        if next_steps and "## Next Steps" not in body_clean and "**Next Steps:**" not in body_clean:
            bullets = "\n".join(_normalize_bullet_item(step) for step in next_steps if str(step).strip())
            if bullets:
                md_body += f"\n\n## Next Steps\n{bullets}"
    else:
        bullets = "\n".join(_normalize_bullet_item(step) for step in (next_steps or []) if str(step).strip())
        sha_line = f"- **HEAD SHA:** `{resolved_sha}`\n" if resolved_sha else ""
        md_body = f"# {project} — Session Handoff ({today})\n\n- **Updated:** `{today}`\n{sha_line}- **Summary:** {summary_clean}"
        if bullets:
            md_body += f"\n\n## Next Steps\n{bullets}"

    # Merge explicit + auto-extracted memory anchors (skipping IDs already archived at save time).
    archived_tokens = _collect_archived_anchor_tokens(root, project)
    anchors: list[str] = []
    for a in list(memory_anchors or []):
        tok = str(a).strip()
        if tok and tok not in anchors:
            anchors.append(tok)
    for a in extract_memory_anchors(md_body):
        tok = str(a).strip()
        if tok and tok not in anchors and tok not in archived_tokens:
            anchors.append(tok)
    ref_files: list[str] = []
    for rf in list(referenced_files or []) + extract_referenced_files(md_body):
        tok = str(rf).strip()
        if tok and tok not in ref_files:
            ref_files.append(tok)

    hdir = root / "Handoffs" / project
    hdir.mkdir(parents=True, exist_ok=True)
    candidate = hdir / f"{stamp}_{slug}.md"
    suffix_idx = 2
    while candidate.exists():
        candidate = hdir / f"{stamp}_{slug}_{suffix_idx:02d}.md"
        suffix_idx += 1

    vrf_val = (vrf_receipt or "").strip() or "pending"
    fm_summary = _normalize_summary(summary_clean)
    fm_lines = [
        "---",
        f'project: "{yaml_quote(project)}"',
        f'entity: "{yaml_quote(entity)}"',
        f'compartment: "{yaml_quote(compartment)}"',
        'note_type: "session_handoff"',
        f'created: "{yaml_quote(created_iso)}"',
        f'title: "{yaml_quote(handoff_title)}"',
        f'summary: "{yaml_quote(fm_summary)}"',
        f'head_sha: "{yaml_quote(resolved_sha)}"',
        f'tree_hash: "{yaml_quote(tree_hash)}"',
        f'vrf_receipt: "{yaml_quote(vrf_val)}"',
        f'memory_anchors: "{yaml_quote(", ".join(anchors))}"',
        f'referenced_files: "{yaml_quote(", ".join(ref_files))}"',
        "---",
    ]
    candidate.write_text("\n".join(fm_lines) + "\n\n" + md_body + "\n", encoding="utf-8")
    rel_handoff = candidate.relative_to(root).as_posix()

    if update_hub_pointer:
        pointer_summary = summary_clean or handoff_title
        pointer_bullets = "\n".join(_normalize_bullet_item(step) for step in (next_steps or []) if str(step).strip())
        sha_ptr = f"- **HEAD SHA:** `{resolved_sha}`\n" if resolved_sha else ""
        ptr_body = (
            f"- **Updated:** `{today}`\n"
            f"- **Latest Handoff:** [`{candidate.name}`](../../{rel_handoff})\n"
            f"{sha_ptr}"
            f"- **Summary:** {pointer_summary}"
        )
        if pointer_bullets:
            ptr_body += f"\n- **Next Steps:**\n{pointer_bullets}"
        replacement = f"{HANDOFF_START}\n{ptr_body}\n{HANDOFF_END}"

        new_hub_text, replaced = replace_last_marker_block(hub_text, HANDOFF_START, HANDOFF_END, replacement)
        if not replaced:
            new_hub_text = hub_text.rstrip() + f"\n\n## Session Handoff\n{replacement}\n"

        fm_updates = {"last_synced": today}
        if resolved_sha:
            fm_updates["repo_head_sha"] = resolved_sha
        new_hub_text = update_frontmatter_fields(new_hub_text, fm_updates)
        hub.write_text(new_hub_text, encoding="utf-8")

    return {
        "status": "ok",
        "project": project,
        "entity": entity,
        "handoff_file": str(candidate),
        "rel_path": rel_handoff,
        "hub_file": str(hub),
        "head_sha": resolved_sha,
        "vrf_receipt": vrf_val,
        "memory_anchors": anchors,
        "referenced_files": ref_files,
        "last_synced": today,
    }


def _run_git_fast(repo_dir: Path, args: list[str], timeout_s: float = 1.0) -> tuple[int, str]:
    return run_git(repo_dir, args, timeout_s=timeout_s)


def _resolve_project_for_cwd(memory_root: Path, cwd: Path | None) -> tuple[str | None, Path | None]:
    """Match cwd to the most specific Project Hub local_path (zero SQLite, read-only)."""
    if cwd is None:
        return None, None
    try:
        cwd_res = cwd.expanduser().resolve()
    except OSError:
        return None, None
    proj_dir = memory_root / "Projects"
    if not proj_dir.is_dir():
        return None, None
    best: tuple[int, str, Path] | None = None
    for pdir in sorted(proj_dir.iterdir()):
        if not pdir.is_dir():
            continue
        hub = pdir / f"{pdir.name}.md"
        if not hub.is_file():
            continue
        try:
            head_txt = hub.read_text(encoding="utf-8", errors="replace")[:2048]
        except OSError:
            continue
        meta, _, _ = parse_frontmatter(head_txt)
        lp = str(meta.get("local_path") or "").strip()
        if not lp:
            continue
        try:
            repo_res = Path(lp).expanduser().resolve()
        except OSError:
            continue
        if cwd_res == repo_res or repo_res in cwd_res.parents:
            depth = len(repo_res.parts)
            if best is None or depth > best[0]:
                best = (depth, pdir.name, repo_res)
    if best is None:
        return None, None
    return best[1], best[2]


def _latest_handoff_checkpoint(memory_root: Path, project: str) -> dict[str, str]:
    """Pick the newest handoff checkpoint across Handoffs/<Project>/ and inline SESSION-HANDOFF."""
    candidates: list[tuple[str, dict[str, str]]] = []
    dated = list_handoffs(memory_root, project)
    if dated:
        newest = dated[0]
        h_path = Path(newest["path"])
        if h_path.is_file():
            obj = read_handoff_file(memory_root, h_path)
            created = str(obj.get("created") or newest.get("created") or "")
            candidates.append(
                (
                    created,
                    {
                        "source": "dated_file",
                        "file": h_path.name,
                        "head_sha": str(obj.get("head_sha") or "").strip(),
                        "created": created[:10] if len(created) >= 10 else created,
                    },
                )
            )
    hub = read_project_hub_meta(memory_root, project)
    inline = str(hub.get("handoff") or "")
    if inline:
        sm = _HANDOFF_SHA_RE.search(inline)
        um = _HANDOFF_UPD_RE.search(inline)
        created = um.group(1).strip() if um else str(hub.get("last_synced") or "")
        sha = sm.group(1).strip() if sm else str(hub.get("repo_head_sha") or "").strip()
        candidates.append(
            (
                created,
                {
                    "source": "hub_inline",
                    "file": f"{project}.md",
                    "head_sha": sha,
                    "created": created[:10] if len(created) >= 10 else created,
                },
            )
        )
    if not candidates:
        return {"source": "none", "file": "", "head_sha": "", "created": ""}
    candidates.sort(key=lambda item: (item[0][:10], 1 if item[1]["source"] == "dated_file" else 0), reverse=True)
    return candidates[0][1]


def check_handoff_staleness(
    memory_root: Path,
    cwd: Path | None = None,
    *,
    now: dt.datetime | None = None,
    min_commits: int = 1,
    dirty_age_days: int = 3,
    project_hint: tuple[str, Path] | None = None,
) -> dict[str, Any]:
    """Stateless, zero-SQLite, read-only handoff staleness check (cross-cut S1 synthesis)."""
    root = memory_root.expanduser().resolve()
    cur_dt = now or dt.datetime.now()
    if project_hint is not None:
        project, repo_dir = project_hint
    else:
        project, repo_dir = _resolve_project_for_cwd(root, cwd)
    if not project or repo_dir is None or not (repo_dir / ".git").exists():
        return {"status": "skip", "project": project, "notice": None}

    rc_h, live_sha = _run_git_fast(repo_dir, ["rev-parse", "--short=12", "HEAD"])
    if rc_h != 0 or not live_sha:
        return {"status": "skip", "project": project, "notice": None}
    rc_br, branch = _run_git_fast(repo_dir, ["rev-parse", "--abbrev-ref", "HEAD"])
    branch_name = branch if rc_br == 0 and branch else "HEAD"
    rc_st, st_out = _run_git_fast(repo_dir, ["status", "--short"])
    dirty_cnt = len([ln for ln in st_out.splitlines() if ln.strip()]) if rc_st == 0 else 0

    cp = _latest_handoff_checkpoint(root, project)
    h_sha = cp["head_sha"]
    age_days = 0
    if cp["created"]:
        try:
            age_days = max(0, (cur_dt.date() - dt.date.fromisoformat(cp["created"][:10])).days)
        except ValueError:
            age_days = 0

    if not h_sha:
        return {
            "status": "missing",
            "project": project,
            "branch": branch_name,
            "live_head_sha": live_sha,
            "dirty_files": dirty_cnt,
            "notice": (
                f"[HOMUNCULUS HANDOFF MISSING] {project} ({branch_name}): no handoff SHA recorded "
                f"(live HEAD {live_sha[:7]}) — run kickstart or handoff to set baseline."
            ),
        }

    if live_sha.startswith(h_sha) or h_sha.startswith(live_sha):
        if dirty_cnt > 0 and age_days >= dirty_age_days:
            return {
                "status": "dirty_aged",
                "project": project,
                "branch": branch_name,
                "live_head_sha": live_sha,
                "handoff_head_sha": h_sha,
                "dirty_files": dirty_cnt,
                "age_days": age_days,
                "notice": (
                    f"[HOMUNCULUS HANDOFF STALE] {project} ({branch_name}): {dirty_cnt} uncommitted file(s) "
                    f"and last handoff is {age_days}d old ({cp['created']}) — save a handoff before context loss."
                ),
            }
        return {
            "status": "fresh",
            "project": project,
            "branch": branch_name,
            "live_head_sha": live_sha,
            "handoff_head_sha": h_sha,
            "commits_ahead": 0,
            "dirty_files": dirty_cnt,
            "age_days": age_days,
            "notice": None,
        }

    rc_anc, _ = _run_git_fast(repo_dir, ["merge-base", "--is-ancestor", h_sha, "HEAD"])
    if rc_anc != 0:
        return {
            "status": "diverged",
            "project": project,
            "branch": branch_name,
            "live_head_sha": live_sha,
            "handoff_head_sha": h_sha,
            "dirty_files": dirty_cnt,
            "notice": (
                f"[HOMUNCULUS HANDOFF STALE] {project} ({branch_name}): handoff {h_sha[:7]} diverged from "
                f"live HEAD {live_sha[:7]} (branch switch or rebase) — run kickstart to reconcile."
            ),
        }

    rc_cnt, cnt_s = _run_git_fast(repo_dir, ["rev-list", "--count", f"{h_sha}..HEAD"])
    commits = int(cnt_s) if (rc_cnt == 0 and cnt_s.isdigit()) else 1
    if commits >= min_commits:
        return {
            "status": "stale",
            "project": project,
            "branch": branch_name,
            "live_head_sha": live_sha,
            "handoff_head_sha": h_sha,
            "commits_ahead": commits,
            "dirty_files": dirty_cnt,
            "age_days": age_days,
            "notice": (
                f"[HOMUNCULUS HANDOFF STALE] {project} ({branch_name}): repo HEAD is {commits} "
                f"commit{'s' if commits != 1 else ''} ahead of last handoff ({h_sha[:7]} -> {live_sha[:7]}, "
                f"{cp['created'] or 'undated'}) — run kickstart before editing."
            ),
        }
    return {
        "status": "fresh",
        "project": project,
        "branch": branch_name,
        "live_head_sha": live_sha,
        "handoff_head_sha": h_sha,
        "commits_ahead": commits,
        "notice": None,
    }
