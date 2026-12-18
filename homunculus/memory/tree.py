"""AUTO-TREE and Directory Index synchronization for Homunculus v2."""

from __future__ import annotations

import datetime as dt
import hashlib
import os
from pathlib import Path
from typing import Any

from homunculus.memory.store import parse_frontmatter
from homunculus.proc_utils import git_head_sha
from homunculus.text_utils import (
    replace_last_marker_block as _replace_last_marker_block,
    update_frontmatter_fields as _update_frontmatter_fields,
)

_TREE_START = "<!-- AUTO-TREE:START -->"
_TREE_END = "<!-- AUTO-TREE:END -->"
_SKIP_DIRS = frozenset({".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "venv", ".cache", ".obsidian"})


def _git_head_sha(repo_path: Path) -> str:
    return git_head_sha(repo_path, short=12, timeout_s=3.0) or "untracked"


def build_repo_tree(
    repo_path: Path,
    max_entries: int = 350,
    *,
    head_sha: str | None = None,
) -> tuple[str, str]:
    """Build a deterministic sorted relative file listing and 12-hex tree hash (pruned os.walk)."""
    root = repo_path.expanduser().resolve()
    entries: list[str] = []
    truncated = False
    for dirpath, dirnames, filenames in os.walk(str(root), followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_DIRS)
        cur_dir = Path(dirpath)
        children: list[tuple[str, bool]] = [(d, True) for d in dirnames] + [
            (fn, False) for fn in sorted(filenames) if fn not in _SKIP_DIRS
        ]
        children.sort(key=lambda item: item[0])
        for name, is_dir in children:
            rel = (cur_dir / name).relative_to(root).as_posix()
            entries.append(rel + ("/" if is_dir else ""))
            if len(entries) >= max_entries:
                entries.append("... (truncated)")
                truncated = True
                break
        if truncated:
            break
    tree_hash = hashlib.sha256("\n".join(entries).encode("utf-8")).hexdigest()[:12]
    resolved_sha = head_sha if head_sha is not None else _git_head_sha(root)
    header = f"Repository: {root.name} | HEAD SHA: {resolved_sha} | Tree Hash: {tree_hash}"
    rendered = "\n".join([header] + [f"  {e}" for e in entries])
    return rendered, tree_hash


def sync_project_tree(memory_root: Path, project: str, repo_path: Path | None = None) -> dict[str, Any]:
    """Update <!-- AUTO-TREE:START/END --> in Projects/<Project>/<Project>.md."""
    root = memory_root.expanduser().resolve()
    hub = root / "Projects" / project / f"{project}.md"
    if not hub.is_file():
        raise FileNotFoundError(f"Project hub not found: {hub}")

    text = hub.read_text(encoding="utf-8", errors="replace")
    meta, _, _ = parse_frontmatter(text)
    target_repo = repo_path or (Path(meta["local_path"]) if meta.get("local_path") else None)
    if not target_repo or not target_repo.is_dir():
        return {"status": "skipped", "project": project, "reason": "repo_path unavailable"}

    head_sha = _git_head_sha(target_repo)
    rendered, tree_hash = build_repo_tree(target_repo, head_sha=head_sha)
    block = f"{_TREE_START}\n```text\n{rendered}\n```\n{_TREE_END}"
    new_text, replaced = _replace_last_marker_block(text, _TREE_START, _TREE_END, block)
    if not replaced:
        new_text = text.rstrip() + f"\n\n## Repository Tree\n{block}\n"

    today = dt.date.today().isoformat()
    fm_updates = {"tree_hash": tree_hash, "last_synced": today}
    if head_sha and head_sha != "untracked":
        fm_updates["repo_head_sha"] = head_sha
    new_text = _update_frontmatter_fields(new_text, fm_updates)
    hub.write_text(new_text, encoding="utf-8")
    return {"status": "ok", "project": project, "head_sha": head_sha, "tree_hash": tree_hash, "hub_file": str(hub)}


def sync_directory_indexes(memory_root: Path) -> dict[str, Any]:
    """Generate clean, writable Directory/Directory_Index.md and per-entity maps."""
    root = memory_root.expanduser().resolve()
    dir_root = root / "Directory"
    dir_root.mkdir(parents=True, exist_ok=True)
    today = dt.date.today().isoformat()

    by_entity: dict[str, list[dict[str, str]]] = {}
    projects_dir = root / "Projects"
    if projects_dir.is_dir():
        for proj_dir in sorted(p for p in projects_dir.iterdir() if p.is_dir()):
            hub = proj_dir / f"{proj_dir.name}.md"
            if not hub.is_file():
                continue
            meta, _, _ = parse_frontmatter(hub.read_text(encoding="utf-8", errors="replace"))
            entity = meta.get("entity", "default")
            by_entity.setdefault(entity, []).append(
                {
                    "project": proj_dir.name,
                    "compartment": meta.get("compartment", "private"),
                    "status": meta.get("status", ""),
                    "rel_hub": f"../Projects/{proj_dir.name}/{proj_dir.name}.md",
                }
            )

    rows = []
    for entity, projs in sorted(by_entity.items()):
        comp = projs[0]["compartment"] if projs else "private"
        ent_doc = dir_root / f"{entity}_Directory.md"
        ent_lines = [
            f"---\ntitle: \"{entity} Directory\"\nentity: \"{entity}\"\nlast_synced: \"{today}\"\n---\n",
            f"# {entity} — Project Directory\n",
            "| Project | Compartment | Hub | Status |",
            "| :--- | :--- | :--- | :--- |",
        ]
        for pr in projs:
            ent_lines.append(f"| `{pr['project']}` | `{pr['compartment']}` | [`{pr['project']}.md`]({pr['rel_hub']}) | {pr['status']} |")
        ent_doc.write_text("\n".join(ent_lines) + "\n", encoding="utf-8")
        rows.append(
            f"| `{entity}` | `{comp}` | `{len(projs)}` | [`{entity}_Directory.md`]({entity}_Directory.md) | [`{entity}_Tasks.md`](../Tasks/{entity}_Tasks.md) |"
        )

    index_lines = [
        f"---\ntitle: \"Memory & Workspace Directory Index\"\ntype: \"directory-index\"\nlast_synced: \"{today}\"\n---\n",
        "# Engineering Memory — Directory Index\n",
        "| Entity Scope | Compartment | Projects | Entity Directory | Task Umbrella |",
        "| :--- | :--- | :---: | :--- | :--- |",
        *rows,
    ]
    index_path = dir_root / "Directory_Index.md"
    index_path.write_text("\n".join(index_lines) + "\n", encoding="utf-8")
    return {
        "status": "ok",
        "index_file": str(index_path),
        "entities": sorted(by_entity.keys()),
        "project_count": sum(len(v) for v in by_entity.values()),
    }
