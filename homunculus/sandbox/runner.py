"""Clean facade around Homunculus Cross-OS CoW sandbox runner."""

from __future__ import annotations

import os
import platform
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from homunculus.config import resolve_runtime_root

_ENGINE_PATH = Path(__file__).resolve().parent / "_runner_engine.py"


def sandbox_status() -> dict[str, Any]:
    plat = platform.system().lower()
    has_bwrap = bool(shutil.which("bwrap"))
    backend = "bwrap+cow" if (plat == "linux" and has_bwrap) else ("apfs_cow" if plat == "darwin" else "isolated_copy")
    return {
        "status": "ok",
        "platform": plat,
        "bwrap_available": has_bwrap,
        "backend": backend,
    }


def _format_sandbox_cmd(command: list[str], *, is_windows: bool | None = None) -> str:
    """Format an argv list into a shell command valid for POSIX sh or Windows cmd.exe."""
    use_win = (os.name == "nt") if is_windows is None else is_windows
    return subprocess.list2cmdline(command) if use_win else shlex.join(command)


def run_dry_run(
    target_dir: str | Path,
    command: list[str],
    *,
    timeout_s: int = 120,
) -> dict[str, Any]:
    """Execute a command inside an isolated CoW sandbox copy of target_dir via clean subprocess."""
    tgt = Path(target_dir).expanduser().resolve()
    runtime_root = resolve_runtime_root()
    env = os.environ.copy()
    env["PYTHONPATH"] = str(runtime_root)
    cmd_str = _format_sandbox_cmd(command)
    # Bootstrap homunculus._compat_paths as homunculus_paths before executing _runner_engine.
    bootstrap = (
        "import sys, runpy; "
        "import homunculus._compat_paths as cp; "
        "sys.modules['homunculus_paths'] = cp; "
        "sys.argv = [sys.argv[1], *sys.argv[2:]]; "
        "runpy.run_path(sys.argv[0], run_name='__main__')"
    )
    proc = subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            bootstrap,
            str(_ENGINE_PATH),
            "--mode",
            "dry-run",
            "--target-dir",
            str(tgt),
            "--timeout",
            str(timeout_s),
            "--cmd",
            cmd_str,
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=max(10, timeout_s + 15),
        check=False,
    )
    out = proc.stdout.strip()
    receipt = ""
    for line in out.splitlines():
        if "SBX-" in line:
            for tok in line.replace("`", " ").split():
                cleaned = tok.strip(".,:;()[]")
                if cleaned.startswith("SBX-"):
                    receipt = cleaned
                    break
            if receipt:
                break
    return {
        "status": "ok" if proc.returncode == 0 else "failed",
        "exit_code": proc.returncode,
        "target_dir": str(tgt),
        "receipt": receipt,
        "output": out,
        "stderr": proc.stderr.strip(),
    }
