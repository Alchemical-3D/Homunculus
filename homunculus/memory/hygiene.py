"""Non-blocking memory hygiene linter & cleanroom principle promotion for Homunculus v2."""

from __future__ import annotations

import datetime as dt
import re
import stat
from pathlib import Path
from typing import Any

from homunculus.memory.handoffs import check_handoff_staleness
from homunculus.memory.store import parse_frontmatter
from homunculus.text_utils import WIKILINK_RE as _WIKILINK_RE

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

    # 5. Sync & report FTS5 index stats (lazy import keeps scan_vault_files zero-SQLite).
    from homunculus.memory.fts_index import MemoryIndex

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
