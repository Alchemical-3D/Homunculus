"""Configuration, workspace discovery, and modular pack registry for Homunculus v2."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from homunculus import PACKAGE_NAME, __version__

CONFIG_FILENAME = ".homunculus.json"
MANIFEST_FILENAME = ".homunculus-manifest.json"

VALID_PACKS: tuple[str, ...] = ("core", "memory", "studio", "hardware")

PACK_SKILLS: dict[str, tuple[str, ...]] = {
    "core": (
        "claim-verification",
        "pre-commit-gate",
        "engineering-sandbox",
        "problem-solve",
        "prompt-forge",
        "skill-architect",
    ),
    "memory": (
        "memory",
    ),
    "studio": (
        "visual-studio",
    ),
    "hardware": (
        "hardware-cad-inspector",
    ),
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


def active_packs(runtime_root: Path | None = None) -> list[str]:
    """Return active pack list from HOMUNCULUS_PACKS env override or installed manifest."""
    env_packs = (os.environ.get("HOMUNCULUS_PACKS") or "").strip()
    if env_packs:
        try:
            return parse_packs(env_packs)
        except ValueError:
            pass
    root = (runtime_root or resolve_runtime_root()).resolve()
    manifest = load_install_manifest(root)
    if not manifest:
        installed_env = os.environ.get("HOMUNCULUS_INSTALLED_ROOT")
        if installed_env:
            manifest = load_install_manifest(Path(installed_env).expanduser())
    raw = manifest.get("packs")
    if isinstance(raw, list) and raw:
        try:
            return parse_packs([str(p) for p in raw])
        except ValueError:
            pass
    return ["core"]


def is_memory_pack_enabled(runtime_root: Path | None = None) -> bool:
    """Return True iff the optional 'memory' pack is active and present on disk."""
    root = (runtime_root or resolve_runtime_root()).resolve()
    if not (root / "homunculus" / "memory" / "__init__.py").is_file():
        return False
    return "memory" in active_packs(root)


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
    _cfg, cfg_path = load_config(cwd)
    packs = manifest.get("packs") or ["core"]
    dev_mode = bool(manifest.get("dev_mode", False))
    core_guard_on = bool(installed_root and not dev_mode)
    return {
        "package": PACKAGE_NAME,
        "version": __version__,
        "runtime_root": str(runtime_root),
        "installed_root": str(installed_root) if installed_root else None,
        "dev_mode": dev_mode,
        "core_guard": "ON" if core_guard_on else "OFF",
        "packs": packs,
        "config_path": str(cfg_path) if cfg_path else None,
    }


def resolve_workspace_config(
    homunculus_root: str | Path | None = None,
    workspace: str | Path | None = None,
    workspace_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Resolve workspace and config dictionary for pack scripts."""
    raw_ws = workspace if workspace is not None else workspace_dir
    start = Path(raw_ws).expanduser() if raw_ws else (safe_cwd(fallback=Path.home()) or Path.home())
    cfg, cfg_path = load_config(start)
    base_dir = cfg_path.parent if cfg_path else start.resolve()
    return {
        "homunculus_root": str(Path(homunculus_root).resolve() if homunculus_root else resolve_runtime_root()),
        "workspace_root": str(base_dir),
        "config": cfg,
    }


def resolve_configured_memory_root(
    explicit: str | Path | None = None,
    *,
    runtime_root: str | Path | None = None,
    start_dir: Path | None = None,
    check_workspace_config: bool = True,
) -> Path | None:
    """Resolve configured memory vault path without dereferencing symlinks (caller enforces symlink policy).

    Precedence: explicit arg -> HOMUNCULUS_MEMORY_ROOT -> installed runtime-config.json /
    .homunculus-manifest.json -> workspace .homunculus.json (`memory.root` or `memory_root`).
    """
    if explicit is not None and str(explicit).strip():
        raw = Path(str(explicit)).expanduser()
        if not raw.is_absolute():
            base = safe_cwd(fallback=Path.home()) or Path.home()
            raw = base / raw
        return raw

    env_root = (os.environ.get("HOMUNCULUS_MEMORY_ROOT") or "").strip()
    if env_root:
        raw = Path(env_root).expanduser()
        if not raw.is_absolute():
            base = safe_cwd(fallback=Path.home()) or Path.home()
            raw = base / raw
        return raw

    rt_dirs: list[Path] = []
    installed_env = (os.environ.get("HOMUNCULUS_INSTALLED_ROOT") or "").strip()
    if installed_env:
        rt_dirs.append(Path(installed_env).expanduser())
    rt_dirs.append(Path(runtime_root).expanduser() if runtime_root else resolve_runtime_root())

    for fname in ("runtime-config.json", MANIFEST_FILENAME):
        for rt_dir in rt_dirs:
            cfg_file = rt_dir / fname
            if not cfg_file.is_file():
                continue
            try:
                data = json.loads(cfg_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(data, dict):
                raw_rt = data.get("memory_root")
                if isinstance(raw_rt, str) and raw_rt.strip():
                    return Path(raw_rt.strip()).expanduser()

    if check_workspace_config:
        cfg, cfg_path = load_config(start_dir)
        if isinstance(cfg, dict):
            mem_section = cfg.get("memory")
            raw_cfg = None
            if isinstance(mem_section, dict) and isinstance(mem_section.get("root"), str):
                raw_cfg = mem_section["root"].strip()
            elif isinstance(cfg.get("memory_root"), str):
                raw_cfg = cfg["memory_root"].strip()
            if raw_cfg:
                p = Path(raw_cfg).expanduser()
                if not p.is_absolute() and cfg_path is not None:
                    p = cfg_path.parent / p
                return p

    return None


def detect_vault_layout(vault_root: str | Path, project: str | None = None) -> str:
    """Detect Homunculus vault layout (`'v2'`, `'v1'`, or `'none'`) safely on case-insensitive OSes."""
    root = Path(vault_root).expanduser()
    try:
        entries = set(os.listdir(root))
    except OSError:
        return "none"

    has_v2_dir = "projects" in entries and (root / "projects").is_dir()
    has_v1_dir = "Projects" in entries and (root / "Projects").is_dir()

    if project:
        if has_v2_dir and (root / "projects" / project / "_project.md").is_file():
            return "v2"
        if has_v1_dir and (root / "Projects" / project / f"{project}.md").is_file():
            return "v1"

    if has_v2_dir:
        if not has_v1_dir or "global" in entries or ".cache" in entries:
            return "v2"
        try:
            for sub in os.listdir(root / "projects"):
                if (root / "projects" / sub / "_project.md").is_file():
                    return "v2"
        except OSError:
            pass
    if has_v1_dir:
        return "v1"
    if "global" in entries and (root / "global").is_dir():
        return "v2"
    return "none"
