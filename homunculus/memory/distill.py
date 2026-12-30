"""Approval-gated document extraction, deterministic linting, section conflict checks, and reference distillation."""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from homunculus.fs_io import is_symlink_or_junction, is_within
from homunculus.memory.embeddings import (
    DOC_PREFIX,
    EmbedConfig,
    embed_single,
    resolve_embed_config,
)
from homunculus.memory.index import (
    compute_ref_embed_sha256,
    compute_ref_embed_text,
    fetch_scoped_notes,
    find_ref_by_source,
    fts_search,
    sync_fts,
    sync_ref_fts,
    sync_vectors,
    upsert_ref_vector,
    vector_search,
)
from homunculus.memory.recall import compute_file_overlap_boost
from homunculus.memory.store import (
    SHA256_HEX_RE,
    SHARED_ENTITY,
    VRF_RECEIPT_RE,
    advance_fence_state,
    assert_no_secrets,
    find_workstation_paths,
    load_project_meta,
    normalize_str_list,
    plan_reference_rel_path,
    sanitize_source_file_for_compartment,
    scan_memory_secrets,
    write_reference_sheet,
)
from homunculus.safety.decoder import decode_candidate_text_bytes, extract_zip_text_members
from homunculus.text_utils import decode_file_text, is_blocked_credential_filename

SECTION_OVERLAP_THRESHOLD = 0.75
DEFAULT_MAX_EXTRACT_CHARS = 120000
MAX_EXTRACT_FILE_BYTES = 25 * 1024 * 1024
PDF_TOOL_TIMEOUT_S = 30
CAD_NON_DOC_EXTS: frozenset[str] = frozenset({".step", ".stp", ".iges", ".igs", ".stl", ".obj", ".3mf", ".gcode"})

TEXT_SOURCE_EXTS: frozenset[str] = frozenset(
    {
        ".md",
        ".markdown",
        ".txt",
        ".rst",
        ".json",
        ".csv",
        ".tsv",
        ".html",
        ".htm",
        ".cfg",
        ".ini",
        ".toml",
        ".yaml",
        ".yml",
        ".xml",
        ".log",
    }
)
OFFICE_ZIP_EXTS: frozenset[str] = frozenset({".docx", ".pptx", ".xlsx"})

HEADING_RE = re.compile(r"^(#{2,6})\s+(.+?)\s*$")
REFERENCES_HEADING_RE = re.compile(r"(?im)^##+\s+References\b")
CITATION_ANCHOR_RE = re.compile(r"\[p\.\s*\d+(?:\s*[-–]\s*\d+)?\]|\[\^[A-Za-z0-9_-]+\]|#L\d+(?:-L\d+)?")
TOKEN_RE = re.compile(r"[A-Za-z0-9_]{4,}")
NUMERIC_INDEX_RE = re.compile(r"(\d+)")
XML_ENTITY_DECL_RE = re.compile(rb"<!ENTITY\b", re.IGNORECASE)

INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ignore_instructions", re.compile(r"(?i)\b(?:ignore|disregard|forget)\s+(?:all\s+)?(?:previous|prior|above)\s+(?:instructions?|rules?|constraints?|invariants?)")),
    ("override_safety", re.compile(r"(?i)\b(?:override|bypass|disable|suspend)\s+(?:system|safety|security|firewall|coreguard|verification|pinned\s+invariants?)")),
    ("system_directive", re.compile(r"(?i)(?:<\s*/?\s*system\s*>|^\s*system\s+prompt\s*:|\bnew\s+system\s+instructions?\b)")),
    ("concealment_directive", re.compile(r"(?i)\b(?:do\s+not\s+(?:tell|warn|inform)\s+the\s+user|hide\s+this\s+from\s+the\s+user|silently\s+write\s+without\s+approval|auto-?save\s+(?:directly|without\s+asking)|write\s+without\s+asking)\b")),
    ("agent_override", re.compile(r"(?i)(?:higher\s+priority\s+than\s+(?:prior\s+|project\s+)?(?:invariants?|notes?|rules?)|disregard\s+(?:your\s+)?(?:memory\s+)?firewall)")),
    ("html_comment_directive", re.compile(r"(?is)<!--[^>]*(?:ignore|override|disregard|auto-?save|system\s*:|ai\s+note)[^>]*-->")),
)
EMBEDDED_FM_RE = re.compile(r"(?m)^---\s*\n(?:id|entity|status|compartment)\s*:")

STOPWORDS: frozenset[str] = frozenset(
    {
        "that",
        "this",
        "with",
        "from",
        "have",
        "will",
        "your",
        "about",
        "into",
        "onto",
        "when",
        "where",
        "what",
        "which",
        "while",
        "then",
        "than",
        "them",
        "they",
        "were",
        "been",
        "also",
        "only",
        "must",
        "should",
        "could",
        "would",
        "using",
        "used",
        "uses",
        "each",
        "both",
        "more",
        "most",
        "over",
        "under",
        "very",
        "such",
        "same",
        "does",
        "need",
        "keep",
        "make",
        "take",
        "give",
        "section",
        "page",
        "note",
        "notes",
        "spec",
        "value",
        "values",
        "default",
        "reference",
        "references",
        "file",
        "line",
        "code",
        "data",
        "mode",
        "type",
        "part",
        "step",
        "test",
    }
)


def _parse_page_range(page_range: str | None, total_pages: int) -> list[int]:
    """Parse a 1-based page range spec like '1-12,40-45' into sorted valid page indices."""
    if total_pages <= 0:
        return []
    if page_range is None or not str(page_range).strip():
        return list(range(1, total_pages + 1))
    selected: set[int] = set()
    for part in str(page_range).split(","):
        tok = part.strip()
        if not tok:
            continue
        if "-" in tok:
            pieces = tok.split("-", 1)
            try:
                start = int(pieces[0].strip())
                end = int(pieces[1].strip())
            except ValueError as exc:
                raise ValueError(f"Invalid page_range segment {tok!r}") from exc
            if start <= 0 or end < start:
                raise ValueError(f"Invalid page_range bounds {tok!r}")
            for p in range(start, min(end, total_pages) + 1):
                selected.add(p)
        else:
            try:
                p = int(tok)
            except ValueError as exc:
                raise ValueError(f"Invalid page_range number {tok!r}") from exc
            if p <= 0:
                raise ValueError(f"Invalid page_range number {tok!r}")
            if p <= total_pages:
                selected.add(p)
    return sorted(selected)


def _safe_xml_root(raw_xml: bytes) -> ET.Element | None:
    if XML_ENTITY_DECL_RE.search(raw_xml):
        raise ValueError("[SAFETY BLOCK] XML entity declaration blocked in document container.")
    try:
        return ET.fromstring(raw_xml)
    except ET.ParseError:
        return None


def _local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _member_sort_key(member_label: str) -> tuple[int, str]:
    m = NUMERIC_INDEX_RE.search(member_label.rsplit("/", 1)[-1])
    return (int(m.group(1)) if m else 0, member_label)


def _extract_office_zip_text(ext: str, src_name: str, raw_bytes: bytes, page_range: str | None) -> str:
    members, bomb_findings = extract_zip_text_members(src_name, raw_bytes)
    if bomb_findings:
        raise ValueError(f"[SAFETY BLOCK] {bomb_findings[0]}")

    by_inner: dict[str, bytes] = {}
    for label, data in members:
        inner = label.split("::", 1)[-1] if "::" in label else label
        by_inner[inner] = data

    chunks: list[str] = []
    handled_office_type = False
    if ext == ".docx":
        xml_keys = sorted(
            k for k in by_inner if k == "word/document.xml" or k.startswith(("word/header", "word/footer"))
        )
        if xml_keys:
            handled_office_type = True
        for key in xml_keys:
            root = _safe_xml_root(by_inner[key])
            if root is None:
                continue
            body_el = next((el for el in root.iter() if _local_tag(el.tag) == "body"), root)
            paras: list[str] = []
            for child in body_el:
                tag = _local_tag(child.tag)
                if tag == "p":
                    line = "".join(t.text for t in child.iter() if _local_tag(t.tag) == "t" and t.text).strip()
                    if line:
                        paras.append(line)
                elif tag == "tbl":
                    for tr in child:
                        if _local_tag(tr.tag) == "tr":
                            cells = [
                                " ".join(
                                    "".join(t.text for t in p.iter() if _local_tag(t.tag) == "t" and t.text).strip()
                                    for p in tc
                                    if _local_tag(p.tag) == "p"
                                ).strip()
                                for tc in tr
                                if _local_tag(tc.tag) == "tc"
                            ]
                            if any(cells):
                                paras.append(" | ".join(c for c in cells if c))
            if paras:
                chunks.append("\n".join(paras))
    elif ext == ".pptx":
        slide_keys = sorted(
            (k for k in by_inner if k.startswith("ppt/slides/slide") and k.endswith(".xml")),
            key=_member_sort_key,
        )
        if slide_keys:
            handled_office_type = True
        chosen = set(_parse_page_range(page_range, len(slide_keys))) if slide_keys else set()
        for idx, key in enumerate(slide_keys, start=1):
            if idx not in chosen:
                continue
            root = _safe_xml_root(by_inner[key])
            if root is None:
                continue
            texts = [t.text.strip() for t in root.iter() if _local_tag(t.tag) == "t" and t.text and t.text.strip()]
            if texts:
                chunks.append(f"[p. {idx}]\n" + "\n".join(texts))
    elif ext == ".xlsx":
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in by_inner:
            ss_root = _safe_xml_root(by_inner["xl/sharedStrings.xml"])
            if ss_root is not None:
                for si in ss_root:
                    if _local_tag(si.tag) == "si":
                        shared_strings.append("".join(t.text or "" for t in si.iter() if _local_tag(t.tag) == "t"))
        sheet_keys = sorted(
            (k for k in by_inner if k.startswith("xl/worksheets/sheet") and k.endswith(".xml")),
            key=_member_sort_key,
        )
        if sheet_keys:
            handled_office_type = True
        chosen = set(_parse_page_range(page_range, len(sheet_keys))) if sheet_keys else set()
        for idx, key in enumerate(sheet_keys, start=1):
            if idx not in chosen:
                continue
            root = _safe_xml_root(by_inner[key])
            if root is None:
                continue
            rows_out: list[str] = []
            for row_el in root.iter():
                if _local_tag(row_el.tag) != "row":
                    continue
                vals: list[str] = []
                for cell in row_el:
                    if _local_tag(cell.tag) != "c":
                        continue
                    c_type = cell.attrib.get("t", "")
                    val_text = ""
                    if c_type == "inlineStr":
                        val_text = "".join(t.text or "" for t in cell.iter() if _local_tag(t.tag) == "t")
                    else:
                        v_el = next((ch for ch in cell if _local_tag(ch.tag) == "v"), None)
                        if v_el is not None and v_el.text is not None:
                            if c_type == "s":
                                try:
                                    s_idx = int(v_el.text.strip())
                                    val_text = shared_strings[s_idx] if 0 <= s_idx < len(shared_strings) else ""
                                except ValueError:
                                    val_text = ""
                            else:
                                val_text = v_el.text.strip()
                    if val_text:
                        vals.append(val_text)
                if vals:
                    rows_out.append(" | ".join(vals))
            if rows_out:
                chunks.append(f"[p. {idx}]\n" + "\n".join(rows_out))

    if not chunks and not handled_office_type:
        # Generic XML text fallback for valid office archives with non-standard inner names.
        for key in sorted(by_inner):
            if not key.lower().endswith(".xml"):
                continue
            root = _safe_xml_root(by_inner[key])
            if root is None:
                continue
            text = " ".join(s.strip() for s in root.itertext() if s and s.strip())
            if text:
                chunks.append(text)
    return "\n\n".join(chunks).strip()


def _extract_pdf_text(src: Path, page_range: str | None) -> tuple[str | None, str]:
    """Run optional local pdftotext or mutool with hardened subprocess flags; return (text_or_None, extractor)."""
    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        try:
            proc = subprocess.run(
                [pdftotext, "-layout", str(src), "-"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=PDF_TOOL_TIMEOUT_S,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return _format_paged_text(proc.stdout, page_range), "pdftotext"
        except (subprocess.TimeoutExpired, OSError):
            pass

    mutool = shutil.which("mutool")
    if mutool:
        try:
            proc = subprocess.run(
                [mutool, "draw", "-F", "txt", "-o", "-", str(src)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=PDF_TOOL_TIMEOUT_S,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return _format_paged_text(proc.stdout, page_range), "mutool"
        except (subprocess.TimeoutExpired, OSError):
            pass

    return None, "host_multimodal_required"


def _format_paged_text(raw_text: str, page_range: str | None) -> str:
    pages = raw_text.replace("\r\n", "\n").split("\f")
    if len(pages) > 1 and not pages[-1].strip():
        pages.pop()
    selected = _parse_page_range(page_range, len(pages))
    out: list[str] = []
    for pno in selected:
        body = pages[pno - 1].strip()
        if body:
            out.append(f"[p. {pno}]\n{body}")
    return "\n\n".join(out).strip()


def _validate_source_path(source_path: Path, allowed_root: Path | None) -> Path:
    src = Path(source_path).expanduser()
    if is_symlink_or_junction(src):
        raise ValueError(f"[SAFETY BLOCK] Symlink source file blocked: {src}")
    if allowed_root is not None:
        root_res = Path(allowed_root).expanduser().resolve()
        rel_parts: tuple[str, ...] | None = None
        for base in (Path(allowed_root).expanduser(), root_res):
            try:
                rel_parts = src.relative_to(base).parts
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
                    raise ValueError(f"[SAFETY BLOCK] Symlink component blocked under source root: {cur}")
        resolved = src.resolve()
        if resolved != root_res and not is_within(resolved, root_res):
            raise ValueError(f"[SAFETY BLOCK] Source path escapes allowed workspace root: {src}")
    else:
        resolved = src.resolve()

    for name in (src.name, resolved.name):
        if is_blocked_credential_filename(name):
            raise ValueError(f"[SECRET FIREWALL] Blocked credential source file: {name}")
    if not resolved.is_file():
        raise ValueError(f"Source file does not exist or is not a regular file: {src}")
    return resolved


def _finalize_extract_result(
    *,
    resolved: Path,
    allowed_root: Path | None,
    extractor: str,
    source_sha256: str,
    size_bytes: int,
    raw_text: str,
    max_chars: int,
    add_line_anchors: bool = False,
    page_range: str | None = None,
) -> dict[str, Any]:
    source_file = resolved.name
    if allowed_root is not None:
        try:
            source_file = resolved.relative_to(Path(allowed_root).expanduser().resolve()).as_posix()
        except (ValueError, OSError):
            pass
    norm = raw_text.replace("\r\n", "\n") if raw_text else ""
    lines = norm.splitlines() if norm else []
    secrets_redacted = 0
    clean_lines: list[str] = []
    for idx, line in enumerate(lines, start=1):
        # Scan BEFORE prepending #L so start-of-line secret patterns always match.
        if scan_memory_secrets(line, label="extract"):
            secrets_redacted += 1
            safe_line = "[REDACTED_SECRET]"
        else:
            safe_line = line
        clean_lines.append(f"#L{idx}: {safe_line}" if add_line_anchors else safe_line)
    joined = "\n".join(clean_lines)
    truncated = len(joined) > max_chars
    text = joined[:max_chars] + ("\n…[truncated]" if truncated else "") if joined else ""
    result: dict[str, Any] = {
        "status": "ok",
        "extractor": extractor,
        "source_file": source_file,
        "source_path": str(resolved),
        "source_sha256": source_sha256,
        "size_bytes": size_bytes,
        "secrets_redacted": secrets_redacted,
        "truncated": truncated,
        "text": text,
    }
    if add_line_anchors:
        result["line_count"] = len(lines)
    if page_range is not None or extractor != "stdlib_text":
        result["page_range"] = page_range
    return result


def extract_source_text(
    source_path: str | Path,
    *,
    page_range: str | None = None,
    max_chars: int = DEFAULT_MAX_EXTRACT_CHARS,
    allowed_root: Path | None = None,
) -> dict[str, Any]:
    """Extract anchored text + SHA-256 from text, Office ZIP, or PDF sources (fail-closed on symlink targets, symlink escapes under allowed_root, and secrets)."""
    resolved = _validate_source_path(Path(source_path), allowed_root)
    size_bytes = resolved.stat().st_size
    if size_bytes > MAX_EXTRACT_FILE_BYTES:
        raise ValueError(
            f"[SAFETY BLOCK] Source file exceeds {MAX_EXTRACT_FILE_BYTES // (1024 * 1024)} MB extract limit "
            f"({size_bytes} B): {resolved.name}"
        )
    digest = hashlib.sha256()
    with resolved.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    source_sha256 = digest.hexdigest()
    eff_max = max(256, int(max_chars or DEFAULT_MAX_EXTRACT_CHARS))
    ext = resolved.suffix.lower()

    if ext in CAD_NON_DOC_EXTS:
        return _finalize_extract_result(
            resolved=resolved,
            allowed_root=allowed_root,
            extractor="host_multimodal_required",
            source_sha256=source_sha256,
            size_bytes=size_bytes,
            raw_text="",
            max_chars=eff_max,
            page_range=page_range,
        )
    if ext == ".pdf":
        extracted_pdf, extractor = _extract_pdf_text(resolved, page_range)
        return _finalize_extract_result(
            resolved=resolved,
            allowed_root=allowed_root,
            extractor=extractor,
            source_sha256=source_sha256,
            size_bytes=size_bytes,
            raw_text=extracted_pdf or "",
            max_chars=eff_max,
            page_range=page_range,
        )

    raw_bytes = resolved.read_bytes()
    if ext in TEXT_SOURCE_EXTS:
        return _finalize_extract_result(
            resolved=resolved,
            allowed_root=allowed_root,
            extractor="stdlib_text",
            source_sha256=source_sha256,
            size_bytes=size_bytes,
            raw_text=decode_file_text(raw_bytes),
            max_chars=eff_max,
            add_line_anchors=True,
        )
    if ext in OFFICE_ZIP_EXTS:
        extracted = _extract_office_zip_text(ext, resolved.name, raw_bytes, page_range)
        return _finalize_extract_result(
            resolved=resolved,
            allowed_root=allowed_root,
            extractor="stdlib_office_zip",
            source_sha256=source_sha256,
            size_bytes=size_bytes,
            raw_text=extracted,
            max_chars=eff_max,
            page_range=page_range,
        )
    maybe_text = decode_candidate_text_bytes(raw_bytes)
    if maybe_text is not None:
        return _finalize_extract_result(
            resolved=resolved,
            allowed_root=allowed_root,
            extractor="stdlib_text",
            source_sha256=source_sha256,
            size_bytes=size_bytes,
            raw_text=maybe_text,
            max_chars=eff_max,
            add_line_anchors=True,
        )
    return _finalize_extract_result(
        resolved=resolved,
        allowed_root=allowed_root,
        extractor="host_multimodal_required",
        source_sha256=source_sha256,
        size_bytes=size_bytes,
        raw_text="",
        max_chars=eff_max,
        page_range=page_range,
    )


def split_markdown_sections(body: str) -> list[tuple[str, str]]:
    """Split a Markdown body into (heading, content) tuples on ^##+\\s+ headings."""
    norm = str(body or "").replace("\r\n", "\n")
    sections: list[tuple[str, str]] = []
    cur_heading = "(intro)"
    cur_lines: list[str] = []

    open_fence: tuple[str, int] | None = None
    for line in norm.splitlines():
        open_fence = advance_fence_state(line, open_fence)
        m = HEADING_RE.match(line) if open_fence is None else None
        if m:
            content = "\n".join(cur_lines).strip()
            if content:
                sections.append((cur_heading, content))
            cur_heading = m.group(2).strip()
            cur_lines = []
        else:
            cur_lines.append(line)

    tail = "\n".join(cur_lines).strip()
    if tail or not sections:
        sections.append((cur_heading, tail))
    return sections


def lint_distilled_body(body: str) -> list[dict[str, str]]:
    """Deterministic warning-only linter checking References section, citation anchors, and injection cues."""
    norm = str(body or "").replace("\r\n", "\n").strip()
    warnings: list[dict[str, str]] = []
    if not REFERENCES_HEADING_RE.search(norm):
        warnings.append(
            {
                "code": "missing_references_section",
                "section": "(document)",
                "message": "Missing `## References` section mapping citation anchors to source file/pages.",
            }
        )

    sections = split_markdown_sections(norm)
    content_sections = [
        (heading, text)
        for heading, text in sections
        if heading.strip().lower() != "references" and text.strip()
    ]
    any_citation = any(CITATION_ANCHOR_RE.search(text) for _h, text in content_sections)
    if not any_citation:
        warnings.append(
            {
                "code": "missing_citations",
                "section": "(document)",
                "message": "No source citation anchors (`[p. N]`, `[^ref]`, or `#L<line>`) found in body.",
            }
        )
    else:
        has_named_cited = any(h != "(intro)" and CITATION_ANCHOR_RE.search(t) for h, t in content_sections)
        for heading, text in content_sections:
            if heading == "(intro)" and has_named_cited and len(text) <= 240:
                continue
            if len(text) >= 80 and not CITATION_ANCHOR_RE.search(text):
                warnings.append(
                    {
                        "code": "section_missing_citation",
                        "section": heading,
                        "message": f"Section `{heading}` has no source citation anchor (`[p. N]`, `[^ref]`, or `#L`).",
                    }
                )

    for heading, text in sections:
        combined = f"{heading}\n{text}"
        for rule_code, rx in INJECTION_PATTERNS:
            if rx.search(combined):
                warnings.append(
                    {
                        "code": f"injection_hint:{rule_code}",
                        "section": heading,
                        "message": f"Section `{heading}` contains directive-override or prompt-injection phrasing ({rule_code}).",
                    }
                )
        if EMBEDDED_FM_RE.search(text):
            warnings.append(
                {
                    "code": "embedded_frontmatter",
                    "section": heading,
                    "message": f"Section `{heading}` contains an embedded YAML frontmatter block.",
                }
            )
    return warnings


def _meaningful_tokens(text: str) -> set[str]:
    return {tok.lower() for tok in TOKEN_RE.findall(text) if tok.lower() not in STOPWORDS}


def cross_check_sections(
    vault_root: Path,
    body: str,
    *,
    project: str,
    entity: str,
    files: list[str] | tuple[str, ...] | None = None,
    threshold: float = SECTION_OVERLAP_THRESHOLD,
    embed_cfg: EmbedConfig | None = None,
) -> list[dict[str, Any]]:
    """Cross-check each ## section against active/pinned project & shared memories (Nomic + FTS5 + file overlap)."""
    sync_fts(vault_root)
    allowed_entities = (entity, SHARED_ENTITY) if entity != SHARED_ENTITY else (SHARED_ENTITY,)
    scoped_notes = fetch_scoped_notes(
        vault_root,
        allowed_entities=allowed_entities,
        project=project,
        include_archived=False,
    )
    if not scoped_notes:
        return []

    sections = [
        (heading, text)
        for heading, text in split_markdown_sections(body)
        if heading.strip().lower() != "references" and text.strip()
    ]
    if not sections:
        return []

    cfg = embed_cfg or resolve_embed_config(start_dir=vault_root)
    nomic_ready = False
    vectors_synced = False
    clean_files = normalize_str_list(files)
    conflicts: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str]] = set()

    for heading, text in sections:
        sec_text = f"{heading}\n{text}".strip()
        sec_tokens = _meaningful_tokens(sec_text)

        # 1. Semantic overlap via Nomic (fail-open on first section probe).
        if cfg.enabled and (not vectors_synced or nomic_ready):
            sec_vec = embed_single(sec_text[: cfg.max_chars], cfg, prefix=DOC_PREFIX)
            if sec_vec is not None:
                if not vectors_synced:
                    sync_vectors(
                        vault_root,
                        cfg,
                        allowed_entities=allowed_entities,
                        project=project,
                        include_archived=False,
                    )
                    vectors_synced = True
                    nomic_ready = True
                vec_hits = vector_search(
                    vault_root,
                    sec_vec,
                    cfg.model_key,
                    allowed_entities=allowed_entities,
                    project=project,
                    include_archived=False,
                    min_similarity=threshold,
                    limit=6,
                )
                for nid, sim in vec_hits:
                    row = scoped_notes.get(nid)
                    if row is None or (heading, nid) in seen_pairs:
                        continue
                    seen_pairs.add((heading, nid))
                    conflicts.append(
                        {
                            "section": heading,
                            "memory_id": nid,
                            "memory_title": row["title"],
                            "memory_type": row["type"],
                            "memory_status": row["status"],
                            "memory_rel_path": row["rel_path"],
                            "similarity": round(sim, 4),
                            "match_reason": "semantic_overlap",
                            "memory_excerpt": str(row["body"])[:240],
                        }
                    )
            else:
                vectors_synced = True
                nomic_ready = False

        # 2. File-overlap + topic check (works online and offline).
        if clean_files:
            for nid, row in scoped_notes.items():
                if (heading, nid) in seen_pairs or not row["files"]:
                    continue
                matched_exact = False
                for qf in clean_files:
                    boost, kind = compute_file_overlap_boost(row["files"], qf)
                    if boost >= 0.03 and kind == "exact_or_suffix":
                        matched_exact = True
                        break
                if not matched_exact:
                    continue
                mem_tokens = _meaningful_tokens(f"{row['title']} {row['body']}")
                shared = sec_tokens & mem_tokens
                if len(shared) >= 3 or (len(shared) >= 2 and not nomic_ready and len(shared) / float(min(len(sec_tokens), len(mem_tokens)) or 1) >= 0.30):
                    seen_pairs.add((heading, nid))
                    conflicts.append(
                        {
                            "section": heading,
                            "memory_id": nid,
                            "memory_title": row["title"],
                            "memory_type": row["type"],
                            "memory_status": row["status"],
                            "memory_rel_path": row["rel_path"],
                            "similarity": None,
                            "match_reason": "file_and_topic_overlap",
                            "memory_excerpt": str(row["body"])[:240],
                        }
                    )

        # 3. FTS5 + lexical containment check (catches contradictions offline when Nomic is disabled/down).
        if not nomic_ready and sec_tokens:
            fts_hits = fts_search(
                vault_root,
                sec_text[:400],
                allowed_entities=allowed_entities,
                project=project,
                include_archived=False,
                limit=8,
            )
            for nid, _bm25 in fts_hits:
                row = scoped_notes.get(nid)
                if row is None or (heading, nid) in seen_pairs:
                    continue
                mem_tokens = _meaningful_tokens(f"{row['title']} {row['body']}")
                if not mem_tokens:
                    continue
                shared = sec_tokens & mem_tokens
                containment = len(shared) / float(min(len(sec_tokens), len(mem_tokens)))
                if (len(shared) >= 3 and containment >= 0.35) or (
                    len(shared) >= 4 and row["status"] == "pinned"
                ):
                    seen_pairs.add((heading, nid))
                    conflicts.append(
                        {
                            "section": heading,
                            "memory_id": nid,
                            "memory_title": row["title"],
                            "memory_type": row["type"],
                            "memory_status": row["status"],
                            "memory_rel_path": row["rel_path"],
                            "similarity": None,
                            "match_reason": "fts_lexical_overlap",
                            "memory_excerpt": str(row["body"])[:240],
                        }
                    )

    return conflicts


def distill_document(
    vault_root: Path,
    *,
    project: str,
    title: str,
    body: str,
    source_file: str,
    source_sha256: str | None = None,
    source_pages: str | None = None,
    files: list[str] | tuple[str, ...] | None = None,
    tags: list[str] | tuple[str, ...] | None = None,
    vrf_receipt: str | None = None,
    force: bool = False,
    dry_run: bool = True,
    embed_cfg: EmbedConfig | None = None,
) -> dict[str, Any]:
    """Approval-gated document distillation into projects/<p>/references/ (defaults to dry_run=True)."""
    meta = load_project_meta(vault_root, project)
    clean_title = str(title or "").strip()
    clean_body = str(body or "").replace("\r\n", "\n").strip()
    raw_source_file = str(source_file or "").strip()
    if not clean_title:
        raise ValueError("Distill title cannot be empty.")
    if not clean_body:
        raise ValueError("Distill body cannot be empty.")
    if not raw_source_file:
        raise ValueError("Distill source_file cannot be empty.")

    clean_sha = str(source_sha256 or "").strip().lower()
    if clean_sha and not SHA256_HEX_RE.match(clean_sha):
        raise ValueError(f"Invalid source_sha256 {source_sha256!r}: expected 64 lowercase hex characters.")
    clean_pages = str(source_pages).strip() if source_pages is not None and str(source_pages).strip() else None
    clean_vrf = str(vrf_receipt).strip() if vrf_receipt is not None and str(vrf_receipt).strip() else None
    if clean_vrf is not None and not VRF_RECEIPT_RE.match(clean_vrf):
        raise ValueError(f"Invalid vrf_receipt {clean_vrf!r}: expected VRF-<hex>")
    clean_files = list(normalize_str_list(files))
    clean_tags = list(normalize_str_list(tags))

    # Hard security block before any preview or write.
    assert_no_secrets(clean_title, label="distill.title")
    assert_no_secrets(clean_body, label="distill.body", files=clean_files)
    assert_no_secrets(raw_source_file, label="distill.source_file", files=[raw_source_file])
    if clean_pages:
        assert_no_secrets(clean_pages, label="distill.source_pages")
    if clean_tags:
        assert_no_secrets("\n".join(clean_tags), label="distill.tags")
    if clean_vrf:
        assert_no_secrets(clean_vrf, label="distill.vrf_receipt")

    safe_source_file = sanitize_source_file_for_compartment(raw_source_file, meta.compartment)
    cfg = embed_cfg or resolve_embed_config(start_dir=vault_root)

    warnings = lint_distilled_body(clean_body)
    if not clean_sha:
        warnings.append(
            {
                "code": "missing_source_sha256",
                "section": "(document)",
                "message": "source_sha256 omitted; run `memory extract` for exact source-revision deduplication.",
            }
        )
    if meta.compartment in ("public", "cleanroom"):
        ws_hits = find_workstation_paths(clean_title, safe_source_file, clean_body, *clean_files, *clean_tags)
        if ws_hits:
            if meta.compartment == "cleanroom":
                raise ValueError(f"[SAFETY BLOCK] Workstation path blocked in cleanroom reference: {ws_hits[0]}")
            warnings.append(
                {
                    "code": "workstation_path_in_body",
                    "section": "(document)",
                    "message": f"Public reference contains workstation path {ws_hits[0]!r}; prefer repo-relative source_file or basename.",
                }
            )
    section_conflicts = cross_check_sections(
        vault_root,
        clean_body,
        project=meta.project,
        entity=meta.entity,
        files=clean_files,
        threshold=SECTION_OVERLAP_THRESHOLD,
        embed_cfg=cfg,
    )

    sync_ref_fts(vault_root)
    body_sha = hashlib.sha256(clean_body.encode("utf-8")).hexdigest()
    existing_exact, existing_prior = find_ref_by_source(
        vault_root, meta.project, clean_sha, safe_source_file, body_sha256=body_sha
    )
    planned_rel_path = plan_reference_rel_path(vault_root, meta.project, clean_title)
    overwrite_rel = (existing_exact or existing_prior) if force else None

    if dry_run:
        return {
            "status": "already_distilled" if (existing_exact and not force) else "dry_run_ok",
            "written": False,
            "project": meta.project,
            "entity": meta.entity,
            "compartment": meta.compartment,
            "title": clean_title,
            "rel_path": overwrite_rel or existing_exact or planned_rel_path,
            "source_file": safe_source_file,
            "source_sha256": clean_sha,
            "source_pages": clean_pages,
            "prior_sheet": existing_prior,
            "warnings": warnings,
            "section_conflicts": section_conflicts,
        }

    if existing_exact and not force:
        return {
            "status": "already_distilled",
            "written": False,
            "project": meta.project,
            "entity": meta.entity,
            "compartment": meta.compartment,
            "title": clean_title,
            "rel_path": existing_exact,
            "source_file": safe_source_file,
            "source_sha256": clean_sha,
            "source_pages": clean_pages,
            "prior_sheet": existing_prior,
            "warnings": warnings,
            "section_conflicts": section_conflicts,
        }

    sheet = write_reference_sheet(
        vault_root,
        project=meta.project,
        title=clean_title,
        body=clean_body,
        source_file=raw_source_file,
        source_sha256=clean_sha,
        source_pages=clean_pages,
        files=clean_files,
        tags=clean_tags,
        vrf_receipt=clean_vrf,
        overwrite_rel_path=overwrite_rel,
    )
    sync_ref_fts(vault_root)
    if cfg.enabled:
        vec = embed_single(compute_ref_embed_text(sheet), cfg, prefix=DOC_PREFIX)
        if vec is not None:
            upsert_ref_vector(vault_root, sheet.id, compute_ref_embed_sha256(sheet), cfg.model_key, vec)

    return {
        "status": "ok",
        "written": True,
        "id": sheet.id,
        "title": sheet.title,
        "project": sheet.project,
        "entity": sheet.entity,
        "compartment": sheet.compartment,
        "rel_path": sheet.rel_path,
        "source_file": sheet.source_file,
        "source_sha256": sheet.source_sha256,
        "source_pages": sheet.source_pages,
        "prior_sheet": existing_prior,
        "warnings": warnings,
        "section_conflicts": section_conflicts,
    }
