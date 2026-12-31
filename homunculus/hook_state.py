"""Layer-0 zero-heavy-import hook state, CoreGuard path/command matching, and banner formatting.

Strictly imports zero heavy stdlib or domain modules (no sqlite3, ast, urllib, zipfile, xml,
difflib, subprocess, tempfile, claims, safety, sandbox, or memory) so PreToolUse and warm
PreInvocation execute at minimal cold-start latency.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

from homunculus.config import get_runtime_status, load_install_manifest, resolve_runtime_root
from homunculus.shell import (
    ensure_utf8_stdio,
    expand_env_vars_cross_os,
    looks_like_windows_path,
    path_basename,
    split_shell_tokens,
)

MAX_HOOK_STDIN_BYTES = 4 * 1024 * 1024
HOOK_STATE_TTL_S = 7 * 86400.0

FILE_MUTATING_TOOLS: frozenset[str] = frozenset(
    {
        "edit_file",
        "write_file",
        "write_to_file",
        "replace_file_content",
        "multi_replace_file_content",
        "Edit",
        "Write",
        "MultiEdit",
        "NotebookEdit",
        "StrReplace",
        "Delete",
        "delete_file",
        "search_replace",
        "edit",
        "write",
    }
)

SHELL_TOOLS: frozenset[str] = frozenset(
    {"run_command", "Bash", "bash", "shell", "Shell", "run_terminal_cmd", "powershell", "PowerShell", "pwsh"}
)

# Shell tokens that indicate a potentially mutating command (POSIX + Windows cmd/PowerShell).
_SHELL_MUTATION_RE = re.compile(
    r"(?:^|[;&|\r\n\"']\s*|\s)(?:"
    r"rm|mv|cp|chmod|chown|touch|truncate|dd|tee|ln|unlink|rmdir|mkdir|rsync|patch|install|tar|unzip"
    r"|del|erase|ren|rename|move|copy|xcopy|robocopy|attrib|icacls|takeown|mklink|rd|md"
    r"|remove-item|ri|set-content|sc|add-content|ac|clear-content|clc|out-file"
    r"|move-item|mi|copy-item|cpi|rename-item|rni|new-item|ni|set-itemproperty|sp|clear-item|cli|expand-archive"
    r")\b"
    r"|\bsed\s+(?:-[^\s]*i|--in-place)\b"
    r"|\bperl\s+-[^\s]*i"
    r"|\bfind\b[^\r\n]*(?:-delete\b|-exec(?:dir)?\b)"
    r"|\bgit\s+(?:checkout|reset|clean|apply|rm|mv)\b"
    r"|(?:^|[^0-9])>{1,2}\s*\S"
    r"|\[(?:System\.)?IO\.(?:File|Directory)\]::(?:Delete|Write|Move|Copy|Replace|Create)"
    r"|\b(?:python3?(?:\.\d+)?|py)(?:\.exe)?\b[\s\S]*(?:(?:-c\b|<<)[\s\S]*(?:open\(|write_text|write_bytes|unlink|remove|rmtree|chmod|rename|replace|copy|move|os\.|shutil\.|Path\())",
    re.IGNORECASE,
)

_HARMLESS_REDIRECT_RE = re.compile(
    r"(?:^|(?<=[\s;|&(]))(?:[012&*]?>>?\s*(?:/dev/null|nul|\$null)|[012]>&[012])(?=$|[\s;|&)])",
    re.IGNORECASE,
)
_EMBEDDED_PATH_SPLIT_RE = re.compile(r"['\"`()\[\]{},;=<>|&]+")
_WIN_DRIVE_PREFIX_RE = re.compile(r"^[A-Za-z]:[/\\]")
_FILE_URL_PREFIX_RE = re.compile(r"^file://", re.IGNORECASE)
_SCRIPT_EXTS: tuple[str, ...] = (".py", ".sh", ".ps1", ".bat", ".cmd", ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl")
_CMD_SEGMENT_SPLIT_RE = re.compile(r"[;&|\r\n]+")

# Blessed installer entrypoints allowed to atomically upgrade/reconfigure the installed runtime.
_BLESSED_INSTALLER_NAMES: frozenset[str] = frozenset({"install.py", "install.sh", "install.ps1"})
_BLESSED_SHELL_RUNNERS: frozenset[str] = frozenset(
    {"bash", "bash.exe", "sh", "sh.exe", "pwsh", "pwsh.exe", "powershell", "powershell.exe"}
)
_INLINE_SCRIPT_RUNNERS: frozenset[str] = frozenset(
    {"node", "node.exe", "ruby", "ruby.exe", "perl", "perl.exe", "deno", "deno.exe", "bun", "bun.exe"}
)
_PY_ARG_FLAGS: frozenset[str] = frozenset({"-w", "-x", "--check-hash-based-pycs"})
_SCRIPT_RUNNER_ARG_FLAGS: frozenset[str] = frozenset(
    {"-r", "--require", "--import", "--loader", "-i", "-c", "--conditions"}
)
_SAFE_PY_FLAGS: frozenset[str] = frozenset({"-B", "-u", "-E", "-I", "-s", "-S", "-O", "-OO"})
_ALLOWED_HOMUNCULUS_MODULES: frozenset[str] = frozenset({"homunculus", "homunculus.sandbox.cli_runner"})
_PY_LAUNCHER_VER_RE = re.compile(r"^-3(?:\.\d+)?(?:-(?:32|64))?$")
_SAFE_PS_SINGLE_FLAGS: frozenset[str] = frozenset({"-noprofile", "-noninteractive", "-nologo", "-file"})
_SAFE_PS_EXEC_POLICIES: frozenset[str] = frozenset({"bypass", "remotesigned", "unrestricted", "allsigned", "default"})
_ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_CD_COMMANDS: frozenset[str] = frozenset({"cd", "chdir", "set-location", "sl", "push-location", "pushd"})


def _is_python_runner(exe_name: str) -> bool:
    low = path_basename(exe_name).lower()
    if low.endswith(".exe"):
        low = low[:-4]
    return low in ("python", "python3", "py") or (low.startswith("python3.") and low[8:].isdigit())


def _is_py_launcher(exe_name: str) -> bool:
    return path_basename(exe_name).lower() in ("py", "py.exe")


def _is_safe_py_flag(flag: str, runner_name: str) -> bool:
    if flag in _SAFE_PY_FLAGS:
        return True
    return _is_py_launcher(runner_name) and bool(_PY_LAUNCHER_VER_RE.match(flag))


def _is_within(target: Path, parent: Path) -> bool:
    try:
        target.resolve().relative_to(parent.resolve())
        return True
    except (ValueError, OSError):
        return False


def _expand_path(raw: str, cwd: Path | None = None) -> Path:
    """Expand env vars ($HOME, ${HOME}, $env:USERPROFILE, %USERPROFILE%), ~, and relative paths against cwd."""
    expanded = expand_env_vars_cross_os(raw)
    p = Path(expanded).expanduser()
    if not p.is_absolute() and cwd is not None:
        p = cwd / p
    return p


def _string_mentions_root(text: str, root_resolved: Path, raw_root: Path | None = None) -> bool:
    """Return True if text mentions root_resolved or raw_root under POSIX, Windows, escaped-backslash, or case-folded forms."""
    candidates: list[str] = []
    for root_p in (root_resolved, raw_root):
        if root_p is None:
            continue
        root_str = str(root_p)
        root_posix = root_str.replace("\\", "/")
        for item in (root_str, root_posix):
            if item and item not in candidates:
                candidates.append(item)
            if "\\" in item:
                esc = item.replace("\\", "\\\\")
                if esc not in candidates:
                    candidates.append(esc)
            elif "/" in item:
                win = item.replace("/", "\\")
                if win not in candidates:
                    candidates.append(win)

    case_insensitive = os.name == "nt" or looks_like_windows_path(str(root_resolved))
    if case_insensitive:
        text_low = text.lower()
        return any(c.lower() in text_low for c in candidates)
    return any(c in text for c in candidates)


def _path_targets_root(raw: str, root_resolved: Path, cwd: Path | None = None) -> bool:
    """Check if raw path targets root_resolved without leaking hook os.getcwd() when cwd is None."""
    expanded = expand_env_vars_cross_os(raw)
    p = Path(expanded).expanduser()
    try:
        if p.is_absolute():
            if _is_within(p, root_resolved):
                return True
            base = Path(p.anchor) if p.anchor else Path("/")
            for part in p.parts:
                if part == "..":
                    if _is_within(base, root_resolved):
                        return True
                    base = base.parent
                elif part not in ("", ".", p.anchor):
                    base = base / part
            return False
        if cwd is not None:
            return _is_within(cwd / p, root_resolved)
        if "/" in expanded or "\\" in expanded:
            return _is_within(Path.home().expanduser() / p, root_resolved)
    except OSError:
        return False
    return False


def _token_targets_installed_root(
    tok: str,
    root_resolved: Path,
    cwd: Path | None = None,
    raw_root: Path | None = None,
) -> bool:
    """Return True if a single CLI argument token (or --flag=value) references installed_root."""
    expanded = expand_env_vars_cross_os(tok)
    if _string_mentions_root(tok, root_resolved, raw_root=raw_root) or _string_mentions_root(
        expanded, root_resolved, raw_root=raw_root
    ):
        return True
    cleaned = expanded.strip("\"'`()[]{};,&|<>")
    if not cleaned:
        return False
    seen: set[str] = set()
    parts: list[str] = []

    def _add_part(val: str) -> None:
        v = val.strip()
        if not v:
            return
        if v not in seen:
            seen.add(v)
            parts.append(v)
        # Escaped-quote fragments (`\"<path>\"`) can leave a trailing backslash on POSIX/Windows paths.
        if v.endswith("\\") and not (len(v) == 3 and _WIN_DRIVE_PREFIX_RE.match(v)):
            trimmed = v.rstrip("\\")
            if trimmed and trimmed not in seen:
                seen.add(trimmed)
                parts.append(trimmed)
        if _FILE_URL_PREFIX_RE.match(v):
            url_path = _FILE_URL_PREFIX_RE.sub("", v, count=1)
            if len(url_path) >= 4 and url_path[0] == "/" and _WIN_DRIVE_PREFIX_RE.match(url_path[1:]):
                url_path = url_path[1:]
            _add_part(url_path)
        elif ":" in v and not _WIN_DRIVE_PREFIX_RE.match(v):
            for piece in v.split(":"):
                if piece and piece != v:
                    _add_part(piece)

    _add_part(cleaned)
    for seg in _EMBEDDED_PATH_SPLIT_RE.split(expanded):
        s = seg.strip()
        if not s:
            continue
        _add_part(s)
        for sub in s.split():
            _add_part(sub)

    bare_can_hit = cwd is not None and _is_within(root_resolved, cwd)
    for part in parts:
        if part.startswith("-"):
            continue
        if "/" in part or "\\" in part or part.startswith("~") or part.startswith(".") or bare_can_hit:
            if _path_targets_root(part, root_resolved, cwd=cwd):
                return True
    return False


def _token_references_env_vars(tok: str, env_vars: frozenset[str]) -> bool:
    """Return True if a CLI arg explicitly dereferences one of env_vars (e.g. $PYTHONPATH or environ['PYTHONPATH'])."""
    if not env_vars:
        return False
    for name in env_vars:
        if re.search(
            rf"(?:\$\{{?(?:env:)?|%|['\"]|os\.environ\s*\[\s*['\"]|getenv\s*\(\s*['\"]){re.escape(name)}(?:\}}|%|\b|['\"])",
            tok,
            re.IGNORECASE,
        ):
            return True
    return False


def _strip_harmless_redirects(command: str) -> str:
    return _HARMLESS_REDIRECT_RE.sub(" ", command)


def _has_shell_metachars(command: str) -> bool:
    """Detect shell chaining, redirection, or command substitution across POSIX & Windows.

    Only double-quoted segments treat `; & | > < ( )` as literal text (Windows cmd.exe
    does not quote with single quotes and does not escape `"` with `\\`); `$(` and
    backticks stay blocked inside `"..."`, and unclosed double quotes fail closed.
    """
    in_double = False
    i = 0
    n = len(command)
    while i < n:
        ch = command[i]
        if ch in ("\r", "\n", "`"):
            return True
        if in_double:
            if ch == '"':
                in_double = False
                i += 1
                continue
            if ch == "$" and i + 1 < n and command[i + 1] == "(":
                return True
            i += 1
            continue
        if ch == '"':
            in_double = True
            i += 1
            continue
        if ch in (";", "&", "|", ">", "<", "(", ")"):
            return True
        i += 1
    return in_double


def _parse_safe_python_invocation(
    command: str,
    *,
    cwd: Path | None = None,
    installed_root: Path | None = None,
    allow_module_env: bool = False,
) -> tuple[list[str], int, Path, frozenset[str]] | None:
    """Validate unchained Python invocation preamble and return (tokens, next_idx, root_resolved, root_env_vars)."""
    if installed_root is None or _has_shell_metachars(command):
        return None
    root_resolved = installed_root.resolve()
    if cwd is not None and _is_within(cwd, root_resolved):
        return None
    try:
        tokens = split_shell_tokens(command)
    except ValueError:
        return None
    idx = 0
    root_env_vars: set[str] = set()
    while idx < len(tokens) and _ENV_ASSIGN_RE.match(tokens[idx]):
        key, _eq, val = tokens[idx].partition("=")
        key_up = key.upper()
        allow_root_env = allow_module_env and key_up in ("PYTHONPATH", "HOMUNCULUS_INSTALLED_ROOT")
        targets_root = _token_targets_installed_root(
            val,
            root_resolved,
            cwd=cwd,
            raw_root=installed_root,
        )
        if targets_root:
            if not allow_root_env:
                return None
            root_env_vars.add(key_up)
        idx += 1
    if idx + 1 >= len(tokens):
        return None
    runner_name = path_basename(tokens[idx])
    if not _is_python_runner(runner_name):
        return None
    idx += 1
    while idx < len(tokens) and tokens[idx].startswith("-") and not (allow_module_env and tokens[idx] == "-m"):
        if not _is_safe_py_flag(tokens[idx], runner_name):
            return None
        idx += 1
    if idx >= len(tokens):
        return None
    return tokens, idx, root_resolved, frozenset(root_env_vars)


def _is_installed_skill_script_command(
    command: str,
    *,
    cwd: Path | None = None,
    installed_root: Path | None = None,
) -> bool:
    """Allow single, unchained Python execution of installed skills/<skill>/scripts/*.py when no args target installed_root."""
    parsed = _parse_safe_python_invocation(command, cwd=cwd, installed_root=installed_root, allow_module_env=False)
    if parsed is None:
        return False
    tokens, idx, root_resolved, _root_env_vars = parsed
    script_path = _expand_path(tokens[idx], cwd=cwd)
    if cwd is None and not script_path.is_absolute():
        return False
    try:
        resolved_script = script_path.resolve()
    except OSError:
        return False
    if not resolved_script.is_file() or resolved_script.suffix.lower() != ".py":
        return False
    skills_root = (root_resolved / "skills").resolve()
    try:
        rel_parts = resolved_script.relative_to(skills_root).parts
    except ValueError:
        return False
    if len(rel_parts) != 3 or rel_parts[1] != "scripts":
        return False
    return not any(
        _token_targets_installed_root(arg, root_resolved, cwd=cwd, raw_root=installed_root)
        for arg in tokens[idx + 1 :]
    )


def _is_homunculus_cli_module_command(
    command: str,
    *,
    cwd: Path | None = None,
    installed_root: Path | None = None,
) -> bool:
    """Allow single, unchained `[PYTHONPATH=<installed_root>] python3 [-B] -m homunculus ...` when no args target installed_root."""
    parsed = _parse_safe_python_invocation(command, cwd=cwd, installed_root=installed_root, allow_module_env=True)
    if parsed is None:
        return False
    tokens, idx, root_resolved, root_env_vars = parsed
    if idx + 1 >= len(tokens) or tokens[idx] != "-m":
        return False
    if tokens[idx + 1] not in _ALLOWED_HOMUNCULUS_MODULES:
        return False
    return not any(
        _token_targets_installed_root(arg, root_resolved, cwd=cwd, raw_root=installed_root)
        or _token_references_env_vars(arg, root_env_vars)
        for arg in tokens[idx + 2 :]
    )


def _is_verified_homunculus_installer_path(script_path: Path, installed_root: Path | None = None) -> bool:
    """Verify the installer script belongs to a genuine Homunculus source checkout (not /tmp/install.sh)."""
    try:
        resolved = script_path.resolve()
    except OSError:
        return False
    if not resolved.is_file():
        return False
    if installed_root is not None and _is_within(resolved, installed_root):
        return False
    repo_root = (
        resolved.parent.parent
        if resolved.name.lower() == "install.py" and resolved.parent.name == "scripts"
        else resolved.parent
    )
    return (repo_root / "homunculus" / "__init__.py").is_file() and (repo_root / "plugin" / "plugin.json").is_file()


def _is_unverified_script_or_inline_exec(command: str) -> bool:
    """Detect non-blessed script or inline code execution targeting installed_root across POSIX & Windows."""
    for seg in _CMD_SEGMENT_SPLIT_RE.split(command):
        seg = seg.strip()
        if not seg:
            continue
        try:
            tokens = split_shell_tokens(seg)
        except ValueError:
            tokens = [t.strip("\"'") for t in seg.split()]
        idx = 0
        while idx < len(tokens) and (tokens[idx] == "env" or _ENV_ASSIGN_RE.match(tokens[idx])):
            idx += 1
        if idx >= len(tokens):
            continue
        first_name = path_basename(tokens[idx]).lower()
        if first_name.endswith(_SCRIPT_EXTS):
            return True
        if first_name in ("cmd", "cmd.exe"):
            if any(t.lower() in ("/c", "/k") for t in tokens[idx + 1 :]):
                return True
            continue
        is_py = _is_python_runner(first_name)
        is_sh = first_name in _BLESSED_SHELL_RUNNERS
        is_script_runner = first_name in _INLINE_SCRIPT_RUNNERS
        if not (is_py or is_sh or is_script_runner):
            continue
        is_ps = first_name in ("pwsh", "pwsh.exe", "powershell", "powershell.exe")
        idx += 1
        while idx < len(tokens):
            tok = tokens[idx]
            low = tok.lower()
            if low in ("-c", "-", "-command", "-encodedcommand", "-enc"):
                return True
            if is_py:
                if low in _PY_ARG_FLAGS:
                    idx += 2
                    continue
                if low.startswith("-") and not low.startswith(("--", "-w", "-x")) and ("c" in low[1:] or "m" in low[1:]):
                    return True
            elif is_script_runner:
                if low in _SCRIPT_RUNNER_ARG_FLAGS:
                    idx += 2
                    continue
                if low in ("-e", "--eval", "-p", "--print") or (
                    low.startswith("-")
                    and not low.startswith(("--", "-r", "-i", "-c"))
                    and ("e" in low[1:] or "p" in low[1:])
                ):
                    return True
            elif is_sh:
                if is_ps and low in ("-executionpolicy", "-ep"):
                    idx += 2
                    continue
                if not is_ps:
                    if low in ("-o", "+o"):
                        idx += 2
                        continue
                    if low.startswith("-") and not low.startswith("--") and "c" in low[1:]:
                        return True
            if tok.startswith("-") or (not is_ps and is_sh and tok.startswith("+")):
                idx += 1
                continue
            if path_basename(tok).lower().endswith(_SCRIPT_EXTS):
                return True
            break
    return False


def _is_blessed_installer_command(
    command: str,
    *,
    cwd: Path | None = None,
    installed_root: Path | None = None,
) -> bool:
    """Return True only if command is a single, unchained invocation of a verified Homunculus installer."""
    if _has_shell_metachars(command):
        return False
    try:
        tokens = split_shell_tokens(command)
    except ValueError:
        return False
    if not tokens:
        return False

    first_name = path_basename(tokens[0]).lower()
    if first_name in ("install.sh", "install.ps1"):
        script_tok = tokens[0]
    else:
        if len(tokens) < 2:
            return False
        is_py = _is_python_runner(first_name)
        is_sh = first_name in _BLESSED_SHELL_RUNNERS
        if not (is_py or is_sh):
            return False
        idx = 1
        if is_py:
            while idx < len(tokens) and tokens[idx].startswith("-"):
                if not _is_safe_py_flag(tokens[idx], first_name):
                    return False
                idx += 1
        elif first_name in ("pwsh", "pwsh.exe", "powershell", "powershell.exe"):
            while idx < len(tokens) and tokens[idx].startswith("-"):
                low_flag = tokens[idx].lower()
                if low_flag in ("-executionpolicy", "-ep"):
                    if idx + 1 >= len(tokens) or tokens[idx + 1].lower() not in _SAFE_PS_EXEC_POLICIES:
                        return False
                    idx += 2
                elif low_flag in _SAFE_PS_SINGLE_FLAGS:
                    idx += 1
                else:
                    return False
        else:
            if tokens[idx].startswith("-"):
                return False
        if idx >= len(tokens):
            return False
        script_tok = tokens[idx]

    script_name = path_basename(script_tok).lower()
    if script_name not in _BLESSED_INSTALLER_NAMES:
        return False
    if script_name == "install.py":
        norm = script_tok.replace("\\", "/")
        if not (norm.endswith("scripts/install.py") or norm == "scripts/install.py"):
            return False
    candidate = _expand_path(script_tok, cwd=cwd)
    return _is_verified_homunculus_installer_path(candidate, installed_root=installed_root)


def resolve_installed_root() -> tuple[Path | None, bool]:
    """Return (installed_root, guard_active)."""
    env_root = os.environ.get("HOMUNCULUS_INSTALLED_ROOT")
    if env_root:
        root = Path(env_root).expanduser().resolve()
        manifest = load_install_manifest(root)
        if manifest.get("dev_mode"):
            return root, False
        return root, True
    runtime_root = resolve_runtime_root()
    manifest = load_install_manifest(runtime_root)
    if manifest and manifest.get("installed_root"):
        root = Path(manifest["installed_root"]).expanduser().resolve()
        return root, not bool(manifest.get("dev_mode", False))
    return None, False


def is_antigravity_payload(payload: dict[str, Any]) -> bool:
    """Detect Antigravity CLI/IDE hook JSON schema vs generic snake_case hook schema."""
    return any(k in payload for k in ("hookEventName", "toolCall", "conversationId", "invocationNum", "workspacePaths"))


def extract_cwd(payload: dict[str, Any], tool_input: dict[str, Any] | None = None) -> Path | None:
    if isinstance(tool_input, dict):
        for key in ("Cwd", "cwd", "WorkingDirectory", "working_directory"):
            val = tool_input.get(key)
            if isinstance(val, str) and val.strip():
                return _expand_path(val.strip())
    cwd_raw = payload.get("cwd")
    if isinstance(cwd_raw, str) and cwd_raw.strip():
        return _expand_path(cwd_raw.strip())
    ws_paths = payload.get("workspacePaths")
    if isinstance(ws_paths, list):
        for item in ws_paths:
            if isinstance(item, str) and item.strip():
                return _expand_path(item.strip())
    return None


def _resolve_tool_cwd(
    payload: dict[str, Any],
    tool_input: dict[str, Any],
    installed_root: Path,
) -> Path | None:
    explicit = extract_cwd(payload, tool_input=tool_input)
    if explicit is not None:
        return explicit
    try:
        proc_cwd = Path.cwd()
    except OSError:
        return None
    if _is_within(proc_cwd, installed_root):
        return None
    return proc_cwd


def _extract_tool_name(payload: dict[str, Any]) -> str:
    tc = payload.get("toolCall")
    if isinstance(tc, dict) and tc.get("name"):
        return str(tc["name"]).strip()
    return str(
        payload.get("tool_name")
        or payload.get("toolName")
        or payload.get("tool")
        or ""
    ).strip()


def _extract_tool_input(payload: dict[str, Any]) -> dict[str, Any]:
    tc = payload.get("toolCall")
    if isinstance(tc, dict) and isinstance(tc.get("args"), dict):
        return tc["args"]
    raw = payload.get("tool_input") or payload.get("toolInput") or payload.get("input") or {}
    return raw if isinstance(raw, dict) else {}


def _extract_file_paths(tool_input: dict[str, Any]) -> list[str]:
    paths: list[str] = []
    for key in ("Path", "path", "file_path", "filePath", "TargetFile", "target_file"):
        val = tool_input.get(key)
        if isinstance(val, str) and val.strip():
            paths.append(val.strip())
    return paths


def _command_targets_installed_root(command: str, installed_root: Path, cwd: Path | None = None) -> bool:
    """Return True if a shell command references a path inside installed_root."""
    root_resolved = installed_root.resolve()
    expanded_cmd = expand_env_vars_cross_os(command)
    if _string_mentions_root(command, root_resolved, raw_root=installed_root) or _string_mentions_root(
        expanded_cmd, root_resolved, raw_root=installed_root
    ):
        return True
    if cwd is not None and _is_within(cwd, root_resolved):
        return True

    eff_cwd = cwd
    for seg in _CMD_SEGMENT_SPLIT_RE.split(expanded_cmd):
        seg = seg.strip()
        if not seg:
            continue
        try:
            tokens = split_shell_tokens(seg)
        except ValueError:
            tokens = seg.split()
        if not tokens:
            continue

        cmd0 = path_basename(tokens[0]).lower()
        if cmd0 in _CD_COMMANDS and len(tokens) >= 2:
            dir_tok = next(
                (t for t in tokens[1:] if t and not t.startswith("-") and t.lower() != "/d"),
                "",
            )
            if dir_tok:
                cand_dir = Path(expand_env_vars_cross_os(dir_tok.strip("\"'"))).expanduser()
                if cand_dir.is_absolute():
                    eff_cwd = cand_dir
                elif eff_cwd is not None:
                    eff_cwd = eff_cwd / cand_dir
                else:
                    eff_cwd = Path.home().expanduser() / cand_dir
                if _is_within(eff_cwd, root_resolved):
                    return True
            continue

        if _token_targets_installed_root(seg, root_resolved, cwd=eff_cwd, raw_root=installed_root):
            return True
        for tok in tokens:
            if _token_targets_installed_root(tok, root_resolved, cwd=eff_cwd, raw_root=installed_root):
                return True
    return False


def hook_state_dir() -> Path | None:
    """Return writable hook state directory, or None for stateless EROFS fail-open."""
    base_env = os.environ.get("HOMUNCULUS_HOOK_STATE_DIR") or os.environ.get("PLUGIN_DATA")
    if base_env:
        d = Path(base_env).expanduser() / "hook_state"
        try:
            d.mkdir(parents=True, exist_ok=True)
            return d
        except OSError:
            return None
    d = Path.home() / ".cache" / "homunculus" / "hook_state"
    try:
        d.mkdir(parents=True, exist_ok=True)
        return d
    except OSError:
        import tempfile

        uid_suffix = str(os.getuid()) if hasattr(os, "getuid") else "user"
        fallback = Path(tempfile.gettempdir()) / f"homunculus_hook_state_{uid_suffix}"
        try:
            fallback.mkdir(parents=True, exist_ok=True)
            return fallback
        except OSError:
            return None


def safe_conv_id(conv_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", conv_id or "default")[:64] or "default"


def load_hook_state(conv_id: str) -> dict[str, Any]:
    try:
        d = hook_state_dir()
        if d is None:
            return {}
        p = d / f"{safe_conv_id(conv_id)}.json"
        if p.is_file():
            obj = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(obj, dict):
                return obj
    except (OSError, json.JSONDecodeError):
        pass
    return {}


def save_hook_state(conv_id: str, state: dict[str, Any]) -> None:
    try:
        d = hook_state_dir()
        if d is None:
            return
        p = d / f"{safe_conv_id(conv_id)}.json"
        tmp = d / f".{safe_conv_id(conv_id)}.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(state), encoding="utf-8")
        tmp.replace(p)
        now = time.time()
        for old in d.glob("*.json"):
            if old.name == p.name:
                continue
            try:
                if (now - old.stat().st_mtime) > HOOK_STATE_TTL_S:
                    old.unlink(missing_ok=True)
            except OSError:
                continue
    except OSError:
        pass


def evaluate_pre_tool_use(
    payload: dict[str, Any],
    installed_root: Path | None = None,
    guard_active: bool | None = None,
) -> dict[str, Any]:
    """Evaluate a PreToolUse event. Returns {'decision': 'allow'|'block', 'reason': str}."""
    if installed_root is None or guard_active is None:
        detected_root, detected_active = resolve_installed_root()
        if installed_root is None:
            installed_root = detected_root
        if guard_active is None:
            guard_active = detected_active

    if not guard_active or installed_root is None:
        return {"decision": "allow", "reason": ""}

    tool_name = _extract_tool_name(payload)
    tool_input = _extract_tool_input(payload)
    cwd = _resolve_tool_cwd(payload, tool_input, installed_root)

    if tool_name in FILE_MUTATING_TOOLS:
        root_resolved = installed_root.resolve()
        for raw_path in _extract_file_paths(tool_input):
            if _path_targets_root(raw_path, root_resolved, cwd=cwd):
                return {
                    "decision": "block",
                    "reason": (
                        f"[HOMUNCULUS_CORE_GUARD] Direct edits to the installed Homunculus runtime "
                        f"({installed_root}) are blocked. Edit the Homunculus source repo and run "
                        f"scripts/install.py (or follow HOMUNCULUS_UPDATE.md)."
                    ),
                }
        return {"decision": "allow", "reason": ""}

    if tool_name in SHELL_TOOLS:
        cmd = str(tool_input.get("CommandLine") or tool_input.get("command") or tool_input.get("cmd") or "").strip()
        if not cmd:
            return {"decision": "allow", "reason": ""}
        if _is_blessed_installer_command(cmd, cwd=cwd, installed_root=installed_root):
            return {"decision": "allow", "reason": ""}
        sanitized_cmd = _strip_harmless_redirects(cmd)
        if _is_installed_skill_script_command(sanitized_cmd, cwd=cwd, installed_root=installed_root):
            return {"decision": "allow", "reason": ""}
        if _is_homunculus_cli_module_command(sanitized_cmd, cwd=cwd, installed_root=installed_root):
            return {"decision": "allow", "reason": ""}
        if (
            (_SHELL_MUTATION_RE.search(sanitized_cmd) or _is_unverified_script_or_inline_exec(cmd))
            and _command_targets_installed_root(cmd, installed_root, cwd=cwd)
        ):
            return {
                "decision": "block",
                "reason": (
                    f"[HOMUNCULUS_CORE_GUARD] Ad-hoc shell mutation targeting the installed "
                    f"Homunculus runtime ({installed_root}) is blocked. Use scripts/install.py "
                    f"for installs/upgrades."
                ),
            }
        return {"decision": "allow", "reason": ""}

    return {"decision": "allow", "reason": ""}


def format_session_start_banner(cwd: Path | None = None) -> str:
    """Format the 1-line SessionStart status banner."""
    st = get_runtime_status(cwd)
    packs_str = ",".join(st["packs"])
    return (
        f"HOMUNCULUS=READY (v{st['version']}) | "
        f"Packs: {packs_str} | CoreGuard: {st['core_guard']}"
    )


def format_pre_tool_use_response(payload: dict[str, Any], *, is_agy: bool) -> tuple[int, dict[str, Any] | None]:
    """Run CoreGuard PreToolUse evaluation and format Antigravity vs generic hook response."""
    result = evaluate_pre_tool_use(payload)
    if result["decision"] == "block":
        if is_agy:
            return 0, {"decision": "deny", "reason": result["reason"]}
        return 2, {
            "decision": "block",
            "reason": result["reason"],
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": result["reason"],
            },
        }
    return (0, {"decision": "allow"}) if is_agy else (0, None)


def read_bounded_stdin() -> str:
    """Read up to MAX_HOOK_STDIN_BYTES safely without crashing on binary/BOM/oversize input."""
    try:
        buf = getattr(sys.stdin, "buffer", None)
        if buf is not None:
            raw_bytes = buf.read(MAX_HOOK_STDIN_BYTES + 1)
            if isinstance(raw_bytes, (bytes, bytearray)):
                if len(raw_bytes) > MAX_HOOK_STDIN_BYTES:
                    return ""
                return raw_bytes.decode("utf-8", errors="replace").lstrip("\ufeff").strip()
            raw_str = str(raw_bytes)
            return "" if len(raw_str) > MAX_HOOK_STDIN_BYTES else raw_str.lstrip("\ufeff").strip()
        raw_str = sys.stdin.read(MAX_HOOK_STDIN_BYTES + 1)
        return "" if len(raw_str) > MAX_HOOK_STDIN_BYTES else raw_str.lstrip("\ufeff").strip()
    except (OSError, UnicodeDecodeError, ValueError):
        return ""


def safe_pos_int(val: Any) -> int:
    try:
        n = int(val)
        return n if n > 0 else 0
    except (TypeError, ValueError):
        return 0


def safe_pos_float(val: Any) -> float:
    try:
        n = float(val)
        return n if n > 0.0 else 0.0
    except (TypeError, ValueError):
        return 0.0


def run_hook_main(dispatch_fn: Any) -> int:
    """Shared zero-heavy-import hook stdin/stdout JSON lifecycle for fastpath and cold hook entrypoints."""
    ensure_utf8_stdio()
    raw = read_bounded_stdin() if not sys.stdin.isatty() else ""
    if not raw:
        try:
            sys.stdout.write(format_session_start_banner() + "\n")
            sys.stdout.flush()
        except OSError:
            pass
        return 0
    try:
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            return 0
    except (json.JSONDecodeError, RecursionError, ValueError):
        try:
            sys.stdout.write("{}\n")
            sys.stdout.flush()
        except OSError:
            pass
        return 0

    rc, out = dispatch_fn(payload)
    try:
        if isinstance(out, str) and out:
            sys.stdout.write(out + "\n")
            sys.stdout.flush()
        elif isinstance(out, dict):
            sys.stdout.write(json.dumps(out) + "\n")
            sys.stdout.flush()
    except OSError:
        return 0
    return rc
