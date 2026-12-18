"""Cross-OS Copy-on-Write tree cloning, Bubblewrap sandboxing, manifest diffing, and safe cleanup."""

from __future__ import annotations

import difflib
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Dict, List, Optional, Tuple

_PY_EXE = sys.executable or "python3"

try:
    import pwd
except ImportError:  # pragma: no cover - Windows compatibility
    pwd = None  # type: ignore[assignment]

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
HOMUNCULUS_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
SKILLS_ROOT = os.path.join(HOMUNCULUS_ROOT, "skills")
SKIP_WALK_DIRS = {".git", "__pycache__", ".mypy_cache", ".pytest_cache", "node_modules", ".venv"}
FAST_STAT_MIN_BYTES = 65536

_BWRAP_USABLE_CACHE: Optional[bool] = None
_SANDBOX_ENV_ALLOWLIST: Tuple[str, ...] = (
    "PATH",
    "LANG",
    "LC_ALL",
    "TERM",
    "PYTHONPATH",
    "SYSTEMROOT",
    "COMSPEC",
    "PATHEXT",
    "WINDIR",
)
_STRIPPED_HOMUNCULUS_ENV_KEYS: frozenset[str] = frozenset(
    {
        "HOMUNCULUS_SIMULATE_TTY_FOR_TMP_TEST",
        "HOMUNCULUS_TEST_TTY_DEVICE",
    }
)


def _resolve_default_cache_root() -> str:
    if os.environ.get("HOMUNCULUS_SANDBOX_CACHE"):
        return os.path.expanduser(os.environ["HOMUNCULUS_SANDBOX_CACHE"])
    cand = os.path.expanduser("~/.cache/homunculus_sandbox")
    try:
        os.makedirs(cand, exist_ok=True)
        if os.access(cand, os.W_OK):
            return cand
    except OSError:
        pass
    return os.path.join(tempfile.gettempdir(), "homunculus_sandbox")


DEFAULT_CACHE_ROOT = _resolve_default_cache_root()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def snapshot_tree_manifest(
    root: str,
    include_hashes: bool = True,
    reference_manifest: Optional[Dict[str, Tuple[int, int, str]]] = None,
) -> Dict[str, Tuple[int, int, str]]:
    """Build a deterministic map of `rel_path -> (size, mtime_ns, sha256_or_symlink)` under `root`."""
    manifest: Dict[str, Tuple[int, int, str]] = {}
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
        kept_dirs: List[str] = []
        for d in sorted(dirnames):
            if d in SKIP_WALK_DIRS:
                continue
            full_d = os.path.join(dirpath, d)
            if os.path.islink(full_d):
                rel_d = os.path.relpath(full_d, root)
                try:
                    st_d = os.lstat(full_d)
                    manifest[rel_d] = (st_d.st_size, st_d.st_mtime_ns, f"symlink->{os.readlink(full_d)}")
                except FileNotFoundError:
                    pass
                continue
            kept_dirs.append(d)
        dirnames[:] = kept_dirs
        for fn in sorted(filenames):
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root)
            try:
                st = os.lstat(full)
                if os.path.islink(full):
                    sig = f"symlink->{os.readlink(full)}"
                elif os.path.isfile(full):
                    if not include_hashes:
                        sig = ""
                    else:
                        ref_entry = reference_manifest.get(rel) if reference_manifest is not None else None
                        if (
                            ref_entry is not None
                            and st.st_size > FAST_STAT_MIN_BYTES
                            and st.st_size == ref_entry[0]
                            and st.st_mtime_ns == ref_entry[1]
                            and ref_entry[2]
                            and not ref_entry[2].startswith("symlink->")
                        ):
                            sig = ref_entry[2]
                        else:
                            sig = sha256_file(full)
                else:
                    sig = "special"
                manifest[rel] = (st.st_size, st.st_mtime_ns, sig)
            except FileNotFoundError:
                continue
    return manifest


def diff_manifests(
    before: Dict[str, Tuple[int, int, str]],
    after: Dict[str, Tuple[int, int, str]],
) -> Tuple[List[str], List[str], List[str]]:
    """Return `(created, modified, deleted)` relative file lists comparing content signatures."""
    b_keys = set(before.keys())
    a_keys = set(after.keys())
    created = sorted(a_keys - b_keys)
    deleted = sorted(b_keys - a_keys)
    modified = sorted(
        k for k in (b_keys & a_keys) if before[k][2] != after[k][2] or before[k][0] != after[k][0]
    )
    return created, modified, deleted


def build_unified_diff(
    label: str,
    orig_root: str,
    clone_root: str,
    created: List[str],
    modified: List[str],
    deleted: List[str],
    max_file_bytes: int = 262144,
) -> str:
    """Generate a readable unified diff across created/modified/deleted text files."""
    chunks: List[str] = []
    for rel in sorted(set(created) | set(modified) | set(deleted)):
        p_orig = os.path.join(orig_root, rel)
        p_clone = os.path.join(clone_root, rel)

        def _read_lines(p: str) -> Optional[List[str]]:
            if not os.path.exists(p) or os.path.islink(p) or not os.path.isfile(p):
                return []
            if os.path.getsize(p) > max_file_bytes:
                return None
            try:
                with open(p, "r", encoding="utf-8") as f:
                    return f.readlines()
            except UnicodeDecodeError:
                return None

        a_lines = _read_lines(p_orig) if rel not in created else []
        b_lines = _read_lines(p_clone) if rel not in deleted else []
        a_tag = f"a/{label}/{rel}" if rel not in created else "/dev/null"
        b_tag = f"b/{label}/{rel}" if rel not in deleted else "/dev/null"

        if a_lines is None or b_lines is None:
            chunks.append(f"Binary or oversized file changed: {label}/{rel}\n")
            continue

        diff = list(difflib.unified_diff(a_lines, b_lines, fromfile=a_tag, tofile=b_tag))
        if diff:
            chunks.append("".join(diff))
    return "\n".join(chunks)


def safe_rmtree_within(
    target: str, *, allowed_parent: Optional[str] = None, src_guard: Optional[str] = None
) -> None:
    """Fail-closed rmtree strictly confined to an ephemeral sandbox parent (never follows symlinks)."""
    if not target or os.path.islink(target):
        raise ValueError(f"[SAFETY BLOCK] Refusing sandbox rmtree on empty or symlink path: {target}")
    t_abs = os.path.abspath(target)
    t_real = os.path.realpath(t_abs)
    if t_real == os.path.dirname(t_real):
        raise ValueError(f"[SAFETY BLOCK] Refusing sandbox rmtree on filesystem root: {t_real}")
    home_real = os.path.realpath(os.path.expanduser("~"))
    if t_real == home_real:
        raise ValueError(f"[SAFETY BLOCK] Refusing sandbox rmtree on user home directory: {t_real}")
    if src_guard is not None and t_real == os.path.realpath(src_guard):
        raise ValueError(f"[SAFETY BLOCK] Refusing sandbox rmtree on live source directory: {t_real}")
    if allowed_parent is not None:
        parent_real = os.path.realpath(allowed_parent)
        try:
            common = os.path.commonpath([t_real, parent_real])
        except ValueError as exc:
            raise ValueError(f"[SAFETY BLOCK] Sandbox rmtree path {t_real} outside {parent_real}") from exc
        if t_real == parent_real or common != parent_real:
            raise ValueError(f"[SAFETY BLOCK] Refusing sandbox rmtree outside {parent_real}: {t_real}")
    if os.path.isdir(t_abs):
        shutil.rmtree(t_abs, ignore_errors=True)


def clone_cow_directory(src: str, dst: str, *, allowed_parent: Optional[str] = None) -> None:
    """Cross-OS Copy-on-Write tree cloner (Linux Btrfs/XFS reflink, macOS APFS, Windows/POSIX copytree)."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if sys.platform.startswith("linux") and shutil.which("cp"):
        try:
            proc = subprocess.run(
                ["cp", "-a", "--reflink=auto", src, dst],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
                check=False,
            )
            if proc.returncode == 0:
                return
        except subprocess.TimeoutExpired:
            pass
        safe_rmtree_within(dst, allowed_parent=allowed_parent, src_guard=src)
    elif sys.platform == "darwin" and shutil.which("cp"):
        try:
            proc = subprocess.run(
                ["cp", "-R", "-p", "-c", src, dst],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
                check=False,
            )
            if proc.returncode == 0:
                return
        except subprocess.TimeoutExpired:
            pass
        safe_rmtree_within(dst, allowed_parent=allowed_parent, src_guard=src)
    shutil.copytree(
        src,
        dst,
        symlinks=True,
        ignore_dangling_symlinks=True,
        dirs_exist_ok=True,
    )


def _resolve_real_home() -> str:
    if pwd is not None and hasattr(os, "getuid"):
        try:
            return os.path.realpath(pwd.getpwuid(os.getuid()).pw_dir)
        except KeyError:
            pass
    return os.path.abspath(os.path.expanduser("~"))


def build_sanitized_sandbox_env(
    base_env: Optional[Dict[str, str]] = None,
    *,
    home_dir: str,
    tmp_dir: str,
) -> Dict[str, str]:
    """Construct an allowlisted minimal sandbox environment (`--clearenv` equivalent)."""
    src = base_env if base_env is not None else os.environ
    env: Dict[str, str] = {}
    for k in _SANDBOX_ENV_ALLOWLIST:
        val = src.get(k)
        if val is not None:
            env[k] = val
    for k, val in src.items():
        if k.startswith("HOMUNCULUS_") and k not in _STRIPPED_HOMUNCULUS_ENV_KEYS:
            env[k] = val
    if "PATH" not in env:
        env["PATH"] = os.defpath
    env["HOME"] = home_dir
    env["USERPROFILE"] = home_dir
    env["TMPDIR"] = tmp_dir
    env["TEMP"] = tmp_dir
    env["TMP"] = tmp_dir
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["AGY_SANDBOX_ACTIVE"] = "1"
    env["HOMUNCULUS_SANDBOX_ACTIVE"] = "1"
    return env


def is_path_equal_or_within(path: str, parents: List[str]) -> bool:
    p_norm = os.path.abspath(path)
    for par in parents:
        if not par:
            continue
        par_norm = os.path.abspath(par)
        try:
            if os.path.commonpath([p_norm, par_norm]) == par_norm:
                return True
        except ValueError:
            continue
    return False


def build_bwrap_command(
    shell_cmd: str,
    cwd: str,
    target_binds: List[Tuple[str, str]],
    writable_dirs: List[str],
    ro_binds: Optional[List[str]] = None,
    *,
    allow_net: bool = False,
    env_map: Optional[Dict[str, str]] = None,
    real_home: Optional[str] = None,
) -> List[str]:
    """Assemble hardened `bwrap` invocation (`--unshare-all --new-session --clearenv --tmpfs <HOME>`)."""
    resolved_home = os.path.abspath(real_home) if real_home else _resolve_real_home()
    bwrap_cmd: List[str] = [
        "bwrap",
        "--ro-bind", "/", "/",
        "--dev", "/dev",
        "--proc", "/proc",
        "--tmpfs", "/tmp",
        "--unshare-all",
        "--new-session",
        "--die-with-parent",
        "--clearenv",
    ]
    if allow_net:
        bwrap_cmd.append("--share-net")
    if resolved_home and resolved_home not in ("/", "/tmp"):
        bwrap_cmd.extend(["--tmpfs", resolved_home])

    bound_dests: List[str] = []
    for clone_dir, real_dir in target_binds:
        bwrap_cmd.extend(["--bind", clone_dir, real_dir])
        bound_dests.append(real_dir)
    for wdir in writable_dirs:
        bwrap_cmd.extend(["--bind", wdir, wdir])
        bound_dests.append(wdir)
    for rpath in (ro_binds or []):
        if rpath and os.path.exists(rpath):
            bwrap_cmd.extend(["--ro-bind", rpath, rpath])
            bound_dests.append(rpath)

    if HOMUNCULUS_ROOT and os.path.isdir(HOMUNCULUS_ROOT):
        needs_fw_ro = (
            is_path_equal_or_within(HOMUNCULUS_ROOT, [resolved_home, "/tmp"])
            and not is_path_equal_or_within(HOMUNCULUS_ROOT, bound_dests)
        )
        if needs_fw_ro:
            bwrap_cmd.extend(["--ro-bind", HOMUNCULUS_ROOT, HOMUNCULUS_ROOT])

    clean_env = build_sanitized_sandbox_env(env_map, home_dir=resolved_home, tmp_dir="/tmp")
    for k in sorted(clean_env):
        bwrap_cmd.extend(["--setenv", k, clean_env[k]])

    bwrap_cmd.extend(["--chdir", cwd, "bash", "-c", shell_cmd])
    return bwrap_cmd


def is_bwrap_usable() -> bool:
    global _BWRAP_USABLE_CACHE
    if os.environ.get("HOMUNCULUS_FORCE_COW_FALLBACK", "").strip() == "1":
        return False
    if _BWRAP_USABLE_CACHE is not None:
        return _BWRAP_USABLE_CACHE
    if not (shutil.which("bwrap") and sys.platform.startswith("linux")):
        _BWRAP_USABLE_CACHE = False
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
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        _BWRAP_USABLE_CACHE = proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        _BWRAP_USABLE_CACHE = False
    return _BWRAP_USABLE_CACHE


def run_in_bwrap(
    shell_cmd: str,
    cwd: str,
    target_binds: List[Tuple[str, str]],
    writable_dirs: List[str],
    timeout_sec: int,
    ro_binds: Optional[List[str]] = None,
    *,
    allow_net: bool = False,
) -> Tuple[int, str, str, bool]:
    """Run a command inside Tier-1 Linux bwrap or Tier-2/3 isolated CoW directory fallback."""
    if not is_bwrap_usable():
        remapped_cmd = shell_cmd
        remapped_cwd = cwd
        for clone_dir, real_dir in target_binds:
            remapped_cmd = re.sub(
                re.escape(real_dir) + r"(?![A-Za-z0-9_.-])",
                lambda _m, _dst=clone_dir: _dst,
                remapped_cmd,
            )
            if os.path.abspath(cwd) == os.path.abspath(real_dir):
                remapped_cwd = clone_dir
        sbx_base = writable_dirs[0] if writable_dirs else os.path.dirname(remapped_cwd)
        isolated_tmp = os.path.join(sbx_base, "_sbx_tmp")
        isolated_home = os.path.join(sbx_base, "_sbx_home")
        os.makedirs(isolated_tmp, exist_ok=True)
        os.makedirs(isolated_home, exist_ok=True)
        env = build_sanitized_sandbox_env(home_dir=isolated_home, tmp_dir=isolated_tmp)
        cmd_arg = ["bash", "-c", remapped_cmd] if (os.name != "nt" and shutil.which("bash")) else remapped_cmd
        try:
            proc = subprocess.run(
                cmd_arg,
                cwd=remapped_cwd,
                env=env,
                shell=not isinstance(cmd_arg, list),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_sec,
                check=False,
            )
            return proc.returncode, proc.stdout, proc.stderr, False
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            err = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            return 124, out, err + f"\n[TIMEOUT after {timeout_sec}s]", True

    bwrap_cmd = build_bwrap_command(
        shell_cmd=shell_cmd,
        cwd=cwd,
        target_binds=target_binds,
        writable_dirs=writable_dirs,
        ro_binds=ro_binds,
        allow_net=allow_net,
    )

    try:
        proc = subprocess.run(
            bwrap_cmd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
            check=False,
        )
        return proc.returncode, proc.stdout, proc.stderr, False
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        return 124, out, err + f"\n[TIMEOUT after {timeout_sec}s]", True


def describe_isolation_tier() -> Tuple[str, str]:
    """Return canonical (isolation_tier, human_cage_label) reflecting the actual active sandbox tier."""
    if is_bwrap_usable():
        return "bwrap+cow", "bwrap RO-root + CoW"
    if sys.platform == "darwin":
        return "apfs_cow", "APFS CoW fallback (no namespace cage)"
    return "isolated_copy", f"CoW/copy fallback on {sys.platform} (no namespace cage)"


def check_bwrap_available() -> Tuple[bool, str]:
    if is_bwrap_usable():
        return True, "ok (Tier-1 Linux Bubblewrap)"
    return True, f"ok (Cross-OS CoW fallback on {sys.platform})"


# Legacy private aliases for test seams
_safe_rmtree_within = safe_rmtree_within
_is_bwrap_usable = is_bwrap_usable
_describe_isolation_tier = describe_isolation_tier
