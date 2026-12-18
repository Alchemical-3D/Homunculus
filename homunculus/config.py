"""Configuration, workspace discovery, and modular pack registry for Homunculus v2."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from homunculus import PACKAGE_NAME, __version__

CONFIG_FILENAME = ".homunculus.json"
MANIFEST_FILENAME = ".homunculus-manifest.json"

VALID_PACKS: tuple[str, ...] = ("core", "studio", "hardware", "learning", "voice")

PACK_SKILLS: dict[str, tuple[str, ...]] = {
    "core": (
        "project-memory",
        "session-handoff",
        "claim-verification",
        "pre-commit-gate",
        "engineering-sandbox",
        "subagent-orchestrator",
        "skill-architect",
        "problem-solve",
    ),
    "studio": (
        "doc-and-card-studio",
        "visual-studio",
    ),
    "hardware": (
        "hardware-cad-inspector",
    ),
    "learning": (
        "teach-me",
    ),
    "voice": (
        "author-voice-cadence",
    ),
}

DEFAULT_EMBEDDINGS_CONFIG: dict[str, Any] = {
    "enabled": False,
    "endpoint": "http://127.0.0.1:1234/v1/embeddings",
    "model": "text-embedding-nomic-embed-text-v1.5",
    "timeout_s": 5.0,
}


def resolve_runtime_root() -> Path:
    """Return the canonical directory containing the active homunculus package."""
    return Path(__file__).resolve().parent.parent


def parse_packs(packs_arg: str | list[str] | None) -> list[str]:
    """Normalize and validate a pack list, always including 'core' first."""
    if not packs_arg:
        return ["core"]
    if isinstance(packs_arg, str):
        raw = [item.strip().lower() for item in packs_arg.split(",") if item.strip()]
    else:
        raw = [str(item).strip().lower() for item in packs_arg if str(item).strip()]
    if "all" in raw:
        return list(VALID_PACKS)
    unknown = [p for p in raw if p not in VALID_PACKS]
    if unknown:
        raise ValueError(f"Unknown Homunculus pack(s): {', '.join(unknown)}. Valid: {', '.join(VALID_PACKS)}, all")
    ordered = ["core"]
    for p in VALID_PACKS:
        if p in raw and p not in ordered:
            ordered.append(p)
    return ordered


def safe_cwd(fallback: Path | None = None) -> Path | None:
    """Return resolved Path.cwd() if accessible, else fallback (never raises on unlinked CWD)."""
    try:
        return Path.cwd().expanduser().resolve()
    except OSError:
        if fallback is not None:
            try:
                return Path(fallback).expanduser().resolve()
            except OSError:
                return None
        return None


def _safe_resolve_dir(start_dir: Path | None) -> Path | None:
    if start_dir is None:
        return safe_cwd()
    try:
        return Path(start_dir).expanduser().resolve()
    except OSError:
        return safe_cwd()


def discover_config_path(start_dir: Path | None = None) -> Path | None:
    """Walk upward from start_dir (or HOMUNCULUS_CONFIG env) to locate .homunculus.json."""
    env_cfg = os.environ.get("HOMUNCULUS_CONFIG")
    if env_cfg:
        try:
            candidate = Path(env_cfg).expanduser().resolve()
        except OSError:
            candidate = None
        if candidate is not None and candidate.is_file():
            return candidate
    current = _safe_resolve_dir(start_dir)
    if current is None:
        return None
    if current.is_file():
        current = current.parent
    for parent in (current, *current.parents):
        candidate = parent / CONFIG_FILENAME
        if candidate.is_file():
            return candidate
    return None


def load_config(start_dir: Path | None = None) -> tuple[dict[str, Any], Path | None]:
    """Load .homunculus.json if present; returns (config_dict, config_path)."""
    cfg_path = discover_config_path(start_dir)
    if not cfg_path:
        return {}, None
    try:
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data, cfg_path
    except (OSError, json.JSONDecodeError):
        pass
    return {}, cfg_path


def resolve_memory_root(start_dir: Path | None = None) -> Path | None:
    """Resolve the dynamic <memory_root> directory if configured or present."""
    env_mem = os.environ.get("HOMUNCULUS_MEMORY_ROOT")
    if env_mem:
        return Path(env_mem).expanduser().resolve()
    cfg, cfg_path = load_config(start_dir)
    mem_dir = cfg.get("memory_dir")
    if isinstance(mem_dir, str) and mem_dir.strip():
        p = Path(mem_dir).expanduser()
        if p.is_absolute():
            return p.resolve()
        base = cfg_path.parent if cfg_path else _safe_resolve_dir(start_dir)
        if base is not None:
            return (base / p).resolve()
    base = _safe_resolve_dir(start_dir)
    if base is not None:
        local_default = base / "memory"
        if local_default.is_dir():
            return local_default
    return None


def load_install_manifest(runtime_root: Path | None = None) -> dict[str, Any]:
    """Read .homunculus-manifest.json from the active runtime root if installed."""
    root = (runtime_root or resolve_runtime_root()).resolve()
    manifest_path = root / MANIFEST_FILENAME
    if not manifest_path.is_file():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def get_runtime_status(cwd: Path | None = None) -> dict[str, Any]:
    """Collect fast, read-only runtime status for SessionStart banner and CLI status."""
    runtime_root = resolve_runtime_root()
    manifest = load_install_manifest(runtime_root)
    installed_root_env = os.environ.get("HOMUNCULUS_INSTALLED_ROOT")
    installed_root = (
        Path(installed_root_env).expanduser().resolve()
        if installed_root_env
        else (Path(manifest["installed_root"]).resolve() if manifest.get("installed_root") else None)
    )
    if not manifest and installed_root is not None:
        manifest = load_install_manifest(installed_root)
    cfg, cfg_path = load_config(cwd)
    memory_root = resolve_memory_root(cwd)
    packs = manifest.get("packs") or ["core"]
    dev_mode = bool(manifest.get("dev_mode", False))
    core_guard_on = bool(installed_root and not dev_mode)
    embed_cfg = cfg.get("embeddings") if isinstance(cfg.get("embeddings"), dict) else {}
    embeddings_enabled = bool(embed_cfg.get("enabled", False))
    return {
        "package": PACKAGE_NAME,
        "version": __version__,
        "runtime_root": str(runtime_root),
        "installed_root": str(installed_root) if installed_root else None,
        "dev_mode": dev_mode,
        "core_guard": "ON" if core_guard_on else "OFF",
        "packs": packs,
        "config_path": str(cfg_path) if cfg_path else None,
        "memory_root": str(memory_root) if memory_root else None,
        "memory_exists": bool(memory_root and memory_root.is_dir()),
        "memory_mode": cfg.get("memory_mode", "headless"),
        "embeddings_enabled": embeddings_enabled,
    }


def resolve_workspace_config(
    homunculus_root: str | Path | None = None,
    workspace: str | Path | None = None,
    workspace_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Resolve workspace, memory_root, study_briefs_root, and config dictionary for pack scripts."""
    raw_ws = workspace if workspace is not None else workspace_dir
    start = Path(raw_ws).expanduser() if raw_ws else (safe_cwd(fallback=Path.home()) or Path.home())
    cfg, cfg_path = load_config(start)
    mem_root = resolve_memory_root(start)
    base_dir = cfg_path.parent if cfg_path else start.resolve()
    briefs_dir_cfg = str(cfg.get("study_briefs_dir") or "").strip()
    if briefs_dir_cfg:
        bp = Path(briefs_dir_cfg).expanduser()
        study_briefs_root = str(bp.resolve() if bp.is_absolute() else (base_dir / bp).resolve())
    elif mem_root is not None:
        study_briefs_root = str((mem_root.parent / "study_briefs").resolve())
    else:
        study_briefs_root = str((base_dir / "study_briefs").resolve())
    return {
        "homunculus_root": str(Path(homunculus_root).resolve() if homunculus_root else resolve_runtime_root()),
        "workspace_root": str(base_dir),
        "memory_root": str(mem_root) if mem_root else "",
        "study_briefs_root": study_briefs_root,
        "memory_mode": cfg.get("memory_mode", "headless"),
        "config": cfg,
    }
