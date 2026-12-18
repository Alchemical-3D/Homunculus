"""Stateless content, filename, symlink, diff, and blob boundary scanner taking explicit BoundaryPolicy."""

from __future__ import annotations

import hashlib
import os
import posixpath
import re
from collections.abc import Iterable
from pathlib import Path

from homunculus.safety.decoder import (
    decode_candidate_text_bytes,
    detect_text_encoding,
    extract_zip_text_members,
)
from homunculus.safety.policy import (
    ALLOWED_PLACEHOLDER_USERS,
    BUILTIN_CONTENT_PREFILTER_RE,
    BoundaryPolicy,
    MAX_FULL_SCAN_BYTES,
    RE_AFFILIATE_PARAM,
    RE_CANDIDATE_TOKENS,
    RE_POSIX_HOME,
    RE_WIN_USERS,
    SELF_SCANNER_RELPATHS,
    STEP_NUMERIC_ENTITY_RE,
    STREAM_OVERLAP_BYTES,
    STREAM_WINDOW_BYTES,
    ZIP_INSPECT_EXTS,
)

_TOKEN_SHA256_CACHE: dict[str, str] = {}
_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def redact_snippet(line: str, match: re.Match[str] | str) -> str:
    val = match.group(0) if isinstance(match, re.Match) else str(match)
    if len(val) > 10:
        masked = val[:4] + "...[REDACTED]..." + val[-3:]
    else:
        masked = val[:2] + "...[REDACTED]"
    if isinstance(match, re.Match):
        replaced = line[: match.start()] + masked + line[match.end() :]
    else:
        replaced = line.replace(val, masked)
    return replaced.strip()[:140]


def check_symlink_escape(rel_path: str, target_str: str) -> str | None:
    """Detect POSIX or Windows symlink targets escaping the repository root."""
    norm_rel = rel_path.replace("\\", "/").lstrip("./")
    norm_tgt = target_str.replace("\\", "/")
    if os.path.isabs(target_str) or norm_tgt.startswith("/") or (len(norm_tgt) >= 2 and norm_tgt[1] == ":"):
        return f"[SYMLINK:external_escape] '{norm_rel}' -> '{target_str}' points to an absolute host path."
    rel_parent = posixpath.dirname(norm_rel)
    joined = posixpath.normpath(posixpath.join(rel_parent, norm_tgt))
    if joined == ".." or joined.startswith("../") or joined.startswith("/"):
        return f"[SYMLINK:external_escape] '{norm_rel}' -> '{target_str}' escapes repository root."
    return None


def scan_filenames(paths: Iterable[str], compartment: str, policy: BoundaryPolicy) -> list[str]:
    findings: list[str] = []
    rules = policy.active_filename_rules(compartment)
    for rel in paths:
        norm = rel.replace("\\", "/").lstrip("./")
        for rule_name, rx in rules:
            if rx.search(norm):
                findings.append(f"[FILENAME:{rule_name}] Forbidden file path '{norm}' in compartment '{compartment}'.")
    return findings


def _sha256_token(low_tok: str) -> str:
    cache = _TOKEN_SHA256_CACHE
    if len(cache) > 65536:
        cache.clear()
    sha = cache.get(low_tok)
    if sha is None:
        sha = hashlib.sha256(low_tok.encode("utf-8")).hexdigest()
        cache[low_tok] = sha
    return sha


def _has_any_forbidden_hash(text: str, active_hashes: frozenset[str], clean_tokens: set[str]) -> bool:
    if not active_hashes:
        return False
    unique_raw = {tok.strip(".,:;()[]{}<>\"'").lower() for tok in RE_CANDIDATE_TOKENS.findall(text)}
    for low_tok in unique_raw - clean_tokens:
        if len(low_tok) < 6:
            clean_tokens.add(low_tok)
            continue
        if _sha256_token(low_tok) in active_hashes:
            return True
        clean_tokens.add(low_tok)
    return False


def _find_forbidden_hash_token(
    line: str,
    active_hashes: set[str] | frozenset[str],
    clean_tokens: set[str] | None = None,
) -> str | None:
    if not active_hashes:
        return None
    for match in RE_CANDIDATE_TOKENS.finditer(line):
        raw_tok = match.group(0).strip(".,:;()[]{}<>\"'")
        if len(raw_tok) < 6:
            continue
        low_tok = raw_tok.lower()
        if clean_tokens is not None and low_tok in clean_tokens:
            continue
        if _sha256_token(low_tok) in active_hashes:
            return low_tok
        if clean_tokens is not None:
            clean_tokens.add(low_tok)
    return None


def scan_text_lines(
    source_label: str,
    lines: Iterable[tuple[int, str]],
    compartment: str,
    policy: BoundaryPolicy,
) -> list[str]:
    findings: list[str] = []
    rules = policy.active_content_rules(compartment)
    block_os_paths = policy.should_block_os_user_paths(compartment)
    block_affiliate = policy.should_block_affiliate_params(compartment)
    forbidden_hashes = policy.active_forbidden_hashes(compartment)
    clean_tokens = policy.clean_tokens_for(compartment) if forbidden_hashes else None
    is_step = source_label.lower().endswith((".step", ".stp"))
    norm_label = source_label.replace("\\", "/").lstrip("./")
    is_self_scanner = norm_label in SELF_SCANNER_RELPATHS

    for lineno, text in lines:
        if is_step and STEP_NUMERIC_ENTITY_RE.match(text):
            continue
        if not is_self_scanner:
            for rule_name, rx in rules:
                m = rx.search(text)
                if m:
                    findings.append(
                        f"[CONTENT:{rule_name}] {source_label}:{lineno}: {redact_snippet(text, m)}"
                    )
        if block_os_paths:
            for m_posix in RE_POSIX_HOME.finditer(text):
                if m_posix.group(1).lower() not in ALLOWED_PLACEHOLDER_USERS:
                    findings.append(
                        f"[CONTENT:local_workstation_path] {source_label}:{lineno}: {redact_snippet(text, m_posix)}"
                    )
            for m_win in RE_WIN_USERS.finditer(text):
                if m_win.group(1).lower() not in ALLOWED_PLACEHOLDER_USERS:
                    findings.append(
                        f"[CONTENT:local_workstation_path] {source_label}:{lineno}: {redact_snippet(text, m_win)}"
                    )
        if block_affiliate and not is_self_scanner:
            m_aff = RE_AFFILIATE_PARAM.search(text)
            if m_aff:
                findings.append(
                    f"[CONTENT:vendor_affiliate_tag] {source_label}:{lineno}: {redact_snippet(text, m_aff)}"
                )
        if forbidden_hashes:
            hit_tok = _find_forbidden_hash_token(text, forbidden_hashes, clean_tokens=clean_tokens)
            if hit_tok is not None:
                findings.append(
                    f"[CONTENT:forbidden_compartment_identifier] {source_label}:{lineno}: {redact_snippet(text, hit_tok)}"
                )
    return findings


def scan_decoded_block(
    rel: str,
    decoded: str,
    compartment: str,
    policy: BoundaryPolicy,
    line_base: int = 1,
) -> list[str]:
    """Fast-prefilter a decoded text buffer before entering line-by-line attribution."""
    forbidden_hashes = policy.active_forbidden_hashes(compartment)
    clean_tokens = policy.clean_tokens_for(compartment)

    needs_line_scan = BUILTIN_CONTENT_PREFILTER_RE.search(decoded) is not None
    if not needs_line_scan:
        extra_rules = policy.extra_content_rules(compartment)
        if extra_rules:
            for _rn, rx in extra_rules:
                if (rx.flags & re.MULTILINE) or ("^" not in rx.pattern and "$" not in rx.pattern):
                    if rx.search(decoded):
                        needs_line_scan = True
                        break
                else:
                    needs_line_scan = True
                    break
    if not needs_line_scan and forbidden_hashes:
        needs_line_scan = _has_any_forbidden_hash(decoded, forbidden_hashes, clean_tokens)

    if not needs_line_scan:
        return []
    numbered = list(enumerate(decoded.splitlines(), start=line_base))
    return scan_text_lines(rel, numbered, compartment, policy)


def scan_zip_container_source(
    rel: str,
    source: Path | bytes | bytearray | memoryview,
    compartment: str,
    policy: BoundaryPolicy,
) -> list[str]:
    """Extract and scan XML/.rels/.model members from Office/CAD ZIP containers with anti-zip-bomb guards."""
    members, findings = extract_zip_text_members(rel, source)
    for label, raw_member in members:
        findings.extend(scan_raw_bytes_complete(label, raw_member, compartment, policy))
    return findings


def scan_raw_bytes_complete(
    rel: str,
    raw_blob: bytes,
    compartment: str,
    policy: BoundaryPolicy,
) -> list[str]:
    """Scan an entire byte blob without skipping middle bytes, using 4-byte-aligned overlapping windows when > MAX_FULL_SCAN_BYTES."""
    if rel.lower().endswith(ZIP_INSPECT_EXTS):
        return scan_zip_container_source(rel, raw_blob, compartment, policy)
    if len(raw_blob) <= MAX_FULL_SCAN_BYTES:
        decoded = decode_candidate_text_bytes(raw_blob)
        if decoded is None:
            return []
        return scan_decoded_block(rel, decoded, compartment, policy, line_base=1)

    enc, bom_len = detect_text_encoding(raw_blob[:8192])
    if enc is None:
        return []
    seen_hits: set[str] = set()
    findings: list[str] = []
    offset = bom_len
    total = len(raw_blob)
    step = STREAM_WINDOW_BYTES - STREAM_OVERLAP_BYTES
    line_base = 1
    while offset < total:
        chunk = raw_blob[offset : min(total, offset + STREAM_WINDOW_BYTES)]
        if enc.startswith("utf-32") and len(chunk) % 4 != 0:
            chunk = chunk[: len(chunk) - (len(chunk) % 4)]
        elif enc.startswith("utf-16") and len(chunk) % 2 != 0:
            chunk = chunk[:-1]
        decoded = chunk.decode(enc, errors="replace")
        lines = decoded.splitlines()
        for hit in scan_decoded_block(rel, decoded, compartment, policy, line_base=line_base):
            if hit not in seen_hits:
                seen_hits.add(hit)
                findings.append(hit)
        line_base += max(1, len(lines) - 32)
        if offset + STREAM_WINDOW_BYTES >= total:
            break
        offset += step
        offset -= (offset - bom_len) % 4
    return findings


def parse_unified_diff_added_lines(diff_text: str) -> list[tuple[str, int, str]]:
    """Return (filepath, new_lineno, line_content) for every added line in a unified git diff."""
    out: list[tuple[str, int, str]] = []
    cur_file = "<unknown>"
    cur_line = 0
    for raw in diff_text.splitlines():
        if raw.startswith("+++ b/"):
            cur_file = raw[6:]
            continue
        if raw.startswith("+++ /dev/null"):
            cur_file = "/dev/null"
            continue
        m = _HUNK_RE.match(raw)
        if m:
            cur_line = int(m.group(1))
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            if cur_file != "/dev/null":
                out.append((cur_file, cur_line, raw[1:]))
            cur_line += 1
        elif not raw.startswith("-") and not raw.startswith("\\"):
            if cur_line > 0:
                cur_line += 1
    return out
