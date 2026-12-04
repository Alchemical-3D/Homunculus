"""Lazy loader for optional Homunculus v2 skill packs (studio, hardware, learning, voice)."""

from __future__ import annotations

import contextlib
import io
from pathlib import Path
from typing import Any

from homunculus._compat_paths import load_engine_module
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


def run_repo_docs_audit(repo_dir: str | Path) -> dict[str, Any]:
    """Run optional studio pack audit_repo_docs if installed."""
    script = resolve_pack_script("repo_docs")
    if script is None:
        return {
            "status": "pack_not_installed",
            "pack": "studio",
            "detail": "Optional 'studio' pack (doc-and-card-studio) is not installed. Run install.py --packs core,studio.",
        }
    eng = load_engine_module("homunculus._pack_audit_repo_docs", script)
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    rc = 0
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        try:
            rc = int(eng.main([str(Path(repo_dir).expanduser().resolve())]) or 0)
        except SystemExit as exc:
            rc = int(exc.code) if isinstance(exc.code, int) else 1
    return {
        "status": "ok" if rc == 0 else "issues_found",
        "exit_code": rc,
        "output": stdout_buf.getvalue().strip(),
        "stderr": stderr_buf.getvalue().strip(),
    }
