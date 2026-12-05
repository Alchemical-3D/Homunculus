"""Lightweight pure-stdlib compatibility utilities for Homunculus v2 engines.

Replaces the legacy 4,122-line Ring-0 scripts/homunculus_paths.py dependency with
only the pure shared helpers (frontmatter, multi-encoding decode, advisory flock,
clean-room token digests, AST stdlib check) and zero kernel_seal/sudo ceremony.
"""

from __future__ import annotations

import ast
import codecs
import contextlib
import hashlib
import importlib.util
import os
import re
import sys
import tempfile
import threading
from pathlib import Path
from types import ModuleType
from typing import Any

from homunculus.config import load_config, resolve_memory_root, resolve_runtime_root, safe_cwd

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None  # type: ignore[assignment]

try:
    import msvcrt
except ImportError:  # pragma: no cover - POSIX
    msvcrt = None  # type: ignore[assignment]


class KernelPrivilegeError(RuntimeError):
    """Retained only for legacy exception type compatibility."""


CLEANROOM_FORBIDDEN_SHA256: frozenset[str] = frozenset(
    {
        "006e859119a65852bcd4db4279a10462c3b4b910e940863f2a4a5598b11867c6",
        "67534844ed84422fd1175541de8159dd5f341089b93971b84ca3a7bc5abdbfd7",
        "fe5ef45dd1860bd3e49cf94307153e10cf45b9decea8f29ef54e9d6d5e212011",
        "81651bb716e09cc0724f2fd881c268098d83b9c3ec1d6697aedb0f3aefe5084d",
        "977aa0a5bc4be3b497fe31ff0db3185b2a502546a5d1e3eca50fbb7f1aa66baa",
        "7df90d0bcfee1d2484228c0ca2e0279471587536a6bd42642d890beff4efdfbc",
        "1e19681259d3cfe1e3ad46a7723e3e4535a9cac8ab5f96cac950b535f65b3c37",
        "4deef0f5764e4bc89f4ac6c6f3fe473892b3e287d2dad15dd0c895b3f13b6370",
        "802a5416dc59d7ac669bcf803e64b40b87187e475c7556cc4c4a45a37d79ff6a",
        "129e9cc0d21b429986663b4e6cf6ee934fb3b9fea8834052ea57aca5fd03c357",
        "bc696bc0c6719b23cd38d26010454e9ca9e6c744de6b3883cd9b39e2497617dc",
        "adcadeec55be7018c3335a39f019fbe62f2497f1e7cc0e3022236e7269fb6176",
        "8249d2c3468df10e22dbbcd6a3ddd4c6e9dd777783539e319b182bc21c61e682",
        "a855a33958c67c32a1169b03676b461a07c00c829352a487480967855fbb5d74",
        "95a185991305e4ea853efa8293e5b720d186c142e0ec4f41c5f31af8dad9bd23",
    }
)

ALLOWED_PLACEHOLDER_USERS: frozenset[str] = frozenset(
    {"user", "username", "your_user", "your-user", "engineer", "developer", "example"}
)

RE_POSIX_HOME = re.compile(r"(?<![A-Za-z0-9_])/(?:home|Users)/([A-Za-z0-9._-]+)")
RE_WIN_USERS = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:\\\\?Users\\\\?([A-Za-z0-9._-]+)", re.IGNORECASE)


def parse_frontmatter_full(text: str, *, coerce_bools: bool = False) -> tuple[dict[str, Any], str, int]:
    norm = text.replace("\r\n", "\n")
    lines = norm.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text, 1
    end_idx = 0
    fields: dict[str, Any] = {}
    current_key: str | None = None
    for idx in range(1, len(lines)):
        stripped_nl = lines[idx].rstrip("\n")
        if stripped_nl.strip() == "---":
            end_idx = idx
            break
        if stripped_nl.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", stripped_nl)
        if m:
            current_key = m.group(1).strip()
            val = m.group(2).strip()
            if val in (">-", ">", "|", "|-"):
                fields[current_key] = ""
            else:
                if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
                    val = val[1:-1]
                if coerce_bools and val.lower() == "true":
                    fields[current_key] = True
                elif coerce_bools and val.lower() == "false":
                    fields[current_key] = False
                else:
                    fields[current_key] = val
        elif current_key and (stripped_nl.startswith("  ") or stripped_nl.startswith("\t")):
            prev = str(fields.get(current_key, ""))
            fields[current_key] = (prev + " " + stripped_nl.strip()).strip()
        elif not stripped_nl.strip():
            continue
        else:
            current_key = None
    if end_idx == 0:
        return {}, text, 1
    return fields, "".join(lines[end_idx + 1 :]), end_idx + 2


def parse_frontmatter(text: str) -> dict[str, str]:
    fields, _body, _line = parse_frontmatter_full(text)
    return {k: str(v) for k, v in fields.items()}


def norm_slash_path(p: str, resolve_links: bool = False) -> str:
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


def decode_file_text(raw_bytes: bytes) -> str:
    for bom, enc in (
        (codecs.BOM_UTF32_LE, "utf-32-le"),
        (codecs.BOM_UTF32_BE, "utf-32-be"),
        (codecs.BOM_UTF16_LE, "utf-16-le"),
        (codecs.BOM_UTF16_BE, "utf-16-be"),
        (codecs.BOM_UTF8, "utf-8-sig"),
    ):
        if raw_bytes.startswith(bom):
            return raw_bytes[len(bom) :].decode(enc, errors="replace")
    if b"\x00" in raw_bytes[:512]:
        for enc in ("utf-16-le", "utf-16-be", "utf-32-le", "utf-32-be"):
            try:
                decoded = raw_bytes.decode(enc)
                if any(ch.isprintable() for ch in decoded[:128]):
                    return decoded
            except UnicodeDecodeError:
                continue
    return raw_bytes.decode("utf-8", errors="replace")


@contextlib.contextmanager
def acquire_file_lock(target_path: str | Path, *, shared: bool = False, direct_target: bool = False):
    tgt = Path(target_path).expanduser()
    try:
        canon = tgt.resolve()
    except OSError:
        canon = tgt
    if direct_target:
        mode = "rb" if (shared or not tgt.exists() or (os.name == "posix" and (tgt.stat().st_mode & 0o222) == 0)) else "r+b"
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


def inspect_python_ast_and_map(
    file_path: Path,
    *,
    local_modules: set[str] | None = None,
    source_text: str | None = None,
) -> dict[str, Any]:
    """Minimal AST check for syntax errors and non-stdlib top-level imports."""
    text = source_text if source_text is not None else file_path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(text, filename=str(file_path))
    except SyntaxError as exc:
        return {
            "syntax_error": {"line": exc.lineno or 1, "msg": exc.msg or str(exc)},
            "non_stdlib_imports": [],
        }

    stdlib = set(getattr(sys, "stdlib_module_names", ())) | set(sys.builtin_module_names)
    local_set = set(local_modules or ()) | {"homunculus", "scripts", "tests"}
    non_stdlib: list[dict[str, Any]] = []

    # Collect imports inside try/except ImportError blocks as optional lazy imports.
    optional_lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Try):
            handles_imp = any(
                h.type is None
                or (isinstance(h.type, ast.Name) and h.type.id in ("ImportError", "ModuleNotFoundError", "Exception"))
                or (
                    isinstance(h.type, ast.Tuple)
                    and any(isinstance(e, ast.Name) and e.id in ("ImportError", "ModuleNotFoundError") for e in h.type.elts)
                )
                for h in node.handlers
            )
            if handles_imp:
                for sub in ast.walk(node):
                    if isinstance(sub, (ast.Import, ast.ImportFrom)) and hasattr(sub, "lineno"):
                        optional_lines.add(sub.lineno)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            if node.lineno in optional_lines:
                continue
            for alias in node.names:
                top = alias.name.split(".")[0]
                if top not in stdlib and top not in local_set:
                    non_stdlib.append({"line": node.lineno, "stmt": f"import {alias.name}"})
        elif isinstance(node, ast.ImportFrom):
            if node.level > 0 or node.lineno in optional_lines:
                continue
            if node.module:
                top = node.module.split(".")[0]
                if top not in stdlib and top not in local_set:
                    non_stdlib.append({"line": node.lineno, "stmt": f"from {node.module} import ..."})

    return {"syntax_error": None, "non_stdlib_imports": non_stdlib}


def resolve_workspace_config(
    homunculus_root: str | Path | None = None,
    workspace: str | Path | None = None,
    workspace_dir: str | Path | None = None,
) -> dict[str, Any]:
    raw_ws = workspace if workspace is not None else workspace_dir
    start = Path(raw_ws).expanduser() if raw_ws else (safe_cwd(fallback=Path.home()) or Path.home())
    cfg, cfg_path = load_config(start)
    mem_root = resolve_memory_root(start)
    base_dir = cfg_path.parent if cfg_path else start.resolve()
    briefs_dir_cfg = str(cfg.get("study_briefs_dir") or "").strip()
    if briefs_dir_cfg:
        bp = Path(briefs_dir_cfg).expanduser()
        study_briefs_root = str(bp.resolve() if bp.is_absolute() else (base_dir / bp).resolve())
    elif mem_root is not None:
        study_briefs_root = str((mem_root.parent / "study_briefs").resolve())
    else:
        study_briefs_root = str((base_dir / "study_briefs").resolve())
    return {
        "homunculus_root": str(Path(homunculus_root).resolve() if homunculus_root else resolve_runtime_root()),
        "workspace_root": str(base_dir),
        "memory_root": str(mem_root) if mem_root else "",
        "study_briefs_root": study_briefs_root,
        "memory_mode": cfg.get("memory_mode", "headless"),
        "config": cfg,
    }


def enforce_anti_snoop_gate(*_args: Any, **_kwargs: Any) -> None:
    """In v2, engines are invoked directly as first-class Python package modules."""
    return None


def enforce_kernel_seal(*_args: Any, **_kwargs: Any) -> None:
    """No-op in v2: replaced by 0444 installed package copy + PreToolUse homunculus-guard."""
    return None


def verify_kernel_seal(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
    return {"status": "ok", "mode": "v2_core_guard"}


def ensure_directory_fresh(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
    return {"status": "ok", "mode": "v2_fts5_lazy"}


_ENGINE_CACHE: dict[str, ModuleType] = {}
_ENGINE_CACHE_LOCK = threading.RLock()


def load_engine_module(cache_key: str, engine_path: Path) -> ModuleType:
    """Load a bundled legacy engine with this v2 compat shim bound as `homunculus_paths`."""
    with _ENGINE_CACHE_LOCK:
        if cache_key in _ENGINE_CACHE:
            return _ENGINE_CACHE[cache_key]
        sys.modules["homunculus_paths"] = sys.modules[__name__]
        spec = importlib.util.spec_from_file_location(cache_key, str(engine_path))
        if spec is None or spec.loader is None:
            raise ImportError(f"Unable to load Homunculus engine module from {engine_path}")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[cache_key] = mod
        spec.loader.exec_module(mod)
        _ENGINE_CACHE[cache_key] = mod
        return mod
