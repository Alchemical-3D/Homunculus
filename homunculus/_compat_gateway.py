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
from homunculus.memory import add_lesson, recall

MEMORY_SDK_VERSION = "HOMUNCULUS_V2"
VALID_DOMAINS = ("mechanical", "electrical", "firmware", "cabling", "software", "hybrid")

_HW_START = "<!-- AUTO-HARDWARE-TELEMETRY:START -->"
_HW_END = "<!-- AUTO-HARDWARE-TELEMETRY:END -->"


class MemoryGatewayError(RuntimeError):
    """Structured error raised by optional pack memory operations."""

    def __init__(self, code: str, message: str = "") -> None:
        self.code = code
        super().__init__(message or code)


def _resolve_root(memory_root: str | Path | None = None) -> Path:
    if memory_root:
        p = Path(memory_root).expanduser().resolve()
        if p.exists():
            return p
    found = resolve_memory_root()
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


def get_context_pack(
    *,
    intent: str = "",
    project: str | None = None,
    entity: str | None = None,
    memory_root: str | Path | None = None,
    top_k: int = 6,
    **_kwargs: Any,
) -> dict[str, Any]:
    """Assemble a compact FTS5 context pack via `homunculus.memory.recall_memory`."""
    root = _resolve_root(memory_root)
    res = recall(
        root,
        query=intent or (project or "engineering"),
        project=project,
        entity=entity,
        top_k=top_k,
    )
    items = res.get("results", [])
    return {
        "status": "ok",
        "sdk_version": MEMORY_SDK_VERSION,
        "memory_root": str(root),
        "project": project or "",
        "entity": res.get("entity", entity or ""),
        "items": items,
        "count": len(items),
    }


def promote_document(
    brief_path: str | Path,
    *,
    target_surface: str = "project-extension",
    project: str = "",
    name: str = "",
    memory_root: str | Path | None = None,
    symptom: str = "",
    root_cause: str = "",
    guardrail: str = "",
    **_kwargs: Any,
) -> dict[str, Any]:
    """Promote a verified study brief into writable Homunculus v2 Markdown memory."""
    src = Path(brief_path).expanduser().resolve()
    if not src.is_file():
        raise MemoryGatewayError("BRIEF_NOT_FOUND", f"Brief not found: {src}")
    root = _resolve_root(memory_root)
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", (name or src.stem).strip()).strip("_") or src.stem

    if target_surface == "lessons-learned" and project:
        add_res = add_lesson(
            root,
            project=project,
            title=slug,
            archetype="NOTE",
            symptom=symptom or f"Promoted study brief {src.name}",
            root_cause=root_cause or "Verified first-principles analysis.",
            guardrail=guardrail or "See promoted study brief.",
        )
        return {"status": "ok", "promoted_to": add_res.get("file", ""), "lesson_id": add_res.get("lesson_id", "")}

    if target_surface == "standards":
        dest = root / "Standards_and_Specs" / f"{slug}.md"
    elif project:
        dest = root / "Projects" / project / f"{slug}.md"
    else:
        dest = root / "Standards_and_Specs" / f"{slug}.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    text = src.read_text(encoding="utf-8", errors="replace")
    stamp = dt.date.today().isoformat()
    if not text.startswith("---"):
        text = f'---\nauthoritative: false\nlast_synced: "{stamp}"\n---\n\n' + text
    dest.write_text(text, encoding="utf-8")
    return {"status": "ok", "promoted_to": str(dest), "target_surface": target_surface}
