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
import shlex
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

_RUNTIME_ROOT_STR = str(Path(__file__).resolve().parent.parent)
if _RUNTIME_ROOT_STR not in sys.path:
    sys.path.insert(0, _RUNTIME_ROOT_STR)

from homunculus.config import get_runtime_status, load_install_manifest, resolve_runtime_root

_MAX_HOOK_STDIN_BYTES = 4 * 1024 * 1024
_HOOK_STATE_TTL_S = 7 * 86400.0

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

# Shell tokens that indicate a potentially mutating command.
_SHELL_MUTATION_RE = re.compile(
    r"(?:^|[;&|\r\n]\s*|\s)(?:rm|mv|cp|chmod|chown|touch|truncate|dd|tee|ln|unlink|rmdir|mkdir|rsync|patch|install|tar|unzip)\b"
    r"|\bsed\s+(?:-[^\s]*i|--in-place)\b"
    r"|\bperl\s+-[^\s]*i"
    r"|\bfind\b[^\r\n]*(?:-delete\b|-exec(?:dir)?\b)"
    r"|\bgit\s+(?:checkout|reset|clean|apply|rm|mv)\b"
    r"|(?:^|[^0-9])>{1,2}\s*\S"
    r"|\bpython3?(?:\.\d+)?\b[\s\S]*(?:(?:-c\b|<<)[\s\S]*(?:open\(|write_text|write_bytes|unlink|remove|rmtree|chmod|rename|replace|copy|move|os\.|shutil\.|Path\())",
    re.IGNORECASE,
)

# Detects non-blessed script execution (e.g. fake /tmp/install.py or /tmp/patch.sh) passing installed_root as an arg.
_UNVERIFIED_SCRIPT_EXEC_RE = re.compile(
    r"(?:^|[;&|\r\n]\s*)(?:python3?(?:\.\d+)?|py|bash|sh|pwsh|powershell(?:\.exe)?)\s+(?:-[A-Za-z0-9]+\s+)*(?!-m\b|-c\b|-)(?:[^\s;&|\r\n]+\.(?:py|sh|ps1))\b",
    re.IGNORECASE,
)

# Blessed installer entrypoints allowed to atomically upgrade/reconfigure the installed runtime.
# Strictly forbids shell chaining operators (including newlines/redirections) so nothing piggybacks on install.py.
_SHELL_CHAIN_RE = re.compile(r"[;&|`><\r\n]|(?:\$\()")
_BLESSED_INSTALLER_NAMES: frozenset[str] = frozenset({"install.py", "install.sh", "install.ps1"})
_BLESSED_RUNNERS: frozenset[str] = frozenset({"python", "python3", "py", "bash", "sh", "pwsh", "powershell", "powershell.exe"})


def _expand_path(raw: str, cwd: Path | None = None) -> Path:
    """Expand env vars ($HOME, ${HOME}, %USERPROFILE%), ~, and relative paths against cwd."""
    expanded = os.path.expandvars(raw)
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


def _is_blessed_installer_command(command: str, *, cwd: Path | None = None, installed_root: Path | None = None) -> bool:
    """Return True only if command is a single, unchained invocation of a verified Homunculus installer."""
    if _SHELL_CHAIN_RE.search(command):
        return False
    try:
        tokens = shlex.split(command)
    except ValueError:
        return False
    if len(tokens) < 2:
        return False
    runner = Path(tokens[0]).name.lower()
    if runner not in _BLESSED_RUNNERS:
        return False
    idx = 1
    while idx < len(tokens) and tokens[idx].startswith("-"):
        idx += 1
    if idx >= len(tokens):
        return False
    script_tok = tokens[idx]
    script_name = Path(script_tok).name.lower()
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


def _extract_cwd(payload: dict[str, Any]) -> Path | None:
    cwd_raw = payload.get("cwd")
    if isinstance(cwd_raw, str) and cwd_raw.strip():
        return _expand_path(cwd_raw.strip())
    ws_paths = payload.get("workspacePaths")
    if isinstance(ws_paths, list):
        for item in ws_paths:
            if isinstance(item, str) and item.strip():
                return _expand_path(item.strip())
    return None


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
    """Return True if a shell command references a path inside installed_root (including $HOME, ~, relative cwd, symlinks)."""
    root_resolved = installed_root.resolve()
    root_str = str(root_resolved)
    expanded_cmd = os.path.expandvars(command)
    if root_str in command or root_str in expanded_cmd:
        return True
    if cwd is not None and _is_within(cwd, root_resolved):
        return True
    try:
        tokens = shlex.split(expanded_cmd)
    except ValueError:
        tokens = expanded_cmd.split()
    for tok in tokens:
        cleaned = tok.strip("\"'`()[]{};,&|<>")
        if not cleaned or cleaned.startswith("-"):
            continue
        # Handle flag=value tokens (e.g., --target=/path/to/plugins/homunculus)
        parts = [cleaned]
        if "=" in cleaned:
            parts.append(cleaned.split("=", 1)[1].strip("\"'"))
        for part in parts:
            if not part or part.startswith("-"):
                continue
            if "/" in part or "\\" in part or part.startswith("~") or part.startswith("."):
                try:
                    candidate = _expand_path(part, cwd=cwd)
                    if _is_within(candidate, root_resolved):
                        return True
                except OSError:
                    continue
    return False


def _hook_state_dir() -> Path:
    base_env = os.environ.get("HOMUNCULUS_HOOK_STATE_DIR") or os.environ.get("PLUGIN_DATA")
    if base_env:
        d = Path(base_env).expanduser() / "hook_state"
    else:
        d = Path.home() / ".cache" / "homunculus" / "hook_state"
    try:
        d.mkdir(parents=True, exist_ok=True)
        return d
    except OSError:
        fallback = Path(tempfile.gettempdir()) / "homunculus_hook_state"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


def _safe_conv_id(conv_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", conv_id or "default")[:64] or "default"


def _load_hook_state(conv_id: str) -> dict[str, Any]:
    try:
        p = _hook_state_dir() / f"{_safe_conv_id(conv_id)}.json"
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
    cwd = _extract_cwd(payload) or Path.cwd()

    if tool_name in FILE_MUTATING_TOOLS:
        for raw_path in _extract_file_paths(tool_input):
            candidate = _expand_path(raw_path, cwd=cwd)
            if _is_within(candidate, installed_root):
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
        if (
            (_SHELL_MUTATION_RE.search(cmd) or _UNVERIFIED_SCRIPT_EXEC_RE.search(cmd))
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
                _save_hook_state(conv_id, {**prev, "pending_notice": True, "updated_at": time.time()})
            return 0, {}
        return 0, format_session_start_banner(cwd)

    if event == "PreInvocation":
        banner = format_session_start_banner(cwd)
        if is_agy:
            if conv_id:
                prev = _load_hook_state(conv_id)
                should_emit = (
                    not prev.get("notified")
                    or bool(prev.get("pending_notice"))
                    or prev.get("banner") != banner
                )
                if not should_emit:
                    return 0, {}
                _save_hook_state(
                    conv_id,
                    {"notified": True, "pending_notice": False, "banner": banner, "updated_at": time.time()},
                )
            else:
                inv_num = payload.get("invocationNum")
                try:
                    inv_int = int(inv_num) if inv_num is not None else 0
                except (TypeError, ValueError):
                    inv_int = 0
                if inv_int > 1:
                    return 0, {}
            return 0, {
                "injectSteps": [
                    {
                        "systemMessage": {
                            "systemMessage": banner,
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
