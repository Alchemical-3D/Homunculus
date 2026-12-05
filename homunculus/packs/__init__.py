"""Lazy loader for optional Homunculus v2 skill packs (studio, hardware, learning, voice)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from homunculus.config import resolve_runtime_root

# Maps tool_key -> (pack_category, skill_name, relative_script_path)
_PACK_SCRIPTS: dict[str, tuple[str, str, str]] = {
    "repo_docs": ("studio", "doc-and-card-studio", "scripts/audit_repo_docs.py"),
    "format_image": ("studio", "doc-and-card-studio", "scripts/format_image.py"),
    "render_diagram": ("studio", "visual-studio", "scripts/render_diagram.py"),
    "hardware_cad": ("hardware", "hardware-cad-inspector", "scripts/inspect_hardware_ecosystem.py"),
    "teach_brief": ("learning", "teach-me", "scripts/teach_brief.py"),
    "voice_cadence": ("voice", "author-voice-cadence", "scripts/extract_voice_cadence.py"),
}


def resolve_pack_script(tool_key: str) -> Path | None:
    if tool_key not in _PACK_SCRIPTS:
        return None
    pack_cat, skill_name, rel_script = _PACK_SCRIPTS[tool_key]
    root = resolve_runtime_root()
    candidates = [
        root / "skills" / skill_name / rel_script,
        root / "skills" / "packs" / pack_cat / skill_name / rel_script,
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _decode_stream(data: str | bytes | None) -> str:
    if data is None:
        return ""
    if isinstance(data, bytes):
        return data.decode("utf-8", errors="replace").strip()
    return data.strip()


def run_repo_docs_audit(repo_dir: str | Path, *, timeout_s: int = 120) -> dict[str, Any]:
    """Run optional studio pack audit_repo_docs in an isolated subprocess if installed."""
    script = resolve_pack_script("repo_docs")
    if script is None:
        return {
            "status": "pack_not_installed",
            "pack": "studio",
            "detail": "Optional 'studio' pack (doc-and-card-studio) is not installed. Run install.py --packs core,studio.",
        }
    target_repo = Path(repo_dir).expanduser().resolve()
    runtime_root = str(resolve_runtime_root())
    env = os.environ.copy()
    existing_pp = env.get("PYTHONPATH", "").strip()
    env["PYTHONPATH"] = f"{runtime_root}{os.pathsep}{existing_pp}" if existing_pp else runtime_root
    sub_kwargs: dict[str, Any] = {}
    if os.name == "nt":
        create_no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if create_no_window:
            sub_kwargs["creationflags"] = create_no_window
    try:
        proc = subprocess.run(
            [sys.executable, "-B", str(script), str(target_repo)],
            cwd=str(target_repo) if target_repo.is_dir() else None,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=max(10, int(timeout_s)),
            check=False,
            **sub_kwargs,
        )
    except subprocess.TimeoutExpired as exc:
        return {
            "status": "error",
            "exit_code": 124,
            "output": _decode_stream(exc.stdout),
            "stderr": _decode_stream(exc.stderr) or f"audit_repo_docs timed out after {max(10, int(timeout_s))}s",
        }
    return {
        "status": "ok" if proc.returncode == 0 else "issues_found",
        "exit_code": proc.returncode,
        "output": (proc.stdout or "").strip(),
        "stderr": (proc.stderr or "").strip(),
    }
