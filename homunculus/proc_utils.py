"""Layer-0 cross-OS non-interactive subprocess and read-only Git execution helpers."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any


def run_subprocess_safe(
    argv: list[str],
    *,
    cwd: Path | str | None = None,
    timeout_s: float = 15.0,
    env: dict[str, str] | None = None,
) -> tuple[int, str, str]:
    """Run a non-interactive subprocess with stdin=DEVNULL, explicit timeout, and Windows CREATE_NO_WINDOW."""
    kwargs: dict[str, Any] = {}
    if os.name == "nt":
        create_no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if create_no_window:
            kwargs["creationflags"] = create_no_window
    try:
        proc = subprocess.run(
            argv,
            cwd=str(cwd) if cwd is not None else None,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            timeout=timeout_s,
            check=False,
            **kwargs,
        )
        return proc.returncode, proc.stdout or "", proc.stderr or ""
    except subprocess.TimeoutExpired as exc:
        out_t = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err_t = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return 124, out_t, err_t or f"Command timed out after {timeout_s}s"
    except (OSError, subprocess.SubprocessError) as exc:
        return 1, "", str(exc)


def run_git(repo_dir: Path | str, args: list[str], *, timeout_s: float = 5.0) -> tuple[int, str]:
    """Run a read-only `git --no-optional-locks -C <repo>` command safely with timeout and DEVNULL stdin."""
    rc, out, _err = run_subprocess_safe(
        ["git", "--no-optional-locks", "-C", str(repo_dir), *args],
        timeout_s=timeout_s,
    )
    return rc, out.strip()


def git_head_sha(repo_dir: Path | str | None, *, short: int = 12, timeout_s: float = 3.0) -> str:
    """Return short HEAD SHA for a git repository directory, or '' if unavailable."""
    if not repo_dir:
        return ""
    rp = Path(repo_dir).expanduser()
    if not rp.is_dir():
        return ""
    rc, out = run_git(rp, ["rev-parse", f"--short={short}", "HEAD"], timeout_s=timeout_s)
    return out if rc == 0 else ""
