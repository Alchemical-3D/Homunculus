"""Pure-stdlib Homunculus v2 compatibility facade for optional pack scripts.

Replaces legacy v0.3.x `scripts/memory_gateway.py` by delegating memory recall,
hardware manifest upserts, and brief promotions directly to `homunculus.memory`.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any

from homunculus.config import resolve_memory_root
from homunculus.memory import MemoryIndex, add_lesson, recall
from homunculus.memory.store import read_project_hub_meta

MEMORY_SDK_VERSION = "HOMUNCULUS_V2"
VALID_DOMAINS = ("mechanical", "electrical", "firmware", "cabling", "software", "hybrid")

_HW_START = "<!-- AUTO-HARDWARE-TELEMETRY:START -->"
_HW_END = "<!-- AUTO-HARDWARE-TELEMETRY:END -->"


class MemoryGatewayError(RuntimeError):
    """Structured error raised by optional pack memory operations."""

    def __init__(self, code: str, message: str = "") -> None:
        self.code = code
        super().__init__(message or code)


def _resolve_root(memory_root: str | Path | None = None, workspace: str | Path | None = None) -> Path:
    if memory_root:
        p = Path(memory_root).expanduser().resolve()
        if p.exists():
            return p
    start = Path(workspace).expanduser() if workspace else None
    found = resolve_memory_root(start)
    if found is None:
        raise MemoryGatewayError("MEMORY_ROOT_NOT_FOUND", "Could not resolve <memory_root>.")
    return found


def upsert_hardware_manifest(
    project: str,
    md_content: str,
    *,
    allow_uninitialized_project: bool = True,
    memory_root: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """Write or update Projects/<Project>/<Project>_Hardware.md cleanly."""
    del homunculus_root
    root = _resolve_root(memory_root)
    proj_dir = root / "Projects" / project
    if not proj_dir.is_dir():
        if not allow_uninitialized_project:
            raise MemoryGatewayError("PROJECT_NOT_FOUND", f"Project directory not found: {proj_dir}")
        proj_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = proj_dir / f"{project}_Hardware.md"
    if manifest_path.is_file():
        existing = manifest_path.read_text(encoding="utf-8", errors="replace")
        if _HW_START in existing and _HW_END in existing and _HW_START in md_content and _HW_END in md_content:
            m_new = re.search(rf"{re.escape(_HW_START)}.*?{re.escape(_HW_END)}", md_content, flags=re.DOTALL)
            if m_new:
                updated = re.sub(
                    rf"{re.escape(_HW_START)}.*?{re.escape(_HW_END)}",
                    lambda _m: m_new.group(0),
                    existing,
                    flags=re.DOTALL,
                )
                manifest_path.write_text(updated, encoding="utf-8")
                return {"status": "ok", "manifest_path": str(manifest_path), "updated": True}
    manifest_path.write_text(md_content, encoding="utf-8")
    return {"status": "ok", "manifest_path": str(manifest_path), "updated": True}


def _discover_project_sources(root: Path, project: str, hub: dict[str, Any]) -> list[str]:
    """Return up to 3 authoritative source paths for a bound project (hub, software/hardware, README)."""
    sources: list[str] = []
    if project:
        proj_dir = root / "Projects" / project
        for name in (f"{project}.md", f"{project}_Software.md", f"{project}_Hardware.md"):
            cand = proj_dir / name
            if cand.is_file() and str(cand) not in sources:
                sources.append(str(cand))
        local_raw = str(hub.get("local_path") or "").strip()
        if local_raw:
            repo_p = Path(local_raw).expanduser()
            for doc in ("README.md", "ARCHITECTURE.md"):
                cand = repo_p / doc
                if cand.is_file() and str(cand) not in sources:
                    sources.append(str(cand))
    return sources[:3]


def _chunk_id_short(chunk: dict[str, Any]) -> str:
    raw = str(chunk.get("chunk_id") or "")
    parts = raw.split(":")
    if len(parts) >= 3 and parts[0] in ("LESSON", "PRINCIPLE"):
        return parts[2]
    if len(parts) >= 3 and parts[0] == "INV":
        return f"INV-{parts[2]}"
    return raw[:32]


def _capsule_1line(chunk: dict[str, Any]) -> str:
    title = str(chunk.get("title") or "").strip()
    body = " ".join(str(chunk.get("body") or "").split())
    text = f"{title}: {body}" if body and title not in body[: len(title) + 8] else (body or title)
    return (text[:157].rstrip() + "...") if len(text) > 160 else text


def get_context_pack(
    *,
    intent: str = "",
    project: str | None = None,
    entity: str | None = None,
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    top_k: int = 6,
    **_kwargs: Any,
) -> dict[str, Any]:
    """Assemble a compact FTS5 (+ opt-in embeddings) context pack in v1+v2 compatible shape."""
    root = _resolve_root(memory_root, workspace=workspace)
    proj = (project or "").strip()
    hub = read_project_hub_meta(root, proj) if proj else {"exists": False}
    eff_entity = (entity or "").strip() or str(hub.get("entity") or "default")
    compartment = str(hub.get("compartment") or "")

    res = recall(
        root,
        query=intent or (proj or "engineering"),
        project=proj or None,
        entity=eff_entity,
        top_k=top_k,
    )
    items = res.get("results", [])

    pinned_raw: list[dict[str, Any]] = []
    with MemoryIndex(root) as idx:
        pinned_raw = idx.get_pinned(entity=eff_entity, project=proj or None)

    tier0_pinned = [
        {
            "id": _chunk_id_short(c),
            "title": str(c.get("title") or ""),
            "anchor": f"{c.get('rel_path', '')}#L{c.get('line_start', 1)}-L{c.get('line_end', 1)}",
        }
        for c in pinned_raw
        if c.get("shelf") in ("project", "profile", "principles")
    ][:3]
    tier1_invariants = [
        {
            "id": _chunk_id_short(c),
            "title": str(c.get("title") or ""),
            "anchor": f"{c.get('rel_path', '')}#L{c.get('line_start', 1)}-L{c.get('line_end', 1)}",
        }
        for c in pinned_raw
        if c.get("shelf") == "invariants"
    ][:3]
    guardrail_matches = [
        {
            "id": _chunk_id_short(it),
            "kind": "invariant" if it.get("shelf") == "invariants" else "lesson",
            "tier": str(it.get("status") or "active"),
            "project": str(it.get("project") or proj),
            "is_sibling": bool(proj and it.get("project") and it.get("project") != proj),
            "score": it.get("score") or 0.0,
            "anchor": str(it.get("citation") or ""),
            "capsule_1line": _capsule_1line(it),
        }
        for it in items[:3]
    ]
    arch_sections = [
        {
            "id": _chunk_id_short(it),
            "section_key": str(it.get("shelf") or "project"),
            "heading": str(it.get("title") or ""),
            "anchor": str(it.get("citation") or ""),
            "summary": _capsule_1line(it),
            "quarantined": False,
        }
        for it in items
        if it.get("shelf") in ("hub", "invariants", "project", "standards")
    ][:3]

    proj_dir = root / "Projects" / proj if proj else None
    hw_present = bool(proj_dir and (proj_dir / f"{proj}_Hardware.md").is_file())
    sw_present = bool(proj_dir and (proj_dir / f"{proj}_Software.md").is_file())
    auth_sources = _discover_project_sources(root, proj, hub)

    return {
        "status": "ok",
        "sdk_version": MEMORY_SDK_VERSION,
        "memory_root": str(root),
        "project": proj,
        "entity": res.get("entity", eff_entity),
        "compartment": compartment,
        "items": items,
        "count": len(items),
        "envelope": {
            "checkpoint_worktree": "clean",
            "authoritative_sources": auth_sources,
        },
        "guardrails": {
            "ledger_memory_line": f"Homunculus v2 {res.get('retrieval_mode', 'fts5')} ({len(items)} hits, {len(pinned_raw)} pinned)",
            "tier0_pinned_active": tier0_pinned,
            "tier1_invariants": tier1_invariants,
            "matches": guardrail_matches,
        },
        "architecture": {
            "verified_sections": arch_sections,
        },
        "telemetry": {
            "hardware": {"present": hw_present, "top_cad_parts": [], "top_firmware_configs": [], "top_bom_rows": []},
            "software": {"present": sw_present, "top_modules": []},
        },
        "companions": [],
    }


def promote_document(
    brief_path: str | Path,
    *,
    target_surface: str = "project-extension",
    project: str = "",
    name: str = "",
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    symptom: str = "",
    root_cause: str = "",
    guardrail: str = "",
    trigger: str = "",
    steps: list[str] | str = "",
    verification_gate: str = "",
    **_kwargs: Any,
) -> dict[str, Any]:
    """Promote a verified study brief into writable Homunculus v2 Markdown memory."""
    src = Path(brief_path).expanduser().resolve()
    if not src.is_file():
        raise MemoryGatewayError("BRIEF_NOT_FOUND", f"Brief not found: {src}")
    root = _resolve_root(memory_root, workspace=workspace)
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", (name or src.stem).strip()).strip("_") or src.stem
    norm_surface = target_surface.replace("_", "-").lower().strip()
    stamp = dt.date.today().isoformat()

    if norm_surface == "lessons-learned" and project:
        add_res = add_lesson(
            root,
            project=project,
            title=slug,
            archetype="NOTE",
            symptom=symptom or f"Promoted study brief {src.name}",
            root_cause=root_cause or "Verified first-principles analysis.",
            guardrail=guardrail or "See promoted study brief.",
        )
        dest_str = str(add_res.get("file") or add_res.get("target_file") or "")
        return {
            "status": "ok",
            "promoted_to": dest_str,
            "destination": dest_str,
            "lessons_file": dest_str,
            "lesson_id": add_res.get("lesson_id", ""),
            "target_surface": norm_surface,
        }

    if norm_surface == "playbook" and project:
        pb_file = root / "Projects" / project / f"{project}_Playbooks.md"
        pb_file.parent.mkdir(parents=True, exist_ok=True)
        existing = pb_file.read_text(encoding="utf-8", errors="replace") if pb_file.is_file() else ""
        nums = [int(m.group(1)) for m in re.finditer(r"\bPB-[A-Z0-9]+-(\d+)\b", existing)]
        pb_id = f"PB-{project[:3].upper()}-{(max(nums) + 1) if nums else 1:02d}"
        if not existing:
            pb_file.write_text(
                f'---\nproject: "{project}"\nlast_synced: "{stamp}"\n---\n\n# {project} — Procedural Playbooks\n',
                encoding="utf-8",
            )
        step_lines = (
            "\n".join(f"  {i}. {st}" for i, st in enumerate(steps, 1))
            if isinstance(steps, list) and steps
            else f"  1. {steps or f'Follow verified procedure from promoted brief `{src.name}`.'}"
        )
        block = (
            f"\n### `{pb_id}` [ACTIVE] [NOTE] — {slug} (`{stamp}`)\n"
            f"- **Trigger / Task Pattern:** {trigger or f'Applying `{slug}` in `{project}`.'}\n"
            f"- **Ordered Execution Procedure:**\n{step_lines}\n"
            f"- **Verification Gate:** {verification_gate or 'Verified via `homunculus_verify`.'}\n"
        )
        with pb_file.open("a", encoding="utf-8") as fh:
            fh.write(block)
        dest_str = str(pb_file)
        return {
            "status": "ok",
            "promoted_to": dest_str,
            "destination": dest_str,
            "playbooks_file": dest_str,
            "playbook_id": pb_id,
            "target_surface": norm_surface,
        }

    if norm_surface == "standards":
        dest = root / "Standards_and_Specs" / f"{slug}.md"
    elif project:
        dest = root / "Projects" / project / f"{slug}.md"
    else:
        dest = root / "Standards_and_Specs" / f"{slug}.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    text = src.read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---"):
        text = f'---\nauthoritative: false\nlast_synced: "{stamp}"\n---\n\n' + text
    dest.write_text(text, encoding="utf-8")
    dest_str = str(dest)
    return {"status": "ok", "promoted_to": dest_str, "destination": dest_str, "target_surface": norm_surface}
