"""Declarative compartment policy, compiled rule tables, and thread-safe context for Homunculus safety."""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from homunculus.text_utils import (
    ALLOWED_PLACEHOLDER_USERS,
    CLEANROOM_FORBIDDEN_SHA256,
    RE_POSIX_HOME,
    RE_WIN_USERS,
)

ZERO_OID = "0" * 40
MAX_FULL_SCAN_BYTES = 16 * 1024 * 1024
STREAM_WINDOW_BYTES = 4 * 1024 * 1024
STREAM_OVERLAP_BYTES = 4096  # Strictly 4-byte aligned for UTF-16 / UTF-32
ZIP_INSPECT_EXTS: tuple[str, ...] = (".xlsx", ".docx", ".3mf")
ZIP_TEXT_MEMBER_EXTS: tuple[str, ...] = (".xml", ".rels", ".model", ".txt", ".json", ".vml")
ZIP_MAX_ENTRIES = 2000
ZIP_MAX_UNCOMPRESSED_BYTES = 64 * 1024 * 1024
ZIP_MAX_COMPRESSION_RATIO = 100.0
ZIP_RATIO_MIN_BYTES = 64 * 1024
STEP_NUMERIC_ENTITY_RE = re.compile(r"^#\d+\s*=\s*[A-Z0-9_]+\([0-9.,E+\-\s#()*]*\);\s*$")

# Universal Forbidden Filenames (All Compartments)
UNIVERSAL_BAD_FILENAME_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("oauth_client_secret_file", re.compile(r"(^|/)client_secret[^/]*\.json$", re.IGNORECASE)),
    ("oauth_token_file", re.compile(r"(^|/)token_[^/]*\.json$", re.IGNORECASE)),
    ("ssh_key_file", re.compile(r"(^|/)id_(ed25519|rsa|ecdsa|dsa)([^/.]*)$", re.IGNORECASE)),
    ("private_key_ext", re.compile(r"\.(pem|key|p12|pfx|keystore)$", re.IGNORECASE)),
    ("dotenv_secret_file", re.compile(r"(^|/)\.env(\.(?!example$|template$|sample$)[^/]+)?$", re.IGNORECASE)),
    ("chrome_devtools_port_file", re.compile(r"(^|/)DevToolsActivePort$")),
)

# Universal Secret & Smuggling Content Patterns (All Compartments)
UNIVERSAL_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("google_oauth_client_secret", re.compile(r"GOCSPX-[A-Za-z0-9_-]{12,}")),
    ("google_oauth_refresh_token", re.compile(r"(?<![A-Za-z0-9])1//[0-9A-Za-z_-]{25,}")),
    ("google_oauth_access_token", re.compile(r"ya29\.[A-Za-z0-9._-]{25,}")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("json_refresh_or_client_secret", re.compile(r'"(?:refresh_token|client_secret)"\s*:\s*"[A-Za-z0-9._/-]{12,}"')),
    ("github_pat_token", re.compile(r"(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("gitlab_pat_token", re.compile(r"glpat-[A-Za-z0-9._-]{20,}")),
    ("npm_access_token", re.compile(r"\bnpm_[A-Za-z0-9]{24,}\b")),
    ("pypi_api_token", re.compile(r"pypi-AgEIcHlwaS5vcmc[A-Za-z0-9_-]{16,}")),
    ("api_secret_key", re.compile(r"(?<![A-Za-z0-9])sk-(?:proj-|ant-)?[A-Za-z0-9_-]{24,}")),
    ("aws_access_key", re.compile(r"(?<![A-Z0-9])AKIA[0-9A-Z]{16}(?![A-Z0-9])")),
    ("slack_token", re.compile(r"xox[baprs]-[0-9A-Za-z-]{16,}")),
    (
        "webhook_secret_url",
        re.compile(
            r"https://(?:hooks\.slack\.com/services/[A-Za-z0-9/_-]+|(?:discord\.com|discordapp\.com)/api/webhooks/\d+/[A-Za-z0-9._-]+)"
        ),
    ),
    ("pem_or_openssh_private_key", re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")),
    ("UNICODE_BIDI_OR_TAG_SMUGGLING", re.compile(r"[\u202a-\u202e\u2066-\u2069\U000e0000-\U000e007f]")),
)

RE_AFFILIATE_PARAM = re.compile(r"(?:\?|&|\b)(?:affp|dt_id|aff_id|affiliate_id)=[A-Za-z0-9_-]+", re.IGNORECASE)
RE_CANDIDATE_TOKENS = re.compile(r"[A-Za-z0-9._@=-]{6,64}")

BUILTIN_CONTENT_PREFILTER_RE = re.compile(
    "|".join(
        [
            *(f"(?:{rx.pattern})" for _rn, rx in UNIVERSAL_SECRET_PATTERNS),
            f"(?:{RE_POSIX_HOME.pattern})",
            f"(?i:{RE_WIN_USERS.pattern})",
            f"(?i:{RE_AFFILIATE_PARAM.pattern})",
        ]
    )
)

CLEANROOM_DEFAULT_BAD_FILENAMES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("voice_corpus_export", re.compile(r"(^|/)corpus_inbox/(?!README\.md$|\.gitkeep$).+", re.IGNORECASE)),
)

SELF_SCANNER_RELPATHS: frozenset[str] = frozenset(
    {
        "homunculus/safety/_boundary_engine.py",
        "homunculus/safety/policy.py",
        "homunculus/safety/scanner.py",
        "homunculus/safety/git_adapter.py",
        "homunculus/safety/portability.py",
    }
)


class BoundaryPolicy:
    """Explicit per-call compartment and rule policy (zero mutable module globals)."""

    def __init__(self) -> None:
        self.default_compartment: str = "cleanroom"
        self.compartments: dict[str, dict[str, Any]] = {}
        self.global_extra_content: list[tuple[str, re.Pattern[str]]] = []
        self.global_extra_filenames: list[tuple[str, re.Pattern[str]]] = []
        self.global_forbidden_hashes: set[str] = set()
        # Legacy flat config compatibility fields
        self.legacy_public_root: Path | None = None
        self.legacy_private_root: Path | None = None
        self.legacy_public_author: str = ""
        self.legacy_private_author: str = ""
        self.legacy_private_remote: str = ""
        # Per-policy memo caches (scoped strictly to this call context)
        self._comp_hashes_cache: dict[str, frozenset[str]] = {}
        self._clean_tokens_by_comp: dict[str, set[str]] = {}

    def classify_compartment(self, repo_root: Path, override: str | None = None) -> str:
        if override:
            return override.strip().lower()
        resolved = repo_root.resolve()

        best_match: tuple[int, str] | None = None
        for comp_name, comp_cfg in self.compartments.items():
            for rpath in comp_cfg.get("root_paths", []):
                if resolved == rpath or rpath in resolved.parents:
                    depth = len(rpath.parts)
                    if best_match is None or depth > best_match[0]:
                        best_match = (depth, comp_name)
        if best_match is not None:
            return best_match[1]

        if self.legacy_public_root is not None:
            if resolved == (self.legacy_public_root / "Homunculus"):
                return "homunculus"
            if resolved.parent == self.legacy_public_root or self.legacy_public_root in resolved.parents:
                return "alchemical"
        if self.legacy_private_root is not None:
            if resolved == self.legacy_private_root or self.legacy_private_root in resolved.parents:
                return "engineering"

        if (resolved / "HOMUNCULUS_START_HERE.md").is_file():
            return "homunculus"
        return self.default_compartment

    def active_filename_rules(self, compartment: str) -> list[tuple[str, re.Pattern[str]]]:
        rules = list(UNIVERSAL_BAD_FILENAME_PATTERNS) + list(self.global_extra_filenames)
        comp_cfg = self.compartments.get(compartment, {})
        rules.extend(comp_cfg.get("extra_filename_patterns", []))
        if compartment in ("homunculus", "cleanroom"):
            rules.extend(CLEANROOM_DEFAULT_BAD_FILENAMES)
        return rules

    def active_content_rules(self, compartment: str) -> list[tuple[str, re.Pattern[str]]]:
        rules = list(UNIVERSAL_SECRET_PATTERNS) + list(self.global_extra_content)
        comp_cfg = self.compartments.get(compartment, {})
        rules.extend(comp_cfg.get("extra_content_patterns", []))
        return rules

    def extra_content_rules(self, compartment: str) -> list[tuple[str, re.Pattern[str]]]:
        extra = list(self.global_extra_content)
        comp_cfg = self.compartments.get(compartment, {})
        extra.extend(comp_cfg.get("extra_content_patterns", []))
        return extra

    def should_block_os_user_paths(self, compartment: str) -> bool:
        if compartment in self.compartments:
            return bool(self.compartments[compartment].get("block_os_user_paths", False))
        return compartment in ("public", "cleanroom", "homunculus", "alchemical")

    def should_block_affiliate_params(self, compartment: str) -> bool:
        if compartment in self.compartments:
            return bool(self.compartments[compartment].get("block_affiliate_params", False))
        return compartment in ("cleanroom", "homunculus")

    def active_forbidden_hashes(self, compartment: str) -> frozenset[str]:
        cached = self._comp_hashes_cache.get(compartment)
        if cached is not None:
            return cached
        hashes = set(self.global_forbidden_hashes)
        if compartment in self.compartments:
            hashes.update(self.compartments[compartment].get("forbidden_hashes", set()))
        if compartment in ("cleanroom", "homunculus"):
            hashes.update(CLEANROOM_FORBIDDEN_SHA256)
        res = frozenset(hashes)
        self._comp_hashes_cache[compartment] = res
        return res

    def clean_tokens_for(self, compartment: str) -> set[str]:
        bucket = self._clean_tokens_by_comp.setdefault(compartment, set())
        if len(bucket) > 65536:
            bucket.clear()
        return bucket


def load_boundary_policy(
    config_path: str | Path | None = None,
    repo_root: Path | None = None,
) -> BoundaryPolicy:
    """Build a fresh BoundaryPolicy from --config, HOMUNCULUS_BOUNDARY_CONFIG, or .homunculus.json."""
    policy = BoundaryPolicy()
    cfg_file = config_path or os.environ.get("HOMUNCULUS_BOUNDARY_CONFIG", "").strip()
    if not cfg_file and repo_root is not None:
        for directory in (repo_root, *repo_root.parents):
            candidate = directory / ".homunculus.json"
            if candidate.is_file():
                try:
                    raw_ws = json.loads(candidate.read_text(encoding="utf-8"))
                    fw = raw_ws.get("compartment_firewall", {})
                    if isinstance(fw, dict):
                        for tok in fw.get("forbidden_tokens", []):
                            if str(tok).strip():
                                policy.global_forbidden_hashes.add(
                                    hashlib.sha256(str(tok).strip().lower().encode("utf-8")).hexdigest()
                                )
                        if fw.get("safety_config_path"):
                            cfg_file = str((directory / str(fw["safety_config_path"])).resolve())
                except (OSError, json.JSONDecodeError):
                    pass
                break

    if not cfg_file:
        return policy

    p = Path(cfg_file).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Boundary config file not found: {p}")

    data: dict[str, Any] = json.loads(p.read_text(encoding="utf-8"))
    if "default_compartment" in data:
        policy.default_compartment = str(data["default_compartment"]).strip().lower()

    if "alchemical_root" in data or "public_root" in data:
        raw_pub = data.get("public_root") or data.get("alchemical_root")
        policy.legacy_public_root = Path(str(raw_pub)).expanduser().resolve()
    if "engineering_root" in data or "private_root" in data:
        raw_priv = data.get("private_root") or data.get("engineering_root")
        policy.legacy_private_root = Path(str(raw_priv)).expanduser().resolve()
    if "alchemical_author_email" in data or "public_author_email" in data:
        policy.legacy_public_author = str(data.get("public_author_email") or data.get("alchemical_author_email"))
    if "engineering_author_email" in data or "private_author_email" in data:
        policy.legacy_private_author = str(data.get("private_author_email") or data.get("engineering_author_email"))
    if "engineering_remote_url" in data or "private_remote_url" in data:
        policy.legacy_private_remote = str(data.get("private_remote_url") or data.get("engineering_remote_url"))

    for item in data.get("extra_content_patterns", []):
        if isinstance(item, dict) and "name" in item and "pattern" in item:
            policy.global_extra_content.append(
                (str(item["name"]), re.compile(str(item["pattern"]), re.IGNORECASE))
            )
    for item in data.get("extra_filename_patterns", []):
        if isinstance(item, dict) and "name" in item and "pattern" in item:
            policy.global_extra_filenames.append(
                (str(item["name"]), re.compile(str(item["pattern"]), re.IGNORECASE))
            )
    for tok in data.get("forbidden_tokens", []):
        if str(tok).strip():
            policy.global_forbidden_hashes.add(
                hashlib.sha256(str(tok).strip().lower().encode("utf-8")).hexdigest()
            )

    comps = data.get("compartments", {})
    if isinstance(comps, dict):
        for comp_name, comp_cfg in comps.items():
            if not isinstance(comp_cfg, dict):
                continue
            key = str(comp_name).strip().lower()
            c_patterns: list[tuple[str, re.Pattern[str]]] = []
            for item in comp_cfg.get("extra_content_patterns", []):
                if isinstance(item, dict) and "name" in item and "pattern" in item:
                    c_patterns.append((str(item["name"]), re.compile(str(item["pattern"]), re.IGNORECASE)))
            f_patterns: list[tuple[str, re.Pattern[str]]] = []
            for item in comp_cfg.get("extra_filename_patterns", []):
                if isinstance(item, dict) and "name" in item and "pattern" in item:
                    f_patterns.append((str(item["name"]), re.compile(str(item["pattern"]), re.IGNORECASE)))
            tok_hashes = {
                hashlib.sha256(str(t).strip().lower().encode("utf-8")).hexdigest()
                for t in comp_cfg.get("forbidden_tokens", [])
                if str(t).strip()
            }
            roots = [
                Path(str(r)).expanduser().resolve()
                for r in comp_cfg.get("root_paths", [])
                if str(r).strip()
            ]
            policy.compartments[key] = {
                "root_paths": roots,
                "expected_author_email": str(comp_cfg.get("expected_author_email", "")).strip(),
                "expected_remote_url": str(comp_cfg.get("expected_remote_url", "")).strip(),
                "expected_remote_url_template": str(comp_cfg.get("expected_remote_url_template", "")).strip(),
                "push_locked": bool(comp_cfg.get("push_locked", False)),
                "block_os_user_paths": bool(
                    comp_cfg.get("block_os_user_paths", key in ("public", "cleanroom", "homunculus", "alchemical"))
                ),
                "block_affiliate_params": bool(
                    comp_cfg.get("block_affiliate_params", key in ("cleanroom", "homunculus"))
                ),
                "extra_content_patterns": c_patterns,
                "extra_filename_patterns": f_patterns,
                "forbidden_hashes": tok_hashes,
            }
    return policy


__all__ = [
    "ALLOWED_PLACEHOLDER_USERS",
    "BUILTIN_CONTENT_PREFILTER_RE",
    "BoundaryPolicy",
    "CLEANROOM_DEFAULT_BAD_FILENAMES",
    "CLEANROOM_FORBIDDEN_SHA256",
    "MAX_FULL_SCAN_BYTES",
    "RE_AFFILIATE_PARAM",
    "RE_CANDIDATE_TOKENS",
    "RE_POSIX_HOME",
    "RE_WIN_USERS",
    "SELF_SCANNER_RELPATHS",
    "STEP_NUMERIC_ENTITY_RE",
    "STREAM_OVERLAP_BYTES",
    "STREAM_WINDOW_BYTES",
    "UNIVERSAL_BAD_FILENAME_PATTERNS",
    "UNIVERSAL_SECRET_PATTERNS",
    "ZERO_OID",
    "ZIP_INSPECT_EXTS",
    "ZIP_MAX_COMPRESSION_RATIO",
    "ZIP_MAX_ENTRIES",
    "ZIP_MAX_UNCOMPRESSED_BYTES",
    "ZIP_RATIO_MIN_BYTES",
    "ZIP_TEXT_MEMBER_EXTS",
    "load_boundary_policy",
]
