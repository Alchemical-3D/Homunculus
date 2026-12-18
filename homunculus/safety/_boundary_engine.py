"""Backward-compatibility shim for external host Git hook wrappers.

Preserves the External Host Compatibility Contract used by `templates/hooks/pre-push.sh`
and external `pre_push_engineering_guard.sh` callers that check for this file and invoke
`from homunculus.safety import _boundary_engine as eng; sys.exit(eng.main(sys.argv[1:]))`.
All core logic lives in `homunculus.safety.{policy, decoder, scanner, git_adapter}`.
"""

from __future__ import annotations

import sys
from collections.abc import Iterable
from pathlib import Path

from homunculus.safety.git_adapter import (
    audit_push_stdin as _audit_push_stdin,
    audit_staged as _audit_staged,
    audit_worktree as _audit_worktree,
    main,
)
from homunculus.safety.policy import BoundaryPolicy, load_boundary_policy
from homunculus.safety.scanner import check_symlink_escape, scan_raw_bytes_complete as _scan_raw_bytes_complete

POLICY: BoundaryPolicy = BoundaryPolicy()


def load_boundary_config(config_path: str | Path | None = None, repo_root: Path | None = None) -> None:
    global POLICY
    POLICY = load_boundary_policy(config_path, repo_root=repo_root)


def classify_compartment(repo_root: Path, override: str | None = None) -> str:
    return POLICY.classify_compartment(repo_root, override)


def audit_worktree(repo_root: Path, compartment: str) -> list[str]:
    return _audit_worktree(repo_root, compartment, POLICY)


def audit_staged(repo_root: Path, compartment: str) -> list[str]:
    return _audit_staged(repo_root, compartment, POLICY)


def audit_push_stdin(
    repo_root: Path,
    compartment: str,
    remote_name: str,
    remote_url: str,
    stdin_lines: Iterable[str],
) -> list[str]:
    return _audit_push_stdin(repo_root, compartment, remote_name, remote_url, stdin_lines, POLICY)


def scan_raw_bytes_complete(rel: str, raw_blob: bytes, compartment: str) -> list[str]:
    return _scan_raw_bytes_complete(rel, raw_blob, compartment, POLICY)


__all__ = [
    "POLICY",
    "audit_push_stdin",
    "audit_staged",
    "audit_worktree",
    "check_symlink_escape",
    "classify_compartment",
    "load_boundary_config",
    "main",
    "scan_raw_bytes_complete",
]

if __name__ == "__main__":
    sys.exit(main())
