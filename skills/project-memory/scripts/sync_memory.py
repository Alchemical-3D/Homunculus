#!/usr/bin/env python3
"""
Homunculus Dual-Mode Engineering Memory Manager & Containment Auditor (`sync_memory.py`).

Governing Priority Law:
    1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed
Supported Operating Systems:
    Windows, macOS, and Linux (100% Python 3.10+ standard library; zero PyYAML/pip dependencies).

Key Architectural Guarantees:
    - Fixes Parent Flaw PF-01: Uses pure-stdlib YAML frontmatter parsing/serialization (zero `import yaml`).
    - Fixes Parent Flaw PF-03: Scaffolds all memory notes from editable `Homunculus/templates/memory/*.md`.
    - Separate Domain Telemetry Functions:
        1. `sync_hardware_telemetry()` (`--sync-hardware`) -> `<Project>_Hardware.md`
        2. `sync_software_telemetry()` (`--sync-software`) -> `<Project>_Software.md`
    - Multi-Customer / Peer-Entity Containment (`--audit`):
        Detects and blocks `[CROSS_ENTITY_CONTAMINATION]` across projects belonging to different `entity:` scopes.
    - First-Class Quarantine Zone (`Quarantine/` + `## Quarantine Zone`) and Per-Project `Templates/`.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
HOMUNCULUS_ROOT = SCRIPT_DIR.parents[2]
if str(HOMUNCULUS_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(HOMUNCULUS_ROOT / "scripts"))

import homunculus_paths  # noqa: E402

FRONTMATTER_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
CHECKBOX_LINE_RE = re.compile(r"^\s*-\s*\[([ xX])\]\s+")
STEP_CARTESIAN_PT_RE = re.compile(
    r"CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)\s*\)\s*\)"
)
STEP_CIRCLE_RADIUS_RE = re.compile(r"CIRCLE\s*\(\s*'[^']*'\s*,\s*#[0-9]+\s*,\s*([-+0-9.eE]+)\s*\)")
CFG_SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]\s*$")
CFG_KV_RE = re.compile(r"^\s*([a-zA-Z0-9_]+)\s*[:=]\s*(.+?)\s*$")

IGNORED_TREE_DIRS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    ".venv",
    "venv",
    ".tox",
    ".eggs",
    "build",
    "dist",
}


def today_iso() -> str:
    return dt.date.today().isoformat()


def sanitize_entity_filename(entity: str) -> str:
    """Convert an entity/client name into a filesystem-safe identifier."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", entity.strip())
    return cleaned.strip("_") or "Default_Entity"


def parse_stdlib_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse simple YAML frontmatter using 100% Python stdlib (fixes PF-01)."""
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    raw_fm = match.group(1)
    body = text[match.end() :]
    meta: dict[str, Any] = {}
    for line in raw_fm.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, val = stripped.split(":", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            val = val[1:-1]
        if val.lower() == "true":
            meta[key] = True
        elif val.lower() == "false":
            meta[key] = False
        else:
            meta[key] = val
    return meta, body


def update_frontmatter_fields(text: str, updates: dict[str, Any]) -> str:
    """Update specific YAML frontmatter keys in-place without PyYAML."""
    match = FRONTMATTER_RE.match(text)
    if not match:
        lines = ["---"]
        for k, v in updates.items():
            lines.append(f'{k}: "{v}"' if isinstance(v, str) else f"{k}: {str(v).lower()}")
        lines.append("---\n")
        return "\n".join(lines) + text

    raw_lines = match.group(1).splitlines()
    body = text[match.end() :]
    seen: set[str] = set()
    out_lines: list[str] = []
    for line in raw_lines:
        if ":" in line and not line.lstrip().startswith("#"):
            k = line.split(":", 1)[0].strip()
            if k in updates:
                v = updates[k]
                formatted = f'{k}: "{v}"' if isinstance(v, str) else f"{k}: {str(v).lower()}"
                out_lines.append(formatted)
                seen.add(k)
                continue
        out_lines.append(line)
    for k, v in updates.items():
        if k not in seen:
            formatted = f'{k}: "{v}"' if isinstance(v, str) else f"{k}: {str(v).lower()}"
            out_lines.append(formatted)
    return "---\n" + "\n".join(out_lines) + "\n---\n" + body


def replace_marker_block(text: str, marker_name: str, new_inner: str) -> str:
    """Replace content between <!-- MARKER:START --> and <!-- MARKER:END -->."""
    start_tag = f"<!-- {marker_name}:START -->"
    end_tag = f"<!-- {marker_name}:END -->"
    pattern = re.compile(
        re.escape(start_tag) + r".*?" + re.escape(end_tag),
        re.DOTALL,
    )
    replacement = f"{start_tag}\n{new_inner.rstrip()}\n{end_tag}"
    if pattern.search(text):
        return pattern.sub(lambda _m: replacement, text, count=1)
    return text.rstrip() + f"\n\n{replacement}\n"


def extract_marker_block(text: str, marker_name: str) -> str:
    """Extract content between <!-- MARKER:START --> and <!-- MARKER:END --> if present."""
    start_tag = f"<!-- {marker_name}:START -->"
    end_tag = f"<!-- {marker_name}:END -->"
    pattern = re.compile(
        re.escape(start_tag) + r"(.*?)" + re.escape(end_tag),
        re.DOTALL,
    )
    match = pattern.search(text)
    return match.group(1).strip() if match else ""


def get_git_worktree_state(repo_path: Path) -> tuple[str, list[str]]:
    """Return ('clean' or 'dirty (<N> files)', list_of_changed_paths) for a git repo."""
    if not repo_path.is_dir() or not (repo_path / ".git").exists():
        return "untracked", []
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_path), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if proc.returncode == 0:
            lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
            if not lines:
                return "clean", []
            return f"dirty ({len(lines)} files)", lines
    except Exception:
        pass
    return "untracked", []


def _sanitize_handoff_checkboxes(text: str) -> str:
    """
    Convert accidental `- [ ]` / `- [x]` lines inside a SESSION-HANDOFF block into
    `- [OPEN]` / `- [DONE]` bullets so multi-paragraph handoffs never violate
    `CHECKBOX_IN_PROJECT_HUB` (preserving single-writer Task Umbrellas).
    """
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            out.append(line)
            continue
        if not in_fence:
            m = re.match(r"^(\s*-\s*)\[([ xX])\](\s+.*)$", line)
            if m:
                tag = "[DONE]" if m.group(2).lower() == "x" else "[OPEN]"
                out.append(f"{m.group(1)}{tag}{m.group(3)}")
                continue
        out.append(line)
    return "\n".join(out)


def render_template(template_name: str, context: dict[str, str], memory_root: Path | None = None) -> str:
    """Load template from <memory_root>/Templates/ if customized, else Homunculus/templates/memory/."""
    candidate_paths: list[Path] = []
    if memory_root is not None:
        candidate_paths.append(memory_root / "Templates" / template_name)
    candidate_paths.append(HOMUNCULUS_ROOT / "templates" / "memory" / template_name)

    template_text = ""
    for p in candidate_paths:
        if p.is_file():
            template_text = p.read_text(encoding="utf-8")
            break
    if not template_text:
        raise FileNotFoundError(f"Memory template not found: {template_name}")

    rendered = template_text
    for key, val in context.items():
        rendered = rendered.replace(f"{{{{{key}}}}}", str(val))
    return rendered


def get_git_head_sha(repo_path: Path) -> str:
    """Return short git HEAD SHA or 'UNTRACKED' if not a git repo (fast <10ms check)."""
    if not repo_path.is_dir() or not (repo_path / ".git").exists():
        return "UNTRACKED"
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_path), "rev-parse", "--short=12", "HEAD"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except Exception:
        pass
    return "UNTRACKED"


def build_repo_auto_tree(repo_path: Path, max_depth: int = 3, max_entries: int = 160) -> tuple[str, str]:
    """Generate a deterministic POSIX file tree and SHA-256 tree_hash for repo_path."""
    if not repo_path.is_dir():
        return f"Repository path not found on disk: {repo_path.as_posix()}", "MISSING"

    rel_entries: list[str] = []
    for root, dirs, files in os.walk(repo_path):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_TREE_DIRS and not d.startswith(".cache"))
        rel_dir = Path(root).relative_to(repo_path)
        depth = 0 if str(rel_dir) == "." else len(rel_dir.parts)
        if depth > max_depth:
            dirs[:] = []
            continue
        if str(rel_dir) != ".":
            rel_entries.append(f"{rel_dir.as_posix()}/")
        for f in sorted(files):
            if f.startswith(".") and f not in (".cursorignore", ".claudeignore", ".geminiignore", ".gitignore"):
                continue
            rel_file = (rel_dir / f).as_posix() if str(rel_dir) != "." else f
            rel_entries.append(rel_file)
            if len(rel_entries) >= max_entries:
                break
        if len(rel_entries) >= max_entries:
            break

    digest = hashlib.sha256("\n".join(rel_entries).encode("utf-8")).hexdigest()[:12]
    head_sha = get_git_head_sha(repo_path)
    lines = [
        "```text",
        f"Repository: {repo_path.name} | HEAD SHA: {head_sha} | Tree Hash: {digest}",
    ]
    for entry in rel_entries:
        lines.append(f"  {entry}")
    if len(rel_entries) >= max_entries:
        lines.append(f"  ... (truncated at {max_entries} entries)")
    lines.append("```")
    return "\n".join(lines), digest


def init_memory_root(
    memory_root: Path,
    mode: str = "headless",
    default_entity: str = "Default_Entity",
    title: str = "Engineering Memory",
) -> dict[str, Any]:
    """Scaffold a Dual-Mode (`headless` or `obsidian`) memory root directory."""
    memory_root = memory_root.resolve()
    for subdir in ("Projects", "Tasks", "Standards_and_Specs", "Templates", "Diagrams"):
        (memory_root / subdir).mkdir(parents=True, exist_ok=True)

    # Copy canonical templates from Homunculus/templates/memory/ into <memory_root>/Templates/
    src_templates = HOMUNCULUS_ROOT / "templates" / "memory"
    copied_templates: list[str] = []
    if src_templates.is_dir():
        for tmpl in sorted(src_templates.glob("*.md")):
            dst = memory_root / "Templates" / tmpl.name
            if not dst.exists():
                shutil.copy2(tmpl, dst)
                copied_templates.append(str(dst))

    ctx = {
        "MEMORY_TITLE": title,
        "MEMORY_MODE": mode,
        "DEFAULT_ENTITY": default_entity,
        "DATE": today_iso(),
    }
    readme_path = memory_root / "README.md"
    if not readme_path.exists():
        readme_path.write_text(render_template("Memory_Map_README.md", ctx, memory_root), encoding="utf-8")

    standards_path = memory_root / "Standards_and_Specs" / "Standards_Index.md"
    if not standards_path.exists():
        standards_path.write_text(render_template("Global_Standards_Index.md", ctx, memory_root), encoding="utf-8")

    if mode == "obsidian":
        _write_obsidian_extras(memory_root)

    return {
        "status": "PASS",
        "memory_root": str(memory_root),
        "mode": mode,
        "default_entity": default_entity,
        "templates_seeded": len(copied_templates),
    }


def _write_obsidian_extras(memory_root: Path) -> list[str]:
    """Create optional Obsidian `.base` view files when operating in `obsidian` vault mode."""
    projects_base = memory_root / "Projects" / "Projects_Directory.base"
    base_content = (
        "filters:\n"
        '  and:\n'
        '    - file.inFolder("Projects")\n'
        '    - file.ext == "md"\n'
        "views:\n"
        "  - type: table\n"
        "    name: All Indexed Projects\n"
        "    order:\n"
        "      - file.name\n"
        "      - entity\n"
        "      - compartment\n"
        "      - project_type\n"
        "      - status\n"
    )
    projects_base.write_text(base_content, encoding="utf-8")
    return [str(projects_base)]


def convert_memory_mode(memory_root: Path, target_mode: str) -> dict[str, Any]:
    """Switch an existing memory tree between `headless` and `obsidian` modes non-destructively."""
    readme_path = memory_root / "README.md"
    if readme_path.is_file():
        updated = update_frontmatter_fields(
            readme_path.read_text(encoding="utf-8"),
            {"memory_mode": target_mode, "last_synced": today_iso()},
        )
        readme_path.write_text(updated, encoding="utf-8")

    extras: list[str] = []
    base_file = memory_root / "Projects" / "Projects_Directory.base"
    if target_mode == "obsidian":
        extras = _write_obsidian_extras(memory_root)
    elif target_mode == "headless" and base_file.is_file():
        base_file.unlink()

    return {
        "status": "PASS",
        "memory_root": str(memory_root),
        "converted_to": target_mode,
        "obsidian_extras": extras,
    }


def init_project(
    memory_root: Path,
    project_name: str,
    repo_path: Path | None = None,
    project_type: str = "software",
    entity: str = "Default_Entity",
    compartment: str = "private",
) -> dict[str, Any]:
    """
    Scaffold a self-contained project folder under `<memory_root>/Projects/<Project>/`:
      - `<Project>.md` (Hub Dossier + `AUTO-TREE` + `Quarantine Zone`)
      - `<Project>_Hardware.md` (if `project_type` in `("hardware", "hybrid")`)
      - `<Project>_Software.md` (if `project_type` in `("software", "hybrid")`)
      - `<Project>_Lessons_Learned.md`
      - `Templates/` (Per-project custom deliverable templates folder)
      - `Quarantine/Quarantine_README.md` (`quarantine: true` unverified holding zone)
      - Registers project inside `Tasks/<Entity>_Tasks.md` and `<memory_root>/README.md`.
    """
    memory_root = memory_root.resolve()
    if not (memory_root / "Projects").is_dir():
        init_memory_root(memory_root, mode="headless", default_entity=entity)

    proj_dir = memory_root / "Projects" / project_name
    proj_dir.mkdir(parents=True, exist_ok=True)
    (proj_dir / "Templates").mkdir(parents=True, exist_ok=True)
    (proj_dir / "Quarantine").mkdir(parents=True, exist_ok=True)

    resolved_repo = repo_path.resolve() if repo_path else proj_dir
    try:
        local_path_str = os.path.relpath(resolved_repo, memory_root).replace("\\", "/")
    except ValueError:
        local_path_str = resolved_repo.as_posix()

    head_sha = get_git_head_sha(resolved_repo)
    tree_block, tree_hash = build_repo_auto_tree(resolved_repo)
    entity_safe = sanitize_entity_filename(entity)

    telemetry_rows: list[str] = []
    if project_type in ("hardware", "hybrid"):
        telemetry_rows.append(
            f"| **Hardware Telemetry (`_Hardware.md`)** | [`{project_name}_Hardware.md`]({project_name}_Hardware.md) | "
            "Verified CAD geometry (`.step`/`.stl`), fasteners, and `.cfg`/PCB pinouts. |\n"
        )
    if project_type in ("software", "hybrid"):
        telemetry_rows.append(
            f"| **Software Telemetry (`_Software.md`)** | [`{project_name}_Software.md`]({project_name}_Software.md) | "
            "Verified runtime entrypoints, CLI flag contracts, schemas, and test receipts. |\n"
        )

    ctx = {
        "PROJECT": project_name,
        "ENTITY": entity,
        "ENTITY_SAFE": entity_safe,
        "COMPARTMENT": compartment,
        "PROJECT_TYPE": project_type,
        "LOCAL_PATH": local_path_str,
        "REPO_HEAD_SHA": head_sha,
        "TREE_HASH": tree_hash,
        "INVENTORY_SHA256": tree_hash,
        "TELEMETRY_ROWS": "".join(telemetry_rows),
        "DATE": today_iso(),
    }

    created_files: list[str] = []
    hub_path = proj_dir / f"{project_name}.md"
    if not hub_path.exists():
        hub_text = render_template("Project_Hub.md", ctx, memory_root)
        hub_text = replace_marker_block(hub_text, "AUTO-TREE", tree_block)
        hub_path.write_text(hub_text, encoding="utf-8")
        created_files.append(str(hub_path))

    if project_type in ("hardware", "hybrid"):
        hw_path = proj_dir / f"{project_name}_Hardware.md"
        if not hw_path.exists():
            hw_path.write_text(render_template("Project_Hardware.md", ctx, memory_root), encoding="utf-8")
            created_files.append(str(hw_path))

    if project_type in ("software", "hybrid"):
        sw_path = proj_dir / f"{project_name}_Software.md"
        if not sw_path.exists():
            sw_path.write_text(render_template("Project_Software.md", ctx, memory_root), encoding="utf-8")
            created_files.append(str(sw_path))

    ll_path = proj_dir / f"{project_name}_Lessons_Learned.md"
    if not ll_path.exists():
        ll_path.write_text(render_template("Project_Lessons_Learned.md", ctx, memory_root), encoding="utf-8")
        created_files.append(str(ll_path))

    quar_path = proj_dir / "Quarantine" / "Quarantine_README.md"
    if not quar_path.exists():
        quar_path.write_text(render_template("Quarantine_Note.md", ctx, memory_root), encoding="utf-8")
        created_files.append(str(quar_path))

    # Register in entity-specific Task Umbrella (`Tasks/<Entity>_Tasks.md`)
    task_file = memory_root / "Tasks" / f"{entity_safe}_Tasks.md"
    if not task_file.exists():
        task_file.write_text(render_template("Task_Umbrella.md", ctx, memory_root), encoding="utf-8")
        created_files.append(str(task_file))
    else:
        t_text = task_file.read_text(encoding="utf-8")
        proj_heading = f"### [`{project_name}`](../Projects/{project_name}/{project_name}.md)"
        if proj_heading not in t_text:
            new_sec = (
                f"{proj_heading} (`entity: {entity}`)\n"
                f"- [ ] Complete initial domain telemetry sync for `{project_name}` and review `Projects/{project_name}/Templates/`."
            )
            if "<!-- AUTO-PROJECT-TASKS:END -->" in t_text:
                t_text = t_text.replace(
                    "<!-- AUTO-PROJECT-TASKS:END -->",
                    f"\n{new_sec}\n<!-- AUTO-PROJECT-TASKS:END -->",
                )
            else:
                t_text = t_text.rstrip() + f"\n\n{new_sec}\n"
            task_file.write_text(t_text, encoding="utf-8")

    sync_task_rollups(memory_root)
    sync_root_project_index(memory_root)

    return {
        "status": "PASS",
        "project": project_name,
        "entity": entity,
        "compartment": compartment,
        "project_type": project_type,
        "created_files": created_files,
        "template_prompt_reminder": (
            f"Ask the user if they want to save any recurring deliverable templates in Projects/{project_name}/Templates/."
        ),
    }


def _resolve_project_repo(memory_root: Path, project_name: str, repo_override: Path | None = None) -> tuple[Path, Path, dict[str, Any]]:
    """Return (hub_path, repo_dir, frontmatter_dict) for a project."""
    hub_path = memory_root / "Projects" / project_name / f"{project_name}.md"
    if not hub_path.is_file():
        raise FileNotFoundError(f"Project hub dossier not found: {hub_path}")
    fm, _ = parse_stdlib_frontmatter(hub_path.read_text(encoding="utf-8"))
    if repo_override is not None:
        return hub_path, repo_override.resolve(), fm
    local_path_str = str(fm.get("local_path", "")).strip().replace("\\", "/")
    if local_path_str:
        cand = Path(local_path_str)
        if not cand.is_absolute():
            cand = (memory_root / cand).resolve()
        if cand.is_dir():
            return hub_path, cand, fm
    return hub_path, hub_path.parent, fm


# ============================================================================
# Function 1 of 2: Dedicated Hardware Telemetry (`sync_hardware_telemetry`)
# ============================================================================
def _parse_step_metrics(step_file: Path) -> tuple[str, str]:
    """Extract bounding box (X x Y x Z mm) and cylindrical bore diameters from an ASCII STEP file."""
    text = step_file.read_text(encoding="utf-8", errors="ignore")
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    for m in STEP_CARTESIAN_PT_RE.finditer(text):
        try:
            xs.append(float(m.group(1)))
            ys.append(float(m.group(2)))
            zs.append(float(m.group(3)))
        except ValueError:
            continue
    if xs and ys and zs:
        dx = max(xs) - min(xs)
        dy = max(ys) - min(ys)
        dz = max(zs) - min(zs)
        bbox = f"`{dx:.2f} x {dy:.2f} x {dz:.2f} mm`"
    else:
        bbox = "`[TBD: step_bbox]`"

    diameters: set[str] = set()
    for cm in STEP_CIRCLE_RADIUS_RE.finditer(text):
        try:
            r = float(cm.group(1))
            if 0.25 <= r <= 50.0:
                diameters.add(f"Ø{r * 2.0:.2f}mm")
        except ValueError:
            continue
    bores = ", ".join(sorted(diameters)[:6]) if diameters else "—"
    return bbox, bores


def _parse_stl_metrics(stl_file: Path) -> str:
    """Extract bounding box (X x Y x Z mm) from binary or ASCII STL."""
    raw = stl_file.read_bytes()
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    if len(raw) >= 84 and not raw[:5].lower().startswith(b"solid"):
        tri_count = struct.unpack("<I", raw[80:84])[0]
        expected_len = 84 + tri_count * 50
        if len(raw) >= expected_len and tri_count > 0:
            offset = 84
            for _ in range(min(tri_count, 50000)):
                vals = struct.unpack("<12fH", raw[offset : offset + 50])
                xs.extend((vals[3], vals[6], vals[9]))
                ys.extend((vals[4], vals[7], vals[10]))
                zs.extend((vals[5], vals[8], vals[11]))
                offset += 50
    if not xs:
        text = raw.decode("utf-8", errors="ignore")
        for m in re.finditer(r"vertex\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)", text):
            xs.append(float(m.group(1)))
            ys.append(float(m.group(2)))
            zs.append(float(m.group(3)))
    if xs and ys and zs:
        return f"`{max(xs) - min(xs):.2f} x {max(ys) - min(ys):.2f} x {max(zs) - min(zs):.2f} mm`"
    return "`[TBD: stl_bbox]`"


def sync_hardware_telemetry(
    memory_root: Path,
    project_name: str,
    repo_override: Path | None = None,
) -> dict[str, Any]:
    """
    Single-Responsibility Hardware Telemetry Synchronizer (`--sync-hardware`).
    Scans CAD (`.step`/`.stp`/`.stl`/`.3mf`) and hardware config (`.cfg`/`.kicad_pcb`) files
    and updates `<Project>_Hardware.md` without touching software telemetry tables.
    """
    memory_root = memory_root.resolve()
    hub_path, repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    proj_dir = hub_path.parent
    hw_path = proj_dir / f"{project_name}_Hardware.md"
    if not hw_path.is_file():
        ctx = {
            "PROJECT": project_name,
            "ENTITY": str(fm.get("entity", "Default_Entity")),
            "COMPARTMENT": str(fm.get("compartment", "private")),
            "LOCAL_PATH": str(fm.get("local_path", repo_dir.as_posix())),
            "INVENTORY_SHA256": "INIT",
            "DATE": today_iso(),
        }
        hw_path.write_text(render_template("Project_Hardware.md", ctx, memory_root), encoding="utf-8")

    cad_rows: list[str] = [
        "| File Path | Format | Bounding Box (`X x Y x Z mm`) | Cylindrical Bore / Feature Summary | SHA-256 Prefix |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    cfg_rows: list[str] = [
        "| Config / Schematic File | Section / Component | Parameter / Pin | Verified Value | Line Anchor |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    hash_inputs: list[str] = []
    cad_count = 0
    cfg_count = 0

    for root, dirs, files in os.walk(repo_dir):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_TREE_DIRS and d != "Quarantine")
        for fname in sorted(files):
            fpath = Path(root) / fname
            rel_path = fpath.relative_to(repo_dir).as_posix()
            ext = fpath.suffix.lower()
            if ext in (".step", ".stp", ".stl", ".3mf"):
                cad_count += 1
                sha_prefix = hashlib.sha256(fpath.read_bytes()).hexdigest()[:10]
                hash_inputs.append(f"{rel_path}:{sha_prefix}")
                if ext in (".step", ".stp"):
                    bbox, bores = _parse_step_metrics(fpath)
                elif ext == ".stl":
                    bbox, bores = _parse_stl_metrics(fpath), "—"
                else:
                    bbox, bores = "`[3MF Archive]`", "—"
                cad_rows.append(f"| `{rel_path}` | `{ext.lstrip('.').upper()}` | {bbox} | {bores} | `{sha_prefix}` |")
            elif ext == ".cfg":
                cfg_count += 1
                sha_prefix = hashlib.sha256(fpath.read_bytes()).hexdigest()[:10]
                hash_inputs.append(f"{rel_path}:{sha_prefix}")
                current_sec = "global"
                for lineno, line in enumerate(fpath.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
                    sec_m = CFG_SECTION_RE.match(line)
                    if sec_m:
                        current_sec = sec_m.group(1).strip()
                        continue
                    kv_m = CFG_KV_RE.match(line)
                    if kv_m and not line.lstrip().startswith("#"):
                        k, v = kv_m.group(1), kv_m.group(2)
                        if any(tok in k.lower() for tok in ("pin", "temp", "distance", "current", "microsteps", " nozzle", "diameter")):
                            cfg_rows.append(
                                f"| `{rel_path}` | `[{current_sec}]` | `{k}` | `{v}` | `{rel_path}#L{lineno}-L{lineno}` |"
                            )

    if cad_count == 0:
        cad_rows.append("| *(No CAD files found in repository)* | — | — | — | — |")
    if len(cfg_rows) == 2:
        cfg_rows.append("| *(No hardware config parameters found in repository)* | — | — | — | — |")

    inv_sha = hashlib.sha256("\n".join(hash_inputs).encode("utf-8")).hexdigest()[:12]
    hw_text = hw_path.read_text(encoding="utf-8")
    hw_text = replace_marker_block(hw_text, "AUTO-HARDWARE-CAD", "\n".join(cad_rows))
    hw_text = replace_marker_block(hw_text, "AUTO-HARDWARE-CFG", "\n".join(cfg_rows))
    hw_text = update_frontmatter_fields(hw_text, {"inventory_sha256": inv_sha, "last_synced": today_iso()})
    hw_path.write_text(hw_text, encoding="utf-8")

    return {
        "status": "PASS",
        "telemetry_domain": "hardware",
        "project": project_name,
        "hardware_note": str(hw_path),
        "cad_files_indexed": cad_count,
        "cfg_files_indexed": cfg_count,
        "inventory_sha256": inv_sha,
    }


# ============================================================================
# Function 2 of 2: Dedicated Software Telemetry (`sync_software_telemetry`)
# ============================================================================
def _inspect_python_module(py_file: Path) -> tuple[str, int]:
    """Extract CLI flags (`add_argument`) and top-level public functions/classes from a Python file."""
    text = py_file.read_text(encoding="utf-8", errors="ignore")
    line_count = len(text.splitlines())
    cli_flags: list[str] = []
    symbols: list[str] = []
    try:
        tree = ast.parse(text, filename=str(py_file))
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if not node.name.startswith("_"):
                    symbols.append(f"{node.name}()")
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr == "add_argument" and node.args:
                    first_arg = node.args[0]
                    if isinstance(first_arg, ast.Constant) and isinstance(first_arg.value, str):
                        cli_flags.append(first_arg.value)
    except SyntaxError:
        pass

    summary_parts: list[str] = []
    if cli_flags:
        summary_parts.append("Flags: `" + "`, `".join(cli_flags[:6]) + "`")
    if symbols:
        summary_parts.append("Symbols: `" + "`, `".join(symbols[:5]) + "`")
    return (" — ".join(summary_parts) if summary_parts else "Module"), line_count


def sync_software_telemetry(
    memory_root: Path,
    project_name: str,
    repo_override: Path | None = None,
) -> dict[str, Any]:
    """
    Single-Responsibility Software Telemetry Synchronizer (`--sync-software`).
    Scans runtime entrypoints (`.py`, `.sh`, `.ps1`, `.ts`, `.js`, `.rs`, `.go`) and
    configuration schemas (`.json`, `.toml`) and updates `<Project>_Software.md`
    without touching hardware CAD/pinout tables.
    """
    memory_root = memory_root.resolve()
    hub_path, repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    proj_dir = hub_path.parent
    sw_path = proj_dir / f"{project_name}_Software.md"
    if not sw_path.is_file():
        ctx = {
            "PROJECT": project_name,
            "ENTITY": str(fm.get("entity", "Default_Entity")),
            "COMPARTMENT": str(fm.get("compartment", "private")),
            "LOCAL_PATH": str(fm.get("local_path", repo_dir.as_posix())),
            "INVENTORY_SHA256": "INIT",
            "DATE": today_iso(),
        }
        sw_path.write_text(render_template("Project_Software.md", ctx, memory_root), encoding="utf-8")

    mod_rows: list[str] = [
        "| Script / Module Path | Language / Runtime | CLI Flags / Public Symbols | Line Count | SHA-256 Prefix |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    schema_rows: list[str] = [
        "| Schema / Config File | Format | Top-Level Keys / Contract Version | SHA-256 Prefix |",
        "| :--- | :--- | :--- | :--- |",
    ]
    hash_inputs: list[str] = []
    mod_count = 0
    schema_count = 0

    code_exts = {
        ".py": "Python 3.10+",
        ".sh": "POSIX Bash",
        ".ps1": "PowerShell",
        ".ts": "TypeScript",
        ".js": "JavaScript",
        ".rs": "Rust",
        ".go": "Go",
    }

    for root, dirs, files in os.walk(repo_dir):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_TREE_DIRS and d != "Quarantine")
        for fname in sorted(files):
            fpath = Path(root) / fname
            rel_path = fpath.relative_to(repo_dir).as_posix()
            ext = fpath.suffix.lower()
            if ext in code_exts:
                mod_count += 1
                sha_prefix = hashlib.sha256(fpath.read_bytes()).hexdigest()[:10]
                hash_inputs.append(f"{rel_path}:{sha_prefix}")
                if ext == ".py":
                    summary, lines = _inspect_python_module(fpath)
                else:
                    lines = len(fpath.read_text(encoding="utf-8", errors="ignore").splitlines())
                    summary = "Executable Script / Source"
                mod_rows.append(f"| `{rel_path}` | `{code_exts[ext]}` | {summary} | `{lines}` | `{sha_prefix}` |")
            elif ext == ".json" and not fname.startswith("."):
                schema_count += 1
                raw_bytes = fpath.read_bytes()
                sha_prefix = hashlib.sha256(raw_bytes).hexdigest()[:10]
                hash_inputs.append(f"{rel_path}:{sha_prefix}")
                try:
                    data = json.loads(raw_bytes.decode("utf-8", errors="ignore"))
                    if isinstance(data, dict):
                        keys = ", ".join(f"`{k}`" for k in list(data.keys())[:6]) or "`{}` (empty object)"
                    else:
                        keys = f"`{type(data).__name__}`"
                except Exception:
                    keys = "JSON payload"
                schema_rows.append(f"| `{rel_path}` | `JSON` | {keys} | `{sha_prefix}` |")

    if mod_count == 0:
        mod_rows.append("| *(No software modules found in repository)* | — | — | — | — |")
    if schema_count == 0:
        schema_rows.append("| *(No JSON/config schemas found in repository)* | — | — | — |")

    inv_sha = hashlib.sha256("\n".join(hash_inputs).encode("utf-8")).hexdigest()[:12]
    sw_text = sw_path.read_text(encoding="utf-8")
    sw_text = replace_marker_block(sw_text, "AUTO-SOFTWARE-MODULES", "\n".join(mod_rows))
    sw_text = replace_marker_block(sw_text, "AUTO-SOFTWARE-SCHEMAS", "\n".join(schema_rows))
    sw_text = update_frontmatter_fields(sw_text, {"inventory_sha256": inv_sha, "last_synced": today_iso()})
    sw_path.write_text(sw_text, encoding="utf-8")

    return {
        "status": "PASS",
        "telemetry_domain": "software",
        "project": project_name,
        "software_note": str(sw_path),
        "modules_indexed": mod_count,
        "schemas_indexed": schema_count,
        "inventory_sha256": inv_sha,
    }


def sync_project_tree(memory_root: Path, project_name: str, repo_override: Path | None = None) -> dict[str, Any]:
    """Refresh the `AUTO-TREE` block and `repo_head_sha` inside `Projects/<Project>/<Project>.md`."""
    hub_path, repo_dir, _fm = _resolve_project_repo(memory_root, project_name, repo_override)
    tree_block, tree_hash = build_repo_auto_tree(repo_dir)
    head_sha = get_git_head_sha(repo_dir)
    text = hub_path.read_text(encoding="utf-8")
    text = replace_marker_block(text, "AUTO-TREE", tree_block)
    text = update_frontmatter_fields(
        text,
        {"repo_head_sha": head_sha, "tree_hash": tree_hash, "last_synced": today_iso()},
    )
    hub_path.write_text(text, encoding="utf-8")
    return {
        "status": "PASS",
        "project": project_name,
        "repo_head_sha": head_sha,
        "tree_hash": tree_hash,
    }


def check_project_staleness(memory_root: Path, project_name: str, repo_override: Path | None = None) -> dict[str, Any]:
    """Sub-10ms single-project staleness check comparing recorded `repo_head_sha` against live `git HEAD`."""
    hub_path, repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    recorded_sha = str(fm.get("repo_head_sha", "UNTRACKED"))
    live_sha = get_git_head_sha(repo_dir)
    is_stale = recorded_sha != live_sha and live_sha != "UNTRACKED"
    return {
        "status": "STALE" if is_stale else "FRESH",
        "project": project_name,
        "hub_path": str(hub_path),
        "recorded_head_sha": recorded_sha,
        "live_head_sha": live_sha,
        "is_stale": is_stale,
    }


def save_session_handoff(
    memory_root: Path,
    project_name: str,
    repo_override: Path | None = None,
    stopped_at: str = "",
    receipt: str = "",
    blockers: str = "None",
    next_steps: str = "",
    discussion: str = "",
    handoff_file: Path | None = None,
) -> dict[str, Any]:
    """
    End-of-Session Handoff Writer (`--save-handoff` — Fixes Parent Flaw PF-17):
    Captures live `checkpoint_head_sha`, `checkpoint_tree_hash`, and `checkpoint_worktree`
    and overwrites `<!-- SESSION-HANDOFF:START/END -->` in `<Project>.md` in place (`O(1)` size;
    supports rich 500–800+ word stopping context and Project State Ledger snapshots without
    growing the file chronologically across multi-week projects).
    """
    hub_path, repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    live_sha = get_git_head_sha(repo_dir)
    _tree_block, live_tree_hash = build_repo_auto_tree(repo_dir)
    worktree_state, _dirty_files = get_git_worktree_state(repo_dir)
    timestamp = today_iso()
    receipt_val = receipt.strip() or "[TBD: receipt_or_test_id]"

    header_lines = [
        f"- **Last Session Timestamp**: `{timestamp}`",
        f"- **Checkpoint Provenance**: `HEAD SHA: {live_sha}` | `Tree Hash: {live_tree_hash}` | `Worktree: {worktree_state}` | `Last Verification: {receipt_val}`",
    ]

    if handoff_file is not None and handoff_file.is_file():
        custom_body = _sanitize_handoff_checkboxes(handoff_file.read_text(encoding="utf-8").strip())
        payload = "\n".join(header_lines) + "\n" + custom_body
    else:
        stopped_text = _sanitize_handoff_checkboxes(
            stopped_at.strip() or "[TBD: concise_or_multi_paragraph_summary_of_completed_milestone]"
        )
        blocker_text = _sanitize_handoff_checkboxes(blockers.strip() or "None")
        next_raw = next_steps.strip() or "1. [TBD: first_concrete_action_to_resume]"
        next_items = [item.strip() for item in next_raw.split("|") if item.strip()] if "|" in next_raw else [
            ln.strip() for ln in next_raw.splitlines() if ln.strip()
        ]
        formatted_next: list[str] = []
        for idx, item in enumerate(next_items, start=1):
            clean_item = re.sub(r"^\d+\.\s*", "", _sanitize_handoff_checkboxes(item))
            formatted_next.append(f"  {idx}. {clean_item}")

        body_lines = [
            "- **Where We Stopped (Verified State & Context)**:",
        ]
        for ln in stopped_text.splitlines():
            body_lines.append(f"  {ln}" if not ln.startswith("  ") else ln)
        body_lines.append(f"- **Active Project State Ledger & Blockers**: {blocker_text}")
        body_lines.append("- **Next Session Kickstart & Discussion Points**:")
        body_lines.extend(formatted_next)
        if discussion.strip():
            disc_clean = _sanitize_handoff_checkboxes(discussion.strip())
            body_lines.append(f"- **Open Discussion / Alignment Questions**: {disc_clean}")
        payload = "\n".join(header_lines + body_lines)

    word_count = len(payload.split())
    text = hub_path.read_text(encoding="utf-8")
    if "<!-- SESSION-HANDOFF:START -->" not in text:
        section_header = (
            "## 3. Session Handoff & Multi-Session Kickstart (`SESSION-HANDOFF`)\n\n"
            "<!-- SESSION-HANDOFF:START -->\n<!-- SESSION-HANDOFF:END -->\n\n---\n\n"
        )
        if "## 3. " in text:
            text = text.replace("## 3. ", section_header + "## 4. ", 1)
        else:
            text = text.rstrip() + "\n\n" + section_header

    text = replace_marker_block(text, "SESSION-HANDOFF", payload)
    text = update_frontmatter_fields(
        text,
        {
            "repo_head_sha": live_sha,
            "tree_hash": live_tree_hash,
            "checkpoint_head_sha": live_sha,
            "checkpoint_tree_hash": live_tree_hash,
            "checkpoint_worktree": worktree_state,
            "last_synced": timestamp,
        },
    )
    hub_path.write_text(text, encoding="utf-8")
    return {
        "status": "PASS",
        "project": project_name,
        "entity": str(fm.get("entity", "Default_Entity")),
        "hub_path": str(hub_path),
        "checkpoint_head_sha": live_sha,
        "checkpoint_tree_hash": live_tree_hash,
        "checkpoint_worktree": worktree_state,
        "handoff_word_count": word_count,
    }


def kickstart_project(
    memory_root: Path,
    project_name: str,
    repo_override: Path | None = None,
) -> dict[str, Any]:
    """
    Turn-1 Cold-Resume Verification Oracle (`--kickstart` — Fixes Parent Flaw PF-17):
    Reads `<Project>.md`, extracts `SESSION-HANDOFF`, and deterministically compares the saved
    `checkpoint_head_sha` and `checkpoint_tree_hash` against the live repository in `<10ms`
    so multi-day/multi-week breaks never resume on stale assumptions.
    """
    hub_path, repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    text = hub_path.read_text(encoding="utf-8")
    handoff_block = extract_marker_block(text, "SESSION-HANDOFF")

    saved_head = str(fm.get("checkpoint_head_sha", fm.get("repo_head_sha", "UNTRACKED")))
    saved_tree = str(fm.get("checkpoint_tree_hash", fm.get("tree_hash", "UNTRACKED")))
    saved_worktree = str(fm.get("checkpoint_worktree", "unknown"))

    live_head = get_git_head_sha(repo_dir)
    _tree_block, live_tree = build_repo_auto_tree(repo_dir)
    live_worktree, dirty_files = get_git_worktree_state(repo_dir)

    head_moved = (saved_head != live_head) and (live_head != "UNTRACKED")
    tree_changed = (saved_tree != live_tree) and (saved_tree not in ("UNTRACKED", "MISSING", ""))
    drift_detected = head_moved or tree_changed

    drift_reasons: list[str] = []
    if head_moved:
        drift_reasons.append(f"HEAD_MOVED ({saved_head} -> {live_head})")
    if tree_changed:
        drift_reasons.append(f"TREE_HASH_CHANGED ({saved_tree} -> {live_tree})")

    return {
        "status": "DRIFT_DETECTED" if drift_detected else "VERIFIED_MATCH",
        "project": project_name,
        "entity": str(fm.get("entity", "Default_Entity")),
        "compartment": str(fm.get("compartment", "private")),
        "project_type": str(fm.get("project_type", "software")),
        "hub_path": str(hub_path),
        "repo_path": str(repo_dir),
        "checkpoint_head_sha": saved_head,
        "live_head_sha": live_head,
        "checkpoint_tree_hash": saved_tree,
        "live_tree_hash": live_tree,
        "checkpoint_worktree": saved_worktree,
        "live_worktree": live_worktree,
        "dirty_files": dirty_files[:20],
        "drift_detected": drift_detected,
        "drift_reasons": drift_reasons,
        "session_handoff": handoff_block or "(No SESSION-HANDOFF block recorded yet; run --save-handoff)",
    }


def create_project_template(memory_root: Path, project_name: str, template_name: str) -> dict[str, Any]:
    """Create a custom deliverable template inside `Projects/<Project>/Templates/<TemplateName>.md`."""
    proj_dir = memory_root / "Projects" / project_name
    hub_path = proj_dir / f"{project_name}.md"
    if not hub_path.is_file():
        raise FileNotFoundError(f"Project hub dossier not found: {hub_path}")
    fm, _ = parse_stdlib_frontmatter(hub_path.read_text(encoding="utf-8"))
    entity = str(fm.get("entity", "Default_Entity"))
    compartment = str(fm.get("compartment", "private"))

    safe_name = template_name if template_name.endswith(".md") else f"{template_name}.md"
    tmpl_dir = proj_dir / "Templates"
    tmpl_dir.mkdir(parents=True, exist_ok=True)
    tmpl_path = tmpl_dir / safe_name

    content = (
        "---\n"
        f'template_name: "{safe_name}"\n'
        f'project: "{project_name}"\n'
        f'entity: "{entity}"\n'
        f'compartment: "{compartment}"\n'
        f'created: "{today_iso()}"\n'
        "---\n\n"
        f"# {project_name} Deliverable Template — `{safe_name}` (`entity: {entity}`)\n\n"
        "> **Reusable Project Template**: Maintained inside `Projects/"
        f"{project_name}/Templates/{safe_name}`. Replace `[TBD: ...]` placeholders with verified primary source values.\n\n"
        "## 1. Deliverable Summary\n"
        "- **Target Deliverable**: `[TBD: deliverable_title]`\n"
        "- **Primary Source Anchor**: `[TBD: source_file#Lstart-Lend]`\n\n"
        "## 2. Verification Table\n\n"
        "| Item / Parameter | Verified Value | Unit | Source Anchor |\n"
        "| :--- | :--- | :--- | :--- |\n"
        "| `[TBD: parameter_name]` | `[TBD: value]` | `[TBD: unit]` | `[TBD: path#L1-L1]` |\n"
    )
    tmpl_path.write_text(content, encoding="utf-8")
    return {
        "status": "PASS",
        "project": project_name,
        "entity": entity,
        "template_path": str(tmpl_path),
    }


def sync_task_rollups(memory_root: Path) -> dict[str, Any]:
    """Recalculate checkbox completion rollups across all `Tasks/*_Tasks.md` files."""
    tasks_dir = memory_root / "Tasks"
    updated: list[str] = []
    if not tasks_dir.is_dir():
        return {"status": "PASS", "updated_task_files": []}

    for tfile in sorted(tasks_dir.glob("*.md")):
        text = tfile.read_text(encoding="utf-8")
        total = 0
        done = 0
        in_fence = False
        for line in text.splitlines():
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            m = CHECKBOX_LINE_RE.match(line)
            if m:
                total += 1
                if m.group(1).lower() == "x":
                    done += 1
        pct = (done / total * 100.0) if total > 0 else 0.0
        open_cnt = total - done
        summary = f"**Progress Summary**: `{done} / {total}` Tasks Complete (`{pct:.1f}%`) | Open: `{open_cnt}`"
        new_text = replace_marker_block(text, "AUTO-ROLLUP", summary)
        new_text = update_frontmatter_fields(new_text, {"last_synced": today_iso()})
        tfile.write_text(new_text, encoding="utf-8")
        updated.append(str(tfile))

    return {"status": "PASS", "updated_task_files": updated}


def sync_root_project_index(memory_root: Path) -> None:
    """Refresh the `AUTO-PROJECT-INDEX` table inside `<memory_root>/README.md`."""
    readme_path = memory_root / "README.md"
    projects_dir = memory_root / "Projects"
    if not readme_path.is_file() or not projects_dir.is_dir():
        return

    rows = [
        "| Project | Entity | Compartment | Archetype | Hub Dossier | Domain Telemetry | Task Umbrella |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for hub in sorted(projects_dir.glob("*/*.md")):
        if hub.stem != hub.parent.name:
            continue
        proj = hub.stem
        fm, _ = parse_stdlib_frontmatter(hub.read_text(encoding="utf-8"))
        ent = str(fm.get("entity", "Default_Entity"))
        comp = str(fm.get("compartment", "private"))
        ptype = str(fm.get("project_type", "software"))
        ent_safe = sanitize_entity_filename(ent)

        telem_links: list[str] = []
        if (hub.parent / f"{proj}_Hardware.md").is_file():
            telem_links.append(f"[`_Hardware.md`](Projects/{proj}/{proj}_Hardware.md)")
        if (hub.parent / f"{proj}_Software.md").is_file():
            telem_links.append(f"[`_Software.md`](Projects/{proj}/{proj}_Software.md)")
        telem_str = ", ".join(telem_links) if telem_links else "—"

        rows.append(
            f"| **{proj}** | `{ent}` | `{comp}` | `{ptype}` | "
            f"[`{proj}.md`](Projects/{proj}/{proj}.md) | {telem_str} | "
            f"[`{ent_safe}_Tasks.md`](Tasks/{ent_safe}_Tasks.md) |"
        )

    text = readme_path.read_text(encoding="utf-8")
    text = replace_marker_block(text, "AUTO-PROJECT-INDEX", "\n".join(rows))
    text = update_frontmatter_fields(text, {"last_synced": today_iso()})
    readme_path.write_text(text, encoding="utf-8")


def audit_memory(memory_root: Path) -> dict[str, Any]:
    """
    Deterministic Memory Containment, Structure & Link Auditor (`--audit`):
      1. `CROSS_ENTITY_CONTAMINATION`: Blocks any link or project reference inside `Projects/<ProjA>/`
         or `Tasks/<EntityA>_Tasks.md` that points to a project or task umbrella belonging to a
         different customer/entity (`EntityB != EntityA`, excluding `shared`).
      2. `CHECKBOX_IN_PROJECT_HUB`: Blocks `- [ ]` / `- [x]` checkboxes inside `Projects/<Project>/<Project>.md`
         (preserving Single-Writer Task Umbrellas in `Tasks/<Entity>_Tasks.md`).
      3. `MISSING_ENTITY_FRONTMATTER`: Ensures every project hub declares `entity`, `compartment`, and `project_type`.
      4. `BROKEN_MEMORY_LINK`: Ensures all relative POSIX Markdown links resolve on disk.
    """
    memory_root = memory_root.resolve()
    violations: list[dict[str, Any]] = []
    projects_dir = memory_root / "Projects"

    # Build map of project -> entity and task_file -> entity
    project_entity_map: dict[str, str] = {}
    if projects_dir.is_dir():
        for hub in sorted(projects_dir.glob("*/*.md")):
            if hub.stem != hub.parent.name:
                continue
            fm, _ = parse_stdlib_frontmatter(hub.read_text(encoding="utf-8"))
            entity = str(fm.get("entity", "")).strip()
            compartment = str(fm.get("compartment", "")).strip()
            project_type = str(fm.get("project_type", "")).strip()
            if not entity or not compartment or not project_type:
                violations.append({
                    "code": "MISSING_ENTITY_FRONTMATTER",
                    "file": str(hub),
                    "line": 1,
                    "detail": f"Project hub `{hub.name}` must declare `entity`, `compartment`, and `project_type` in frontmatter.",
                })
            project_entity_map[hub.stem] = entity or "UNSET"

    # Scan all Markdown files in memory_root
    md_files = sorted(memory_root.rglob("*.md"))
    for md_file in md_files:
        # Skip raw master templates in <memory_root>/Templates/ which contain {{PLACEHOLDERS}}
        if "Templates" in md_file.relative_to(memory_root).parts and md_file.parent == memory_root / "Templates":
            continue

        text = md_file.read_text(encoding="utf-8", errors="ignore")
        fm, _ = parse_stdlib_frontmatter(text)
        file_entity = str(fm.get("entity", "")).strip()

        rel_parts = md_file.relative_to(memory_root).parts
        owning_project: str | None = None
        if len(rel_parts) >= 2 and rel_parts[0] == "Projects":
            owning_project = rel_parts[1]
            if not file_entity:
                file_entity = project_entity_map.get(owning_project, "")

        is_project_hub = (
            owning_project is not None
            and md_file.parent == projects_dir / owning_project
            and md_file.stem == owning_project
        )

        in_fence = False
        for lineno, line in enumerate(text.splitlines(), start=1):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue

            # 1. Check for illegal checkboxes inside Project Hub Dossiers
            if is_project_hub and CHECKBOX_LINE_RE.match(line):
                violations.append({
                    "code": "CHECKBOX_IN_PROJECT_HUB",
                    "file": str(md_file),
                    "line": lineno,
                    "detail": (
                        f"Checkbox found in `{md_file.name}#L{lineno}`. "
                        "All active task checkboxes must live in `Tasks/<Entity>_Tasks.md`."
                    ),
                })

            # 2. Check Markdown links for existence & Cross-Entity Contamination (strip inline code spans first)
            line_no_code = re.sub(r"`[^`]*`", "", line)
            for match in MD_LINK_RE.finditer(line_no_code):
                raw_target = match.group(1).strip()
                if not raw_target or raw_target.startswith(("http://", "https://", "mailto:", "#", "file://")):
                    continue
                clean_target = raw_target.split("#", 1)[0].strip()
                if not clean_target or "{{" in clean_target:
                    continue

                resolved_target = (md_file.parent / clean_target).resolve()
                if not resolved_target.exists():
                    violations.append({
                        "code": "BROKEN_MEMORY_LINK",
                        "file": str(md_file),
                        "line": lineno,
                        "detail": f"Broken relative link `{raw_target}` in `{md_file.name}#L{lineno}`.",
                    })
                    continue

                # Check if resolved_target crosses into another project or task umbrella with a different entity
                if file_entity and file_entity.lower() != "shared":
                    try:
                        target_rel = resolved_target.relative_to(memory_root).parts
                    except ValueError:
                        target_rel = ()
                    if len(target_rel) >= 2 and target_rel[0] == "Projects":
                        target_proj = target_rel[1]
                        target_entity = project_entity_map.get(target_proj, "")
                        if target_entity and target_entity.lower() != "shared" and target_entity != file_entity:
                            violations.append({
                                "code": "CROSS_ENTITY_CONTAMINATION",
                                "file": str(md_file),
                                "line": lineno,
                                "detail": (
                                    f"Cross-customer/entity link blocked: `{md_file.name}` (`entity: {file_entity}`) "
                                    f"links to `{raw_target}` owned by `entity: {target_entity}`."
                                ),
                            })
                    elif len(target_rel) >= 2 and target_rel[0] == "Tasks" and resolved_target.is_file():
                        t_fm, _ = parse_stdlib_frontmatter(resolved_target.read_text(encoding="utf-8", errors="ignore"))
                        t_ent = str(t_fm.get("entity", "")).strip()
                        if t_ent and t_ent.lower() != "shared" and t_ent != file_entity:
                            violations.append({
                                "code": "CROSS_ENTITY_CONTAMINATION",
                                "file": str(md_file),
                                "line": lineno,
                                "detail": (
                                    f"Cross-customer/entity task link blocked: `{md_file.name}` (`entity: {file_entity}`) "
                                    f"links to task umbrella `{resolved_target.name}` (`entity: {t_ent}`)."
                                ),
                            })

            # 3. Also check for unlinked cross-entity project name references inside project dossiers
            if owning_project and file_entity and file_entity.lower() != "shared":
                for other_proj, other_entity in project_entity_map.items():
                    if other_proj == owning_project or not other_entity or other_entity == file_entity:
                        continue
                    if other_entity.lower() == "shared":
                        continue
                    if re.search(rf"\bProjects/{re.escape(other_proj)}\b", line):
                        violations.append({
                            "code": "CROSS_ENTITY_CONTAMINATION",
                            "file": str(md_file),
                            "line": lineno,
                            "detail": (
                                f"Cross-customer/entity path reference blocked: `{md_file.name}` (`entity: {file_entity}`) "
                                f"references `Projects/{other_proj}` (`entity: {other_entity}`)."
                            ),
                        })

    return {
        "status": "PASS" if not violations else "FAIL",
        "memory_root": str(memory_root),
        "projects_indexed": len(project_entity_map),
        "files_scanned": len(md_files),
        "violation_count": len(violations),
        "violations": violations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Homunculus Dual-Mode Engineering Memory Manager & Multi-Customer Containment Auditor"
    )
    parser.add_argument(
        "--memory-root",
        default=None,
        help="Path to the memory root directory (`./memory` for Headless or `./vault` for Obsidian). Defaults to HOMUNCULUS_MEMORY_ROOT / .homunculus.json / ./memory.",
    )
    parser.add_argument("--init-memory", action="store_true", help="Initialize the Dual-Mode memory root structure.")
    parser.add_argument(
        "--mode",
        choices=("headless", "obsidian"),
        default="headless",
        help="Memory operating mode when running `--init-memory` (default: headless).",
    )
    parser.add_argument(
        "--convert-mode",
        choices=("headless", "obsidian"),
        help="Convert an existing memory root between `headless` and `obsidian` modes.",
    )
    parser.add_argument(
        "--default-entity",
        default="Default_Entity",
        help="Default owning entity/organization name for `--init-memory`.",
    )
    parser.add_argument("--init-project", help="Onboard and scaffold a new project folder under `Projects/<Project>/`.")
    parser.add_argument("--project", help="Target project name for `--sync-hardware`, `--sync-software`, `--sync-tree`, or `--check-stale`.")
    parser.add_argument("--repo-path", help="Path to the target project's source repository.")
    parser.add_argument(
        "--type",
        choices=("hardware", "software", "hybrid"),
        default="software",
        help="Project archetype for `--init-project` (`hardware`, `software`, or `hybrid`).",
    )
    parser.add_argument("--entity", default="Default_Entity", help="Owning customer/entity identifier for `--init-project`.")
    parser.add_argument(
        "--compartment",
        choices=("private", "public", "cleanroom"),
        default="private",
        help="Data boundary compartment for `--init-project`.",
    )
    parser.add_argument(
        "--sync-hardware",
        action="store_true",
        help="Run `sync_hardware_telemetry()` to update `<Project>_Hardware.md`.",
    )
    parser.add_argument(
        "--sync-software",
        action="store_true",
        help="Run `sync_software_telemetry()` to update `<Project>_Software.md`.",
    )
    parser.add_argument(
        "--sync-tree",
        action="store_true",
        help="Refresh the `AUTO-TREE` block and `repo_head_sha` in `<Project>.md`.",
    )
    parser.add_argument(
        "--check-stale",
        action="store_true",
        help="Run fast (<10ms) single-project `git HEAD` staleness check against `<Project>.md`.",
    )
    parser.add_argument(
        "--save-handoff",
        action="store_true",
        help="Overwrite the bounded `SESSION-HANDOFF` kickstart block in `<Project>.md` with live git/tree provenance.",
    )
    parser.add_argument(
        "--stopped-at",
        default="",
        help="Summary or multi-paragraph context (up to 500–800+ words) of where development stopped for `--save-handoff`.",
    )
    parser.add_argument(
        "--receipt",
        default="",
        help="Last verification receipt ID (`VRF-...`, `SBX-...`, or test run summary) for `--save-handoff`.",
    )
    parser.add_argument(
        "--blockers",
        default="None",
        help="Active Project State Ledger blockers (`[OPEN-xx]`, `[SANDBOX-PENDING]`, or `None`) for `--save-handoff`.",
    )
    parser.add_argument(
        "--next-steps",
        default="",
        help="Pipe-separated (`|`) or newline-separated list of next kickstart steps for `--save-handoff`.",
    )
    parser.add_argument(
        "--discussion",
        default="",
        help="Open discussion or alignment points to surface immediately at the next session kickstart.",
    )
    parser.add_argument(
        "--handoff-file",
        help="Optional Markdown file containing a rich multi-paragraph (500–800+ word) handoff body for `--save-handoff`.",
    )
    parser.add_argument(
        "--kickstart",
        action="store_true",
        help="Run Turn-1 cold-resume verification comparing saved `SESSION-HANDOFF` provenance against the live repo.",
    )
    parser.add_argument(
        "--create-project-template",
        help="Create a reusable project deliverable template in `Projects/<Project>/Templates/<Name>.md`.",
    )
    parser.add_argument("--sync-tasks", action="store_true", help="Refresh checkbox rollups across `Tasks/*_Tasks.md`.")
    parser.add_argument("--sync-visuals", action="store_true", help="Refresh root `AUTO-PROJECT-INDEX` and task rollups.")
    parser.add_argument(
        "--audit",
        action="store_true",
        help="Audit `<memory_root>` for `CROSS_ENTITY_CONTAMINATION`, broken links, and checkbox leaks.",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)

    if args.memory_root:
        mem_root = Path(str(args.memory_root).replace("\\", "/")).expanduser().resolve()
    else:
        env_mem = os.environ.get("HOMUNCULUS_MEMORY_ROOT", "").strip()
        if env_mem:
            mem_root = Path(env_mem.replace("\\", "/")).expanduser().resolve()
        else:
            try:
                ws_cfg = homunculus_paths.resolve_workspace_config(Path.cwd())
                mem_root = Path(ws_cfg["memory_root"]).resolve()
            except Exception:
                mem_root = (Path.cwd() / "memory").resolve()
    repo_override = Path(str(args.repo_path).replace("\\", "/")).expanduser().resolve() if args.repo_path else None
    results: dict[str, Any] = {"memory_root": str(mem_root)}

    if args.init_memory:
        results["init_memory"] = init_memory_root(
            mem_root, mode=args.mode, default_entity=args.default_entity
        )

    if args.convert_mode:
        results["convert_mode"] = convert_memory_mode(mem_root, args.convert_mode)

    if args.init_project:
        results["init_project"] = init_project(
            mem_root,
            project_name=args.init_project,
            repo_path=repo_override,
            project_type=args.type,
            entity=args.entity,
            compartment=args.compartment,
        )

    target_proj = args.project or args.init_project
    if args.sync_tree:
        if not target_proj:
            print("[FAIL] --sync-tree requires --project <Project>.", file=sys.stderr)
            return 2
        results["sync_tree"] = sync_project_tree(mem_root, target_proj, repo_override)

    if args.sync_hardware:
        if not target_proj:
            print("[FAIL] --sync-hardware requires --project <Project>.", file=sys.stderr)
            return 2
        results["sync_hardware"] = sync_hardware_telemetry(mem_root, target_proj, repo_override)

    if args.sync_software:
        if not target_proj:
            print("[FAIL] --sync-software requires --project <Project>.", file=sys.stderr)
            return 2
        results["sync_software"] = sync_software_telemetry(mem_root, target_proj, repo_override)

    if args.check_stale:
        if not target_proj:
            print("[FAIL] --check-stale requires --project <Project>.", file=sys.stderr)
            return 2
        results["check_stale"] = check_project_staleness(mem_root, target_proj, repo_override)

    if args.save_handoff:
        if not target_proj:
            print("[FAIL] --save-handoff requires --project <Project>.", file=sys.stderr)
            return 2
        hfile = Path(args.handoff_file).expanduser().resolve() if args.handoff_file else None
        results["save_handoff"] = save_session_handoff(
            mem_root,
            target_proj,
            repo_override=repo_override,
            stopped_at=args.stopped_at,
            receipt=args.receipt,
            blockers=args.blockers,
            next_steps=args.next_steps,
            discussion=args.discussion,
            handoff_file=hfile,
        )

    if args.kickstart:
        if not target_proj:
            print("[FAIL] --kickstart requires --project <Project>.", file=sys.stderr)
            return 2
        results["kickstart"] = kickstart_project(mem_root, target_proj, repo_override)

    if args.create_project_template:
        if not target_proj:
            print("[FAIL] --create-project-template requires --project <Project>.", file=sys.stderr)
            return 2
        results["create_project_template"] = create_project_template(
            mem_root, target_proj, args.create_project_template
        )

    if args.sync_tasks or args.sync_visuals:
        results["sync_tasks"] = sync_task_rollups(mem_root)
        sync_root_project_index(mem_root)

    exit_code = 0
    if args.audit:
        audit_res = audit_memory(mem_root)
        results["audit"] = audit_res
        if audit_res["status"] != "PASS":
            exit_code = 1

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for key, val in results.items():
            if key == "memory_root":
                continue
            if key == "audit":
                status = val["status"]
                print(
                    f"[{status}] Memory Containment & Structure Audit | "
                    f"Projects: {val['projects_indexed']} | Files: {val['files_scanned']} | "
                    f"Violations: {val['violation_count']}"
                )
                for v in val["violations"]:
                    print(f"  [!] {v['code']} @ {v['file']}#L{v['line']}: {v['detail']}")
            elif key == "kickstart" and isinstance(val, dict):
                print(
                    f"[KICKSTART: {val['status']}] Project: {val['project']} "
                    f"(entity: {val['entity']} | compartment: {val['compartment']})"
                )
                print(
                    f"  Checkpoint HEAD: {val['checkpoint_head_sha']} (Live: {val['live_head_sha']}) | "
                    f"Checkpoint Tree: {val['checkpoint_tree_hash']} (Live: {val['live_tree_hash']}) | "
                    f"Live Worktree: {val['live_worktree']}"
                )
                if val["drift_reasons"]:
                    print(f"  [!] REPO DRIFT DETECTED SINCE CHECKPOINT: {', '.join(val['drift_reasons'])}")
                print("--- SESSION-HANDOFF ---")
                print(val["session_handoff"])
                print("-----------------------")
            elif isinstance(val, dict):
                print(f"[{val.get('status', 'OK')}] {key}: {json.dumps(val)}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
