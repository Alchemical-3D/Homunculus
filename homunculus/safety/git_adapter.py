"""Git index, push-range, single-pass worktree boundary auditor, and CLI entrypoint."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import BinaryIO

from homunculus.safety.decoder import detect_text_encoding
from homunculus.safety.policy import (
    BoundaryPolicy,
    MAX_FULL_SCAN_BYTES,
    ZIP_INSPECT_EXTS,
    load_boundary_policy,
)
from homunculus.safety.scanner import (
    check_symlink_escape,
    normalize_relpath,
    parse_unified_diff_with_oids,
    scan_filenames,
    scan_raw_bytes_complete,
    scan_text_lines,
    scan_zip_container_source,
)

_GIT_OID_RE = re.compile(r"^[0-9a-fA-F]{40}(?:[0-9a-fA-F]{24})?$")
_TAGGER_EMAIL_RE = re.compile(r"^tagger .*?<([^>]+)>", re.MULTILINE)
_CAT_FILE_BATCH_CHUNK = 512
_DRAIN_CHUNK_BYTES = 256 * 1024
_MAX_SYMLINK_TARGET_BYTES = 65536


def _is_valid_oid(oid: str) -> bool:
    return bool(_GIT_OID_RE.match(oid))


def _is_zero_oid(oid: str) -> bool:
    return len(oid) in (40, 64) and set(oid) == {"0"}


def _has_control_chars(value: str) -> bool:
    return any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value)


def _read_exact(stream: BinaryIO, size: int, oid: str) -> bytes:
    """Read exactly `size` bytes from a pipe stream, handling partial reads cleanly."""
    if size <= 0:
        return b""
    buf = bytearray()
    remaining = size
    while remaining > 0:
        chunk = stream.read(remaining)
        if not chunk:
            raise EOFError(f"Truncated git object payload for {oid} (expected {size}, got {len(buf)}).")
        buf.extend(chunk)
        remaining -= len(chunk)
    return bytes(buf)


def _drain_exact(stream: BinaryIO, size: int, oid: str) -> None:
    """Discard exactly `size` bytes from a pipe stream in bounded chunks without buffering."""
    remaining = size
    while remaining > 0:
        to_read = min(remaining, _DRAIN_CHUNK_BYTES)
        chunk = stream.read(to_read)
        if not chunk:
            raise EOFError(f"Truncated git object payload while draining {oid} ({remaining} bytes left).")
        remaining -= len(chunk)


def _iter_cat_file_batch(
    repo_root: Path,
    ordered_oids: list[str],
) -> Iterator[tuple[str, str, int, BinaryIO]]:
    """Stream `(oid, obj_type, size, stdout_stream)` via chunked `git cat-file --batch`.

    Each caller MUST consume exactly `size` bytes from `stdout_stream` before advancing the
    iterator; the trailing LF delimiter is consumed automatically after each yielded entry.
    Chunking at `_CAT_FILE_BATCH_CHUNK` (512 OIDs, <= ~33 KiB) guarantees stdin never blocks
    against OS pipe buffer limits.
    """
    for start in range(0, len(ordered_oids), _CAT_FILE_BATCH_CHUNK):
        chunk_oids = ordered_oids[start : start + _CAT_FILE_BATCH_CHUNK]
        proc = subprocess.Popen(
            ["git", "-C", str(repo_root), "cat-file", "--batch"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert proc.stdin is not None and proc.stdout is not None and proc.stderr is not None
        try:
            proc.stdin.write(("".join(f"{oid}\n" for oid in chunk_oids)).encode("utf-8"))
            proc.stdin.close()
            for oid in chunk_oids:
                header_raw = proc.stdout.readline()
                if not header_raw:
                    raise subprocess.CalledProcessError(
                        1, "git cat-file --batch", output=b"", stderr=proc.stderr.read()
                    )
                header = header_raw.decode("utf-8", errors="replace").strip()
                parts = header.split()
                if len(parts) >= 2 and parts[1] == "missing":
                    continue
                if len(parts) < 3:
                    raise ValueError(f"Unexpected `git cat-file --batch` header: {header!r}")
                obj_type = parts[1]
                blob_size = int(parts[2])
                yield (oid, obj_type, blob_size, proc.stdout)
                _read_exact(proc.stdout, 1, oid)
            rc = proc.wait(timeout=30)
            if rc != 0:
                err_txt = proc.stderr.read().decode("utf-8", errors="replace")
                raise subprocess.CalledProcessError(rc, "git cat-file --batch", stderr=err_txt)
        finally:
            for pipe in (proc.stdin, proc.stdout, proc.stderr):
                if pipe is not None:
                    try:
                        pipe.close()
                    except OSError:
                        pass
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=10)


def _read_git_symlink_targets(repo_root: Path, oid_to_rels: dict[str, list[str]]) -> list[str]:
    """Batch-read all `120000` symlink OIDs in one chunked `git cat-file --batch` pass."""
    if not oid_to_rels:
        return []
    findings: list[str] = []
    ordered_oids = list(oid_to_rels.keys())
    for oid, _obj_type, blob_size, stdout in _iter_cat_file_batch(repo_root, ordered_oids):
        if blob_size > _MAX_SYMLINK_TARGET_BYTES:
            _drain_exact(stdout, blob_size, oid)
            for rel in oid_to_rels[oid]:
                findings.append(
                    f"[SYMLINK:oversized_target] '{rel}' symlink blob size {blob_size} exceeds {_MAX_SYMLINK_TARGET_BYTES} bytes."
                )
            continue
        target = _read_exact(stdout, blob_size, oid).decode("utf-8", errors="replace").strip()
        for rel in oid_to_rels[oid]:
            err = check_symlink_escape(rel, target)
            if err:
                findings.append(err)
    return findings


def _scan_git_blob_oids(
    repo_root: Path,
    oid_to_rels: dict[str, list[str]],
    compartment: str,
    policy: BoundaryPolicy,
) -> list[str]:
    """Scan unique git blob OIDs via chunked `git cat-file --batch` with >16 MiB binary streaming drain."""
    if not oid_to_rels:
        return []
    findings: list[str] = []
    ordered_oids = list(oid_to_rels.keys())
    for oid, _obj_type, blob_size, stdout in _iter_cat_file_batch(repo_root, ordered_oids):
        rels = oid_to_rels[oid]
        has_zip = any(rel.lower().endswith(ZIP_INSPECT_EXTS) for rel in rels)
        if blob_size > MAX_FULL_SCAN_BYTES and not has_zip:
            peek_len = min(blob_size, 8192)
            head = _read_exact(stdout, peek_len, oid)
            if detect_text_encoding(head)[0] is None:
                _drain_exact(stdout, blob_size - peek_len, oid)
                continue
            raw_blob = head + _read_exact(stdout, blob_size - peek_len, oid)
        else:
            raw_blob = _read_exact(stdout, blob_size, oid)
        for rel in rels:
            findings.extend(scan_raw_bytes_complete(rel, raw_blob, compartment, policy))
    return findings


def scan_git_tree_entries_with_paths(
    repo_root: Path, treeish_or_index: str | None
) -> tuple[list[str], dict[str, str], list[str]]:
    """Inspect index or tree via NUL-delimited (-z) output; return (symlink_findings, mode100_oid_map, all_rel_paths)."""
    symlink_oid_to_rels: dict[str, list[str]] = {}
    blob_oids: dict[str, str] = {}
    tree_paths: list[str] = []
    if treeish_or_index is None:
        raw = subprocess.check_output(
            ["git", "-C", str(repo_root), "ls-files", "--stage", "-z"],
            stdin=subprocess.DEVNULL,
            timeout=30,
        ).decode("utf-8", errors="surrogateescape")
        entries = [e for e in raw.split("\x00") if e]
        for entry in entries:
            meta, rel_path = entry.split("\t", 1)
            tree_paths.append(rel_path)
            parts = meta.split()
            mode, oid = parts[0], parts[1].lower()
            if mode == "120000":
                symlink_oid_to_rels.setdefault(oid, []).append(rel_path)
            elif mode.startswith("100"):
                blob_oids[rel_path] = oid
    else:
        raw = subprocess.check_output(
            ["git", "-C", str(repo_root), "ls-tree", "-r", "-z", treeish_or_index],
            stdin=subprocess.DEVNULL,
            timeout=30,
        ).decode("utf-8", errors="surrogateescape")
        entries = [e for e in raw.split("\x00") if e]
        for entry in entries:
            meta, rel_path = entry.split("\t", 1)
            tree_paths.append(rel_path)
            parts = meta.split()
            mode, oid = parts[0], parts[2].lower()
            if mode == "120000":
                symlink_oid_to_rels.setdefault(oid, []).append(rel_path)
            elif mode.startswith("100"):
                blob_oids[rel_path] = oid
    findings = _read_git_symlink_targets(repo_root, symlink_oid_to_rels)
    return findings, blob_oids, tree_paths


def scan_git_tree_entries(
    repo_root: Path, treeish_or_index: str | None
) -> tuple[list[str], dict[str, str]]:
    findings, blob_oids, _tree_paths = scan_git_tree_entries_with_paths(repo_root, treeish_or_index)
    return findings, blob_oids


def scan_git_binary_flagged_blobs(
    repo_root: Path,
    candidate_paths: Iterable[str],
    diff_seen_paths: set[str],
    blob_oids: dict[str, str],
    compartment: str,
    policy: BoundaryPolicy,
    *,
    diff_seen_oids: set[str] | None = None,
) -> list[str]:
    """Scan UTF-16/UTF-32, NUL-poisoned, `.gitattributes`-binary, and Office/CAD ZIP blobs via chunked `git cat-file --batch`."""
    oid_to_rels: dict[str, list[str]] = {}
    for rel in candidate_paths:
        oid = blob_oids.get(rel)
        if not oid:
            continue
        is_zip = rel.lower().endswith(ZIP_INSPECT_EXTS)
        if not is_zip:
            if diff_seen_oids is not None:
                if oid.lower() in diff_seen_oids:
                    continue
            elif rel in diff_seen_paths:
                continue
        rels = oid_to_rels.setdefault(oid.lower(), [])
        if rel not in rels:
            rels.append(rel)
    return _scan_git_blob_oids(repo_root, oid_to_rels, compartment, policy)


def _parse_git_raw_z(raw_text: str) -> list[tuple[str, str, str]]:
    """Parse `git log --raw --root --cc --no-abbrev -z --diff-filter=ACMR --pretty=format:` records.

    Returns `(dst_mode, dst_oid, rel_path)` for every added/copied/modified/renamed entry
    across normal and combined merge commits.
    """
    entries: list[tuple[str, str, str]] = []
    tokens = raw_text.split("\x00")
    i = 0
    n_toks = len(tokens)
    while i < n_toks:
        header = tokens[i].lstrip("\r\n")
        i += 1
        if not header or not header.startswith(":"):
            continue
        n_parents = len(header) - len(header.lstrip(":"))
        parts = header[n_parents:].split()
        if len(parts) < (2 * n_parents + 3):
            continue
        dst_mode = parts[n_parents]
        dst_oid = parts[2 * n_parents + 1].lower()
        status = parts[2 * n_parents + 2]
        if n_parents == 1 and status and status[0] in ("R", "C"):
            if i + 1 < n_toks:
                rel_path = tokens[i + 1]
                i += 2
            else:
                break
        else:
            if i < n_toks:
                rel_path = tokens[i]
                i += 1
            else:
                break
        if rel_path and _is_valid_oid(dst_oid) and not _is_zero_oid(dst_oid):
            entries.append((dst_mode, dst_oid, rel_path))
    return entries


def audit_staged(repo_root: Path, compartment: str, policy: BoundaryPolicy) -> list[str]:
    findings: list[str] = []
    raw_staged = subprocess.check_output(
        ["git", "-C", str(repo_root), "diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR"],
        stdin=subprocess.DEVNULL,
        timeout=30,
    ).decode("utf-8", errors="surrogateescape")
    staged_files = [f for f in raw_staged.split("\x00") if f]
    findings.extend(scan_filenames(staged_files, compartment, policy))
    sym_findings, blob_oids = scan_git_tree_entries(repo_root, None)
    findings.extend(sym_findings)

    diff_txt = subprocess.check_output(
        [
            "git",
            "-C",
            str(repo_root),
            "-c",
            "core.quotePath=false",
            "diff",
            "--cached",
            "-U0",
            "--full-index",
            "--no-ext-diff",
            "--no-textconv",
            "--diff-filter=ACMR",
        ],
        stdin=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    added_lines, diff_seen_oids = parse_unified_diff_with_oids(diff_txt)
    grouped: dict[str, list[tuple[int, str]]] = {}
    for fpath, lineno, content in added_lines:
        grouped.setdefault(fpath, []).append((lineno, content))
    for fpath, entries in grouped.items():
        findings.extend(scan_text_lines(fpath, entries, compartment, policy))
    findings.extend(
        scan_git_binary_flagged_blobs(
            repo_root,
            staged_files,
            set(grouped.keys()),
            blob_oids,
            compartment,
            policy,
            diff_seen_oids=diff_seen_oids,
        )
    )
    return findings


def _resolve_push_policy(repo_root: Path, compartment: str, policy: BoundaryPolicy) -> tuple[bool, str, str]:
    repo_name = repo_root.resolve().name
    comp_cfg = policy.compartments.get(compartment, {})
    push_locked = bool(comp_cfg.get("push_locked", compartment == "homunculus"))
    expected_url = str(comp_cfg.get("expected_remote_url", "")).strip()
    url_tpl = str(comp_cfg.get("expected_remote_url_template", "")).strip()
    if not expected_url and url_tpl:
        expected_url = url_tpl.format(repo_name=repo_name)
    expected_author = str(comp_cfg.get("expected_author_email", "")).strip()

    if not expected_url and not expected_author:
        if compartment == "alchemical" and policy.legacy_public_author:
            expected_author = policy.legacy_public_author
        elif compartment == "engineering":
            expected_url = policy.legacy_private_remote
            expected_author = policy.legacy_private_author
    return push_locked, expected_url, expected_author


def _check_static_remote_policy(
    repo_root: Path,
    compartment: str,
    remote_name: str,
    remote_url: str,
    policy: BoundaryPolicy,
) -> tuple[list[str], bool, str]:
    """Evaluate static compartment push-lock and remote URL policy once (0 git subprocesses)."""
    findings: list[str] = []
    repo_name = repo_root.resolve().name
    if _has_control_chars(remote_name) or _has_control_chars(remote_url) or remote_name.startswith("-"):
        findings.append(
            f"[SECURITY:invalid_remote_arg] Malformed remote arguments remote_name={remote_name!r}, remote_url={remote_url!r}."
        )
        return findings, True, ""

    push_locked, expected_url, expected_author = _resolve_push_policy(repo_root, compartment, policy)
    if push_locked:
        findings.append(
            f"[REMOTE:{compartment}_locked] Pushing '{repo_name}' to '{remote_url}' is LOCKED by compartment policy."
        )
        return findings, True, expected_author

    if expected_url and remote_url != expected_url:
        findings.append(
            f"[REMOTE:url_mismatch] Remote '{remote_name}' URL '{remote_url}' is forbidden for '{repo_name}' "
            f"(expected exact '{expected_url}')."
        )
    return findings, False, expected_author


def _check_commit_identities(repo_root: Path, commit_range_args: list[str], expected_author: str) -> list[str]:
    if not expected_author or not commit_range_args:
        return []
    findings: list[str] = []
    log_out = subprocess.check_output(
        ["git", "-C", str(repo_root), "log", *commit_range_args, "--format=%h%x09%ae%x09%ce"],
        stdin=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    ).splitlines()
    for line in log_out:
        if not line.strip():
            continue
        fields = line.split("\t")
        sha = fields[0].strip()
        ae = fields[1].strip() if len(fields) >= 2 else ""
        ce = fields[2].strip() if len(fields) >= 3 else ""
        if ae != expected_author:
            findings.append(
                f"[AUTHOR:identity_mismatch] Outgoing commit {sha} has author '{ae}' "
                f"(expected '{expected_author}')."
            )
        if ce != expected_author:
            findings.append(
                f"[COMMITTER:identity_mismatch] Outgoing commit {sha} has committer '{ce}' "
                f"(expected '{expected_author}')."
            )
    return findings


def verify_remote_and_author_for_push(
    repo_root: Path,
    compartment: str,
    remote_name: str,
    remote_url: str,
    commit_range_args: list[str],
    policy: BoundaryPolicy,
) -> list[str]:
    findings, is_locked, expected_author = _check_static_remote_policy(
        repo_root, compartment, remote_name, remote_url, policy
    )
    if is_locked:
        return findings
    findings.extend(_check_commit_identities(repo_root, commit_range_args, expected_author))
    return findings


def _git_object_type(repo_root: Path, oid: str) -> str | None:
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "cat-file", "-t", oid],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def _safe_unpushed_range_args(local_oid: str, remote_name: str) -> list[str]:
    """Build git rev-list args for new/non-ancestor refs without allowing glob wildcard bypasses."""
    if not remote_name or any(ch in remote_name for ch in ("*", "?", "[", "]", "/", ":")):
        return [local_oid]
    return [local_oid, "--not", f"--remotes={remote_name}"]


def audit_push_stdin(
    repo_root: Path,
    compartment: str,
    remote_name: str,
    remote_url: str,
    stdin_lines: Iterable[str],
    policy: BoundaryPolicy,
) -> list[str]:
    findings, is_locked, expected_author = _check_static_remote_policy(
        repo_root, compartment, remote_name, remote_url, policy
    )
    if is_locked:
        return findings

    parsed_refs: list[tuple[str, str, str, str]] = []
    for raw_line in stdin_lines:
        stripped = raw_line.strip()
        if not stripped:
            continue
        parts = stripped.split()
        if len(parts) != 4:
            findings.append(
                f"[SECURITY:malformed_push_ref] Expected 4 fields on pre-push stdin, got {len(parts)}: {stripped[:120]!r}"
            )
            continue
        local_ref, local_oid, remote_ref, remote_oid = parts
        if _has_control_chars(local_ref) or _has_control_chars(remote_ref):
            findings.append(
                f"[SECURITY:malformed_push_ref] Control character in push ref line: {stripped[:120]!r}"
            )
            continue
        if not _is_valid_oid(local_oid) or not _is_valid_oid(remote_oid):
            findings.append(
                f"[SECURITY:malformed_push_ref] Invalid git object ID in push ref line: local={local_oid!r}, remote={remote_oid!r}"
            )
            continue
        if _is_zero_oid(local_oid):
            continue
        parsed_refs.append((local_ref, local_oid.lower(), remote_ref, remote_oid.lower()))

    scanned_filenames: set[str] = set()
    scanned_symlinks: set[tuple[str, str]] = set()
    scanned_blobs: set[tuple[str, str]] = set()
    scanned_tag_oids: set[str] = set()

    for local_ref, local_oid, _remote_ref, remote_oid in parsed_refs:
        raw_type = _git_object_type(repo_root, local_oid)
        if raw_type is None:
            findings.append(f"[SECURITY:invalid_push_object] Local git object '{local_oid}' could not be resolved.")
            continue

        peeled_oid = local_oid
        peeled_type = raw_type
        if raw_type == "tag":
            if local_oid not in scanned_tag_oids:
                scanned_tag_oids.add(local_oid)
                tag_raw = subprocess.check_output(
                    ["git", "-C", str(repo_root), "cat-file", "-p", local_oid],
                    stdin=subprocess.DEVNULL,
                    timeout=15,
                )
                findings.extend(scan_raw_bytes_complete(f"tag:{local_ref}", tag_raw, compartment, policy))
                if expected_author:
                    header_block = tag_raw.split(b"\n\n", 1)[0].decode("utf-8", errors="replace")
                    m_tagger = _TAGGER_EMAIL_RE.search(header_block)
                    if m_tagger and m_tagger.group(1).strip() != expected_author:
                        findings.append(
                            f"[TAGGER:identity_mismatch] Annotated tag '{local_ref}' ({local_oid[:12]}) has tagger "
                            f"'{m_tagger.group(1).strip()}' (expected '{expected_author}')."
                        )
            peel_proc = subprocess.run(
                ["git", "-C", str(repo_root), "rev-parse", f"{local_oid}^{{}}"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
            )
            if peel_proc.returncode != 0 or not _is_valid_oid(peel_proc.stdout.strip()):
                findings.append(f"[SECURITY:invalid_push_object] Could not peel annotated tag '{local_oid}'.")
                continue
            peeled_oid = peel_proc.stdout.strip().lower()
            peeled_type = _git_object_type(repo_root, peeled_oid) or ""

        if peeled_type == "blob":
            pair = (peeled_oid, local_ref)
            if pair not in scanned_blobs:
                scanned_blobs.add(pair)
                findings.extend(_scan_git_blob_oids(repo_root, {peeled_oid: [local_ref]}, compartment, policy))
            continue

        if peeled_type == "tree":
            sym_findings, tree_blob_oids, tree_files = scan_git_tree_entries_with_paths(repo_root, peeled_oid)
            new_names = [f for f in tree_files if f not in scanned_filenames]
            scanned_filenames.update(new_names)
            findings.extend(scan_filenames(new_names, compartment, policy))
            findings.extend(sym_findings)
            oid_to_rels: dict[str, list[str]] = {}
            for rel, oid in tree_blob_oids.items():
                pair = (oid, rel)
                if pair not in scanned_blobs:
                    scanned_blobs.add(pair)
                    oid_to_rels.setdefault(oid, []).append(rel)
            findings.extend(_scan_git_blob_oids(repo_root, oid_to_rels, compartment, policy))
            continue

        if peeled_type != "commit":
            findings.append(
                f"[SECURITY:unsupported_git_object_type] Unsupported pushed object type '{peeled_type}' for '{local_oid}'."
            )
            continue

        is_anc = False
        if not _is_zero_oid(remote_oid):
            rc = subprocess.run(
                ["git", "-C", str(repo_root), "merge-base", "--is-ancestor", remote_oid, peeled_oid],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=15,
            ).returncode
            is_anc = rc == 0

        if _is_zero_oid(remote_oid) or not is_anc:
            range_args = _safe_unpushed_range_args(peeled_oid, remote_name)
        else:
            range_args = [f"{remote_oid}..{peeled_oid}"]

        findings.extend(_check_commit_identities(repo_root, range_args, expected_author))

        # 1. Tip tree audit (filenames + symlinks at pushed HEAD)
        sym_findings, _tip_blob_oids, tree_files = scan_git_tree_entries_with_paths(repo_root, peeled_oid)
        new_tip_names = [f for f in tree_files if f not in scanned_filenames]
        scanned_filenames.update(new_tip_names)
        findings.extend(scan_filenames(new_tip_names, compartment, policy))
        findings.extend(sym_findings)

        # 2. Historical commit-range raw audit (catches deleted/overwritten blobs, filenames, symlinks & evil merges)
        raw_history = subprocess.check_output(
            [
                "git",
                "-C",
                str(repo_root),
                "log",
                "--raw",
                "--root",
                "--cc",
                "--no-abbrev",
                "-z",
                "--diff-filter=ACMR",
                "--pretty=format:",
                *range_args,
            ],
            stdin=subprocess.DEVNULL,
            timeout=60,
        ).decode("utf-8", errors="surrogateescape")
        hist_entries = _parse_git_raw_z(raw_history)

        hist_new_names: list[str] = []
        hist_symlinks: dict[str, list[str]] = {}
        hist_blobs: list[tuple[str, str]] = []
        for dst_mode, dst_oid, rel_path in hist_entries:
            if rel_path not in scanned_filenames:
                scanned_filenames.add(rel_path)
                hist_new_names.append(rel_path)
            if dst_mode == "120000":
                pair = (dst_oid, rel_path)
                if pair not in scanned_symlinks:
                    scanned_symlinks.add(pair)
                    hist_symlinks.setdefault(dst_oid, []).append(rel_path)
            elif dst_mode.startswith("100"):
                hist_blobs.append((dst_oid, rel_path))

        if hist_new_names:
            findings.extend(scan_filenames(hist_new_names, compartment, policy))
        if hist_symlinks:
            findings.extend(_read_git_symlink_targets(repo_root, hist_symlinks))

        # 3. Unified + combined merge diff audit (--no-ext-diff --no-textconv --full-index)
        diff_txt = subprocess.check_output(
            [
                "git",
                "-C",
                str(repo_root),
                "-c",
                "core.quotePath=false",
                "log",
                "-p",
                "--root",
                "--cc",
                "-U0",
                "--full-index",
                "--no-ext-diff",
                "--no-textconv",
                "--pretty=format:",
                *range_args,
            ],
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        added_lines, diff_seen_oids = parse_unified_diff_with_oids(diff_txt)
        grouped: dict[str, list[tuple[int, str]]] = {}
        for fpath, lineno, content in added_lines:
            grouped.setdefault(fpath, []).append((lineno, content))
        for fpath, entries in grouped.items():
            findings.extend(scan_text_lines(fpath, entries, compartment, policy))

        # 4. Scan EVERY historical blob OID not text-diffed (binary/UTF-16/NUL-poisoned/ZIP/overwritten/deleted)
        oid_to_rels_hist: dict[str, list[str]] = {}
        for dst_oid, rel_path in hist_blobs:
            is_zip = rel_path.lower().endswith(ZIP_INSPECT_EXTS)
            if not is_zip and dst_oid in diff_seen_oids:
                continue
            pair = (dst_oid, rel_path)
            if pair in scanned_blobs:
                continue
            scanned_blobs.add(pair)
            oid_to_rels_hist.setdefault(dst_oid, []).append(rel_path)
        findings.extend(_scan_git_blob_oids(repo_root, oid_to_rels_hist, compartment, policy))

    return findings


def _rg_prefilter_eligible(compartment: str, policy: BoundaryPolicy) -> str | None:
    """Return ripgrep binary path iff fast rg prefilter can safely run for this compartment/policy."""
    if policy.active_forbidden_hashes(compartment):
        return None
    if policy.extra_content_rules(compartment):
        return None
    import shutil

    return shutil.which("rg")


def _rg_prefilter_utf8_files(
    repo_root: Path,
    rel_paths: list[str],
    compartment: str,
    policy: BoundaryPolicy,
    rg_bin: str,
) -> set[str] | None:
    if len(rel_paths) < 16:
        return None

    rg_patterns: list[str] = [
        r"GOCSPX-[A-Za-z0-9_-]{12,}",
        r"1//[0-9A-Za-z_-]{25,}",
        r"ya29\.[A-Za-z0-9._-]{25,}",
        r"AIza[0-9A-Za-z_-]{35}",
        r'"(refresh_token|client_secret)"\s*:\s*"[A-Za-z0-9._/-]{12,}"',
        r"(gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})",
        r"glpat-[A-Za-z0-9._-]{20,}",
        r"npm_[A-Za-z0-9]{24,}",
        r"pypi-AgEIcHlwaS5vcmc[A-Za-z0-9_-]{16,}",
        r"sk-(proj-|ant-)?[A-Za-z0-9_-]{24,}",
        r"AKIA[0-9A-Z]{16}",
        r"xox[baprs]-[0-9A-Za-z-]{16,}",
        r"https://(hooks\.slack\.com/services/[A-Za-z0-9/_-]+|(discord\.com|discordapp\.com)/api/webhooks/[0-9]+/[A-Za-z0-9._-]+)",
        r"-----BEGIN ([A-Z0-9 ]+ )?PRIVATE KEY-----",
        r"[\x{202A}-\x{202E}\x{2066}-\x{2069}\x{E0000}-\x{E007F}]",
    ]
    if policy.should_block_os_user_paths(compartment):
        rg_patterns.extend(
            [
                r"/(home|Users)/[A-Za-z0-9._-]+",
                r"(?i)[A-Za-z]:\\+Users\\+[A-Za-z0-9._-]+",
            ]
        )
    if policy.should_block_affiliate_params(compartment):
        rg_patterns.append(r"(?i)(affp|dt_id|aff_id|affiliate_id)=[A-Za-z0-9_-]+")

    pat_args: list[str] = []
    for pat in rg_patterns:
        pat_args.extend(("-e", pat))

    flagged: set[str] = set()
    chunk_size = 512
    for idx in range(0, len(rel_paths), chunk_size):
        chunk = rel_paths[idx : idx + chunk_size]
        try:
            proc = subprocess.run(
                [
                    rg_bin,
                    "--files-with-matches",
                    "--no-messages",
                    "--no-ignore",
                    "--hidden",
                    "--text",
                    "--color=never",
                    "-0",
                    *pat_args,
                    "--",
                    *chunk,
                ],
                cwd=str(repo_root),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=30,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if proc.returncode not in (0, 1):
            return None
        if proc.stdout:
            out_str = proc.stdout.decode("utf-8", errors="surrogateescape")
            for hit in out_str.split("\x00"):
                if hit:
                    flagged.add(normalize_relpath(hit))
    return flagged


def _iter_non_git_worktree_files(repo_root: Path) -> list[str]:
    files: list[str] = []
    for dirpath, dirnames, filenames in os.walk(str(repo_root), followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        base = Path(dirpath)
        for fn in sorted(filenames):
            p = base / fn
            if p.is_file() or p.is_symlink():
                files.append(p.relative_to(repo_root).as_posix())
    return files


def audit_worktree(repo_root: Path, compartment: str, policy: BoundaryPolicy) -> list[str]:
    findings: list[str] = []
    if (repo_root / ".git").exists():
        raw_ls = subprocess.check_output(
            ["git", "-C", str(repo_root), "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            stdin=subprocess.DEVNULL,
            timeout=30,
        ).decode("utf-8", errors="surrogateescape")
        raw_files = [f for f in raw_ls.split("\x00") if f]
    else:
        raw_files = _iter_non_git_worktree_files(repo_root)

    existing_files = [f for f in raw_files if (repo_root / f).is_symlink() or (repo_root / f).exists()]
    findings.extend(scan_filenames(existing_files, compartment, policy))

    rg_bin = _rg_prefilter_eligible(compartment, policy)
    use_rg_two_phase = rg_bin is not None and len(existing_files) >= 16
    plain_utf8_candidates: list[tuple[str, Path, bytes]] = []

    for rel in existing_files:
        full = repo_root / rel
        if full.is_symlink():
            target = os.readlink(full)
            err = check_symlink_escape(rel, target)
            if err:
                findings.append(err)
            continue
        if not full.is_file():
            continue
        if rel.lower().endswith(ZIP_INSPECT_EXTS):
            findings.extend(scan_zip_container_source(rel, full, compartment, policy))
            continue
        try:
            st_size = full.stat().st_size
            if not use_rg_two_phase:
                if st_size > MAX_FULL_SCAN_BYTES:
                    with full.open("rb") as fh:
                        head = fh.read(8192)
                        if detect_text_encoding(head)[0] is None:
                            continue
                        raw_bytes = head + fh.read()
                else:
                    raw_bytes = full.read_bytes()
                findings.extend(scan_raw_bytes_complete(rel, raw_bytes, compartment, policy))
                continue

            with full.open("rb") as fh:
                head = fh.read(8192)
                enc_name, _bom = detect_text_encoding(head)
                if enc_name is None:
                    continue
                if st_size > MAX_FULL_SCAN_BYTES or enc_name != "utf-8" or b"\x00" in head:
                    raw_bytes = head + fh.read()
                    findings.extend(scan_raw_bytes_complete(rel, raw_bytes, compartment, policy))
                else:
                    plain_utf8_candidates.append((rel, full, head))
        except OSError as exc:
            findings.append(f"[IO_ERROR] Failed reading {rel}: {exc}")
            continue

    if plain_utf8_candidates:
        assert rg_bin is not None
        flagged_utf8 = _rg_prefilter_utf8_files(
            repo_root,
            [normalize_relpath(rel) for rel, _, _ in plain_utf8_candidates],
            compartment,
            policy,
            rg_bin,
        )
        for rel, full, head in plain_utf8_candidates:
            norm_rel = normalize_relpath(rel)
            if flagged_utf8 is not None and norm_rel not in flagged_utf8:
                continue
            try:
                with full.open("rb") as fh:
                    fh.seek(len(head))
                    raw_bytes = head + fh.read()
            except OSError as exc:
                findings.append(f"[IO_ERROR] Failed reading {rel}: {exc}")
                continue
            findings.extend(scan_raw_bytes_complete(rel, raw_bytes, compartment, policy))
    return findings


def main(argv: list[str] | None = None) -> int:
    import argparse
    import json

    from homunculus.shell import ensure_utf8_stdio

    ensure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Homunculus Declarative Data-Boundary, Decontamination & Credential Safety Scanner"
    )
    parser.add_argument("repo_pos", nargs="?", default=None, help="Optional positional repository directory")
    parser.add_argument("--repo", help="Target repository directory")
    parser.add_argument("--config", help="Optional JSON boundary configuration file (homunculus_safety.json)")
    parser.add_argument("--compartment", help="Explicit compartment override (e.g. private, public, cleanroom, homunculus)")
    parser.add_argument("--staged", action="store_true", help="Scan git staged index (pre-commit mode)")
    parser.add_argument("--push-stdin", action="store_true", help="Scan git pre-push refs from stdin")
    parser.add_argument("--remote-name", default="origin", help="Remote name for --push-stdin")
    parser.add_argument("--remote-url", default="", help="Remote URL for --push-stdin")
    parser.add_argument("--worktree", action="store_true", help="Scan tracked + untracked non-ignored files")
    parser.add_argument("--all-in-root", help="Audit all git repositories under the specified parent directory")
    args = parser.parse_args(argv)

    raw_repo_arg = args.repo or args.repo_pos
    target_repo = (
        Path(raw_repo_arg).expanduser().resolve()
        if raw_repo_arg
        else (Path(args.all_in_root).expanduser().resolve() if args.all_in_root else None)
    )

    try:
        policy = load_boundary_policy(args.config, repo_root=target_repo)

        if args.all_in_root:
            parent_root = Path(args.all_in_root).expanduser().resolve()
            repos = sorted(p for p in list(parent_root.iterdir()) if p.is_dir() and (p / ".git").exists())
            if not repos:
                print(f"[ERROR] No git repositories found in {parent_root}", file=sys.stderr)
                return 2
            total_findings = 0
            for r in repos:
                comp = policy.classify_compartment(r, args.compartment)
                f = audit_worktree(r, comp, policy)
                status = "PASS" if not f else f"FAIL ({len(f)})"
                print(f"[{status}] {r.name} (compartment={comp})")
                for item in f:
                    print(f"  {item}", file=sys.stderr)
                total_findings += len(f)
            return 1 if total_findings else 0

        if target_repo is None:
            parser.error("--repo is required unless --all-in-root is passed.")

        compartment = policy.classify_compartment(target_repo, args.compartment)

        if args.staged:
            findings = audit_staged(target_repo, compartment, policy)
        elif args.push_stdin:
            findings = audit_push_stdin(target_repo, compartment, args.remote_name, args.remote_url, sys.stdin, policy)
        elif args.worktree:
            findings = audit_worktree(target_repo, compartment, policy)
            if not findings:
                print(f"[PASS] BOUNDARY_CLEAN | repo={target_repo.name} | compartment={compartment}")
        else:
            parser.error("Specify one of --staged, --push-stdin, --worktree, or --all-in-root.")
    except (
        FileNotFoundError,
        OSError,
        ValueError,
        EOFError,
        json.JSONDecodeError,
        re.error,
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
    ) as exc:
        print(f"[SECURITY / BOUNDARY ERROR] Fail-closed abort: {exc}", file=sys.stderr)
        return 1

    if findings:
        print(
            f"[SECURITY / BOUNDARY BLOCKED] {len(findings)} violation(s) in {target_repo.name} (compartment={compartment}):",
            file=sys.stderr,
        )
        for item in findings:
            print(f"  - {item}", file=sys.stderr)
        return 1

    return 0
