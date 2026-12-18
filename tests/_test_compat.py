"""Shared test helpers and fixture factories for Homunculus offline test suites."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from homunculus.memory import init_memory, init_project

REPO_ROOT = Path(__file__).resolve().parent.parent


def make_temp_vault(
    base_dir: Path,
    *,
    project: str = "Demo_Proj",
    entity: str = "Entity_Demo",
    compartment: str = "private",
    repo_path: Path | None = None,
    mode: str = "headless",
) -> Path:
    """Create a fresh writable memory vault initialized with one project hub."""
    vault = base_dir / "memory"
    init_memory(vault, mode=mode)
    init_project(
        vault,
        project,
        entity=entity,
        compartment=compartment,
        repo_path=repo_path,
    )
    return vault


def make_temp_git_repo(repo_dir: Path, *, initial_files: dict[str, str] | None = None) -> str:
    """Initialize a local git repo with one clean commit and return its short 12-char HEAD SHA."""
    repo_dir.mkdir(parents=True, exist_ok=True)
    files = initial_files if initial_files is not None else {"README.md": "# Demo Repo\n"}
    for rel, content in files.items():
        fp = repo_dir / rel
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(content, encoding="utf-8")

    def _git(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-C", str(repo_dir), *args],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
            check=True,
        )

    _git("init", "-q")
    _git("config", "user.email", "test@example.com")
    _git("config", "user.name", "Homunculus Test")
    _git("add", ".")
    _git("commit", "-q", "-m", "initial commit")
    return _git("rev-parse", "--short=12", "HEAD").stdout.strip()


def run_python_isolated(
    code: str,
    *,
    extra_env: dict[str, str] | None = None,
    stdin_text: str | None = None,
    timeout_s: int = 15,
) -> subprocess.CompletedProcess[str]:
    """Run an isolated `python3 -B -c <code>` subprocess against the repo under test."""
    env = {
        **os.environ,
        "PYTHONPATH": str(REPO_ROOT),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if extra_env:
        env.update(extra_env)
    kwargs: dict[str, Any] = {
        "env": env,
        "capture_output": True,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
        "timeout": timeout_s,
        "check": False,
    }
    if stdin_text is not None:
        kwargs["input"] = stdin_text
    else:
        kwargs["stdin"] = subprocess.DEVNULL
    return subprocess.run([sys.executable, "-B", "-c", code], **kwargs)
