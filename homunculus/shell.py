"""Layer-0 zero-subprocess cross-OS shell tokenization, path/env expansion, and stdio UTF-8 helpers.

Designed so Linux, macOS, and Windows paths/commands behave consistently both on
native OSes and under synthetic cross-OS unit tests on any host, without importing
`subprocess` on the hot hook fast path.
"""

from __future__ import annotations

import os
import re
import sys

# Detects Windows drive-letter, UNC, or relative backslash paths inside a command string.
_WIN_PATH_IN_CMD_RE = re.compile(
    r"(?:^|[\s\"'=(])(?:[A-Za-z]:\\|\\\\[^\\\s]+\\|\.\\|\.\.\\)"
)
_WIN_DRIVE_PREFIX_RE = re.compile(r"^[A-Za-z]:[/\\]")
_PS_ENV_RE = re.compile(r"\$\{?env:([A-Za-z_][A-Za-z0-9_]*)\}?", re.IGNORECASE)
_CMD_ENV_RE = re.compile(r"%([A-Za-z_][A-Za-z0-9_]*)%")


def looks_like_windows_path(raw: str) -> bool:
    """Return True if raw clearly represents a Windows path or executable."""
    s = (raw or "").strip().strip("\"'")
    if not s:
        return False
    if _WIN_DRIVE_PREFIX_RE.match(s) or s.startswith("\\\\"):
        return True
    if "\\" in s and not s.startswith("/"):
        return True
    return s.lower().endswith((".exe", ".bat", ".cmd", ".ps1"))


def path_basename(raw: str) -> str:
    """Return the final path component across both POSIX '/' and Windows '\\' separators."""
    s = (raw or "").strip().strip("\"'").replace("\\", "/").rstrip("/")
    if not s:
        return ""
    return s.rsplit("/", 1)[-1]


def expand_env_vars_cross_os(raw: str) -> str:
    """Expand $VAR, ${VAR}, PowerShell $env:VAR, and cmd %VAR% from os.environ."""
    if not raw:
        return raw

    env_ci: dict[str, str] | None = None

    def _lookup_ci(name: str) -> str | None:
        nonlocal env_ci
        val = os.environ.get(name)
        if val is not None:
            return val
        if env_ci is None:
            env_ci = {k.lower(): v for k, v in os.environ.items()}
        return env_ci.get(name.lower())

    def _repl_ps(m: re.Match[str]) -> str:
        val = _lookup_ci(m.group(1))
        return val if val is not None else m.group(0)

    out = _PS_ENV_RE.sub(_repl_ps, raw)
    out = os.path.expandvars(out)
    if os.name != "nt" and "%" in out:
        def _repl_cmd(m: re.Match[str]) -> str:
            val = _lookup_ci(m.group(1))
            return val if val is not None else m.group(0)

        out = _CMD_ENV_RE.sub(_repl_cmd, out)
    return out


def strip_matched_quotes(token: str) -> str:
    """Strip one layer of matching outer single or double quotes (including flag=\"val\")."""
    if len(token) >= 2 and token[0] == token[-1] and token[0] in ('"', "'"):
        return token[1:-1]
    if "=" in token and not token.startswith("="):
        k, v = token.split("=", 1)
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ('"', "'"):
            return f"{k}={v[1:-1]}"
    return token


def split_shell_tokens(command: str, *, windows_paths: bool | None = None) -> list[str]:
    """Split a shell command into argv tokens without stripping Windows backslashes."""
    import shlex

    use_win = (
        windows_paths
        if windows_paths is not None
        else (os.name == "nt" or bool(_WIN_PATH_IN_CMD_RE.search(command)))
    )
    if not use_win:
        return shlex.split(command, posix=True)
    raw_tokens = shlex.split(command, posix=False)
    return [strip_matched_quotes(tok) for tok in raw_tokens]


def shell_join(argv: list[str], *, is_windows: bool | None = None) -> str:
    """Format an argv list into a shell command valid for POSIX sh or Windows cmd.exe."""
    use_win = (os.name == "nt") if is_windows is None else is_windows
    if use_win:
        import subprocess

        return subprocess.list2cmdline(argv)
    import shlex

    return shlex.join(argv)


def ensure_utf8_stdio() -> None:
    """Reconfigure stdout/stderr to UTF-8 when supported so stock Windows cp1252 never mangles/crashes CLI output."""
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except (OSError, ValueError, AttributeError):
                pass
