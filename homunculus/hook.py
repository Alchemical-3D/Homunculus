"""Antigravity & Claude Code hook handler for Homunculus v2.

Responsibilities:
1. SessionStart / PreInvocation: emit a concise, 1-line live status banner
   once per conversation (or on config/compaction change), zero Apprentice coupling.
2. PreToolUse (homunculus-guard): block ad-hoc edits/mutations to the installed
   Homunculus runtime copy (including $HOME, relative-cwd, symlink, newline-chain,
   and fake-installer bypasses) while explicitly allowing verified Homunculus
   source-repo installers and never restricting <memory_root>/.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

_RUNTIME_ROOT_STR = str(Path(__file__).resolve().parent.parent)
if _RUNTIME_ROOT_STR not in sys.path:
    sys.path.insert(0, _RUNTIME_ROOT_STR)

from homunculus._shell import (
    ensure_utf8_stdio,
    expand_env_vars_cross_os,
    looks_like_windows_path,
    path_basename,
    split_shell_tokens,
)
from homunculus.config import get_runtime_status, load_install_manifest, resolve_runtime_root

_MAX_HOOK_STDIN_BYTES = 4 * 1024 * 1024
_HOOK_STATE_TTL_S = 7 * 86400.0
_TRANSCRIPT_TAIL_WINDOWS: tuple[int, ...] = (262_144, 1_048_576, 4_194_304)
_TRANSCRIPT_INITIAL_SKIP_BYTES = 2 * 1024 * 1024
_COMPACTION_TYPES: frozenset[str] = frozenset({"CHECKPOINT", "compact_boundary"})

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
    }
)

SHELL_TOOLS: frozenset[str] = frozenset({"run_command", "Bash", "bash", "shell"})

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

_SCRIPT_EXTS: tuple[str, ...] = (".py", ".sh", ".ps1", ".bat", ".cmd")
_CMD_SEGMENT_SPLIT_RE = re.compile(r"[;&|\r\n]+")

# Blessed installer entrypoints allowed to atomically upgrade/reconfigure the installed runtime.
# Strictly forbids shell chaining operators (including newlines/redirections) so nothing piggybacks on install.py.
_SHELL_CHAIN_RE = re.compile(r"[;&|`><\r\n]|(?:\$\()")
_BLESSED_INSTALLER_NAMES: frozenset[str] = frozenset({"install.py", "install.sh", "install.ps1"})
_BLESSED_SHELL_RUNNERS: frozenset[str] = frozenset(
    {"bash", "bash.exe", "sh", "sh.exe", "pwsh", "pwsh.exe", "powershell", "powershell.exe"}
)
_SAFE_PY_FLAGS: frozenset[str] = frozenset({"-B", "-u", "-E", "-I", "-s", "-S", "-O", "-OO"})
_PY_LAUNCHER_VER_RE = re.compile(r"^-3(?:\.\d+)?(?:-(?:32|64))?$")
_SAFE_PS_SINGLE_FLAGS: frozenset[str] = frozenset({"-noprofile", "-noninteractive", "-nologo", "-file"})
_SAFE_PS_EXEC_POLICIES: frozenset[str] = frozenset({"bypass", "remotesigned", "unrestricted", "allsigned", "default"})
_ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def _is_python_runner(exe_name: str) -> bool:
    low = path_basename(exe_name).lower()
    if low.endswith(".exe"):
        low = low[:-4]
    return low in ("python", "python3", "py") or (low.startswith("python3.") and low[8:].isdigit())


def _is_py_launcher(exe_name: str) -> bool:
    low = path_basename(exe_name).lower()
    return low in ("py", "py.exe")


def _is_safe_py_flag(flag: str, runner_name: str) -> bool:
    if flag in _SAFE_PY_FLAGS:
        return True
    return _is_py_launcher(runner_name) and bool(_PY_LAUNCHER_VER_RE.match(flag))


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


def _token_targets_installed_root(
    tok: str,
    root_resolved: Path,
    cwd: Path | None = None,
    raw_root: Path | None = None,
) -> bool:
    """Return True if a single CLI argument token (or --flag=value) references installed_root."""
    expanded = expand_env_vars_cross_os(tok)
    if _string_mentions_root(tok, root_resolved, raw_root=raw_root) or _string_mentions_root(expanded, root_resolved, raw_root=raw_root):
        return True
    cleaned = expanded.strip("\"'`()[]{};,&|<>")
    if not cleaned:
        return False
    parts = [cleaned]
    if "=" in cleaned:
        parts.append(cleaned.split("=", 1)[1].strip("\"'"))
    for part in parts:
        if not part or part.startswith("-"):
            continue
        bare_can_hit = cwd is not None and _is_within(root_resolved, cwd)
        if "/" in part or "\\" in part or part.startswith("~") or part.startswith(".") or bare_can_hit:
            if _path_targets_root(part, root_resolved, cwd=cwd):
                return True
    return False


def _is_installed_skill_script_command(
    command: str,
    *,
    cwd: Path | None = None,
    installed_root: Path | None = None,
) -> bool:
    """Allow single, unchained Python execution of installed skills/<skill>/scripts/*.py when no args target installed_root."""
    if installed_root is None or _SHELL_CHAIN_RE.search(command):
        return False
    root_resolved = installed_root.resolve()
    if cwd is not None and _is_within(cwd, root_resolved):
        return False
    try:
        tokens = split_shell_tokens(command)
    except ValueError:
        return False
    idx = 0
    while idx < len(tokens) and _ENV_ASSIGN_RE.match(tokens[idx]):
        if _token_targets_installed_root(tokens[idx], root_resolved, cwd=cwd, raw_root=installed_root):
            return False
        idx += 1
    if idx + 1 >= len(tokens):
        return False
    runner_name = path_basename(tokens[idx])
    if not _is_python_runner(runner_name):
        return False
    idx += 1
    while idx < len(tokens) and tokens[idx].startswith("-"):
        if not _is_safe_py_flag(tokens[idx], runner_name):
            return False
        idx += 1
    if idx >= len(tokens):
        return False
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
    # Verify NO post-script argument targets installed_root (prevents --out / --briefs-root into runtime).
    for arg in tokens[idx + 1 :]:
        if _token_targets_installed_root(arg, root_resolved, cwd=cwd, raw_root=installed_root):
            return False
    return True


def _expand_path(raw: str, cwd: Path | None = None) -> Path:
    """Expand env vars ($HOME, ${HOME}, $env:USERPROFILE, %USERPROFILE%), ~, and relative paths against cwd."""
    expanded = expand_env_vars_cross_os(raw)
    p = Path(expanded).expanduser()
    if not p.is_absolute() and cwd is not None:
        p = cwd / p
    return p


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
    repo_root = resolved.parent.parent if resolved.name.lower() == "install.py" and resolved.parent.name == "scripts" else resolved.parent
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
        if not (_is_python_runner(first_name) or first_name in _BLESSED_SHELL_RUNNERS):
            continue
        idx += 1
        while idx < len(tokens):
            tok = tokens[idx]
            low = tok.lower()
            if low in ("-c", "-", "-command", "-encodedcommand", "-enc"):
                return True
            if low == "-m":
                break
            if low in ("-executionpolicy", "-ep"):
                idx += 2
                continue
            if tok.startswith("-"):
                idx += 1
                continue
            if path_basename(tok).lower().endswith(_SCRIPT_EXTS):
                return True
            break
    return False


def _is_blessed_installer_command(command: str, *, cwd: Path | None = None, installed_root: Path | None = None) -> bool:
    """Return True only if command is a single, unchained invocation of a verified Homunculus installer."""
    if _SHELL_CHAIN_RE.search(command):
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
            # bash / sh: refuse -c inline execution or unknown flags before script path.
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


def _resolve_installed_root() -> tuple[Path | None, bool]:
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


def _is_within(target: Path, parent: Path) -> bool:
    try:
        target.resolve().relative_to(parent.resolve())
        return True
    except (ValueError, OSError):
        return False


def _is_antigravity_payload(payload: dict[str, Any]) -> bool:
    """Detect Antigravity CLI/IDE hook JSON schema vs Claude Code schema."""
    return any(k in payload for k in ("hookEventName", "toolCall", "conversationId", "invocationNum", "workspacePaths"))


_CD_COMMANDS: frozenset[str] = frozenset({"cd", "chdir", "set-location", "sl", "push-location", "pushd"})


def _extract_cwd(payload: dict[str, Any], tool_input: dict[str, Any] | None = None) -> Path | None:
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
    """Resolve effective tool cwd without mistaking Antigravity's hook launch dir (installed_root) for user cwd."""
    explicit = _extract_cwd(payload, tool_input=tool_input)
    if explicit is not None:
        return explicit
    try:
        proc_cwd = Path.cwd()
    except OSError:
        return None
    if _is_within(proc_cwd, installed_root):
        return None
    return proc_cwd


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
        # Workspace-less session (cwd=None): never resolve relative to os.getcwd() (hook dir);
        # check relative to Path.home() (default workspace-less shell dir) for path-like tokens.
        if "/" in expanded or "\\" in expanded:
            return _is_within(Path.home().expanduser() / p, root_resolved)
    except OSError:
        return False
    return False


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
    """Return True if a shell command references a path inside installed_root (including $HOME, $env:, %VAR%, ~, cd chains, relative cwd, symlinks)."""
    root_resolved = installed_root.resolve()
    expanded_cmd = expand_env_vars_cross_os(command)
    if _string_mentions_root(command, root_resolved, raw_root=installed_root) or _string_mentions_root(expanded_cmd, root_resolved, raw_root=installed_root):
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

        # Track in-command directory changes (e.g. `cd ~/.gemini/config/plugins && rm -rf homunculus`).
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

        for tok in tokens:
            cleaned = tok.strip("\"'`()[]{};,&|<>")
            if not cleaned or cleaned.startswith("-"):
                continue
            parts = [cleaned]
            if "=" in cleaned:
                parts.append(cleaned.split("=", 1)[1].strip("\"'"))
            if "(" in cleaned or "," in cleaned:
                parts.extend(seg_p.strip("\"'`()[]{};,&|<> ") for seg_p in re.split(r"[(),]", cleaned))
            bare_can_hit = eff_cwd is not None and _is_within(root_resolved, eff_cwd)
            for part in parts:
                if not part or part.startswith("-"):
                    continue
                if "/" in part or "\\" in part or part.startswith("~") or part.startswith(".") or bare_can_hit:
                    if _path_targets_root(part, root_resolved, cwd=eff_cwd):
                        return True
    return False


def _hook_state_dir() -> Path | None:
    base_env = os.environ.get("HOMUNCULUS_HOOK_STATE_DIR") or os.environ.get("PLUGIN_DATA")
    if base_env:
        d = Path(base_env).expanduser() / "hook_state"
        try:
            d.mkdir(parents=True, exist_ok=True)
            return d
        except OSError:
            # Explicit state dir is read-only / EROFS: fail open statelessly instead of
            # leaking into a shared global /tmp directory across isolated runs.
            return None
    d = Path.home() / ".cache" / "homunculus" / "hook_state"
    try:
        d.mkdir(parents=True, exist_ok=True)
        return d
    except OSError:
        uid_suffix = str(os.getuid()) if hasattr(os, "getuid") else "user"
        fallback = Path(tempfile.gettempdir()) / f"homunculus_hook_state_{uid_suffix}"
        try:
            fallback.mkdir(parents=True, exist_ok=True)
            return fallback
        except OSError:
            return None


def _safe_conv_id(conv_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", conv_id or "default")[:64] or "default"


def _load_hook_state(conv_id: str) -> dict[str, Any]:
    try:
        d = _hook_state_dir()
        if d is None:
            return {}
        p = d / f"{_safe_conv_id(conv_id)}.json"
        if p.is_file():
            obj = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(obj, dict):
                return obj
    except (OSError, json.JSONDecodeError):
        pass
    return {}


def _save_hook_state(conv_id: str, state: dict[str, Any]) -> None:
    try:
        d = _hook_state_dir()
        if d is None:
            return
        p = d / f"{_safe_conv_id(conv_id)}.json"
        tmp = d / f".{_safe_conv_id(conv_id)}.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(state), encoding="utf-8")
        tmp.replace(p)
        # Opportunistically prune stale state files (>7d) without slowing down the hook.
        now = time.time()
        for old in d.glob("*.json"):
            if old.name == p.name:
                continue
            try:
                if (now - old.stat().st_mtime) > _HOOK_STATE_TTL_S:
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
        detected_root, detected_active = _resolve_installed_root()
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
                        f"scripts/install.py (or follow HOMUNCULUS_UPDATE.md). Note: <memory_root> is "
                        f"always writable and never guarded."
                    ),
                }
        return {"decision": "allow", "reason": ""}

    if tool_name in SHELL_TOOLS:
        cmd = str(tool_input.get("CommandLine") or tool_input.get("command") or "").strip()
        if not cmd:
            return {"decision": "allow", "reason": ""}
        if _is_blessed_installer_command(cmd, cwd=cwd, installed_root=installed_root):
            return {"decision": "allow", "reason": ""}
        if _is_installed_skill_script_command(cmd, cwd=cwd, installed_root=installed_root):
            return {"decision": "allow", "reason": ""}
        if (
            (_SHELL_MUTATION_RE.search(cmd) or _is_unverified_script_or_inline_exec(cmd))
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


def _safe_pos_int(val: Any) -> int:
    try:
        n = int(val)
        return n if n > 0 else 0
    except (TypeError, ValueError):
        return 0


def _safe_pos_float(val: Any) -> float:
    try:
        n = float(val)
        return n if n > 0.0 else 0.0
    except (TypeError, ValueError):
        return 0.0


def _scan_transcript_compaction(transcript_path: str, prev_offset: int) -> tuple[int, bool]:
    """Incrementally scan newly appended JSONL lines (<0.1ms, zero JSON parses on normal turns) for compaction."""
    if not transcript_path:
        return prev_offset, False
    try:
        p = Path(transcript_path).expanduser()
        if not p.is_file():
            return prev_offset, False
        size = p.stat().st_size
    except OSError:
        return prev_offset, False

    if size == prev_offset:
        return prev_offset, False

    def _scan_range(
        start_pos: int,
        end_pos: int,
        skip_first_partial: bool,
        *,
        track_planner: bool,
    ) -> tuple[int, bool, bool]:
        comp = False
        saw_planner = False
        pos = start_pos
        with p.open("rb") as fh:
            fh.seek(start_pos)
            if skip_first_partial and start_pos > 0:
                skipped = fh.readline()
                if not skipped.endswith(b"\n"):
                    return start_pos, False, False
                pos = fh.tell()
            while pos < end_pos:
                raw = fh.readline()
                if not raw or not raw.endswith(b"\n"):
                    break
                pos = fh.tell()
                is_comp_cand = b"CHECKPOINT" in raw or b"compact_boundary" in raw
                is_turn_cand = (track_planner or comp) and (
                    b"PLANNER_RESPONSE" in raw or b'"assistant"' in raw
                )
                if not is_comp_cand and not is_turn_cand:
                    continue
                try:
                    obj = json.loads(raw.decode("utf-8", errors="replace"))
                except (json.JSONDecodeError, ValueError):
                    continue
                if not isinstance(obj, dict):
                    continue
                tp = str(obj.get("type") or "")
                if tp in _COMPACTION_TYPES or obj.get("subtype") == "compact_boundary":
                    comp = True
                    continue
                if tp in ("PLANNER_RESPONSE", "assistant"):
                    saw_planner = True
                    comp = False
        return pos, comp, saw_planner

    try:
        # Incremental forward scan when continuing from a valid prior offset.
        if 0 < prev_offset < size:
            end_pos, compacted, _ = _scan_range(prev_offset, size, False, track_planner=False)
            return end_pos, compacted
        # Full scan for small/moderate transcripts (<= 2 MB).
        if size <= _TRANSCRIPT_INITIAL_SKIP_BYTES:
            end_pos, compacted, _ = _scan_range(0, size, False, track_planner=True)
            return end_pos, compacted
        # Progressive backward tail expansion (256 KB -> 1 MB -> 4 MB) so giant tool spills
        # near EOF never blind compaction detection while common cases stop in window 0.
        final_offset = size
        prev_win_start = size
        for idx, win_bytes in enumerate(_TRANSCRIPT_TAIL_WINDOWS):
            win_start = max(0, size - win_bytes)
            end_pos, compacted, saw_planner = _scan_range(
                win_start,
                prev_win_start,
                win_start > 0,
                track_planner=True,
            )
            if idx == 0:
                final_offset = end_pos
            if compacted or saw_planner or win_start == 0:
                return final_offset, compacted
            prev_win_start = win_start
        return final_offset, False
    except OSError:
        return prev_offset, False


def _working_ledger_notice(artifact_dir_raw: str, *, min_mtime: float = 0.0) -> tuple[str | None, float]:
    """Return a 1-line post-compaction recovery notice only if scratch/working_ledger.md is fresh and non-empty."""
    if not artifact_dir_raw:
        return None, 0.0
    try:
        ledger = Path(artifact_dir_raw).expanduser() / "scratch" / "working_ledger.md"
        if not ledger.is_file():
            return None, 0.0
        st = ledger.stat()
        if st.st_size <= 0:
            return None, 0.0
        if min_mtime > 0.0 and st.st_mtime <= min_mtime:
            return None, st.st_mtime
        kb = max(0.1, round(st.st_size / 1024.0, 1))
        return (
            f"[HOMUNCULUS POST-COMPACT] {ledger} ({kb} KB) detected — "
            "read once to restore exact file anchors, dead-ends, and verification receipts.",
            st.st_mtime,
        )
    except OSError:
        return None, 0.0


def _handoff_staleness_notice(cwd: Path | None = None) -> str | None:
    """Return a 1-line Turn-1 handoff-staleness reminder when active repo drifted (0 SQLite, fail-open)."""
    try:
        from homunculus.config import load_config, resolve_memory_root
        from homunculus.memory.hygiene import check_handoff_staleness

        mem_root = resolve_memory_root(cwd)
        if mem_root is None or not mem_root.is_dir():
            return None
        cfg, _ = load_config(cwd)
        wd_cfg = cfg.get("handoff_watchdog") if isinstance(cfg.get("handoff_watchdog"), dict) else {}
        if wd_cfg.get("enabled") is False:
            return None
        min_c = int(wd_cfg.get("min_commits", 1))
        dirty_d = int(wd_cfg.get("dirty_age_days", 3))
        res = check_handoff_staleness(mem_root, cwd, min_commits=max(1, min_c), dirty_age_days=max(1, dirty_d))
        notice = res.get("notice")
        return str(notice) if isinstance(notice, str) and notice.strip() else None
    except (OSError, ValueError, TypeError, RuntimeError):
        return None


def _weekly_cleanup_notice(cwd: Path | None = None) -> str | None:
    """Return a 1-line Turn-1 weekly cleanup reminder strictly when pending (0 SQLite, fail-open)."""
    try:
        from homunculus.config import resolve_memory_root

        mem_root = resolve_memory_root(cwd)
        if mem_root is None or not mem_root.is_dir():
            return None
        from homunculus.memory.hygiene import check_weekly_cleanup

        # Use the canonical cross-runner weekly state dir (independent of PLUGIN_DATA)
        # so CLI/MCP `--ack` clears the exact state file read by hooks.
        res = check_weekly_cleanup(mem_root)
        notice = res.get("notice")
        return str(notice) if isinstance(notice, str) and notice.strip() else None
    except Exception:
        return None


def format_session_start_banner(cwd: Path | None = None) -> str:
    """Format the 1-line SessionStart status banner."""
    st = get_runtime_status(cwd)
    packs_str = ",".join(st["packs"])
    mem_label = st["memory_root"] if st["memory_exists"] else "uninitialized"
    embed_tag = "+embed" if st["embeddings_enabled"] else ""
    return (
        f"HOMUNCULUS=READY (v{st['version']}) | "
        f"Memory: {mem_label} (FTS5{embed_tag}) | "
        f"Packs: {packs_str} | CoreGuard: {st['core_guard']}"
    )


def handle_hook_payload(payload: dict[str, Any]) -> tuple[int, dict[str, Any] | str | None]:
    """Dispatch a hook payload and return (exit_code, response)."""
    event = str(
        payload.get("hook_event_name")
        or payload.get("hookEventName")
        or payload.get("event")
        or ""
    ).strip()
    cwd = _extract_cwd(payload)
    is_agy = _is_antigravity_payload(payload)
    conv_id = str(payload.get("conversationId") or payload.get("session_id") or "").strip()

    if event == "SessionStart":
        if is_agy:
            # Defer Turn-1/post-compaction banner to PreInvocation per LL-HOST-01.
            if conv_id:
                prev = _load_hook_state(conv_id)
                _save_hook_state(
                    conv_id,
                    {
                        **prev,
                        "pending_notice": True,
                        "pending_compact": bool(prev.get("notified")) or bool(prev.get("pending_compact")),
                        "updated_at": time.time(),
                    },
                )
            return 0, {}
        banner = format_session_start_banner(cwd)
        if str(payload.get("source") or "").strip().lower() == "compact":
            return 0, banner
        extra = [n for n in (_weekly_cleanup_notice(cwd), _handoff_staleness_notice(cwd)) if n]
        return 0, ("\n".join([banner, *extra]) if extra else banner)

    if event == "PreInvocation":
        banner = format_session_start_banner(cwd)
        tr_path = str(payload.get("transcriptPath") or payload.get("transcript_path") or "").strip()
        art_dir = str(payload.get("artifactDirectoryPath") or payload.get("artifact_directory_path") or "").strip()

        if is_agy:
            if conv_id:
                prev = _load_hook_state(conv_id)
                prev_offset = _safe_pos_int(prev.get("transcript_offset"))
                prev_compact_ts = _safe_pos_float(prev.get("last_compact_ts"))
                new_offset, tr_compacted = _scan_transcript_compaction(tr_path, prev_offset)
                compacted = tr_compacted or (not tr_path and bool(prev.get("pending_compact")))
                last_compact_ts = prev_compact_ts

                is_fresh_turn1 = not prev.get("notified")
                should_emit_banner = (
                    is_fresh_turn1
                    or compacted
                    or bool(prev.get("pending_notice"))
                    or prev.get("banner") != banner
                )
                messages: list[str] = []
                if should_emit_banner:
                    messages.append(banner)
                if is_fresh_turn1 and not compacted:
                    wk_note = _weekly_cleanup_notice(cwd)
                    if wk_note:
                        messages.append(wk_note)
                    hs_note = _handoff_staleness_notice(cwd)
                    if hs_note:
                        messages.append(hs_note)
                if compacted:
                    rec_note, ledger_mtime = _working_ledger_notice(art_dir, min_mtime=prev_compact_ts)
                    if rec_note:
                        messages.append(rec_note)
                    last_compact_ts = max(time.time(), prev_compact_ts, ledger_mtime)

                state_changed = (
                    should_emit_banner
                    or compacted
                    or new_offset != prev_offset
                    or last_compact_ts != prev_compact_ts
                )
                if state_changed:
                    _save_hook_state(
                        conv_id,
                        {
                            "notified": True,
                            "pending_notice": False,
                            "pending_compact": False,
                            "banner": banner,
                            "transcript_offset": new_offset,
                            "last_compact_ts": last_compact_ts,
                            "updated_at": time.time(),
                        },
                    )
                if not messages:
                    return 0, {}
                return 0, {
                    "injectSteps": [
                        {
                            "systemMessage": {
                                "systemMessage": "\n".join(messages),
                            }
                        }
                    ]
                }
            else:
                inv_num = payload.get("invocationNum")
                try:
                    inv_int = int(inv_num) if inv_num is not None else 0
                except (TypeError, ValueError):
                    inv_int = 0
                if inv_int > 1:
                    return 0, {}
                extra = [n for n in (_weekly_cleanup_notice(cwd), _handoff_staleness_notice(cwd)) if n]
                msg_text = "\n".join([banner, *extra]) if extra else banner
                return 0, {
                    "injectSteps": [
                        {
                            "systemMessage": {
                                "systemMessage": msg_text,
                            }
                        }
                    ]
                }
        return 0, {"systemMessage": banner}

    if event == "PreToolUse":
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

    return 0, ({} if is_agy else None)


def _read_bounded_stdin() -> str:
    """Read up to _MAX_HOOK_STDIN_BYTES safely without crashing on binary/BOM/oversize input."""
    try:
        buf = getattr(sys.stdin, "buffer", None)
        if buf is not None:
            raw_bytes = buf.read(_MAX_HOOK_STDIN_BYTES + 1)
            if isinstance(raw_bytes, (bytes, bytearray)):
                if len(raw_bytes) > _MAX_HOOK_STDIN_BYTES:
                    return ""
                return raw_bytes.decode("utf-8", errors="replace").lstrip("\ufeff").strip()
            raw_str = str(raw_bytes)
            return "" if len(raw_str) > _MAX_HOOK_STDIN_BYTES else raw_str.lstrip("\ufeff").strip()
        raw_str = sys.stdin.read(_MAX_HOOK_STDIN_BYTES + 1)
        return "" if len(raw_str) > _MAX_HOOK_STDIN_BYTES else raw_str.lstrip("\ufeff").strip()
    except (OSError, UnicodeDecodeError, ValueError):
        return ""


def main() -> int:
    """Read hook JSON payload from stdin and emit response."""
    ensure_utf8_stdio()
    raw = _read_bounded_stdin() if not sys.stdin.isatty() else ""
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

    rc, out = handle_hook_payload(payload)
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


if __name__ == "__main__":
    raise SystemExit(main())
