"""Non-blocking memory hygiene linter & cleanroom principle promotion for Homunculus v2."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import stat
import tempfile
from pathlib import Path
from typing import Any

from homunculus.memory.fts_index import MemoryIndex
from homunculus.memory.store import _WIKILINK_RE, parse_frontmatter

_USER_PATH_RE = re.compile(r"(?:/home/[A-Za-z0-9._-]+|/Users/[A-Za-z0-9._-]+|[A-Z]:\\Users\\[A-Za-z0-9._-]+)")
_MD_LINK_RE = re.compile(r"\]\(([^)]+)\)")
_FENCE_MARKER_RE = re.compile(r"^[ \t]*(```+|~~~+)")


def _strip_fenced_code_blocks(text: str) -> str:
    """Remove fenced Markdown code blocks line-by-line so code examples never trigger link alerts."""
    out: list[str] = []
    open_fence: str | None = None
    for line in (text or "").splitlines():
        m = _FENCE_MARKER_RE.match(line)
        if m:
            tok = m.group(1)
            if open_fence is None:
                open_fence = tok[0] * len(tok)
                continue
            if tok[0] == open_fence[0] and len(tok) >= len(open_fence):
                open_fence = None
                continue
        if open_fence is None:
            out.append(line)
    return "\n".join(out)


def _resolve_target_project(root: Path, src_md: Path, raw_target: str) -> str | None:
    """Resolve a Markdown link target (including relative `../` and Windows `\\`) to a project name."""
    tgt = (raw_target or "").strip().strip("<>").split("#", 1)[0].split("?", 1)[0].strip()
    if not tgt or "://" in tgt or tgt.startswith(("mailto:", "#")):
        return None
    norm = tgt.replace("\\", "/")
    try:
        resolved = (src_md.parent / norm).resolve()
        rel_parts = resolved.relative_to(root).parts
        if len(rel_parts) >= 2 and rel_parts[0] in ("Projects", "Handoffs"):
            return rel_parts[1]
    except (ValueError, OSError):
        pass
    m = re.search(r"(?:Projects|Handoffs)/([^/]+)/", norm)
    return m.group(1) if m else None


def _collect_project_entities(memory_root: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    proj_dir = memory_root / "Projects"
    if not proj_dir.is_dir():
        return mapping
    for p in sorted(proj_dir.iterdir()):
        if not p.is_dir():
            continue
        hub = p / f"{p.name}.md"
        if hub.is_file():
            meta, _, _ = parse_frontmatter(hub.read_text(encoding="utf-8", errors="replace"))
            mapping[p.name] = meta.get("entity", "default")
    return mapping


def scan_vault_files(memory_root: Path) -> list[dict[str, str]]:
    """Run read-only, zero-SQLite structural hygiene checks over <memory_root>/."""
    root = memory_root.expanduser().resolve()
    findings: list[dict[str, str]] = []
    project_entities = _collect_project_entities(root)

    # 1. Check for lingering 0444 read-only memory files (memory must stay writable in v2!).
    readonly_files: list[str] = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if any(part.startswith(".") for part in Path(rel).parts):
            continue
        try:
            if not (p.stat().st_mode & stat.S_IWUSR):
                readonly_files.append(rel)
        except OSError:
            continue
    for rel in readonly_files:
        findings.append(
            {
                "severity": "warn",
                "code": "UNEXPECTED_READONLY_MEMORY",
                "file": rel,
                "detail": "Memory file is read-only (0444); run `homunculus memory migrate` to unlock.",
            }
        )

    # 2. Check legacy governance_seal.json presence.
    legacy_seal = root / "Directory" / "governance_seal.json"
    if legacy_seal.exists():
        findings.append(
            {
                "severity": "warn",
                "code": "LEGACY_GOVERNANCE_SEAL_PRESENT",
                "file": "Directory/governance_seal.json",
                "detail": "Legacy v0.3.8 memory seal still present; run `homunculus memory migrate` to archive it.",
            }
        )

    # 3. Check cross-entity Markdown links & [[wikilinks]] across Projects/ and Handoffs/.
    for base_name in ("Projects", "Handoffs"):
        scan_dir = root / base_name
        if not scan_dir.is_dir():
            continue
        for proj_name, src_entity in project_entities.items():
            pdir = scan_dir / proj_name
            if not pdir.is_dir():
                continue
            for md in pdir.rglob("*.md"):
                rel = md.relative_to(root).as_posix()
                if "Quarantine" in Path(rel).parts:
                    continue
                cleaned = _strip_fenced_code_blocks(md.read_text(encoding="utf-8", errors="replace"))
                for target in _MD_LINK_RE.findall(cleaned):
                    dst_proj = _resolve_target_project(root, md, target)
                    if dst_proj:
                        dst_entity = project_entities.get(dst_proj)
                        if dst_entity and dst_entity != src_entity:
                            findings.append(
                                {
                                    "severity": "error",
                                    "code": "CROSS_ENTITY_LINK",
                                    "file": rel,
                                    "detail": f"Entity '{src_entity}' links to '{dst_proj}' (entity '{dst_entity}').",
                                }
                            )
                for wl in _WIKILINK_RE.findall(cleaned):
                    wl_norm = wl.strip().replace("\\", "/")
                    if not wl_norm:
                        continue
                    stem = Path(wl_norm).stem if ("/" in wl_norm or wl_norm.endswith(".md")) else wl_norm
                    if not stem or (md.parent / f"{stem}.md").is_file():
                        continue
                    dst_proj = _resolve_target_project(root, md, wl_norm) if "/" in wl_norm else None
                    if not dst_proj:
                        for other_proj in project_entities:
                            if stem == other_proj or stem.startswith(other_proj + "_"):
                                dst_proj = other_proj
                                break
                    if dst_proj:
                        dst_entity = project_entities.get(dst_proj)
                        if dst_entity and dst_entity != src_entity:
                            findings.append(
                                {
                                    "severity": "error",
                                    "code": "CROSS_ENTITY_LINK",
                                    "file": rel,
                                    "detail": f"Entity '{src_entity}' wikilinks to '{dst_proj}' (entity '{dst_entity}').",
                                }
                            )

    # 4. Check Principles/ for cleanroom bleed (user paths or project/entity stems).
    prin_dir = root / "Principles"
    if prin_dir.is_dir():
        forbidden_names = {p for p in project_entities if len(p) >= 5}
        for md in prin_dir.rglob("*.md"):
            rel = md.relative_to(root).as_posix()
            text = md.read_text(encoding="utf-8", errors="replace")
            if _USER_PATH_RE.search(text):
                findings.append(
                    {
                        "severity": "error",
                        "code": "PRINCIPLE_PATH_BLEED",
                        "file": rel,
                        "detail": "Local workstation user path detected in cleanroom Principles/.",
                    }
                )
            for pname in sorted(forbidden_names):
                if re.search(rf"\b{re.escape(pname)}\b", text):
                    findings.append(
                        {
                            "severity": "warn",
                            "code": "PRINCIPLE_PROJECT_BLEED",
                            "file": rel,
                            "detail": f"Project identifier '{pname}' appears inside cleanroom Principles/.",
                        }
                    )
    return findings


def audit_vault(memory_root: Path) -> dict[str, Any]:
    """Run fast, non-blocking hygiene checks over <memory_root>/."""
    root = memory_root.expanduser().resolve()
    findings = scan_vault_files(root)

    # 5. Sync & report FTS5 index stats.
    with MemoryIndex(root) as idx:
        idx.sync()
        idx_stats = idx.stats()

    errors = [f for f in findings if f["severity"] == "error"]
    warnings = [f for f in findings if f["severity"] == "warn"]
    staleness_list: list[dict[str, Any]] = []
    proj_dir = root / "Projects"
    repo_targets: list[tuple[str, Path]] = []
    if proj_dir.is_dir():
        for pdir in sorted(proj_dir.iterdir()):
            if not pdir.is_dir():
                continue
            hub = pdir / f"{pdir.name}.md"
            if not hub.is_file():
                continue
            meta, _, _ = parse_frontmatter(hub.read_text(encoding="utf-8", errors="replace")[:2048])
            lp = str(meta.get("local_path") or "").strip()
            if lp:
                rp = Path(lp).expanduser()
                if rp.is_dir() and (rp / ".git").exists():
                    repo_targets.append((pdir.name, rp))
    if repo_targets:
        from concurrent.futures import ThreadPoolExecutor

        def _probe(item: tuple[str, Path]) -> dict[str, Any]:
            pname, rpath = item
            return check_handoff_staleness(root, rpath, project_hint=(pname, rpath))

        with ThreadPoolExecutor(max_workers=min(8, len(repo_targets))) as pool:
            for st in pool.map(_probe, repo_targets):
                if st.get("status") not in ("fresh", "skip"):
                    staleness_list.append(st)
    return {
        "status": "ok" if not errors else "issues_found",
        "memory_root": str(root),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "findings": findings,
        "handoff_staleness": staleness_list,
        "index": idx_stats,
    }


def _weekly_state_dir(
    state_dir: Path | None = None,
    *,
    allow_tmp_fallback: bool = True,
) -> Path:
    if state_dir is not None:
        target = state_dir.expanduser() / "weekly"
    else:
        # Intentionally ignore client-specific PLUGIN_DATA so hooks, MCP, and CLI
        # always share one canonical per-vault state file across all runners.
        env_base = os.environ.get("HOMUNCULUS_HOOK_STATE_DIR")
        if env_base:
            target = Path(env_base).expanduser() / "hook_state" / "weekly"
        else:
            target = Path.home() / ".cache" / "homunculus" / "weekly"
    try:
        target.mkdir(parents=True, exist_ok=True)
        return target
    except OSError:
        if not allow_tmp_fallback:
            raise
        fallback = Path(tempfile.gettempdir()) / "homunculus_hook_state" / "weekly"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


def _weekly_state_file(
    memory_root: Path,
    state_dir: Path | None = None,
    *,
    allow_tmp_fallback: bool = True,
) -> Path:
    key = hashlib.sha256(str(memory_root.expanduser().resolve()).encode("utf-8")).hexdigest()[:12]
    return _weekly_state_dir(state_dir, allow_tmp_fallback=allow_tmp_fallback) / f"cleanup_{key}.json"


def _iso_week_label(now: dt.datetime) -> str:
    iso = now.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def _snapshot_vault_md(memory_root: Path) -> dict[str, str]:
    """Read-only CRLF-normalized SHA-256 snapshot of active memory Markdown files (excluding dot-dirs & Handoffs/)."""
    root = memory_root.expanduser().resolve()
    snap: dict[str, str] = {}
    if not root.is_dir():
        return snap
    for md in sorted(root.rglob("*.md")):
        rel = md.relative_to(root).as_posix()
        parts = Path(rel).parts
        if any(p.startswith(".") for p in parts):
            continue
        if parts and parts[0] == "Handoffs":
            continue
        try:
            raw = md.read_bytes().replace(b"\r\n", b"\n")
            snap[rel] = hashlib.sha256(raw).hexdigest()
        except OSError:
            continue
    return snap


def _diff_snapshots(baseline: dict[str, str], current: dict[str, str]) -> list[str]:
    changed: list[str] = []
    for rel, sig in current.items():
        if baseline.get(rel) != sig:
            changed.append(rel)
    for rel in baseline:
        if rel not in current:
            changed.append(f"{rel} (deleted)")
    changed.sort()
    return changed


def _format_weekly_notice(state: dict[str, Any]) -> str:
    since = state.get("pending_since") or "this week"
    changed_n = int(state.get("changed_total") or len(state.get("changed_files") or []))
    err_n = int(state.get("structural_error_count") or 0)
    warn_n = int(state.get("structural_warning_count") or 0)
    parts: list[str] = []
    if changed_n:
        parts.append(f"{changed_n} file{'s' if changed_n != 1 else ''} changed")
    if err_n or warn_n:
        issue_n = err_n + warn_n
        parts.append(f"{issue_n} structural issue{'s' if issue_n != 1 else ''}")
    summary = ", ".join(parts) if parts else "review due"
    return (
        f"[HOMUNCULUS WEEKLY CLEANUP] Ready since {since} ({summary}) — "
        'discuss cleanup when ready, or say "skip weekly cleanup" to clear until next Monday.'
    )


def _save_weekly_state(path: Path, state: dict[str, Any]) -> None:
    tmp = path.parent / f".{path.name}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    tmp.replace(path)


def _load_weekly_state(path: Path) -> dict[str, Any]:
    if path.is_file():
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(obj, dict):
                return obj
        except (OSError, json.JSONDecodeError):
            pass
    return {}


def check_weekly_cleanup(
    memory_root: Path,
    *,
    state_dir: Path | None = None,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Zero-daemon lazy 7-day (Sunday->Monday ISO week) read-only weekly cleanup gate.

    Never writes into <memory_root>/ or opens SQLite. State is keyed per vault outside the vault.
    """
    root = memory_root.expanduser().resolve()
    cur_dt = now or dt.datetime.now()
    cur_week = _iso_week_label(cur_dt)
    state_path = _weekly_state_file(root, state_dir=state_dir)
    state = _load_weekly_state(state_path)

    # First-ever run for this vault: record clean baseline without nagging on Day 1.
    if not state:
        snap = _snapshot_vault_md(root)
        init_state: dict[str, Any] = {
            "memory_root": str(root),
            "last_addressed_week": cur_week,
            "last_addressed_ts": cur_dt.timestamp(),
            "baseline_files": snap,
            "pending": False,
            "pending_since": "",
            "pending_week": "",
            "changed_files": [],
            "changed_total": 0,
            "structural_error_count": 0,
            "structural_warning_count": 0,
            "findings": [],
            "last_checked_ts": cur_dt.timestamp(),
        }
        try:
            _save_weekly_state(state_path, init_state)
        except OSError:
            pass
        return {
            "status": "ok",
            "memory_root": str(root),
            "current_week": cur_week,
            "pending": False,
            "initialized": True,
            "changed_total": 0,
            "changed_files": [],
            "structural_error_count": 0,
            "structural_warning_count": 0,
            "findings": [],
            "notice": None,
        }

    # Fast path 1: already pending in the current ISO week -> zero re-scan.
    if state.get("pending") and state.get("pending_week") == cur_week:
        return {
            "status": "pending",
            "memory_root": str(root),
            "current_week": cur_week,
            "pending": True,
            "pending_since": state.get("pending_since", ""),
            "pending_week": cur_week,
            "changed_total": int(state.get("changed_total") or 0),
            "changed_files": list(state.get("changed_files") or []),
            "structural_error_count": int(state.get("structural_error_count") or 0),
            "structural_warning_count": int(state.get("structural_warning_count") or 0),
            "findings": list(state.get("findings") or []),
            "notice": _format_weekly_notice(state),
        }

    # Fast path 2: clean and still inside the already-addressed Mon-Sun week -> zero scan.
    if not state.get("pending") and state.get("last_addressed_week") == cur_week:
        return {
            "status": "ok",
            "memory_root": str(root),
            "current_week": cur_week,
            "pending": False,
            "last_addressed_week": cur_week,
            "changed_total": 0,
            "changed_files": [],
            "structural_error_count": 0,
            "structural_warning_count": 0,
            "findings": [],
            "notice": None,
        }

    # New Monday ISO week rolled over: run read-only snapshot diff + zero-SQLite structural scan.
    baseline = state.get("baseline_files") if isinstance(state.get("baseline_files"), dict) else {}
    current_snap = _snapshot_vault_md(root)
    changed = _diff_snapshots(baseline, current_snap)
    findings = scan_vault_files(root)
    err_cnt = sum(1 for f in findings if f.get("severity") == "error")
    warn_cnt = sum(1 for f in findings if f.get("severity") == "warn")

    if not changed and not findings:
        new_state = {
            **state,
            "last_addressed_week": cur_week,
            "last_checked_ts": cur_dt.timestamp(),
            "pending": False,
            "pending_since": "",
            "pending_week": "",
            "changed_files": [],
            "changed_total": 0,
            "structural_error_count": 0,
            "structural_warning_count": 0,
            "findings": [],
        }
        try:
            _save_weekly_state(state_path, new_state)
        except OSError:
            pass
        return {
            "status": "ok",
            "memory_root": str(root),
            "current_week": cur_week,
            "pending": False,
            "last_addressed_week": cur_week,
            "changed_total": 0,
            "changed_files": [],
            "structural_error_count": 0,
            "structural_warning_count": 0,
            "findings": [],
            "notice": None,
        }

    pending_since = str(state.get("pending_since") or "").strip() or cur_dt.date().isoformat()
    new_state = {
        **state,
        "memory_root": str(root),
        "pending": True,
        "pending_since": pending_since,
        "pending_week": cur_week,
        "changed_files": changed[:40],
        "changed_total": len(changed),
        "structural_error_count": err_cnt,
        "structural_warning_count": warn_cnt,
        "findings": findings[:15],
        "last_checked_ts": cur_dt.timestamp(),
    }
    try:
        _save_weekly_state(state_path, new_state)
    except OSError:
        pass
    return {
        "status": "pending",
        "memory_root": str(root),
        "current_week": cur_week,
        "pending": True,
        "pending_since": pending_since,
        "pending_week": cur_week,
        "changed_total": len(changed),
        "changed_files": changed[:40],
        "structural_error_count": err_cnt,
        "structural_warning_count": warn_cnt,
        "findings": findings[:15],
        "notice": _format_weekly_notice(new_state),
    }


def ack_weekly_cleanup(
    memory_root: Path,
    *,
    state_dir: Path | None = None,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Mark the current week's cleanup addressed/dismissed and stamp a fresh read-only baseline."""
    root = memory_root.expanduser().resolve()
    cur_dt = now or dt.datetime.now()
    cur_week = _iso_week_label(cur_dt)
    try:
        state_path = _weekly_state_file(root, state_dir=state_dir, allow_tmp_fallback=False)
        snap = _snapshot_vault_md(root)
        new_state: dict[str, Any] = {
            "memory_root": str(root),
            "last_addressed_week": cur_week,
            "last_addressed_ts": cur_dt.timestamp(),
            "baseline_files": snap,
            "pending": False,
            "pending_since": "",
            "pending_week": "",
            "changed_files": [],
            "changed_total": 0,
            "structural_error_count": 0,
            "structural_warning_count": 0,
            "findings": [],
            "last_checked_ts": cur_dt.timestamp(),
        }
        _save_weekly_state(state_path, new_state)
    except OSError as exc:
        raise OSError(
            f"Cannot persist weekly cleanup acknowledgment to canonical state dir ({exc}). "
            "Re-run outside a read-only sandbox or call homunculus_memory(action='weekly_cleanup', ack=True)."
        ) from exc
    return {
        "status": "ok",
        "memory_root": str(root),
        "pending": False,
        "last_addressed_week": cur_week,
        "files_baselined": len(snap),
    }


def promote_principle(
    memory_root: Path,
    title: str,
    context: str,
    rule: str,
    *,
    archetype: str = "TRAP",
    scope: str = "global",
    principle_id: str | None = None,
) -> dict[str, Any]:
    """Append a decontaminated cross-cutting principle to Principles/Engineering_Principles.md."""
    root = memory_root.expanduser().resolve()
    combined = f"{title}\n{context}\n{rule}"
    if _USER_PATH_RE.search(combined):
        raise ValueError("[PRINCIPLE_ENTITY_BLEED_BLOCKED] Local workstation user path detected in principle text.")
    project_entities = _collect_project_entities(root)
    for pname in sorted(project_entities):
        if len(pname) >= 5 and re.search(rf"\b{re.escape(pname)}\b", combined):
            raise ValueError(
                f"[PRINCIPLE_ENTITY_BLEED_BLOCKED] Project identifier '{pname}' cannot be promoted into cleanroom Principles/."
            )

    target = root / "Principles" / "Engineering_Principles.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.is_file():
        today = dt.date.today().isoformat()
        target.write_text(
            f"---\ntitle: \"Cross-Cutting Engineering Principles\"\nentity: \"shared\"\ncompartment: \"cleanroom\"\nauthoritative: false\nlast_synced: \"{today}\"\n---\n\n"
            "# Cross-Cutting Engineering Principles (`PRIN-xxx`)\n",
            encoding="utf-8",
        )

    existing = target.read_text(encoding="utf-8", errors="replace")
    if principle_id:
        pid = principle_id
    else:
        nums = [int(m.group(1)) for m in re.finditer(r"\bPRIN-(\d+)\b", existing)]
        pid = f"PRIN-{(max(nums) + 1) if nums else 1:02d}"

    today = dt.date.today().isoformat()
    block = (
        f"\n### `{pid}` [ACTIVE] [{archetype.upper()}] — {title} (`{today}`)\n"
        f"- **Scope:** `{scope}`\n"
        f"- **Context:** {context}\n"
        f"- **Transferable Rule:** {rule}\n"
    )
    with target.open("a", encoding="utf-8") as fh:
        fh.write(block)
    return {"status": "ok", "principle_id": pid, "target_file": str(target)}


_HANDOFF_SHA_RE = re.compile(r"\*\*HEAD SHA:\*\*\s*`([^`]+)`")
_HANDOFF_UPD_RE = re.compile(r"\*\*Updated:\*\*\s*`([^`]+)`")


def _run_git_fast(repo_dir: Path, args: list[str], timeout_s: float = 1.0) -> tuple[int, str]:
    import subprocess

    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_dir), *args],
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
        return 1, ""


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
    from homunculus.memory.store import list_handoffs, read_handoff_file, read_project_hub_meta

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
