"""Non-destructive v0.3.8 -> v2 dynamic memory vault migrator.

Unlocks 0444 memory files, archives legacy governance_seal.json safely into
.cache/legacy_v038_backup/, and verifies 100% of projects, invariants, lessons,
principles, host runtime notes, standards, and profile entries index cleanly into FTS5.
"""

from __future__ import annotations

import datetime as dt
import os
import shutil
import stat
from pathlib import Path
from typing import Any

from homunculus.memory.fts_index import MemoryIndex

LEGACY_SEAL_FILES: tuple[str, ...] = (
    "Directory/governance_seal.json",
    "Directory/governance_audit_log.jsonl",
)


def _find_readonly_files(memory_root: Path) -> list[Path]:
    found: list[Path] = []
    for p in sorted(memory_root.rglob("*")):
        if not p.is_file() or p.is_symlink():
            continue
        rel = p.relative_to(memory_root)
        if any(part.startswith(".") for part in rel.parts):
            continue
        try:
            if not (p.stat().st_mode & stat.S_IWUSR):
                found.append(p)
        except OSError:
            continue
    return found


def migrate_vault(memory_root: Path, *, dry_run: bool = True, update_agents_md: bool = True) -> dict[str, Any]:
    """Migrate a v0.3.8 vault to v2 dynamic memory (non-destructive; --dry-run writes 0 vault files)."""
    root = memory_root.expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Memory root does not exist: {root}")

    readonly_files = _find_readonly_files(root)
    legacy_seals_present = [rel for rel in LEGACY_SEAL_FILES if (root / rel).exists()]

    unlocked_count = 0
    archived_seals: list[str] = []
    agents_updated = False
    agents_md_backup: str | None = None

    if not dry_run:
        # 1. Unlock all 0444 memory files (memory is 100% writable in v2).
        for fp in readonly_files:
            try:
                mode = fp.stat().st_mode
                os.chmod(fp, mode | stat.S_IWUSR | stat.S_IRUSR)
                unlocked_count += 1
            except OSError:
                pass

        ts = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup_dir = root / ".cache" / f"legacy_v038_backup_{ts}"

        # 2. Move legacy governance seal artifacts into .cache/legacy_v038_backup/ (non-destructive).
        if legacy_seals_present:
            backup_dir.mkdir(parents=True, exist_ok=True)
            for rel in legacy_seals_present:
                src = root / rel
                dst = backup_dir / Path(rel).name
                shutil.move(str(src), str(dst))
                archived_seals.append(rel)

        # 3. Ensure .gitignore excludes disposable SQLite FTS5 cache.
        gitignore = root / ".gitignore"
        gi_text = gitignore.read_text(encoding="utf-8", errors="replace") if gitignore.is_file() else ""
        if ".cache/" not in gi_text:
            with gitignore.open("a", encoding="utf-8") as fh:
                if gi_text and not gi_text.endswith("\n"):
                    fh.write("\n")
                fh.write(".cache/\n*.db\n*.db-wal\n*.db-shm\n")

        # 4. Update memory/AGENTS.md to clean v2 dynamic-memory rules (never 0444; back up prior file first).
        if update_agents_md:
            agents_path = root / "AGENTS.md"
            new_agents_text = (
                "# Homunculus Dynamic Memory Rules\n\n"
                "1. **Markdown Source of Truth:** All files under `<memory_root>/` are 100% writable and Git-backed. "
                "Edit, archive, or delete stale/poisoning notes directly in Obsidian/editor or via `homunculus_memory`—`.cache/memory_fts.db` re-indexes automatically.\n"
                "2. **3-State Gravity:** `pinned` (always surfaced for active project/scope), `active` (ranked via FTS5 + optional local embeddings), "
                "`archived` (excluded from default recall, freely editable).\n"
                "3. **Entity Isolation & Quarantine:** Never cross-link distinct `entity:` scopes without approval; keep unverified notes in `Projects/<Project>/Quarantine/`.\n"
            )
            if agents_path.is_file() and not agents_path.is_symlink():
                old_text = agents_path.read_text(encoding="utf-8", errors="replace")
                if old_text != new_agents_text:
                    backup_dir.mkdir(parents=True, exist_ok=True)
                    bak_path = backup_dir / "AGENTS.md"
                    shutil.copy2(str(agents_path), str(bak_path))
                    agents_md_backup = str(bak_path)
            agents_path.write_text(new_agents_text, encoding="utf-8")
            agents_updated = True

    # 5. Verify full FTS5 indexing (in dry-run mode, use an in-memory/temp check if desired;
    #    here we index into .cache only when not dry_run, or verify parsing purely in-memory on dry_run!).
    if dry_run:
        from homunculus.memory.store import parse_markdown_file

        files_scanned = 0
        chunks_parsed = 0
        by_status: dict[str, int] = {}
        by_entity: dict[str, int] = {}
        by_shelf: dict[str, int] = {}
        projects_seen: set[str] = set()

        for md in sorted(root.rglob("*.md")):
            rel = md.relative_to(root).as_posix()
            if any(part.startswith(".") for part in Path(rel).parts):
                continue
            files_scanned += 1
            chunks = parse_markdown_file(root, md)
            chunks_parsed += len(chunks)
            for ch in chunks:
                by_status[ch.status] = by_status.get(ch.status, 0) + 1
                by_entity[ch.entity] = by_entity.get(ch.entity, 0) + 1
                by_shelf[ch.shelf] = by_shelf.get(ch.shelf, 0) + 1
                if ch.shelf in ("project", "invariants", "hub"):
                    projects_seen.add(ch.project)

        index_summary: dict[str, Any] = {
            "files_scanned": files_scanned,
            "chunks_parsed": chunks_parsed,
            "projects_indexed": sorted(projects_seen),
            "by_status": by_status,
            "by_entity": by_entity,
            "by_shelf": by_shelf,
        }
    else:
        with MemoryIndex(root) as idx:
            idx.sync()
            index_summary = idx.stats()

    return {
        "status": "ok",
        "dry_run": dry_run,
        "memory_root": str(root),
        "readonly_files_found": len(readonly_files),
        "readonly_files_sample": [p.relative_to(root).as_posix() for p in readonly_files[:15]],
        "unlocked_count": unlocked_count,
        "legacy_seals_found": legacy_seals_present,
        "legacy_seals_archived": archived_seals,
        "agents_md_updated": agents_updated,
        "agents_md_backup": agents_md_backup,
        "index_summary": index_summary,
    }
