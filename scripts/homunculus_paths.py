#!/usr/bin/env python3
"""Homunculus Cross-OS Dynamic Workspace, Memory-Mode & Runtime Capability Resolver.

Resolves Homunculus framework and target project paths generically across
Windows, macOS, and Linux.

Requires ONLY Python 3.10+ standard library (zero third-party pip packages) and operates
in both Zero-Install "Drop-In & Point" mode and Optional Installer mode.

=== DEVELOPER & AI NAVIGATION MAP ===
  Owning Module : Core Framework (`scripts/`)
  Callers       : All 12 core/skill Python scripts, `install.sh`, `install.ps1`, `post-worktree-sync.sh`, `test_foundation.py`, `test_project_memory.py`, `test_adapters.py`
  Callees       : Stdlib only; lazy-loads `sync_memory.py` inside `ensure_directory_fresh()`
  Contract      : `scripts/script_contracts.json` [`homunculus_paths.py`]
  CLI Flags     : --workspace, --homunculus-root, --memory-root, --init-config, --memory-mode, --memory-dir, --simulate-os, --check, --ensure-fresh, --map, --sync-maps, --lock-core, --unlock-core, --verify-seal, --sudo-unlock, --files, --reason, --sudo-seal, --sudo-revoke, --unlock-scope, --lock-scope, --set-sudo-policy, --enforced-roots, --protect-builtin-ring1, --enroll-seal-signer, --seal-signing, --signature-storage, --signing-key, --allowed-signers, --signer-principal, --enroll-remote-turnkeys, --turnkey-ttl-minutes, --remote-turnkey, --quiet, --json
  Symbol Index  (jump directly via read_file StartLine/EndLine):
    - def parse_frontmatter_full (#L180-L231)        | def parse_frontmatter (#L234-L237)
    - def strip_yaml_frontmatter (#L240-L243)        | def norm_slash_path (#L246-L273)
    - def enforce_anti_snoop_gate (#L276-L330)       | def decode_file_text (#L333-L354)
    - def detect_os_tier (#L357-L390)                | def resolve_homunculus_root (#L393-L420)
    - def _find_git_root (#L423-L428)                | def resolve_workspace_config (#L431-L551)
    - def probe_runtime_capabilities (#L554-L582)    | def write_workspace_config (#L585-L623)
    - def _probe_writable_cache_dir (#L645-L656)     | def _resolve_tree_stamp_cache_dir (#L662-L682)
    - def _resolve_memory_root_fast (#L685-L712)     | def _read_git_head_signature (#L715-L749)
    - def read_git_head_sha (#L752-L770)             | def _clone_ast_info (#L783-L803)
    - def _load_ast_disk_cache (#L806-L827)          | def _save_ast_disk_cache_entry (#L830-L848)
    - def inspect_python_ast_and_map (#L851-L990)    | def _format_symbol_index_lines (#L993-L1005)
    - def load_script_contract (#L1008-L1022)        | def record_preflight_receipt (#L1025-L1101)
    - def sync_script_navigation_map (#L1104-L1161)  | def _compute_structural_stamp (#L1164-L1225)
    - def _load_sync_memory_module (#L1228-L1241)    | def ensure_directory_fresh (#L1244-L1330)
    - class KernelPrivilegeError (#L1333-L1339)      | def _is_ignored_ring_artifact (#L1342-L1354)
    - def classify_ring_path (#L1357-L1382)          | def iter_ring_files (#L1385-L1428)
    - def _set_file_lock_mode (#L1431-L1434)         | def _hash_ring0_file_linearizable (#L1437-L1459)
    - def _compute_kernel_seal_digest (#L1462-L1464) | def canonical_kernel_seal_signing_bytes (#L1467-L1481)
    - def canonical_governance_seal_signing_bytes (#L1484-L1493) | def canonical_lease_signing_bytes (#L1496-L1514)
    - def _is_iso_expired (#L1517-L1527)             | def acquire_file_lock (#L1531-L1589)
    - def locked_file_io (#L1593-L1602)              | def _atomic_write_json_mode (#L1605-L1630)
    - def _read_sudo_lease_unlocked (#L1633-L1644)   | def _read_sudo_lease (#L1647-L1652)
    - def _read_ring1_lease_unlocked (#L1655-L1664)  | def _read_ring1_lease (#L1667-L1672)
    - def _read_ring1_leased_scopes_unlocked (#L1675-L1680) | def _read_ring1_leased_scopes (#L1683-L1688)
    - def _cleanup_empty_fw_cache_dir (#L1691-L1698) | def _matches_enforced_roots (#L1701-L1714)
    - def _resolve_policy_config_dir (#L1723-L1740)  | def _select_signing_key_for_roots (#L1743-L1762)
    - def _extract_seal_signing_fields (#L1765-L1793) | def resolve_sudo_policy (#L1796-L1919)
    - def _stat_sig_linearizable (#L1922-L1940)      | def get_seal_signing_state_token (#L1943-L1963)
    - def _validate_and_parse_ssh_pubkey_file (#L1966-L2009) | def sign_payload_openssh (#L2012-L2071)
    - def verify_payload_openssh (#L2074-L2133)      | def record_detached_seal_signature (#L2136-L2173)
    - def load_detached_seal_signature (#L2176-L2190) | def sign_seal_document (#L2193-L2233)
    - def verify_seal_document_signature (#L2236-L2273) | def _derive_turnkey_digest (#L2276-L2293)
    - def _resolve_turnkey_store_path (#L2296-L2297) | def enroll_remote_turnkeys (#L2300-L2360)
    - def _match_unused_turnkey_entry (#L2363-L2377) | def _verify_remote_turnkey_without_burn (#L2380-L2420)
    - def _consume_remote_turnkey (#L2423-L2481)     | def _require_interactive_tty_if_needed (#L2507-L2629)
    - def _scandir_ring0_entries (#L2632-L2661)      | def verify_kernel_seal (#L2664-L2902)
    - def enforce_kernel_seal (#L2905-L2922)         | def _detect_ring12_splash_hazards (#L2925-L2961)
    - def sudo_unlock_files (#L2964-L3109)           | def sudo_seal_kernel (#L3112-L3224)
    - def sudo_revoke_lease (#L3227-L3247)           | def _resolve_user_scope_dir (#L3250-L3283)
    - def set_scope_lock_state (#L3286-L3403)        | def set_workstation_sudo_policy (#L3406-L3504)
    - def enroll_seal_signer (#L3507-L3634)          | def set_core_lock_state (#L3637-L3662)
    - def main (#L3665-L4118)
=== END NAVIGATION MAP ===
"""
from __future__ import annotations

import argparse
import ast
import codecs
import contextlib
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
import platform
import re
import secrets
import select
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows compatibility
    fcntl = None  # type: ignore[assignment]

try:
    import msvcrt
except ImportError:  # pragma: no cover - POSIX compatibility
    msvcrt = None  # type: ignore[assignment]

try:
    import pwd
except ImportError:  # pragma: no cover - Windows compatibility
    pwd = None  # type: ignore[assignment]

CONFIG_FILENAME = ".homunculus.json"
START_HERE_FILENAME = "HOMUNCULUS_START_HERE.md"
VALID_MEMORY_MODES = ("headless", "obsidian")
VALID_CLIENTS = ("all", "agents_md", "antigravity", "claude_code", "claude_cowork", "cursor")

# 3-Ring Privilege & Kernel Seal Architecture (v0.3.0)
RING0_TOP_DIRS: tuple[str, ...] = ("rules", "scripts", "templates/hooks", "templates/memory")
RING0_SKILLS: frozenset[str] = frozenset(
    {
        "project-memory",
        "claim-verification",
        "engineering-sandbox",
        "pre-commit-gate",
        "skill-architect",
        "subagent-orchestrator",
        "memory-hygiene",
    }
)
BUILTIN_RING1_SKILLS: frozenset[str] = frozenset(
    {
        "teach-me",
        "doc-and-card-studio",
        "visual-studio",
    }
)
RING2_TOP_DIRS: tuple[str, ...] = ("addons", "templates/community_sdk", "templates/diagrams")
KERNEL_SEAL_REL = "scripts/kernel_seal.json"
SUDO_LEASE_REL = ".cache/sudo_lease.json"
RING1_LEASE_REL = ".cache/ring1_lease.json"
SUDO_TURNKEYS_FILENAME = "sudo_turnkeys.json"
ALLOWED_SIGNERS_FILENAME = "allowed_signers"
SEAL_SIGNATURES_FILENAME = "seal_signatures.json"
VALID_SUDO_POLICIES: tuple[str, ...] = ("scoped_lease", "tty_turnkey")
VALID_SEAL_SIGNING_MODES: tuple[str, ...] = ("off", "optional", "required")
VALID_SIGNATURE_STORAGE_MODES: tuple[str, ...] = ("local_config", "inline")
KERNEL_SEAL_SIGN_NAMESPACE = "homunculus.kernel.v1"
GOVERNANCE_SEAL_SIGN_NAMESPACE = "homunculus.governance.v1"
SUDO_LEASE_SIGN_NAMESPACE = "homunculus.lease.v1"
DEFAULT_SIGNER_PRINCIPAL = "homunculus-seal"
_KERNEL_FILE_HASH_MEMO: dict[str, tuple[tuple[int, int, int, int, int], str]] = {}
_KERNEL_SEAL_JSON_MEMO: dict[str, tuple[Any, ...]] = {}

# Shared Clean-Room SHA-256 lowercase digests (zero plaintext storage in source)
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

# Shared allowed placeholder usernames in documentation examples
ALLOWED_PLACEHOLDER_USERS: frozenset[str] = frozenset(
    {
        "user",
        "username",
        "your_user",
        "your-user",
        "engineer",
        "developer",
        "example",
    }
)

# Shared hardcoded OS user-directory regexes across Linux, macOS, and Windows
RE_POSIX_HOME = re.compile(r"(?<![A-Za-z0-9_])/(?:home|Users)/([A-Za-z0-9._-]+)")
RE_WIN_USERS = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:\\\\?Users\\\\?([A-Za-z0-9._-]+)", re.IGNORECASE)


def parse_frontmatter_full(
    text: str,
    *,
    coerce_bools: bool = False,
) -> tuple[dict[str, Any], str, int]:
    """Parse leading `--- ... ---` YAML frontmatter using 100% Python stdlib.

    Returns (fields_dict, body_text, body_start_line_1based). Supports quoted
    strings, folded/literal multiline scalars (`>-`, `>`, `|`, `|-`), and
    optional boolean coercion (`coerce_bools=True`).
    """
    norm = text.replace("\r\n", "\n")
    lines = norm.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text, 1
    end_idx = 0
    fields: dict[str, Any] = {}
    current_key: str | None = None
    for idx in range(1, len(lines)):
        raw_line = lines[idx]
        stripped_nl = raw_line.rstrip("\n")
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
    body = "".join(lines[end_idx + 1 :])
    return fields, body, end_idx + 2


def parse_frontmatter(text: str) -> dict[str, str]:
    """Parse leading YAML frontmatter into a string-valued dictionary."""
    fields, _body, _line = parse_frontmatter_full(text)
    return {k: str(v) for k, v in fields.items()}


def strip_yaml_frontmatter(text: str) -> str:
    """Return Markdown body with leading YAML frontmatter stripped."""
    _fields, body, _line = parse_frontmatter_full(text)
    return body.strip()


def norm_slash_path(p: str, resolve_links: bool = False) -> str:
    """Normalize path separators and optionally resolve symlinks via os.readlink (immune to os.path monkey-patches)."""
    s = p.replace("\\", "/")
    if not s.startswith("/") and not (len(s) > 2 and s[1:3] == ":/"):
        s = os.getcwd().replace("\\", "/").rstrip("/") + "/" + s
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
            cur = ("/" if s.startswith("/") else "") + "/".join(parts)
            for _ in range(16):
                try:
                    target = os.readlink(cur).replace("\\", "/")
                except OSError:
                    break
                if target.startswith("/") or (len(target) > 2 and target[1:3] == ":/"):
                    cur = norm_slash_path(target, resolve_links=False)
                else:
                    parent = ("/" + "/".join(parts[:-1])) if len(parts) > 1 else "/"
                    cur = norm_slash_path(parent.rstrip("/") + "/" + target, resolve_links=False)
                parts = [x for x in cur.split("/") if x]
    return ("/" if s.startswith("/") else "") + "/".join(parts)


def enforce_anti_snoop_gate(
    script_basename: str,
    raw_file: str,
    mod_name: str,
    hom_root: str = "",
) -> None:
    """Block ad-hoc `python3 -c`, `exec()`, `compile(..., fake_path)`, or external script imports of protected oracles."""
    orig_argv = getattr(sys, "orig_argv", [])
    if any(a in ("-c", "-") for a in orig_argv[1:4]):
        raise SystemExit(
            f"[ANTI-SNOOP GATE — BLOCKED] Executing or importing {script_basename} via `python3 -c` / stdin "
            f"is prohibited. Run `{script_basename}` directly via CLI."
        )
    argv0_base = (sys.argv[0] if sys.argv else "").replace("\\", "/").split("/")[-1]
    if not raw_file or (mod_name == "__main__" and argv0_base != script_basename):
        raise SystemExit(
            f"[ANTI-SNOOP GATE — BLOCKED] Executing {script_basename} via exec()/runpy inside {argv0_base!r} "
            f"is prohibited. Run `{script_basename}` directly via CLI."
        )
    if mod_name == "__main__":
        return
    if not hom_root:
        sdir = "/".join(norm_slash_path(raw_file, resolve_links=True).split("/")[:-1])
        hom_root = "/".join(sdir.split("/")[:-3])
    hom_prefix = norm_slash_path(hom_root).rstrip("/") + "/"
    stdlib_dir = norm_slash_path(os.path.dirname(os.__file__)).rstrip("/") + "/"
    depth = 1
    found_hom_caller = False
    bad_frame = ""
    while True:
        try:
            f = sys._getframe(depth)
        except ValueError:
            break
        fn = f.f_code.co_filename.replace("\\", "/")
        depth += 1
        if "importlib" in fn or fn.startswith("<frozen") or fn.endswith("/" + script_basename):
            continue
        if fn.startswith("<"):
            bad_frame = fn
            break
        abs_fn = norm_slash_path(fn)
        if abs_fn.startswith(hom_prefix):
            found_hom_caller = True
        elif abs_fn.startswith(stdlib_dir):
            continue
        else:
            bad_frame = fn
            break
    if bad_frame or not found_hom_caller:
        raise SystemExit(
            f"[ANTI-SNOOP GATE — BLOCKED] Importing {script_basename} from ad-hoc/external scripts "
            f"(caller={bad_frame or argv0_base!r}) to inspect source/regexes is prohibited. "
            f"Run `{script_basename}` via CLI and follow the [Fix Hint] on any flagged claim."
        )


def decode_file_text(raw_bytes: bytes) -> str:
    """Decode text handling UTF-8, UTF-16 (LE/BE), and UTF-32 (LE/BE) BOMs or NUL-interleaved bytes."""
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


def detect_os_tier(sys_platform: str | None = None) -> dict[str, Any]:
    """Classify host operating system across Windows, macOS, and Linux."""
    plat = (sys_platform or sys.platform).lower()
    if plat.startswith("linux"):
        return {
            "os_id": "linux",
            "os_label": "Linux",
            "priority_order": 1,
            "path_separator": "/",
            "shell_installer": "install.sh",
        }
    if plat == "darwin" or plat.startswith("darwin"):
        return {
            "os_id": "macos",
            "os_label": "macOS",
            "priority_order": 2,
            "path_separator": "/",
            "shell_installer": "install.sh",
        }
    if plat.startswith("win") or plat in ("msys", "cygwin"):
        return {
            "os_id": "windows",
            "os_label": "Windows",
            "priority_order": 3,
            "path_separator": "\\",
            "shell_installer": "install.ps1",
        }
    return {
        "os_id": "posix_other",
        "os_label": platform.system() or "POSIX",
        "priority_order": 4,
        "path_separator": os.sep,
        "shell_installer": "install.sh",
    }


def resolve_homunculus_root(explicit_root: str | Path | None = None) -> Path:
    """Resolve the Homunculus framework root without any hardcoded user/account paths."""
    if explicit_root:
        candidate = Path(explicit_root).expanduser().resolve()
        if candidate.is_dir():
            return candidate

    env_root = os.environ.get("HOMUNCULUS_ROOT", "").strip()
    if env_root:
        candidate = Path(env_root).expanduser().resolve()
        if candidate.is_dir():
            return candidate

    # Default: resolve relative to this script's location (Homunculus/scripts/homunculus_paths.py)
    script_parent = Path(__file__).resolve().parent
    if script_parent.name == "scripts" and (script_parent.parent / "rules").is_dir():
        return script_parent.parent

    # Walk up from current working directory looking for HOMUNCULUS_START_HERE.md
    cwd = Path.cwd().resolve()
    for directory in (cwd, *cwd.parents):
        if (directory / START_HERE_FILENAME).is_file():
            return directory
        nested = directory / "Homunculus"
        if (nested / START_HERE_FILENAME).is_file():
            return nested

    return script_parent.parent


def _find_git_root(start_dir: Path) -> Path | None:
    """Walk up from start_dir to locate a .git directory or file (worktree-safe)."""
    for directory in (start_dir, *start_dir.parents):
        if (directory / ".git").exists():
            return directory
    return None


def resolve_workspace_config(
    workspace_dir: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """Resolve active workspace root, memory mode (headless vs obsidian), and paths."""
    fw_root = Path(homunculus_root).expanduser().resolve() if homunculus_root else resolve_homunculus_root()
    start = Path(workspace_dir).expanduser().resolve() if workspace_dir else Path.cwd().resolve()

    found_configs: list[Path] = []
    for directory in (start, *start.parents):
        candidate = directory / CONFIG_FILENAME
        if candidate.is_file():
            found_configs.append(candidate)
    config_path: Path | None = found_configs[0] if found_configs else None

    def _load_cfg(cpath: Path) -> dict[str, Any]:
        try:
            return json.loads(cpath.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"Invalid JSON in {cpath}: {exc}") from exc

    raw_cfg: dict[str, Any] = {}
    if config_path is not None:
        raw_cfg = _load_cfg(config_path)
        project_root = config_path.parent
    else:
        git_root = _find_git_root(start)
        project_root = git_root if git_root is not None else start

    # Resolve memory directory: explicit HOMUNCULUS_MEMORY_ROOT env var -> .homunculus.json memory_dir -> ./memory
    env_mem_root = os.environ.get("HOMUNCULUS_MEMORY_ROOT", "").strip()
    if env_mem_root:
        env_mem_path = Path(env_mem_root.replace("\\", "/")).expanduser()
        memory_root = env_mem_path.resolve() if env_mem_path.is_absolute() else (project_root / env_mem_path).resolve()
    else:
        rel_memory = str(raw_cfg.get("memory_dir", "memory")).replace("\\", "/")
        memory_root = (project_root / rel_memory).resolve()
        # Multi-level umbrella fallback: if an inherited ancestor config (or $HOME/.homunculus.json) points to a
        # non-existent memory_dir, inspect ancestor or homunculus_rel_path umbrella configs that DO exist on disk,
        # while NEVER overriding a standalone new project's explicit local <start>/.homunculus.json (start != HOME).
        home_resolved = Path.home().resolve()
        if (
            config_path is not None
            and not memory_root.is_dir()
            and (config_path.parent != start or config_path.parent == home_resolved)
        ):
            fallback_candidates: list[Path] = list(found_configs[1:])
            rel_fw = str(raw_cfg.get("homunculus_rel_path", "")).replace("\\", "/").strip()
            if rel_fw:
                fw_target = (project_root / rel_fw).resolve()
                cur_anc = fw_target.parent
                while cur_anc != project_root and cur_anc != cur_anc.parent:
                    umb_cand = cur_anc / CONFIG_FILENAME
                    if umb_cand.is_file() and umb_cand not in fallback_candidates:
                        fallback_candidates.append(umb_cand)
                    if project_root not in cur_anc.parents:
                        break
                    cur_anc = cur_anc.parent
            for fb_cfg_path in fallback_candidates:
                fb_raw = _load_cfg(fb_cfg_path)
                fb_rel_mem = str(fb_raw.get("memory_dir", "memory")).replace("\\", "/")
                fb_mem_root = (fb_cfg_path.parent / fb_rel_mem).resolve()
                if fb_mem_root.is_dir():
                    config_path = fb_cfg_path
                    raw_cfg = fb_raw
                    project_root = fb_cfg_path.parent
                    memory_root = fb_mem_root
                    break

    # Resolve non-consumed study_briefs directory adjacent to memory_root:
    # explicit HOMUNCULUS_BRIEFS_ROOT env var -> .homunculus.json study_briefs_dir -> <memory_root.parent>/study_briefs
    env_briefs_root = os.environ.get("HOMUNCULUS_BRIEFS_ROOT", "").strip()
    if env_briefs_root:
        env_briefs_path = Path(env_briefs_root.replace("\\", "/")).expanduser()
        study_briefs_root = (
            env_briefs_path.resolve() if env_briefs_path.is_absolute() else (project_root / env_briefs_path).resolve()
        )
    elif "study_briefs_dir" in raw_cfg and str(raw_cfg.get("study_briefs_dir", "")).strip():
        rel_briefs = str(raw_cfg.get("study_briefs_dir", "study_briefs")).replace("\\", "/")
        study_briefs_root = (project_root / rel_briefs).resolve()
    else:
        study_briefs_root = (memory_root.parent / "study_briefs").resolve()

    # Determine memory_mode: explicit config -> env var -> auto-detect .obsidian -> default 'headless'
    cfg_mode = str(raw_cfg.get("memory_mode", "")).strip().lower()
    env_mode = os.environ.get("HOMUNCULUS_MEMORY_MODE", "").strip().lower()
    if cfg_mode in VALID_MEMORY_MODES:
        memory_mode = cfg_mode
    elif env_mode in VALID_MEMORY_MODES:
        memory_mode = env_mode
    elif (memory_root / ".obsidian").is_dir() or (project_root / ".obsidian").is_dir():
        memory_mode = "obsidian"
    else:
        memory_mode = "headless"

    os_info = detect_os_tier()
    capabilities = probe_runtime_capabilities(os_info["os_id"])

    return {
        "schema_version": "1.0.0",
        "os": os_info,
        "deployment_mode": "configured" if config_path is not None else "drop_in",
        "config_file": str(config_path) if config_path is not None else None,
        "homunculus_root": str(fw_root),
        "project_root": str(project_root),
        "memory_root": str(memory_root),
        "study_briefs_root": str(study_briefs_root),
        "memory_mode": memory_mode,
        "visual_studio_enabled": True,  # Always enabled in BOTH headless and obsidian modes
        "obsidian_ui_surfaces_enabled": memory_mode == "obsidian",
        "scratch_dir": str(Path(tempfile.gettempdir()) / "homunculus_scratch"),
        "paths": {
            "start_here": str(fw_root / START_HERE_FILENAME),
            "rules_dir": str(fw_root / "rules"),
            "skills_dir": str(fw_root / "skills"),
            "adapters_dir": str(fw_root / "adapters"),
            "templates_dir": str(fw_root / "templates"),
            "scripts_dir": str(fw_root / "scripts"),
        },
        "capabilities": capabilities,
    }


def probe_runtime_capabilities(os_id: str) -> dict[str, Any]:
    """Probe sandbox isolation backends and optional rasterizers without failing closed."""
    has_git = shutil.which("git") is not None
    has_bwrap = shutil.which("bwrap") is not None
    has_btrfs = shutil.which("btrfs") is not None

    if os_id == "linux" and has_bwrap and has_btrfs:
        sandbox_backend = "linux_bwrap_btrfs_cow"
    elif os_id == "linux" and has_bwrap:
        sandbox_backend = "linux_bwrap_tempcopy"
    elif os_id == "macos":
        sandbox_backend = "macos_apfs_or_git_worktree" if has_git else "macos_tempcopy"
    elif has_git:
        sandbox_backend = f"{os_id}_git_worktree_or_tempcopy"
    else:
        sandbox_backend = f"{os_id}_tempcopy"

    rasterizers = [
        tool for tool in ("rsvg-convert", "resvg", "inkscape", "magick") if shutil.which(tool) is not None
    ]

    return {
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "python_executable": Path(sys.executable).name,
        "git_available": has_git,
        "sandbox_isolation_backend": sandbox_backend,
        "svg_visual_studio_ready": True,  # Pure Python stdlib SVG engine works on all OSes
        "optional_png_rasterizers": rasterizers,
    }


def write_workspace_config(
    workspace_dir: Path,
    homunculus_root: Path,
    memory_mode: str = "headless",
    memory_dir: str = "memory",
    clients: list[str] | None = None,
) -> Path:
    """Write a relative-path .homunculus.json config file inside workspace_dir."""
    if memory_mode not in VALID_MEMORY_MODES:
        raise ValueError(f"Unsupported memory_mode '{memory_mode}'. Choose from {VALID_MEMORY_MODES}.")

    workspace_dir = workspace_dir.resolve()
    homunculus_root = homunculus_root.resolve()
    try:
        rel_fw = os.path.relpath(homunculus_root, workspace_dir).replace("\\", "/")
    except ValueError:
        # Different drive letters on Windows fallback to POSIX-normalized path
        rel_fw = homunculus_root.as_posix()

    payload = {
        "schema_version": "1.0.0",
        "homunculus_rel_path": rel_fw,
        "memory_mode": memory_mode,
        "memory_dir": memory_dir,
        "study_briefs_dir": "study_briefs",
        "visual_studio": {
            "enabled": True,
            "default_format": "svg",
            "export_canvas_opt_in": False,
        },
        "enabled_clients": clients or ["antigravity", "claude_code", "claude_cowork", "cursor"],
        "compartment_firewall": {
            "enforce_secret_scan": True,
            "forbidden_tokens": [],
        },
    }
    cfg_path = workspace_dir / CONFIG_FILENAME
    cfg_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return cfg_path


_STAMP_IGNORE_DIRS = frozenset({
    ".git",
    ".cache",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    ".venv",
    "venv",
    ".tox",
    ".eggs",
    "build",
    "dist",
    ".obsidian",
})
_LOCAL_PATH_RE = re.compile(r'^local_path:\s*["\']?([^"\'\r\n]+)["\']?\s*$', re.MULTILINE)


def _probe_writable_cache_dir(cand: Path) -> bool:
    """Verify `cand` exists and can actually create files (catching `bwrap` `--ro-bind` `EROFS` mounts)."""
    try:
        cand.mkdir(parents=True, exist_ok=True)
        if not os.access(cand, os.W_OK):
            return False
        probe = cand / f".wprobe_{os.getpid()}"
        probe.write_bytes(b"")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        return False


_RESOLVED_STAMP_CACHE_DIR: tuple[str, Path] | None = None


def _resolve_tree_stamp_cache_dir() -> Path:
    """Resolve an out-of-repo stamp cache directory so freshness checks never dirty git status."""
    global _RESOLVED_STAMP_CACHE_DIR
    env_dir = os.environ.get("HOMUNCULUS_TREE_STAMP_CACHE", "").strip()
    if _RESOLVED_STAMP_CACHE_DIR is not None and _RESOLVED_STAMP_CACHE_DIR[0] == env_dir:
        cached_cand = _RESOLVED_STAMP_CACHE_DIR[1]
        if cached_cand.is_dir() and os.access(cached_cand, os.W_OK):
            return cached_cand

    candidates: list[Path] = []
    if env_dir:
        candidates.append(Path(env_dir).expanduser())
    candidates.append(Path.home() / ".cache" / "homunculus_tree_stamp")
    candidates.append(Path(tempfile.gettempdir()) / "homunculus_tree_stamp")
    for cand in candidates:
        if _probe_writable_cache_dir(cand):
            _RESOLVED_STAMP_CACHE_DIR = (env_dir, cand)
            return cand
    fallback = Path(tempfile.gettempdir())
    _RESOLVED_STAMP_CACHE_DIR = (env_dir, fallback)
    return fallback


def _resolve_memory_root_fast(workspace_dir: str | Path | None = None) -> Path:
    """Resolve `<memory_root>` without invoking subprocesses or `shutil.which` PATH scans."""
    start = Path(workspace_dir).expanduser().resolve() if workspace_dir else Path.cwd().resolve()
    config_path: Path | None = None
    for directory in (start, *start.parents):
        cand = directory / CONFIG_FILENAME
        if cand.is_file():
            config_path = cand
            break

    raw_cfg: dict[str, Any] = {}
    if config_path is not None:
        try:
            raw_cfg = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raw_cfg = {}
        project_root = config_path.parent
    else:
        git_root = _find_git_root(start)
        project_root = git_root if git_root is not None else start

    env_mem = os.environ.get("HOMUNCULUS_MEMORY_ROOT", "").strip()
    if env_mem:
        p = Path(env_mem.replace("\\", "/")).expanduser()
        return p.resolve() if p.is_absolute() else (project_root / p).resolve()

    rel_mem = str(raw_cfg.get("memory_dir", "memory")).replace("\\", "/")
    return (project_root / rel_mem).resolve()


def _read_git_head_signature(repo_dir: Path) -> str:
    """Read `.git/HEAD` (+ target ref) directly without spawning a `git` subprocess."""
    git_entry = repo_dir / ".git"
    try:
        if git_entry.is_file():
            txt = git_entry.read_text(encoding="utf-8", errors="ignore").strip()
            if txt.startswith("gitdir:"):
                git_dir = (repo_dir / txt.split(":", 1)[1].strip()).resolve()
            else:
                return ""
        elif git_entry.is_dir():
            git_dir = git_entry
        else:
            return ""

        head_file = git_dir / "HEAD"
        if not head_file.is_file():
            return ""
        head_val = head_file.read_text(encoding="utf-8", errors="ignore").strip()
        if head_val.startswith("ref:"):
            ref_rel = head_val.split(":", 1)[1].strip()
            ref_file = git_dir / ref_rel
            if ref_file.is_file():
                return f"{ref_rel}:{ref_file.read_text(encoding='utf-8', errors='ignore').strip()}"
            packed = git_dir / "packed-refs"
            if packed.is_file():
                for pline in packed.read_text(encoding="utf-8", errors="ignore").splitlines():
                    if pline.endswith(f" {ref_rel}") and not pline.startswith("#"):
                        sha_part = pline.split(" ", 1)[0].strip()
                        if len(sha_part) >= 12:
                            return f"{ref_rel}:{sha_part}"
                return f"{ref_rel}:packed:{packed.stat().st_mtime_ns}"
        return head_val
    except OSError:
        return ""


def read_git_head_sha(repo_dir: str | Path, length: int = 12) -> str:
    """Resolve short or full Git HEAD SHA in ~0.06ms via direct `.git/HEAD` read (with subprocess fallback)."""
    rpath = Path(repo_dir).expanduser().resolve()
    sig = _read_git_head_signature(rpath)
    if sig:
        candidate = sig.rsplit(":", 1)[-1].strip()
        if re.fullmatch(r"[0-9a-fA-F]{12,64}", candidate):
            return candidate[:length] if length > 0 else candidate
    if (rpath / ".git").exists():
        try:
            cmd = ["git", "-C", str(rpath), "rev-parse", f"--short={length}" if length > 0 else "HEAD", "HEAD"]
            if length <= 0:
                cmd = ["git", "-C", str(rpath), "rev-parse", "HEAD"]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=2.0, check=False)
            if proc.returncode == 0 and proc.stdout.strip():
                return proc.stdout.strip()
        except Exception:
            pass
    return ""


_RE_MAP_SYMBOL_ENTRY = re.compile(r"(def|class)\s+([A-Za-z0-9_]+)\s+\(#L(\d+)-L(\d+)\)")
_RE_NAV_MAP_BLOCK = re.compile(
    r"(=== DEVELOPER & AI NAVIGATION MAP ===\n)(.*?)(\n\s*=== END NAVIGATION MAP ===)",
    re.DOTALL,
)
_AST_MEM_CACHE: dict[str, dict[str, Any]] = {}
_AST_DISK_CACHE: dict[str, dict[str, Any]] | None = None
_AST_DISK_CACHE_DIR: Path | None = None


def _clone_ast_info(
    entry: dict[str, Any],
    fpath: Path,
    allowed_locals: set[str] | frozenset[str],
) -> dict[str, Any]:
    raw_imps = entry.get("raw_non_stdlib_imports", [])
    filtered_imps = [
        {"module": item["module"], "line": item["line"], "stmt": item["stmt"]}
        for item in raw_imps
        if item.get("root") not in allowed_locals
    ]
    return {
        "file": str(fpath),
        "syntax_error": dict(entry["syntax_error"]) if isinstance(entry.get("syntax_error"), dict) else None,
        "line_count": int(entry["line_count"]),
        "cli_flags": list(entry["cli_flags"]),
        "symbols": list(entry["symbols"]),
        "non_stdlib_imports": filtered_imps,
        "map_present": bool(entry["map_present"]),
        "map_mismatches": list(entry["map_mismatches"]),
    }


def _load_ast_disk_cache() -> dict[str, dict[str, Any]]:
    global _AST_DISK_CACHE, _AST_DISK_CACHE_DIR
    cdir = _resolve_tree_stamp_cache_dir()
    if _AST_DISK_CACHE is not None and _AST_DISK_CACHE_DIR == cdir:
        return _AST_DISK_CACHE
    _AST_DISK_CACHE_DIR = cdir
    cand_files = [cdir / "ast_kernel_cache_v3.json"]
    if not os.environ.get("HOMUNCULUS_TREE_STAMP_CACHE", "").strip():
        home_seed = Path.home() / ".cache" / "homunculus_tree_stamp" / "ast_kernel_cache_v3.json"
        if home_seed != cand_files[0]:
            cand_files.append(home_seed)
    for cfile in cand_files:
        if cfile.is_file():
            try:
                raw = json.loads(cfile.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    _AST_DISK_CACHE = raw
                    return _AST_DISK_CACHE
            except (OSError, json.JSONDecodeError):
                continue
    _AST_DISK_CACHE = {}
    return _AST_DISK_CACHE


def _save_ast_disk_cache_entry(cache_key: str, entry: dict[str, Any]) -> None:
    disk_map = _load_ast_disk_cache()
    disk_map[cache_key] = entry
    if len(disk_map) > 256:
        keep_keys = list(disk_map.keys())[-192:]
        trimmed = {k: disk_map[k] for k in keep_keys}
        disk_map.clear()
        disk_map.update(trimmed)
    cdir = _AST_DISK_CACHE_DIR or _resolve_tree_stamp_cache_dir()
    cfile = cdir / "ast_kernel_cache_v3.json"
    tmp_file = cdir / f".ast_kernel_cache_v3.{os.getpid()}.tmp"
    try:
        tmp_file.write_text(json.dumps(disk_map, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp_file, cfile)
    except OSError:
        try:
            tmp_file.unlink(missing_ok=True)
        except OSError:
            pass


def inspect_python_ast_and_map(
    file_path: str | Path,
    local_modules: set[str] | frozenset[str] | None = None,
    source_text: str | None = None,
) -> dict[str, Any]:
    """Single-Pass Unified AST Kernel (`Pairing C`) with content-addressed SHA-256 memoization.

    Parses `file_path` once with `ast.parse()` and simultaneously extracts:
      1. Top-level `def`/`async def`/`class` symbols with exact `#Lstart-Lend` coordinates
      2. CLI flags (`add_argument(...)`) in source order
      3. Non-stdlib third-party import violations (`sys.stdlib_module_names` + `local_modules`)
      4. Verification of the in-script `=== DEVELOPER & AI NAVIGATION MAP ===` header against the live AST
    """
    fpath = Path(file_path)
    if source_text is None:
        try:
            source_text = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            return {
                "file": str(fpath),
                "syntax_error": {"line": 1, "msg": str(exc)},
                "line_count": 0,
                "cli_flags": [],
                "symbols": [],
                "non_stdlib_imports": [],
                "map_present": False,
                "map_mismatches": [f"OSError: {exc}"],
            }

    allowed_locals = set(local_modules or ()) | {"homunculus_paths"}
    content_sha = hashlib.sha256(source_text.encode("utf-8", errors="surrogateescape")).hexdigest()[:24]
    cache_key = f"v3:{content_sha}"

    mem_hit = _AST_MEM_CACHE.get(cache_key)
    if mem_hit is not None:
        return _clone_ast_info(mem_hit, fpath, allowed_locals)
    disk_hit = _load_ast_disk_cache().get(cache_key)
    if isinstance(disk_hit, dict) and "line_count" in disk_hit and "symbols" in disk_hit:
        _AST_MEM_CACHE[cache_key] = disk_hit
        return _clone_ast_info(disk_hit, fpath, allowed_locals)

    lines = source_text.splitlines()
    line_count = len(lines)
    try:
        tree = ast.parse(source_text, filename=str(fpath))
    except SyntaxError as exc:
        return {
            "file": str(fpath),
            "syntax_error": {"line": exc.lineno or 1, "msg": exc.msg or "SyntaxError"},
            "line_count": line_count,
            "cli_flags": [],
            "symbols": [],
            "non_stdlib_imports": [],
            "map_present": False,
            "map_mismatches": [f"SyntaxError at L{exc.lineno or 1}: {exc.msg}"],
        }

    symbols: list[dict[str, Any]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            kind = "class" if isinstance(node, ast.ClassDef) else "def"
            start_ln = int(getattr(node, "lineno", 1))
            end_ln = int(getattr(node, "end_lineno", start_ln))
            is_pub = not node.name.startswith("_")
            symbols.append(
                {
                    "kind": kind,
                    "name": node.name,
                    "start_line": start_ln,
                    "end_line": end_ln,
                    "is_public": is_pub,
                    "anchor": f"{node.name}(#L{start_ln}-L{end_ln})",
                }
            )

    stdlib_names = getattr(sys, "stdlib_module_names", frozenset())
    cli_flags: list[str] = []
    seen_flags: set[str] = set()
    raw_non_stdlib_imports: list[dict[str, Any]] = []

    for node in ast.walk(tree):
        lineno = int(getattr(node, "lineno", 1))
        if isinstance(node, ast.Import):
            for alias in node.names:
                mod_root = alias.name.split(".")[0]
                if mod_root not in stdlib_names:
                    raw_non_stdlib_imports.append(
                        {"module": alias.name, "root": mod_root, "line": lineno, "stmt": f"import {alias.name}"}
                    )
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            mod_root = node.module.split(".")[0]
            if mod_root not in stdlib_names:
                raw_non_stdlib_imports.append(
                    {"module": node.module, "root": mod_root, "line": lineno, "stmt": f"from {node.module}"}
                )
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == "add_argument" and node.args:
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        val = arg.value.strip()
                        if val and val not in seen_flags:
                            seen_flags.add(val)
                            cli_flags.append(val)

    head_window = "\n".join(lines[:220])
    m_nav = _RE_NAV_MAP_BLOCK.search(head_window)
    map_present = m_nav is not None
    doc_head = m_nav.group(2) if m_nav is not None else ""
    map_mismatches: list[str] = []
    if map_present:
        doc_entries = {
            m.group(2): (m.group(1), int(m.group(3)), int(m.group(4)))
            for m in _RE_MAP_SYMBOL_ENTRY.finditer(doc_head)
        }
        ast_entries = {s["name"]: (s["kind"], s["start_line"], s["end_line"]) for s in symbols}
        for sym_name, ast_coord in ast_entries.items():
            if sym_name not in doc_entries:
                map_mismatches.append(f"Missing symbol in navigation map: {sym_name} (#L{ast_coord[1]}-L{ast_coord[2]})")
            elif doc_entries[sym_name] != ast_coord:
                d_coord = doc_entries[sym_name]
                map_mismatches.append(
                    f"Drifted line range for {sym_name}: map has #L{d_coord[1]}-L{d_coord[2]} vs AST #L{ast_coord[1]}-L{ast_coord[2]}"
                )
        for doc_sym in doc_entries:
            if doc_sym not in ast_entries:
                map_mismatches.append(f"Removed symbol still listed in navigation map: {doc_sym}")

    result_entry = {
        "file": str(fpath),
        "syntax_error": None,
        "line_count": line_count,
        "cli_flags": cli_flags,
        "symbols": symbols,
        "raw_non_stdlib_imports": raw_non_stdlib_imports,
        "map_present": map_present,
        "map_mismatches": map_mismatches,
    }
    _AST_MEM_CACHE[cache_key] = result_entry
    _save_ast_disk_cache_entry(cache_key, result_entry)
    return _clone_ast_info(result_entry, fpath, allowed_locals)


def _format_symbol_index_lines(symbols: list[dict[str, Any]]) -> list[str]:
    if not symbols:
        return ["    - (module-level execution / no top-level def or class)"]
    entries = [f"{s['kind']} {s['name']} (#L{s['start_line']}-L{s['end_line']})" for s in symbols]
    rows: list[str] = []
    for idx in range(0, len(entries), 2):
        left = entries[idx]
        if idx + 1 < len(entries):
            right = entries[idx + 1]
            rows.append(f"    - {left:<46} | {right}")
        else:
            rows.append(f"    - {left}")
    return rows


def load_script_contract(fw_root: str | Path, script_path: str | Path) -> dict[str, Any]:
    """Load the TIER1 clean-room script contract entry from `scripts/script_contracts.json` (Decision 4C)."""
    root_p = Path(fw_root).resolve()
    sp = Path(script_path)
    contracts_file = root_p / "scripts" / "script_contracts.json"
    if not contracts_file.is_file():
        return {}
    try:
        data = json.loads(contracts_file.read_text(encoding="utf-8"))
        scripts_map = data.get("scripts", {})
        if sp.name in scripts_map:
            return dict(scripts_map[sp.name])
    except Exception:
        return {}
    return {}


def record_preflight_receipt(
    fw_root: str | Path,
    script_path: str | Path,
    memory_root: str | Path | None = None,
    project_name: str = "",
) -> dict[str, Any]:
    """
    Record a preflight receipt in `.cache/preflight_state.json` bound to `(script_rel_path, pre_edit_blob_sha256, session_date)` (Decision 4A).
    """
    root_p = Path(fw_root).resolve()
    sp = Path(script_path).resolve()
    try:
        rel_p = sp.relative_to(root_p).as_posix()
    except ValueError:
        rel_p = sp.name

    live_bytes = sp.read_bytes() if sp.is_file() else b""
    live_sha = hashlib.sha256(live_bytes).hexdigest()[:16]
    head_sha = live_sha
    if (root_p / ".git").exists():
        try:
            proc = subprocess.run(
                ["git", "-C", str(root_p), "show", f"HEAD:{rel_p}"],
                capture_output=True,
                timeout=2.0,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout:
                head_sha = hashlib.sha256(proc.stdout).hexdigest()[:16]
        except Exception:
            pass

    import datetime as _dt

    session_date = _dt.date.today().isoformat()
    receipt = {
        "project": project_name,
        "script": sp.name,
        "script_rel_path": rel_p,
        "abs_path": str(sp),
        "pre_edit_blob_sha256": live_sha,
        "git_head_blob_sha256": head_sha,
        "session_date": session_date,
        "disposed": False,
    }

    cache_dirs: list[Path] = []
    if memory_root:
        mem_p = Path(memory_root).expanduser().resolve()
        if mem_p.is_dir():
            cache_dirs.append(mem_p / ".cache")
        cache_dirs.append(_resolve_tree_stamp_cache_dir())
    else:
        cache_dirs.extend([_resolve_tree_stamp_cache_dir(), root_p / ".cache"])
        auto_mem = _resolve_memory_root_fast()
        if auto_mem is not None and auto_mem.is_dir():
            cache_dirs.append(auto_mem / ".cache")

    for cdir in cache_dirs:
        try:
            cdir.mkdir(parents=True, exist_ok=True)
            pfile = cdir / "preflight_state.json"
            existing: dict[str, Any] = {}
            if pfile.is_file():
                try:
                    existing = json.loads(pfile.read_text(encoding="utf-8"))
                except Exception:
                    existing = {}
            receipts_map = existing.setdefault("receipts", {})
            receipts_map[rel_p] = receipt
            receipts_map[sp.name] = receipt
            pfile.write_text(json.dumps(existing, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            pfile.chmod(0o600)
        except OSError:
            pass

    return receipt


def sync_script_navigation_map(file_path: str | Path, write: bool = True) -> dict[str, Any]:
    """Two-pass fixed-point auto-healer for `=== DEVELOPER & AI NAVIGATION MAP ===` headers (`Pairing A` + `Decision 4C`)."""
    fpath = Path(file_path)
    try:
        orig_text = fpath.read_text(encoding="utf-8")
    except OSError as exc:
        return {"file": str(fpath), "status": "ERROR", "updated": False, "reason": str(exc)}

    if "=== DEVELOPER & AI NAVIGATION MAP ===" not in orig_text[:4096]:
        return {"file": str(fpath), "status": "NO_MAP_HEADER", "updated": False}

    cur_text = orig_text
    contract_line = f"  Contract      : `scripts/script_contracts.json` [`{fpath.name}`]"
    for _pass in range(2):
        info = inspect_python_ast_and_map(fpath, source_text=cur_text)
        if info["syntax_error"] is not None:
            return {"file": str(fpath), "status": "SYNTAX_ERROR", "updated": False}
        sym_lines = _format_symbol_index_lines(info["symbols"])
        flags_line = ", ".join(info["cli_flags"]) if info["cli_flags"] else "(none / library or positional)"

        def _rebuild_block(match: re.Match[str]) -> str:
            header = match.group(1)
            body = match.group(2)
            footer = match.group(3)
            kept_meta: list[str] = []
            has_contract = False
            for ln in body.splitlines():
                if ln.strip().startswith("Symbol Index"):
                    break
                if ln.strip().startswith("Contract"):
                    kept_meta.append(contract_line)
                    has_contract = True
                elif ln.strip().startswith("CLI Flags"):
                    if not has_contract:
                        kept_meta.append(contract_line)
                        has_contract = True
                    kept_meta.append(f"  CLI Flags     : {flags_line}")
                else:
                    kept_meta.append(ln)
            if not has_contract:
                kept_meta.append(contract_line)
            kept_meta.append("  Symbol Index  (jump directly via read_file StartLine/EndLine):")
            kept_meta.extend(sym_lines)
            return header + "\n".join(kept_meta) + footer

        cur_text = _RE_NAV_MAP_BLOCK.sub(_rebuild_block, cur_text, count=1)

    updated = cur_text != orig_text
    if updated and write:
        fpath.write_text(cur_text, encoding="utf-8")
    final_info = inspect_python_ast_and_map(fpath, source_text=cur_text)
    return {
        "file": str(fpath),
        "status": "UPDATED" if updated else "FRESH",
        "updated": updated,
        "symbol_count": len(final_info["symbols"]),
        "mismatches": final_info["map_mismatches"],
    }


def _compute_structural_stamp(
    memory_root: Path,
    cached_hub_mtimes: dict[str, int] | None = None,
    cached_repo_roots: list[str] | None = None,
) -> dict[str, Any]:
    """Compute a ~1.7ms dentry + git-HEAD structural digest across memory_root and indexed repos."""
    projects_dir = memory_root / "Projects"
    hub_mtimes: dict[str, int] = {}
    if projects_dir.is_dir():
        for hub in sorted(projects_dir.glob("*/*.md")):
            if hub.stem == hub.parent.name:
                try:
                    hub_mtimes[str(hub)] = hub.stat().st_mtime_ns
                except OSError:
                    continue

    if (
        cached_hub_mtimes is not None
        and cached_repo_roots is not None
        and hub_mtimes == cached_hub_mtimes
    ):
        repo_roots = [Path(p) for p in cached_repo_roots]
    else:
        repo_roots = []
        seen_r: set[str] = set()
        for hub_str in sorted(hub_mtimes.keys()):
            try:
                txt = Path(hub_str).read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            m = _LOCAL_PATH_RE.search(txt[:2048])
            if not m:
                continue
            lp = m.group(1).strip().replace("\\", "/")
            if not lp:
                continue
            cand = Path(lp)
            resolved_r = cand.resolve() if cand.is_absolute() else (memory_root / cand).resolve()
            r_str = str(resolved_r)
            if r_str not in seen_r and resolved_r.is_dir():
                seen_r.add(r_str)
                repo_roots.append(resolved_r)

    hasher = hashlib.sha256()
    for root in (memory_root, *repo_roots):
        if not root.is_dir():
            hasher.update(f"MISSING:{root}\n".encode("utf-8"))
            continue
        hasher.update(f"ROOT:{root}|HEAD:{_read_git_head_signature(root)}\n".encode("utf-8"))
        for dirpath, dirnames, filenames in os.walk(root, topdown=True, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if d not in _STAMP_IGNORE_DIRS)
            filenames_sorted = sorted(filenames)
            rel_d = os.path.relpath(dirpath, root).replace("\\", "/")
            hasher.update(
                f"D:{rel_d}|{'/'.join(dirnames)}|{'/'.join(filenames_sorted)}\n".encode("utf-8")
            )

    return {
        "digest": hasher.hexdigest()[:24],
        "hub_mtimes": hub_mtimes,
        "repo_roots": [str(r) for r in repo_roots],
    }


def _load_sync_memory_module(fw_root: Path) -> Any:
    existing = sys.modules.get("sync_memory")
    if existing is not None and hasattr(existing, "sync_all_project_trees"):
        return existing
    sync_script = fw_root / "skills" / "project-memory" / "scripts" / "sync_memory.py"
    if not sync_script.is_file():
        return None
    spec = importlib.util.spec_from_file_location("sync_memory", sync_script)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["sync_memory"] = mod
    spec.loader.exec_module(mod)
    return mod


def ensure_directory_fresh(
    workspace_dir: str | Path | None = None,
    homunculus_root: str | Path | None = None,
    memory_root_override: str | Path | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """
    Fast (`~3.2ms` cached / `~25ms` rebuild) write-if-changed structural freshness guard for
    `<memory_root>/Directory/*.md` and `Projects/<P>/<P>.md` `AUTO-TREE` blocks.

    Automatically skips on read-only filesystems (`EROFS` inside `bwrap` when `memory/` is not
    a writable target), when `HOMUNCULUS_DISABLE_AUTO_TREE_SYNC=1`, and in Zero-Vault repositories.
    """
    if not force and os.environ.get("HOMUNCULUS_DISABLE_AUTO_TREE_SYNC") == "1":
        return {"status": "SKIPPED_DISABLED", "synced": False}

    try:
        fw_root = resolve_homunculus_root(homunculus_root)
        mem_root = (
            Path(memory_root_override).expanduser().resolve()
            if memory_root_override
            else _resolve_memory_root_fast(workspace_dir)
        )
        if not (mem_root / "Projects").is_dir():
            return {"status": "SKIPPED_NO_MEMORY", "synced": False, "memory_root": str(mem_root)}
        if not os.access(mem_root, os.W_OK):
            return {"status": "SKIPPED_READONLY", "synced": False, "memory_root": str(mem_root)}

        cache_dir = _resolve_tree_stamp_cache_dir()
        mem_key = hashlib.sha256(str(mem_root).encode("utf-8")).hexdigest()[:16]
        stamp_file = cache_dir / f"stamp_{mem_key}.json"

        cached_data: dict[str, Any] = {}
        stamp_candidates = [stamp_file]
        if not os.environ.get("HOMUNCULUS_TREE_STAMP_CACHE", "").strip():
            home_stamp = Path.home() / ".cache" / "homunculus_tree_stamp" / f"stamp_{mem_key}.json"
            if home_stamp != stamp_file:
                stamp_candidates.append(home_stamp)
        for cand_stamp in stamp_candidates:
            if cand_stamp.is_file():
                try:
                    cached_data = json.loads(cand_stamp.read_text(encoding="utf-8"))
                    if cached_data:
                        break
                except (OSError, json.JSONDecodeError):
                    cached_data = {}

        cur_stamp = _compute_structural_stamp(
            mem_root,
            cached_hub_mtimes=cached_data.get("hub_mtimes") if isinstance(cached_data.get("hub_mtimes"), dict) else None,
            cached_repo_roots=cached_data.get("repo_roots") if isinstance(cached_data.get("repo_roots"), list) else None,
        )
        dir_index_exists = (mem_root / "Directory" / "Directory_Index.md").is_file()

        if not force and dir_index_exists and cached_data.get("digest") == cur_stamp["digest"]:
            return {
                "status": "FRESH_CACHED",
                "synced": False,
                "memory_root": str(mem_root),
                "digest": cur_stamp["digest"],
            }

        sync_mod = _load_sync_memory_module(fw_root)
        if sync_mod is None:
            return {"status": "SKIPPED_NO_SYNC_MODULE", "synced": False, "memory_root": str(mem_root)}

        sync_res = sync_mod.sync_all_project_trees(mem_root)
        post_stamp = _compute_structural_stamp(
            mem_root,
            cached_hub_mtimes=None,
            cached_repo_roots=None,
        )
        try:
            stamp_file.write_text(json.dumps(post_stamp), encoding="utf-8")
        except OSError:
            pass

        updated_projs = sync_res.get("updated_projects", [])
        return {
            "status": "SYNCED",
            "synced": True,
            "memory_root": str(mem_root),
            "updated_projects": updated_projs,
            "digest": post_stamp["digest"],
        }
    except OSError as exc:
        return {"status": "SKIPPED_OS_ERROR", "synced": False, "reason": str(exc)}


class KernelPrivilegeError(RuntimeError):
    """Structured fail-closed privilege, splash-exposure, or kernel-tamper error."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"[{code}] {detail}")
        self.code = code
        self.detail = detail


def _is_ignored_ring_artifact(p: Path, fw_root: Path | None = None) -> bool:
    if fw_root is not None:
        try:
            check_parts = p.relative_to(fw_root).parts
        except ValueError:
            check_parts = p.parts
    else:
        check_parts = p.parts
    if "__pycache__" in check_parts or ".cache" in check_parts:
        return True
    if p.name in (".DS_Store", "Thumbs.db") or p.suffix in (".pyc", ".pyo", ".swp"):
        return True
    return False


def classify_ring_path(homunculus_root: str | Path, rel_or_abs: str | Path) -> str:
    """Classify a framework path into `'RING0'`, `'RING1'`, `'RING2'`, or `'USER_SPACE'`."""
    fw_root = Path(homunculus_root).resolve()
    raw = str(rel_or_abs).strip().replace("\\", "/")
    cand = Path(raw)
    if cand.is_absolute():
        try:
            rel_posix = cand.resolve().relative_to(fw_root).as_posix()
        except ValueError:
            return "EXTERNAL"
    else:
        rel_posix = raw.lstrip("./")

    if not rel_posix:
        return "USER_SPACE"
    for r0_prefix in RING0_TOP_DIRS:
        if rel_posix == r0_prefix or rel_posix.startswith(r0_prefix + "/"):
            return "RING0"
    if rel_posix.startswith("skills/"):
        parts = rel_posix.split("/")
        if len(parts) >= 2 and parts[1]:
            return "RING0" if parts[1] in RING0_SKILLS else "RING1"
    for r2_prefix in RING2_TOP_DIRS:
        if rel_posix == r2_prefix or rel_posix.startswith(r2_prefix + "/"):
            return "RING2"
    return "USER_SPACE"


def iter_ring_files(homunculus_root: str | Path, ring: str) -> list[Path]:
    """Deterministically enumerate regular files belonging to `RING0`, `RING1`, or `RING2`."""
    fw_root = Path(homunculus_root).resolve()
    ring_u = ring.strip().upper()
    out: list[Path] = []
    if ring_u == "RING0":
        for sub in RING0_TOP_DIRS:
            sdir = fw_root / sub
            if sdir.is_dir():
                for p in sorted(sdir.rglob("*")):
                    if p.is_file() and not p.is_symlink() and not _is_ignored_ring_artifact(p, fw_root):
                        if p.relative_to(fw_root).as_posix() == KERNEL_SEAL_REL:
                            continue
                        out.append(p)
        skills_dir = fw_root / "skills"
        if skills_dir.is_dir():
            for sk in sorted(RING0_SKILLS):
                sk_dir = skills_dir / sk
                if sk_dir.is_dir():
                    for p in sorted(sk_dir.rglob("*")):
                        if p.is_file() and not p.is_symlink() and not _is_ignored_ring_artifact(p, fw_root):
                            out.append(p)
        return sorted(out)

    if ring_u == "RING1":
        skills_dir = fw_root / "skills"
        if skills_dir.is_dir():
            for sk_dir in sorted(skills_dir.iterdir()):
                if sk_dir.is_dir() and sk_dir.name not in RING0_SKILLS and not sk_dir.name.startswith("."):
                    for p in sorted(sk_dir.rglob("*")):
                        if p.is_file() and not p.is_symlink() and not _is_ignored_ring_artifact(p, fw_root):
                            out.append(p)
        return sorted(out)

    if ring_u == "RING2":
        for sub in RING2_TOP_DIRS:
            sdir = fw_root / sub
            if sdir.is_dir():
                for p in sorted(sdir.rglob("*")):
                    if p.is_file() and not p.is_symlink() and not _is_ignored_ring_artifact(p, fw_root):
                        out.append(p)
        return sorted(out)

    raise ValueError(f"Unknown ring `{ring}` (expected RING0, RING1, or RING2).")


def _set_file_lock_mode(p: Path, *, lock: bool) -> None:
    has_exec = bool(p.stat().st_mode & 0o111)
    target_mode = (0o555 if has_exec else 0o444) if lock else (0o755 if has_exec else 0o644)
    p.chmod(target_mode)


def _hash_ring0_file_linearizable(p: Path, st: os.stat_result | None = None) -> str:
    st_use = st if st is not None else p.stat()
    key = os.fspath(p)
    sig = (st_use.st_dev, st_use.st_ino, st_use.st_size, st_use.st_mtime_ns, st_use.st_ctime_ns)
    now_ns = time.time_ns()
    recent_tick = (
        abs(now_ns - st_use.st_mtime_ns) < 50_000_000
        or abs(now_ns - st_use.st_ctime_ns) < 50_000_000
    )
    if not recent_tick:
        cached = _KERNEL_FILE_HASH_MEMO.get(key)
        if cached is not None and cached[0] == sig:
            return cached[1]
    h = hashlib.sha256()
    with p.open("rb") as fh:
        while True:
            chunk = fh.read(131072)
            if not chunk:
                break
            h.update(chunk)
    digest = h.hexdigest()
    _KERNEL_FILE_HASH_MEMO[key] = (sig, digest)
    return digest


def _compute_kernel_seal_digest(entries: dict[str, dict[str, Any]]) -> str:
    canonical = json.dumps(entries, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def canonical_kernel_seal_signing_bytes(seal_obj: dict[str, Any]) -> bytes:
    """Build deterministic domain-separated signing payload covering Ring-0 & built-in Ring-1 manifests."""
    r1_entries = dict(seal_obj.get("ring1_builtin_entries") or {})
    r1_digest = hashlib.sha256(
        json.dumps(r1_entries, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    payload = {
        "domain": KERNEL_SEAL_SIGN_NAMESPACE,
        "entry_count": int(seal_obj.get("entry_count", len(seal_obj.get("entries") or {}))),
        "ring": str(seal_obj.get("ring", "RING0")),
        "ring1_builtin_digest": r1_digest,
        "schema_version": str(seal_obj.get("schema_version", "1.1")),
        "seal_digest": str(seal_obj.get("seal_digest", "")),
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_governance_seal_signing_bytes(seal_obj: dict[str, Any]) -> bytes:
    """Build deterministic domain-separated signing payload for `Directory/governance_seal.json`."""
    payload = {
        "domain": GOVERNANCE_SEAL_SIGN_NAMESPACE,
        "latest_audit_entry_sha256": str(seal_obj.get("latest_audit_entry_sha256", "")),
        "locked": bool(seal_obj.get("locked", False)),
        "schema_version": str(seal_obj.get("schema_version", "1.1")),
        "seal_root_sha256": str(seal_obj.get("seal_root_sha256", "")),
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_lease_signing_bytes(
    fw_root: Path,
    ring: str,
    seal_digest: str,
    granted_at: str,
    expires_at: str,
    items: list[str],
) -> bytes:
    """Build deterministic domain-separated signing payload for active `.cache/*_lease.json` files."""
    payload = {
        "domain": SUDO_LEASE_SIGN_NAMESPACE,
        "expires_at": str(expires_at or ""),
        "granted_at": str(granted_at or ""),
        "homunculus_root": str(fw_root.resolve()),
        "items": sorted(str(x).strip().replace("\\", "/") for x in items if str(x).strip()),
        "ring": str(ring),
        "seal_digest": str(seal_digest or ""),
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _is_iso_expired(expires_at: str) -> bool:
    raw = (expires_at or '').strip()
    if not raw:
        return False
    try:
        exp_dt = datetime.fromisoformat(raw.replace('Z', '+00:00'))
        if exp_dt.tzinfo is None:
            exp_dt = exp_dt.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) >= exp_dt
    except ValueError:
        return True


@contextlib.contextmanager
def acquire_file_lock(
    target_path: str | Path,
    *,
    shared: bool = False,
    direct_target: bool = False,
):
    """Cross-OS advisory lock (`fcntl.flock` on POSIX, `msvcrt.locking` on Windows).

    Uses a private `0700` temp-dir sidecar lock keyed by canonical target path by default
    so `os.replace()` swaps stay serialized without leaving lock artifacts in `.cache/`.
    Set `direct_target=True` to hold `LOCK_SH`/`LOCK_EX` directly on an existing target fd.
    """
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


@contextlib.contextmanager
def locked_file_io(
    target_path: str | Path,
    *,
    shared: bool = False,
    direct_target: bool = False,
):
    """Context manager yielding `(Path(target_path), lock_fh)` under `acquire_file_lock`."""
    tgt = Path(target_path)
    with acquire_file_lock(tgt, shared=shared, direct_target=direct_target) as lock_fh:
        yield tgt, lock_fh


def _atomic_write_json_mode(target_path: Path, payload: dict[str, Any], *, mode: int = 0o644) -> None:
    """Atomically write JSON with explicit file permissions via temp file + `os.replace`."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    if target_path.exists():
        try:
            target_path.chmod(mode | 0o200)
        except OSError:
            pass
    tmp_p = target_path.with_name(f".{target_path.name}.tmp.{os.getpid()}")
    fd = os.open(str(tmp_p), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, indent=2) + "\n")
            fh.flush()
        os.replace(str(tmp_p), str(target_path))
        try:
            target_path.chmod(mode)
        except OSError:
            pass
    except BaseException:
        try:
            if tmp_p.exists():
                tmp_p.unlink()
        except OSError:
            pass
        raise


def _read_sudo_lease_unlocked(lease_path: Path) -> dict[str, Any] | None:
    if not lease_path.is_file():
        return None
    try:
        payload = json.loads(lease_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            return None
        if _is_iso_expired(str(payload.get("expires_at", ""))):
            return None
        return payload
    except (OSError, json.JSONDecodeError):
        return None


def _read_sudo_lease(fw_root: Path) -> dict[str, Any] | None:
    lease_path = fw_root / SUDO_LEASE_REL
    if not lease_path.is_file():
        return None
    with acquire_file_lock(lease_path, shared=True):
        return _read_sudo_lease_unlocked(lease_path)


def _read_ring1_lease_unlocked(r1_path: Path) -> dict[str, Any] | None:
    if not r1_path.is_file():
        return None
    try:
        payload = json.loads(r1_path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict) or _is_iso_expired(str(payload.get("expires_at", ""))):
            return None
        return payload
    except (OSError, json.JSONDecodeError):
        return None


def _read_ring1_lease(fw_root: Path) -> dict[str, Any] | None:
    r1_path = fw_root / RING1_LEASE_REL
    if not r1_path.is_file():
        return None
    with acquire_file_lock(r1_path, shared=True):
        return _read_ring1_lease_unlocked(r1_path)


def _read_ring1_leased_scopes_unlocked(r1_path: Path) -> set[str]:
    payload = _read_ring1_lease_unlocked(r1_path)
    if not payload:
        return set()
    scopes = payload.get("leased_scopes", [])
    return {str(s).strip().replace("\\", "/") for s in scopes if str(s).strip()}


def _read_ring1_leased_scopes(fw_root: Path) -> set[str]:
    payload = _read_ring1_lease(fw_root)
    if not payload:
        return set()
    scopes = payload.get("leased_scopes", [])
    return {str(s).strip().replace("\\", "/") for s in scopes if str(s).strip()}


def _cleanup_empty_fw_cache_dir(fw_root: Path) -> None:
    cdir = fw_root / ".cache"
    if cdir.is_dir():
        try:
            if not any(cdir.iterdir()):
                cdir.rmdir()
        except OSError:
            pass


def _matches_enforced_roots(
    roots_to_check: tuple[Path, ...],
    enf_raw: Any,
    *,
    is_temp_scope: bool,
    allow_cfg_override_wildcard: bool = False,
) -> bool:
    if isinstance(enf_raw, list) and enf_raw:
        for er in enf_raw:
            er_p = Path(str(er)).expanduser().resolve()
            if any(r == er_p or er_p in r.parents for r in roots_to_check):
                return True
        return False
    return bool(allow_cfg_override_wildcard or not is_temp_scope)


_SIGNING_MODE_RANK: dict[str, int] = {"off": 0, "optional": 1, "required": 2}
_SSH_PUBKEY_LINE_RE = re.compile(
    r"^(ssh-ed25519|sk-ssh-ed25519@openssh\.com|ecdsa-sha2-nistp\d+|sk-ecdsa-sha2-nistp256@openssh\.com|ssh-rsa)\s+([A-Za-z0-9+/=]+)(?:\s+.*)?$"
)


def _resolve_policy_config_dir(
    policy_info: dict[str, Any] | None = None,
    config_dir: str | Path | None = None,
) -> Path:
    if config_dir is not None:
        return Path(config_dir).expanduser().resolve()
    cfg_override = os.environ.get("HOMUNCULUS_SUDO_CONFIG_DIR", "").strip()
    if cfg_override:
        return Path(cfg_override).expanduser().resolve()
    if policy_info and policy_info.get("uid_enforced") and pwd is not None and hasattr(os, "getuid"):
        pol_src = str(policy_info.get("source", "")).strip()
        if pol_src and pol_src.startswith("/etc/homunculus"):
            return Path("/etc/homunculus")
        try:
            return Path(pwd.getpwuid(os.getuid()).pw_dir).resolve() / ".config" / "homunculus"
        except KeyError:
            pass
    return Path.home() / ".config" / "homunculus"


def _select_signing_key_for_roots(
    data: dict[str, Any],
    roots_to_check: tuple[Path, ...],
) -> str:
    per_root = data.get("per_root_signing_keys")
    if isinstance(per_root, dict) and per_root:
        best_len = -1
        best_key = ""
        for raw_root, raw_key in per_root.items():
            try:
                rp = Path(str(raw_root)).expanduser().resolve()
            except OSError:
                continue
            rp_s = str(rp)
            if any(r == rp or rp in r.parents for r in roots_to_check) and len(rp_s) > best_len:
                best_len = len(rp_s)
                best_key = str(raw_key or "").strip()
        if best_key:
            return best_key
    return str(data.get("signing_key_path", "")).strip()


def _extract_seal_signing_fields(
    data: dict[str, Any],
    cfg_dir: Path,
    roots_to_check: tuple[Path, ...],
) -> dict[str, Any]:
    mode = str(data.get("seal_signing", "off")).strip().lower()
    if mode not in VALID_SEAL_SIGNING_MODES:
        mode = "off"
    env_sign = os.environ.get("HOMUNCULUS_SEAL_SIGNING", "").strip().lower()
    if env_sign in _SIGNING_MODE_RANK and _SIGNING_MODE_RANK[env_sign] > _SIGNING_MODE_RANK[mode]:
        mode = env_sign

    storage = str(data.get("signature_storage", "local_config")).strip().lower()
    if storage not in VALID_SIGNATURE_STORAGE_MODES:
        storage = "local_config"
    principal = str(data.get("signer_principal", DEFAULT_SIGNER_PRINCIPAL)).strip() or DEFAULT_SIGNER_PRINCIPAL
    signing_key = _select_signing_key_for_roots(data, roots_to_check)
    raw_as = str(data.get("allowed_signers_path", "")).strip()
    allowed_signers = str(Path(raw_as).expanduser().resolve()) if raw_as else str(cfg_dir / ALLOWED_SIGNERS_FILENAME)
    raw_ss = str(data.get("seal_signatures_path", "")).strip()
    seal_sigs = str(Path(raw_ss).expanduser().resolve()) if raw_ss else str(cfg_dir / SEAL_SIGNATURES_FILENAME)
    return {
        "seal_signing": mode,
        "signature_storage": storage,
        "signer_principal": principal,
        "signing_key_path": signing_key,
        "allowed_signers_path": allowed_signers,
        "seal_signatures_path": seal_sigs,
    }


def resolve_sudo_policy(
    homunculus_root: str | Path | None = None,
    *,
    target_root: str | Path | None = None,
) -> dict[str, Any]:
    """
    Resolve active Ring-0 sudo privilege policy (`'scoped_lease'` vs `'tty_turnkey'`)
    and opt-in OpenSSH seal signing settings (`seal_signing`: `'off'|'optional'|'required'`).

    Security Invariant:
      1. On POSIX, checks root-owned `/etc/homunculus/sudo_policy.json` (0644/0444, uid=0) first,
         then real kernel UID home (`pwd.getpwuid(os.getuid()).pw_dir`) so `HOME=/tmp/fake` spoofing
         CANNOT bypass an enforced workstation policy.
      2. `HOMUNCULUS_SUDO_POLICY` and `HOMUNCULUS_SEAL_SIGNING` can only ELEVATE, never downgrade.
      3. Fresh clones, CI, and `bwrap --tmpfs $HOME` sandboxes default cleanly to `seal_signing: 'off'`.
    """
    fw_root = resolve_homunculus_root(homunculus_root) if homunculus_root else Path(__file__).resolve().parent.parent
    fw_resolved = fw_root.resolve()
    temp_root = Path(tempfile.gettempdir()).resolve()
    if target_root is not None:
        tgt_resolved = Path(target_root).expanduser().resolve()
        tgt_is_temp = (tgt_resolved == temp_root) or (temp_root in tgt_resolved.parents)
        roots_to_check: tuple[Path, ...] = (tgt_resolved,) if tgt_is_temp else (fw_resolved, tgt_resolved)
    else:
        roots_to_check = (fw_resolved,)
    is_temp_scope = all((r == temp_root) or (temp_root in r.parents) for r in roots_to_check)
    env_pol = os.environ.get("HOMUNCULUS_SUDO_POLICY", "").strip().lower()

    # 0. Optional root-owned POSIX workstation/system policy (`/etc/homunculus/sudo_policy.json`)
    if os.name == "posix":
        etc_pol_file = Path("/etc/homunculus/sudo_policy.json")
        try:
            if etc_pol_file.is_file():
                st_etc = etc_pol_file.stat()
                if getattr(st_etc, "st_uid", -1) == 0 and (st_etc.st_mode & 0o022) == 0:
                    data_etc = json.loads(etc_pol_file.read_text(encoding="utf-8"))
                    pol_etc = str(data_etc.get("sudo_policy", "")).strip().lower()
                    if pol_etc in VALID_SUDO_POLICIES and _matches_enforced_roots(
                        roots_to_check,
                        data_etc.get("enforced_roots"),
                        is_temp_scope=is_temp_scope,
                        allow_cfg_override_wildcard=False,
                    ):
                        if env_pol == "tty_turnkey":
                            pol_etc = "tty_turnkey"
                        sign_fields = _extract_seal_signing_fields(data_etc, etc_pol_file.parent, roots_to_check)
                        return {
                            "policy": pol_etc,
                            "source": str(etc_pol_file),
                            "uid_enforced": True,
                            "protect_builtin_ring1": bool(data_etc.get("protect_builtin_ring1", False)),
                            **sign_fields,
                        }
        except (OSError, json.JSONDecodeError):
            pass

    # 1. Unspoofable kernel UID workstation policy check (POSIX)
    if pwd is not None and hasattr(os, "getuid"):
        try:
            real_home = Path(pwd.getpwuid(os.getuid()).pw_dir).resolve()
            uid_pol_file = real_home / ".config" / "homunculus" / "sudo_policy.json"
            if uid_pol_file.is_file():
                data = json.loads(uid_pol_file.read_text(encoding="utf-8"))
                pol = str(data.get("sudo_policy", "")).strip().lower()
                if pol in VALID_SUDO_POLICIES:
                    applies = _matches_enforced_roots(
                        roots_to_check,
                        data.get("enforced_roots"),
                        is_temp_scope=is_temp_scope,
                        allow_cfg_override_wildcard=False,
                    )
                    if applies:
                        if env_pol == "tty_turnkey":
                            pol = "tty_turnkey"
                        sign_fields = _extract_seal_signing_fields(data, uid_pol_file.parent, roots_to_check)
                        return {
                            "policy": pol,
                            "source": str(uid_pol_file),
                            "uid_enforced": True,
                            "protect_builtin_ring1": bool(data.get("protect_builtin_ring1", False)),
                            **sign_fields,
                        }
        except (KeyError, OSError, json.JSONDecodeError):
            pass

    # 2. Configurable / test-isolated policy check (`HOMUNCULUS_SUDO_CONFIG_DIR` or `Path.home()`)
    cfg_dir_override = os.environ.get("HOMUNCULUS_SUDO_CONFIG_DIR", "").strip()
    cfg_dir = Path(cfg_dir_override).expanduser().resolve() if cfg_dir_override else (Path.home() / ".config" / "homunculus")
    pol_path = cfg_dir / "sudo_policy.json"
    policy = "scoped_lease"
    source = "cleanroom_default"
    protect_r1 = False
    data2: dict[str, Any] = {}
    if pol_path.is_file():
        try:
            parsed2 = json.loads(pol_path.read_text(encoding="utf-8"))
            p2 = str(parsed2.get("sudo_policy", "")).strip().lower()
            if p2 in VALID_SUDO_POLICIES:
                applies2 = _matches_enforced_roots(
                    roots_to_check,
                    parsed2.get("enforced_roots"),
                    is_temp_scope=is_temp_scope,
                    allow_cfg_override_wildcard=bool(cfg_dir_override),
                )
                if applies2:
                    policy = p2
                    source = str(pol_path)
                    protect_r1 = bool(parsed2.get("protect_builtin_ring1", False))
                    data2 = parsed2
        except (OSError, json.JSONDecodeError):
            pass

    if env_pol == "tty_turnkey" and policy != "tty_turnkey":
        policy = "tty_turnkey"
        source = "env:HOMUNCULUS_SUDO_POLICY"

    sign_fields2 = _extract_seal_signing_fields(data2, cfg_dir, roots_to_check)
    return {
        "policy": policy,
        "source": source,
        "uid_enforced": False,
        "protect_builtin_ring1": protect_r1,
        **sign_fields2,
    }


def _stat_sig_linearizable(path_str: str, now_ns: int | None = None) -> tuple[Any, ...]:
    if not path_str:
        return ("absent",)
    try:
        st = os.stat(path_str)
    except OSError:
        return ("missing", path_str)
    cur_ns = now_ns if now_ns is not None else time.time_ns()
    if abs(cur_ns - st.st_mtime_ns) < 50_000_000 or abs(cur_ns - st.st_ctime_ns) < 50_000_000:
        return ("recent", path_str, cur_ns)
    return (
        path_str,
        st.st_dev,
        st.st_ino,
        st.st_size,
        st.st_mtime_ns,
        st.st_ctime_ns,
        st.st_mode & 0o777,
    )


def get_seal_signing_state_token(
    homunculus_root: str | Path | None = None,
    *,
    target_root: str | Path | None = None,
    policy_info: dict[str, Any] | None = None,
) -> tuple[Any, ...]:
    """Return a linearizable cache-key tuple capturing active SSH seal-signing policy & store stat state."""
    pol = policy_info if policy_info is not None else resolve_sudo_policy(homunculus_root, target_root=target_root)
    mode = str(pol.get("seal_signing", "off"))
    src = str(pol.get("source", ""))
    src_path = src if (src and not src.startswith(("cleanroom_default", "env:"))) else ""
    now_ns = time.time_ns()
    return (
        mode,
        str(pol.get("signature_storage", "local_config")),
        str(pol.get("signer_principal", DEFAULT_SIGNER_PRINCIPAL)),
        bool(pol.get("protect_builtin_ring1", False)),
        _stat_sig_linearizable(src_path, now_ns),
        _stat_sig_linearizable(str(pol.get("allowed_signers_path", "")), now_ns) if mode != "off" else ("off",),
        _stat_sig_linearizable(str(pol.get("seal_signatures_path", "")), now_ns) if mode != "off" else ("off",),
    )


def _validate_and_parse_ssh_pubkey_file(key_arg: str | Path) -> tuple[Path, str, str]:
    """Validate an OpenSSH `.pub` key path (strictly refusing private key files) and return `(pub_path, key_type, b64)`."""
    raw = str(key_arg or "").strip()
    if not raw:
        raise KernelPrivilegeError("SSH_PUBKEY_REQUIRED", "No SSH `.pub` signing key path specified.")
    cand = Path(raw).expanduser()
    if cand.suffix.lower() != ".pub":
        pub_cand = Path(f"{cand}.pub")
        if pub_cand.is_file():
            cand = pub_cand
        else:
            raise KernelPrivilegeError(
                "SSH_PUBKEY_REQUIRED",
                f"`{raw}` is not a `.pub` public key path (Homunculus never reads private key files).",
            )
    cand = cand.resolve()
    if not cand.is_file():
        raise KernelPrivilegeError("SSH_PUBKEY_NOT_FOUND", f"OpenSSH public key file not found: `{cand}`.")
    try:
        st = cand.stat()
        if st.st_size > 16384:
            raise KernelPrivilegeError("SSH_PUBKEY_INVALID", f"Public key `{cand}` exceeds 16 KB safety cap.")
        txt = cand.read_text(encoding="utf-8", errors="strict")
    except KernelPrivilegeError:
        raise
    except (OSError, UnicodeDecodeError) as exc:
        raise KernelPrivilegeError("SSH_PUBKEY_INVALID", f"Unable to read `.pub` key `{cand}`: {exc}") from exc

    if "PRIVATE KEY" in txt.upper():
        raise KernelPrivilegeError(
            "PRIVATE_KEY_READ_FORBIDDEN",
            f"Refusing `{cand}`: appears to contain private key material instead of an OpenSSH public key.",
        )
    for line in txt.splitlines():
        ln = line.strip()
        if not ln or ln.startswith("#"):
            continue
        m = _SSH_PUBKEY_LINE_RE.match(ln)
        if m:
            return cand, m.group(1), m.group(2)
    raise KernelPrivilegeError(
        "SSH_PUBKEY_INVALID",
        f"No valid OpenSSH public key record found in `{cand}` (expected e.g. `ssh-ed25519 AAAA...`).",
    )


def sign_payload_openssh(
    payload_bytes: bytes,
    *,
    namespace: str,
    signing_key_pub_path: str | Path,
) -> str:
    """Sign `payload_bytes` using `ssh-keygen -Y sign` via `SSH_AUTH_SOCK` (`*.pub`) or tty fallback (`0` private-key reads)."""
    pub_path, _ktype, _kb64 = _validate_and_parse_ssh_pubkey_file(signing_key_pub_path)
    ssh_keygen = shutil.which("ssh-keygen")
    if not ssh_keygen:
        raise KernelPrivilegeError(
            "SSH_KEYGEN_UNAVAILABLE",
            "`ssh-keygen` binary not found in PATH; install OpenSSH or keep `seal_signing=off`.",
        )

    proc = subprocess.run(
        [ssh_keygen, "-Y", "sign", "-q", "-f", str(pub_path), "-n", namespace],
        input=payload_bytes,
        capture_output=True,
        timeout=15,
        check=False,
    )
    last_err = proc.stderr.decode("utf-8", errors="replace").strip()
    if proc.returncode != 0:
        in_sbx = (
            os.environ.get("HOMUNCULUS_SANDBOX_ACTIVE", "").strip() == "1"
            or os.environ.get("HOMUNCULUS_FORCE_NONTTY", "").strip() == "1"
        )
        stem_path = pub_path.with_suffix("")
        if not in_sbx and os.path.isfile(stem_path):
            # Pass path directly to ssh-keygen (OpenSSH reads key or prompts /dev/tty; Python never opens stem_path)
            proc2 = subprocess.run(
                [ssh_keygen, "-Y", "sign", "-q", "-f", str(stem_path), "-n", namespace],
                input=payload_bytes,
                capture_output=True,
                timeout=30,
                check=False,
            )
            if proc2.returncode == 0:
                proc = proc2
            else:
                err2 = proc2.stderr.decode("utf-8", errors="replace").strip()
                if err2:
                    last_err = err2

    if proc.returncode != 0:
        raise KernelPrivilegeError(
            "SSH_SEAL_SIGN_FAILED",
            f"`ssh-keygen -Y sign` (`{namespace}`) failed for `{pub_path.name}`: {last_err or 'ensure key is loaded in ssh-agent (`ssh-add`)'}.",
        )
    sig_text = proc.stdout.decode("utf-8", errors="strict").strip()
    if not (
        sig_text.startswith("-----BEGIN SSH SIGNATURE-----")
        and sig_text.endswith("-----END SSH SIGNATURE-----")
    ):
        raise KernelPrivilegeError(
            "SSH_SEAL_SIGN_FAILED",
            f"`ssh-keygen -Y sign` returned malformed SSHSIG payload for `{namespace}`.",
        )
    return sig_text


def verify_payload_openssh(
    payload_bytes: bytes,
    *,
    signature_armored: str,
    namespace: str,
    allowed_signers_path: str | Path,
    principal: str = DEFAULT_SIGNER_PRINCIPAL,
) -> tuple[bool, str]:
    """Verify an armored `SSHSIG` blob via `ssh-keygen -Y verify` against `allowed_signers`."""
    sig_clean = (signature_armored or "").strip()
    if not (
        sig_clean.startswith("-----BEGIN SSH SIGNATURE-----")
        and sig_clean.endswith("-----END SSH SIGNATURE-----")
    ):
        return False, "missing or malformed SSHSIG signature header"

    as_path = Path(allowed_signers_path).expanduser().resolve()
    if not as_path.is_file() or as_path.stat().st_size == 0:
        return False, f"missing or empty allowed_signers file `{as_path}`"

    ssh_keygen = shutil.which("ssh-keygen")
    if not ssh_keygen:
        return False, "`ssh-keygen` binary not found in PATH"

    with tempfile.TemporaryDirectory(prefix="hom_sshsig_") as tmp_dir:
        if os.name == "posix":
            try:
                os.chmod(tmp_dir, 0o700)
            except OSError:
                pass
        sig_file = Path(tmp_dir) / "seal.sig"
        sig_file.write_text(sig_clean + "\n", encoding="utf-8")
        if os.name == "posix":
            try:
                sig_file.chmod(0o600)
            except OSError:
                pass
        proc = subprocess.run(
            [
                ssh_keygen,
                "-Y",
                "verify",
                "-f",
                str(as_path),
                "-I",
                principal,
                "-n",
                namespace,
                "-s",
                str(sig_file),
            ],
            input=payload_bytes,
            capture_output=True,
            timeout=10,
            check=False,
        )
    if proc.returncode == 0:
        return True, "verified"
    err_txt = proc.stderr.decode("utf-8", errors="replace").strip() or f"ssh-keygen exit {proc.returncode}"
    return False, err_txt


def record_detached_seal_signature(
    seal_file_path: Path,
    *,
    namespace: str,
    principal: str,
    payload_bytes: bytes,
    ssh_signature: str,
    signatures_store_path: Path,
) -> None:
    """Persist an out-of-tree `SSHSIG` seal signature in `0444` `~/.config/homunculus/seal_signatures.json`."""
    store = Path(signatures_store_path).expanduser().resolve()
    store.parent.mkdir(parents=True, exist_ok=True)
    seal_key = str(Path(seal_file_path).resolve())
    payload_sha = hashlib.sha256(payload_bytes).hexdigest()
    with acquire_file_lock(store, shared=False):
        obj: dict[str, Any] = {"schema_version": "1.0", "signatures": {}}
        if store.is_file():
            try:
                loaded = json.loads(store.read_text(encoding="utf-8"))
                if isinstance(loaded, dict) and isinstance(loaded.get("signatures"), dict):
                    obj = loaded
            except (OSError, json.JSONDecodeError):
                pass
        sigs = dict(obj.get("signatures") or {})
        sigs[seal_key] = {
            "namespace": namespace,
            "principal": principal,
            "payload_sha256": payload_sha,
            "signed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "ssh_signature": ssh_signature,
        }
        obj["signatures"] = sigs
        if store.exists() and os.name == "posix":
            try:
                store.chmod(0o600)
            except OSError:
                pass
        _atomic_write_json_mode(store, obj, mode=0o444)


def load_detached_seal_signature(seal_file_path: Path, *, signatures_store_path: Path) -> str:
    store = Path(signatures_store_path).expanduser().resolve()
    if not store.is_file():
        return ""
    seal_key = str(Path(seal_file_path).resolve())
    try:
        loaded = json.loads(store.read_text(encoding="utf-8"))
        sigs = loaded.get("signatures", {})
        if isinstance(sigs, dict):
            entry = sigs.get(seal_key)
            if isinstance(entry, dict):
                return str(entry.get("ssh_signature", "")).strip()
    except (OSError, json.JSONDecodeError):
        return ""
    return ""


def sign_seal_document(
    seal_file_path: Path,
    payload_bytes: bytes,
    *,
    namespace: str,
    policy_info: dict[str, Any],
) -> dict[str, Any]:
    """Sign a sealed manifest (`kernel_seal.json` or `governance_seal.json`) according to `policy_info`."""
    mode = str(policy_info.get("seal_signing", "off")).strip().lower()
    if mode == "off":
        return {"signed": False, "mode": "off", "storage": "none", "inline_signature": ""}

    key_pub = str(policy_info.get("signing_key_path", "")).strip()
    storage = str(policy_info.get("signature_storage", "local_config")).strip().lower()
    principal = str(policy_info.get("signer_principal", DEFAULT_SIGNER_PRINCIPAL)).strip() or DEFAULT_SIGNER_PRINCIPAL

    try:
        sig_armored = sign_payload_openssh(payload_bytes, namespace=namespace, signing_key_pub_path=key_pub)
    except KernelPrivilegeError as exc:
        if mode == "optional":
            return {
                "signed": False,
                "mode": "optional_skipped",
                "storage": storage,
                "inline_signature": "",
                "warning": exc.detail,
            }
        raise

    if storage == "inline":
        return {"signed": True, "mode": mode, "storage": "inline", "inline_signature": sig_armored}

    record_detached_seal_signature(
        seal_file_path,
        namespace=namespace,
        principal=principal,
        payload_bytes=payload_bytes,
        ssh_signature=sig_armored,
        signatures_store_path=Path(policy_info["seal_signatures_path"]),
    )
    return {"signed": True, "mode": mode, "storage": "local_config", "inline_signature": ""}


def verify_seal_document_signature(
    seal_file_path: Path,
    payload_bytes: bytes,
    *,
    inline_signature: str,
    namespace: str,
    policy_info: dict[str, Any],
) -> tuple[bool, str]:
    """Verify inline or out-of-tree `SSHSIG` seal signature according to `policy_info`."""
    mode = str(policy_info.get("seal_signing", "off")).strip().lower()
    if mode == "off":
        return True, "off"

    sig_to_check = (inline_signature or "").strip()
    if not sig_to_check:
        sig_to_check = load_detached_seal_signature(
            seal_file_path,
            signatures_store_path=Path(policy_info.get("seal_signatures_path", "")),
        )
    if not sig_to_check:
        if mode == "optional":
            return True, "optional_unsigned"
        return False, f"missing SSH seal signature (`{namespace}`) required by workstation sudo_policy.json"

    as_path = Path(policy_info.get("allowed_signers_path", ""))
    if not as_path.is_file():
        if mode == "optional":
            return True, "optional_no_allowed_signers"
        return False, f"missing allowed_signers trust file `{as_path}`"

    principal = str(policy_info.get("signer_principal", DEFAULT_SIGNER_PRINCIPAL)).strip() or DEFAULT_SIGNER_PRINCIPAL
    return verify_payload_openssh(
        payload_bytes,
        signature_armored=sig_to_check,
        namespace=namespace,
        allowed_signers_path=as_path,
        principal=principal,
    )


def _derive_turnkey_digest(raw_code: str, salt_hex: str, kdf_alg: str = "auto") -> tuple[str, str]:
    """Derive a 32-byte turnkey digest via stdlib `scrypt` with `pbkdf2_hmac` OpenSSL-build fallback (R0-TM-04)."""
    norm = re.sub(r"[\s-]+", "", (raw_code or "").strip().upper())
    if not norm:
        raise KernelPrivilegeError("REMOTE_TURNKEY_INVALID_OR_SPENT", "Empty remote turnkey code.")
    salt_b = bytes.fromhex(salt_hex)
    code_b = norm.encode("utf-8")
    force_pbkdf2 = os.environ.get("HOMUNCULUS_FORCE_PBKDF2_TURNKEY", "").strip() == "1"
    use_scrypt = (
        hasattr(hashlib, "scrypt")
        and not force_pbkdf2
        and kdf_alg in ("auto", "scrypt_n16384_r8_p1")
    )
    if use_scrypt:
        dk = hashlib.scrypt(code_b, salt=salt_b, n=16384, r=8, p=1, dklen=32)
        return dk.hex(), "scrypt_n16384_r8_p1"
    dk_fb = hashlib.pbkdf2_hmac("sha256", code_b, salt_b, 600_000, dklen=32)
    return dk_fb.hex(), "pbkdf2_sha256_600000"


def _resolve_turnkey_store_path(policy_info: dict[str, Any], config_dir: str | Path | None = None) -> Path:
    return _resolve_policy_config_dir(policy_info, config_dir=config_dir) / SUDO_TURNKEYS_FILENAME


def enroll_remote_turnkeys(
    *,
    count: int = 8,
    ttl_minutes: int = 45,
    homunculus_root: str | Path | None = None,
    config_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Enroll single-use CSPRNG remote turnkey codes (`0600` hash-only store; requires physical TTY under `tty_turnkey`)."""
    if count < 1 or count > 32:
        raise KernelPrivilegeError("INVALID_TURNKEY_COUNT", "`--enroll-remote-turnkeys` count must be between 1 and 32.")
    if ttl_minutes < 1 or ttl_minutes > 720:
        raise KernelPrivilegeError("INVALID_TURNKEY_TTL", "`--turnkey-ttl-minutes` must be between 1 and 720.")
    fw_root = resolve_homunculus_root(homunculus_root) if homunculus_root else Path(__file__).resolve().parent.parent
    pol_info = resolve_sudo_policy(fw_root)
    if pol_info.get("policy") == "tty_turnkey":
        _require_interactive_tty_if_needed(fw_root, pol_info, "--enroll-remote-turnkeys")

    store_path = _resolve_turnkey_store_path(pol_info, config_dir=config_dir)
    store_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        store_path.parent.chmod(0o700)
    except OSError:
        pass

    plaintext_codes: list[str] = []
    entries: list[dict[str, Any]] = []
    for idx in range(1, count + 1):
        raw_hex = secrets.token_hex(6).upper()
        formatted = f"HMK-{raw_hex[0:4]}-{raw_hex[4:8]}-{raw_hex[8:12]}"
        salt_hex = secrets.token_hex(16)
        digest_hex, kdf_used = _derive_turnkey_digest(formatted, salt_hex, kdf_alg="auto")
        plaintext_codes.append(formatted)
        entries.append(
            {
                "id": f"TK-{idx:02d}",
                "kdf": kdf_used,
                "salt_hex": salt_hex,
                "digest_hex": digest_hex,
                "used": False,
                "used_at": None,
                "consumed_by": None,
            }
        )

    payload = {
        "schema_version": "1.0",
        "enrolled_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ttl_minutes": int(ttl_minutes),
        "entries": entries,
    }
    with acquire_file_lock(store_path, shared=False):
        _atomic_write_json_mode(store_path, payload, mode=0o600)

    return {
        "status": "TURNKEYS_ENROLLED",
        "store_file": str(store_path),
        "enrolled_count": count,
        "ttl_minutes": int(ttl_minutes),
        "kdf": entries[0]["kdf"],
        "plaintext_codes": plaintext_codes,
    }


def _match_unused_turnkey_entry(entries: Any, raw_code: str) -> dict[str, Any] | None:
    if not isinstance(entries, list):
        return None
    for entry in entries:
        if not isinstance(entry, dict) or bool(entry.get("used", True)):
            continue
        salt_hex = str(entry.get("salt_hex", ""))
        exp_dig = str(entry.get("digest_hex", ""))
        kdf_name = str(entry.get("kdf", "auto"))
        if not salt_hex or not exp_dig:
            continue
        cand_dig, _ = _derive_turnkey_digest(raw_code, salt_hex, kdf_alg=kdf_name)
        if secrets.compare_digest(cand_dig, exp_dig):
            return entry
    return None


def _verify_remote_turnkey_without_burn(
    raw_code: str,
    fw_root: Path,
    action_label: str,
    policy_info: dict[str, Any],
    config_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Validate a single-use remote turnkey non-destructively before privileged signing/apply."""
    if (
        os.environ.get("HOMUNCULUS_SANDBOX_ACTIVE", "").strip() == "1"
        or os.environ.get("HOMUNCULUS_FORCE_NONTTY", "").strip() == "1"
    ):
        raise KernelPrivilegeError(
            "SANDBOX_TURNKEY_BLOCKED",
            f"`{action_label}` remote turnkey redemption is strictly forbidden inside active sandboxes or forced-nonTTY cages.",
        )
    store_path = _resolve_turnkey_store_path(policy_info, config_dir=config_dir)
    if not store_path.is_file():
        raise KernelPrivilegeError(
            "REMOTE_TURNKEY_NOT_ENROLLED",
            f"No remote turnkey store found at `{store_path}`. Enroll codes from a physical terminal first (`--enroll-remote-turnkeys`).",
        )
    with acquire_file_lock(store_path, shared=True):
        try:
            store_obj = json.loads(store_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise KernelPrivilegeError("REMOTE_TURNKEY_STORE_CORRUPT", f"Could not parse `{store_path}`: {exc}") from exc
        entries = store_obj.get("entries", [])
        ttl_min = int(store_obj.get("ttl_minutes", 45) or 45)
        matched_entry = _match_unused_turnkey_entry(entries, raw_code)
        if matched_entry is None:
            raise KernelPrivilegeError(
                "REMOTE_TURNKEY_INVALID_OR_SPENT",
                f"`{action_label}` rejected: invalid or already-burned `--remote-turnkey` code on `{fw_root.resolve()}`.",
            )
    return {
        "turnkey_id": str(matched_entry.get("id", "")),
        "ttl_minutes": ttl_min,
        "kdf": str(matched_entry.get("kdf", "")),
        "deferred_burn": True,
    }


def _consume_remote_turnkey(
    raw_code: str,
    fw_root: Path,
    action_label: str,
    policy_info: dict[str, Any],
    config_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Validate and atomically burn a single-use remote turnkey code (`0` replay permitted)."""
    if (
        os.environ.get("HOMUNCULUS_SANDBOX_ACTIVE", "").strip() == "1"
        or os.environ.get("HOMUNCULUS_FORCE_NONTTY", "").strip() == "1"
    ):
        raise KernelPrivilegeError(
            "SANDBOX_TURNKEY_BLOCKED",
            f"`{action_label}` remote turnkey redemption is strictly forbidden inside active sandboxes or forced-nonTTY cages.",
        )
    store_path = _resolve_turnkey_store_path(policy_info, config_dir=config_dir)
    if not store_path.is_file():
        raise KernelPrivilegeError(
            "REMOTE_TURNKEY_NOT_ENROLLED",
            f"No remote turnkey store found at `{store_path}`. Enroll codes from a physical terminal first (`--enroll-remote-turnkeys`).",
        )

    with acquire_file_lock(store_path, shared=False):
        try:
            store_obj = json.loads(store_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise KernelPrivilegeError("REMOTE_TURNKEY_STORE_CORRUPT", f"Could not parse `{store_path}`: {exc}") from exc

        entries = store_obj.get("entries", [])
        ttl_min = int(store_obj.get("ttl_minutes", 45) or 45)
        matched_entry = _match_unused_turnkey_entry(entries, raw_code)

        if matched_entry is None:
            raise KernelPrivilegeError(
                "REMOTE_TURNKEY_INVALID_OR_SPENT",
                f"`{action_label}` rejected: invalid or already-burned `--remote-turnkey` code on `{fw_root.resolve()}`.",
            )

        matched_entry["used"] = True
        matched_entry["used_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        matched_entry["consumed_by"] = action_label
        remaining_unused = sum(1 for entry in entries if isinstance(entry, dict) and not bool(entry.get("used", True)))

        _atomic_write_json_mode(store_path, store_obj, mode=0o600)

    if remaining_unused <= 2:
        print(
            f"[SUDO_TURNKEY_LOW_RESERVE] Only {remaining_unused} unused remote turnkey code(s) remain in `{store_path}`. "
            "Run `h-sudo enroll --count 8` from a physical terminal before reserve exhaustion.",
            file=sys.stderr,
        )

    return {
        "turnkey_id": str(matched_entry.get("id", "")),
        "ttl_minutes": ttl_min,
        "kdf": str(matched_entry.get("kdf", "")),
        "remaining_unused": remaining_unused,
    }


_TURNKEY_ALLOWED_ACTIONS: frozenset[str] = frozenset(
    {
        "--sudo-unlock",
        "--sudo-seal",
        "--unlock-scope",
        "--unlock-memory-rules",
        "--seal-governance",
        "--set-tier",
    }
)
_TTY_CHALLENGE_ACTIONS: frozenset[str] = frozenset(
    {
        "--sudo-unlock",
        "--sudo-seal",
        "--set-sudo-policy",
        "--enroll-seal-signer",
        "--unlock-memory-rules",
        "--seal-governance",
        "--set-tier",
    }
)


def _require_interactive_tty_if_needed(
    fw_root: Path,
    policy_info: dict[str, Any],
    action_label: str,
    *,
    remote_turnkey: str = "",
    target_root: str | Path | None = None,
    defer_turnkey_burn: bool = False,
) -> dict[str, Any] | None:
    if policy_info.get("policy") != "tty_turnkey":
        return None
    action_base = action_label.split(":", 1)[0].strip()
    if remote_turnkey.strip() and action_base in _TURNKEY_ALLOWED_ACTIONS:
        if defer_turnkey_burn:
            return _verify_remote_turnkey_without_burn(remote_turnkey, fw_root, action_label, policy_info)
        return _consume_remote_turnkey(remote_turnkey, fw_root, action_label, policy_info)
    if (
        os.environ.get("HOMUNCULUS_FORCE_NONTTY", "").strip() == "1"
        or os.environ.get("HOMUNCULUS_SANDBOX_ACTIVE", "").strip() == "1"
    ):
        raise KernelPrivilegeError(
            "HUMAN_TERMINAL_REQUIRED",
            f"`{action_label}` blocked under `tty_turnkey` policy (`{policy_info.get('source')}`): "
            "AI pipes / non-interactive subshells cannot mutate Ring-0 privilege state. "
            "Run `h-sudo` directly from an interactive human terminal.",
        )

    temp_root = Path(tempfile.gettempdir()).resolve()
    fw_res = fw_root.resolve()
    tgt_res = Path(target_root).expanduser().resolve() if target_root is not None else fw_res
    active_tmp_roots = (tgt_res,) if target_root is not None else (fw_res,)
    is_unprotected_tmp = (
        not policy_info.get("uid_enforced")
        and all((r == temp_root) or (temp_root in r.parents) for r in active_tmp_roots)
    )
    if is_unprotected_tmp and os.environ.get("HOMUNCULUS_SIMULATE_TTY_FOR_TMP_TEST", "").strip() == "1":
        return None

    tty_dev_path = "/dev/tty"
    test_tty_override = os.environ.get("HOMUNCULUS_TEST_TTY_DEVICE", "").strip()
    if is_unprotected_tmp and test_tty_override:
        tty_dev_path = test_tty_override

    stdin_ok = bool(sys.stdin is not None and sys.stdin.isatty())
    stdout_ok = bool(sys.stdout is not None and sys.stdout.isatty())
    fd_ok = True
    tty_dev_ok = True
    if os.name == "posix":
        if is_unprotected_tmp and test_tty_override:
            stdin_ok = True
            stdout_ok = True
            fd_ok = True
        else:
            try:
                fd_ok = bool(os.isatty(0) and os.isatty(1))
            except OSError:
                fd_ok = False
        try:
            probe_fd = os.open(tty_dev_path, os.O_RDONLY | getattr(os, "O_NOCTTY", 0))
            os.close(probe_fd)
            tty_dev_ok = True
        except OSError:
            tty_dev_ok = False

    if not (stdin_ok and stdout_ok and fd_ok and tty_dev_ok):
        raise KernelPrivilegeError(
            "HUMAN_TERMINAL_REQUIRED",
            f"`{action_label}` blocked under `tty_turnkey` policy (`{policy_info.get('source')}`): "
            "interactive controlling TTY required (`stdin/stdout/dev/tty`). "
            "Open a separate human terminal and run `h-sudo`.",
        )

    # Defeat PTY-allocated AI agent shells: require live random 4-hex human challenge via raw /dev/tty fd
    if os.name == "posix" and action_base in _TTY_CHALLENGE_ACTIONS:
        raw_to = os.environ.get("HOMUNCULUS_TTY_CHALLENGE_TIMEOUT", "25.0").strip()
        try:
            timeout_sec = max(0.05, min(60.0, float(raw_to)))
        except ValueError:
            timeout_sec = 25.0
        nonce = secrets.token_hex(2).upper()
        scope_disp = f"{fw_res} -> {tgt_res}" if target_root is not None else str(fw_res)
        prompt_bytes = (
            f"[TTY_TURNKEY] `{action_label}` requested on `{scope_disp}`.\n"
            f"[TTY_TURNKEY] Enter 4-char challenge '{nonce}' + Enter to authorize: "
        ).encode("utf-8")
        tty_fd = -1
        try:
            tty_fd = os.open(tty_dev_path, os.O_RDWR | getattr(os, "O_NOCTTY", 0))
            os.write(tty_fd, prompt_bytes)
            ready, _, _ = select.select([tty_fd], [], [], timeout_sec)
            if not ready:
                os.write(tty_fd, b"\n")
                raise KernelPrivilegeError(
                    "HUMAN_TERMINAL_REQUIRED",
                    f"`{action_label}` timed out waiting for human `/dev/tty` challenge (`{nonce}`). "
                    "Unattended AI PTY shells cannot mutate Ring-0; run `h-sudo` interactively in a human terminal.",
                )
            buf = bytearray()
            while len(buf) < 64:
                r2, _, _ = select.select([tty_fd], [], [], timeout_sec)
                if not r2:
                    break
                chunk = os.read(tty_fd, 1)
                if not chunk or chunk in (b"\n", b"\r"):
                    break
                buf.extend(chunk)
            typed = buf.decode("utf-8", errors="replace").strip().upper()
        except OSError as exc:
            raise KernelPrivilegeError(
                "HUMAN_TERMINAL_REQUIRED",
                f"`{action_label}` could not read interactive `/dev/tty` challenge (`{exc}`).",
            ) from exc
        finally:
            if tty_fd >= 0:
                try:
                    os.close(tty_fd)
                except OSError:
                    pass
        if typed != nonce:
            raise KernelPrivilegeError(
                "HUMAN_TERMINAL_REQUIRED",
                f"`{action_label}` rejected: `/dev/tty` challenge mismatch (expected `{nonce}`).",
            )


def _scandir_ring0_entries(fw_root_str: str) -> list[tuple[str, str, os.stat_result]]:
    """Fast C-level `os.scandir` Ring-0 enumerator returning `(rel_posix, full_path, stat_result)`."""
    results: list[tuple[str, str, os.stat_result]] = []
    roots: list[tuple[str, str]] = []
    for sub in RING0_TOP_DIRS:
        roots.append((sub, os.path.join(fw_root_str, *sub.split("/"))))
    for sk in RING0_SKILLS:
        roots.append((f"skills/{sk}", os.path.join(fw_root_str, "skills", sk)))

    stack = roots
    while stack:
        rel_prefix, abs_dir = stack.pop()
        try:
            with os.scandir(abs_dir) as it:
                for dent in it:
                    nm = dent.name
                    if nm in ("__pycache__", ".cache", ".DS_Store", "Thumbs.db"):
                        continue
                    if dent.is_symlink():
                        continue
                    rel_child = f"{rel_prefix}/{nm}"
                    if dent.is_dir(follow_symlinks=False):
                        stack.append((rel_child, dent.path))
                    elif dent.is_file(follow_symlinks=False):
                        if nm.endswith((".pyc", ".pyo", ".swp")) or rel_child == KERNEL_SEAL_REL:
                            continue
                        results.append((rel_child, dent.path, dent.stat(follow_symlinks=False)))
        except OSError:
            continue
    return results


def verify_kernel_seal(homunculus_root: str | Path | None = None) -> dict[str, Any]:
    """
    Sub-millisecond Ring-0 cryptographic & OS permission seal verifier (`scripts/kernel_seal.json`).

    - Returns `status == 'UNSEALED_DEV_OR_STANDALONE'` when `scripts/kernel_seal.json` is absent
      (e.g. standalone `--prefer-copy`/`.zip` skill copies or unsealed fresh clones).
    - Honors `.cache/sudo_lease.json` strictly for explicitly leased Ring-0 relative paths.
    - Never inspects `Ring 1` consumer skills or `Ring 2` add-ons, so adding/editing skills or
      add-ons in User Space NEVER cripples or false-locks core execution.
    """
    if homunculus_root is not None:
        fw_root = Path(homunculus_root).expanduser().resolve()
    else:
        # Anchor directly to physical `homunculus_paths.py` location so `HOMUNCULUS_ROOT=/tmp/empty`
        # env spoofing can NEVER redirect a sealed framework's self-integrity check!
        fw_root = Path(os.path.realpath(__file__)).resolve().parent.parent

    fw_str = os.fspath(fw_root)
    seal_full = os.path.join(fw_str, "scripts", "kernel_seal.json")
    try:
        seal_st = os.stat(seal_full)
    except OSError:
        return {
            "status": "UNSEALED_DEV_OR_STANDALONE",
            "sealed": False,
            "homunculus_root": fw_str,
            "leased_files": [],
            "violations": [],
        }

    violations: list[str] = []
    pol_info = resolve_sudo_policy(fw_root)
    sign_tok = get_seal_signing_state_token(fw_root, policy_info=pol_info)
    lease_data = _read_sudo_lease(fw_root)
    leased_set: set[str] = set()
    if lease_data and isinstance(lease_data.get("leased_files"), list):
        leased_set = {str(x).strip().replace("\\", "/") for x in lease_data["leased_files"] if str(x).strip()}

    if os.name == "posix" and (seal_st.st_mode & 0o222) != 0 and KERNEL_SEAL_REL not in leased_set:
        violations.append(f"{KERNEL_SEAL_REL}: seal manifest is writable ({oct(seal_st.st_mode & 0o777)}) outside sudo lease")

    now_ns = time.time_ns()
    seal_sig = (seal_st.st_dev, seal_st.st_ino, seal_st.st_size, seal_st.st_mtime_ns, seal_st.st_ctime_ns)
    seal_recent = abs(now_ns - seal_st.st_mtime_ns) < 50_000_000 or abs(now_ns - seal_st.st_ctime_ns) < 50_000_000
    cached_seal = None if seal_recent else _KERNEL_SEAL_JSON_MEMO.get(seal_full)

    ring1_builtin_entries: dict[str, Any] = {}
    expected_seal_digest = ""
    if cached_seal is not None and cached_seal[0] == seal_sig and cached_seal[1] == sign_tok:
        entries = cached_seal[2]
        ring1_builtin_entries = cached_seal[3]
        expected_seal_digest = cached_seal[4]
        violations.extend(cached_seal[5])
    else:
        try:
            with open(seal_full, "r", encoding="utf-8") as sfh:
                seal_obj = json.load(sfh)
        except (OSError, json.JSONDecodeError) as exc:
            return {
                "status": "FAIL",
                "code": "KERNEL_TAMPER_BLOCKED",
                "sealed": True,
                "homunculus_root": fw_str,
                "seal_signing": pol_info.get("seal_signing", "off"),
                "leased_files": sorted(leased_set),
                "violations": [f"{KERNEL_SEAL_REL}: unreadable or corrupt JSON ({exc})"],
            }
        entries = seal_obj.get("entries")
        ring1_builtin_entries = dict(seal_obj.get("ring1_builtin_entries") or {})
        expected_seal_digest = str(seal_obj.get("seal_digest", "")).strip()
        if not isinstance(entries, dict) or not entries or not expected_seal_digest:
            return {
                "status": "FAIL",
                "code": "KERNEL_TAMPER_BLOCKED",
                "sealed": True,
                "homunculus_root": fw_str,
                "seal_signing": pol_info.get("seal_signing", "off"),
                "leased_files": sorted(leased_set),
                "violations": [f"{KERNEL_SEAL_REL}: missing `entries` or `seal_digest`"],
            }
        computed_seal_digest = _compute_kernel_seal_digest(entries)
        if computed_seal_digest != expected_seal_digest:
            violations.append(
                f"{KERNEL_SEAL_REL}: seal_digest mismatch (expected {expected_seal_digest[:12]}, got {computed_seal_digest[:12]})"
            )
        else:
            ok_sig, sig_detail = verify_seal_document_signature(
                Path(seal_full),
                canonical_kernel_seal_signing_bytes(seal_obj),
                inline_signature=str(seal_obj.get("ssh_signature", "")),
                namespace=KERNEL_SEAL_SIGN_NAMESPACE,
                policy_info=pol_info,
            )
            sig_violations: list[str] = []
            if not ok_sig:
                sig_violations.append(f"{KERNEL_SEAL_REL}: invalid or missing SSH seal signature ({sig_detail})")
                violations.extend(sig_violations)
            _KERNEL_SEAL_JSON_MEMO[seal_full] = (
                seal_sig,
                sign_tok,
                entries,
                ring1_builtin_entries,
                expected_seal_digest,
                sig_violations,
            )

    # Under seal_signing=required, active Ring-0 sudo leases must carry a valid homunculus.lease.v1 signature
    if leased_set and lease_data and pol_info.get("seal_signing") == "required":
        lease_ok = (str(lease_data.get("seal_digest", "")).strip() == expected_seal_digest)
        lease_err = "seal_digest mismatch on active lease"
        if lease_ok:
            lease_payload_bytes = canonical_lease_signing_bytes(
                fw_root,
                "RING0",
                expected_seal_digest,
                str(lease_data.get("granted_at", "")),
                str(lease_data.get("expires_at", "")),
                sorted(leased_set),
            )
            lease_ok, lease_err = verify_payload_openssh(
                lease_payload_bytes,
                signature_armored=str(lease_data.get("ssh_signature", "")),
                namespace=SUDO_LEASE_SIGN_NAMESPACE,
                allowed_signers_path=pol_info.get("allowed_signers_path", ""),
                principal=pol_info.get("signer_principal", DEFAULT_SIGNER_PRINCIPAL),
            )
        if not lease_ok:
            violations.append(f"{SUDO_LEASE_REL}: missing or invalid SSH lease signature ({lease_err})")
            leased_set = set()

    # Single-pass C-level scandir across Ring-0 checking mode, size, SHA-256, missing files & unsealed injections
    seen_rels: set[str] = set()
    is_posix = os.name == "posix"
    for rel_p, full_p, st in _scandir_ring0_entries(fw_str):
        seen_rels.add(rel_p)
        if rel_p in leased_set:
            continue
        meta = entries.get(rel_p)
        if meta is None:
            violations.append(f"{rel_p}: unsealed file injected into Ring-0 directory")
            continue
        if is_posix and (st.st_mode & 0o222) != 0:
            violations.append(
                f"{rel_p}: unauthorized chmod write bit detected ({oct(st.st_mode & 0o777)}); Ring-0 requires --sudo-unlock"
            )
            continue
        exp_size = int(meta.get("size", -1))
        if st.st_size != exp_size:
            violations.append(f"{rel_p}: byte-size drift ({st.st_size} != sealed {exp_size})")
            continue
        sig = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        recent = abs(now_ns - st.st_mtime_ns) < 50_000_000 or abs(now_ns - st.st_ctime_ns) < 50_000_000
        cached_h = None if recent else _KERNEL_FILE_HASH_MEMO.get(full_p)
        if cached_h is not None and cached_h[0] == sig:
            actual_sha = cached_h[1]
        else:
            h = hashlib.sha256()
            with open(full_p, "rb") as bfh:
                while True:
                    chunk = bfh.read(131072)
                    if not chunk:
                        break
                    h.update(chunk)
            actual_sha = h.hexdigest()
            _KERNEL_FILE_HASH_MEMO[full_p] = (sig, actual_sha)
        exp_sha = str(meta.get("sha256", ""))
        if actual_sha != exp_sha:
            violations.append(f"{rel_p}: SHA-256 content tamper ({actual_sha[:12]} != sealed {exp_sha[:12]})")

    for rel_p in entries:
        if rel_p not in seen_rels and rel_p not in leased_set:
            violations.append(f"{rel_p}: sealed Ring-0 file missing from disk")

    if ring1_builtin_entries and pol_info.get('protect_builtin_ring1'):
        r1_lease_data = _read_ring1_lease(fw_root)
        leased_r1_scopes = (
            {str(s).strip().replace("\\", "/") for s in r1_lease_data.get("leased_scopes", []) if str(s).strip()}
            if r1_lease_data
            else set()
        )
        if leased_r1_scopes and r1_lease_data and pol_info.get("seal_signing") == "required":
            r1_ok = (str(r1_lease_data.get("seal_digest", "")).strip() == expected_seal_digest)
            r1_err = "seal_digest mismatch on Ring-1 lease"
            if r1_ok:
                r1_ok, r1_err = verify_payload_openssh(
                    canonical_lease_signing_bytes(
                        fw_root,
                        "RING1",
                        expected_seal_digest,
                        str(r1_lease_data.get("granted_at", "")),
                        str(r1_lease_data.get("expires_at", "")),
                        sorted(leased_r1_scopes),
                    ),
                    signature_armored=str(r1_lease_data.get("ssh_signature", "")),
                    namespace=SUDO_LEASE_SIGN_NAMESPACE,
                    allowed_signers_path=pol_info.get("allowed_signers_path", ""),
                    principal=pol_info.get("signer_principal", DEFAULT_SIGNER_PRINCIPAL),
                )
            if not r1_ok:
                violations.append(f"{RING1_LEASE_REL}: missing or invalid SSH lease signature ({r1_err})")
                leased_r1_scopes = set()
        for r1_rel, r1_meta in ring1_builtin_entries.items():
            if any(r1_rel == sc or r1_rel.startswith(sc + '/') for sc in leased_r1_scopes):
                continue
            r1_full = os.path.join(fw_str, *r1_rel.split('/'))
            try:
                r1_st = os.stat(r1_full)
            except OSError:
                violations.append(f'{r1_rel}: protected built-in Ring-1 file missing from disk')
                continue
            if is_posix and (r1_st.st_mode & 0o222) != 0:
                violations.append(f'{r1_rel}: unauthorized chmod write bit on protected built-in Ring-1 file')
                continue
            if r1_st.st_size != int(r1_meta.get('size', -1)):
                violations.append(f'{r1_rel}: byte-size drift on protected built-in Ring-1 file')
                continue
            r1_sha = _hash_ring0_file_linearizable(Path(r1_full), r1_st)
            if r1_sha != str(r1_meta.get('sha256', '')):
                violations.append(f'{r1_rel}: SHA-256 content tamper on protected built-in Ring-1 file')

    if violations:
        return {
            "status": "FAIL",
            "code": "KERNEL_TAMPER_BLOCKED",
            "sealed": True,
            "homunculus_root": fw_str,
            "seal_signing": pol_info.get("seal_signing", "off"),
            "leased_files": sorted(leased_set),
            "violations": violations,
        }
    return {
        "status": "PASS",
        "sealed": True,
        "homunculus_root": fw_str,
        "seal_signing": pol_info.get("seal_signing", "off"),
        "entry_count": len(entries),
        "leased_files": sorted(leased_set),
        "violations": [],
    }


def enforce_kernel_seal(
    homunculus_root: str | Path | None = None,
    *,
    raise_on_error: bool = False,
) -> dict[str, Any]:
    """Fail-closed Ring-0 seal guard invoked by core oracles and CLI entrypoints."""
    res = verify_kernel_seal(homunculus_root)
    if res.get("status") == "FAIL":
        joined = "; ".join(res.get("violations", [])[:5])
        msg = (
            f"Ring-0 kernel integrity check failed in `{res.get('homunculus_root')}`: {joined}. "
            "Restore tampered files or escalate cleanly via `sudo:` + `--sudo-unlock`."
        )
        if raise_on_error:
            raise KernelPrivilegeError("KERNEL_TAMPER_BLOCKED", msg)
        print(f"[KERNEL_TAMPER_BLOCKED] {msg}", file=sys.stderr)
        raise SystemExit(2)
    return res


def _detect_ring12_splash_hazards(fw_root: Path) -> list[str]:
    """Check whether any Ring-1 file is unlocked or any Ring-1/2 file is dirty in git."""
    hazards: list[str] = []
    if os.name == "posix" and (fw_root / KERNEL_SEAL_REL).is_file():
        unlocked_r1: list[str] = []
        for p in iter_ring_files(fw_root, "RING1"):
            try:
                if (p.stat().st_mode & 0o222) != 0:
                    unlocked_r1.append(p.relative_to(fw_root).as_posix())
            except OSError:
                pass
        if unlocked_r1:
            sample = ", ".join(unlocked_r1[:3])
            hazards.append(f"Unlocked Ring-1 consumer skill files ({len(unlocked_r1)}: {sample})")

    if (fw_root / ".git").exists() and shutil.which("git"):
        proc = subprocess.run(
            ["git", "-C", str(fw_root), "-c", "core.quotePath=false", "status", "--porcelain", "--", "skills", "addons", "templates/community_sdk", "templates/diagrams"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0:
            dirty_r12: list[str] = []
            for raw_ln in proc.stdout.splitlines():
                if len(raw_ln) < 4:
                    continue
                path_part = raw_ln[3:].strip()
                if " -> " in path_part:
                    path_part = path_part.split(" -> ", 1)[1].strip()
                ring_cls = classify_ring_path(fw_root, path_part)
                if ring_cls in ("RING1", "RING2"):
                    dirty_r12.append(f"{ring_cls}:{path_part}")
            if dirty_r12:
                sample_d = ", ".join(dirty_r12[:4])
                hazards.append(f"Dirty User-Space Ring-1/2 git worktree ({len(dirty_r12)}: {sample_d})")
    return hazards


def sudo_unlock_files(
    homunculus_root: str | Path,
    files: list[str],
    reason: str,
    *,
    remote_turnkey: str = '',
) -> dict[str, Any]:
    """Grant a scoped, auditable Ring-0 write lease (`.cache/sudo_lease.json`) for explicit files."""
    fw_root = resolve_homunculus_root(homunculus_root)
    pol_info = resolve_sudo_policy(fw_root)
    tk_meta = _require_interactive_tty_if_needed(
        fw_root,
        pol_info,
        "--sudo-unlock",
        remote_turnkey=remote_turnkey,
        defer_turnkey_burn=True,
    )

    clean_reason = (reason or "").strip()
    if len(clean_reason) < 6:
        raise KernelPrivilegeError("SUDO_REASON_REQUIRED", "`--sudo-unlock` requires a meaningful `--reason` (>= 6 chars).")
    if not files:
        raise KernelPrivilegeError("SUDO_FILES_REQUIRED", "`--sudo-unlock` requires at least one explicit Ring-0 file in `--files`.")
    if pol_info.get("seal_signing") == "required":
        _validate_and_parse_ssh_pubkey_file(pol_info.get("signing_key_path", ""))

    # Verify kernel is untampered BEFORE expanding/creating a lease
    enforce_kernel_seal(fw_root, raise_on_error=True)

    # Enforce strict cross-ring splash isolation
    splash = _detect_ring12_splash_hazards(fw_root)
    if splash:
        raise KernelPrivilegeError(
            "SPLASH_EXPOSURE_BLOCKED",
            "Cannot unlock Ring-0 while User-Space Ring-1/2 work is unlocked or dirty: "
            + " | ".join(splash)
            + ". Lock/commit/stash Ring-1/2 changes before escalating to Ring-0 `sudo:`.",
        )

    normalized_targets: list[str] = []
    for raw_f in files:
        cleaned = raw_f.strip().replace("\\", "/")
        if not cleaned or "*" in cleaned or "?" in cleaned or cleaned in (".", "/"):
            raise KernelPrivilegeError(
                "BLANKET_SUDO_UNLOCK_BLOCKED",
                f"Wildcard or directory-wide unlock `{raw_f}` is forbidden; pass explicit Ring-0 file paths.",
            )
        cand = Path(cleaned)
        if cand.is_absolute():
            try:
                rel_p = cand.resolve().relative_to(fw_root).as_posix()
            except ValueError as exc:
                raise KernelPrivilegeError("OUTSIDE_FRAMEWORK_ROOT", f"Path `{raw_f}` is outside `{fw_root}`.") from exc
        else:
            rel_p = cleaned.lstrip("./")
        abs_target = (fw_root / rel_p).resolve()
        try:
            rel_p = abs_target.relative_to(fw_root).as_posix()
        except ValueError as exc:
            raise KernelPrivilegeError("PATH_TRAVERSAL_BLOCKED", f"Unsafe path `{raw_f}`.") from exc

        if abs_target.is_dir():
            raise KernelPrivilegeError(
                "BLANKET_SUDO_UNLOCK_BLOCKED",
                f"`{rel_p}` is a directory; `--sudo-unlock` requires explicit file paths.",
            )
        ring_cls = classify_ring_path(fw_root, rel_p)
        if ring_cls != "RING0":
            raise KernelPrivilegeError(
                "SPLASH_EXPOSURE_BLOCKED",
                f"`{rel_p}` belongs to `{ring_cls}` (not `RING0`). Use `--unlock-scope` in User Space instead of `--sudo-unlock`.",
            )
        if rel_p == KERNEL_SEAL_REL:
            raise KernelPrivilegeError(
                "DIRECT_SEAL_EDIT_BLOCKED",
                f"`{KERNEL_SEAL_REL}` is managed exclusively by `--sudo-seal`.",
            )
        normalized_targets.append(rel_p)

    lease_path = fw_root / SUDO_LEASE_REL
    from datetime import timedelta as _td
    cur_seal_digest = ""
    seal_manifest = fw_root / KERNEL_SEAL_REL
    if seal_manifest.is_file():
        try:
            cur_seal_digest = str(json.loads(seal_manifest.read_text(encoding="utf-8")).get("seal_digest", "")).strip()
        except (OSError, json.JSONDecodeError):
            cur_seal_digest = ""
    with acquire_file_lock(lease_path, shared=False):
        existing_lease = _read_sudo_lease_unlocked(lease_path) or {}
        merged_files = sorted(set(existing_lease.get("leased_files", [])) | set(normalized_targets))
        now_utc = datetime.now(timezone.utc)
        lease_payload: dict[str, Any] = {
            "schema_version": "1.0",
            "granted_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "policy": pol_info["policy"],
            "reason": clean_reason,
            "leased_files": merged_files,
        }
        if cur_seal_digest:
            lease_payload["seal_digest"] = cur_seal_digest
        if tk_meta is not None:
            exp_utc = now_utc + _td(minutes=int(tk_meta.get("ttl_minutes", 45)))
            lease_payload["expires_at"] = exp_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
            lease_payload["authorized_via_turnkey"] = tk_meta.get("turnkey_id", "")
        elif existing_lease.get("expires_at"):
            lease_payload["expires_at"] = existing_lease["expires_at"]
        if existing_lease.get("authorized_via_turnkey") and "authorized_via_turnkey" not in lease_payload:
            lease_payload["authorized_via_turnkey"] = existing_lease["authorized_via_turnkey"]
        if pol_info.get("seal_signing") in ("optional", "required") and cur_seal_digest:
            try:
                lease_sig = sign_payload_openssh(
                    canonical_lease_signing_bytes(
                        fw_root,
                        "RING0",
                        cur_seal_digest,
                        lease_payload["granted_at"],
                        str(lease_payload.get("expires_at", "")),
                        merged_files,
                    ),
                    namespace=SUDO_LEASE_SIGN_NAMESPACE,
                    signing_key_pub_path=pol_info.get("signing_key_path", ""),
                )
                lease_payload["ssh_signature"] = lease_sig
            except KernelPrivilegeError:
                if pol_info.get("seal_signing") == "required":
                    raise
        if tk_meta and tk_meta.get("deferred_burn"):
            tk_meta = _consume_remote_turnkey(remote_turnkey, fw_root, "--sudo-unlock", pol_info)
        _atomic_write_json_mode(lease_path, lease_payload, mode=0o644)

    unlocked_existing = 0
    for rel_p in normalized_targets:
        abs_t = fw_root / rel_p
        if abs_t.is_file():
            _set_file_lock_mode(abs_t, lock=False)
            unlocked_existing += 1

    return {
        "status": "SUDO_LEASE_ACTIVE",
        "homunculus_root": str(fw_root),
        "policy": pol_info["policy"],
        "leased_files": merged_files,
        "unlocked_existing_count": unlocked_existing,
        "reason": clean_reason,
    }


def sudo_seal_kernel(
    homunculus_root: str | Path,
    reason: str,
    *,
    remote_turnkey: str = '',
) -> dict[str, Any]:
    """
    Re-lock all Ring-0 & Ring-1 files (`0444`/`0555`), compute `scripts/kernel_seal.json` (`0444`),
    and close any active `.cache/sudo_lease.json`.
    """
    fw_root = resolve_homunculus_root(homunculus_root)
    pol_info = resolve_sudo_policy(fw_root)
    tk_meta = _require_interactive_tty_if_needed(
        fw_root,
        pol_info,
        "--sudo-seal",
        remote_turnkey=remote_turnkey,
        defer_turnkey_burn=True,
    )

    clean_reason = (reason or "").strip()
    if len(clean_reason) < 6:
        raise KernelPrivilegeError("SUDO_REASON_REQUIRED", "`--sudo-seal` requires a meaningful `--reason` (>= 6 chars).")

    # Fail fast before re-locking files if required SSH signing key is missing or invalid
    if pol_info.get("seal_signing") == "required":
        _validate_and_parse_ssh_pubkey_file(pol_info.get("signing_key_path", ""))

    r0_paths = iter_ring_files(fw_root, "RING0")
    entries: dict[str, dict[str, Any]] = {}
    for p in r0_paths:
        st = p.stat()
        rel_p = p.relative_to(fw_root).as_posix()
        entries[rel_p] = {
            "size": st.st_size,
            "sha256": _hash_ring0_file_linearizable(p, st),
        }

    r1_paths = iter_ring_files(fw_root, "RING1")
    ring1_builtin_entries: dict[str, dict[str, Any]] = {}
    for p1 in r1_paths:
        rel_p1 = p1.relative_to(fw_root).as_posix()
        parts_p1 = rel_p1.split('/')
        if len(parts_p1) >= 2 and parts_p1[0] == 'skills' and parts_p1[1] in BUILTIN_RING1_SKILLS:
            st1 = p1.stat()
            ring1_builtin_entries[rel_p1] = {
                "size": st1.st_size,
                "sha256": _hash_ring0_file_linearizable(p1, st1),
            }

    seal_digest = _compute_kernel_seal_digest(entries)
    seal_payload: dict[str, Any] = {
        "schema_version": "1.1",
        "ring": "RING0",
        "sealed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reason": clean_reason,
        "entry_count": len(entries),
        "seal_digest": seal_digest,
        "entries": entries,
        "ring1_builtin_entries": ring1_builtin_entries,
    }
    seal_path = fw_root / KERNEL_SEAL_REL
    sig_meta = sign_seal_document(
        seal_path,
        canonical_kernel_seal_signing_bytes(seal_payload),
        namespace=KERNEL_SEAL_SIGN_NAMESPACE,
        policy_info=pol_info,
    )
    if sig_meta.get("inline_signature"):
        seal_payload["ssh_signature"] = sig_meta["inline_signature"]

    if tk_meta and tk_meta.get("deferred_burn"):
        _consume_remote_turnkey(remote_turnkey, fw_root, "--sudo-seal", pol_info)

    locked_r0 = 0
    for p in r0_paths:
        _set_file_lock_mode(p, lock=True)
        locked_r0 += 1

    locked_r1 = 0
    for p1 in r1_paths:
        _set_file_lock_mode(p1, lock=True)
        locked_r1 += 1

    lease_path = fw_root / SUDO_LEASE_REL
    r1_lease_path = fw_root / RING1_LEASE_REL
    with acquire_file_lock(lease_path, shared=False):
        if seal_path.exists():
            try:
                seal_path.chmod(0o644)
            except OSError:
                pass
        seal_path.write_text(json.dumps(seal_payload, indent=2, sort_keys=False) + "\n", encoding="utf-8")
        seal_path.chmod(0o444)

        if lease_path.is_file():
            lease_path.unlink()
        with acquire_file_lock(r1_lease_path, shared=False):
            if r1_lease_path.is_file():
                r1_lease_path.unlink()
        _cleanup_empty_fw_cache_dir(fw_root)

    return {
        "status": "SEALED",
        "homunculus_root": str(fw_root),
        "seal_file": str(seal_path),
        "seal_digest": seal_digest,
        "ssh_signed": bool(sig_meta.get("signed")),
        "signature_storage": sig_meta.get("storage", "none"),
        "ring0_files_sealed": locked_r0,
        "ring1_files_locked": locked_r1,
        "reason": clean_reason,
    }


def sudo_revoke_lease(homunculus_root: str | Path) -> dict[str, Any]:
    """Close `.cache/sudo_lease.json` and re-lock leased Ring-0 files WITHOUT updating `kernel_seal.json`."""
    fw_root = resolve_homunculus_root(homunculus_root)
    lease_path = fw_root / SUDO_LEASE_REL
    relocked = 0
    with acquire_file_lock(lease_path, shared=False):
        lease_data = _read_sudo_lease_unlocked(lease_path)
        leased_files = list(lease_data.get("leased_files", [])) if lease_data else []
        for rel_p in leased_files:
            abs_p = fw_root / str(rel_p)
            if abs_p.is_file():
                _set_file_lock_mode(abs_p, lock=True)
                relocked += 1
        if lease_path.is_file():
            lease_path.unlink()
        _cleanup_empty_fw_cache_dir(fw_root)
    return {
        "status": "REVOKED",
        "homunculus_root": str(fw_root),
        "relocked_files": relocked,
    }


def _resolve_user_scope_dir(fw_root: Path, scope: str) -> tuple[Path, str]:
    cleaned = (scope or "").strip().replace("\\", "/").strip("/")
    if not cleaned or ".." in cleaned.split("/"):
        raise KernelPrivilegeError("INVALID_SCOPE", f"Invalid module scope `{scope}`.")

    candidates: list[Path] = []
    if cleaned.startswith(("skills/", "addons/", "templates/")):
        candidates.append(fw_root / cleaned)
    else:
        if cleaned in RING0_SKILLS or cleaned in ("rules", "scripts", "kernel"):
            raise KernelPrivilegeError(
                "RING0_SUDO_REQUIRED",
                f"`{cleaned}` is a sealed Ring-0 module. Escalate via `sudo:` and `--sudo-unlock --files ...`.",
            )
        candidates.append(fw_root / "skills" / cleaned)
        candidates.append(fw_root / "addons" / cleaned)

    for cand in candidates:
        if cand.is_dir():
            rel_c = cand.resolve().relative_to(fw_root).as_posix()
            ring_cls = classify_ring_path(fw_root, rel_c)
            if ring_cls == "RING0":
                raise KernelPrivilegeError(
                    "RING0_SUDO_REQUIRED",
                    f"`{rel_c}` belongs to sealed `RING0`. Escalate via `sudo:` and `--sudo-unlock --files ...`.",
                )
            if ring_cls not in ("RING1", "RING2"):
                raise KernelPrivilegeError(
                    "INVALID_SCOPE",
                    f"`{rel_c}` is `{ring_cls}`; `--unlock-scope`/`--lock-scope` applies to Ring-1 skills or Ring-2 add-ons.",
                )
            return cand.resolve(), ring_cls

    raise KernelPrivilegeError("SCOPE_NOT_FOUND", f"No Ring-1 skill or Ring-2 add-on matching `{scope}` under `{fw_root}`.")


def set_scope_lock_state(
    homunculus_root: str | Path,
    scope: str,
    *,
    lock: bool,
    remote_turnkey: str = '',
) -> dict[str, Any]:
    """User-Space scoped lock/unlock for a single Ring-1 consumer skill or Ring-2 add-on."""
    fw_root = resolve_homunculus_root(homunculus_root)
    enforce_kernel_seal(fw_root, raise_on_error=True)

    if not lock and _read_sudo_lease(fw_root) is not None:
        raise KernelPrivilegeError(
            "SPLASH_EXPOSURE_BLOCKED",
            "Cannot `--unlock-scope` a User-Space Ring-1/2 module while a Ring-0 `.cache/sudo_lease.json` is active. "
            "Run `--sudo-seal` or `--sudo-revoke` first.",
        )

    scope_dir, ring_cls = _resolve_user_scope_dir(fw_root, scope)
    scope_rel = scope_dir.relative_to(fw_root).as_posix()
    pol_info = resolve_sudo_policy(fw_root)
    if ring_cls == 'RING1' and scope_dir.name in BUILTIN_RING1_SKILLS and pol_info.get('protect_builtin_ring1'):
        r1_file = fw_root / RING1_LEASE_REL
        cur_seal_digest = ""
        seal_manifest = fw_root / KERNEL_SEAL_REL
        if seal_manifest.is_file():
            try:
                cur_seal_digest = str(json.loads(seal_manifest.read_text(encoding="utf-8")).get("seal_digest", "")).strip()
            except (OSError, json.JSONDecodeError):
                cur_seal_digest = ""
        if not lock:
            from datetime import timedelta as _td
            tk_meta = _require_interactive_tty_if_needed(
                fw_root,
                pol_info,
                '--unlock-scope',
                remote_turnkey=remote_turnkey,
                defer_turnkey_burn=True,
            )
            with acquire_file_lock(r1_file, shared=False):
                cur_scopes = sorted(_read_ring1_leased_scopes_unlocked(r1_file) | {scope_rel})
                now_u = datetime.now(timezone.utc)
                ttl_m = int(tk_meta.get('ttl_minutes', 45)) if tk_meta else 45
                r1_payload: dict[str, Any] = {
                    'schema_version': '1.0',
                    'leased_scopes': cur_scopes,
                    'granted_at': now_u.strftime('%Y-%m-%dT%H:%M:%SZ'),
                    'expires_at': (now_u + _td(minutes=ttl_m)).strftime('%Y-%m-%dT%H:%M:%SZ'),
                }
                if cur_seal_digest:
                    r1_payload['seal_digest'] = cur_seal_digest
                if pol_info.get("seal_signing") in ("optional", "required") and cur_seal_digest:
                    try:
                        r1_payload['ssh_signature'] = sign_payload_openssh(
                            canonical_lease_signing_bytes(
                                fw_root,
                                "RING1",
                                cur_seal_digest,
                                r1_payload['granted_at'],
                                r1_payload['expires_at'],
                                cur_scopes,
                            ),
                            namespace=SUDO_LEASE_SIGN_NAMESPACE,
                            signing_key_pub_path=pol_info.get("signing_key_path", ""),
                        )
                    except KernelPrivilegeError:
                        if pol_info.get("seal_signing") == "required":
                            raise
                if tk_meta and tk_meta.get("deferred_burn"):
                    tk_meta = _consume_remote_turnkey(remote_turnkey, fw_root, "--unlock-scope", pol_info)
                _atomic_write_json_mode(r1_file, r1_payload, mode=0o644)
        else:
            with acquire_file_lock(r1_file, shared=False):
                prev_r1 = _read_ring1_lease_unlocked(r1_file) or {}
                rem_scopes = sorted(_read_ring1_leased_scopes_unlocked(r1_file) - {scope_rel})
                if rem_scopes:
                    rem_payload: dict[str, Any] = {
                        'schema_version': '1.0',
                        'leased_scopes': rem_scopes,
                        'granted_at': str(prev_r1.get('granted_at', datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))),
                        'expires_at': str(prev_r1.get('expires_at', '')),
                    }
                    if cur_seal_digest:
                        rem_payload['seal_digest'] = cur_seal_digest
                    if pol_info.get("seal_signing") in ("optional", "required") and cur_seal_digest:
                        try:
                            rem_payload['ssh_signature'] = sign_payload_openssh(
                                canonical_lease_signing_bytes(
                                    fw_root,
                                    "RING1",
                                    cur_seal_digest,
                                    rem_payload['granted_at'],
                                    rem_payload['expires_at'],
                                    rem_scopes,
                                ),
                                namespace=SUDO_LEASE_SIGN_NAMESPACE,
                                signing_key_pub_path=pol_info.get("signing_key_path", ""),
                            )
                        except KernelPrivilegeError:
                            if pol_info.get("seal_signing") == "required":
                                raise
                    _atomic_write_json_mode(r1_file, rem_payload, mode=0o644)
                elif r1_file.is_file():
                    r1_file.unlink()
                    _cleanup_empty_fw_cache_dir(fw_root)
    touched = 0
    for p in sorted(scope_dir.rglob("*")):
        if p.is_file() and not p.is_symlink() and not _is_ignored_ring_artifact(p, fw_root):
            _set_file_lock_mode(p, lock=lock)
            touched += 1

    return {
        "status": "SCOPE_LOCKED" if lock else "SCOPE_UNLOCKED",
        "ring": ring_cls,
        "scope": scope_dir.relative_to(fw_root).as_posix(),
        "files_updated": touched,
        "homunculus_root": str(fw_root),
    }


def set_workstation_sudo_policy(
    policy: str | None = None,
    *,
    homunculus_root: str | Path | None = None,
    enforced_roots: list[str] | None = None,
    protect_builtin_ring1: bool | None = None,
    seal_signing: str | None = None,
    signature_storage: str | None = None,
    signing_key: str | Path | None = None,
    allowed_signers: str | Path | None = None,
    signer_principal: str | None = None,
    config_dir: str | Path | None = None,
    _skip_tty_check: bool = False,
) -> dict[str, Any]:
    """Configure out-of-tree workstation `~/.config/homunculus/sudo_policy.json` and lock it `0444`."""
    fw_root = resolve_homunculus_root(homunculus_root) if homunculus_root else Path(__file__).resolve().parent.parent
    cur_pol = resolve_sudo_policy(fw_root)
    if not _skip_tty_check and cur_pol.get("policy") == "tty_turnkey":
        _require_interactive_tty_if_needed(fw_root, cur_pol, "--set-sudo-policy")

    target_dir = _resolve_policy_config_dir(cur_pol, config_dir=config_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    pol_file = target_dir / "sudo_policy.json"

    existing: dict[str, Any] = {}
    if pol_file.is_file():
        try:
            loaded = json.loads(pol_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing = loaded
        except (OSError, json.JSONDecodeError):
            existing = {}

    raw_pol = policy if policy is not None else str(existing.get("sudo_policy", cur_pol.get("policy", "scoped_lease")))
    pol_norm = (raw_pol or "").strip().lower()
    if pol_norm not in VALID_SUDO_POLICIES:
        raise KernelPrivilegeError("INVALID_SUDO_POLICY", f"Unsupported sudo policy `{raw_pol}` (expected {VALID_SUDO_POLICIES}).")

    payload: dict[str, Any] = dict(existing)
    payload["schema_version"] = "1.1"
    payload["sudo_policy"] = pol_norm
    payload["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if enforced_roots is not None:
        payload["enforced_roots"] = [str(Path(r).expanduser().resolve()) for r in enforced_roots]
    if protect_builtin_ring1 is not None:
        payload["protect_builtin_ring1"] = bool(protect_builtin_ring1)

    if seal_signing is not None:
        ss_norm = seal_signing.strip().lower()
        if ss_norm not in VALID_SEAL_SIGNING_MODES:
            raise KernelPrivilegeError(
                "INVALID_SEAL_SIGNING_MODE",
                f"Unsupported seal_signing mode `{seal_signing}` (expected {VALID_SEAL_SIGNING_MODES}).",
            )
        payload["seal_signing"] = ss_norm
    if signature_storage is not None:
        st_norm = signature_storage.strip().lower()
        if st_norm not in VALID_SIGNATURE_STORAGE_MODES:
            raise KernelPrivilegeError(
                "INVALID_SIGNATURE_STORAGE",
                f"Unsupported signature_storage `{signature_storage}` (expected {VALID_SIGNATURE_STORAGE_MODES}).",
            )
        payload["signature_storage"] = st_norm
    if signer_principal is not None:
        pr_clean = signer_principal.strip()
        if not pr_clean or " " in pr_clean:
            raise KernelPrivilegeError("INVALID_SIGNER_PRINCIPAL", f"Invalid principal `{signer_principal}`.")
        payload["signer_principal"] = pr_clean
    if signing_key is not None and str(signing_key).strip():
        pub_p, _kt, _kb = _validate_and_parse_ssh_pubkey_file(signing_key)
        payload["signing_key_path"] = str(pub_p)
    if allowed_signers is not None and str(allowed_signers).strip():
        payload["allowed_signers_path"] = str(Path(allowed_signers).expanduser().resolve())

    eff_ss = str(payload.get("seal_signing", "off")).strip().lower()
    if eff_ss == "required" and not str(payload.get("signing_key_path", "")).strip():
        raise KernelPrivilegeError(
            "SSH_PUBKEY_REQUIRED",
            "Setting `seal_signing=required` requires `--signing-key <path.pub>` or `--enroll-seal-signer`.",
        )

    if pol_file.exists():
        try:
            pol_file.chmod(0o644)
        except OSError:
            pass
    pol_file.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    pol_file.chmod(0o444)
    return {
        "status": "POLICY_LOCKED",
        "sudo_policy": pol_norm,
        "seal_signing": str(payload.get("seal_signing", "off")),
        "signature_storage": str(payload.get("signature_storage", "local_config")),
        "signing_key_path": str(payload.get("signing_key_path", "")),
        "allowed_signers_path": str(payload.get("allowed_signers_path", target_dir / ALLOWED_SIGNERS_FILENAME)),
        "policy_file": str(pol_file),
        "enforced_roots": payload.get("enforced_roots", []),
    }


def enroll_seal_signer(
    *,
    signing_key: str | Path,
    seal_signing: str = "required",
    signature_storage: str = "local_config",
    signer_principal: str = DEFAULT_SIGNER_PRINCIPAL,
    allowed_signers: str | Path | None = None,
    homunculus_root: str | Path | None = None,
    memory_root: str | Path | None = None,
    config_dir: str | Path | None = None,
    sign_existing_seals: bool = True,
) -> dict[str, Any]:
    """
    Enroll an OpenSSH `.pub` key into `allowed_signers` (`0444`), verify live signing/verify round-trip,
    optionally sign existing clean seals in `local_config` mode, and lock `sudo_policy.json` (`0444`).
    """
    ss_norm = (seal_signing or "required").strip().lower()
    if ss_norm not in VALID_SEAL_SIGNING_MODES or ss_norm == "off":
        raise KernelPrivilegeError(
            "INVALID_SEAL_SIGNING_MODE",
            "`--enroll-seal-signer` requires `--seal-signing` in ('optional', 'required').",
        )
    st_norm = (signature_storage or "local_config").strip().lower()
    if st_norm not in VALID_SIGNATURE_STORAGE_MODES:
        raise KernelPrivilegeError(
            "INVALID_SIGNATURE_STORAGE",
            f"Unsupported `--signature-storage` `{signature_storage}` (expected {VALID_SIGNATURE_STORAGE_MODES}).",
        )
    pr_clean = (signer_principal or DEFAULT_SIGNER_PRINCIPAL).strip()
    if not pr_clean or " " in pr_clean:
        raise KernelPrivilegeError("INVALID_SIGNER_PRINCIPAL", f"Invalid `--signer-principal` `{signer_principal}`.")

    fw_root = resolve_homunculus_root(homunculus_root) if homunculus_root else Path(__file__).resolve().parent.parent
    cur_pol = resolve_sudo_policy(fw_root, target_root=memory_root)
    if cur_pol.get("policy") == "tty_turnkey":
        _require_interactive_tty_if_needed(fw_root, cur_pol, "--enroll-seal-signer", target_root=memory_root)

    pub_path, key_type, key_b64 = _validate_and_parse_ssh_pubkey_file(signing_key)
    target_dir = _resolve_policy_config_dir(cur_pol, config_dir=config_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    as_path = Path(allowed_signers).expanduser().resolve() if allowed_signers else (target_dir / ALLOWED_SIGNERS_FILENAME)
    sigs_path = target_dir / SEAL_SIGNATURES_FILENAME

    namespaces = f"{KERNEL_SEAL_SIGN_NAMESPACE},{GOVERNANCE_SEAL_SIGN_NAMESPACE},{SUDO_LEASE_SIGN_NAMESPACE}"
    as_line = f'{pr_clean} namespaces="{namespaces}" {key_type} {key_b64}\n'
    if as_path.exists():
        try:
            as_path.chmod(0o644)
        except OSError:
            pass
    as_path.parent.mkdir(parents=True, exist_ok=True)
    as_path.write_text(as_line, encoding="utf-8")
    as_path.chmod(0o444)

    # Pre-lock live signing + verification round-trip probe before mutating sudo_policy.json
    probe_payload = b"homunculus-enroll-selftest-v1"
    probe_sig = sign_payload_openssh(
        probe_payload,
        namespace=KERNEL_SEAL_SIGN_NAMESPACE,
        signing_key_pub_path=pub_path,
    )
    ok_probe, probe_detail = verify_payload_openssh(
        probe_payload,
        signature_armored=probe_sig,
        namespace=KERNEL_SEAL_SIGN_NAMESPACE,
        allowed_signers_path=as_path,
        principal=pr_clean,
    )
    if not ok_probe:
        raise KernelPrivilegeError(
            "SSH_SIGNER_SELF_TEST_FAILED",
            f"Live OpenSSH verify self-test failed against `{as_path}`: {probe_detail}",
        )

    signed_existing: list[str] = []
    if sign_existing_seals and st_norm == "local_config":
        eff_pol = {
            "seal_signing": ss_norm,
            "signature_storage": "local_config",
            "signer_principal": pr_clean,
            "signing_key_path": str(pub_path),
            "allowed_signers_path": str(as_path),
            "seal_signatures_path": str(sigs_path),
        }
        k_seal = fw_root / KERNEL_SEAL_REL
        if k_seal.is_file():
            k_obj = json.loads(k_seal.read_text(encoding="utf-8"))
            sign_seal_document(
                k_seal,
                canonical_kernel_seal_signing_bytes(k_obj),
                namespace=KERNEL_SEAL_SIGN_NAMESPACE,
                policy_info=eff_pol,
            )
            signed_existing.append(str(k_seal))
        if memory_root is not None:
            g_seal = Path(memory_root).expanduser().resolve() / "Directory" / "governance_seal.json"
            if g_seal.is_file():
                g_obj = json.loads(g_seal.read_text(encoding="utf-8"))
                sign_seal_document(
                    g_seal,
                    canonical_governance_seal_signing_bytes(g_obj),
                    namespace=GOVERNANCE_SEAL_SIGN_NAMESPACE,
                    policy_info=eff_pol,
                )
                signed_existing.append(str(g_seal))

    pol_res = set_workstation_sudo_policy(
        None,
        homunculus_root=fw_root,
        seal_signing=ss_norm,
        signature_storage=st_norm,
        signing_key=pub_path,
        allowed_signers=as_path,
        signer_principal=pr_clean,
        config_dir=target_dir,
        _skip_tty_check=True,
    )
    return {
        "status": "SIGNER_ENROLLED",
        "seal_signing": ss_norm,
        "signature_storage": st_norm,
        "signer_principal": pr_clean,
        "signing_key_path": str(pub_path),
        "allowed_signers_path": str(as_path),
        "seal_signatures_path": str(sigs_path),
        "policy_file": pol_res["policy_file"],
        "signed_existing_seals": signed_existing,
    }


def set_core_lock_state(homunculus_root: str | Path, lock: bool) -> dict[str, Any]:
    """Toggle physical OS read-only (0444/0555) vs writable (0644/0755) permissions across Homunculus core files."""
    fw_root = resolve_homunculus_root(homunculus_root)
    target_dirs = ("rules", "skills", "addons", "scripts", "templates/hooks", "templates/memory")
    touched = 0
    errors: list[str] = []
    for sub in target_dirs:
        sdir = fw_root / sub
        if not sdir.is_dir():
            continue
        for p in sorted(sdir.rglob("*")):
            if not p.is_file() or p.is_symlink() or _is_ignored_ring_artifact(p, fw_root):
                continue
            if not lock and p.relative_to(fw_root).as_posix() == KERNEL_SEAL_REL:
                continue
            try:
                _set_file_lock_mode(p, lock=lock)
                touched += 1
            except OSError as exc:
                errors.append(f"{p}: {exc}")
    return {
        "status": "LOCKED" if lock else "UNLOCKED",
        "homunculus_root": str(fw_root),
        "files_updated": touched,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Homunculus Cross-OS Workspace, Memory-Mode & Capability Resolver."
    )
    parser.add_argument("--workspace", help="Target project/workspace directory (default: CWD).")
    parser.add_argument("--homunculus-root", help="Explicit Homunculus framework root directory.")
    parser.add_argument("--memory-root", help="Optional explicit memory root override for --ensure-fresh.")
    parser.add_argument(
        "--init-config",
        action="store_true",
        help="Write a portable .homunculus.json configuration in --workspace.",
    )
    parser.add_argument(
        "--memory-mode",
        choices=VALID_MEMORY_MODES,
        default="headless",
        help="Memory mode when initializing config: 'headless' (default) or 'obsidian'.",
    )
    parser.add_argument(
        "--memory-dir",
        default="memory",
        help="Relative directory for project memory dossiers and task queues (default: 'memory').",
    )
    parser.add_argument(
        "--simulate-os",
        choices=("linux", "darwin", "win32"),
        help="Simulate OS platform detection for cross-OS verification tests.",
    )
    parser.add_argument("--check", action="store_true", help="Verify framework directories exist.")
    parser.add_argument(
        "--ensure-fresh",
        action="store_true",
        help="Run the ~1.7ms structural dentry/HEAD check and write-if-changed refresh of memory/Directory/ + AUTO-TREE.",
    )
    parser.add_argument(
        "--map",
        metavar="SCRIPT_OR_ALL",
        help="Print the AST-verified Developer & AI Navigation Map (#Lstart-Lend) for a script name/path or 'all'.",
    )
    parser.add_argument(
        "--sync-maps",
        action="store_true",
        help="Auto-heal in-script Developer & AI Navigation Map (#Lstart-Lend) headers across all Python scripts.",
    )
    parser.add_argument(
        "--lock-core",
        action="store_true",
        help="Set Homunculus core files (rules/, skills/, addons/, scripts/) to OS read-only (0444/0555).",
    )
    parser.add_argument(
        "--unlock-core",
        action="store_true",
        help="Deprecated blanket unlock (blocked in v0.3.0; use --sudo-unlock --files ... or --unlock-scope <module>).",
    )
    parser.add_argument(
        "--verify-seal",
        action="store_true",
        help="Verify Ring-0 `scripts/kernel_seal.json` cryptographic & OS mode integrity (<1ms).",
    )
    parser.add_argument(
        "--sudo-unlock",
        action="store_true",
        help="Grant a scoped Ring-0 write lease for explicit `--files` (enforces sudo_policy & splash isolation).",
    )
    parser.add_argument(
        "--files",
        nargs="+",
        default=None,
        help="Explicit Ring-0 file paths for `--sudo-unlock`.",
    )
    parser.add_argument(
        "--reason",
        default="",
        help="Audit reason for `--sudo-unlock` or `--sudo-seal`.",
    )
    parser.add_argument(
        "--sudo-seal",
        action="store_true",
        help="Re-lock Ring-0/1 (`0444`/`0555`), write `scripts/kernel_seal.json` (`0444`), and close active lease.",
    )
    parser.add_argument(
        "--sudo-revoke",
        action="store_true",
        help="Revoke active `.cache/sudo_lease.json` and re-lock leased Ring-0 files without re-sealing.",
    )
    parser.add_argument(
        "--unlock-scope",
        metavar="MODULE",
        help="Unlock a single User-Space Ring-1 consumer skill or Ring-2 add-on without touching Ring-0.",
    )
    parser.add_argument(
        "--lock-scope",
        metavar="MODULE",
        help="Lock a single User-Space Ring-1 consumer skill or Ring-2 add-on (`0444`/`0555`).",
    )
    parser.add_argument(
        "--set-sudo-policy",
        choices=VALID_SUDO_POLICIES,
        help="Configure out-of-tree workstation `~/.config/homunculus/sudo_policy.json` (`0444`).",
    )
    parser.add_argument(
        "--enforced-roots",
        nargs="*",
        default=None,
        help="Optional explicit repository/umbrella roots enforced by `--set-sudo-policy`.",
    )
    parser.add_argument(
        "--protect-builtin-ring1",
        action="store_true",
        help="Require TTY or single-use remote turnkey to unlock built-in Ring-1 skills (`teach-me`, `doc-and-card-studio`, `visual-studio`).",
    )
    parser.add_argument(
        "--enroll-seal-signer",
        action="store_true",
        help="Enroll an OpenSSH `.pub` key (`--signing-key`) into `0444` `allowed_signers` for `ssh-keygen -Y` seal signatures.",
    )
    parser.add_argument(
        "--seal-signing",
        choices=VALID_SEAL_SIGNING_MODES,
        default=None,
        help="Set OpenSSH seal signature enforcement mode (`off`, `optional`, or `required`).",
    )
    parser.add_argument(
        "--signature-storage",
        choices=VALID_SIGNATURE_STORAGE_MODES,
        default=None,
        help="Where SSH seal signatures live (`local_config` out-of-tree or `inline` inside seal manifests).",
    )
    parser.add_argument(
        "--signing-key",
        default=None,
        help="Path to OpenSSH `.pub` public key used for `ssh-keygen -Y sign` via `ssh-agent` (`0` private-key reads).",
    )
    parser.add_argument(
        "--allowed-signers",
        default=None,
        help="Optional custom path to OpenSSH `allowed_signers` trust file.",
    )
    parser.add_argument(
        "--signer-principal",
        default=None,
        help=f"Signer principal identity in `allowed_signers` (default: `{DEFAULT_SIGNER_PRINCIPAL}`).",
    )
    parser.add_argument(
        "--enroll-remote-turnkeys",
        type=int,
        nargs="?",
        const=8,
        default=None,
        metavar="COUNT",
        help="Enroll COUNT single-use remote turnkey codes in `0600` `sudo_turnkeys.json` (requires physical TTY under `tty_turnkey`).",
    )
    parser.add_argument(
        "--turnkey-ttl-minutes",
        type=int,
        default=45,
        help="Lease TTL in minutes for remote turnkey redemptions (default: 45).",
    )
    parser.add_argument(
        "--remote-turnkey",
        default="",
        help="Single-use remote turnkey code (`HMK-XXXX-XXXX-XXXX`) for remote Ring-0 or protected built-in Ring-1 unlock/seal.",
    )
    parser.add_argument("--quiet", action="store_true", help="Suppress stdout banner when running --ensure-fresh or --verify-seal.")
    parser.add_argument("--json", action="store_true", help="Emit resolved configuration as JSON.")
    args = parser.parse_args(argv)

    fw_root = (
        Path(args.homunculus_root).expanduser().resolve()
        if args.homunculus_root
        else Path(__file__).resolve().parent.parent
    )
    target_ws = Path(args.workspace).expanduser().resolve() if args.workspace else Path.cwd().resolve()

    if args.unlock_core:
        err_msg = (
            "[DEPRECATED_BLANKET_UNLOCK_BLOCKED] Blanket `--unlock-core` is retired in Homunculus v0.3.0. "
            "For Ring-0 kernel changes, escalate via `sudo:` and run `--sudo-unlock --files <ring0_file> --reason '...'` "
            "(or `h-sudo unlock` under `tty_turnkey`). For Ring-1/2 skills or add-ons, run `--unlock-scope <module>`."
        )
        if args.json:
            print(json.dumps({"status": "FAIL", "code": "DEPRECATED_BLANKET_UNLOCK_BLOCKED", "detail": err_msg}, indent=2))
        else:
            print(err_msg, file=sys.stderr)
        return 2

    if args.lock_core:
        lock_res = set_core_lock_state(fw_root, lock=True)
        if args.json:
            print(json.dumps(lock_res, indent=2))
        else:
            print(
                f"[{lock_res['status']}] Homunculus Core Protection | "
                f"Files Updated: {lock_res['files_updated']} | Root: {lock_res['homunculus_root']}"
            )
        return 0 if not lock_res["errors"] else 1

    if (
        args.verify_seal
        or args.sudo_unlock
        or args.sudo_seal
        or args.sudo_revoke
        or args.unlock_scope
        or args.lock_scope
        or args.set_sudo_policy
        or args.enroll_seal_signer
        or (args.seal_signing is not None and not args.set_sudo_policy)
        or args.enroll_remote_turnkeys is not None
    ):
        try:
            if args.verify_seal:
                v_res = verify_kernel_seal(fw_root)
                if v_res["status"] == "FAIL":
                    enforce_kernel_seal(fw_root, raise_on_error=True)
                if args.json:
                    print(json.dumps(v_res, indent=2))
                elif not args.quiet:
                    print(
                        f"[{v_res['status']}] Kernel Seal Check | Sealed: {v_res.get('sealed')} | "
                        f"Seal Signing: {v_res.get('seal_signing', 'off')} | "
                        f"Leased: {len(v_res.get('leased_files', []))} | Root: {v_res['homunculus_root']}"
                    )
                return 0

            if args.enroll_remote_turnkeys is not None:
                tk_res = enroll_remote_turnkeys(
                    count=args.enroll_remote_turnkeys,
                    ttl_minutes=args.turnkey_ttl_minutes,
                    homunculus_root=fw_root,
                )
                if args.json:
                    print(json.dumps(tk_res, indent=2))
                else:
                    print(f"[TURNKEYS_ENROLLED] {tk_res['enrolled_count']} single-use codes ({tk_res['kdf']}, TTL={tk_res['ttl_minutes']}m) -> {tk_res['store_file']}")
                    for c_idx, c_val in enumerate(tk_res['plaintext_codes'], start=1):
                        print(f"  TK-{c_idx:02d}: {c_val}")
                return 0

            if args.enroll_seal_signer:
                if not args.signing_key:
                    raise KernelPrivilegeError("SSH_PUBKEY_REQUIRED", "`--enroll-seal-signer` requires `--signing-key <path.pub>`.")
                enr_res = enroll_seal_signer(
                    signing_key=args.signing_key,
                    seal_signing=args.seal_signing or "required",
                    signature_storage=args.signature_storage or "local_config",
                    signer_principal=args.signer_principal or DEFAULT_SIGNER_PRINCIPAL,
                    allowed_signers=args.allowed_signers,
                    homunculus_root=fw_root,
                    memory_root=args.memory_root,
                )
                if args.json:
                    print(json.dumps(enr_res, indent=2))
                else:
                    print(
                        f"[SIGNER_ENROLLED] {enr_res['seal_signing']} ({enr_res['signature_storage']}) | "
                        f"Principal: {enr_res['signer_principal']} | Signed Existing: {len(enr_res['signed_existing_seals'])} -> {enr_res['policy_file']}"
                    )
                return 0

            if args.set_sudo_policy or args.seal_signing is not None:
                p_res = set_workstation_sudo_policy(
                    args.set_sudo_policy,
                    homunculus_root=fw_root,
                    enforced_roots=args.enforced_roots,
                    protect_builtin_ring1=True if args.protect_builtin_ring1 else None,
                    seal_signing=args.seal_signing,
                    signature_storage=args.signature_storage,
                    signing_key=args.signing_key,
                    allowed_signers=args.allowed_signers,
                    signer_principal=args.signer_principal,
                )
                print(json.dumps(p_res, indent=2) if args.json else f"[POLICY_LOCKED] {p_res['sudo_policy']} (seal_signing={p_res['seal_signing']}) -> {p_res['policy_file']}")
                return 0

            if args.sudo_unlock:
                u_res = sudo_unlock_files(fw_root, args.files or [], args.reason, remote_turnkey=args.remote_turnkey)
                if args.json:
                    print(json.dumps(u_res, indent=2))
                else:
                    print(
                        f"[SUDO_LEASE_ACTIVE] Policy: {u_res['policy']} | "
                        f"Leased Ring-0 Files ({len(u_res['leased_files'])}): {', '.join(u_res['leased_files'])}"
                    )
                return 0

            if args.sudo_seal:
                s_res = sudo_seal_kernel(fw_root, args.reason, remote_turnkey=args.remote_turnkey)
                if args.json:
                    print(json.dumps(s_res, indent=2))
                else:
                    print(
                        f"[SEALED] Ring-0 Kernel Seal (`{s_res['seal_digest'][:12]}`) | "
                        f"Ring-0 Sealed: {s_res['ring0_files_sealed']} | Ring-1 Locked: {s_res['ring1_files_locked']}"
                    )
                return 0

            if args.sudo_revoke:
                r_res = sudo_revoke_lease(fw_root)
                print(json.dumps(r_res, indent=2) if args.json else f"[REVOKED] Re-locked {r_res['relocked_files']} Ring-0 file(s).")
                return 0

            if args.unlock_scope or args.lock_scope:
                mod = str(args.unlock_scope or args.lock_scope)
                sc_res = set_scope_lock_state(fw_root, mod, lock=bool(args.lock_scope), remote_turnkey=args.remote_turnkey)
                if args.json:
                    print(json.dumps(sc_res, indent=2))
                else:
                    print(
                        f"[{sc_res['status']}] {sc_res['ring']} `{sc_res['scope']}` | "
                        f"Files Updated: {sc_res['files_updated']}"
                    )
                return 0
        except KernelPrivilegeError as exc:
            if args.json:
                print(json.dumps({"status": "FAIL", "code": exc.code, "detail": exc.detail}, indent=2))
            else:
                print(f"[{exc.code}] {exc.detail}", file=sys.stderr)
            return 2

    if args.sync_maps or args.map:
        py_files: list[Path] = []
        for sub in ("scripts", "skills", "addons"):
            sdir = fw_root / sub
            if sdir.is_dir():
                py_files.extend(sorted(sdir.rglob("*.py")))
        if args.sync_maps:
            results = [sync_script_navigation_map(p, write=True) for p in py_files]
            if args.json:
                print(json.dumps({"synced_scripts": len(results), "results": results}, indent=2))
            else:
                updated_cnt = sum(1 for r in results if r.get("updated"))
                print(f"[PASS] Synced {len(results)} script navigation maps ({updated_cnt} updated).")
            return 0
        query = args.map.strip()
        matched = [
            p
            for p in py_files
            if query.lower() == "all"
            or p.name.lower() == query.lower()
            or p.stem.lower() == query.lower()
            or query.replace("\\", "/") in p.as_posix()
        ]
        if not matched:
            cand = Path(query).expanduser().resolve()
            if cand.is_file():
                matched = [cand]
        if not matched:
            print(f"[FAIL] No Python script matching '{query}' found under {fw_root}", file=sys.stderr)
            return 1
        out_maps: list[dict[str, Any]] = []
        for p in matched:
            m_info = inspect_python_ast_and_map(p)
            if query.lower() != "all":
                m_info["contract"] = load_script_contract(fw_root, p)
                m_info["preflight_receipt"] = record_preflight_receipt(fw_root, p, args.memory_root)
            out_maps.append(m_info)
        if args.json:
            print(json.dumps(out_maps[0] if len(out_maps) == 1 else out_maps, indent=2))
        else:
            for m in out_maps:
                rel_m = os.path.relpath(m["file"], fw_root).replace("\\", "/")
                print(f"=== {rel_m} ({m['line_count']} lines | {len(m['symbols'])} symbols) ===")
                if m["cli_flags"]:
                    print("  CLI Flags : " + ", ".join(m["cli_flags"]))
                contract = m.get("contract") or {}
                if contract:
                    print("  [TIER1 Script Contract & Hub-Filtered 1-Hop Coupling (scripts/script_contracts.json)]:")
                    for mk in contract.get("must_keep_invariants", []):
                        print(f"    + Must-Keep : {mk}")
                    for rb in contract.get("retired_anti_patterns", []):
                        print(f"    - Never-Add : {rb}")
                    c_1hop = contract.get("coupled_functional_1hop", [])
                    c_data = contract.get("coupled_data_contracts", [])
                    r_tests = contract.get("required_tests", [])
                    if c_1hop:
                        print("    * Coupled 1-Hop Scripts : " + ", ".join(c_1hop))
                    if c_data:
                        print("    * Shared Data Contracts : " + ", ".join(c_data))
                    if r_tests:
                        print("    * Required Test Suites  : " + ", ".join(r_tests))
                pf_rec = m.get("preflight_receipt")
                if pf_rec:
                    print(
                        f"  [PREFLIGHT_RECEIPT_RECORDED] {pf_rec['script_rel_path']} | "
                        f"Blob SHA: {pf_rec['pre_edit_blob_sha256']} | Date: {pf_rec['session_date']}"
                    )
                for s in m["symbols"]:
                    print(f"  - {s['kind']} {s['name']} (#L{s['start_line']}-L{s['end_line']})")
        return 0

    if args.ensure_fresh and not args.init_config and not args.check:
        fresh_res = ensure_directory_fresh(
            workspace_dir=target_ws,
            homunculus_root=fw_root,
            memory_root_override=args.memory_root,
        )
        if args.json:
            print(json.dumps(fresh_res, indent=2))
        elif not args.quiet:
            print(
                f"[{fresh_res.get('status', 'OK')}] Directory Freshness Guard | "
                f"Synced: {fresh_res.get('synced', False)} | "
                f"Memory: {fresh_res.get('memory_root', 'none')}"
            )
        return 0

    if args.init_config:
        cfg_path = write_workspace_config(
            workspace_dir=target_ws,
            homunculus_root=fw_root,
            memory_mode=args.memory_mode,
            memory_dir=args.memory_dir,
        )
        if not args.json and not args.quiet:
            print(f"[OK] Wrote portable workspace config: {cfg_path.name} (memory_mode={args.memory_mode})")

    resolved = resolve_workspace_config(workspace_dir=target_ws, homunculus_root=fw_root)
    if args.simulate_os:
        sim_os = detect_os_tier(args.simulate_os)
        resolved["os"] = sim_os
        resolved["capabilities"] = probe_runtime_capabilities(sim_os["os_id"])

    if args.check or args.ensure_fresh:
        fresh_res = ensure_directory_fresh(
            workspace_dir=target_ws,
            homunculus_root=fw_root,
            memory_root_override=args.memory_root,
        )
        resolved["directory_freshness"] = fresh_res

    if args.check:
        required_dirs = ("rules", "skills", "adapters", "templates", "scripts", "tests")
        missing = [d for d in required_dirs if not (fw_root / d).is_dir()]
        if missing:
            print(f"[FAIL] Missing required Homunculus directories: {missing}", file=sys.stderr)
            return 2
        if sys.version_info < (3, 10):
            print("[FAIL] Python 3.10+ is required.", file=sys.stderr)
            return 2

    if args.json:
        print(json.dumps(resolved, indent=2))
    elif not args.quiet:
        os_meta = resolved["os"]
        cap = resolved["capabilities"]
        print(
            f"[PASS] Homunculus Path & Capability Resolver | "
            f"OS: {os_meta['os_label']} | "
            f"Deployment: {resolved['deployment_mode']} | "
            f"Memory: {resolved['memory_mode']} | "
            f"Visual Studio: SVG-Ready | "
            f"Sandbox: {cap['sandbox_isolation_backend']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
