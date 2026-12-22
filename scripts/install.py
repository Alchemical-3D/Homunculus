#!/usr/bin/env python3
"""Cross-OS pure-stdlib installer for Homunculus v2.

Installs Homunculus as a self-contained, read-only (0444) plugin/package copy
while leaving the Git source repository and <memory_root>/ 100% writable.
Supports Antigravity, Claude Code, Cursor, and Generic (AGENTS.md) layouts.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import ntpath
import os
import posixpath
import shutil
import stat
import sys
import time
from pathlib import Path
from typing import Any, Callable, TypeVar

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from homunculus import PACKAGE_NAME, __version__
from homunculus.config import MANIFEST_FILENAME, PACK_SKILLS, parse_packs
from homunculus.proc_utils import run_git
from homunculus.shell import ensure_utf8_stdio, looks_like_windows_path

_T = TypeVar("_T")
_RETRYABLE_WINERRORS: frozenset[int] = frozenset({5, 32, 33})
_LEGACY_HOMUNCULUS_SYMLINK_NAMES: frozenset[str] = frozenset(
    {
        "co-engineering-partner.md",
        "homunculus.md",
        "project-memory",
        "session-handoff",
        "subagent-orchestrator",
        "doc-and-card-studio",
        "teach-me",
        "author-voice-cadence",
        *(skill.lower() for skills in PACK_SKILLS.values() for skill in skills),
    }
)


def _default_plugin_dir(client: str, *, home: Path | None = None) -> Path:
    base_home = (home or Path.home()).expanduser().resolve()
    if client == "antigravity":
        return base_home / ".gemini" / "config" / "plugins" / PACKAGE_NAME
    if client == "claude":
        return base_home / ".claude" / "plugins" / PACKAGE_NAME
    if client == "cursor":
        return base_home / ".cursor" / PACKAGE_NAME
    if client == "pi":
        return base_home / ".pi" / "agent" / PACKAGE_NAME
    return base_home / ".local" / "share" / PACKAGE_NAME


def _pi_settings_path(dest: Path) -> Path | None:
    """Return Pi agent settings.json when dest lives inside a Pi agent directory."""
    parent = dest.parent
    if (parent.name == "agent" and parent.parent.name == ".pi") or (parent / "settings.json").is_file():
        return parent / "settings.json"
    return None


def _sync_pi_settings_package(dest: Path, *, add: bool) -> bool:
    """Idempotently register or unregister `dest` in Pi's settings.json `packages` array."""
    settings_path = _pi_settings_path(dest)
    if settings_path is None:
        return False
    dest_str = str(dest.resolve(strict=False))
    data: dict[str, Any] = {}
    if settings_path.is_file():
        try:
            loaded = json.loads(settings_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, json.JSONDecodeError):
            return False
    elif not add:
        return False

    raw_pkgs = data.get("packages")
    pkgs: list[Any] = list(raw_pkgs) if isinstance(raw_pkgs, list) else []

    def _matches_dest(entry: Any) -> bool:
        raw = entry.get("source") if isinstance(entry, dict) else entry
        if not isinstance(raw, str) or not raw.strip():
            return False
        try:
            return str(Path(raw).expanduser().resolve(strict=False)) == dest_str
        except OSError:
            return raw.strip() == dest_str

    changed = False
    if add:
        if not any(_matches_dest(e) for e in pkgs):
            pkgs.append(dest_str)
            data["packages"] = pkgs
            changed = True
    else:
        filtered = [e for e in pkgs if not _matches_dest(e)]
        if len(filtered) != len(pkgs):
            if filtered:
                data["packages"] = filtered
            else:
                data.pop("packages", None)
            changed = True

    if changed:
        settings_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = settings_path.parent / f".settings.json.tmp.{os.getpid()}"
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(settings_path)
    return changed


def _probe_repo_git(repo_root: Path) -> dict[str, Any]:
    """Read-only git provenance check (works cleanly on both git clones and release archives)."""
    if not (repo_root / ".git").exists():
        return {
            "install_method": "archive",
            "git_sha": None,
            "git_branch": None,
            "git_tag": None,
            "worktree_dirty": False,
            "dirty_files": [],
        }

    def _run_git(*args: str) -> str | None:
        rc, out = run_git(repo_root, list(args), timeout_s=5.0)
        return out if rc == 0 else None

    sha = _run_git("rev-parse", "--short=12", "HEAD")
    branch = _run_git("rev-parse", "--abbrev-ref", "HEAD")
    tag = _run_git("describe", "--tags", "--exact-match", "HEAD")
    status_raw = _run_git("status", "--porcelain")
    dirty_files = [line.strip() for line in (status_raw or "").splitlines() if line.strip()]
    return {
        "install_method": "git" if sha else "archive",
        "git_sha": sha,
        "git_branch": branch,
        "git_tag": tag,
        "worktree_dirty": bool(dirty_files),
        "dirty_files": dirty_files,
    }


def _is_homunculus_owned_dir(path: Path) -> bool:
    """Return True only when path contains a genuine Homunculus manifest or plugin.json."""
    if not path.is_dir() or path.is_symlink():
        return False
    mp = path / MANIFEST_FILENAME
    if mp.is_file() and not mp.is_symlink():
        try:
            data = json.loads(mp.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("package") == PACKAGE_NAME:
                return True
        except (OSError, json.JSONDecodeError):
            pass
    pj = path / "plugin.json"
    if pj.is_file() and not pj.is_symlink():
        try:
            data = json.loads(pj.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("name") == PACKAGE_NAME:
                return True
        except (OSError, json.JSONDecodeError):
            pass
    return False


def _is_same_or_within(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def _is_homunculus_source_repo(path: Path) -> bool:
    return (
        path.is_dir()
        and (path / "homunculus" / "__init__.py").is_file()
        and (path / "plugin" / "plugin.json").is_file()
    )


def _is_homunculus_symlink(path: Path) -> bool:
    """Return True only if symlink at `path` points to a Homunculus install/repo or is a dangling `homunculus` link."""
    if not path.is_symlink():
        return False
    try:
        resolved = path.resolve(strict=True)
    except OSError:
        # Dangling symlink: allow unlinking only if the link itself is explicitly named `homunculus`.
        return path.name.lower() == PACKAGE_NAME
    return _is_homunculus_owned_dir(resolved) or _is_homunculus_source_repo(resolved)


def _normalize_target_no_follow(raw: Path, *, action: str) -> Path:
    """Resolve parent symlinks without following a symlink at the final path component."""
    abs_p = Path(os.path.abspath(str(raw.expanduser())))
    if abs_p == abs_p.parent:
        raise ValueError(f"[SAFETY BLOCK] Refusing to {action} at filesystem root: {abs_p}")
    return abs_p.parent.resolve() / abs_p.name


def _forbidden_container_dirs(home: Path) -> set[Path]:
    """Client container directories that hold sibling plugins/configs and must never be targeted directly."""
    return {
        home / ".gemini",
        home / ".gemini" / "config",
        home / ".gemini" / "config" / "plugins",
        home / ".claude",
        home / ".claude" / "plugins",
        home / ".cursor",
        home / ".pi",
        home / ".pi" / "agent",
        home / ".pi" / "agent" / "extensions",
        home / ".pi" / "agent" / "skills",
        home / ".local",
        home / ".local" / "share",
    }


def _looks_like_memory_vault(path: Path) -> bool:
    if path.is_symlink() or not path.is_dir():
        return False
    if (path / ".cache" / "memory_fts.db").is_file() or (path / ".cache" / "index.db").is_file():
        return True
    if (path / "Projects").is_dir() and (path / "Principles").is_dir():
        return True
    return (path / "projects").is_dir() and (path / "global").is_dir()


def _assert_safe_rmtree_path(path: Path) -> None:
    """Defense-in-depth floor inside _rmtree_safe preventing catastrophic deletes of root/home/repo."""
    if path.is_symlink():
        return
    try:
        resolved = path.resolve()
    except OSError:
        return
    if resolved == resolved.parent:
        raise ValueError(f"[SAFETY BLOCK] Refusing recursive delete on filesystem root: {resolved}")
    home_res = Path.home().expanduser().resolve()
    if resolved == home_res or _is_same_or_within(home_res, resolved):
        raise ValueError(f"[SAFETY BLOCK] Refusing recursive delete on home directory or ancestor: {resolved}")
    repo_res = REPO_ROOT.resolve()
    if resolved == repo_res or _is_same_or_within(repo_res, resolved):
        raise ValueError(f"[SAFETY BLOCK] Refusing recursive delete on Homunculus source repository: {resolved}")


def _validate_target_dir(dest: Path, *, action: str) -> None:
    """Fail-closed ownership & blast-radius gate for install and uninstall target paths."""
    if dest == dest.parent:
        raise ValueError(f"[SAFETY BLOCK] Refusing to {action} at filesystem root: {dest}")

    home_res = Path.home().expanduser().resolve()
    if dest == home_res or _is_same_or_within(home_res, dest):
        raise ValueError(f"[SAFETY BLOCK] Refusing to {action} at user home directory or ancestor: {dest}")

    if dest in _forbidden_container_dirs(home_res):
        raise ValueError(
            f"[SAFETY BLOCK] Refusing to {action} directly on client container directory {dest}. "
            f"Target the dedicated '{PACKAGE_NAME}' subdirectory (e.g. {dest / PACKAGE_NAME})."
        )

    repo_res = REPO_ROOT.resolve()
    if _is_same_or_within(dest, repo_res) or _is_same_or_within(repo_res, dest):
        raise ValueError(
            f"[SAFETY BLOCK] Refusing to {action} targeting the Homunculus source repository ({repo_res}): {dest}"
        )

    # Check symlink BEFORE dereferencing so a symlink target is never wiped.
    if dest.is_symlink():
        if not _is_homunculus_symlink(dest):
            raise ValueError(
                f"[SAFETY BLOCK] Refusing to {action} non-Homunculus symlink {dest}. "
                "Remove or retarget it manually."
            )
        return

    if dest.exists() and not dest.is_dir():
        raise ValueError(f"[SAFETY BLOCK] Refusing to {action} non-directory file: {dest}")

    if not dest.is_dir():
        return

    dest_res = dest.resolve()
    if (dest_res / ".git").exists():
        raise ValueError(f"[SAFETY BLOCK] Refusing to {action} a Git repository directory: {dest_res}")

    if _looks_like_memory_vault(dest_res):
        raise ValueError(f"[SAFETY BLOCK] Refusing to {action} a user memory vault directory: {dest_res}")

    if action == "uninstall":
        if not _is_homunculus_owned_dir(dest_res):
            raise ValueError(
                f"[SAFETY BLOCK] Refusing to uninstall {dest_res}: missing Homunculus manifest/plugin.json ownership proof."
            )
    elif action == "install":
        if not _is_homunculus_owned_dir(dest_res):
            try:
                has_entries = any(dest_res.iterdir())
            except OSError:
                has_entries = True
            if has_entries:
                raise ValueError(
                    f"[SAFETY BLOCK] Refusing to overwrite non-empty, non-Homunculus directory: {dest_res}. "
                    "Choose a dedicated subdirectory (e.g. .../homunculus) or empty target."
                )


def _make_writable_recursive(path: Path) -> None:
    """Clear read-only bits recursively without following symlinks (Linux/macOS/Windows NTFS safe)."""
    if path.is_symlink() or not path.exists():
        return
    for root, dirs, files in os.walk(path, followlinks=False):
        root_p = Path(root)
        for item in (root_p, *(root_p / d for d in dirs)):
            if item.is_symlink():
                continue
            try:
                os.chmod(item, item.stat().st_mode | stat.S_IWUSR | stat.S_IRUSR | stat.S_IXUSR)
            except OSError:
                pass
        for name in files:
            fp = root_p / name
            if fp.is_symlink():
                continue
            try:
                os.chmod(fp, fp.stat().st_mode | stat.S_IWUSR | stat.S_IRUSR)
            except OSError:
                pass


def _is_retryable_fs_error(exc: OSError) -> bool:
    return isinstance(exc, PermissionError) or getattr(exc, "winerror", None) in _RETRYABLE_WINERRORS


def _retry_fs_op(fn: Callable[[], _T], *, retries: int = 8, base_delay: float = 0.05) -> _T:
    """Retry transient Windows Defender / editor-watcher locks (WinError 5/32/33) with bounded backoff."""
    for attempt in range(retries):
        try:
            return fn()
        except OSError as exc:
            if attempt + 1 >= retries or not _is_retryable_fs_error(exc):
                raise
            time.sleep(min(0.4, base_delay * (2**attempt)))
    return fn()


def _rmtree_safe(path: Path) -> None:
    if not path.exists() and not path.is_symlink():
        return
    if path.is_symlink():
        _retry_fs_op(lambda: path.unlink() if path.is_symlink() else None)
        return
    _assert_safe_rmtree_path(path)
    if path.is_file():
        def _unlink_one() -> None:
            try:
                os.chmod(path, stat.S_IWUSR | stat.S_IRUSR)
            except OSError:
                pass
            if path.exists():
                path.unlink()

        _retry_fs_op(_unlink_one)
        return

    def _clear_and_retry(func: Callable[..., Any], target: str, _exc: Any) -> None:
        if not os.path.islink(target):
            try:
                os.chmod(target, stat.S_IWUSR | stat.S_IRUSR | stat.S_IXUSR)
            except OSError:
                pass
        func(target)

    def _rm_tree() -> None:
        if not path.exists() and not path.is_symlink():
            return
        _make_writable_recursive(path)
        if sys.version_info >= (3, 12):
            shutil.rmtree(path, onexc=_clear_and_retry)
        else:
            shutil.rmtree(path, onerror=_clear_and_retry)

    _retry_fs_op(_rm_tree)


def _lock_readonly_recursive(path: Path) -> None:
    """Apply 0444 (or 0555 for executable scripts) to installed runtime files only."""
    for root, _dirs, files in os.walk(path):
        root_p = Path(root)
        for name in files:
            fp = root_p / name
            if fp.is_symlink():
                continue
            try:
                mode = fp.stat().st_mode
                is_exec = bool(mode & stat.S_IXUSR)
                target_mode = (
                    stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
                    if is_exec
                    else stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH
                )
                os.chmod(fp, target_mode)
            except OSError:
                pass


def _dir_content_digest(path: Path) -> str:
    """Compute a deterministic digest of all files in path (ignoring manifest timestamp)."""
    if not path.is_dir():
        return ""
    h = hashlib.sha256()
    for fp in sorted(path.rglob("*")):
        if not fp.is_file() or fp.is_symlink():
            continue
        rel = fp.relative_to(path).as_posix()
        if rel == MANIFEST_FILENAME or "__pycache__" in rel:
            continue
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(fp.read_bytes())
        h.update(b"\x00")
    return h.hexdigest()


def _format_hook_command(
    py_bin: str,
    installed_root: Path | str,
    *,
    client: str,
    is_windows: bool | None = None,
) -> str:
    """Format a shell-safe hook command across Linux, macOS, and Windows.

    - Linux/macOS (`sh -c`): `"<py>" -B "<root>/homunculus/hook_fastpath.py"`
    - Windows Antigravity/Cursor/Generic (`cmd /c`): `call "<py>" -B "<root>\\homunculus\\hook_fastpath.py"`
      (`call` prevents `cmd /c` from stripping outer quotes when paths contain spaces or parens,
      and stays valid under `cmd /c <cmd>`, `cmd /c "<cmd>"`, and `cmd /d /s /c "<cmd>"`).
    - Windows Claude Code (Git Bash `sh -c`): `"<py_posix>" -B "<root_posix>/homunculus/hook_fastpath.py"`.
    """
    root_str = str(installed_root)
    use_win = (
        is_windows
        if is_windows is not None
        else (os.name == "nt" or looks_like_windows_path(py_bin) or looks_like_windows_path(root_str))
    )
    if use_win:
        hook_win = ntpath.join(root_str.replace("/", "\\"), "homunculus", "hook_fastpath.py")
        if client == "claude":
            py_posix = py_bin.replace("\\", "/")
            hook_posix = hook_win.replace("\\", "/")
            return f'"{py_posix}" -B "{hook_posix}"'
        return f'call "{py_bin}" -B "{hook_win}"'
    hook_posix = posixpath.join(root_str, "homunculus", "hook_fastpath.py")
    return f'"{py_bin}" -B "{hook_posix}"'


def _replace_json_strings(node: Any, replacements: dict[str, str]) -> Any:
    if isinstance(node, str):
        out = node
        for key, val in replacements.items():
            out = out.replace(key, val)
        return out
    if isinstance(node, list):
        return [_replace_json_strings(item, replacements) for item in node]
    if isinstance(node, dict):
        return {
            _replace_json_strings(k, replacements) if isinstance(k, str) else k: _replace_json_strings(v, replacements)
            for k, v in node.items()
        }
    return node


def _render_json_template(src: Path, replacements: dict[str, str]) -> str:
    """Parse JSON template, substitute placeholders structurally, and emit validated JSON."""
    parsed = json.loads(src.read_text(encoding="utf-8"))
    rendered = _replace_json_strings(parsed, replacements)
    out = json.dumps(rendered, indent=2) + "\n"
    json.loads(out)
    return out


def _choose_stage_parent(dest: Path) -> Path:
    """Stage outside a live watched `plugins/` dir when its parent is same-volume & writable."""
    parent = dest.parent
    grand = parent.parent
    if parent.name.lower() == "plugins" and grand != parent and grand.is_dir():
        try:
            if os.access(grand, os.W_OK) and parent.stat().st_dev == grand.stat().st_dev:
                return grand
        except OSError:
            pass
    return parent


def _find_skill_source(skill_name: str, pack_name: str) -> Path | None:
    candidates = [
        REPO_ROOT / "skills" / "core" / skill_name,
        REPO_ROOT / "skills" / "packs" / pack_name / skill_name,
        REPO_ROOT / "skills" / skill_name,
        REPO_ROOT / "addons" / skill_name,
    ]
    for cand in candidates:
        if cand.is_dir() and (cand / "SKILL.md").is_file():
            return cand
    return None


def _copy_tree_clean(src: Path, dst: Path, *, exclude_top_level: set[str] | None = None) -> None:
    src_resolved = src.resolve()
    excluded = exclude_top_level or set()

    def _ignore(cur_dir: str, names: list[str]) -> set[str]:
        ignored = {n for n in names if n in ("__pycache__", ".pytest_cache", ".DS_Store") or n.endswith(".pyc")}
        if excluded and Path(cur_dir).resolve() == src_resolved:
            ignored.update(n for n in names if n in excluded)
        return ignored

    shutil.copytree(src, dst, ignore=_ignore)


def _has_homunculus_ancestor_marker(target: Path) -> bool:
    cur = target if target.is_dir() else target.parent
    for _ in range(5):
        if (
            _is_homunculus_source_repo(cur)
            or _is_homunculus_owned_dir(cur)
            or (cur / "scripts" / "homunculus_paths.py").is_file()
        ):
            return True
        if cur == cur.parent:
            break
        cur = cur.parent
    return False


def _is_legacy_homunculus_symlink(entry: Path) -> bool:
    """Return True only for symlinks pointing into a Homunculus tree AND matching known Homunculus rules/skills or markers."""
    if not entry.is_symlink():
        return False
    try:
        raw_link = os.readlink(entry)
    except OSError:
        return False
    resolved: Path | None = None
    try:
        resolved = entry.resolve(strict=False)
    except OSError:
        resolved = None

    raw_parts = [p.lower() for p in Path(raw_link.replace("\\", "/")).parts]
    res_parts = [p.lower() for p in resolved.parts] if resolved is not None else []
    mentions_homunculus = any("homunculus" in p for p in (*raw_parts, *res_parts))
    if not mentions_homunculus:
        return False

    if entry.name.lower() in _LEGACY_HOMUNCULUS_SYMLINK_NAMES:
        return True
    if resolved is not None and resolved.exists() and _has_homunculus_ancestor_marker(resolved):
        return True
    return False


def clean_legacy_antigravity_symlinks(config_root: Path | None = None, *, dry_run: bool = False) -> list[str]:
    """Remove only verified legacy v0.3.8 ~/.gemini/config/{rules,skills} symlinks pointing to Homunculus."""
    cfg = (config_root or (Path.home() / ".gemini" / "config")).expanduser().resolve()
    removed: list[str] = []
    for sub in ("rules", "skills"):
        d = cfg / sub
        if not d.is_dir():
            continue
        for entry in sorted(d.iterdir()):
            if not _is_legacy_homunculus_symlink(entry):
                continue
            removed.append(str(entry))
            if not dry_run:
                entry.unlink()
    return removed


def _is_homunculus_managed_rule_file(path: Path) -> bool:
    """Return True if an existing rule file was generated by Homunculus (safe to refresh in-place)."""
    if not path.is_file() or path.is_symlink():
        return False
    try:
        head = path.read_text(encoding="utf-8", errors="replace")[:512]
    except OSError:
        return False
    return head.lstrip().startswith("# Homunculus —") or "description: Homunculus v2 —" in head


def _render_cursor_mdc(rule_text: str) -> str:
    return (
        "---\n"
        "description: Homunculus v2 — Co-Engineering, Verifiable Accuracy & Data Safety\n"
        "alwaysApply: true\n"
        "---\n\n"
        + rule_text
    )


def _claude_global_rules_dir(dest: Path) -> Path | None:
    """Return `<home>/.claude/rules` only when installing into a standard `.claude/plugins/<pkg>` layout."""
    if dest.parent.name == "plugins" and dest.parent.parent.name == ".claude":
        return dest.parent.parent / "rules"
    return None


def _choose_non_destructive_rule_path(primary: Path, alt: Path) -> tuple[Path, bool]:
    """Return `(target_path, preserved_existing)` without clobbering user-authored rule files."""
    if (primary.exists() or primary.is_symlink()) and not _is_homunculus_managed_rule_file(primary):
        return alt, True
    return primary, False


def _export_rule_non_destructive(
    primary: Path,
    alt: Path,
    content: str,
    plan: dict[str, Any],
) -> Path | None:
    """Write a rule adapter file non-destructively, preserving any non-Homunculus existing file."""
    primary.parent.mkdir(parents=True, exist_ok=True)
    target, preserved = _choose_non_destructive_rule_path(primary, alt)
    if preserved:
        plan.setdefault("preserved_existing_files", []).append(str(primary))
        if target.is_symlink():
            raise ValueError(f"[SAFETY BLOCK] Refusing to write rule adapter through symlink: {target}")
        if target.exists() and not _is_homunculus_managed_rule_file(target):
            plan.setdefault("preserved_existing_files", []).append(str(target))
            return None
    target.write_text(content, encoding="utf-8")
    plan["exported_adapters"].append(str(target))
    return target


def _claude_global_rule_in_sync(dest: Path, rule_text: str) -> bool:
    """Return True if the managed Claude global rule file already exists with identical content."""
    rules_dir = _claude_global_rules_dir(dest)
    if rules_dir is None:
        return True
    primary = rules_dir / "homunculus.md"
    alt = rules_dir / "homunculus_v2.md"
    target, preserved = _choose_non_destructive_rule_path(primary, alt)
    if target.is_symlink():
        return False
    if preserved and target.exists() and not _is_homunculus_managed_rule_file(target):
        return True
    if not target.is_file():
        return False
    try:
        return target.read_text(encoding="utf-8") == rule_text
    except OSError:
        return False


def install_homunculus(
    client: str,
    packs: list[str],
    target_dir: Path | None = None,
    workspace_dir: Path | None = None,
    python_bin: str | None = None,
    dev_mode: bool = False,
    dry_run: bool = False,
    memory_root: Path | None = None,
) -> dict[str, Any]:
    """Install or upgrade Homunculus cleanly into target_dir."""
    packs = parse_packs(packs)
    dest = _normalize_target_no_follow(target_dir or _default_plugin_dir(client), action="install")
    _validate_target_dir(dest, action="install")
    py_bin = python_bin or sys.executable or "python3"

    bound_memory_root: str | None = None
    if "memory" in packs:
        if memory_root is not None:
            raw_mem = Path(memory_root).expanduser()
            if raw_mem.is_symlink():
                raise ValueError(f"[SAFETY BLOCK] --memory-root cannot be a symlink: {raw_mem}")
            bound_memory_root = str(raw_mem.resolve())
        elif not dest.is_symlink() and (dest / MANIFEST_FILENAME).is_file():
            try:
                prev_m = json.loads((dest / MANIFEST_FILENAME).read_text(encoding="utf-8"))
                if isinstance(prev_m, dict) and isinstance(prev_m.get("memory_root"), str) and prev_m["memory_root"].strip():
                    bound_memory_root = prev_m["memory_root"].strip()
            except (OSError, json.JSONDecodeError):
                pass

    selected_skills: list[tuple[str, str, Path]] = []
    missing_skills: list[str] = []
    for pack in packs:
        for skill_name in PACK_SKILLS.get(pack, ()):
            src = _find_skill_source(skill_name, pack)
            if src is not None:
                selected_skills.append((pack, skill_name, src))
            else:
                missing_skills.append(skill_name)

    next_steps: list[str] = []
    if client == "cursor" and workspace_dir is None:
        next_steps.append(
            "Pass --workspace /path/to/repo to export .cursor/rules/homunculus.mdc (alwaysApply: true) "
            "so Cursor auto-loads Homunculus rules and the Project State Ledger."
        )
    elif client == "generic" and workspace_dir is None:
        next_steps.append(
            "Pass --workspace /path/to/repo to export AGENTS.md into your workspace "
            "so your client auto-loads Homunculus rules and the Project State Ledger."
        )
    elif client == "claude" and _claude_global_rules_dir(dest) is None and workspace_dir is None:
        next_steps.append(
            "Install to ~/.claude/plugins/homunculus or pass --workspace /path/to/repo "
            "so Claude Code auto-loads .claude/rules/homunculus.md and the Project State Ledger."
        )

    plan: dict[str, Any] = {
        "action": "install",
        "client": client,
        "target_dir": str(dest),
        "packs": packs,
        "skills": [s[1] for s in selected_skills],
        "missing_skills": missing_skills,
        "dev_mode": dev_mode,
        "read_only": not dev_mode,
        "python_bin": py_bin,
        "dry_run": dry_run,
        "skipped_unchanged": False,
        "exported_adapters": [],
        "next_steps": next_steps,
    }
    if bound_memory_root:
        plan["memory_root"] = bound_memory_root
    if dry_run:
        return plan

    dest.parent.mkdir(parents=True, exist_ok=True)
    stage_parent = _choose_stage_parent(dest)
    stage_dir = stage_parent / f".{dest.name}.staging.{os.getpid()}"
    _rmtree_safe(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)

    try:
        # 1. Copy homunculus Python package (omit optional memory subpackage when not enabled).
        pkg_excludes = None if "memory" in packs else {"memory"}
        _copy_tree_clean(REPO_ROOT / "homunculus", stage_dir / "homunculus", exclude_top_level=pkg_excludes)

        # 2. Render client manifests/adapters.
        plugin_src = REPO_ROOT / "plugin"
        shutil.copy2(plugin_src / "plugin.json", stage_dir / "plugin.json")
        if client == "pi":
            pi_src = REPO_ROOT / "clients" / "pi"
            if not pi_src.is_dir():
                raise ValueError(f"[SAFETY BLOCK] Pi client source directory missing: {pi_src}")
            ext_dst = stage_dir / "extension"
            ext_dst.mkdir(parents=True, exist_ok=True)
            ts_files = sorted(p for p in pi_src.glob("*.ts") if p.is_file() and not p.is_symlink())
            if not any(p.name == "index.ts" for p in ts_files):
                raise ValueError(f"[SAFETY BLOCK] Pi client entrypoint missing: {pi_src / 'index.ts'}")
            for ts_file in ts_files:
                shutil.copy2(ts_file, ext_dst / ts_file.name)
            pkg_json = {
                "name": "homunculus-pi",
                "version": __version__,
                "private": True,
                "type": "module",
                "pi": {
                    "extensions": ["./extension/index.ts"],
                    "skills": ["./skills"],
                },
                "peerDependencies": {
                    "@earendil-works/pi-coding-agent": "*",
                    "@earendil-works/pi-tui": "*",
                    "typebox": "*",
                },
            }
            (stage_dir / "package.json").write_text(json.dumps(pkg_json, indent=2) + "\n", encoding="utf-8")
            rt_cfg: dict[str, Any] = {
                "version": __version__,
                "installed_root": str(dest),
                "repo_root": str(REPO_ROOT),
                "python_bin": py_bin,
                "packs": packs,
                "dev_mode": dev_mode,
            }
            if bound_memory_root:
                rt_cfg["memory_root"] = bound_memory_root
            (stage_dir / "runtime-config.json").write_text(json.dumps(rt_cfg, indent=2) + "\n", encoding="utf-8")
        else:
            replacements = {
                "{{HOMUNCULUS_INSTALLED_ROOT}}": str(dest),
                "{{PYTHON_BIN}}": py_bin,
                "{{HOOK_COMMAND}}": _format_hook_command(py_bin, dest, client=client),
            }
            hooks_tpl = (
                plugin_src / "claude_hooks.json.template"
                if client == "claude"
                else plugin_src / "hooks.json.template"
            )
            (stage_dir / "hooks.json").write_text(_render_json_template(hooks_tpl, replacements), encoding="utf-8")
            (stage_dir / "mcp_config.json").write_text(
                _render_json_template(plugin_src / "mcp_config.json.template", replacements),
                encoding="utf-8",
            )

        # 3. Copy lean always-on rule (AGENTS.md for Antigravity native auto-injection + client adapters).
        rule_text = (plugin_src / "rules" / "AGENTS.md").read_text(encoding="utf-8")
        rules_dst = stage_dir / "rules"
        rules_dst.mkdir(parents=True, exist_ok=True)
        (rules_dst / "AGENTS.md").write_text(rule_text, encoding="utf-8")
        if client == "cursor":
            (rules_dst / "homunculus.mdc").write_text(_render_cursor_mdc(rule_text), encoding="utf-8")
        elif client == "generic":
            (stage_dir / "AGENTS.md").write_text(rule_text, encoding="utf-8")

        # 4. Copy selected skill packs (and studio diagram templates when studio pack is enabled).
        skills_dst = stage_dir / "skills"
        skills_dst.mkdir(parents=True, exist_ok=True)
        for _pack, skill_name, skill_src in selected_skills:
            _copy_tree_clean(skill_src, skills_dst / skill_name)
        if "studio" in packs and (REPO_ROOT / "templates" / "diagrams").is_dir():
            _copy_tree_clean(REPO_ROOT / "templates" / "diagrams", stage_dir / "templates" / "diagrams")

        claude_rules_dir = _claude_global_rules_dir(dest) if client == "claude" else None
        claude_rule_synced = True if claude_rules_dir is None else _claude_global_rule_in_sync(dest, rule_text)

        git_info = _probe_repo_git(REPO_ROOT)

        # 5. Diff-aware check (LL-HOST-01): skip destructive dir swap only if installed tree,
        # provenance SHA/version, dev_mode & managed exports are all identical.
        if (
            not dest.is_symlink()
            and dest.is_dir()
            and _dir_content_digest(dest) == _dir_content_digest(stage_dir)
            and claude_rule_synced
            and workspace_dir is None
        ):
            prev_manifest = dest / MANIFEST_FILENAME
            prev_dev = False
            prev_sha: str | None = None
            prev_ver: str | None = None
            if prev_manifest.is_file():
                try:
                    prev_obj = json.loads(prev_manifest.read_text(encoding="utf-8"))
                    prev_dev = bool(prev_obj.get("dev_mode", False))
                    prev_sha = prev_obj.get("git_sha")
                    prev_ver = prev_obj.get("version")
                except (OSError, json.JSONDecodeError):
                    pass
            if (
                prev_dev == dev_mode
                and prev_ver == __version__
                and (git_info["git_sha"] is None or prev_sha == git_info["git_sha"])
            ):
                _rmtree_safe(stage_dir)
                if client == "pi":
                    _sync_pi_settings_package(dest, add=True)
                plan["skipped_unchanged"] = True
                return plan

        managed_rule_exports: list[str] = []
        if claude_rules_dir is not None:
            claude_target, preserved_primary = _choose_non_destructive_rule_path(
                claude_rules_dir / "homunculus.md",
                claude_rules_dir / "homunculus_v2.md",
            )
            if not (
                preserved_primary
                and claude_target.exists()
                and not claude_target.is_symlink()
                and not _is_homunculus_managed_rule_file(claude_target)
            ):
                managed_rule_exports.append(str(claude_target))

        # 6. Write install manifest with provenance metadata.
        manifest: dict[str, Any] = {
            "package": PACKAGE_NAME,
            "version": __version__,
            "client": client,
            "installed_root": str(dest),
            "source_repo": str(REPO_ROOT),
            "python_bin": py_bin,
            "git_sha": git_info["git_sha"],
            "packs": packs,
            "skills": [s[1] for s in selected_skills],
            "managed_rule_exports": managed_rule_exports,
            "dev_mode": dev_mode,
            "read_only": not dev_mode,
            "installed_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        if bound_memory_root:
            manifest["memory_root"] = bound_memory_root
        (stage_dir / MANIFEST_FILENAME).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

        # 7. Crash-safe swap with rollback + Windows transient lock retry, then lock 0444 (unless --dev).
        backup_dir: Path | None = None
        moved_old = False
        placed_new = False
        try:
            if dest.exists() or dest.is_symlink():
                if dest.is_symlink() or dest.is_file():
                    _rmtree_safe(dest)
                else:
                    backup_dir = stage_parent / f".{dest.name}.backup.{os.getpid()}"
                    _rmtree_safe(backup_dir)
                    _retry_fs_op(lambda: dest.rename(backup_dir))
                    moved_old = True
            _retry_fs_op(lambda: stage_dir.rename(dest))
            placed_new = True
        except Exception:
            if moved_old and not placed_new and backup_dir is not None and backup_dir.exists() and not dest.exists():
                try:
                    _retry_fs_op(lambda: backup_dir.rename(dest))
                except OSError:
                    pass
            raise
        finally:
            if placed_new and backup_dir is not None and backup_dir.exists():
                try:
                    _rmtree_safe(backup_dir)
                except OSError:
                    pass
        if not dev_mode:
            _lock_readonly_recursive(dest)

        # 8. Client global & optional workspace rule exports (non-destructive on user files).
        if client == "pi":
            _sync_pi_settings_package(dest, add=True)
        if claude_rules_dir is not None:
            _export_rule_non_destructive(
                claude_rules_dir / "homunculus.md",
                claude_rules_dir / "homunculus_v2.md",
                rule_text,
                plan,
            )

        if workspace_dir:
            ws = workspace_dir.expanduser().resolve()
            if client == "cursor":
                _export_rule_non_destructive(
                    ws / ".cursor" / "rules" / "homunculus.mdc",
                    ws / ".cursor" / "rules" / "homunculus_v2.mdc",
                    _render_cursor_mdc(rule_text),
                    plan,
                )
            elif client == "claude":
                _export_rule_non_destructive(
                    ws / ".claude" / "rules" / "homunculus.md",
                    ws / ".claude" / "rules" / "homunculus_v2.md",
                    rule_text,
                    plan,
                )
            elif client == "generic":
                _export_rule_non_destructive(
                    ws / "AGENTS.md",
                    ws / "HOMUNCULUS_AGENTS.md",
                    rule_text,
                    plan,
                )
    except Exception:
        try:
            _rmtree_safe(stage_dir)
        except OSError:
            pass
        raise

    return plan


def uninstall_homunculus(client: str, target_dir: Path | None = None, dry_run: bool = False) -> dict[str, Any]:
    dest = _normalize_target_no_follow(target_dir or _default_plugin_dir(client), action="uninstall")
    _validate_target_dir(dest, action="uninstall")
    existed = dest.exists() or dest.is_symlink()

    # Collect Homunculus-managed global rule exports (e.g. ~/.claude/rules/homunculus.md) before deleting dest.
    managed_exports: list[Path] = []
    if existed and dest.is_dir() and not dest.is_symlink():
        mp = dest / MANIFEST_FILENAME
        if mp.is_file() and not mp.is_symlink():
            try:
                mdata = json.loads(mp.read_text(encoding="utf-8"))
                manifest_client = mdata.get("client") if isinstance(mdata, dict) else None
                effective_client = manifest_client if isinstance(manifest_client, str) and manifest_client else client
                allowed_rules_dir = _claude_global_rules_dir(dest) if effective_client == "claude" else None
                raw_exports = mdata.get("managed_rule_exports") if isinstance(mdata, dict) else None
                if allowed_rules_dir is not None and isinstance(raw_exports, list):
                    rules_res = allowed_rules_dir.resolve()
                    for item in raw_exports:
                        if not isinstance(item, str) or not item.strip():
                            continue
                        cand = Path(item)
                        if cand.is_symlink() or not cand.is_file():
                            continue
                        if _is_same_or_within(cand.resolve(), rules_res) and _is_homunculus_managed_rule_file(cand):
                            managed_exports.append(cand)
            except (OSError, json.JSONDecodeError):
                pass

    removed_adapters: list[str] = []
    if not dry_run and existed:
        _rmtree_safe(dest)
        if client == "pi":
            if _sync_pi_settings_package(dest, add=False):
                sp = _pi_settings_path(dest)
                if sp is not None:
                    removed_adapters.append(f"{sp} (packages entry)")
        for ep in managed_exports:
            try:
                if not ep.is_symlink() and ep.is_file() and _is_homunculus_managed_rule_file(ep):
                    ep.unlink()
                    removed_adapters.append(str(ep))
            except OSError:
                pass
    return {
        "action": "uninstall",
        "client": client,
        "target_dir": str(dest),
        "removed": existed and not dry_run,
        "removed_adapters": removed_adapters,
        "dry_run": dry_run,
    }


def inspect_installs(
    *,
    repo_root: Path = REPO_ROOT,
    home: Path | None = None,
) -> dict[str, Any]:
    """Read-only JSON inventory of repo provenance and all Homunculus-owned client installs."""
    git_info = _probe_repo_git(repo_root)
    installed: list[dict[str, Any]] = []

    for client in ("antigravity", "claude", "cursor", "generic", "pi"):
        dst = _default_plugin_dir(client, home=home)
        if not _is_homunculus_owned_dir(dst):
            continue
        mdata: dict[str, Any] = {}
        mp = dst / MANIFEST_FILENAME
        if mp.is_file() and not mp.is_symlink():
            try:
                raw_m = json.loads(mp.read_text(encoding="utf-8"))
                if isinstance(raw_m, dict):
                    mdata = raw_m
            except (OSError, json.JSONDecodeError):
                mdata = {}
        pj_ver = "unknown"
        pj = dst / "plugin.json"
        if pj.is_file() and not pj.is_symlink():
            try:
                raw_pj = json.loads(pj.read_text(encoding="utf-8"))
                if isinstance(raw_pj, dict) and raw_pj.get("version"):
                    pj_ver = str(raw_pj["version"])
            except (OSError, json.JSONDecodeError):
                pass

        inst_ver = pj_ver if pj_ver != "unknown" else str(mdata.get("version") or "unknown")
        inst_sha = mdata.get("git_sha")
        inst_packs = mdata.get("packs") if isinstance(mdata.get("packs"), list) else ["core"]
        in_sync = (inst_ver == __version__) and (git_info["git_sha"] is None or inst_sha == git_info["git_sha"])
        installed.append(
            {
                "client": client,
                "target": dst.resolve(strict=False).as_posix(),
                "installed_version": inst_ver,
                "installed_packs": [str(p) for p in inst_packs],
                "installed_dev_mode": bool(mdata.get("dev_mode", False)),
                "installed_read_only": bool(mdata.get("read_only", True)),
                "installed_source_repo": mdata.get("source_repo"),
                "installed_python_bin": mdata.get("python_bin"),
                "installed_memory_root": mdata.get("memory_root"),
                "installed_git_sha": inst_sha,
                "in_sync": in_sync,
            }
        )

    return {
        "repo_root": repo_root.resolve(strict=False).as_posix(),
        "repo_version": __version__,
        "install_method": git_info["install_method"],
        "git_sha": git_info["git_sha"],
        "git_branch": git_info["git_branch"],
        "git_tag": git_info["git_tag"],
        "worktree_dirty": git_info["worktree_dirty"],
        "dirty_files": git_info["dirty_files"],
        "installed_clients": installed,
    }


def _resolve_client_python(recorded: str | None, override: str | None) -> str:
    if override and Path(override).exists():
        return override
    if recorded and Path(recorded).exists():
        return recorded
    return sys.executable or "python3"


def sync_installed_homunculus(
    *,
    repo_root: Path = REPO_ROOT,
    python_bin: str | None = None,
    dry_run: bool = False,
    home: Path | None = None,
) -> dict[str, Any]:
    """Re-sync every detected Homunculus-owned client install, preserving recorded packs & Python path."""
    info = inspect_installs(repo_root=repo_root, home=home)
    clients = info["installed_clients"]
    if not clients:
        return {
            "action": "sync_installed",
            "status": "no_installed_clients",
            "repo_version": info["repo_version"],
            "dry_run": dry_run,
            "results": [],
        }

    results: list[dict[str, Any]] = []
    for entry in clients:
        eff_py = _resolve_client_python(entry.get("installed_python_bin"), python_bin)
        packs = parse_packs(",".join(entry.get("installed_packs") or ["core"]))
        rec_mem = entry.get("installed_memory_root")
        res = install_homunculus(
            client=entry["client"],
            packs=packs,
            target_dir=Path(entry["target"]),
            python_bin=eff_py,
            dev_mode=bool(entry.get("installed_dev_mode", False)),
            dry_run=dry_run,
            memory_root=Path(rec_mem) if isinstance(rec_mem, str) and rec_mem.strip() else None,
        )
        results.append(res)
    return {
        "action": "sync_installed",
        "status": "dry_run" if dry_run else "synced",
        "repo_version": info["repo_version"],
        "dry_run": dry_run,
        "results": results,
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Install, inspect, upgrade, or uninstall Homunculus.")
    p.add_argument(
        "--client",
        choices=("antigravity", "claude", "cursor", "generic", "pi"),
        default="antigravity",
        help="Target AI client plugin/config layout (default: antigravity)",
    )
    p.add_argument(
        "--packs",
        default="core",
        help="Comma-separated packs to install: core,memory,studio,hardware or all (default: core)",
    )
    p.add_argument("--target", type=Path, default=None, help="Explicit install directory override")
    p.add_argument("--memory-root", type=Path, default=None, help="Optional bound Obsidian v2 memory vault path (recorded for memory pack isolation)")
    p.add_argument("--workspace", type=Path, default=None, help="Optional workspace for Cursor .mdc / Claude .claude/rules / generic AGENTS.md export")
    p.add_argument("--python", dest="python_bin", default=None, help="Python 3.10+ interpreter path")
    p.add_argument("--dev", action="store_true", help="Maintainer dev mode (skip 0444 lock & CoreGuard)")
    p.add_argument("--upgrade", action="store_true", help="Upgrade an existing installation cleanly")
    p.add_argument("--uninstall", action="store_true", help="Remove an existing Homunculus installation")
    p.add_argument(
        "--inspect",
        action="store_true",
        help="Read-only JSON inventory of repo provenance and installed Homunculus clients",
    )
    p.add_argument(
        "--sync-installed",
        action="store_true",
        help="Re-sync all currently installed Homunculus clients in-place (preserves recorded packs)",
    )
    p.add_argument(
        "--clean-legacy-symlinks",
        action="store_true",
        help="Remove legacy v0.3.8 ~/.gemini/config/{rules,skills} symlinks pointing into Homunculus",
    )
    p.add_argument("--dry-run", action="store_true", help="Print planned actions without writing files")
    p.add_argument("--check", action="store_true", help="Check Python version and package readiness only")
    p.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    return p


def main(argv: list[str] | None = None) -> int:
    ensure_utf8_stdio()
    args = build_parser().parse_args(argv)

    if sys.version_info < (3, 10):
        print("[FAIL] Homunculus requires Python 3.10+.", file=sys.stderr)
        return 2

    if args.inspect and (args.uninstall or args.sync_installed):
        print("[ERROR] --inspect cannot be combined with --uninstall or --sync-installed.", file=sys.stderr)
        return 2
    if args.uninstall and args.sync_installed:
        print("[ERROR] --uninstall cannot be combined with --sync-installed.", file=sys.stderr)
        return 2

    if args.check:
        info = {
            "status": "ok",
            "version": __version__,
            "python": sys.version.split()[0],
            "repo_root": str(REPO_ROOT),
        }
        print(json.dumps(info, indent=2) if args.as_json else f"[OK] Homunculus r{__version__} ready (Python {info['python']})")
        return 0

    if args.inspect:
        print(json.dumps(inspect_installs(repo_root=REPO_ROOT), indent=2))
        return 0

    if args.sync_installed:
        res = sync_installed_homunculus(repo_root=REPO_ROOT, python_bin=args.python_bin, dry_run=args.dry_run)
        if args.as_json:
            print(json.dumps(res, indent=2))
        else:
            if res["status"] == "no_installed_clients":
                print(f"[INFO] No installed Homunculus clients detected (repo r{__version__}).")
            else:
                mode = "DRY-RUN" if args.dry_run else "OK"
                for item in res["results"]:
                    state = "up to date (no inode swap)" if item.get("skipped_unchanged") else "synced"
                    print(
                        f"[{mode}] {item['client']} -> {item['target_dir']} "
                        f"(r{__version__}, packs={','.join(item['packs'])}, read_only={item['read_only']}, {state})"
                    )
        return 0

    legacy_removed: list[str] = []
    if args.clean_legacy_symlinks:
        legacy_removed = clean_legacy_antigravity_symlinks(dry_run=args.dry_run)

    try:
        if args.uninstall:
            res = uninstall_homunculus(args.client, target_dir=args.target, dry_run=args.dry_run)
        else:
            packs = parse_packs(args.packs)
            res = install_homunculus(
                client=args.client,
                packs=packs,
                target_dir=args.target,
                workspace_dir=args.workspace,
                python_bin=args.python_bin,
                dev_mode=args.dev,
                dry_run=args.dry_run,
                memory_root=args.memory_root,
            )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if legacy_removed:
        res["legacy_symlinks_removed"] = legacy_removed

    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        if res["action"] == "uninstall":
            print(f"[OK] Uninstalled Homunculus from {res['target_dir']} (removed={res['removed']})")
        elif res.get("skipped_unchanged"):
            print(f"[OK] Homunculus r{__version__} already up to date at {res['target_dir']} (no inode swap)")
        else:
            mode = "DRY-RUN" if res["dry_run"] else "OK"
            print(
                f"[{mode}] Installed Homunculus r{__version__} -> {res['target_dir']} "
                f"(client={res['client']}, packs={','.join(res['packs'])}, read_only={res['read_only']})"
            )
            for step in res.get("next_steps") or []:
                print(f"[NEXT] {step}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
