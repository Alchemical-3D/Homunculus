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
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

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
_HANDOFF_START = "<!-- SESSION-HANDOFF:START -->"
_HANDOFF_END = "<!-- SESSION-HANDOFF:END -->"
_FILE_TOKEN_RE = re.compile(r"`([A-Za-z0-9_./-]+\.[A-Za-z0-9]{1,8})`")
_FILE_ANCHOR_RE = re.compile(r"`([A-Za-z0-9_./-]+\.[A-Za-z0-9]{1,8})(?:#L\d+(?:-L\d+)?)?`")
_MEMORY_ID_RE = re.compile(r"\b(?:LL(?:-[A-Z0-9]+)?-\d+|PRIN-\d+|PB-[A-Z0-9]+-\d+|MEM-[A-Z0-9_-]+)\b")
_INV_ID_RE = re.compile(r"\bINV:[A-Za-z0-9_.-]+:\d+(?::[0-9a-f]{8})?\b")
_WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)")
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


def parse_markdown_file(memory_root: Path, file_path: Path) -> list[MemoryChunk]:
    """Parse a single Markdown file inside memory_root into indexable MemoryChunks."""
    rel_path = file_path.resolve().relative_to(memory_root.resolve()).as_posix()
    if _is_quarantine_or_excluded(rel_path):
        return []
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
        rf"{re.escape(_HANDOFF_START)}(.*?){re.escape(_HANDOFF_END)}",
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


def _yaml_quote(value: str) -> str:
    """Escape backslashes, quotes, and newlines for flat single-line YAML frontmatter strings."""
    cleaned = str(value).replace("\r", " ").replace("\n", " ")
    return cleaned.replace("\\", "\\\\").replace('"', '\\"')


def _update_frontmatter_fields(text: str, updates: dict[str, str]) -> str:
    """Update existing YAML frontmatter fields strictly inside the leading --- block."""
    if not updates or not text.startswith("---"):
        return text
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return text
    end_idx = None
    for idx in range(1, min(len(lines), 80)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return text
    for idx in range(1, end_idx):
        stripped = lines[idx].strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key = stripped.split(":", 1)[0].strip()
        if key in updates and updates[key]:
            eol = "\r\n" if lines[idx].endswith("\r\n") else ("\n" if lines[idx].endswith("\n") else "")
            lines[idx] = f'{key}: "{_yaml_quote(updates[key])}"{eol}'
    return "".join(lines)


def _replace_last_marker_block(
    text: str,
    start_marker: str,
    end_marker: str,
    replacement: str,
) -> tuple[str, bool]:
    """Replace the last start/end marker block via literal slicing (immune to regex escapes and earlier examples)."""
    start_idx = text.rfind(start_marker)
    if start_idx == -1:
        return text, False
    end_idx = text.find(end_marker, start_idx + len(start_marker))
    if end_idx == -1:
        return text, False
    return text[:start_idx] + replacement + text[end_idx + len(end_marker) :], True


def _detect_git_head_sha(repo_path: str | Path | None) -> str:
    if not repo_path:
        return ""
    try:
        rp = Path(repo_path).expanduser()
        if not rp.is_dir():
            return ""
        proc = subprocess.run(
            ["git", "-C", str(rp), "rev-parse", "--short=12", "HEAD"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=2,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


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


_HANDOFF_STAMP_RE = re.compile(r"^(\d{4}-\d{2}-\d{2}(?:_\d{4})?)")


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
            f"{_HANDOFF_START}\n_Initial project setup ({today})._\n{_HANDOFF_END}\n\n"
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


def _normalize_bullet_item(step: str) -> str:
    s = str(step).strip()
    if s.startswith("- "):
        s = s[2:].strip()
    elif s.startswith("* "):
        s = s[2:].strip()
    return f"- {s}"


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
        f'project: "{_yaml_quote(project)}"',
        f'entity: "{_yaml_quote(entity)}"',
        f'compartment: "{_yaml_quote(compartment)}"',
        'note_type: "session_handoff"',
        f'created: "{_yaml_quote(created_iso)}"',
        f'title: "{_yaml_quote(handoff_title)}"',
        f'summary: "{_yaml_quote(fm_summary)}"',
        f'head_sha: "{_yaml_quote(resolved_sha)}"',
        f'tree_hash: "{_yaml_quote(tree_hash)}"',
        f'vrf_receipt: "{_yaml_quote(vrf_val)}"',
        f'memory_anchors: "{_yaml_quote(", ".join(anchors))}"',
        f'referenced_files: "{_yaml_quote(", ".join(ref_files))}"',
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
        replacement = f"{_HANDOFF_START}\n{ptr_body}\n{_HANDOFF_END}"

        new_hub_text, replaced = _replace_last_marker_block(hub_text, _HANDOFF_START, _HANDOFF_END, replacement)
        if not replaced:
            new_hub_text = hub_text.rstrip() + f"\n\n## Session Handoff\n{replacement}\n"

        fm_updates = {"last_synced": today}
        if resolved_sha:
            fm_updates["repo_head_sha"] = resolved_sha
        new_hub_text = _update_frontmatter_fields(new_hub_text, fm_updates)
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
