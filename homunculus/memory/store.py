"""Markdown-first memory parser & writer for Homunculus v2.

Markdown files inside <memory_root>/ are the sole source of truth:
- 100% writable and human-editable in Obsidian, VS Code, or CLI/MCP
- Zero 0444 locks, zero governance_seal.json, zero manual-edit policing
- Pure Python 3.10+ stdlib (zero PyYAML dependency)
"""

from __future__ import annotations

import datetime as dt
import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from homunculus.text_utils import WIKILINK_RE as _WIKILINK_RE

VALID_STATUSES: tuple[str, ...] = ("pinned", "active", "archived")
VALID_ARCHETYPES: tuple[str, ...] = ("TRAP", "DEAD-END", "TRADE-OFF", "WIN", "NOTE")

# Map both v2 statuses and legacy v0.3.8 TIER0-TIER5 tags into 3-state gravity.
_TIER_TO_STATUS: dict[str, str] = {
    "PINNED": "pinned",
    "TIER0": "pinned",
    "TIER1": "pinned",
    "ACTIVE": "active",
    "TIER2": "active",
    "TIER3": "active",
    "TIER4": "active",
    "ARCHIVED": "archived",
    "TIER5": "archived",
}

_LESSON_HEADING_RE = re.compile(
    r"^###\s+`?([A-Z][A-Z0-9_-]{1,30})`?\s*(.*)$"
)
_TAG_BRACKET_RE = re.compile(r"\[([A-Za-z0-9_-]+)\]")
_SUBSYSTEM_START = "<!-- SUBSYSTEM-INVARIANTS:START -->"
_SUBSYSTEM_END = "<!-- SUBSYSTEM-INVARIANTS:END -->"
HANDOFF_START = "<!-- SESSION-HANDOFF:START -->"
HANDOFF_END = "<!-- SESSION-HANDOFF:END -->"
_FILE_TOKEN_RE = re.compile(r"`([A-Za-z0-9_./-]+\.[A-Za-z0-9]{1,8})`")
_FILE_ANCHOR_RE = re.compile(r"`([A-Za-z0-9_./-]+\.[A-Za-z0-9]{1,8})(?:#L\d+(?:-L\d+)?)?`")
_MEMORY_ID_RE = re.compile(r"\b(?:LL(?:-[A-Z0-9]+)?-\d+|PRIN-\d+|PB-[A-Z0-9]+-\d+|MEM-[A-Z0-9_-]+)\b")
_INV_ID_RE = re.compile(r"\bINV:[A-Za-z0-9_.-]+:\d+(?::[0-9a-f]{8})?\b")
_STATUS_NOTE_LINE_RE = re.compile(
    r"(?m)^[ \t]*-\s*\*\*Status[- ]Note(?:\s*\([^)]*\))?:\*\*[^\n]*(?:\n[ \t]+(?![ \t]*-\s*\*\*)[^\n]*)*\n?"
)
_QUARANTINE_ZONE_RE = re.compile(
    r"<!--\s*QUARANTINE-ZONE:START\s*-->.*?<!--\s*QUARANTINE-ZONE:END\s*-->",
    re.DOTALL,
)


def strip_status_notes(text: str) -> str:
    """Remove non-semantic Status Note lines so hygiene metadata never alters indexing or hashes."""
    return _STATUS_NOTE_LINE_RE.sub("", text or "").strip()


@dataclass
class MemoryChunk:
    chunk_id: str
    rel_path: str
    entity: str
    project: str
    shelf: str  # project | invariants | principles | host_runtime | standards | profile | hub
    kind: str  # lesson | invariant | principle | standard | profile | hub
    title: str
    status: str  # pinned | active | archived
    archetype: str  # TRAP | DEAD-END | TRADE-OFF | WIN | NOTE
    scope: str
    files_bound: list[str] = field(default_factory=list)
    body: str = ""
    line_start: int = 1
    line_end: int = 1
    legacy_tier: str = ""

    @property
    def indexable_body(self) -> str:
        return strip_status_notes(self.body)

    @property
    def body_sha256(self) -> str:
        payload = f"{self.title}\n{self.scope}\n{','.join(self.files_bound)}\n{self.indexable_body}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


def parse_frontmatter(text: str) -> tuple[dict[str, str], str, int]:
    """Parse simple flat YAML frontmatter without PyYAML.

    Returns (metadata_dict, body_without_frontmatter, body_start_line_1based).
    """
    if not text.startswith("---"):
        return {}, text, 1
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text, 1
    end_idx = None
    for idx in range(1, min(len(lines), 80)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text, 1

    meta: dict[str, str] = {}
    for line in lines[1:end_idx]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, val = stripped.split(":", 1)
        k = key.strip()
        v = val.strip()
        if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
            v = v[1:-1]
        meta[k] = v
    rest = "\n".join(lines[end_idx + 1 :])
    return meta, rest, end_idx + 2


def _infer_entity_project_shelf(rel_path: str, meta: dict[str, str]) -> tuple[str, str, str]:
    """Infer (entity, project, shelf) from frontmatter and relative POSIX path."""
    parts = Path(rel_path).parts
    entity = meta.get("entity", "").strip()
    project = meta.get("project", "").strip()

    if parts and parts[0] == "Projects" and len(parts) >= 2:
        if not project:
            project = parts[1]
        shelf = "project"
    elif parts and parts[0] == "Principles":
        entity = entity or "shared"
        project = project or "Principles"
        shelf = "principles"
    elif parts and parts[0] == "Host_Runtime":
        entity = entity or "shared"
        project = project or "Host_Runtime"
        shelf = "host_runtime"
    elif parts and parts[0] == "Standards_and_Specs":
        entity = entity or "shared"
        project = project or "Standards_and_Specs"
        shelf = "standards"
    elif parts and parts[0] == "Profile":
        entity = entity or "shared"
        project = project or "Profile"
        shelf = "profile"
    else:
        # Fail-closed isolation: unlisted top-level folders (e.g. Briefings/, Notes/) must NOT
        # silently become entity='shared' and bleed across isolated client entities.
        # Explicit frontmatter `entity: "shared"` is still honored.
        entity = entity or "default"
        project = project or (parts[0] if len(parts) >= 2 else "General")
        shelf = "general"

    return entity or "default", project, shelf


def _is_quarantine_or_excluded(rel_path: str) -> bool:
    """Exclude Quarantine/, Handoffs/, .cache/, .obsidian/, Directory/, Tasks/, Version_Logs/ from recall chunks."""
    parts = Path(rel_path).parts
    if any(p.startswith(".") for p in parts):
        return True
    if not parts:
        return True
    if parts[0] in ("Directory", "Tasks", "Diagrams", "Templates", "Handoffs"):
        return True
    if "Quarantine" in parts or "Version_Logs" in parts:
        return True
    name = parts[-1]
    if name in ("AGENTS.md", "README.md") and len(parts) == 1:
        return True
    return False


def _extract_subsystem_invariants(
    lines: list[str],
    rel_path: str,
    entity: str,
    project: str,
) -> list[MemoryChunk]:
    """Parse <!-- SUBSYSTEM-INVARIANTS:START/END --> Markdown table rows as pinned chunks."""
    chunks: list[MemoryChunk] = []
    in_block = False
    row_idx = 0
    for lineno, line in enumerate(lines, start=1):
        stripped = line.strip()
        if _SUBSYSTEM_START in stripped:
            in_block = True
            continue
        if _SUBSYSTEM_END in stripped:
            in_block = False
            continue
        if not in_block or not stripped.startswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if len(cells) < 3:
            continue
        # Skip header & separator rows.
        if all(set(c) <= {"-", ":", " "} for c in cells):
            continue
        if cells[0].lower().startswith("subsystem"):
            continue
        subsystem = cells[0].replace("**", "").strip()
        if not subsystem:
            continue
        row_idx += 1
        must_keep = cells[1]
        retired = cells[2]
        refs = cells[3] if len(cells) >= 4 else ""
        files_bound = sorted(set(_FILE_TOKEN_RE.findall(subsystem + " " + refs)))
        scope_m = re.search(r"\[scope:\s*([^\]]+)\]", subsystem)
        scope = scope_m.group(1).strip() if scope_m else "subsystem"
        body = f"Must-Keep Invariants: {must_keep}\nRetired Bloat / Anti-Patterns: {retired}"
        if refs:
            body += f"\nRefs: {refs}"
        cid = f"INV:{project}:{row_idx}:{hashlib.sha256(subsystem.encode('utf-8')).hexdigest()[:8]}"
        chunks.append(
            MemoryChunk(
                chunk_id=cid,
                rel_path=rel_path,
                entity=entity,
                project=project,
                shelf="invariants",
                kind="invariant",
                title=f"Invariant — {subsystem}",
                status="pinned",
                archetype="TRAP",
                scope=scope,
                files_bound=files_bound,
                body=body,
                line_start=lineno,
                line_end=lineno,
                legacy_tier="TIER1",
            )
        )
    return chunks


def _extract_lesson_sections(
    lines: list[str],
    rel_path: str,
    entity: str,
    project: str,
    shelf: str,
    is_archive_path: bool,
) -> list[MemoryChunk]:
    """Parse ### `LL-xxx` / ### `PRIN-xxx` sections into MemoryChunks."""
    headings: list[tuple[int, str, str]] = []
    for idx, line in enumerate(lines):
        m = _LESSON_HEADING_RE.match(line.strip())
        if m:
            ident = m.group(1)
            # Only treat structured memory IDs (LL-*, PRIN-*, MEM-*, PB-*) or bracket-tagged headings as entries.
            rest = m.group(2)
            if (
                ident.startswith(("LL-", "PRIN-", "MEM-", "PB-"))
                or _TAG_BRACKET_RE.search(rest)
            ):
                headings.append((idx, ident, rest))

    chunks: list[MemoryChunk] = []
    for h_i, (start_idx, ident, rest) in enumerate(headings):
        end_idx = headings[h_i + 1][0] if h_i + 1 < len(headings) else len(lines)
        # Stop before a top-level ## section divider.
        for scan in range(start_idx + 1, end_idx):
            if lines[scan].startswith("## ") or lines[scan].strip() == "---":
                end_idx = scan
                break

        section_lines = lines[start_idx:end_idx]
        body_text = "\n".join(section_lines[1:]).strip()
        tags = [t.upper() for t in _TAG_BRACKET_RE.findall(rest)]

        status = "archived" if is_archive_path else "active"
        legacy_tier = ""
        archetype = "NOTE"
        for tag in tags:
            if tag in _TIER_TO_STATUS:
                legacy_tier = tag
                if not is_archive_path:
                    status = _TIER_TO_STATUS[tag]
            elif tag in VALID_ARCHETYPES:
                archetype = tag

        # Clean title after removing tags and leading dashes.
        title_clean = _TAG_BRACKET_RE.sub("", rest).strip(" —-:")
        title = f"{ident} — {title_clean}" if title_clean else ident

        scope = "global"
        files_bound: list[str] = []
        indexable_text = strip_status_notes(body_text)
        for sline in indexable_text.splitlines():
            sm = re.match(r"^\s*-\s*\*\*Scope:\*\*\s*`?([^`\n]+)`?", sline, re.IGNORECASE)
            if sm:
                scope = sm.group(1).strip()
            fm = re.match(r"^\s*-\s*\*\*(?:Files|Active Operational Binding|Bound Files):\*\*\s*(.+)$", sline, re.IGNORECASE)
            if fm:
                files_bound.extend(_FILE_TOKEN_RE.findall(fm.group(1)))
        if not files_bound:
            files_bound = _FILE_TOKEN_RE.findall(title + "\n" + indexable_text)[:12]
        files_bound = sorted(set(files_bound))

        kind = "principle" if shelf == "principles" or ident.startswith("PRIN-") else "lesson"
        cid = f"{kind.upper()}:{project}:{ident}:{hashlib.sha256(rel_path.encode('utf-8')).hexdigest()[:6]}"
        chunks.append(
            MemoryChunk(
                chunk_id=cid,
                rel_path=rel_path,
                entity=entity,
                project=project,
                shelf=shelf,
                kind=kind,
                title=title,
                status=status,
                archetype=archetype,
                scope=scope,
                files_bound=files_bound,
                body=body_text,
                line_start=start_idx + 1,
                line_end=end_idx,
                legacy_tier=legacy_tier,
            )
        )
    return chunks


def parse_markdown_file(
    memory_root: Path,
    file_path: Path,
    *,
    text: str | None = None,
) -> list[MemoryChunk]:
    """Parse a single Markdown file inside memory_root into indexable MemoryChunks."""
    rel_path = file_path.resolve().relative_to(memory_root.resolve()).as_posix()
    if _is_quarantine_or_excluded(rel_path):
        return []
    if text is None:
        try:
            text = file_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return []

    meta, body_no_fm, body_start_line = parse_frontmatter(text)
    if meta.get("quarantined", "").lower() == "true":
        return []

    entity, project, shelf = _infer_entity_project_shelf(rel_path, meta)
    # If a project subfile omits entity, inherit from sibling Project Hub frontmatter.
    if entity == "default" and shelf == "project":
        hub_candidate = memory_root / "Projects" / project / f"{project}.md"
        if hub_candidate.is_file() and hub_candidate.resolve() != file_path.resolve():
            try:
                hub_meta, _, _ = parse_frontmatter(hub_candidate.read_text(encoding="utf-8", errors="replace"))
                if hub_meta.get("entity"):
                    entity = hub_meta["entity"]
            except OSError:
                pass

    lines = text.splitlines()
    parts = Path(rel_path).parts
    is_archive_path = "Archive" in parts or "_Archive" in file_path.name
    chunks: list[MemoryChunk] = []

    # 1. Extract SUBSYSTEM-INVARIANTS table rows (always pinned unless inside Archive).
    if _SUBSYSTEM_START in text and not is_archive_path:
        chunks.extend(_extract_subsystem_invariants(lines, rel_path, entity, project))

    # 2. Extract structured lesson / principle / playbook sections.
    structured = _extract_lesson_sections(lines, rel_path, entity, project, shelf, is_archive_path)
    chunks.extend(structured)

    # 3. For Profile, Standards, or Project Hubs without lesson entries, index a concise doc chunk.
    if shelf == "profile":
        chunks.append(
            MemoryChunk(
                chunk_id=f"PROFILE:{rel_path}",
                rel_path=rel_path,
                entity="shared",
                project="Profile",
                shelf="profile",
                kind="profile",
                title=meta.get("title") or file_path.stem,
                status="pinned",
                archetype="NOTE",
                scope="global",
                files_bound=[],
                body=body_no_fm.strip()[:4000],
                line_start=body_start_line,
                line_end=len(lines),
                legacy_tier=meta.get("tier", "TIER0"),
            )
        )
    elif shelf == "standards" and not structured:
        chunks.append(
            MemoryChunk(
                chunk_id=f"STD:{file_path.stem}",
                rel_path=rel_path,
                entity=entity,
                project="Standards_and_Specs",
                shelf="standards",
                kind="standard",
                title=meta.get("title") or file_path.stem.replace("_", " "),
                status="active",
                archetype="NOTE",
                scope="standards",
                files_bound=[],
                body=body_no_fm.strip()[:4000],
                line_start=body_start_line,
                line_end=len(lines),
            )
        )
    elif shelf == "project" and file_path.name == f"{project}.md":
        # Extract concise Project Hub summary (excluding AUTO-TREE and SESSION-HANDOFF blocks).
        cleaned_hub = re.sub(
            r"<!-- AUTO-TREE:START -->.*?<!-- AUTO-TREE:END -->",
            "",
            body_no_fm,
            flags=re.DOTALL,
        )
        cleaned_hub = re.sub(
            r"<!-- SESSION-HANDOFF:START -->.*?<!-- SESSION-HANDOFF:END -->",
            "",
            cleaned_hub,
            flags=re.DOTALL,
        ).strip()
        chunks.append(
            MemoryChunk(
                chunk_id=f"HUB:{project}",
                rel_path=rel_path,
                entity=entity,
                project=project,
                shelf="hub",
                kind="hub",
                title=f"{project} — Project Hub",
                status="active",
                archetype="NOTE",
                scope=f"project:{project}",
                files_bound=[],
                body=cleaned_hub[:3000],
                line_start=body_start_line,
                line_end=len(lines),
            )
        )

    return chunks


def read_project_hub_meta(memory_root: Path, project: str) -> dict[str, Any]:
    """Read project hub frontmatter, SESSION-HANDOFF block, and open [TBD] count."""
    hub = memory_root / "Projects" / project / f"{project}.md"
    if not hub.is_file():
        return {"exists": False, "project": project, "hub_path": str(hub)}
    text = hub.read_text(encoding="utf-8", errors="replace")
    meta, _body, _ = parse_frontmatter(text)
    handoff = ""
    hm = re.search(
        rf"{re.escape(HANDOFF_START)}(.*?){re.escape(HANDOFF_END)}",
        text,
        flags=re.DOTALL,
    )
    if hm:
        handoff = hm.group(1).strip()
    tbd_count = len(re.findall(r"\[TBD:\s*[^\]]+\]", text))
    return {
        "exists": True,
        "project": project,
        "entity": meta.get("entity", "default"),
        "compartment": meta.get("compartment", "private"),
        "local_path": meta.get("local_path", ""),
        "repo_head_sha": meta.get("repo_head_sha", ""),
        "tree_hash": meta.get("tree_hash", ""),
        "status": meta.get("status", ""),
        "last_synced": meta.get("last_synced", ""),
        "hub_path": str(hub),
        "handoff": handoff,
        "open_tbd_count": tbd_count,
    }


def extract_memory_anchors(text: str) -> list[str]:
    """Extract embedded memory IDs (LL-*, PRIN-*, PB-*, MEM-*, INV:*) and [[wikilinks]] outside QUARANTINE-ZONE."""
    cleaned = _QUARANTINE_ZONE_RE.sub("", text or "")
    found: list[str] = []
    seen: set[str] = set()
    for pat in (_INV_ID_RE, _MEMORY_ID_RE):
        for m in pat.findall(cleaned):
            tok = m.strip()
            if tok and tok not in seen:
                seen.add(tok)
                found.append(tok)
    for m in _WIKILINK_RE.findall(cleaned):
        wl = m.strip()
        if not wl:
            continue
        # Normalize path-style wikilinks (../../Handoffs/... or Projects/...) to stem name.
        stem = Path(wl).stem if "/" in wl or wl.endswith(".md") else wl
        if stem and stem not in seen:
            seen.add(stem)
            found.append(stem)
    return found


def extract_referenced_files(text: str) -> list[str]:
    """Extract backtick-quoted file paths (ignoring #L suffixes and QUARANTINE-ZONE) from handoff text."""
    cleaned = _QUARANTINE_ZONE_RE.sub("", text or "")
    found: list[str] = []
    seen: set[str] = set()
    for m in _FILE_ANCHOR_RE.findall(cleaned):
        tok = m.strip()
        if tok and tok not in seen:
            seen.add(tok)
            found.append(tok)
    return found[:40]


def init_memory(memory_root: Path, mode: str = "headless") -> dict[str, Any]:
    """Bootstrap a clean, 100% writable dynamic Homunculus v2 memory vault."""
    root = memory_root.expanduser().resolve()
    created: list[str] = []
    for sub in ("Directory", "Projects", "Handoffs", "Tasks", "Principles", "Host_Runtime", "Profile", "Standards_and_Specs", ".cache"):
        p = root / sub
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
            created.append(sub)

    today = dt.date.today().isoformat()
    agents_md = root / "AGENTS.md"
    if not agents_md.exists():
        agents_md.write_text(
            "# Homunculus Dynamic Memory Rules\n\n"
            "1. **Markdown Source of Truth:** All files under `<memory_root>/` are 100% writable and Git-backed. "
            "Edit, archive, or delete stale/poisoning notes directly or via `homunculus_memory`—`.cache/memory_fts.db` re-indexes automatically.\n"
            "2. **3-State Gravity:** `pinned` (always surfaced for active project/scope), `active` (ranked via FTS5 + optional local embeddings), "
            "`archived` (excluded from default recall, freely editable).\n"
            "3. **Entity Isolation & Quarantine:** Never cross-link distinct `entity:` scopes without approval; keep unverified notes in `Projects/<Project>/Quarantine/`.\n",
            encoding="utf-8",
        )
        created.append("AGENTS.md")

    profile_md = root / "Profile" / "Decision_Profile.md"
    if not profile_md.exists():
        profile_md.write_text(
            f"---\ntitle: \"Co-Engineering Decision Profile\"\nentity: \"shared\"\ncompartment: \"private\"\nlast_synced: \"{today}\"\n---\n\n"
            "# Co-Engineering Decision Profile\n\n"
            "1. **Priority:** `1. Accuracy & Truth > 2. Efficiency > 3. Data Safety > 4. Speed`.\n"
            "2. **Dynamic Memory:** Curate memories freely; rely on Git history for undo rather than read-only locks.\n",
            encoding="utf-8",
        )
        created.append("Profile/Decision_Profile.md")

    principles_md = root / "Principles" / "Engineering_Principles.md"
    if not principles_md.exists():
        principles_md.write_text(
            f"---\ntitle: \"Cross-Cutting Engineering Principles\"\nentity: \"shared\"\ncompartment: \"cleanroom\"\nauthoritative: false\nlast_synced: \"{today}\"\n---\n\n"
            "# Cross-Cutting Engineering Principles (`PRIN-xxx`)\n\n"
            "> Project-agnostic principles free of client names, project stems, or local paths.\n",
            encoding="utf-8",
        )
        created.append("Principles/Engineering_Principles.md")

    host_md = root / "Host_Runtime" / "Host_Runtime_Lessons.md"
    if not host_md.exists():
        host_md.write_text(
            f"---\ntitle: \"Workstation Host & Local-Model Runtime Lessons\"\nentity: \"shared\"\ncompartment: \"private\"\nauthoritative: false\nlast_synced: \"{today}\"\n---\n\n"
            "# Host_Runtime Lessons (`LL-HOST-xxx`)\n\n"
            "> Workstation-local tool and runtime guardrails shared across local projects.\n",
            encoding="utf-8",
        )
        created.append("Host_Runtime/Host_Runtime_Lessons.md")

    gitignore = root / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text(".cache/\n*.db\n*.db-wal\n*.db-shm\n", encoding="utf-8")
        created.append(".gitignore")

    return {"status": "ok", "memory_root": str(root), "mode": mode, "created": created}


def init_project(
    memory_root: Path,
    project: str,
    entity: str,
    compartment: str = "private",
    repo_path: str = "",
) -> dict[str, Any]:
    """Initialize a project dossier, lessons ledger, Quarantine folder, and entity task umbrella."""
    root = memory_root.expanduser().resolve()
    today = dt.date.today().isoformat()
    proj_dir = root / "Projects" / project
    (proj_dir / "Quarantine").mkdir(parents=True, exist_ok=True)
    (root / "Handoffs" / project).mkdir(parents=True, exist_ok=True)
    (root / "Tasks").mkdir(parents=True, exist_ok=True)

    hub = proj_dir / f"{project}.md"
    if not hub.exists():
        hub.write_text(
            f"---\nproject: \"{project}\"\nentity: \"{entity}\"\ncompartment: \"{compartment}\"\n"
            f"local_path: \"{repo_path}\"\nlast_synced: \"{today}\"\n---\n\n"
            f"# {project}\n\n"
            "## Session Handoff\n"
            f"{HANDOFF_START}\n_Initial project setup ({today})._\n{HANDOFF_END}\n\n"
            "## Repository Tree\n"
            "<!-- AUTO-TREE:START -->\n```text\n(pending sync_tree)\n```\n<!-- AUTO-TREE:END -->\n",
            encoding="utf-8",
        )

    lessons = proj_dir / f"{project}_Lessons_Learned.md"
    if not lessons.exists():
        lessons.write_text(
            f"---\nproject: \"{project}\"\nentity: \"{entity}\"\ncompartment: \"{compartment}\"\n"
            f"note_type: \"lessons_learned\"\nauthoritative: false\nlast_synced: \"{today}\"\n---\n\n"
            f"# {project} — Lessons Learned\n\n"
            "## Subsystem Invariants\n\n"
            f"{_SUBSYSTEM_START}\n"
            "| Subsystem / Module | Must-Keep Invariants | Retired Bloat / Anti-Patterns | Refs |\n"
            "| :--- | :--- | :--- | :--- |\n"
            f"{_SUBSYSTEM_END}\n\n"
            "## Lessons Ledger\n",
            encoding="utf-8",
        )

    quarantine_readme = proj_dir / "Quarantine" / "Quarantine_README.md"
    if not quarantine_readme.exists():
        quarantine_readme.write_text(
            f"# {project} Quarantine\n\n[QUARANTINED — DO NOT CITE AS FACT]\n",
            encoding="utf-8",
        )

    task_file = root / "Tasks" / f"{entity}_Tasks.md"
    if not task_file.exists():
        task_file.write_text(
            f"---\nentity: \"{entity}\"\ncompartment: \"{compartment}\"\nlast_synced: \"{today}\"\n---\n\n"
            f"# {entity} — Task Umbrella\n\n## {project}\n- [ ] Complete initial project verification\n",
            encoding="utf-8",
        )

    return {"status": "ok", "project": project, "entity": entity, "project_dir": str(proj_dir)}


def _next_lesson_id(lessons_file: Path, prefix: str = "LL") -> str:
    """Allocate the next unused <prefix>-NNN across the live ledger and sibling Archive/ files."""
    pat = re.compile(rf"\b{re.escape(prefix)}-(\d+)\b")
    nums: list[int] = []
    scan_files: list[Path] = []
    if lessons_file.is_file():
        scan_files.append(lessons_file)
    parent_dir = lessons_file.parent
    if parent_dir.is_dir():
        for md in sorted(parent_dir.rglob("*.md")):
            if md == lessons_file:
                continue
            try:
                rel_parts = md.relative_to(parent_dir).parts
            except ValueError:
                continue
            if "Quarantine" in rel_parts or any(p.startswith(".") for p in rel_parts):
                continue
            scan_files.append(md)
    for fp in scan_files:
        try:
            text = fp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        nums.extend(int(m.group(1)) for m in pat.finditer(text))
    nxt = (max(nums) + 1) if nums else 1
    return f"{prefix}-{nxt:03d}"


def add_lesson(
    memory_root: Path,
    project: str,
    title: str,
    symptom: str,
    root_cause: str,
    guardrail: str,
    *,
    status: str = "active",
    archetype: str = "TRAP",
    scope: str = "global",
    files: list[str] | None = None,
    lesson_id: str | None = None,
) -> dict[str, Any]:
    """Append a structured lesson entry to <Project>_Lessons_Learned.md (or Host_Runtime)."""
    status_norm = status.lower().strip()
    if status_norm not in VALID_STATUSES:
        raise ValueError(f"Invalid status '{status}'. Expected one of {VALID_STATUSES}")
    arch_norm = archetype.upper().strip()
    if arch_norm not in VALID_ARCHETYPES:
        raise ValueError(f"Invalid archetype '{archetype}'. Expected one of {VALID_ARCHETYPES}")

    root = memory_root.expanduser().resolve()
    if project == "Host_Runtime":
        target = root / "Host_Runtime" / "Host_Runtime_Lessons.md"
        prefix = "LL-HOST"
    else:
        target = root / "Projects" / project / f"{project}_Lessons_Learned.md"
        prefix = "LL"
    if not target.is_file():
        raise FileNotFoundError(f"Lessons file not found: {target}")

    lid = lesson_id or _next_lesson_id(target, prefix=prefix)
    today = dt.date.today().isoformat()
    files_line = ""
    if files:
        formatted = ", ".join(f"`{f}`" for f in files)
        files_line = f"- **Files:** {formatted}\n"

    block = (
        f"\n### `{lid}` [{status_norm.upper()}] [{arch_norm}] — {title} (`{today}`)\n"
        f"- **Scope:** `{scope}`\n"
        f"{files_line}"
        f"- **Symptom / Trap:** {symptom}\n"
        f"- **Root Cause:** {root_cause}\n"
        f"- **Guardrail:** {guardrail}\n"
    )
    with target.open("a", encoding="utf-8") as fh:
        fh.write(block)
    return {
        "status": "ok",
        "lesson_id": lid,
        "gravity": status_norm,
        "archetype": arch_norm,
        "target_file": str(target),
    }


def set_lesson_status(
    memory_root: Path,
    project: str,
    lesson_id: str,
    new_status: str,
    reason: str = "",
) -> dict[str, Any]:
    """Change a lesson's gravity status (pinned|active|archived) in-place with zero lock ceremony."""
    status_norm = new_status.lower().strip()
    if status_norm not in VALID_STATUSES:
        raise ValueError(f"Invalid status '{new_status}'. Expected one of {VALID_STATUSES}")

    root = memory_root.expanduser().resolve()
    search_dirs: list[Path] = []
    if project == "Host_Runtime":
        search_dirs.append(root / "Host_Runtime")
    elif project == "Principles":
        search_dirs.append(root / "Principles")
    else:
        search_dirs.append(root / "Projects" / project)

    heading_pat = re.compile(rf"^(###\s+`?{re.escape(lesson_id)}`?(?=\s|$|—|-|:))(.*)$")
    for base in search_dirs:
        if not base.is_dir():
            continue
        candidates: list[tuple[int, str, Path]] = []
        for md in base.rglob("*.md"):
            try:
                rel = md.relative_to(base)
            except ValueError:
                continue
            if "Quarantine" in rel.parts or any(p.startswith(".") for p in rel.parts):
                continue
            is_arch = 1 if ("Archive" in rel.parts or "_Archive" in md.name) else 0
            candidates.append((is_arch, rel.as_posix(), md))
        candidates.sort(key=lambda item: (item[0], item[1]))
        for _is_arch, _rel_s, md in candidates:
            lines = md.read_text(encoding="utf-8", errors="replace").splitlines()
            changed = False
            for idx, line in enumerate(lines):
                m = heading_pat.match(line.strip())
                if not m:
                    continue
                prefix, rest = m.group(1), m.group(2)
                # Strip existing status/tier bracket tag and insert the new one.
                cleaned = re.sub(
                    r"\s*\[(?:PINNED|ACTIVE|ARCHIVED|TIER[0-5])\]",
                    "",
                    rest,
                    flags=re.IGNORECASE,
                )
                lines[idx] = f"{prefix} [{status_norm.upper()}]{cleaned}"
                if reason:
                    clean_reason = re.sub(r"\s+", " ", str(reason)).strip()
                    if clean_reason:
                        today = dt.date.today().isoformat()
                        note = f"- **Status Note ({status_norm.upper()} — {today}):** {clean_reason}"
                        lines.insert(idx + 1, note)
                changed = True
                break
            if changed:
                md.write_text("\n".join(lines) + "\n", encoding="utf-8")
                return {
                    "status": "ok",
                    "lesson_id": lesson_id,
                    "new_status": status_norm,
                    "file": str(md),
                }

    raise FileNotFoundError(f"Lesson '{lesson_id}' not found under project '{project}'")
