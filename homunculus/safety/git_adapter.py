"""Git index, push-range, single-pass worktree boundary auditor, and CLI entrypoint."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

from homunculus.safety.decoder import detect_text_encoding
from homunculus.safety.policy import (
    BoundaryPolicy,
    MAX_FULL_SCAN_BYTES,
    ZERO_OID,
    ZIP_INSPECT_EXTS,
    load_boundary_policy,
)
from homunculus.safety.scanner import (
    check_symlink_escape,
    parse_unified_diff_added_lines,
    scan_filenames,
    scan_raw_bytes_complete,
    scan_text_lines,
    scan_zip_container_source,
)


def scan_git_tree_entries_with_paths(
    repo_root: Path, treeish_or_index: str | None
) -> tuple[list[str], dict[str, str], list[str]]:
    """Inspect index or tree via NUL-delimited (-z) output; return (symlink_findings, mode100_oid_map, all_rel_paths)."""
    findings: list[str] = []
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
            mode, oid = parts[0], parts[1]
            if mode == "120000":
                target = subprocess.check_output(
                    ["git", "-C", str(repo_root), "cat-file", "-p", oid],
                    stdin=subprocess.DEVNULL,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=10,
                ).strip()
                err = check_symlink_escape(rel_path, target)
                if err:
                    findings.append(err)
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
            mode, oid = parts[0], parts[2]
            if mode == "120000":
                target = subprocess.check_output(
                    ["git", "-C", str(repo_root), "cat-file", "-p", oid],
                    stdin=subprocess.DEVNULL,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=10,
                ).strip()
                err = check_symlink_escape(rel_path, target)
                if err:
                    findings.append(err)
            elif mode.startswith("100"):
                blob_oids[rel_path] = oid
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
) -> list[str]:
    """Scan UTF-16/UTF-32 and Office/CAD ZIP blobs that git diff treated as binary via batched `git cat-file --batch`."""
    oid_to_rels: dict[str, list[str]] = {}
    ordered_oids: list[str] = []
    for rel in candidate_paths:
        if rel in diff_seen_paths:
            continue
        oid = blob_oids.get(rel)
        if not oid:
            continue
        if oid not in oid_to_rels:
            oid_to_rels[oid] = []
            ordered_oids.append(oid)
        oid_to_rels[oid].append(rel)

    if not ordered_oids:
        return []

    findings: list[str] = []
    proc = subprocess.Popen(
        ["git", "-C", str(repo_root), "cat-file", "--batch"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.stdin is not None and proc.stdout is not None and proc.stderr is not None
    try:
        proc.stdin.write(("".join(f"{oid}\n" for oid in ordered_oids)).encode("utf-8"))
        proc.stdin.close()
        for oid in ordered_oids:
            header_raw = proc.stdout.readline()
            if not header_raw:
                raise subprocess.CalledProcessError(1, "git cat-file --batch", output=b"", stderr=proc.stderr.read())
            header = header_raw.decode("utf-8", errors="replace").strip()
            parts = header.split()
            if len(parts) >= 2 and parts[1] == "missing":
                continue
            if len(parts) < 3:
                raise ValueError(f"Unexpected `git cat-file --batch` header: {header!r}")
            blob_size = int(parts[2])
            raw_blob = proc.stdout.read(blob_size)
            if len(raw_blob) != blob_size:
                raise EOFError(f"Truncated blob payload for {oid} (expected {blob_size}, got {len(raw_blob)}).")
            proc.stdout.read(1)
            for rel in oid_to_rels[oid]:
                findings.extend(scan_raw_bytes_complete(rel, raw_blob, compartment, policy))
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
            proc.wait()
    return findings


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
        ["git", "-C", str(repo_root), "-c", "core.quotePath=false", "diff", "--cached", "-U0", "--diff-filter=ACMR"],
        stdin=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    grouped: dict[str, list[tuple[int, str]]] = {}
    for fpath, lineno, content in parse_unified_diff_added_lines(diff_txt):
        grouped.setdefault(fpath, []).append((lineno, content))
    for fpath, entries in grouped.items():
        findings.extend(scan_text_lines(fpath, entries, compartment, policy))
    findings.extend(
        scan_git_binary_flagged_blobs(repo_root, staged_files, set(grouped.keys()), blob_oids, compartment, policy)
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
    findings: list[str] = []
    repo_name = repo_root.resolve().name
    comp_cfg = policy.compartments.get(compartment, {})

    push_locked = bool(comp_cfg.get("push_locked", compartment == "homunculus"))
    if push_locked:
        findings.append(
            f"[REMOTE:{compartment}_locked] Pushing '{repo_name}' to '{remote_url}' is LOCKED by compartment policy."
        )
        return findings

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

    if expected_url and remote_url != expected_url:
        findings.append(
            f"[REMOTE:url_mismatch] Remote '{remote_name}' URL '{remote_url}' is forbidden for '{repo_name}' "
            f"(expected exact '{expected_url}')."
        )

    if expected_author and commit_range_args:
        log_out = subprocess.check_output(
            ["git", "-C", str(repo_root), "log", *commit_range_args, "--format=%h %ae"],
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        ).splitlines()
        for line in log_out:
            if not line.strip():
                continue
            sha, ae = line.split(" ", 1)
            if ae.strip() != expected_author:
                findings.append(
                    f"[AUTHOR:identity_mismatch] Outgoing commit {sha} has author '{ae.strip()}' "
                    f"(expected '{expected_author}')."
                )
    return findings


def audit_push_stdin(
    repo_root: Path,
    compartment: str,
    remote_name: str,
    remote_url: str,
    stdin_lines: Iterable[str],
    policy: BoundaryPolicy,
) -> list[str]:
    findings: list[str] = []
    saw_ref = False
    for line in stdin_lines:
        parts = line.strip().split()
        if len(parts) != 4:
            continue
        _local_ref, local_oid, _remote_ref, remote_oid = parts
        if local_oid == ZERO_OID:
            continue
        saw_ref = True

        is_anc = False
        if remote_oid != ZERO_OID:
            rc = subprocess.run(
                ["git", "-C", str(repo_root), "merge-base", "--is-ancestor", remote_oid, local_oid],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=15,
            ).returncode
            is_anc = rc == 0

        if remote_oid == ZERO_OID or not is_anc:
            range_args = [local_oid, "--not", f"--remotes={remote_name}"]
        else:
            range_args = [f"{remote_oid}..{local_oid}"]

        rf = verify_remote_and_author_for_push(repo_root, compartment, remote_name, remote_url, range_args, policy)
        findings.extend(rf)
        if any("_locked]" in item for item in rf):
            continue

        sym_findings, blob_oids, tree_files = scan_git_tree_entries_with_paths(repo_root, local_oid)
        findings.extend(scan_filenames(tree_files, compartment, policy))
        findings.extend(sym_findings)

        raw_changed_names = subprocess.check_output(
            ["git", "-C", str(repo_root), "log", "--name-only", "-z", "--pretty=format:", *range_args],
            stdin=subprocess.DEVNULL,
            timeout=30,
        ).decode("utf-8", errors="surrogateescape")
        changed_files = [f for f in raw_changed_names.split("\x00") if f.strip()]

        diff_txt = subprocess.check_output(
            ["git", "-C", str(repo_root), "-c", "core.quotePath=false", "log", "-p", "-U0", *range_args],
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        grouped: dict[str, list[tuple[int, str]]] = {}
        for fpath, lineno, content in parse_unified_diff_added_lines(diff_txt):
            grouped.setdefault(fpath, []).append((lineno, content))
        for fpath, entries in grouped.items():
            findings.extend(scan_text_lines(fpath, entries, compartment, policy))
        findings.extend(
            scan_git_binary_flagged_blobs(repo_root, changed_files, set(grouped.keys()), blob_oids, compartment, policy)
        )

    if not saw_ref:
        findings.extend(verify_remote_and_author_for_push(repo_root, compartment, remote_name, remote_url, [], policy))
    return findings


def _rg_prefilter_eligible(compartment: str, policy: BoundaryPolicy) -> str | None:
    """Return ripgrep binary path iff fast rg prefilter can safely run for this compartment/policy."""
    if policy.active_forbidden_hashes(compartment):
        return None
    if policy.extra_content_rules(compartment):
        return None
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
                    flagged.add(hit.replace("\\", "/").lstrip("./"))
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
            if not use_rg_two_phase:
                # Single-pass read when rg prefilter is ineligible (e.g. cleanroom/homunculus hashes active).
                raw_bytes = full.read_bytes()
                findings.extend(scan_raw_bytes_complete(rel, raw_bytes, compartment, policy))
                continue

            st_size = full.stat().st_size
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
            [rel.replace("\\", "/").lstrip("./") for rel, _, _ in plain_utf8_candidates],
            compartment,
            policy,
            rg_bin,
        )
        for rel, full, head in plain_utf8_candidates:
            norm_rel = rel.replace("\\", "/").lstrip("./")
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

    if findings:
        print(
            f"[SECURITY / BOUNDARY BLOCKED] {len(findings)} violation(s) in {target_repo.name} (compartment={compartment}):",
            file=sys.stderr,
        )
        for item in findings:
            print(f"  - {item}", file=sys.stderr)
        return 1

    return 0
