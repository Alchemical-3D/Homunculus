"""Layer-0 zero-heavy-import filesystem I/O, locking, path containment, and pruned walking."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import stat
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from homunculus.config import safe_cwd

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None  # type: ignore[assignment]

try:
    import msvcrt
except ImportError:  # pragma: no cover - POSIX
    msvcrt = None  # type: ignore[assignment]

DEFAULT_SKIP_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".cache",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        "dist",
        "build",
    }
)


def norm_slash_path(p: str, resolve_links: bool = False) -> str:
    """Normalize a path to forward-slash POSIX-like notation across Linux/macOS/Windows."""
    s = p.replace("\\", "/")
    if s.startswith("//?/"):
        s = s[4:]
    if not s.startswith("/") and not (len(s) > 2 and s[1:3] == ":/"):
        cwd = safe_cwd()
        if cwd is not None:
            s = str(cwd).replace("\\", "/").rstrip("/") + "/" + s
    prefix = "/" if s.startswith("/") else ""
    parts: list[str] = []
    for seg in s.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if parts:
                parts.pop()
            continue
        parts.append(seg)
        if resolve_links:
            cur = prefix + "/".join(parts)
            for _ in range(16):
                try:
                    target = os.readlink(cur).replace("\\", "/")
                except OSError:
                    break
                if target.startswith("//?/"):
                    target = target[4:]
                if target.startswith("/") or (len(target) > 2 and target[1:3] == ":/"):
                    cur = norm_slash_path(target, resolve_links=False)
                else:
                    parent = (prefix + "/".join(parts[:-1])) if len(parts) > 1 else prefix
                    cur = norm_slash_path(parent.rstrip("/") + "/" + target, resolve_links=False)
                prefix = "/" if cur.startswith("/") else ""
                parts = [x for x in cur.split("/") if x]
    return prefix + "/".join(parts)


def is_symlink_or_junction(path: Path) -> bool:
    """Return True if path is a POSIX symlink or Windows NTFS reparse point / junction."""
    try:
        if path.is_symlink():
            return True
    except OSError:
        pass
    try:
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode):
            return True
        file_attrs = getattr(st, "st_file_attributes", 0)
        reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x0400)
        if file_attrs and (file_attrs & reparse_flag):
            return True
    except OSError:
        return False
    return False


def is_within(path: Path, root: Path) -> bool:
    """Return True if resolved `path` is equal to or inside resolved `root`."""
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except (ValueError, OSError):
        return False


def replace_with_retry(
    src: Path,
    dst: Path,
    *,
    attempts: int = 8,
    delay_s: float = 0.05,
) -> None:
    """Atomically replace `dst` with `src`, retrying transient PermissionError on Windows AV/indexers."""
    last_exc: OSError | None = None
    for idx in range(max(1, attempts)):
        try:
            os.replace(src, dst)
            return
        except PermissionError as exc:
            last_exc = exc
            if idx + 1 >= attempts:
                raise
            time.sleep(delay_s * (idx + 1))
    if last_exc is not None:  # pragma: no cover
        raise last_exc


def atomic_write_text(path: Path, text: str, *, encoding: str = "utf-8") -> None:
    """Write text atomically via a same-directory temp file + retry-safe os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding=encoding, newline="\n") as fh:
            fh.write(text)
            fh.flush()
        replace_with_retry(tmp_path, path)
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def atomic_write_json(
    path: Path,
    payload: Any,
    *,
    indent: int | None = 2,
    sort_keys: bool = False,
) -> None:
    """Serialize JSON and write atomically."""
    if indent is None:
        raw = json.dumps(payload, separators=(",", ":"), sort_keys=sort_keys, ensure_ascii=False)
    else:
        raw = json.dumps(payload, indent=indent, sort_keys=sort_keys, ensure_ascii=False) + "\n"
    atomic_write_text(path, raw, encoding="utf-8")


def iter_files_pruned(
    root: Path,
    *,
    suffix: str | None = None,
    skip_dirs: frozenset[str] = DEFAULT_SKIP_DIRS,
    skip_hidden: bool = True,
    follow_symlinks: bool = False,
) -> Iterator[Path]:
    """Yield files under `root` while pruning excluded/hidden directories during `os.walk`."""
    if not root.is_dir():
        return
    sfx = suffix.lower() if suffix else None
    for dirpath, dirnames, filenames in os.walk(str(root), followlinks=follow_symlinks):
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in skip_dirs and (not skip_hidden or not d.startswith("."))
        )
        for fn in sorted(filenames):
            if skip_hidden and fn.startswith("."):
                continue
            if sfx is not None and not fn.lower().endswith(sfx):
                continue
            yield Path(dirpath) / fn


def candidate_agy_brain_roots() -> list[str]:
    """Return deduplicated candidate Antigravity brain directories across env override and defaults."""
    roots: list[str] = []
    env_dir = os.environ.get("HOMUNCULUS_TRANSCRIPT_DIR", "").strip()
    if env_dir:
        roots.append(os.path.expanduser(env_dir))
    for default_rel in (
        "~/.gemini/antigravity-cli/brain",
        "~/.gemini/antigravity/brain",
        "~/.gemini/antigravity-ide/brain",
    ):
        exp = os.path.expanduser(default_rel)
        if exp not in roots:
            roots.append(exp)
    return roots


@contextlib.contextmanager
def acquire_file_lock(
    target_path: str | Path,
    *,
    shared: bool = False,
    direct_target: bool = False,
):
    """Cross-OS advisory file lock (POSIX fcntl.flock / Windows msvcrt.locking)."""
    tgt = Path(target_path).expanduser()
    try:
        canon = tgt.resolve()
    except OSError:
        canon = tgt
    if direct_target:
        mode = (
            "rb"
            if (shared or not tgt.exists() or (os.name == "posix" and (tgt.stat().st_mode & 0o222) == 0))
            else "r+b"
        )
        fh = tgt.open(mode)
    else:
        uid_tag = str(os.getuid()) if hasattr(os, "getuid") else "user"
        lock_dir = Path(tempfile.gettempdir()) / f"homunculus_locks_{uid_tag}"
        lock_dir.mkdir(parents=True, exist_ok=True)
        if os.name == "posix":
            try:
                lock_dir.chmod(0o700)
            except OSError:
                pass
        key_hex = hashlib.sha256(str(canon).encode("utf-8")).hexdigest()[:24]
        lock_file = lock_dir / f"{key_hex}.lock"
        fd = os.open(str(lock_file), os.O_CREAT | os.O_RDWR, 0o600)
        fh = os.fdopen(fd, "r+b")
    win_locked = False
    try:
        if fcntl is not None:
            fcntl.flock(fh.fileno(), fcntl.LOCK_SH if shared else fcntl.LOCK_EX)
        elif msvcrt is not None and not (direct_target and shared):
            try:
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
                win_locked = True
            except OSError:
                win_locked = False
        yield fh
    finally:
        try:
            if fcntl is not None:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            elif msvcrt is not None and win_locked:
                try:
                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
                except OSError:
                    pass
        finally:
            fh.close()
