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


def _probe_bwrap_usable(has_bwrap: bool, plat: str) -> bool:
    """Verify whether bwrap can actually create unprivileged user namespaces on this host."""
    if os.environ.get("HOMUNCULUS_FORCE_COW_FALLBACK", "").strip() == "1":
        return False
    if plat != "linux" or not has_bwrap:
        return False
    try:
        proc = subprocess.run(
            [
                "bwrap",
                "--ro-bind", "/", "/",
                "--dev", "/dev",
                "--proc", "/proc",
                "--tmpfs", "/tmp",
                "--unshare-all",
                "--new-session",
                "true",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def sandbox_status() -> dict[str, Any]:
    plat = platform.system().lower()
    has_bwrap = bool(shutil.which("bwrap"))
    bwrap_usable = _probe_bwrap_usable(has_bwrap, plat)
    backend = "bwrap+cow" if bwrap_usable else ("apfs_cow" if plat == "darwin" else "isolated_copy")
    return {
        "status": "ok",
        "platform": plat,
        "bwrap_available": has_bwrap,
        "bwrap_usable": bwrap_usable,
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
    try:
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
    except subprocess.TimeoutExpired as exc:
        out_t = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err_t = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return {
            "status": "failed",
            "exit_code": 124,
            "target_dir": str(tgt),
            "receipt": "",
            "isolation_tier": sandbox_status()["backend"],
            "cage": "",
            "output": out_t.strip(),
            "stderr": (err_t.strip() or f"Sandbox runner timed out after {max(10, timeout_s + 15)}s"),
        }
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
    cage = ""
    for line in out.splitlines():
        if "Cage:" in line:
            after = line.split("Cage:", 1)[1].split("|", 1)[0].strip()
            cage = after.rsplit("(", 1)[0].strip() if "(" in after else after
            break
    if cage.startswith("bwrap"):
        isolation_tier = "bwrap+cow"
    elif cage.startswith("APFS"):
        isolation_tier = "apfs_cow"
    elif cage:
        isolation_tier = "isolated_copy"
    else:
        isolation_tier = sandbox_status()["backend"]
    return {
        "status": "ok" if proc.returncode == 0 else "failed",
        "exit_code": proc.returncode,
        "target_dir": str(tgt),
        "receipt": receipt,
        "isolation_tier": isolation_tier,
        "cage": cage,
        "output": out,
        "stderr": proc.stderr.strip(),
    }
