"""Obsidian-native atomic Markdown memory store, safe YAML, secret/symlink firewall, and fence-safe truncation."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import urllib.parse
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from homunculus.config import load_config, resolve_configured_memory_root
from homunculus.fs_io import atomic_write_text, is_symlink_or_junction, is_within
from homunculus.safety.policy import UNIVERSAL_SECRET_PATTERNS
from homunculus.safety.scanner import redact_snippet
from homunculus.text_utils import (
    ALLOWED_PLACEHOLDER_USERS,
    RE_POSIX_HOME,
    RE_WIN_USERS,
    decode_file_text,
    is_blocked_credential_filename,
)

VALID_NOTE_TYPES: tuple[str, ...] = ("trap", "decision", "invariant", "pattern")
VALID_NOTE_STATUSES: tuple[str, ...] = ("pinned", "active", "superseded", "archived")
ACTIVE_STATUSES: tuple[str, ...] = ("pinned", "active")
VALID_COMPARTMENTS: tuple[str, ...] = ("private", "public", "cleanroom")
GLOBAL_PROJECT_KEY = "_global"
SHARED_ENTITY = "shared"
RECOMMENDED_PINNED_NOTE_CHARS = 1500
RECOMMENDED_ACTIVE_NOTE_CHARS = 3000
RECOMMENDED_HANDOFF_CHARS = 4000

ENTITY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
PROJECT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
NOTE_ID_RE = re.compile(r"^MEM-[0-9a-f]{8}$")
REF_ID_RE = re.compile(r"^REF-[0-9a-f]{8}$")
VRF_RECEIPT_RE = re.compile(r"^VRF-[0-9a-fA-F]{8,32}$")
SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
WIN_ABS_PATH_RE = re.compile(r"^[A-Za-z]:[\\/]")
SAFE_BARE_YAML_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
YAML_RESERVED_WORDS = frozenset({"true", "false", "null", "yes", "no", "on", "off", "y", "n"})
CODE_FENCE_RE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})(.*)$")

ENV_SECRET_ASSIGNMENT_RE = re.compile(
    r"(?im)^\s*(?:export\s+)?[A-Z0-9_]*"
    r"(?:SECRET|API_KEY|ACCESS_KEY|PRIVATE_KEY|_TOKEN|PASSWORD|PASSWD)"
    r"[A-Z0-9_]*\s*[:=]\s*['\"]?([^\s'\"#,;]{8,})['\"]?"
)
JSON_SECRET_FIELD_RE = re.compile(
    r'(?i)"(?:api_key|access_token|auth_token|private_key|client_secret|refresh_token|password)"'
    r'\s*:\s*"([^"\s]{8,})"'
)
BEARER_TOKEN_RE = re.compile(
    r"(?i)\bBearer\s+(?:eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}|[A-Za-z0-9._~+/=-]{24,})"
)
JWT_TOKEN_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")
URI_CREDENTIAL_RE = re.compile(
    r"(?i)\b(?:https?|postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|rediss|amqps?)://"
    r"[^/\s:@]{1,64}:[^/\s@]{6,128}@"
)
URI_QUERY_SECRET_RE = re.compile(
    r"(?i)[?&](?:access_token|api_key|apikey|auth_token|token|client_secret|secret|password|sig|signature|x-amz-signature|x-amz-security-token)=([^\s&#\"']{8,})"
)
PLACEHOLDER_EXACT = frozenset({"example", "placeholder", "changeme", "redacted", "dummy", "secret", "password"})
PLACEHOLDER_PREFIXES = ("your_", "example_", "placeholder_", "fake_", "test_only_", "<", "[tbd", "xxxx", "****")


@dataclass(frozen=True)
class ProjectMeta:
    """Validated metadata parsed from projects/<project>/_project.md."""

    project: str
    entity: str
    compartment: str
    repo_path: str
    meta_path: Path


@dataclass(frozen=True)
class MemoryNote:
    """Parsed atomic Markdown memory note."""

    id: str
    title: str
    type: str
    status: str
    entity: str
    compartment: str
    project: str
    files: tuple[str, ...]
    tags: tuple[str, ...]
    supersedes: str | None
    superseded_by: str | None
    created: str
    updated: str
    body: str
    rel_path: str
    abs_path: Path
    body_sha256: str
    mtime_ns: int
    size_bytes: int


@dataclass(frozen=True)
class ReferenceSheet:
    """Parsed distilled Obsidian Markdown reference sheet."""

    id: str
    title: str
    type: str
    status: str
    entity: str
    compartment: str
    project: str
    source_file: str
    source_sha256: str
    source_pages: str | None
    files: tuple[str, ...]
    tags: tuple[str, ...]
    vrf_receipt: str | None
    created: str
    updated: str
    body: str
    rel_path: str
    abs_path: Path
    body_sha256: str
    mtime_ns: int
    size_bytes: int


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def generate_note_id() -> str:
    return f"MEM-{uuid.uuid4().hex[:8]}"


def generate_ref_id() -> str:
    return f"REF-{uuid.uuid4().hex[:8]}"


def sanitize_source_file_for_compartment(source_file: str, compartment: str) -> str:
    """Keep source_file repo-relative or basename-only for public/cleanroom compartments."""
    raw = str(source_file or "").strip()
    if not raw:
        return ""
    comp = str(compartment or "private").strip().lower()
    if comp not in ("public", "cleanroom"):
        return raw
    norm = raw.replace("\\", "/")
    norm_low = norm.lower()
    if norm_low.startswith(("http://", "https://")):
        return raw
    has_scheme = "://" in norm
    decoded_norm = urllib.parse.unquote(norm).replace("\\", "/")
    parts = [p for p in decoded_norm.split("/") if p]
    has_parent_traversal = ".." in parts
    is_abs = (
        has_scheme
        or has_parent_traversal
        or norm.startswith("/")
        or norm.startswith("~")
        or norm.startswith("//")
        or bool(WIN_ABS_PATH_RE.match(raw))
        or "/home/" in norm_low
        or "/users/" in norm_low
    )
    if is_abs:
        return parts[-1] if parts else raw
    while norm.startswith("./"):
        norm = norm[2:]
    return norm or raw


def slugify(text: str, *, max_len: int = 56) -> str:
    """Convert arbitrary text into a safe lowercase ASCII filename slug."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", str(text or "").lower()).strip("-")
    if not cleaned:
        return "note"
    if len(cleaned) > max_len:
        cleaned = cleaned[:max_len].rstrip("-") or "note"
    return cleaned


def validate_project_name(project: str) -> str:
    """Validate project folder name (or normalize 'global'/'_global')."""
    raw = str(project or "").strip()
    if raw.lower() in ("global", GLOBAL_PROJECT_KEY):
        return GLOBAL_PROJECT_KEY
    if not raw or not PROJECT_RE.match(raw) or ".." in raw or "/" in raw or "\\" in raw:
        raise ValueError(
            f"Invalid project name {raw!r}: must match ^[A-Za-z0-9][A-Za-z0-9._-]{{0,63}}$ (no path separators or '..')"
        )
    return raw


def validate_entity_name(entity: str) -> str:
    raw = str(entity or "").strip()
    if not raw or not ENTITY_RE.match(raw):
        raise ValueError(f"Invalid entity {raw!r}: must match ^[A-Za-z0-9][A-Za-z0-9._-]{{0,63}}$")
    return raw


def validate_compartment(compartment: str) -> str:
    raw = str(compartment or "private").strip().lower()
    if raw not in VALID_COMPARTMENTS:
        raise ValueError(f"Invalid compartment {raw!r}: expected one of {', '.join(VALID_COMPARTMENTS)}")
    return raw


def validate_note_type(note_type: str) -> str:
    raw = str(note_type or "").strip().lower()
    if raw not in VALID_NOTE_TYPES:
        raise ValueError(f"Invalid memory type {raw!r}: expected one of {', '.join(VALID_NOTE_TYPES)}")
    return raw


def validate_note_status(status: str) -> str:
    raw = str(status or "active").strip().lower()
    if raw not in VALID_NOTE_STATUSES:
        raise ValueError(f"Invalid memory status {raw!r}: expected one of {', '.join(VALID_NOTE_STATUSES)}")
    return raw


def resolve_memory_root(
    memory_root: str | Path | None = None,
    *,
    start_dir: Path | None = None,
) -> Path:
    """Resolve the Obsidian memory vault root without ever guessing a live user vault."""
    raw = resolve_configured_memory_root(memory_root, start_dir=start_dir)
    if raw is not None:
        return _assert_non_symlink_root(raw)
    legacy_hint = ""
    cfg, cfg_path = load_config(start_dir)
    if isinstance(cfg, dict) and isinstance(cfg.get("memory_dir"), str) and cfg["memory_dir"].strip():
        loc = str(cfg_path) if cfg_path is not None else ".homunculus.json"
        legacy_hint = (
            f" Detected legacy v1 key `memory_dir` in {loc}; v2 requires `memory.root` (or `memory_root`)."
        )
    raise ValueError(
        "Memory vault not configured. Set HOMUNCULUS_MEMORY_ROOT, add `memory.root` to .homunculus.json, "
        f"or initialize a vault via `python3 -m homunculus memory init <dir>`.{legacy_hint}"
    )


def _assert_non_symlink_root(path: Path) -> Path:
    if is_symlink_or_junction(path):
        raise ValueError(f"[SAFETY BLOCK] Memory vault root cannot be a symlink or junction: {path}")
    return path.resolve()


def ensure_safe_vault_path(vault_root: Path, target_path: Path) -> Path:
    """Block symlink escapes on target_path and every intermediate component inside vault_root."""
    root_res = _assert_non_symlink_root(vault_root)
    if is_symlink_or_junction(target_path):
        raise ValueError(f"[SAFETY BLOCK] Symlink target blocked inside memory vault: {target_path}")
    # Walk components strictly below vault_root so OS temp symlinks above root (e.g. /tmp -> /private/tmp) do not false-block.
    rel_parts: tuple[str, ...] | None = None
    for base in (vault_root, root_res):
        try:
            rel_parts = target_path.relative_to(base).parts
            break
        except ValueError:
            continue
    if rel_parts is not None:
        cur = root_res
        for part in rel_parts:
            if part in ("", "."):
                continue
            cur = cur / part
            if is_symlink_or_junction(cur):
                raise ValueError(f"[SAFETY BLOCK] Symlink component blocked inside memory vault: {cur}")
    try:
        resolved = target_path.resolve()
    except OSError as exc:
        raise ValueError(f"[SAFETY BLOCK] Unable to resolve vault path {target_path}: {exc}") from exc
    if resolved != root_res and not is_within(resolved, root_res):
        raise ValueError(f"[SAFETY BLOCK] Path escapes memory vault boundary: {target_path}")
    return resolved


def _is_placeholder_secret(val: str) -> bool:
    low = val.strip().lower()
    return low in PLACEHOLDER_EXACT or low.startswith(PLACEHOLDER_PREFIXES)


def scan_memory_secrets(
    text: str,
    *,
    label: str = "memory",
    files: list[str] | tuple[str, ...] | None = None,
) -> list[str]:
    """Detect secrets, private keys, tokens, .env credentials, or credential file refs."""
    findings: list[str] = []
    norm = str(text or "").replace("\r\n", "\n")
    for lineno, line in enumerate(norm.splitlines(), start=1):
        for rule_name, rx in UNIVERSAL_SECRET_PATTERNS:
            m = rx.search(line)
            if m:
                findings.append(f"[SECRET:{rule_name}] {label}:{lineno}: {redact_snippet(line, m)}")
        m_env = ENV_SECRET_ASSIGNMENT_RE.search(line)
        if m_env and not _is_placeholder_secret(m_env.group(1)):
            findings.append(f"[SECRET:dotenv_secret_assignment] {label}:{lineno}: {redact_snippet(line, m_env)}")
        m_json = JSON_SECRET_FIELD_RE.search(line)
        if m_json and not _is_placeholder_secret(m_json.group(1)):
            findings.append(f"[SECRET:json_secret_field] {label}:{lineno}: {redact_snippet(line, m_json)}")
        m_bearer = BEARER_TOKEN_RE.search(line)
        if m_bearer:
            findings.append(f"[SECRET:bearer_token] {label}:{lineno}: {redact_snippet(line, m_bearer)}")
        m_jwt = JWT_TOKEN_RE.search(line)
        if m_jwt:
            findings.append(f"[SECRET:jwt_token] {label}:{lineno}: {redact_snippet(line, m_jwt)}")
        m_uri = URI_CREDENTIAL_RE.search(line)
        if m_uri:
            pw_part = m_uri.group(0).rsplit("@", 1)[0].rsplit(":", 1)[-1]
            if not _is_placeholder_secret(pw_part):
                findings.append(f"[SECRET:uri_embedded_credential] {label}:{lineno}: {redact_snippet(line, m_uri)}")
        m_qs = URI_QUERY_SECRET_RE.search(line)
        if m_qs and not _is_placeholder_secret(m_qs.group(1)):
            findings.append(f"[SECRET:uri_query_secret] {label}:{lineno}: {redact_snippet(line, m_qs)}")

    for raw_file in files or ():
        clean_f = str(raw_file or "").strip().replace("\\", "/")
        if not clean_f:
            continue
        base = clean_f.rsplit("/", 1)[-1]
        if is_blocked_credential_filename(base):
            findings.append(f"[SECRET:credential_filename] {label}: blocked file reference {base!r}")
    return findings


def find_workstation_paths(*texts: str) -> list[str]:
    """Return non-placeholder workstation home-directory paths found across one or more text fields."""
    hits: list[str] = []
    raw = "\n".join(str(t) for t in texts if t)
    for rx in (RE_POSIX_HOME, RE_WIN_USERS):
        for m in rx.finditer(raw):
            if m.group(1).lower() not in ALLOWED_PLACEHOLDER_USERS and m.group(0) not in hits:
                hits.append(m.group(0))
    return hits


def assert_no_secrets(
    text: str,
    *,
    label: str = "memory",
    files: list[str] | tuple[str, ...] | None = None,
) -> None:
    findings = scan_memory_secrets(text, label=label, files=files)
    if findings:
        raise ValueError(f"[SECRET FIREWALL] Blocked writing sensitive material into {label}: {findings[0]}")


def serialize_yaml_scalar(value: Any, *, allow_bare: bool = False) -> str:
    """Serialize a scalar safely for YAML 1.2 / Obsidian Properties without injection risk."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    text = str(value)
    if allow_bare and SAFE_BARE_YAML_RE.match(text) and text.lower() not in YAML_RESERVED_WORDS:
        return text
    return json.dumps(text, ensure_ascii=False)


def serialize_frontmatter(fields: list[tuple[str, Any, bool]]) -> str:
    """Serialize ordered (key, value, allow_bare) frontmatter entries cleanly."""
    lines = ["---"]
    for key, value, allow_bare in fields:
        if isinstance(value, (list, tuple)):
            if not value:
                lines.append(f"{key}: []")
            else:
                lines.append(f"{key}:")
                for item in value:
                    lines.append(f"  - {serialize_yaml_scalar(str(item), allow_bare=False)}")
        else:
            lines.append(f"{key}: {serialize_yaml_scalar(value, allow_bare=allow_bare)}")
    lines.append("---")
    return "\n".join(lines) + "\n"


def _parse_yaml_scalar(raw: str) -> Any:
    val = raw.strip()
    if val in ("", "null", "~", "Null", "NULL"):
        return None
    if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
        try:
            parsed = json.loads(val)
            return str(parsed) if not isinstance(parsed, str) else parsed
        except json.JSONDecodeError:
            return val[1:-1]
    if len(val) >= 2 and val[0] == "'" and val[-1] == "'":
        return val[1:-1].replace("''", "'")
    return val


def _parse_inline_list(raw: str) -> list[str]:
    inner = raw.strip()
    if inner == "[]":
        return []
    try:
        parsed = json.loads(inner)
        if isinstance(parsed, list):
            return [str(x) for x in parsed if str(x).strip()]
    except json.JSONDecodeError:
        pass
    body = inner[1:-1].strip()
    if not body:
        return []
    items: list[str] = []
    for part in body.split(","):
        val = _parse_yaml_scalar(part)
        if val is not None and str(val).strip():
            items.append(str(val))
    return items


def parse_note_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse Obsidian-native YAML frontmatter supporting scalars, nulls, and string lists."""
    norm = text.lstrip("\ufeff").replace("\r\n", "\n")
    lines = norm.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, norm
    end_idx = 0
    fields: dict[str, Any] = {}
    list_key: str | None = None
    for idx in range(1, len(lines)):
        raw_line = lines[idx].rstrip("\n")
        if raw_line.strip() == "---":
            end_idx = idx
            break
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        if list_key is not None and re.match(r"^\s+-\s*(.*)$", raw_line):
            item_raw = re.match(r"^\s+-\s*(.*)$", raw_line)
            if item_raw is not None:
                val = _parse_yaml_scalar(item_raw.group(1))
                if val is not None and str(val).strip():
                    fields[list_key].append(str(val))
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):(?:\s*(.*))?$", raw_line)
        if m:
            key = m.group(1).strip()
            val_raw = (m.group(2) or "").strip()
            if val_raw == "":
                # Could be a block list or null; peek next non-empty line.
                next_is_list = False
                for probe in range(idx + 1, len(lines)):
                    probe_line = lines[probe].rstrip("\n")
                    if probe_line.strip() == "---":
                        break
                    if not probe_line.strip():
                        continue
                    next_is_list = bool(re.match(r"^\s+-\s*", probe_line))
                    break
                if next_is_list:
                    fields[key] = []
                    list_key = key
                else:
                    fields[key] = None
                    list_key = None
            elif val_raw.startswith("[") and val_raw.endswith("]"):
                fields[key] = _parse_inline_list(val_raw)
                list_key = None
            else:
                fields[key] = _parse_yaml_scalar(val_raw)
                list_key = None
        else:
            list_key = None
    if end_idx == 0:
        return {}, norm
    body = "".join(lines[end_idx + 1 :])
    if body.startswith("\n"):
        body = body[1:]
    return fields, body


def normalize_str_list(raw: Any) -> tuple[str, ...]:
    if raw is None:
        return ()
    if isinstance(raw, str):
        items = [s.strip() for s in raw.split(",") if s.strip()]
    elif isinstance(raw, (list, tuple)):
        items = [str(x).strip() for x in raw if str(x).strip()]
    else:
        return ()
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return tuple(out)


def _normalize_str_list(raw: Any) -> tuple[str, ...]:
    return normalize_str_list(raw)


def render_memory_markdown(
    *,
    note_id: str,
    title: str,
    note_type: str,
    status: str,
    entity: str,
    compartment: str,
    files: tuple[str, ...],
    tags: tuple[str, ...],
    supersedes: str | None,
    superseded_by: str | None,
    created: str,
    updated: str,
    body: str,
) -> str:
    """Render an atomic Obsidian-native Markdown memory file."""
    fm = serialize_frontmatter(
        [
            ("id", note_id, True),
            ("title", title, False),
            ("type", note_type, True),
            ("status", status, True),
            ("entity", entity, True),
            ("compartment", compartment, True),
            ("files", list(files), False),
            ("tags", list(tags), False),
            ("supersedes", supersedes, True),
            ("superseded_by", superseded_by, True),
            ("created", created, False),
            ("updated", updated, False),
        ]
    )
    clean_body = str(body or "").replace("\r\n", "\n").strip()
    return f"{fm}\n{clean_body}\n"


def render_reference_markdown(
    *,
    ref_id: str,
    title: str,
    status: str,
    entity: str,
    compartment: str,
    source_file: str,
    source_sha256: str,
    source_pages: str | None,
    files: tuple[str, ...],
    tags: tuple[str, ...],
    vrf_receipt: str | None,
    created: str,
    updated: str,
    body: str,
) -> str:
    """Render an Obsidian-native Markdown distilled reference sheet."""
    fm = serialize_frontmatter(
        [
            ("id", ref_id, True),
            ("title", title, False),
            ("type", "reference", True),
            ("status", status, True),
            ("entity", entity, True),
            ("compartment", compartment, True),
            ("source_file", source_file, False),
            ("source_sha256", source_sha256, False),
            ("source_pages", source_pages, False),
            ("files", list(files), False),
            ("tags", list(tags), False),
            ("vrf_receipt", vrf_receipt, True),
            ("created", created, False),
            ("updated", updated, False),
        ]
    )
    clean_body = str(body or "").replace("\r\n", "\n").strip()
    return f"{fm}\n{clean_body}\n"


def init_vault(vault_root: str | Path) -> dict[str, Any]:
    """Initialize a clean-slate Obsidian-native v2 memory vault."""
    root = _assert_non_symlink_root(Path(str(vault_root)).expanduser())
    root.mkdir(parents=True, exist_ok=True)
    for sub in (".cache", "global", "projects"):
        sub_dir = ensure_safe_vault_path(root, root / sub)
        sub_dir.mkdir(parents=True, exist_ok=True)
    return {
        "status": "ok",
        "vault_root": str(root),
        "directories": [".cache", "global", "projects"],
    }


def init_project(
    vault_root: str | Path,
    project: str,
    *,
    entity: str,
    compartment: str = "private",
    repo_path: str = "",
) -> dict[str, Any]:
    """Initialize a project folder with its minimal _project.md hub."""
    proj = validate_project_name(project)
    if proj == GLOBAL_PROJECT_KEY:
        raise ValueError("Cannot run init-project on reserved 'global' namespace.")
    ent = validate_entity_name(entity)
    comp = validate_compartment(compartment)
    root = _assert_non_symlink_root(Path(str(vault_root)).expanduser())
    init_vault(root)

    projects_root = ensure_safe_vault_path(root, root / "projects")
    if projects_root.is_dir():
        for existing in projects_root.iterdir():
            if existing.name.lower() == proj.lower() and existing.name != proj:
                raise ValueError(
                    f"[SAFETY BLOCK] Project name {proj!r} collides case-insensitively with existing project "
                    f"{existing.name!r} (unsafe on macOS/Windows filesystems)."
                )
    proj_dir = ensure_safe_vault_path(root, projects_root / proj)
    proj_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("memories", "handoffs"):
        sub_dir = ensure_safe_vault_path(root, proj_dir / sub)
        sub_dir.mkdir(parents=True, exist_ok=True)

    meta_path = ensure_safe_vault_path(root, proj_dir / "_project.md")
    clean_repo = str(repo_path or "").strip()
    if clean_repo:
        try:
            rp = Path(clean_repo).expanduser()
            clean_repo = str(rp.resolve()) if rp.exists() else clean_repo.rstrip("/\\") or clean_repo
        except OSError:
            clean_repo = clean_repo.rstrip("/\\") or clean_repo
    fm = serialize_frontmatter(
        [
            ("project", proj, True),
            ("entity", ent, True),
            ("compartment", comp, True),
            ("repo_path", clean_repo, False),
        ]
    )
    content = f"{fm}\n# {proj}\n\nEntity: `{ent}` · Compartment: `{comp}`\n"
    atomic_write_text(meta_path, content)
    return {
        "status": "ok",
        "project": proj,
        "entity": ent,
        "compartment": comp,
        "repo_path": clean_repo,
        "meta_path": str(meta_path),
    }


def load_project_meta(vault_root: Path, project: str) -> ProjectMeta:
    """Load and validate _project.md for a project (fail-closed if missing or lacking entity)."""
    proj = validate_project_name(project)
    if proj == GLOBAL_PROJECT_KEY:
        gdir = ensure_safe_vault_path(vault_root, vault_root / "global")
        return ProjectMeta(
            project=GLOBAL_PROJECT_KEY,
            entity=SHARED_ENTITY,
            compartment="private",
            repo_path="",
            meta_path=gdir,
        )
    meta_path = ensure_safe_vault_path(vault_root, vault_root / "projects" / proj / "_project.md")
    if not meta_path.is_file():
        raise ValueError(
            f"Project {proj!r} is not initialized in vault {vault_root} "
            f"(missing projects/{proj}/_project.md). Run `python3 -m homunculus memory init-project {proj} --entity <entity>`."
        )
    raw = decode_file_text(meta_path.read_bytes())
    fields, _body = parse_note_frontmatter(raw)
    ent_raw = fields.get("entity")
    if not isinstance(ent_raw, str) or not ENTITY_RE.match(ent_raw.strip()):
        raise ValueError(f"[ENTITY FIREWALL] Project {proj!r} _project.md is missing a valid 'entity:' field.")
    comp = validate_compartment(str(fields.get("compartment") or "private"))
    repo_p = str(fields.get("repo_path") or "").strip()
    return ProjectMeta(
        project=proj,
        entity=ent_raw.strip(),
        compartment=comp,
        repo_path=repo_p,
        meta_path=meta_path,
    )


def parse_memory_file(
    vault_root: Path,
    file_path: Path,
    *,
    project: str,
    expected_entity: str,
) -> tuple[MemoryNote | None, str | None]:
    """Parse one atomic memory file with fail-closed entity and schema checks."""
    if is_symlink_or_junction(file_path):
        return None, "symlink_blocked"
    try:
        safe_path = ensure_safe_vault_path(vault_root, file_path)
    except ValueError:
        return None, "path_escape_blocked"
    try:
        st = safe_path.stat()
        raw = decode_file_text(safe_path.read_bytes())
    except OSError as exc:
        return None, f"read_error:{exc}"

    fields, body = parse_note_frontmatter(raw)
    if not fields:
        return None, "missing_frontmatter"

    note_id = str(fields.get("id") or "").strip()
    if not NOTE_ID_RE.match(note_id):
        return None, "invalid_or_missing_id"

    entity = fields.get("entity")
    if not isinstance(entity, str) or not ENTITY_RE.match(entity.strip()):
        return None, "missing_entity_frontmatter"
    entity = entity.strip()
    if entity != expected_entity:
        return None, f"entity_mismatch:{entity}!={expected_entity}"

    note_type = str(fields.get("type") or "").strip().lower()
    if note_type not in VALID_NOTE_TYPES:
        return None, f"invalid_type:{note_type}"

    status = str(fields.get("status") or "").strip().lower()
    if status not in VALID_NOTE_STATUSES:
        return None, f"invalid_status:{status}"

    comp_raw = str(fields.get("compartment") or "private").strip().lower()
    if comp_raw not in VALID_COMPARTMENTS:
        return None, f"invalid_compartment:{comp_raw}"

    title = str(fields.get("title") or "").strip()
    if not title:
        # Derive readable title from first heading or filename stem if hand-edited in Obsidian.
        for line in body.splitlines():
            s = line.strip()
            if s.startswith("# "):
                title = s[2:].strip()
                break
        if not title:
            title = safe_path.stem

    supersedes = fields.get("supersedes")
    supersedes_str = str(supersedes).strip() if isinstance(supersedes, str) and supersedes.strip() else None
    superseded_by = fields.get("superseded_by")
    superseded_by_str = str(superseded_by).strip() if isinstance(superseded_by, str) and superseded_by.strip() else None

    files = _normalize_str_list(fields.get("files"))
    tags = _normalize_str_list(fields.get("tags"))
    created = str(fields.get("created") or "").strip()
    updated = str(fields.get("updated") or created).strip()
    clean_body = body.strip()
    rel_path = safe_path.relative_to(vault_root.resolve()).as_posix()
    body_sha = hashlib.sha256(clean_body.encode("utf-8")).hexdigest()

    return (
        MemoryNote(
            id=note_id,
            title=title,
            type=note_type,
            status=status,
            entity=entity,
            compartment=comp_raw,
            project=project,
            files=files,
            tags=tags,
            supersedes=supersedes_str,
            superseded_by=superseded_by_str,
            created=created,
            updated=updated,
            body=clean_body,
            rel_path=rel_path,
            abs_path=safe_path,
            body_sha256=body_sha,
            mtime_ns=st.st_mtime_ns,
            size_bytes=st.st_size,
        ),
        None,
    )


def scan_vault_notes(vault_root: Path) -> tuple[list[MemoryNote], list[dict[str, str]]]:
    """Scan global/ and initialized projects/*/memories/ with fail-closed entity enforcement."""
    root = _assert_non_symlink_root(vault_root)
    notes: list[MemoryNote] = []
    issues: list[dict[str, str]] = []
    seen_ids: set[str] = set()

    def _collect(md_path: Path, project: str, expected_entity: str) -> None:
        note, err = parse_memory_file(root, md_path, project=project, expected_entity=expected_entity)
        rel = md_path.relative_to(root).as_posix() if is_within(md_path, root) else str(md_path)
        if err is not None or note is None:
            issues.append({"path": rel, "issue": err or "parse_failed"})
            return
        if note.id in seen_ids:
            issues.append({"path": rel, "issue": f"duplicate_id:{note.id}"})
            return
        seen_ids.add(note.id)
        notes.append(note)

    global_dir = root / "global"
    if global_dir.exists():
        if is_symlink_or_junction(global_dir):
            issues.append({"path": "global", "issue": "symlink_blocked"})
        elif global_dir.is_dir():
            for entry in sorted(global_dir.iterdir()):
                if is_symlink_or_junction(entry):
                    issues.append({"path": f"global/{entry.name}", "issue": "symlink_blocked"})
                    continue
                if entry.is_dir():
                    if entry.name.startswith(".") or entry.name == "references":
                        continue
                    for sub_entry in sorted(entry.iterdir()):
                        if is_symlink_or_junction(sub_entry):
                            issues.append({"path": f"global/{entry.name}/{sub_entry.name}", "issue": "symlink_blocked"})
                            continue
                        if sub_entry.is_file() and sub_entry.suffix.lower() == ".md":
                            _collect(sub_entry, GLOBAL_PROJECT_KEY, SHARED_ENTITY)
                    continue
                if entry.suffix.lower() != ".md":
                    continue
                _collect(entry, GLOBAL_PROJECT_KEY, SHARED_ENTITY)

    projects_dir = root / "projects"
    if projects_dir.exists():
        if is_symlink_or_junction(projects_dir):
            issues.append({"path": "projects", "issue": "symlink_blocked"})
        elif projects_dir.is_dir():
            for proj_dir in sorted(projects_dir.iterdir()):
                if is_symlink_or_junction(proj_dir):
                    issues.append({"path": f"projects/{proj_dir.name}", "issue": "symlink_blocked"})
                    continue
                if not proj_dir.is_dir():
                    continue
                if not PROJECT_RE.match(proj_dir.name):
                    issues.append({"path": f"projects/{proj_dir.name}", "issue": "invalid_project_dir_name"})
                    continue
                try:
                    meta = load_project_meta(root, proj_dir.name)
                except ValueError as exc:
                    issues.append({"path": f"projects/{proj_dir.name}/_project.md", "issue": str(exc)})
                    continue
                mem_dir = proj_dir / "memories"
                if not mem_dir.exists():
                    continue
                if is_symlink_or_junction(mem_dir):
                    issues.append({"path": f"projects/{proj_dir.name}/memories", "issue": "symlink_blocked"})
                    continue
                if mem_dir.is_dir():
                    for entry in sorted(mem_dir.iterdir()):
                        if entry.suffix.lower() != ".md":
                            continue
                        _collect(entry, meta.project, meta.entity)

    return notes, issues


def parse_reference_file(
    vault_root: Path,
    file_path: Path,
    *,
    project: str,
    expected_entity: str,
) -> tuple[ReferenceSheet | None, str | None]:
    """Parse one distilled Markdown reference sheet with fail-closed entity and schema checks."""
    if is_symlink_or_junction(file_path):
        return None, "symlink_blocked"
    try:
        safe_path = ensure_safe_vault_path(vault_root, file_path)
    except ValueError:
        return None, "path_escape_blocked"
    try:
        st = safe_path.stat()
        raw = decode_file_text(safe_path.read_bytes())
    except OSError as exc:
        return None, f"read_error:{exc}"

    fields, body = parse_note_frontmatter(raw)
    if not fields:
        return None, "missing_frontmatter"

    ref_id = str(fields.get("id") or "").strip()
    if not REF_ID_RE.match(ref_id):
        return None, "invalid_or_missing_ref_id"

    entity = fields.get("entity")
    if not isinstance(entity, str) or not ENTITY_RE.match(entity.strip()):
        return None, "missing_entity_frontmatter"
    entity = entity.strip()
    if entity != expected_entity:
        return None, f"entity_mismatch:{entity}!={expected_entity}"

    ref_type = str(fields.get("type") or "").strip().lower()
    if ref_type != "reference":
        return None, f"invalid_ref_type:{ref_type}"

    status = str(fields.get("status") or "").strip().lower()
    if status not in VALID_NOTE_STATUSES:
        return None, f"invalid_status:{status}"

    comp_raw = str(fields.get("compartment") or "private").strip().lower()
    if comp_raw not in VALID_COMPARTMENTS:
        return None, f"invalid_compartment:{comp_raw}"

    title = str(fields.get("title") or "").strip()
    if not title:
        for line in body.splitlines():
            s = line.strip()
            if s.startswith("# "):
                title = s[2:].strip()
                break
        if not title:
            title = safe_path.stem

    source_file = str(fields.get("source_file") or "").strip()
    source_sha256 = str(fields.get("source_sha256") or "").strip().lower()
    if source_sha256 and not SHA256_HEX_RE.match(source_sha256):
        return None, "invalid_source_sha256"
    sp_raw = fields.get("source_pages")
    source_pages = str(sp_raw).strip() if isinstance(sp_raw, str) and sp_raw.strip() else None
    vrf_raw = fields.get("vrf_receipt")
    vrf_receipt = str(vrf_raw).strip() if isinstance(vrf_raw, str) and vrf_raw.strip() else None
    if vrf_receipt is not None and not VRF_RECEIPT_RE.match(vrf_receipt):
        return None, "invalid_vrf_receipt"

    files = normalize_str_list(fields.get("files"))
    tags = normalize_str_list(fields.get("tags"))
    created = str(fields.get("created") or "").strip()
    updated = str(fields.get("updated") or created).strip()
    clean_body = body.strip()
    rel_path = safe_path.relative_to(vault_root.resolve()).as_posix()
    body_sha = hashlib.sha256(clean_body.encode("utf-8")).hexdigest()

    return (
        ReferenceSheet(
            id=ref_id,
            title=title,
            type="reference",
            status=status,
            entity=entity,
            compartment=comp_raw,
            project=project,
            source_file=source_file,
            source_sha256=source_sha256,
            source_pages=source_pages,
            files=files,
            tags=tags,
            vrf_receipt=vrf_receipt,
            created=created,
            updated=updated,
            body=clean_body,
            rel_path=rel_path,
            abs_path=safe_path,
            body_sha256=body_sha,
            mtime_ns=st.st_mtime_ns,
            size_bytes=st.st_size,
        ),
        None,
    )


def scan_reference_sheets(vault_root: Path) -> tuple[list[ReferenceSheet], list[dict[str, str]]]:
    """Scan global/references/*.md and projects/*/references/*.md with fail-closed entity/symlink checks."""
    root = _assert_non_symlink_root(vault_root)
    sheets: list[ReferenceSheet] = []
    issues: list[dict[str, str]] = []
    seen_ids: set[str] = set()

    def _collect(md_path: Path, project: str, expected_entity: str) -> None:
        sheet, err = parse_reference_file(root, md_path, project=project, expected_entity=expected_entity)
        rel = md_path.relative_to(root).as_posix() if is_within(md_path, root) else str(md_path)
        if err is not None or sheet is None:
            issues.append({"path": rel, "issue": err or "parse_failed"})
            return
        if sheet.id in seen_ids:
            issues.append({"path": rel, "issue": f"duplicate_ref_id:{sheet.id}"})
            return
        seen_ids.add(sheet.id)
        sheets.append(sheet)

    global_refs = root / "global" / "references"
    if (root / "global").is_dir() and not is_symlink_or_junction(root / "global") and global_refs.exists():
        if is_symlink_or_junction(global_refs):
            issues.append({"path": "global/references", "issue": "symlink_blocked"})
        elif global_refs.is_dir():
            for entry in sorted(global_refs.iterdir()):
                if is_symlink_or_junction(entry):
                    issues.append({"path": f"global/references/{entry.name}", "issue": "symlink_blocked"})
                    continue
                if entry.is_file() and entry.suffix.lower() == ".md":
                    _collect(entry, GLOBAL_PROJECT_KEY, SHARED_ENTITY)

    projects_dir = root / "projects"
    if projects_dir.is_dir() and not is_symlink_or_junction(projects_dir):
        for proj_dir in sorted(projects_dir.iterdir()):
            if is_symlink_or_junction(proj_dir) or not proj_dir.is_dir() or not PROJECT_RE.match(proj_dir.name):
                continue
            try:
                meta = load_project_meta(root, proj_dir.name)
            except ValueError:
                continue
            ref_dir = proj_dir / "references"
            if not ref_dir.exists():
                continue
            if is_symlink_or_junction(ref_dir):
                issues.append({"path": f"projects/{proj_dir.name}/references", "issue": "symlink_blocked"})
                continue
            if ref_dir.is_dir():
                for entry in sorted(ref_dir.iterdir()):
                    if is_symlink_or_junction(entry):
                        issues.append(
                            {"path": f"projects/{proj_dir.name}/references/{entry.name}", "issue": "symlink_blocked"}
                        )
                        continue
                    if entry.is_file() and entry.suffix.lower() == ".md":
                        _collect(entry, meta.project, meta.entity)

    return sheets, issues


def plan_reference_rel_path(vault_root: Path, project: str, title: str) -> str:
    """Compute the planned vault-relative path for a distilled reference sheet."""
    meta = load_project_meta(vault_root, project)
    slug = slugify(title)
    if meta.project == GLOBAL_PROJECT_KEY:
        return f"global/references/{slug}.md"
    return f"projects/{meta.project}/references/{slug}.md"


def write_reference_sheet(
    vault_root: Path,
    *,
    project: str,
    title: str,
    body: str,
    source_file: str,
    source_sha256: str = "",
    source_pages: str | None = None,
    status: str = "active",
    files: list[str] | tuple[str, ...] | None = None,
    tags: list[str] | tuple[str, ...] | None = None,
    vrf_receipt: str | None = None,
    ref_id: str | None = None,
    overwrite_rel_path: str | None = None,
) -> ReferenceSheet:
    """Validate and atomically write a distilled Obsidian-native Markdown reference sheet."""
    meta = load_project_meta(vault_root, project)
    v_status = validate_note_status(status)
    clean_title = str(title or "").strip()
    if not clean_title:
        raise ValueError("Reference title cannot be empty.")
    clean_body = str(body or "").replace("\r\n", "\n").strip()
    if not clean_body:
        raise ValueError("Reference body cannot be empty.")
    raw_source_file = str(source_file or "").strip()
    if not raw_source_file:
        raise ValueError("Reference source_file cannot be empty.")

    clean_sha = str(source_sha256 or "").strip().lower()
    if clean_sha and not SHA256_HEX_RE.match(clean_sha):
        raise ValueError(f"Invalid source_sha256 {source_sha256!r}: expected 64 lowercase hex characters.")
    clean_pages = str(source_pages).strip() if source_pages is not None and str(source_pages).strip() else None
    clean_vrf = str(vrf_receipt).strip() if vrf_receipt is not None and str(vrf_receipt).strip() else None
    if clean_vrf is not None and not VRF_RECEIPT_RE.match(clean_vrf):
        raise ValueError(f"Invalid vrf_receipt {clean_vrf!r}: expected VRF-<hex>")
    norm_files = normalize_str_list(files)
    norm_tags = normalize_str_list(tags)

    # Hard secret firewall across ALL fields before compartment sanitization or disk writes.
    assert_no_secrets(clean_title, label="reference.title")
    assert_no_secrets(clean_body, label="reference.body", files=norm_files)
    assert_no_secrets(raw_source_file, label="reference.source_file", files=[raw_source_file])
    if clean_pages:
        assert_no_secrets(clean_pages, label="reference.source_pages")
    if norm_tags:
        assert_no_secrets("\n".join(norm_tags), label="reference.tags")
    if clean_vrf:
        assert_no_secrets(clean_vrf, label="reference.vrf_receipt")

    safe_source_file = sanitize_source_file_for_compartment(raw_source_file, meta.compartment)
    if meta.compartment == "cleanroom":
        ws_hits = find_workstation_paths(clean_title, safe_source_file, clean_body, *norm_files, *norm_tags)
        if ws_hits:
            raise ValueError(f"[SAFETY BLOCK] Workstation path blocked in cleanroom reference: {ws_hits[0]}")
    if meta.project == GLOBAL_PROJECT_KEY:
        target_dir = ensure_safe_vault_path(vault_root, vault_root / "global" / "references")
    else:
        target_dir = ensure_safe_vault_path(vault_root, vault_root / "projects" / meta.project / "references")
    target_dir.mkdir(parents=True, exist_ok=True)

    now = utc_now_iso()
    created = now
    rid = ref_id

    safe_target: Path | None = None
    if overwrite_rel_path:
        cand = ensure_safe_vault_path(vault_root, vault_root / overwrite_rel_path)
        if cand.parent != target_dir:
            raise ValueError(f"[SAFETY BLOCK] overwrite_rel_path outside references dir: {overwrite_rel_path}")
        if cand.is_file():
            existing, _err = parse_reference_file(
                vault_root, cand, project=meta.project, expected_entity=meta.entity
            )
            if existing is not None:
                if rid is None:
                    rid = existing.id
                if existing.created:
                    created = existing.created
        safe_target = cand

    rid = rid or generate_ref_id()
    if not REF_ID_RE.match(rid):
        raise ValueError(f"Invalid reference id {rid!r}: expected REF-<8hex>")

    if safe_target is None:
        slug = slugify(clean_title)
        candidate = target_dir / f"{slug}.md"
        if candidate.exists() or is_symlink_or_junction(candidate):
            candidate = target_dir / f"{slug}_{rid[-4:]}.md"
        safe_target = ensure_safe_vault_path(vault_root, candidate)

    content = render_reference_markdown(
        ref_id=rid,
        title=clean_title,
        status=v_status,
        entity=meta.entity,
        compartment=meta.compartment,
        source_file=safe_source_file,
        source_sha256=clean_sha,
        source_pages=clean_pages,
        files=norm_files,
        tags=norm_tags,
        vrf_receipt=clean_vrf,
        created=created,
        updated=now,
        body=clean_body,
    )
    atomic_write_text(safe_target, content)
    parsed, err = parse_reference_file(vault_root, safe_target, project=meta.project, expected_entity=meta.entity)
    if err is not None or parsed is None:
        raise RuntimeError(f"Written reference sheet failed read-back verification ({err})")
    return parsed


def find_unlisted_markdown(vault_root: Path) -> list[str]:
    """Identify .md files sitting outside authorized global/ or projects/<p>/(memories|handoffs)/ locations."""
    root = _assert_non_symlink_root(vault_root)
    unlisted: list[str] = []
    for dirpath, dirnames, filenames in os.walk(str(root), followlinks=False):
        cur = Path(dirpath)
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in (".cache", ".git", ".obsidian")
            and not (cur == root and d in ("Templates", "Tasks"))
            and not is_symlink_or_junction(cur / d)
        )
        for fn in sorted(filenames):
            if not fn.lower().endswith(".md"):
                continue
            fp = cur / fn
            rel = fp.relative_to(root).as_posix()
            parts = rel.split("/")
            if len(parts) in (2, 3) and parts[0] == "global":
                continue
            if len(parts) == 3 and parts[0] == "projects" and parts[2] in ("_project.md", "_hardware.md"):
                continue
            if len(parts) == 4 and parts[0] == "projects" and parts[2] in ("memories", "handoffs", "references"):
                continue
            unlisted.append(rel)
    return unlisted


def write_memory_note(
    vault_root: Path,
    *,
    project: str,
    title: str,
    body: str,
    note_type: str,
    status: str = "active",
    files: list[str] | tuple[str, ...] | None = None,
    tags: list[str] | tuple[str, ...] | None = None,
    supersedes: str | None = None,
    note_id: str | None = None,
) -> MemoryNote:
    """Validate and atomically write a new Obsidian-native Markdown memory note."""
    meta = load_project_meta(vault_root, project)
    v_type = validate_note_type(note_type)
    v_status = validate_note_status(status)
    clean_title = str(title or "").strip()
    if not clean_title:
        raise ValueError("Memory title cannot be empty.")
    clean_body = str(body or "").replace("\r\n", "\n").strip()
    if not clean_body:
        raise ValueError("Memory body cannot be empty.")

    norm_files = _normalize_str_list(files)
    norm_tags = _normalize_str_list(tags)

    # Secret firewall across title, body, tags, and files before touching disk.
    assert_no_secrets(clean_title, label="memory.title")
    assert_no_secrets(clean_body, label="memory.body", files=norm_files)
    if norm_tags:
        assert_no_secrets("\n".join(norm_tags), label="memory.tags")

    if supersedes is not None:
        supersedes = str(supersedes).strip() or None
        if supersedes is not None and not NOTE_ID_RE.match(supersedes):
            raise ValueError(f"Invalid supersedes id {supersedes!r}: expected MEM-<8hex>")

    nid = note_id or generate_note_id()
    if not NOTE_ID_RE.match(nid):
        raise ValueError(f"Invalid note id {nid!r}")

    now = utc_now_iso()
    date_prefix = now[:10]
    slug = slugify(clean_title)
    if meta.project == GLOBAL_PROJECT_KEY:
        target_dir = ensure_safe_vault_path(vault_root, vault_root / "global")
        base_name = slug
    else:
        target_dir = ensure_safe_vault_path(vault_root, vault_root / "projects" / meta.project / "memories")
        base_name = f"{date_prefix}_{slug}"
    target_dir.mkdir(parents=True, exist_ok=True)

    candidate = target_dir / f"{base_name}.md"
    if candidate.exists() or is_symlink_or_junction(candidate):
        candidate = target_dir / f"{base_name}_{nid[-4:]}.md"
    safe_target = ensure_safe_vault_path(vault_root, candidate)

    content = render_memory_markdown(
        note_id=nid,
        title=clean_title,
        note_type=v_type,
        status=v_status,
        entity=meta.entity,
        compartment=meta.compartment,
        files=norm_files,
        tags=norm_tags,
        supersedes=supersedes,
        superseded_by=None,
        created=now,
        updated=now,
        body=clean_body,
    )
    atomic_write_text(safe_target, content)
    parsed, err = parse_memory_file(vault_root, safe_target, project=meta.project, expected_entity=meta.entity)
    if err is not None or parsed is None:
        raise RuntimeError(f"Written memory failed read-back verification ({err})")
    return parsed


def rewrite_memory_note(
    vault_root: Path,
    note: MemoryNote,
    *,
    status: str | None = None,
    body: str | None = None,
    files: list[str] | tuple[str, ...] | None = None,
    tags: list[str] | tuple[str, ...] | None = None,
    superseded_by: str | None = None,
) -> MemoryNote:
    """Atomically rewrite an existing memory note preserving entity/id and keeping status strictly in YAML."""
    safe_target = ensure_safe_vault_path(vault_root, note.abs_path)
    new_status = validate_note_status(status) if status is not None else note.status
    new_body = str(body).replace("\r\n", "\n").strip() if body is not None else note.body
    if not new_body:
        raise ValueError("Memory body cannot be empty.")
    new_files = _normalize_str_list(files) if files is not None else note.files
    new_tags = _normalize_str_list(tags) if tags is not None else note.tags
    new_superseded_by = note.superseded_by if superseded_by is None else (superseded_by.strip() or None)
    if new_superseded_by is not None and not NOTE_ID_RE.match(new_superseded_by):
        raise ValueError(f"Invalid superseded_by id {new_superseded_by!r}")

    assert_no_secrets(new_body, label="memory.update.body", files=new_files)
    if new_tags:
        assert_no_secrets("\n".join(new_tags), label="memory.update.tags")

    content = render_memory_markdown(
        note_id=note.id,
        title=note.title,
        note_type=note.type,
        status=new_status,
        entity=note.entity,
        compartment=note.compartment,
        files=new_files,
        tags=new_tags,
        supersedes=note.supersedes,
        superseded_by=new_superseded_by,
        created=note.created or utc_now_iso(),
        updated=utc_now_iso(),
        body=new_body,
    )
    atomic_write_text(safe_target, content)
    parsed, err = parse_memory_file(vault_root, safe_target, project=note.project, expected_entity=note.entity)
    if err is not None or parsed is None:
        raise RuntimeError(f"Updated memory failed read-back verification ({err})")
    return parsed


def advance_fence_state(line: str, open_fence: tuple[str, int] | None) -> tuple[str, int] | None:
    """Update CommonMark code-fence state for one line."""
    m = CODE_FENCE_RE.match(line)
    if not m:
        return open_fence
    fence_str, trailing = m.group(1), m.group(2)
    ch, count = fence_str[0], len(fence_str)
    if open_fence is None:
        return None if (ch == "`" and "`" in trailing) else (ch, count)
    return None if (ch == open_fence[0] and count >= open_fence[1] and trailing.strip() == "") else open_fence


def _track_fence_state(lines: list[str]) -> tuple[str, int] | None:
    """Return active open fence (char, count) after scanning lines, or None if balanced."""
    open_fence: tuple[str, int] | None = None
    for line in lines:
        open_fence = advance_fence_state(line, open_fence)
    return open_fence


def evaluate_size_advisory(body: str, *, kind: str) -> str | None:
    """Return a non-blocking soft-target advisory when a note or handoff exceeds recommended length."""
    n_chars = len(str(body or ""))
    targets = {
        "pinned": (RECOMMENDED_PINNED_NOTE_CHARS, "Pinned note"),
        "active": (RECOMMENDED_ACTIVE_NOTE_CHARS, "Memory note"),
        "handoff": (RECOMMENDED_HANDOFF_CHARS, "Handoff"),
    }
    entry = targets.get(kind)
    if entry is None:
        return None
    target, label = entry
    if n_chars <= target:
        return None
    return (
        f"{label} is {n_chars:,} chars (recommended <= {target:,} chars); "
        "full content is preserved on read—consider keeping entries concise or linking a dedicated doc."
    )


def truncate_fence_safe(text: str, max_chars: int) -> tuple[str, bool]:
    """Truncate Markdown text within max_chars without ever leaving an unclosed code fence."""
    raw = str(text or "").replace("\r\n", "\n")
    if max_chars <= 0:
        return "", bool(raw)
    if len(raw) <= max_chars:
        return raw, False

    marker = "\n…[truncated]"
    if max_chars <= len(marker) + 12:
        # Extreme tiny budget: strip fences and hard-slice safely.
        plain = raw.replace("```", "").replace("~~~", "")
        return plain[: max(0, max_chars - 1)] + "…", True

    # Reserve enough headroom for a worst-case closing fence + truncation marker.
    lines = raw.splitlines()
    kept: list[str] = []
    used = 0
    for line in lines:
        add_len = len(line) + (1 if kept else 0)
        # Check what closing fence would be needed if we included this line.
        probe_lines = kept + [line]
        open_after = _track_fence_state(probe_lines)
        close_overhead = (len(open_after[0] * open_after[1]) + 1) if open_after else 0
        if used + add_len + close_overhead + len(marker) > max_chars:
            # If nothing kept yet (single giant line), slice line cleanly unless it opens a fence.
            if not kept:
                avail = max_chars - len(marker) - 8
                if avail > 0 and not CODE_FENCE_RE.match(line):
                    kept.append(line[:avail].rstrip())
            break
        kept.append(line)
        used += add_len

    # If the very last kept line is a fence opener with no content inside, drop that dangling opener.
    while kept:
        open_now = _track_fence_state(kept)
        if open_now is not None and CODE_FENCE_RE.match(kept[-1]):
            kept.pop()
            continue
        break

    open_final = _track_fence_state(kept)
    out = "\n".join(kept).rstrip()
    if open_final is not None:
        closing = open_final[0] * open_final[1]
        out = f"{out}\n{closing}" if out else closing
    result = f"{out}{marker}" if out else marker.lstrip("\n")
    return result, True
