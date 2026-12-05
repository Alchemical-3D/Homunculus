"""Clean, thread-safe facade around Homunculus data-boundary & credential scanner."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from homunculus._compat_paths import load_engine_module

_ENGINE_PATH = Path(__file__).resolve().parent / "_boundary_engine.py"
_BOUNDARY_LOCK = threading.RLock()


def _get_engine():
    return load_engine_module("homunculus._boundary_engine", _ENGINE_PATH)


def scan_worktree(
    repo: str | Path,
    *,
    safety_config: str | Path | None = None,
    compartment: str | None = None,
) -> dict[str, Any]:
    eng = _get_engine()
    repo_path = Path(repo).expanduser().resolve()
    cfg_arg = str(Path(safety_config).expanduser().resolve()) if safety_config else None
    with _BOUNDARY_LOCK:
        eng.load_boundary_config(cfg_arg, repo_root=repo_path)
        comp = eng.classify_compartment(repo_path, compartment)
        findings = eng.audit_worktree(repo_path, comp)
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
    eng = _get_engine()
    repo_path = Path(repo).expanduser().resolve()
    cfg_arg = str(Path(safety_config).expanduser().resolve()) if safety_config else None
    with _BOUNDARY_LOCK:
        eng.load_boundary_config(cfg_arg, repo_root=repo_path)
        comp = eng.classify_compartment(repo_path, compartment)
        findings = eng.audit_staged(repo_path, comp)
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
    eng = _get_engine()
    cfg_arg = str(Path(safety_config).expanduser().resolve()) if safety_config else None
    findings: list[str] = []
    scanned = 0
    with _BOUNDARY_LOCK:
        eng.load_boundary_config(cfg_arg)
        for raw in paths:
            p = Path(raw).expanduser().resolve()
            if p.is_file():
                scanned += 1
                findings.extend(eng.scan_raw_bytes_complete(p.name, p.read_bytes(), compartment))
            elif p.is_dir():
                for fp in sorted(p.rglob("*")):
                    if fp.is_file():
                        scanned += 1
                        rel = fp.relative_to(p).as_posix()
                        findings.extend(eng.scan_raw_bytes_complete(rel, fp.read_bytes(), compartment))
    return {
        "status": "ok" if not findings else "blocked",
        "exit_code": 0 if not findings else 1,
        "files_scanned": scanned,
        "compartment": compartment,
        "finding_count": len(findings),
        "findings": findings,
    }
