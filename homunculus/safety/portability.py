"""Zero-PII, zero-pip, clean-room cross-OS portability auditor for Homunculus v2."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

from homunculus.ast_utils import inspect_python_ast_and_map
from homunculus.text_utils import (
    ALLOWED_PLACEHOLDER_USERS,
    CLEANROOM_FORBIDDEN_SHA256 as FORBIDDEN_TOKEN_SHA256,
    RE_POSIX_HOME,
    RE_WIN_USERS,
    decode_file_text,
)

RE_AFFILIATE_PARAM = re.compile(r"(?:\?|&|\b)(?:affp|dt_id|aff_id|affiliate_id)=[A-Za-z0-9_-]+", re.IGNORECASE)

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("PRIVATE_KEY_HEADER", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("GOOGLE_API_KEY", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("GOOGLE_OAUTH_SECRET", re.compile(r"\bGOCSPX-[0-9A-Za-z_-]{20,}\b")),
    ("GOOGLE_ACCESS_TOKEN", re.compile(r"\bya29\.[0-9A-Za-z_-]{20,}\b")),
    ("GITHUB_PAT_TOKEN", re.compile(r"\b(?:gh[pousr]_[0-9A-Za-z]{36,}|github_pat_[0-9A-Za-z_]{40,})\b")),
    ("API_BEARER_KEY", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{24,}\b")),
)

RE_CANDIDATE_TOKENS = re.compile(r"[A-Za-z0-9._@=-]{6,64}")

_LINE_PATTERNS_PREFILTER = re.compile(
    "|".join(
        [
            f"(?:{RE_POSIX_HOME.pattern})",
            f"(?i:{RE_WIN_USERS.pattern})",
            f"(?i:{RE_AFFILIATE_PARAM.pattern})",
            *(f"(?:{pat.pattern})" for _rid, pat in SECRET_PATTERNS),
        ]
    )
)
_TOKEN_SHA256_CACHE: dict[str, str] = {}

SKIP_DIRS: frozenset[str] = frozenset(
    {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "scratch", "sandbox_runs"}
)
_EPHEMERAL_CACHE_FILENAMES: frozenset[str] = frozenset(
    {
        "ast_map_cache.json",
        "homunculus_tree_stamp.json",
        "preflight_state.json",
        "sudo_lease.json",
        "ring1_lease.json",
    }
)
_SELF_PORT_RELPATHS: frozenset[str] = frozenset(
    {
        "homunculus/safety/portability.py",
        "homunculus/safety/policy.py",
        "homunculus/safety/git_adapter.py",
        "homunculus/safety/_boundary_engine.py",
    }
)


def _is_gitignored_ephemeral_cache_file(rel_parts: tuple[str, ...]) -> bool:
    """Skip only Homunculus's explicit gitignored runtime `.cache/` JSON/lock files."""
    if ".cache" not in rel_parts:
        return False
    fname = rel_parts[-1]
    return fname in _EPHEMERAL_CACHE_FILENAMES or fname.endswith(
        ("_scoring_vectors.json", "_context_fabric.json", ".lock")
    )


def _sha256_cached(tok: str) -> str:
    digest = _TOKEN_SHA256_CACHE.get(tok)
    if digest is None:
        if len(_TOKEN_SHA256_CACHE) > 65536:
            _TOKEN_SHA256_CACHE.clear()
        digest = hashlib.sha256(tok.encode("utf-8")).hexdigest()
        _TOKEN_SHA256_CACHE[tok] = digest
    return digest


def _check_cleanroom_hashes(line: str, clean_tokens: set[str] | None = None) -> str | None:
    for match in RE_CANDIDATE_TOKENS.finditer(line):
        raw_tok = match.group(0).strip(".,:;()[]{}<>\"'")
        low_tok = raw_tok.lower()
        if clean_tokens is not None and low_tok in clean_tokens:
            continue
        if _sha256_cached(low_tok) in FORBIDDEN_TOKEN_SHA256:
            return low_tok
        if clean_tokens is not None:
            clean_tokens.add(low_tok)
    return None


def _audit_python_stdlib_only(
    file_path: Path, rel_path: str, text: str, local_modules: set[str]
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    info = inspect_python_ast_and_map(file_path, local_modules=local_modules, source_text=text)
    if info["syntax_error"] is not None:
        err = info["syntax_error"]
        findings.append(
            {
                "rule": "PYTHON_SYNTAX_ERROR",
                "file": rel_path,
                "line": err["line"],
                "detail": f"SyntaxError: {err['msg']}",
            }
        )
        return findings

    for imp in info["non_stdlib_imports"]:
        findings.append(
            {
                "rule": "NON_STDLIB_PIP_IMPORT",
                "file": rel_path,
                "line": imp["line"],
                "detail": f"External third-party import '{imp['stmt']}' violates zero-pip portability.",
            }
        )
    return findings


def _walk_pruned_files(repo_root: Path) -> list[Path]:
    """Walk repo_root with pruned os.walk (skipping .git, __pycache__, venv, etc.)."""
    out: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(str(repo_root), followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        base = Path(dirpath)
        for fn in sorted(filenames):
            if fn in SKIP_DIRS:
                continue
            out.append(base / fn)
    return out


def audit_repository(
    repo_root: str | Path, extra_forbidden_tokens: list[str] | None = None
) -> dict[str, Any]:
    """Scan all files inside repo_root for portability, clean-room, and secret violations."""
    repo_root = Path(repo_root).expanduser().resolve()
    findings: list[dict[str, Any]] = []
    files_scanned = 0

    extra_hashes = {
        hashlib.sha256(tok.strip().lower().encode("utf-8")).hexdigest()
        for tok in (extra_forbidden_tokens or [])
        if tok.strip()
    }
    clean_tokens_builtin: set[str] = set()
    clean_tokens_extra: set[str] = set()

    all_files = _walk_pruned_files(repo_root)

    # Collect local Python module and package names inside the repository for import checks
    local_py_modules: set[str] = {"scripts", "skills", "adapters", "tests"}
    for fp in all_files:
        if fp.suffix == ".py":
            rel_parts = fp.relative_to(repo_root).parts
            local_py_modules.add(fp.stem)
            if fp.name == "__init__.py" and len(rel_parts) >= 2:
                local_py_modules.update(rel_parts[:-1])

    for path in all_files:
        rel_parts = path.relative_to(repo_root).parts
        if _is_gitignored_ephemeral_cache_file(rel_parts):
            continue
        if not path.is_file():
            continue

        rel_str = path.relative_to(repo_root).as_posix()
        files_scanned += 1

        if "corpus_inbox" in rel_parts and path.name not in ("README.md", ".gitkeep"):
            findings.append(
                {
                    "rule": "NON_TEMPLATE_VOICE_CORPUS",
                    "file": rel_str,
                    "line": 1,
                    "detail": f"Personal corpus artifact '{path.name}' inside corpus_inbox/ is forbidden.",
                }
            )

        lower_name = path.name.lower()
        if (
            lower_name.startswith("client_secret")
            or lower_name.endswith((".pem", ".key", ".p12", ".pfx"))
            or lower_name in ("id_rsa", "id_ed25519", "credentials.json", "token.json")
        ):
            findings.append(
                {
                    "rule": "FORBIDDEN_CREDENTIAL_FILE",
                    "file": rel_str,
                    "line": 1,
                    "detail": f"Credential/key filename '{path.name}' is forbidden in Homunculus.",
                }
            )

        try:
            raw_bytes = path.read_bytes()
        except OSError as exc:
            findings.append(
                {
                    "rule": "FILE_READ_ERROR",
                    "file": rel_str,
                    "line": 1,
                    "detail": f"Failed to read file: {exc}",
                }
            )
            continue

        text = decode_file_text(raw_bytes)

        has_builtin_hash_hit = False
        has_extra_hash_hit = False
        unique_raw = {tok.strip(".,:;()[]{}<>\"'").lower() for tok in RE_CANDIDATE_TOKENS.findall(text)}
        for low_tok in unique_raw - clean_tokens_builtin:
            if _sha256_cached(low_tok) in FORBIDDEN_TOKEN_SHA256:
                has_builtin_hash_hit = True
                break
            clean_tokens_builtin.add(low_tok)
        if extra_hashes:
            for low_tok in unique_raw - clean_tokens_extra:
                if _sha256_cached(low_tok) in extra_hashes:
                    has_extra_hash_hit = True
                    break
                clean_tokens_extra.add(low_tok)
        has_regex_hit = _LINE_PATTERNS_PREFILTER.search(text) is not None

        if has_builtin_hash_hit or has_extra_hash_hit or has_regex_hit:
            is_self_port = rel_str in _SELF_PORT_RELPATHS
            for lineno, line in enumerate(text.splitlines(), start=1):
                if has_builtin_hash_hit:
                    hit_token = _check_cleanroom_hashes(line, clean_tokens=clean_tokens_builtin)
                    if hit_token is not None:
                        findings.append(
                            {
                                "rule": "CLEANROOM_FORBIDDEN_IDENTIFIER",
                                "file": rel_str,
                                "line": lineno,
                                "detail": f"Forbidden upstream/entity identifier matched clean-room blocklist: '{hit_token}'",
                            }
                        )

                if has_extra_hash_hit:
                    for match in RE_CANDIDATE_TOKENS.finditer(line):
                        cand = match.group(0).strip(".,:;()[]{}<>\"'").lower()
                        if cand not in clean_tokens_extra and _sha256_cached(cand) in extra_hashes:
                            findings.append(
                                {
                                    "rule": "CUSTOM_FORBIDDEN_IDENTIFIER",
                                    "file": rel_str,
                                    "line": lineno,
                                    "detail": f"Custom forbidden identifier matched: '{cand}'",
                                }
                            )

                if not has_regex_hit:
                    continue

                for m_posix in RE_POSIX_HOME.finditer(line):
                    username = m_posix.group(1)
                    if username.lower() not in ALLOWED_PLACEHOLDER_USERS:
                        findings.append(
                            {
                                "rule": "HARDCODED_OS_USER_PATH",
                                "file": rel_str,
                                "line": lineno,
                                "detail": f"Hardcoded POSIX user path '{m_posix.group(0)}' violates cross-OS portability.",
                            }
                        )

                for m_win in RE_WIN_USERS.finditer(line):
                    username = m_win.group(1)
                    if username.lower() not in ALLOWED_PLACEHOLDER_USERS:
                        findings.append(
                            {
                                "rule": "HARDCODED_OS_USER_PATH",
                                "file": rel_str,
                                "line": lineno,
                                "detail": f"Hardcoded Windows user path '{m_win.group(0)}' violates cross-OS portability.",
                            }
                        )

                m_aff = RE_AFFILIATE_PARAM.search(line)
                if m_aff and not is_self_port:
                    findings.append(
                        {
                            "rule": "FORBIDDEN_AFFILIATE_PARAMETER",
                            "file": rel_str,
                            "line": lineno,
                            "detail": f"Affiliate tracking parameter '{m_aff.group(0)}' is forbidden in Homunculus.",
                        }
                    )

                if not is_self_port:
                    for rule_id, pat in SECRET_PATTERNS:
                        if pat.search(line):
                            findings.append(
                                {
                                    "rule": rule_id,
                                    "file": rel_str,
                                    "line": lineno,
                                    "detail": f"Secret/credential pattern '{rule_id}' detected.",
                                }
                            )

        if path.suffix == ".py":
            findings.extend(_audit_python_stdlib_only(path, rel_str, text, local_py_modules))

    return {
        "repo_root": str(repo_root),
        "files_scanned": files_scanned,
        "violation_count": len(findings),
        "status": "PASS" if not findings else "FAIL",
        "passed": not findings,
        "exit_code": 0 if not findings else 1,
        "violations": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Homunculus Clean-Room, Zero-PII & Cross-OS Portability Auditor."
    )
    parser.add_argument(
        "--repo",
        "--root",
        "--repo-root",
        dest="repo",
        default=str(Path(__file__).resolve().parent.parent),
        help="Target repository directory to audit (default: Homunculus root).",
    )
    parser.add_argument(
        "--forbid-token",
        action="append",
        default=[],
        help="Additional custom identifier token to block (may be specified multiple times).",
    )
    parser.add_argument("--json", action="store_true", help="Output audit report as JSON.")
    args = parser.parse_args(argv)

    repo_root = Path(args.repo).expanduser().resolve()
    if not repo_root.is_dir():
        print(f"[FAIL] Repository path does not exist: {repo_root}", file=sys.stderr)
        return 2

    report = audit_repository(repo_root, extra_forbidden_tokens=args.forbid_token)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        if report["status"] == "PASS":
            print(
                f"[PASS] Homunculus Clean-Room & Portability Gate | "
                f"Files Scanned: {report['files_scanned']} | Violations: 0"
            )
        else:
            print(
                f"[FAIL] Homunculus Clean-Room & Portability Gate | "
                f"Files Scanned: {report['files_scanned']} | Violations: {report['violation_count']}",
                file=sys.stderr,
            )
            for v in report["violations"]:
                print(f"  - [{v['rule']}] {v['file']}:{v['line']} -> {v['detail']}", file=sys.stderr)

    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
