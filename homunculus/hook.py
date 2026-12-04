"""Antigravity & Claude Code hook handler for Homunculus v2.

Responsibilities:
1. SessionStart: emit a concise, 1-line live status banner (zero Apprentice coupling).
2. PreToolUse (homunculus-guard): block ad-hoc edits/mutations to the installed
   Homunculus runtime copy while explicitly allowing scripts/install.py and
   never restricting <memory_root>/.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Any

from homunculus.config import get_runtime_status, load_install_manifest, resolve_runtime_root

FILE_MUTATING_TOOLS: frozenset[str] = frozenset(
    {
        "edit_file",
        "write_file",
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
    r"(?:^|[;&|]\s*|\s)(?:rm|mv|cp|chmod|chown|touch|truncate|dd|tee|ln|unlink|rmdir|mkdir)\b"
    r"|\bsed\s+-[^\s]*i"
    r"|\bperl\s+-[^\s]*i"
    r"|\bgit\s+(?:checkout|reset|clean|apply|rm|mv)\b"
    r"|(?:^|[^0-9])>{1,2}\s*\S"
    r"|\bpython3?\s+.*-c\b.*(?:open\(|write_text|write_bytes|unlink|rmtree|chmod|rename|replace)",
    re.IGNORECASE,
)

# Blessed installer entrypoints allowed to atomically upgrade/reconfigure the installed runtime.
# Strictly forbids shell chaining operators so a chained command cannot piggyback on install.py.
_SHELL_CHAIN_RE = re.compile(r"[;&|`]|(?:\$\()")
_BLESSED_INSTALLER_NAMES: frozenset[str] = frozenset({"install.py", "install.sh", "install.ps1"})
_BLESSED_RUNNERS: frozenset[str] = frozenset({"python", "python3", "py", "bash", "sh", "pwsh", "powershell", "powershell.exe"})


def _is_blessed_installer_command(command: str) -> bool:
    """Return True only if command is a single, unchained invocation of Homunculus's installer."""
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
    # Skip interpreter flags (e.g., -B, -u) before the script path.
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
        return norm.endswith("scripts/install.py") or norm == "scripts/install.py"
    return True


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
    except ValueError:
        return False


def _extract_tool_name(payload: dict[str, Any]) -> str:
    return str(
        payload.get("tool_name")
        or payload.get("toolName")
        or payload.get("tool")
        or ""
    ).strip()


def _extract_tool_input(payload: dict[str, Any]) -> dict[str, Any]:
    raw = payload.get("tool_input") or payload.get("toolInput") or payload.get("input") or {}
    return raw if isinstance(raw, dict) else {}


def _extract_file_paths(tool_input: dict[str, Any]) -> list[str]:
    paths: list[str] = []
    for key in ("Path", "path", "file_path", "filePath", "TargetFile", "target_file"):
        val = tool_input.get(key)
        if isinstance(val, str) and val.strip():
            paths.append(val.strip())
    return paths


def _command_targets_installed_root(command: str, installed_root: Path) -> bool:
    """Return True if a shell command references a path inside installed_root."""
    root_resolved = installed_root.resolve()
    root_str = str(root_resolved)
    if root_str in command:
        return True
    # Also check ~-prefixed or tokenized path arguments.
    try:
        tokens = shlex.split(command)
    except ValueError:
        tokens = command.split()
    for tok in tokens:
        cleaned = tok.strip("\"'`()[]{};,&|<>")
        if not cleaned or cleaned.startswith("-"):
            continue
        if "/" in cleaned or "\\" in cleaned or cleaned.startswith("~"):
            try:
                candidate = Path(cleaned).expanduser()
                if candidate.is_absolute() and _is_within(candidate, root_resolved):
                    return True
            except OSError:
                continue
    return False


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

    if tool_name in FILE_MUTATING_TOOLS:
        for raw_path in _extract_file_paths(tool_input):
            candidate = Path(raw_path).expanduser()
            if not candidate.is_absolute():
                cwd = Path(str(payload.get("cwd") or Path.cwd())).expanduser()
                candidate = cwd / candidate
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
        # Allow single, unchained blessed installer invocations for AI-guided install/upgrade.
        if _is_blessed_installer_command(cmd):
            return {"decision": "allow", "reason": ""}
        if _SHELL_MUTATION_RE.search(cmd) and _command_targets_installed_root(cmd, installed_root):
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
    cwd_raw = payload.get("cwd")
    cwd = Path(cwd_raw).expanduser() if isinstance(cwd_raw, str) and cwd_raw.strip() else None

    if event == "SessionStart":
        return 0, format_session_start_banner(cwd)

    if event == "PreInvocation":
        # Pure systemMessage string without metadata per Antigravity hook protobuf contract.
        return 0, {"systemMessage": format_session_start_banner(cwd)}

    if event == "PreToolUse":
        result = evaluate_pre_tool_use(payload)
        if result["decision"] == "block":
            return 2, {
                "decision": "block",
                "reason": result["reason"],
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": result["reason"],
                },
            }
        return 0, None

    return 0, None


def main() -> int:
    """Read hook JSON payload from stdin and emit response."""
    raw = sys.stdin.read().strip() if not sys.stdin.isatty() else ""
    if not raw:
        print(format_session_start_banner())
        return 0
    try:
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            return 0
    except json.JSONDecodeError:
        return 0

    rc, out = handle_hook_payload(payload)
    if isinstance(out, str) and out:
        print(out)
    elif isinstance(out, dict):
        print(json.dumps(out))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
