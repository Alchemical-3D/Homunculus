"""Clean, lock-free thread-safe facade around Homunculus data-boundary & credential scanner."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from homunculus.safety.git_adapter import audit_staged, audit_worktree
from homunculus.safety.policy import load_boundary_policy
from homunculus.safety.scanner import scan_raw_bytes_complete


def scan_worktree(
    repo: str | Path,
    *,
    safety_config: str | Path | None = None,
    compartment: str | None = None,
) -> dict[str, Any]:
    repo_path = Path(repo).expanduser().resolve()
    cfg_arg = str(Path(safety_config).expanduser().resolve()) if safety_config else None
    policy = load_boundary_policy(cfg_arg, repo_root=repo_path)
    comp = policy.classify_compartment(repo_path, compartment)
    findings = audit_worktree(repo_path, comp, policy)
    return {
        "status": "ok" if not findings else "blocked",
        "exit_code": 0 if not findings else 1,
        "repo": str(repo_path),
        "compartment": comp,
        "finding_count": len(findings),
        "findings": findings,
    }


def scan_staged(
    repo: str | Path,
    *,
    safety_config: str | Path | None = None,
    compartment: str | None = None,
) -> dict[str, Any]:
    repo_path = Path(repo).expanduser().resolve()
    cfg_arg = str(Path(safety_config).expanduser().resolve()) if safety_config else None
    policy = load_boundary_policy(cfg_arg, repo_root=repo_path)
    comp = policy.classify_compartment(repo_path, compartment)
    findings = audit_staged(repo_path, comp, policy)
    return {
        "status": "ok" if not findings else "blocked",
        "exit_code": 0 if not findings else 1,
        "repo": str(repo_path),
        "compartment": comp,
        "finding_count": len(findings),
        "findings": findings,
    }


def scan_paths(
    paths: list[str | Path],
    *,
    safety_config: str | Path | None = None,
    compartment: str = "public",
) -> dict[str, Any]:
    cfg_arg = str(Path(safety_config).expanduser().resolve()) if safety_config else None
    policy = load_boundary_policy(cfg_arg)
    findings: list[str] = []
    scanned = 0
    for raw in paths:
        p = Path(raw).expanduser().resolve()
        if p.is_file():
            scanned += 1
            findings.extend(scan_raw_bytes_complete(p.name, p.read_bytes(), compartment, policy))
        elif p.is_dir():
            for dirpath, dirnames, filenames in os.walk(str(p), followlinks=False):
                dirnames[:] = sorted(d for d in dirnames if d != ".git")
                base = Path(dirpath)
                for fn in sorted(filenames):
                    fp = base / fn
                    if fp.is_file():
                        scanned += 1
                        rel = fp.relative_to(p).as_posix()
                        findings.extend(scan_raw_bytes_complete(rel, fp.read_bytes(), compartment, policy))
    return {
        "status": "ok" if not findings else "blocked",
        "exit_code": 0 if not findings else 1,
        "files_scanned": scanned,
        "compartment": compartment,
        "finding_count": len(findings),
        "findings": findings,
    }
