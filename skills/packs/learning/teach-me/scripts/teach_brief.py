#!/usr/bin/env python3
"""
Homunculus Universal Engineering & Technical Learning Engine (teach_brief.py).

Governed by: 1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed
Requires ONLY Python 3.10+ standard library (zero third-party pip packages).

Manages the lifecycle of multi-domain `Brief+` engineering study briefs
(mechanical/CAD, electrical/PCBs/motors/drivers, firmware/MCUs/Klipper,
structured cabling/RF, and software systems) inside the non-consumed
`<study_briefs_root>/` directory adjacent to `<memory_root>/`:
  1. --init-brief   : Scaffold a context-tailored `Brief+` Markdown file in
                      `<study_briefs_root>/<project_or_general>/`.
  2. --context-seed : Pull a multi-lens radar seed (`MEMORY_SDK_V1` `memory_gateway.py`)
                      plus deterministic complexity routing for `/teach-me` dispatch.
  3. --verify       : Enforce `Brief+` structural invariants (ensuring Section 3–4
                      Active Context Overlaps remain outside `FIRST-PRINCIPLES-THEORY`),
                      run `verify_claims.py` against authoritative `--sources`,
                      persist `model_tier` / `brief_depth`, and stamp `VRF-<12hex>`.
  4. --list         : Read-only listing of study briefs in `<study_briefs_root>/`
                      (`0` `<memory_root>/Directory/` side effects).
  5. --promote      : Promote a depth-verified (`0` unbacked claims, `0` open `[TBD]`s)
                      brief transactionally into `<memory_root>/` via `memory_gateway.py`
                      (`project-extension`, `project-doc`, `lessons-learned`, `playbook`,
                      or `standards`).

=== DEVELOPER & AI NAVIGATION MAP ===
  Owning Module : `teach-me` (`skills/teach-me/SKILL.md`)
  Callers       : Throw-away `teach-me` subagents, `test_teach_me.py`, `test_core_skills.py`
  Callees       : `homunculus_paths.py` (`resolve_workspace_config`, `enforce_kernel_seal`), `memory_gateway.py` (`get_context_pack`, `promote_document`), `verify_claims.py` (`verify_target_inprocess` / `--json` subprocess)
  Contract      : `scripts/script_contracts.json` [`teach_brief.py`]
  CLI Flags     : --workspace, --memory-root, --briefs-root, --init-brief, --subject, --impact-on, --query, --slug, --domain, --project, --entity, --compartment, --out, --rename-clean, --verify, --auto-slug, --require-depth, --model-tier, --force-model-tier, --classify-complexity, --context-seed, --routing-only, --thread-context, --redact-query, --attest-subagent, --brief, --sources, --fail-on-tbd, --strict-provenance, --list, --promote, --ack-external-refs, --target, --name, --json
  Symbol Index  (jump directly via read_file StartLine/EndLine):
    - def _strip_parentheticals (#L219-L223)         | def _normalize_engineering_symbols (#L226-L235)
    - def _tokenize_for_slug (#L238-L258)            | def _dedupe_project_tokens (#L261-L278)
    - def _pack_tokens (#L281-L334)                  | def build_brief_slug (#L337-L373)
    - def build_concise_phrase (#L376-L396)          | def format_brief_display_name (#L399-L409)
    - def _canonicalize_model_tier (#L470-L485)      | def format_model_tier_badge (#L488-L503)
    - def classify_query_complexity (#L506-L601)     | def _parse_yaml_string_list (#L666-L691)
    - def _scan_memory_project_catalog (#L694-L733)  | def _word_phrase_pattern (#L736-L740)
    - def resolve_cold_start_project (#L743-L986)    | def _load_thread_context_text (#L989-L1000)
    - def _write_private_seed_pack (#L1003-L1021)    | def build_context_seed (#L1024-L1227)
    - def build_chat_rails (#L1230-L1261)            | def build_chat_card_template (#L1264-L1292)
    - def resolve_roots (#L1295-L1324)               | def ensure_briefs_root_readme (#L1327-L1331)
    - def _extract_frontmatter_meta (#L1334-L1337)   | def _upsert_frontmatter_key (#L1340-L1355)
    - def init_brief (#L1358-L1474)                  | def _normalize_unit_token (#L1524-L1530)
    - def _extract_external_references (#L1533-L1546) | def _iter_non_quarantined_source_lines (#L1549-L1585)
    - def _check_anti_negative_hallucination (#L1588-L1699) | def verify_brief_structure (#L1702-L1845)
    - def verify_and_stamp_brief (#L1848-L2076)      | def rename_brief_clean (#L2079-L2109)
    - def list_briefs (#L2112-L2141)                 | def _rewrite_promoted_callout_banner (#L2144-L2158)
    - def _sanitize_external_science_from_field (#L2161-L2177) | def _extract_brief_lesson_and_playbook_fields (#L2180-L2226)
    - def promote_brief (#L2229-L2384)               | def _collect_sensitive_vocab (#L2387-L2408)
    - def redact_external_query (#L2411-L2450)       | def _resolve_subagent_transcript (#L2453-L2481)
    - def _strip_unquoted_stderr_redirects_and_find_hazard (#L2484-L2546) | def _is_sanctioned_subagent_shell_cmd (#L2549-L2588)
    - def attest_subagent_execution (#L2591-L2829)   | def _dedupe_cli_unbacked_claims (#L2832-L2845)
    - def main (#L2848-L3267)
=== END NAVIGATION MAP ===
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from typing import Any

_RAW_FILE = globals().get("__file__", "")
if not _RAW_FILE or any(a in ("-c", "-") for a in getattr(sys, "orig_argv", [])[1:4]):
    raise SystemExit(
        "[ANTI-SNOOP GATE — BLOCKED] Executing or importing teach_brief.py via `python3 -c`, stdin, or exec() "
        "is prohibited. Run `teach_brief.py` directly via CLI."
    )
_raw_s = _RAW_FILE.replace("\\", "/")
if not _raw_s.startswith("/") and not (len(_raw_s) > 2 and _raw_s[1:3] == ":/"):
    _raw_s = os.getcwd().replace("\\", "/").rstrip("/") + "/" + _raw_s
_boot_prefix = "/" if _raw_s.startswith("/") else ""
_boot_parts: list[str] = []
for _seg in _raw_s.split("/"):
    if _seg in ("", "."):
        continue
    if _seg == "..":
        if _boot_parts:
            _boot_parts.pop()
        continue
    _boot_parts.append(_seg)
    for _ in range(16):
        try:
            _lnk = os.readlink(_boot_prefix + "/".join(_boot_parts)).replace("\\", "/")
        except OSError:
            break
        if _lnk.startswith("//?/"):
            _lnk = _lnk[4:]
        _lnk_is_abs = _lnk.startswith("/") or (len(_lnk) > 2 and _lnk[1:3] == ":/")
        _raw_t = _lnk if _lnk_is_abs else (_boot_prefix + "/".join(_boot_parts[:-1]) + "/" + _lnk)
        _boot_prefix = "/" if _raw_t.startswith("/") else ""
        _boot_parts = []
        for _ts in _raw_t.split("/"):
            if _ts == "..":
                if _boot_parts:
                    _boot_parts.pop()
            elif _ts not in ("", "."):
                _boot_parts.append(_ts)
SCRIPT_DIR = Path(_boot_prefix + "/".join(_boot_parts[:-1]))
HOMUNCULUS_ROOT = next(
    (p for p in SCRIPT_DIR.parents if (p / "homunculus" / "__init__.py").is_file()),
    SCRIPT_DIR.parent.parent.parent,
)
for _p in (str(SCRIPT_DIR), str(HOMUNCULUS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from homunculus import _compat_gateway as memory_gateway  # noqa: E402
from homunculus import _compat_paths as homunculus_paths  # noqa: E402
from homunculus._shell import ensure_utf8_stdio, path_basename, split_shell_tokens  # noqa: E402

_norm_slash_path = homunculus_paths.norm_slash_path
homunculus_paths.enforce_anti_snoop_gate("teach_brief.py", _RAW_FILE, __name__, str(HOMUNCULUS_ROOT))

VALID_DOMAINS = ("mechanical", "electrical", "firmware", "cabling", "software", "hybrid")
VALID_COMPARTMENTS = ("", "private", "engineering", "public", "org", "cleanroom", "client")
VALID_PROMOTE_TARGETS = (
    "project_extension",
    "project_doc",
    "lessons_learned",
    "playbook",
    "standards",
)
_GATEWAY_TARGET_MAP: dict[str, str] = {
    "project_extension": "project-extension",
    "project_doc": "project-doc",
    "lessons_learned": "lessons-learned",
    "playbook": "playbook",
    "standards": "standards",
}

REQUIRED_SECTIONS = (
    "## 1. Core Mental Model",
    "## 2. Relational Impact Vector",
    "## 3. Active Engineering Context Overlaps",
    "## 4. Actionable Engineering Guardrails",
)

UNPROMOTED_CALLOUT_BANNER = (
    "> [!NOTE]\n"
    "> **Non-Consumed Study Brief (status: UNPROMOTED_STUDY_BRIEF)**\n"
    "> Stored in study_briefs/ adjacent to memory/. This brief is quarantined from automatic memory indexing and truth-oracle source whitelists until explicitly promoted."
)

PROMOTED_CALLOUT_BANNER = (
    "> [!NOTE]\n"
    "> **Promoted Engineering Brief (status: PROMOTED_ENGINEERING_BRIEF)**\n"
    "> Verified and promoted into memory/ with zero unbacked claims and zero open abstention markers."
)

STUDY_BRIEFS_README = """# 🧭 Homunculus Study Briefs (`Non-Consumed Learning Quarantine`)

> [!IMPORTANT]
> **Three-Layer Anti-Consumption Firewall (`1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed`)**
> Files inside `study_briefs/` are **unpromoted on-the-fly engineering learning briefs (`Brief+`)** generated by `skills/teach-me/`:
> 1. **Excluded from Automatic Memory Sync**: `sync_memory.py` never scans or indexes `study_briefs/`.
> 2. **Excluded from Background IDE Context**: Listed in `.cursorignore`, `.claudeignore`, and `.geminiignore` so active coding/engineering windows stay clean.
> 3. **Excluded from Truth-Oracle Source Whitelists**: `verify_claims.py` rejects `study_briefs/` files as `--sources` (`STUDY_BRIEF_SOURCE_REJECTED`) until explicitly promoted into `memory/` via `teach_brief.py --promote`.
"""


SLUG_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "about",
        "how",
        "what",
        "why",
        "when",
        "where",
        "this",
        "that",
        "these",
        "those",
        "is",
        "are",
        "was",
        "were",
        "be",
        "being",
        "been",
        "do",
        "does",
        "did",
        "of",
        "for",
        "in",
        "into",
        "on",
        "onto",
        "to",
        "with",
        "by",
        "from",
        "at",
        "as",
        "and",
        "or",
        "vs",
        "versus",
        "via",
        "its",
        "their",
        "our",
        "your",
        "my",
        "impact",
        "impacts",
        "impacting",
    }
)


def _strip_parentheticals(text: str) -> str:
    """Remove (...) and [...] asides unless stripping leaves the phrase empty."""
    stripped = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", text)
    stripped = re.sub(r"\s+", " ", stripped).strip(" -—–:;,/")
    return stripped if stripped else text.strip()


def _normalize_engineering_symbols(text: str) -> str:
    out = (
        text.replace("Ω", "Ohm")
        .replace("Ω", "Ohm")
        .replace("μ", "u")
        .replace("µ", "u")
        .replace("Ø", "Dia")
        .replace("ø", "Dia")
    )
    return re.sub(r"(?<=[A-Za-z0-9])\+", "Plus", out)


def _tokenize_for_slug(text: str, keep_stopwords: bool = False) -> list[str]:
    """Extract clean engineering tokens while preserving internal hyphens (e.g., teach-me, DC-DC)."""
    base = _normalize_engineering_symbols(_strip_parentheticals(text))
    raw_tokens = re.findall(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", base)
    if not raw_tokens:
        raw_tokens = re.findall(
            r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*",
            _normalize_engineering_symbols(text),
        )
    if keep_stopwords:
        return raw_tokens

    filtered = [
        tok
        for tok in raw_tokens
        if (len(tok) >= 2 and tok.isupper())
        or any(ch.isdigit() for ch in tok)
        or "-" in tok
        or tok.lower() not in SLUG_STOPWORDS
    ]
    return filtered if filtered else raw_tokens


def _dedupe_project_tokens(tokens: list[str], project: str) -> list[str]:
    """Drop redundant contiguous project-name tokens when file already sits under <project>/."""
    if not project or project.strip().lower() == "general" or not tokens:
        return tokens
    proj_toks = [t.lower() for t in re.findall(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", project)]
    if not proj_toks:
        return tokens
    plen = len(proj_toks)
    out: list[str] = []
    idx = 0
    while idx < len(tokens):
        window = [t.lower() for t in tokens[idx : idx + plen]]
        if window == proj_toks:
            idx += plen
        else:
            out.append(tokens[idx])
            idx += 1
    return out if out else tokens


def _pack_tokens(tokens: list[str], max_chars: int) -> str:
    """Pack tokens joined by '_' strictly on whole-word/hyphen boundaries (`TM-COND-10` compound-token snapping)."""
    if not tokens:
        return ""
    packed: list[str] = []
    cur_len = 0
    skipped_oversize = False
    for idx, tok in enumerate(tokens):
        sep = 1 if packed else 0
        if cur_len + sep + len(tok) <= max_chars:
            if (
                "-" in tok
                and len(tok) >= 14
                and idx + 1 < len(tokens)
                and cur_len + sep + len(tok) + 1 + len(tokens[idx + 1]) > max_chars
            ):
                first_seg = tok.split("-")[0]
                if (
                    len(first_seg) >= 4
                    and cur_len + sep + len(first_seg) + 1 + len(tokens[idx + 1]) <= max_chars
                ):
                    packed.append(first_seg)
                    cur_len += sep + len(first_seg)
                    continue
            packed.append(tok)
            cur_len += sep + len(tok)
            continue

        rem = max_chars - cur_len - sep
        if "-" in tok and rem >= 2:
            sub_parts: list[str] = []
            sub_len = 0
            for sp in tok.split("-"):
                s_sep = 1 if sub_parts else 0
                if sp and sub_len + s_sep + len(sp) <= rem:
                    sub_parts.append(sp)
                    sub_len += s_sep + len(sp)
                else:
                    break
            if sub_parts:
                snapped = "-".join(sub_parts)
                packed.append(snapped)
                cur_len += sep + len(snapped)
                skipped_oversize = True
                continue

        if not packed:
            packed.append(tok)
            break
        if not skipped_oversize and len(tok) >= 10 and rem >= 3:
            skipped_oversize = True
            continue
        break
    return "_".join(packed)


def build_brief_slug(
    subject: str,
    impact_on: str = "",
    project: str = "General",
    slug_override: str = "",
    max_total_chars: int = 54,
) -> str:
    """Build a concise, whole-word-snapped engineering filename slug (`<Subject>_on_<Impact>`)."""
    if slug_override.strip():
        override_toks = _tokenize_for_slug(slug_override, keep_stopwords=True)
        packed_override = _pack_tokens(override_toks, max_total_chars)
        return packed_override if packed_override else "Engineering_Brief"

    sub_toks = _tokenize_for_slug(subject)
    if not impact_on.strip():
        packed_only = _pack_tokens(sub_toks, max_total_chars)
        return packed_only if packed_only else "Engineering_Brief"

    imp_toks = _dedupe_project_tokens(_tokenize_for_slug(impact_on), project)
    sub_toks_dedup = _dedupe_project_tokens(sub_toks, project)

    connector = "_on_"
    avail = max(24, max_total_chars - len(connector))
    base_sub = 28
    base_imp = max(16, avail - base_sub)

    full_imp_len = len("_".join(imp_toks))
    sub_budget = max(base_sub, avail - min(base_imp, full_imp_len))
    packed_sub = _pack_tokens(sub_toks_dedup, sub_budget)
    if not packed_sub:
        packed_sub = "Subject"

    imp_budget = max(12, avail - len(packed_sub))
    packed_imp = _pack_tokens(imp_toks, imp_budget)
    if not packed_imp:
        return packed_sub
    return f"{packed_sub}{connector}{packed_imp}"


def build_concise_phrase(text: str, max_chars: int = 44) -> str:
    """Shorten verbose subjects/impacts on whole-word boundaries for readable headings/table columns."""
    clean = _strip_parentheticals(text)
    if len(clean) <= max_chars:
        return clean
    words = clean.split()
    acc: list[str] = []
    cur = 0
    for w in words:
        w_clean = w.rstrip(",;:")
        if not w_clean:
            continue
        if acc and w_clean.lower() in {"and", "or", "with", "for", "across", "including"} and cur >= 18:
            break
        sep = 1 if acc else 0
        if cur + sep + len(w_clean) <= max_chars:
            acc.append(w_clean)
            cur += sep + len(w_clean)
        else:
            break
    return " ".join(acc) if acc else words[0]


def format_brief_display_name(brief_path: Path, briefs_root: Path | None = None) -> str:
    """Return a clean `<Project>/<filename.md>` label for clickable chat links."""
    resolved = brief_path.expanduser().resolve()
    if briefs_root is not None:
        try:
            return resolved.relative_to(briefs_root.expanduser().resolve()).as_posix()
        except ValueError:
            pass
    if resolved.parent.name and resolved.parent.name != "study_briefs":
        return f"{resolved.parent.name}/{resolved.name}"
    return resolved.name


DEEP_COMPLEXITY_KEYWORD_RE = re.compile(
    r"\b(?:torque|inductance|resonance|shaper|buckling|pressure|flow|current|voltage|power|"
    r"thermal|dissipation|impedance|pid|kinematics|deflection|stress|strain|preload|backlash|"
    r"frequency|attenuation|derivation|derive|calculate|equation|formula|euler|capstan|"
    r"reynolds|bernoulli|ohm|kirchhoff|acceleration|deceleration|jerk|stiffness|compliance|"
    r"viscosity|shear|bending|moment|toleranc(?:e|es)|clearance|interference|"
    r"pneumatic|vacuum|hardness|durometer|damping|solenoid|elastomer|modulus)\b|\[calc:",
    re.IGNORECASE,
)

DEEP_TRADE_OFF_RE = re.compile(
    r"\b(?:vs\.?|versus|trade-?offs?|conflicts?|failure\s+modes?|root\s+causes?|"
    r"why\s+does|compare|comparison|interaction|coupling|coupled|bottlenecks?)\b",
    re.IGNORECASE,
)

DEEP_TELEMETRY_SOURCE_RE = re.compile(
    r"(?:_(?:hardware|software)\.md$|(?:^|/)bom\.md$|\.(?:step|stp|stl|cfg|py|rs|c|cpp|h|hpp)$)",
    re.IGNORECASE,
)


_BANNED_LITE_TIERS: frozenset[str] = frozenset(
    {"flash_lite", "flash-lite", "haiku", "lite", "tier1", "tier_1", "gemini-4-hydrogen-low", "hydrogen-low", "low"}
)
_FAST_HYDROGEN_TIERS: frozenset[str] = frozenset(
    {
        "flash",
        "sonnet",
        "fast",
        "standard",
        "tier2",
        "tier_2",
        "gemini-4-hydrogen-medium",
        "gemini-4-hydrogen-high",
        "hydrogen-medium",
        "hydrogen-high",
        "hydrogen",
    }
)
_NEON_TIERS: frozenset[str] = frozenset({"gemini-4-neon-high", "neon-high", "neon"})
_CARBON_TIERS: frozenset[str] = frozenset({"gemini-4-carbon-high", "carbon-high", "carbon", "frontier"})
_DEEP_HYDROGEN_CARBON_TIERS: frozenset[str] = frozenset(
    {
        "pro",
        "opus",
        "deep",
        "tier3",
        "tier_3",
        "gemini-4-hydrogen-xhigh",
        "hydrogen-xhigh",
        "xhigh",
        *_NEON_TIERS,
        *_CARBON_TIERS,
    }
)


def _canonicalize_model_tier(model_tier: str = "") -> str:
    """Normalize model tier tags onto canonical Hydrogen/Neon/Carbon IDs while preserving banned-lite detection."""
    raw = (model_tier or "").strip().lower().strip("[]'\" ")
    if not raw:
        return ""
    if raw in _NEON_TIERS:
        return "gemini-4-neon-high"
    if raw in _CARBON_TIERS:
        return "gemini-4-carbon-high"
    if raw in _DEEP_HYDROGEN_CARBON_TIERS:
        return "gemini-4-hydrogen-xhigh"
    if raw in _FAST_HYDROGEN_TIERS:
        return "gemini-4-hydrogen-high"
    if raw in _BANNED_LITE_TIERS:
        return raw
    return raw


def format_model_tier_badge(model_tier: str = "", default_mode: str = "ISOLATED SUBAGENT") -> str:
    """Map an explicit model tier (Hydrogen/Neon/Carbon) to a <=19-char header badge."""
    raw = (model_tier or "").strip().lower().strip("[]'\" ")
    if not raw:
        return (default_mode or "ISOLATED SUBAGENT").strip().upper()
    if raw in _NEON_TIERS:
        return "TIER: NEON // DEEP"
    if raw in _CARBON_TIERS:
        return "TIER: CARB // DEEP"
    if raw in _DEEP_HYDROGEN_CARBON_TIERS:
        return "TIER: HYD // DEEP"
    if raw in _FAST_HYDROGEN_TIERS:
        return "TIER: HYD // FAST"
    if raw in _BANNED_LITE_TIERS:
        return "TIER: LITE (BANNED)"
    return raw.upper()


def classify_query_complexity(
    subject: str,
    impact_on: str = "",
    domain: str = "hybrid",
    sources: list[str] | None = None,
    query_text: str = "",
    model_override: str = "",
    force_model_tier: bool = False,
) -> dict[str, Any]:
    """Deterministically route `/teach-me` queries across Tier 2 (`gemini-4-hydrogen-high`) and Tier 3 (`gemini-4-hydrogen-xhigh` or explicit `gemini-4-neon-high` / `gemini-4-carbon-high`).

    Enforces `1. Accuracy & Truth > 2. Efficiency > 3. Data Safety > 4. Speed`:
      - `'gemini-4-hydrogen-low'` / `'flash_lite'` / `'haiku'` is strictly banned for `Brief+` synthesis.
      - `Routing = max(Trigger_Floor, User_Inline_Tag)` (`TM-COND-03`): any coupled physics/math (`[CALC]`),
        CAD/firmware/AST telemetry source, or cross-repo/trade-off analysis (`score >= 2`) stays at Deep tier
        (`gemini-4-hydrogen-xhigh`) even if `[fast]` is passed (unless `force_model_tier=True`).
    """
    combined_text = " ".join(p for p in (subject, impact_on, query_text) if p).strip()
    triggers: list[str] = []
    score = 0

    # Trigger 1: Coupled physics, kinematics, or [CALC] dimensional math
    if DEEP_COMPLEXITY_KEYWORD_RE.search(combined_text):
        score += 2
        triggers.append("TRIGGER_1_COUPLED_PHYSICS_OR_CALC_MATH")
    elif (domain or "").strip().lower() in ("mechanical", "electrical", "firmware", "cabling"):
        score += 1
        triggers.append(f"DOMAIN_HARDWARE_FLOOR({domain.strip().lower()})")

    # Trigger 2: CAD geometry, Klipper/firmware .cfg, or _Hardware.md / _Software.md AST telemetry sources
    src_list = [str(s).strip() for s in (sources or []) if str(s).strip()]
    if any(DEEP_TELEMETRY_SOURCE_RE.search(s.replace("\\", "/")) for s in src_list):
        score += 2
        triggers.append("TRIGGER_2_CAD_FIRMWARE_OR_AST_TELEMETRY")

    # Trigger 3: Cross-repository sources (>= 2 distinct parent dirs) or multi-system trade-off/conflict query
    src_dirs = {str(Path(s.replace("\\", "/")).expanduser().resolve().parent) for s in src_list}
    if len(src_dirs) >= 2:
        score += 2
        triggers.append("TRIGGER_3_CROSS_REPO_SOURCES")
    elif DEEP_TRADE_OFF_RE.search(combined_text) or len(src_list) >= 3:
        score += 1
        triggers.append("TRIGGER_3_TRADE_OFF_OR_MULTI_SOURCE")

    # Trigger 4: Explicit inline tag or --model-tier (`Routing = max(Trigger_Floor, User_Inline_Tag)`)
    ov_raw = (model_override or "").strip().lower().strip("[]'\" ")
    has_inline_fast = bool(re.search(r"\[(?:fast|standard)\]", combined_text, re.IGNORECASE))
    has_inline_neon = bool(re.search(r"\[neon\]", combined_text, re.IGNORECASE))
    has_inline_carbon = bool(re.search(r"\[(?:carbon|frontier)\]", combined_text, re.IGNORECASE))
    is_neon_req = has_inline_neon or ov_raw in _NEON_TIERS
    is_carbon_req = has_inline_carbon or ov_raw in _CARBON_TIERS
    is_fast_tag = ov_raw in _FAST_HYDROGEN_TIERS or has_inline_fast
    if re.search(r"\[deep\]", combined_text, re.IGNORECASE) or is_neon_req or is_carbon_req or ov_raw in _DEEP_HYDROGEN_CARBON_TIERS:
        score = max(score, 2)
        if is_neon_req:
            triggers.append("TRIGGER_4_EXPLICIT_NEON_OVERRIDE")
        elif is_carbon_req:
            triggers.append("TRIGGER_4_EXPLICIT_CARBON_OVERRIDE")
        else:
            triggers.append("TRIGGER_4_EXPLICIT_DEEP_OVERRIDE")
    elif ov_raw in _BANNED_LITE_TIERS or re.search(r"\[lite\]", combined_text, re.IGNORECASE):
        triggers.append("CLAMPED_BANNED_LITE_TO_HYDROGEN_FLOOR")

    if score >= 2 and is_fast_tag:
        if force_model_tier:
            is_deep = False
            triggers.append("FORCED_MODEL_TIER_OVERRIDE")
        else:
            is_deep = True
            triggers.append("RETAINED_DEEP_FLOOR_OVER_FAST_TAG")
    else:
        is_deep = score >= 2

    complexity_tier = "deep" if is_deep else "standard"
    hyd_model = (
        "gemini-4-neon-high"
        if (is_deep and is_neon_req)
        else (
            "gemini-4-carbon-high"
            if (is_deep and is_carbon_req)
            else ("gemini-4-hydrogen-xhigh" if is_deep else "gemini-4-hydrogen-high")
        )
    )
    ag_model = hyd_model
    cl_model = "opus" if is_deep else "sonnet"
    badge = format_model_tier_badge(hyd_model)

    return {
        "complexity_tier": complexity_tier,
        "antigravity_model": ag_model,
        "claude_model": cl_model,
        "hydrogen_model": hyd_model,
        "rail_badge": badge,
        "score": score,
        "triggers": triggers or ["BASELINE_STANDARD_CONCEPTUAL_FLOOR"],
    }


GENERIC_PROJECT_STEM_STOPWORDS = frozenset(
    {
        "general",
        "project",
        "projects",
        "system",
        "systems",
        "software",
        "hardware",
        "firmware",
        "memory",
        "organization",
        "company",
        "default",
        "module",
        "assembly",
        "remote",
        "profile",
        "guide",
        "tools",
        "docs",
        "core",
        "web",
        "air",
    }
)

STANDARD_ENGINEERING_SEARCH_NOUNS = frozenset(
    {
        "toolhead",
        "gantry",
        "manifold",
        "actuator",
        "extruder",
        "stepper",
        "sensor",
        "firmware",
        "hardware",
        "software",
        "cabling",
        "cable",
        "printer",
        "motor",
        "driver",
        "router",
        "switch",
        "bowden",
        "pneumatic",
        "vacuum",
        "valve",
        "filament",
        "assembly",
        "guide",
        "remote",
        "tools",
        "docs",
        "web",
        "air",
    }
)


def _parse_yaml_string_list(raw_val: str, fm_block: str = "", key: str = "") -> list[str]:
    """Parse inline YAML `["a", "b"]` / comma strings or multiline `- item` frontmatter lists."""
    items: list[str] = []
    val = (raw_val or "").strip()
    if val and val.lower() not in ("[]", "none", "null", "false"):
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            if inner:
                for part in inner.split(","):
                    cleaned = part.strip().strip("'\" ")
                    if cleaned:
                        items.append(cleaned)
        else:
            cleaned = val.strip("'\" ")
            if cleaned:
                items.append(cleaned)

    if fm_block and key:
        pat = re.compile(rf"^{re.escape(key)}:\s*(?:\n((?:[ \t]+-\s+[^\n]+\n?)+))", re.MULTILINE)
        m = pat.search(fm_block)
        if m:
            for ln in m.group(1).splitlines():
                s = re.sub(r"^[ \t]*-\s*", "", ln).strip().strip("'\" ")
                if s and s not in items:
                    items.append(s)
    return items


def _scan_memory_project_catalog(mem_root: Path | None) -> list[dict[str, Any]]:
    """Read-only `< 1 ms` scan of `<memory_root>/Projects/*/<Project>.md` frontmatter headers (`REV-04`, `0` writes)."""
    catalog: list[dict[str, Any]] = []
    if mem_root is None or not mem_root.is_dir():
        return catalog
    projects_dir = mem_root / "Projects"
    if not projects_dir.is_dir():
        return catalog

    for p_dir in sorted(projects_dir.iterdir()):
        if not p_dir.is_dir() or p_dir.name.startswith("."):
            continue
        p_hub = p_dir / f"{p_dir.name}.md"
        if not p_hub.is_file():
            continue
        try:
            with p_hub.open("r", encoding="utf-8", errors="replace") as fh:
                head_txt = fh.read(4096)
        except OSError:
            continue
        fields, _body, _start = homunculus_paths.parse_frontmatter_full(head_txt)
        fm_end = head_txt.find("\n---", 4) if head_txt.startswith("---\n") else -1
        fm_block = head_txt[4:fm_end] if fm_end != -1 else ""
        fm_low = {k.strip().lower(): str(v).strip() for k, v in fields.items()}
        canon_proj = fm_low.get("project") or p_dir.name
        aliases = _parse_yaml_string_list(fm_low.get("aliases", ""), fm_block, "aliases")
        catalog.append(
            {
                "project": canon_proj,
                "folder": p_dir.name,
                "hub_path": str(p_hub.resolve()),
                "entity": fm_low.get("entity", ""),
                "compartment": fm_low.get("compartment", ""),
                "project_type": fm_low.get("project_type", ""),
                "local_path": fm_low.get("local_path", ""),
                "checkpoint_worktree": fm_low.get("checkpoint_worktree", "clean"),
                "aliases": aliases,
            }
        )
    return catalog


def _word_phrase_pattern(phrase: str) -> re.Pattern[str]:
    """Build a word-boundary regex matching `_`, `-`, or whitespace separators case-insensitively."""
    parts = [re.escape(p) for p in re.split(r"[\s_-]+", phrase.strip()) if p]
    joined = r"[\s_-]+".join(parts)
    return re.compile(rf"(?<![A-Za-z0-9]){joined}(?![A-Za-z0-9])", re.IGNORECASE)


def resolve_cold_start_project(
    *,
    proj_arg: str,
    ent_arg: str,
    combined_intent: str,
    mem_root: Path | None,
    workspace: str | None = None,
) -> dict[str, Any]:
    """Data-driven Cold-Start Project & Alias Resolver (`Option D7-A: Ask Before Heuristics`, `0` hardcoded names)."""
    proj_clean = (proj_arg or "General").strip()
    ent_clean = "" if ent_arg == "Default_Entity" else (ent_arg or "").strip()
    catalog = _scan_memory_project_catalog(mem_root)
    if not catalog:
        return {
            "status": "PASS",
            "project": proj_clean or "General",
            "entity": ent_clean,
            "compartment": "",
            "checkpoint_worktree": "clean",
            "resolution_mode": "explicit_or_headless",
            "companion_matches": [],
        }

    # 1. Explicit `--project` passed (`!= "General"`)
    if proj_clean and proj_clean.lower() != "general":
        exact_hits = [
            it
            for it in catalog
            if it["project"].lower() == proj_clean.lower()
            or it["folder"].lower() == proj_clean.lower()
            or any(a.lower() == proj_clean.lower() for a in it["aliases"])
        ]
        if not exact_hits and len(proj_clean) >= 5:
            exact_hits = [
                it
                for it in catalog
                if re.split(r"[_-]+", it["project"])[0].lower() == proj_clean.lower()
            ]

        if len(exact_hits) == 1:
            hit = exact_hits[0]
            if ent_clean and hit["entity"] and hit["entity"].lower() != ent_clean.lower():
                return {
                    "status": "BLOCKED",
                    "code": "CROSS_ENTITY_CONTAMINATION",
                    "reason": (
                        f"Project `{hit['project']}` belongs to entity `{hit['entity']}`, "
                        f"which conflicts with requested `--entity {ent_clean}`."
                    ),
                }
            return {
                "status": "PASS",
                "project": hit["project"],
                "entity": hit["entity"] or ent_clean,
                "compartment": hit["compartment"],
                "checkpoint_worktree": hit["checkpoint_worktree"],
                "resolution_mode": "explicit_bound",
                "companion_matches": [],
            }
        if len(exact_hits) > 1:
            if ent_clean:
                ent_filtered = [it for it in exact_hits if it["entity"].lower() == ent_clean.lower()]
                if len(ent_filtered) == 1:
                    hit = ent_filtered[0]
                    return {
                        "status": "PASS",
                        "project": hit["project"],
                        "entity": hit["entity"],
                        "compartment": hit["compartment"],
                        "checkpoint_worktree": hit["checkpoint_worktree"],
                        "resolution_mode": "explicit_entity_disambiguated",
                        "companion_matches": [],
                    }
            cands = [{"project": it["project"], "entity": it["entity"]} for it in exact_hits]
            return {
                "status": "AMBIGUOUS_PROJECT_CANDIDATES",
                "code": "AMBIGUOUS_PROJECT_CANDIDATES",
                "candidates": cands,
                "reason": (
                    f"Project identifier `{proj_clean}` matches multiple projects "
                    f"({', '.join(c['project'] for c in cands)}); ask the user in 1 line before dispatching."
                ),
            }
        return {
            "status": "PASS",
            "project": proj_clean,
            "entity": ent_clean,
            "compartment": "",
            "checkpoint_worktree": "clean",
            "resolution_mode": "unindexed_explicit",
            "companion_matches": [],
        }

    # 2. Cold-Start Inference (`--project General` or omitted — Protocol 4 + Option D7-A)
    scoped_catalog = [
        it for it in catalog if (not ent_clean or not it["entity"] or it["entity"].lower() == ent_clean.lower())
    ]
    if not combined_intent.strip():
        return {
            "status": "PASS",
            "project": "General",
            "entity": ent_clean,
            "compartment": "",
            "checkpoint_worktree": "clean",
            "resolution_mode": "general_default",
            "companion_matches": [],
        }

    strong_matches: list[tuple[dict[str, Any], str, int]] = []
    ambiguous_token_groups: dict[str, list[dict[str, Any]]] = {}

    for it in scoped_catalog:
        p_name = it["project"]
        m_full = _word_phrase_pattern(p_name).search(combined_intent)
        if m_full:
            strong_matches.append((it, f"stem:{p_name}", m_full.start()))
            continue
        matched_alias = False
        for al in it["aliases"]:
            if len(al.strip()) >= 2:
                m_al = _word_phrase_pattern(al).search(combined_intent)
                if m_al:
                    tok_key = f"alias:{al.strip().lower()}"
                    ambiguous_token_groups.setdefault(tok_key, []).append(it)
                    strong_matches.append((it, tok_key, m_al.start()))
                    matched_alias = True
                    break
        if matched_alias:
            continue
        segs = [s for s in re.split(r"[_-]+", p_name) if s]
        if segs:
            lead = segs[0]
            if len(lead) >= 5 and lead.lower() not in GENERIC_PROJECT_STEM_STOPWORDS:
                m_lead = _word_phrase_pattern(lead).search(combined_intent)
                if m_lead:
                    tok_key = f"lead:{lead.lower()}"
                    ambiguous_token_groups.setdefault(tok_key, []).append(it)
                    strong_matches.append((it, tok_key, m_lead.start()))

    for tok_key, grp in ambiguous_token_groups.items():
        if len(grp) > 1:
            cands = [{"project": g["project"], "entity": g["entity"]} for g in grp]
            return {
                "status": "AMBIGUOUS_PROJECT_CANDIDATES",
                "code": "AMBIGUOUS_PROJECT_CANDIDATES",
                "candidates": cands,
                "reason": (
                    f"Cold-start token `{tok_key.split(':', 1)[1]}` matches multiple projects "
                    f"({', '.join(c['project'] for c in cands)}); ask the user in 1 line before dispatching."
                ),
            }

    if strong_matches:
        strong_matches.sort(key=lambda x: x[2])
        unique_projs: list[dict[str, Any]] = []
        seen_p: set[str] = set()
        for it, _tk, _pos in strong_matches:
            if it["project"] not in seen_p:
                seen_p.add(it["project"])
                unique_projs.append(it)
        entities_matched = {u["entity"].lower() for u in unique_projs if u["entity"]}
        if len(entities_matched) > 1:
            cands = [{"project": u["project"], "entity": u["entity"]} for u in unique_projs]
            return {
                "status": "AMBIGUOUS_PROJECT_CANDIDATES",
                "code": "AMBIGUOUS_PROJECT_CANDIDATES",
                "candidates": cands,
                "reason": (
                    f"Cold-start query spans multiple entities ({', '.join(sorted(entities_matched))}); "
                    "ask the user which entity/project scope to bind before dispatching."
                ),
            }
        primary = unique_projs[0]
        companions = [u for u in unique_projs[1:]]
        return {
            "status": "PASS",
            "project": primary["project"],
            "entity": primary["entity"] or ent_clean,
            "compartment": primary["compartment"],
            "checkpoint_worktree": primary["checkpoint_worktree"],
            "resolution_mode": "cold_start_auto_bound",
            "companion_matches": companions,
        }

    # Check trailing stem segments: never silently assume; ask when distinctive or capitalized proper-noun trailing stem appears
    trailing_hits: list[dict[str, Any]] = []
    for it in scoped_catalog:
        segs = [s for s in re.split(r"[_-]+", it["project"]) if s]
        for tr in segs[1:]:
            if len(tr) < 3:
                continue
            m_tr = _word_phrase_pattern(tr).search(combined_intent)
            if not m_tr:
                continue
            matched_surface = m_tr.group(0)
            is_distinctive = len(tr) >= 6 and tr.lower() not in GENERIC_PROJECT_STEM_STOPWORDS
            is_capitalized_noun = matched_surface[0].isupper() and len(tr) >= 3
            if is_distinctive or is_capitalized_noun:
                if it not in trailing_hits:
                    trailing_hits.append(it)

    if trailing_hits:
        cands = [{"project": h["project"], "entity": h["entity"]} for h in trailing_hits]
        return {
            "status": "AMBIGUOUS_PROJECT_CANDIDATES",
            "code": "AMBIGUOUS_PROJECT_CANDIDATES",
            "candidates": cands,
            "reason": (
                f"Query matched trailing/partial project identifier(s) for {', '.join(c['project'] for c in cands)}; "
                "confirm with the user in 1 line whether to bind that project or run as `General`."
            ),
        }

    # Optional explicit workspace path fallback ONLY when `--workspace` was explicitly supplied inside a single repo
    if workspace:
        ws_res = Path(workspace.replace("\\", "/")).expanduser().resolve()
        ws_hits = []
        for it in scoped_catalog:
            lp = it.get("local_path", "")
            if lp:
                lp_res = Path(lp.replace("\\", "/")).expanduser().resolve()
                if ws_res == lp_res or lp_res in ws_res.parents:
                    ws_hits.append(it)
        if len(ws_hits) == 1:
            hit = ws_hits[0]
            return {
                "status": "PASS",
                "project": hit["project"],
                "entity": hit["entity"] or ent_clean,
                "compartment": hit["compartment"],
                "checkpoint_worktree": hit["checkpoint_worktree"],
                "resolution_mode": "workspace_path_bound",
                "companion_matches": [],
            }

    return {
        "status": "PASS",
        "project": "General",
        "entity": ent_clean,
        "compartment": "",
        "checkpoint_worktree": "clean",
        "resolution_mode": "general_unbound",
        "companion_matches": [],
    }


def _load_thread_context_text(thread_context_arg: str) -> str:
    """Load verbatim user thread quotes from either a `0600` scratch file path or inline string."""
    raw = (thread_context_arg or "").strip()
    if not raw:
        return ""
    cand = Path(raw.replace("\\", "/")).expanduser()
    try:
        if len(raw) < 512 and "\n" not in raw and cand.is_file():
            return cand.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        pass
    return raw


def _write_private_seed_pack(payload: dict[str, Any]) -> str:
    """Persist subagent context seed (`0600`) inside a user-private `0700` temp directory (`0` `<memory_root>` writes)."""
    uid = getattr(os, "getuid", lambda: 0)()
    priv_dir = Path(tempfile.gettempdir()) / f"homunculus_teach_me_{uid}"
    priv_dir.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(priv_dir, 0o700)
    except OSError:
        pass
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()[:12]
    out_p = (priv_dir / f"seed_pack_{digest}.json").resolve()
    out_p.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    try:
        os.chmod(out_p, 0o600)
    except OSError:
        pass
    return str(out_p)


def build_context_seed(
    *,
    subject: str,
    impact_on: str = "",
    query_text: str = "",
    domain: str = "hybrid",
    project: str = "General",
    entity: str = "",
    sources: list[str] | None = None,
    model_override: str = "",
    force_model_tier: bool = False,
    mem_root: Path | None = None,
    workspace: str | None = None,
    routing_only: bool = False,
    thread_context: str = "",
) -> dict[str, Any]:
    """Assemble a fast, non-mutating `/teach-me` Context Seed via `memory_gateway.get_context_pack` (`MEMORY_SDK_V1`).

    Enforces Protocols 1, 3, 4, 5, 6 & Locked Decisions `D1`, `D6`, `D7-A`, `D8-A`:
      - Data-driven Cold-Start Project/Alias resolution (`AMBIGUOUS_PROJECT_CANDIDATES` on partial/multi matches).
      - Capped at `depth="standard"` (`0` `hit_telemetry.json` writes per `AUD-08`).
      - Retains top-3 recalled `LL-*`/`PB-*` guardrail capsules + verified architecture/telemetry/companions (`AUD-11`).
      - Skips `Default_Entity` fabric generation on unbound `General` queries (`AUD-06e`, `AUD-06f`).
      - Under `--routing-only`, writes rich memory payload to `0600` `seed_pack_path` so zero memory text bombs the Primary Thread.
    """
    gw_dom = domain if domain in memory_gateway.VALID_DOMAINS else "auto"
    combined_intent = " ".join(p for p in (subject, impact_on, query_text) if p).strip()
    resolved_info = resolve_cold_start_project(
        proj_arg=project,
        ent_arg=entity,
        combined_intent=combined_intent,
        mem_root=mem_root,
        workspace=workspace,
    )
    if resolved_info["status"] != "PASS":
        return resolved_info

    proj_clean = str(resolved_info["project"] or "General").strip()
    ent_clean = str(resolved_info["entity"] or "").strip()
    resolved_entity = ent_clean or "Default_Entity"
    resolved_compartment = str(resolved_info.get("compartment") or "")
    dirty_worktree = str(resolved_info.get("checkpoint_worktree") or "clean")
    resolution_mode = str(resolved_info.get("resolution_mode") or "explicit_or_headless")
    companion_matches: list[dict[str, Any]] = list(resolved_info.get("companion_matches") or [])

    pack_info: dict[str, Any] = {}
    discovered_sources: list[str] = []
    ledger_line = "None"
    recalled_guardrails: list[dict[str, Any]] = []
    tier0_pinned: list[Any] = []
    tier1_invariants: list[Any] = []
    architecture_sections: list[dict[str, Any]] = []
    telemetry_highlights: dict[str, Any] = {}
    companions_out: list[dict[str, Any]] = []

    # Only invoke `get_context_pack` when bound to a real project (prevents `Default_Entity_context_fabric.json` & unrelated org standards in `General` mode)
    if mem_root is not None and mem_root.is_dir() and proj_clean.lower() != "general":
        try:
            pack_info = memory_gateway.get_context_pack(
                project=proj_clean,
                intent=combined_intent,
                domain=gw_dom,
                files=sources,
                lenses="envelope,architecture,telemetry,guardrails,companions",
                depth="standard",
                entity=ent_clean,
                memory_root=mem_root,
                workspace=workspace,
                homunculus_root=HOMUNCULUS_ROOT,
            )
            gw_proj = str(pack_info.get("project") or "")
            if gw_proj and gw_proj.lower() != "general":
                proj_clean = gw_proj
            env_b = pack_info.get("envelope", {})
            resolved_entity = str(pack_info.get("entity") or resolved_entity)
            resolved_compartment = str(pack_info.get("compartment") or resolved_compartment)
            dirty_worktree = str(env_b.get("checkpoint_worktree") or dirty_worktree)
            discovered_sources = [str(p) for p in env_b.get("authoritative_sources", []) if Path(p).is_file()][:3]

            guard_b = pack_info.get("guardrails", {})
            ledger_line = str(guard_b.get("ledger_memory_line") or "None")
            tier0_pinned = list(guard_b.get("tier0_pinned_active", []))[:3]
            tier1_invariants = list(guard_b.get("tier1_invariants", []))[:3]
            for gm in list(guard_b.get("matches", []))[:3]:
                recalled_guardrails.append(
                    {
                        "id": gm.get("id", ""),
                        "kind": gm.get("kind", "lesson"),
                        "tier": gm.get("tier", ""),
                        "project": gm.get("project", proj_clean),
                        "is_sibling": bool(gm.get("is_sibling")),
                        "score": gm.get("score", 0.0),
                        "anchor": gm.get("anchor", ""),
                        "capsule_1line": gm.get("capsule_1line", ""),
                        "section3_citation_tag": f"[MEMORY GUARDRAIL: {gm.get('id', '')}]",
                        "epistemic_tag": gm.get(
                            "epistemic_tag",
                            "[GUARDRAIL CONTEXT ONLY — verify quantitative specs in authoritative_sources]",
                        ),
                    }
                )

            arch_b = pack_info.get("architecture", {})
            architecture_sections = [
                {
                    "id": sec.get("id", ""),
                    "section_key": sec.get("section_key", ""),
                    "heading": sec.get("heading", ""),
                    "anchor": sec.get("anchor", ""),
                    "summary": sec.get("summary", ""),
                }
                for sec in list(arch_b.get("verified_sections", []))[:3]
                if not sec.get("quarantined")
            ]

            tel_b = pack_info.get("telemetry", {})
            hw_b = tel_b.get("hardware", {})
            sw_b = tel_b.get("software", {})
            telemetry_highlights = {
                "hardware_present": bool(hw_b.get("present")),
                "top_cad_parts": list(hw_b.get("top_cad_parts", []))[:3],
                "top_firmware_configs": list(hw_b.get("top_firmware_configs", []))[:2],
                "top_bom_rows": list(hw_b.get("top_bom_rows", []))[:3],
                "software_present": bool(sw_b.get("present")),
                "top_modules": list(sw_b.get("top_modules", []))[:3],
            }
            companions_out = list(pack_info.get("companions", []))[:5]
        except memory_gateway.MemoryGatewayError as exc:
            return {
                "status": "BLOCKED",
                "code": exc.code,
                "reason": str(exc),
            }

    # Include 1 authoritative hub/hardware doc for explicitly named same-entity companion project in cross-repo cold-start queries
    for comp_it in companion_matches:
        comp_hub = comp_it.get("hub_path", "")
        if comp_hub and Path(comp_hub).is_file() and comp_hub not in discovered_sources:
            if len(discovered_sources) >= 3:
                discovered_sources = discovered_sources[:2] + [comp_hub]
            else:
                discovered_sources.append(comp_hub)

    merged_sources: list[str] = []
    for cand_s in [*(sources or []), *discovered_sources]:
        if cand_s and cand_s not in merged_sources:
            merged_sources.append(cand_s)
        if len(merged_sources) >= 3:
            break

    routing = classify_query_complexity(
        subject=subject,
        impact_on=impact_on,
        domain=domain,
        sources=merged_sources,
        query_text=query_text,
        model_override=model_override,
        force_model_tier=force_model_tier,
    )

    tc_text = _load_thread_context_text(thread_context)
    dirty_warning = (
        f"[DIRTY_REPO_WORKTREE_WARNING]: {proj_clean} checkpoint_worktree='{dirty_worktree}' — anchor claims strictly on verified --sources."
        if dirty_worktree and dirty_worktree.lower() != "clean"
        else ""
    )

    full_seed: dict[str, Any] = {
        "status": "PASS",
        "sdk_version": memory_gateway.MEMORY_SDK_VERSION,
        "project": proj_clean,
        "entity": resolved_entity,
        "compartment": resolved_compartment,
        "resolution_mode": resolution_mode,
        "checkpoint_worktree": dirty_worktree,
        "dirty_worktree_warning": dirty_warning,
        "authoritative_sources": merged_sources,
        "ledger_memory_line": ledger_line,
        "tier0_pinned_active": tier0_pinned,
        "tier1_invariants": tier1_invariants,
        "recalled_guardrails": recalled_guardrails,
        "architecture_sections": architecture_sections,
        "telemetry_highlights": telemetry_highlights,
        "companions": companions_out,
        "thread_context_verbatim": tc_text,
        "routing": routing,
    }

    if routing_only:
        seed_pack_path = _write_private_seed_pack(full_seed)
        return {
            "status": "PASS",
            "sdk_version": memory_gateway.MEMORY_SDK_VERSION,
            "project": proj_clean,
            "entity": resolved_entity,
            "compartment": resolved_compartment,
            "resolution_mode": resolution_mode,
            "checkpoint_worktree": dirty_worktree,
            "dirty_worktree_warning": dirty_warning,
            "authoritative_sources": merged_sources,
            "seed_pack_path": seed_pack_path,
            "routing": routing,
        }
    return full_seed


def build_chat_rails(
    domain: str = "hybrid",
    vrf_token: str = "UNVERIFIED",
    status: str = "UNPROMOTED_STUDY_BRIEF",
    execution_mode: str = "ISOLATED SUBAGENT",
    model_tier: str = "",
    min_width: int = 78,
) -> tuple[str, str]:
    """Build pixel-aligned solid-line top and bottom inline-backtick rails (Option 1 + Option 4)."""
    dom_label = (domain or "hybrid").strip().upper()
    mode_label = format_model_tier_badge(model_tier, default_mode=execution_mode)
    vrf_label = (vrf_token or "UNVERIFIED").strip()
    promoted = status.strip().upper() == "PROMOTED_ENGINEERING_BRIEF"

    top_left = "┏━━ 🎓 TEACH-ME // BRIEF+ "
    top_right = f" [DOMAIN: {dom_label}] ━━ [{mode_label}] ━━┓"

    if promoted:
        bot_left = "┗━━ ✅ PROMOTED: memory/ (CONSUMED BEDROCK) "
    else:
        bot_left = "┗━━ 🔒 QUARANTINED: study_briefs/ (NON-CONSUMED) "
    bot_right = f" [{vrf_label}] ━━┛"

    target_len = max(
        min_width,
        len(top_left) + 3 + len(top_right),
        len(bot_left) + 3 + len(bot_right),
    )
    top_fill = "━" * (target_len - len(top_left) - len(top_right))
    bot_fill = "━" * (target_len - len(bot_left) - len(bot_right))

    return f"`{top_left}{top_fill}{top_right}`", f"`{bot_left}{bot_fill}{bot_right}`"


def build_chat_card_template(
    brief_path: Path,
    briefs_root: Path | None = None,
    domain: str = "hybrid",
    vrf_token: str = "UNVERIFIED",
    status: str = "UNPROMOTED_STUDY_BRIEF",
    execution_mode: str = "ISOLATED SUBAGENT",
    model_tier: str = "",
) -> str:
    """Build the Option 1 (`▸` / `↳` clickable layout) + Option 4 (`┏━━` / `┗━━` solid rails) chat card."""
    resolved = brief_path.expanduser().resolve()
    display_name = format_brief_display_name(resolved, briefs_root)
    uri = resolved.as_uri()
    top_rail, bot_rail = build_chat_rails(
        domain=domain,
        vrf_token=vrf_token,
        status=status,
        execution_mode=execution_mode,
        model_tier=model_tier,
    )
    return (
        f"{top_rail}\n\n"
        "▸ **CONCEPT & IMPACT**: <1–2 concise sentences explaining Subject X and its impact on Subject Y>\n"
        "▸ **CONTEXT OVERLAPS**:\n"
        "  ↳ [<file>:<lines>](file:///abs/path/to/file#L1-L5) — <1-line verified project touchpoint>\n"
        "▸ **GUARDRAIL**: <1-line critical failure boundary or operational check>\n"
        f"▸ **STUDY BRIEF+**: [{display_name}]({uri})\n\n"
        f"{bot_rail}"
    )


def resolve_roots(
    workspace: str | None = None,
    memory_root_arg: str | None = None,
    briefs_root_arg: str | None = None,
) -> tuple[Path, Path]:
    """Resolve `(memory_root, study_briefs_root)` across Zero-Vault Cold-Start and multi-level workspaces."""
    homunculus_paths.enforce_kernel_seal(HOMUNCULUS_ROOT, raise_on_error=True)
    cfg = homunculus_paths.resolve_workspace_config(
        workspace_dir=workspace, homunculus_root=HOMUNCULUS_ROOT
    )
    if memory_root_arg:
        mem_root = Path(memory_root_arg.replace("\\", "/")).expanduser().resolve()
    else:
        mem_root = Path(cfg["memory_root"]).resolve()

    if briefs_root_arg:
        briefs_root = Path(briefs_root_arg.replace("\\", "/")).expanduser().resolve()
    elif os.environ.get("HOMUNCULUS_BRIEFS_ROOT", "").strip():
        briefs_root = Path(os.environ["HOMUNCULUS_BRIEFS_ROOT"].replace("\\", "/")).expanduser().resolve()
    elif memory_root_arg:
        briefs_root = (mem_root.parent / "study_briefs").resolve()
    else:
        briefs_root = Path(cfg.get("study_briefs_root") or (mem_root.parent / "study_briefs")).resolve()

    if briefs_root == mem_root or mem_root in briefs_root.parents:
        raise memory_gateway.MemoryGatewayError(
            "STAGING_INSIDE_MEMORY_ROOT_BLOCKED",
            f"Study briefs staging directory `{briefs_root}` cannot reside inside `<memory_root>` (`{mem_root}`).",
        )
    return mem_root, briefs_root


def ensure_briefs_root_readme(briefs_root: Path) -> None:
    briefs_root.mkdir(parents=True, exist_ok=True)
    readme_p = briefs_root / "README.md"
    if not readme_p.exists():
        readme_p.write_text(STUDY_BRIEFS_README, encoding="utf-8")


def _extract_frontmatter_meta(text: str) -> dict[str, str]:
    """Extract flat string fields from YAML frontmatter via shared stdlib parser."""
    fields, _body, _start = homunculus_paths.parse_frontmatter_full(text)
    return {k.strip().lower(): str(v).strip() for k, v in fields.items()}


def _upsert_frontmatter_key(text: str, key: str, quoted_or_literal: str) -> str:
    """Update an existing YAML frontmatter key in place or insert before closing `---`."""
    if not text.startswith("---\n"):
        return text
    fm_end = text.find("\n---", 4)
    if fm_end == -1:
        return text
    fm_block = text[4:fm_end]
    rest = text[fm_end:]
    pat = re.compile(rf"^{re.escape(key)}:\s*.*$", re.MULTILINE)
    replacement_line = f"{key}: {quoted_or_literal}"
    if pat.search(fm_block):
        fm_block = pat.sub(replacement_line, fm_block, count=1)
    else:
        fm_block = fm_block.rstrip("\n") + "\n" + replacement_line
    return "---\n" + fm_block + rest


def init_brief(
    briefs_root: Path,
    subject: str,
    impact_on: str,
    domain: str = "hybrid",
    project: str = "General",
    entity: str = "Default_Entity",
    compartment: str = "",
    model_tier: str = "",
    slug_override: str = "",
    out_path: Path | None = None,
    mem_root: Path | None = None,
) -> Path:
    """Scaffold a context-tailored `Brief+` Markdown file inside `<study_briefs_root>`."""
    ensure_briefs_root_readme(briefs_root)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    proj_folder = re.sub(r"[^A-Za-z0-9_-]+", "_", project.strip() or "General")

    if out_path is not None:
        target_p = out_path.expanduser().resolve()
        if mem_root is not None:
            res_mem = mem_root.expanduser().resolve()
            if target_p == res_mem or res_mem in target_p.parents:
                raise memory_gateway.MemoryGatewayError(
                    "STAGING_INSIDE_MEMORY_ROOT_BLOCKED",
                    f"Study brief output `{target_p}` cannot reside inside `<memory_root>` (`{res_mem}`).",
                )
        target_p.parent.mkdir(parents=True, exist_ok=True)
    else:
        sub_slug = build_brief_slug(
            subject=subject,
            impact_on=impact_on,
            project=project,
            slug_override=slug_override,
        )
        target_dir = briefs_root / proj_folder
        target_dir.mkdir(parents=True, exist_ok=True)
        target_p = target_dir / f"{today}_{sub_slug}.md"

    short_sub = build_concise_phrase(subject, max_chars=48)
    impact_label = impact_on if impact_on else "System Performance & Reliability"
    short_imp = build_concise_phrase(impact_label, max_chars=44)
    title_str = f"{subject} — Impact on {impact_on}" if impact_on else subject
    h1_title = f"{short_sub} → {short_imp}" if impact_on else short_sub

    extra_fm = ""
    if compartment.strip():
        extra_fm += f'compartment: "{compartment.strip().lower()}"\n'
    norm_tier = _canonicalize_model_tier(model_tier)
    if norm_tier:
        extra_fm += f'model_tier: "{norm_tier}"\n'

    template = f"""---
title: "{title_str}"
subject: "{subject}"
impact_on: "{impact_label}"
domain: "{domain}"
project: "{project}"
entity: "{entity}"
{extra_fm}type: "study-brief"
status: "UNPROMOTED_STUDY_BRIEF"
consumed_by_memory: false
vrf_receipt: "UNVERIFIED"
created_at: "{today}"
---

<!-- FIRST-PRINCIPLES-THEORY:START -->
# 🧠 Engineering Brief+: {h1_title}

{UNPROMOTED_CALLOUT_BANNER}
> - **Domain**: {domain} | **Project Context**: {project} (entity: {entity})
> - **Verification Receipt**: UNVERIFIED | **Source Hashes**: PENDING

---

## 1. Core Mental Model

- **First-Principles Mechanism**: Explain the physical, electrical, mechanical, firmware, or algorithmic mechanism of **{short_sub}** in 3–5 concise bullets.
- **Governing Scaling / Physics Law**: State the relationship governing how **{short_sub}** behaves (use `[CALC: <lhs> = <rhs_val> <unit>]` for any numerical derivation so dimensional analysis is verified).
- **Key Boundary Condition**: Identify the threshold where linear/nominal behavior breaks down.

## 2. Relational Impact Vector

- **Causal Coupling Chain**: **{short_sub}** $\\rightarrow$ *(Coupling Mechanism)* $\\rightarrow$ **{short_imp}**.
- **Trade-Off & Failure Envelope**:

| Parameter Shift in {short_sub} | Primary Effect on {short_imp} | Secondary Side-Effect / Bottleneck | Failure Mode if Pushed Past Limit |
| :--- | :--- | :--- | :--- |
| **Increase $\\uparrow$** | Describe direct impact | Describe trade-off | Describe physical/system failure |
| **Decrease $\\downarrow$** | Describe direct impact | Describe trade-off | Describe physical/system failure |
<!-- FIRST-PRINCIPLES-THEORY:END -->

---

## 3. Active Engineering Context Overlaps

> [!IMPORTANT]
> **Closed-World Repo Grounding (Outside Theory Zone)**
> Every quantitative specification, fastener, pin, CAD dimension, or line-range citation in this section is strictly audited against --sources by verify_claims.py.

### Overlap Example 1: Direct Touchpoint in {project}
- [VERIFIED FACT] State the exact component, circuit, CAD feature, config parameter, or code module in {project} where **{short_sub}** impacts **{short_imp}** (Source: `path/to/file#L1-L5`).
  Anchor:
  ```text
  Replace with exact 1-3 line verbatim slice from the source file
  ```
- **Engineering Impact in Context**: Explain how changing **{short_sub}** alters this specific component or parameter in {project}.

---

## 4. Actionable Engineering Guardrails

1. **Pre-Change Check**: Verify the governing constraint in the active design before adjusting **{short_sub}**.
2. **Validation Probe**: Specify the measurement, test, or CLI oracle check required to confirm **{short_imp}** remains within safe margins.
"""
    target_p.write_text(template, encoding="utf-8")
    return target_p


CONSTRAINT_QTY_RE = re.compile(
    r"(?<![A-Za-z0-9_])(\d+(?:\.\d+)?)\s*"
    r"(mm3|mm2|mm|cm|m/s|m|kPa|MPa|Pa|bar|psi|V|mV|A|mA|W|mW|ohm|Ω|Ω|kHz|MHz|Hz|N|Nm|degC|°C|K/bar|K|AWG|L/min|L|g|kg|%)"
    r"(?![A-Za-z0-9_])",
    re.IGNORECASE,
)

CONSTRAINT_DESIGNATOR_RE = re.compile(
    r"\b(?:PTFE|PEEK|TPU|ASA|ABS|PETG|PLA|PA[0-9]{1,2}|PB[0-9]{1,2}|PC[0-9]{1,2}|PD[0-9]{1,2}|"
    r"PE[0-9]{1,2}|PF[0-9]{1,2}|gpio[0-9]+|M[2-8]x[0-9]+(?:\.[0-9]+)?|NEMA[0-9]{2}|TMC[0-9]{4}|"
    r"PC[46]-M[0-9]+)\b"
)

TBD_FILLER_STOPWORDS = frozenset(
    {
        "tbd",
        "confirm",
        "verify",
        "with",
        "engineer",
        "active",
        "target",
        "value",
        "values",
        "spec",
        "specs",
        "specification",
        "parameter",
        "parameters",
        "missing",
        "exact",
        "project",
        "repo",
        "repository",
        "system",
        "design",
        "intent",
        "actual",
        "measured",
        "nominal",
        "the",
        "for",
        "and",
    }
)


def _normalize_unit_token(unit_raw: str) -> str:
    u = unit_raw.strip()
    if u in ("Ω", "Ω"):
        return "ohm"
    if u == "°C":
        return "degc"
    return u.lower()


def _extract_external_references(text: str) -> list[str]:
    """Extract `external_references` list from YAML frontmatter (`[]` when absent/empty)."""
    if not text.startswith("---\n"):
        return []
    fm_end = text.find("\n---", 4)
    if fm_end == -1:
        return []
    fm_block = text[4:fm_end]
    fm_meta = _extract_frontmatter_meta(text)
    return _parse_yaml_string_list(
        fm_meta.get("external_references", ""),
        fm_block=fm_block,
        key="external_references",
    )


def _iter_non_quarantined_source_lines(sources: list[str]) -> list[tuple[str, int, str]]:
    """Yield `(basename, line_no, line_text)` across authoritative `--sources`, skipping frontmatter & quarantine blocks."""
    out: list[tuple[str, int, str]] = []
    for raw_s in sources:
        sp = Path(str(raw_s).replace("\\", "/")).expanduser().resolve()
        if not sp.is_file():
            continue
        sp_posix = sp.as_posix().lower()
        if "/quarantine/" in sp_posix or sp.name.lower().endswith("_lessons_learned.md"):
            continue
        try:
            txt = sp.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lines = txt.splitlines()
        in_fm = False
        in_quar = False
        for idx, ln in enumerate(lines, start=1):
            s = ln.strip()
            if idx == 1 and s == "---":
                in_fm = True
                continue
            if in_fm:
                if s == "---":
                    in_fm = False
                continue
            low = s.lower()
            if "quarantine-zone:start" in low or "session-handoff:start" in low:
                in_quar = True
                continue
            if "quarantine-zone:end" in low or "session-handoff:end" in low:
                in_quar = False
                continue
            if in_quar or "[tbd" in low or "[quarantined" in low:
                continue
            out.append((sp.name, idx, s))
    return out


def _check_anti_negative_hallucination(
    brief_text: str,
    fm_meta: dict[str, str],
    sources: list[str],
    thread_context_text: str = "",
) -> list[str]:
    """Enforce `Option D8-A` 3-Vector Anti-Negative-Hallucination Gates:
      1. `NEGATIVE_HALLUCINATION_OMISSION`: Fail closed if user-supplied `<num><unit>` or technical designators
         in `--thread-context` are silently dropped/dodged in the `Brief+` body.
      2. `FALSE_TBD_KNOWN_IN_SOURCE`: Fail closed if Sections 3–4 emit a lazy `[TBD: <param>]` when that exact
         parameter is already defined with a concrete value in non-quarantined `--sources` or `--thread-context`.
    """
    errors: list[str] = []
    fm_end = brief_text.find("\n---", 4) if brief_text.startswith("---\n") else -1
    body_text = brief_text[fm_end + 4 :] if fm_end != -1 else brief_text

    # Gate 1: `NEGATIVE_HALLUCINATION_OMISSION` across `--thread-context` (+ subject/impact when thread context is active)
    tc_clean = re.sub(r"\[USER_TURN_\d+\]\s*:?", " ", thread_context_text or "", flags=re.IGNORECASE).strip()
    if tc_clean:
        body_norm_for_qty = body_text.replace("\\Omega", " ohm ").replace("Ω", " ohm ").replace("Ω", " ohm ")
        body_qty_pairs = {
            (m.group(1), _normalize_unit_token(m.group(2)))
            for m in CONSTRAINT_QTY_RE.finditer(body_norm_for_qty)
        }
        pool_text = " ".join(p for p in (tc_clean, fm_meta.get("subject", ""), fm_meta.get("impact_on", "")) if p)
        seen_qty: set[tuple[str, str]] = set()
        for m_q in CONSTRAINT_QTY_RE.finditer(pool_text):
            q_pair = (m_q.group(1), _normalize_unit_token(m_q.group(2)))
            if q_pair in seen_qty:
                continue
            seen_qty.add(q_pair)
            if q_pair not in body_qty_pairs:
                errors.append(
                    f"NEGATIVE_HALLUCINATION_OMISSION: User-supplied quantitative constraint `{m_q.group(0).strip()}` "
                    "from `--thread-context` was silently omitted from the Brief+ body; evaluate every user constraint explicitly."
                )

        seen_desig: set[str] = set()
        for m_d in CONSTRAINT_DESIGNATOR_RE.finditer(tc_clean):
            des = m_d.group(0)
            if des.upper() in seen_desig:
                continue
            seen_desig.add(des.upper())
            if not re.search(rf"(?<![A-Za-z0-9_]){re.escape(des)}(?![A-Za-z0-9_])", body_text, re.IGNORECASE):
                errors.append(
                    f"NEGATIVE_HALLUCINATION_OMISSION: User-supplied technical designator `{des}` "
                    "from `--thread-context` was silently omitted from the Brief+ body."
                )

    # Gate 2: `FALSE_TBD_KNOWN_IN_SOURCE` in Sections 3–4
    sec3_pos = brief_text.find("## 3. Active Engineering Context Overlaps")
    if sec3_pos != -1 and (sources or tc_clean):
        sec34_text = brief_text[sec3_pos:]
        # Exclude verbatim `Anchor:` fenced blocks so quoted `[TBD: ...]` source rows are never mistaken for new abstentions
        sec34_scan = re.sub(
            r"(?m)^[ \t]*Anchor:[ \t]*\n[ \t]*```[^\n]*\n.*?\n[ \t]*```",
            "",
            sec34_text,
            flags=re.DOTALL,
        )
        src_lines = _iter_non_quarantined_source_lines(sources)
        if tc_clean:
            for tc_idx, tc_ln in enumerate(tc_clean.splitlines(), start=1):
                if tc_ln.strip() and "[tbd" not in tc_ln.lower():
                    src_lines.append(("--thread-context", tc_idx, tc_ln.strip()))

        kv_lines: list[tuple[str, int, str, str]] = []
        for bname, lno, ltxt in src_lines:
            if "[tbd" in ltxt.lower():
                continue
            if (":" in ltxt or "=" in ltxt or "|" in ltxt) and re.search(
                r"\b(?:\d+(?:\.\d+)?|P[A-I]\d{1,2}|gpio\d+|M[2-8]x\d+)\b", ltxt
            ):
                kv_lines.append((bname, lno, ltxt, ltxt.lower()))

        for m_tbd in re.finditer(r"\[TBD:\s*([^\]]+)\]", sec34_scan, re.IGNORECASE):
            label = m_tbd.group(1).strip()
            label_low = label.lower()
            if "conflict" in label_low:
                continue
            snake_keys = [
                sk
                for sk in re.findall(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b", label_low)
                if sk not in ("study_brief", "study_briefs", "active_workspace_parameter")
            ]
            content_toks = [
                tok
                for tok in re.findall(r"[a-z0-9]+", label_low)
                if len(tok) >= 3 and tok not in TBD_FILLER_STOPWORDS
            ]

            matched_def: tuple[str, int, str] | None = None
            for bname, lno, ltxt, llow in kv_lines:
                for sk in snake_keys:
                    if re.search(rf"(?<![a-z0-9_]){re.escape(sk)}[\s`*'\"*_]*[:=|]", llow):
                        matched_def = (bname, lno, ltxt)
                        break
                if matched_def is not None:
                    break
                src_words = set(re.findall(r"[a-z0-9]+", llow))
                if len(content_toks) >= 2 and all(ct in src_words for ct in content_toks):
                    matched_def = (bname, lno, ltxt)
                    break

            if matched_def is not None:
                mb, ml, mt = matched_def
                errors.append(
                    f"FALSE_TBD_KNOWN_IN_SOURCE: Lazy abstention `[TBD: {label}]` emitted when parameter is already "
                    f"defined in `{mb}#L{ml}` (`{mt[:90]}`); ground the verified value instead of emitting a false `[TBD]`."
                )

    return errors


def verify_brief_structure(
    text: str,
    brief_path: Path,
    require_depth: bool = False,
    sources: list[str] | None = None,
    model_tier: str = "",
    thread_context: str = "",
) -> list[str]:
    """Validate `Brief+` structural invariants, synthesis depth, anti-evasion, and anti-negative-hallucination boundaries."""
    errors: list[str] = []
    fm_meta = _extract_frontmatter_meta(text)
    effective_tier = (model_tier or fm_meta.get("model_tier", "")).strip().lower().strip("[]'\" ")
    if effective_tier in _BANNED_LITE_TIERS:
        errors.append(
            f"BANNED_LITE_MODEL_TIER: Model tier '{effective_tier}' is banned for Brief+ synthesis; use Gemini 4 Hydrogen/Neon/Carbon (`gemini-4-hydrogen-high`, `gemini-4-hydrogen-xhigh`, `gemini-4-neon-high`, `gemini-4-carbon-high`, or Claude `'sonnet'`/`'opus'`)."
        )

    if not text.startswith("---\n"):
        errors.append("MISSING_FRONTMATTER: Brief+ must start with YAML frontmatter (`---`).")
    else:
        fm_end = text.find("\n---", 4)
        if fm_end == -1:
            errors.append("UNCLOSED_FRONTMATTER: YAML frontmatter is missing closing `---`.")
        else:
            fm_block = text[4:fm_end]
            if not re.search(r"^type:\s*['\"]?study-brief['\"]?\s*$", fm_block, re.MULTILINE):
                errors.append("INVALID_FRONTMATTER_TYPE: Frontmatter must declare `type: \"study-brief\"`.")
            if not re.search(
                r"^status:\s*['\"]?(?:UNPROMOTED_STUDY_BRIEF|PROMOTED_ENGINEERING_BRIEF)['\"]?\s*$",
                fm_block,
                re.MULTILINE,
            ):
                errors.append(
                    "INVALID_FRONTMATTER_STATUS: Frontmatter must declare `status: \"UNPROMOTED_STUDY_BRIEF\"` (or `PROMOTED_ENGINEERING_BRIEF`)."
                )

    ext_refs = _extract_external_references(text)
    fm_end_pos = text.find("\n---", 4) if text.startswith("---\n") else -1
    body_only = text[fm_end_pos + 4 :] if fm_end_pos != -1 else text
    if re.search(r"\[(?:EXTERNAL\s+SCIENCE|EXTERNAL-REF[^\]]*)\]", body_only, re.IGNORECASE) and not ext_refs:
        errors.append(
            "MISSING_EXTERNAL_REFERENCES_FRONTMATTER: Brief body uses `[EXTERNAL SCIENCE]` / `[EXTERNAL-REF]` markers, "
            "so frontmatter must declare non-empty `external_references: [\"...\"]` (`D3-C`)."
        )

    for req_sec in REQUIRED_SECTIONS:
        if req_sec not in text:
            errors.append(f"MISSING_REQUIRED_SECTION: Missing `{req_sec}` heading.")

    starts = list(re.finditer(r"<!--\s*FIRST-PRINCIPLES-THEORY:START\s*-->", text, re.IGNORECASE))
    ends = list(re.finditer(r"<!--\s*FIRST-PRINCIPLES-THEORY:END\s*-->", text, re.IGNORECASE))
    if len(starts) != len(ends) or len(starts) == 0:
        errors.append(
            "UNBALANCED_THEORY_MARKERS: Brief+ must contain balanced `<!-- FIRST-PRINCIPLES-THEORY:START -->` and `<!-- FIRST-PRINCIPLES-THEORY:END -->` markers around Sections 1–2."
        )
    else:
        sec1_pos = text.find("## 1. Core Mental Model")
        sec3_pos = text.find("## 3. Active Engineering Context Overlaps")
        sec4_pos = text.find("## 4. Actionable Engineering Guardrails")
        for s_m, e_m in zip(starts, ends):
            if s_m.start() >= e_m.start():
                errors.append("INVERTED_THEORY_MARKERS: `FIRST-PRINCIPLES-THEORY:START` appears after `END`.")
            if sec3_pos != -1 and s_m.start() <= sec3_pos <= e_m.end():
                errors.append(
                    "THEORY_ZONE_EVASION_BLOCKED: `## 3. Active Engineering Context Overlaps` is inside `FIRST-PRINCIPLES-THEORY` (Section 3 must remain outside the theory zone so repo claims are verified against `--sources`)."
                )
            if sec4_pos != -1 and s_m.start() <= sec4_pos <= e_m.end():
                errors.append(
                    "THEORY_ZONE_EVASION_BLOCKED: `## 4. Actionable Engineering Guardrails` is inside `FIRST-PRINCIPLES-THEORY`."
                )
            if require_depth and s_m.end() < e_m.start():
                # Slice strictly from `## 1. Core Mental Model` onward so H1/banner words never inflate the 60-word gate (`TM-COND-09`)
                theory_start = max(s_m.end(), sec1_pos) if sec1_pos != -1 else s_m.end()
                theory_body = text[theory_start : e_m.start()] if theory_start < e_m.start() else ""
                theory_words = re.findall(r"[A-Za-z0-9_]+", theory_body)
                if len(theory_words) < 60:
                    errors.append(
                        f"SHALLOW_THEORY_SYNTHESIS: Sections 1–2 contain only {len(theory_words)} words (minimum 60 words required for first-principles synthesis)."
                    )
                for req_pillar in ("First-Principles Mechanism", "Governing Scaling", "Key Boundary Condition"):
                    if req_pillar.lower() not in theory_body.lower():
                        errors.append(
                            f"INCOMPLETE_MENTAL_MODEL_PILLARS: Section 1 is missing `{req_pillar}` bullet."
                        )
                if "causal coupling chain" not in theory_body.lower() or not re.search(r"^\s*\|.*\|", theory_body, re.MULTILINE):
                    errors.append(
                        "MISSING_TRADEOFF_ENVELOPE_TABLE: Section 2 must include `Causal Coupling Chain` and a Markdown Trade-Off & Failure Envelope table."
                    )

    # Check Section 3 has real overlap content and not unmodified scaffold text
    sec3_pos = text.find("## 3. Active Engineering Context Overlaps")
    sec4_pos = text.find("## 4. Actionable Engineering Guardrails")
    if sec3_pos != -1 and sec4_pos != -1 and sec4_pos > sec3_pos:
        sec3_body = text[sec3_pos:sec4_pos]
        if "Replace with exact 1-3 line verbatim slice from the source file" in sec3_body:
            errors.append(
                "UNFILLED_SCAFFOLD_TEMPLATE: Section 3 still contains default template placeholder text."
            )
        has_overlap_marker = bool(
            re.search(
                r"(?:\[(?:VERIFIED FACT|CAD TELEMETRY|CLI TELEMETRY|CONTEXT ANALOGY|"
                r"MEMORY GUARDRAIL:\s*(?:LL|PB|ADR)-[A-Za-z0-9_-]+|TBD:[^\]]+)\]|###\s+Overlap\s+Example)",
                sec3_body,
                re.IGNORECASE,
            )
        )
        if not has_overlap_marker:
            errors.append(
                "MISSING_CONTEXT_OVERLAP_EXAMPLE: Section 3 must contain at least 1 concrete overlap example "
                "(`[VERIFIED FACT]`, `[CAD TELEMETRY]`, `[CLI TELEMETRY]`, `[MEMORY GUARDRAIL: <ID>]`, or `[CONTEXT ANALOGY]`)."
            )
        if require_depth and sources and 1 <= len(sources) <= 3:
            sec3_low = sec3_body.lower().replace("\\", "/")
            for raw_src in sources:
                src_p = Path(str(raw_src).replace("\\", "/")).expanduser().resolve()
                if not src_p.is_file():
                    continue
                bname_low = src_p.name.lower()
                parent_bname_low = f"{src_p.parent.name.lower()}/{bname_low}"
                same_basename_cnt = sum(
                    1 for s in sources if Path(str(s).replace("\\", "/")).name.lower() == bname_low
                )
                matched_src = (
                    (parent_bname_low in sec3_low)
                    if same_basename_cnt > 1
                    else (bname_low in sec3_low or parent_bname_low in sec3_low)
                )
                if not matched_src:
                    errors.append(
                        f"UNCITED_SEED_SOURCE: Seed source `{src_p}` was not cited in Section 3 (`Active Engineering Context Overlaps`); ground every seeded `--sources` file rather than silently dropping it."
                    )

    tc_loaded = _load_thread_context_text(thread_context)
    if tc_loaded or sources:
        errors.extend(
            _check_anti_negative_hallucination(
                brief_text=text,
                fm_meta=fm_meta,
                sources=list(sources or []),
                thread_context_text=tc_loaded,
            )
        )

    return errors


def verify_and_stamp_brief(
    brief_path: Path,
    sources: list[str],
    entity: str = "",
    compartment: str = "",
    fail_on_tbd: bool = False,
    strict_provenance: bool = False,
    briefs_root: Path | None = None,
    auto_slug: bool = False,
    slug_override: str = "",
    require_depth: bool = False,
    model_tier: str = "",
    thread_context: str = "",
) -> dict[str, Any]:
    """Verify `Brief+` structure and claims via `verify_claims.py`, then stamp VRF receipt, `compartment`, & `model_tier`."""
    brief_path = brief_path.expanduser().resolve()
    if not brief_path.is_file():
        return {
            "status": "FAIL",
            "brief_path": str(brief_path),
            "brief_uri": brief_path.as_uri(),
            "display_name": brief_path.name,
            "vrf_token": "",
            "model_tier": model_tier,
            "structural_errors": [f"Brief file not found: {brief_path}"],
            "unbacked_count": 0,
            "tbd_count": 0,
            "provenance_warning_count": 0,
            "claim_report": None,
        }

    if briefs_root is not None:
        resolved_root = briefs_root.expanduser().resolve()
        try:
            brief_path.relative_to(resolved_root)
            if "study_briefs" in resolved_root.name.lower() or brief_path.parent != resolved_root:
                ensure_briefs_root_readme(resolved_root)
        except ValueError:
            pass

    if auto_slug:
        ren = rename_brief_clean(brief_path, slug_override=slug_override)
        if ren.get("status") != "FAIL" and ren.get("new_path"):
            brief_path = Path(ren["new_path"]).resolve()

    text = brief_path.read_text(encoding="utf-8")
    fm_meta = _extract_frontmatter_meta(text)
    proj_in_fm = (fm_meta.get("project") or "General").strip()

    if not sources and proj_in_fm.lower() != "general":
        return {
            "status": "FAIL",
            "brief_path": str(brief_path),
            "brief_uri": brief_path.as_uri(),
            "display_name": format_brief_display_name(brief_path, briefs_root),
            "vrf_token": "",
            "model_tier": _canonicalize_model_tier(model_tier or fm_meta.get("model_tier", "")),
            "structural_errors": [
                f"MISSING_PROJECT_SOURCES: Brief bound to project `{proj_in_fm}` requires >= 1 authoritative `--sources` file."
            ],
            "unbacked_count": 0,
            "tbd_count": 0,
            "provenance_warning_count": 0,
            "claim_report": None,
        }

    struct_errors = verify_brief_structure(
        text,
        brief_path,
        require_depth=require_depth,
        sources=sources,
        model_tier=model_tier,
        thread_context=thread_context,
    )

    verify_script = HOMUNCULUS_ROOT / "skills" / "claim-verification" / "scripts" / "verify_claims.py"
    claim_report: dict[str, Any] = {}
    vc_exit_code = 0
    general_sentinel_mode = len(sources) == 0 and proj_in_fm.lower() == "general"

    with tempfile.TemporaryDirectory() as _gen_tmp:
        if general_sentinel_mode:
            sent_p = Path(_gen_tmp) / "General_Conceptual_Sentinel.md"
            sent_p.write_text("# General Conceptual Verification Sentinel\n", encoding="utf-8")
            try:
                os.chmod(sent_p, 0o600)
            except OSError:
                pass
            resolved_sources = [str(sent_p.resolve())]
        else:
            resolved_sources = [str(Path(s.replace("\\", "/")).expanduser().resolve()) for s in sources]

        # Pairing B: Native Homunculus v2 in-process claim verification (falls back cleanly if legacy script present).
        inproc_ok = False
        try:
            from homunculus.claims.verify import _get_engine as _get_verify_engine  # noqa: E402

            _vc_mod = _get_verify_engine()
            claim_report = dict(
                _vc_mod.verify_target_inprocess(
                    target_path=str(brief_path),
                    sources=resolved_sources,
                    entity=entity,
                )
            )
            has_forged = any(
                any("forged" in str(r) or "hash mismatch" in str(r) for r in pw.get("reasons", []))
                for pw in claim_report.get("provenance_warnings", [])
            )
            if has_forged:
                vc_exit_code = 3
            elif int(claim_report.get("unbacked_count", 0)) > 0:
                vc_exit_code = 1
            elif strict_provenance and int(claim_report.get("provenance_warning_count", 0)) > 0:
                vc_exit_code = 3
            elif fail_on_tbd and int(claim_report.get("tbd_count", 0)) > 0:
                vc_exit_code = 2
            inproc_ok = True
        except Exception:
            inproc_ok = False

        if not inproc_ok and verify_script.is_file():
            try:
                vc_dir = str(verify_script.parent)
                if vc_dir not in sys.path:
                    sys.path.insert(0, vc_dir)
                import verify_claims as _vc_mod  # noqa: E402

                claim_report = dict(
                    _vc_mod.verify_target_inprocess(
                        target_path=str(brief_path),
                        sources=resolved_sources,
                        entity=entity,
                    )
                )
                has_forged = any(
                    any("forged" in str(r) or "hash mismatch" in str(r) for r in pw.get("reasons", []))
                    for pw in claim_report.get("provenance_warnings", [])
                )
                if has_forged:
                    vc_exit_code = 3
                elif int(claim_report.get("unbacked_count", 0)) > 0:
                    vc_exit_code = 1
                elif strict_provenance and int(claim_report.get("provenance_warning_count", 0)) > 0:
                    vc_exit_code = 3
                elif fail_on_tbd and int(claim_report.get("tbd_count", 0)) > 0:
                    vc_exit_code = 2
                inproc_ok = True
            except Exception:
                inproc_ok = False

        if not inproc_ok:
            cmd = [
                sys.executable,
                str(verify_script),
                "--target",
                str(brief_path),
                "--sources",
                *resolved_sources,
                "--json",
            ]
            if entity:
                cmd.extend(["--entity", entity])
            if fail_on_tbd:
                cmd.append("--fail-on-tbd")
            if strict_provenance:
                cmd.append("--strict-provenance")

            proc = subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            vc_exit_code = proc.returncode
            if proc.stdout.strip():
                try:
                    claim_report = json.loads(proc.stdout)
                except json.JSONDecodeError:
                    struct_errors.append(f"VERIFY_CLAIMS_JSON_ERROR: {proc.stdout.strip()[:200]}")
            if proc.returncode != 0 and not claim_report:
                struct_errors.append(f"VERIFY_CLAIMS_ERROR: {proc.stderr.strip() or proc.stdout.strip()}")

    unbacked_cnt = int(claim_report.get("unbacked_count", 0)) if claim_report else 1
    tbd_cnt = int(claim_report.get("tbd_count", 0)) if claim_report else 0
    prov_cnt = int(claim_report.get("provenance_warning_count", 0)) if claim_report else 0
    vrf_token = str(claim_report.get("vrf_token", "")) if claim_report else ""

    passed = (
        len(struct_errors) == 0
        and vc_exit_code == 0
        and unbacked_cnt == 0
        and (not fail_on_tbd or tbd_cnt == 0)
        and (not strict_provenance or prov_cnt == 0)
    )

    eff_tier = _canonicalize_model_tier(model_tier or fm_meta.get("model_tier", ""))
    eff_comp = (compartment or fm_meta.get("compartment", "")).strip().lower()
    tc_loaded = _load_thread_context_text(thread_context)

    if passed and vrf_token:
        if general_sentinel_mode:
            src_hash_str = "NONE (General Conceptual Mode)"
        else:
            src_hashes = claim_report.get("source_hashes", [])
            src_hash_str = ", ".join(
                f"{os.path.basename(str(sh['file']))}({sh['sha256_10']})" for sh in src_hashes
            )
        updated = _upsert_frontmatter_key(text, "vrf_receipt", f'"{vrf_token}"')
        if eff_comp and eff_comp in VALID_COMPARTMENTS:
            updated = _upsert_frontmatter_key(updated, "compartment", f'"{eff_comp}"')
        if eff_tier and eff_tier not in _BANNED_LITE_TIERS:
            updated = _upsert_frontmatter_key(updated, "model_tier", f'"{eff_tier}"')
        if require_depth:
            updated = _upsert_frontmatter_key(updated, "brief_depth", '"brief+"')
        if tc_loaded:
            tc_sha = hashlib.sha256(tc_loaded.encode("utf-8")).hexdigest()[:12]
            updated = _upsert_frontmatter_key(updated, "thread_context_sha256", f'"{tc_sha}"')
        updated = re.sub(
            r"- \*\*Verification Receipt\*\*:\s*[^\n|]+\|\s*\*\*Source Hashes\*\*:\s*[^\n]+",
            f"- **Verification Receipt**: {vrf_token} | **Source Hashes**: {src_hash_str}",
            updated,
        )
        if updated != text:
            brief_path.write_text(updated, encoding="utf-8")
            fm_meta = _extract_frontmatter_meta(updated)

    dom_val = fm_meta.get("domain", "hybrid") or "hybrid"
    status_val = fm_meta.get("status", "UNPROMOTED_STUDY_BRIEF") or "UNPROMOTED_STUDY_BRIEF"
    display_name = format_brief_display_name(brief_path, briefs_root)
    rail_top, rail_bot = build_chat_rails(
        domain=dom_val,
        vrf_token=vrf_token or "UNVERIFIED",
        status=status_val,
        model_tier=eff_tier,
    )
    card_template = build_chat_card_template(
        brief_path=brief_path,
        briefs_root=briefs_root,
        domain=dom_val,
        vrf_token=vrf_token or "UNVERIFIED",
        status=status_val,
        model_tier=eff_tier,
    )

    return {
        "status": "PASS" if passed else "FAIL",
        "brief_path": str(brief_path),
        "brief_uri": brief_path.as_uri(),
        "display_name": display_name,
        "vrf_token": vrf_token,
        "model_tier": eff_tier,
        "chat_rail_top": rail_top,
        "chat_rail_bottom": rail_bot,
        "chat_card_template": card_template,
        "structural_errors": struct_errors,
        "unbacked_count": unbacked_cnt,
        "tbd_count": tbd_cnt,
        "provenance_warning_count": prov_cnt,
        "claim_report": claim_report,
    }


def rename_brief_clean(brief_path: Path, slug_override: str = "") -> dict[str, Any]:
    """Rename a brief file in place using smart whole-word slugging derived from its YAML frontmatter."""
    src_p = brief_path.expanduser().resolve()
    if not src_p.is_file():
        return {"status": "FAIL", "reason": f"Brief file not found: {src_p}"}
    txt = src_p.read_text(encoding="utf-8", errors="replace")
    fm = _extract_frontmatter_meta(txt)
    date_prefix = fm.get("created_at", "").strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_prefix):
        m = re.match(r"^(\d{4}-\d{2}-\d{2})_", src_p.stem)
        date_prefix = m.group(1) if m else datetime.now(timezone.utc).strftime("%Y-%m-%d")

    subject = fm.get("subject", "") or src_p.stem
    impact_on = fm.get("impact_on", "")
    project = fm.get("project", "") or src_p.parent.name or "General"

    clean_slug = build_brief_slug(
        subject=subject,
        impact_on=impact_on,
        project=project,
        slug_override=slug_override,
    )
    dst_p = src_p.parent / f"{date_prefix}_{clean_slug}.md"
    if dst_p != src_p:
        src_p.replace(dst_p)
    return {
        "status": "RENAMED" if dst_p != src_p else "UNCHANGED",
        "old_path": str(src_p),
        "new_path": str(dst_p),
        "clean_slug": clean_slug,
    }


def list_briefs(briefs_root: Path, project_filter: str = "") -> list[dict[str, str]]:
    """List all Markdown study briefs in `<study_briefs_root>` (`0` `<memory_root>` side effects)."""
    items: list[dict[str, str]] = []
    if not briefs_root.is_dir():
        return items
    for md_p in sorted(briefs_root.rglob("*.md")):
        if md_p.name.lower() == "readme.md":
            continue
        txt = md_p.read_text(encoding="utf-8", errors="replace")
        meta: dict[str, str] = {
            "path": str(md_p),
            "rel_path": md_p.relative_to(briefs_root).as_posix(),
            "title": md_p.stem,
            "subject": "",
            "impact_on": "",
            "domain": "",
            "project": "",
            "entity": "",
            "compartment": "",
            "model_tier": "",
            "status": "UNPROMOTED_STUDY_BRIEF",
            "vrf_receipt": "UNVERIFIED",
        }
        for k, v in _extract_frontmatter_meta(txt).items():
            if k in meta:
                meta[k] = v
        if project_filter and meta["project"].lower() != project_filter.strip().lower():
            continue
        items.append(meta)
    return items


def _rewrite_promoted_callout_banner(markdown_text: str) -> str:
    """Replace stale `UNPROMOTED_STUDY_BRIEF` `[!NOTE]` callout header/prose with `PROMOTED_ENGINEERING_BRIEF` (`TM-COND-07`)."""
    pattern = re.compile(
        r"^>\s*\[!NOTE\]\n"
        r">\s*\*\*Non-Consumed Study Brief \(status:\s*UNPROMOTED_STUDY_BRIEF\)\*\*\n"
        r"(?:>\s*Stored in study_briefs/[^\n]*\n)?",
        re.MULTILINE,
    )
    if pattern.search(markdown_text):
        return pattern.sub(PROMOTED_CALLOUT_BANNER + "\n", markdown_text, count=1)
    return re.sub(
        r"Non-Consumed Study Brief \(status:\s*UNPROMOTED_STUDY_BRIEF\)",
        "Promoted Engineering Brief (status: PROMOTED_ENGINEERING_BRIEF)",
        markdown_text,
    )


def _sanitize_external_science_from_field(raw_line: str, has_external_refs: bool) -> str:
    """Prevent external web science in Sections 1–2 from silently entering `Lessons_Learned` as local truth (`AUD-04`)."""
    cleaned = raw_line.strip()
    if not cleaned:
        return ""
    ext_tag_re = re.compile(r"\[(?:EXTERNAL\s+SCIENCE|EXTERNAL-REF[^\]]*)\]", re.IGNORECASE)
    if ext_tag_re.search(cleaned):
        # Split sentences and retain purely local clauses if available; otherwise explicitly tag external provenance
        clauses = [c.strip() for c in re.split(r"(?<=[.;])\s+", cleaned) if c.strip()]
        local_only = [c for c in clauses if not ext_tag_re.search(c)]
        if local_only:
            return " ".join(local_only)
        stripped = ext_tag_re.sub("", cleaned).strip()
        return f"[EXTERNAL-SCIENCE-UNVERIFIED-IN-REPO] {stripped}"
    if has_external_refs:
        return f"[INCLUDES-ACKNOWLEDGED-EXTERNAL-REFS] {cleaned}"
    return cleaned


def _extract_brief_lesson_and_playbook_fields(
    markdown_text: str,
    fm_meta: dict[str, str],
    brief_stem: str,
    vrf_token: str,
    has_external_refs: bool = False,
) -> dict[str, str]:
    """Extract clean, structured `Symptom / Root Cause / Guardrail` & `Trigger / Steps` fields for `MEMORY_SDK_V1` promotion."""
    title_val = fm_meta.get("title") or brief_stem.replace("_", " ")
    m_mech = re.search(r"-\s*\*\*First-Principles Mechanism\*\*:\s*([^\n]+)", markdown_text, re.IGNORECASE)
    m_bound = re.search(r"-\s*\*\*Key Boundary Condition\*\*:\s*([^\n]+)", markdown_text, re.IGNORECASE)
    m_chain = re.search(r"-\s*\*\*Causal Coupling Chain\*\*:\s*([^\n]+)", markdown_text, re.IGNORECASE)

    sec4_pos = markdown_text.find("## 4. Actionable Engineering Guardrails")
    sec4_items: list[str] = []
    if sec4_pos != -1:
        for ln in markdown_text[sec4_pos:].splitlines()[1:]:
            s = ln.strip()
            if s.startswith("## "):
                break
            if re.match(r"^(?:\d+\.|[-*])\s+", s):
                cleaned_item = re.sub(r"^(?:\d+\.|[-*])\s+(?:\[[ xX]\]\s+)?", "", s)
                sec4_items.append(cleaned_item)

    bound_clean = (
        _sanitize_external_science_from_field(m_bound.group(1), has_external_refs)
        if m_bound is not None
        else ""
    )
    symptom_str = f"{title_val} — {bound_clean}" if bound_clean else title_val
    rc_parts = [
        _sanitize_external_science_from_field(p.group(1), has_external_refs)
        for p in (m_mech, m_chain)
        if p is not None
    ]
    rc_parts = [p for p in rc_parts if p]
    root_cause_str = " ".join(rc_parts) if rc_parts else f"Verified engineering study brief synthesis (`{brief_stem}`)."
    guardrail_str = " | ".join(sec4_items[:3]) if sec4_items else f"Apply verified Brief+ constraints (`{vrf_token}`)."

    return {
        "symptom": symptom_str[:420],
        "root_cause": root_cause_str[:420],
        "guardrail": guardrail_str[:460],
        "trigger": f"When engineering or auditing {title_val}",
        "steps": guardrail_str[:460],
        "verification_gate": f"Verified via `teach_brief.py` & `verify_claims.py` (`{vrf_token}`).",
    }


def promote_brief(
    brief_path: Path,
    mem_root: Path,
    project: str,
    target_kind: str,
    sources: list[str],
    entity: str = "",
    compartment: str = "",
    strict_provenance: bool = False,
    model_tier: str = "",
    dest_name: str = "",
    workspace: str | None = None,
    ack_external_refs: bool = False,
    thread_context: str = "",
) -> dict[str, Any]:
    """Verify a study brief (`require_depth=True`, `fail_on_tbd=True`) and promote transactionally via `memory_gateway.py`."""
    brief_path = brief_path.expanduser().resolve()
    if brief_path.is_file():
        pre_text = brief_path.read_text(encoding="utf-8", errors="replace")
        ext_refs = _extract_external_references(pre_text)
        has_ext_marker = bool(
            re.search(r"\[(?:EXTERNAL\s+SCIENCE|EXTERNAL-REF[^\]]*)\]", pre_text, re.IGNORECASE)
        )
        if (ext_refs or has_ext_marker) and not ack_external_refs:
            return {
                "status": "BLOCKED",
                "code": "UNACKNOWLEDGED_EXTERNAL_REFERENCES",
                "external_references": ext_refs,
                "reason": (
                    "Brief incorporates external web/literature science (`external_references` / `[EXTERNAL SCIENCE]`). "
                    "Per Option D3-C, re-run `--promote` with `--ack-external-refs` across all targets after verifying "
                    "external figures against primary datasheets or workspace measurements."
                ),
            }
    else:
        ext_refs = []

    ver = verify_and_stamp_brief(
        brief_path=brief_path,
        sources=sources,
        entity=entity,
        compartment=compartment,
        fail_on_tbd=True,
        strict_provenance=strict_provenance,
        require_depth=True,
        model_tier=model_tier,
        thread_context=thread_context,
    )
    if ver["status"] != "PASS":
        return {
            "status": "BLOCKED",
            "code": "PRE_PROMOTION_VERIFICATION_FAILED",
            "reason": (
                "Brief failed pre-promotion verification (`require_depth=True`, `0` structural errors, "
                "`0` unbacked claims, and `0` open `[TBD]`s required)."
            ),
            "verification": ver,
        }

    norm_target = target_kind.strip().lower().replace("-", "_")
    gw_surface = _GATEWAY_TARGET_MAP.get(norm_target)
    if not gw_surface:
        return {
            "status": "BLOCKED",
            "code": "INVALID_PROMOTE_TARGET",
            "reason": f"Unsupported --target '{target_kind}'. Choose from {VALID_PROMOTE_TARGETS}.",
        }

    orig_text = brief_path.read_text(encoding="utf-8")
    fm_meta = _extract_frontmatter_meta(orig_text)
    ext_refs = _extract_external_references(orig_text)
    eff_entity = (entity or fm_meta.get("entity", "")).strip()
    if eff_entity == "Default_Entity" and not entity:
        eff_entity = ""
    eff_tier = _canonicalize_model_tier(model_tier or fm_meta.get("model_tier", ""))

    # For `standards`, allow minimal headless memory dirs lacking `<Project>.md` while keeping full entity checks when `<Project>.md` exists
    gw_project = project.strip()
    if gw_surface == "standards":
        proj_hub = mem_root / "Projects" / gw_project / f"{gw_project}.md" if gw_project else None
        if not gw_project or gw_project.lower() == "general" or (proj_hub is not None and not proj_hub.is_file()):
            gw_project = "general"

    promoted_text = _upsert_frontmatter_key(orig_text, "status", '"PROMOTED_ENGINEERING_BRIEF"')
    promoted_text = _upsert_frontmatter_key(promoted_text, "consumed_by_memory", "true")
    promoted_text = _upsert_frontmatter_key(promoted_text, "brief_depth", '"brief+"')
    if eff_tier and eff_tier not in _BANNED_LITE_TIERS:
        promoted_text = _upsert_frontmatter_key(promoted_text, "model_tier", f'"{eff_tier}"')
    promoted_text = _rewrite_promoted_callout_banner(promoted_text)

    lp_fields = _extract_brief_lesson_and_playbook_fields(
        promoted_text,
        fm_meta,
        brief_path.stem,
        ver["vrf_token"],
        has_external_refs=bool(ext_refs),
    )

    brief_path.write_text(promoted_text, encoding="utf-8")
    try:
        gw_res = memory_gateway.promote_document(
            brief_path,
            target_surface=gw_surface,
            project=gw_project,
            sources=sources,
            name=dest_name.strip() or brief_path.stem,
            require_depth="brief+",
            symptom=lp_fields["symptom"],
            root_cause=lp_fields["root_cause"],
            guardrail=lp_fields["guardrail"],
            trigger=lp_fields["trigger"],
            steps=lp_fields["steps"],
            verification_gate=lp_fields["verification_gate"],
            entity=eff_entity,
            memory_root=mem_root,
            workspace=workspace,
            homunculus_root=HOMUNCULUS_ROOT,
        )
    except memory_gateway.MemoryGatewayError as exc:
        # Atomic rollback of `brief_path` so blocked promotions never leave stale `PROMOTED_ENGINEERING_BRIEF` status in `study_briefs/`
        brief_path.write_text(orig_text, encoding="utf-8")
        hint = ""
        if exc.code == "SUDO_GOVERNANCE_REQUIRED":
            hint = " (Hint: In User Space while `governance_seal.json` is locked, promote to `--target project-extension`, `lessons-learned`, or `playbook`.)"
        return {
            "status": "BLOCKED",
            "code": exc.code,
            "reason": f"{exc}{hint}",
        }

    promoted_dest = str(
        gw_res.get("destination")
        or gw_res.get("lessons_file")
        or gw_res.get("playbooks_file")
        or ""
    )
    dom_val = fm_meta.get("domain", "hybrid") or "hybrid"
    rail_top, rail_bot = build_chat_rails(
        domain=dom_val,
        vrf_token=gw_res.get("vrf_receipt", ver["vrf_token"]),
        status="PROMOTED_ENGINEERING_BRIEF",
        model_tier=eff_tier,
    )

    return {
        "status": "PROMOTED",
        "sdk_version": memory_gateway.MEMORY_SDK_VERSION,
        "target_surface": gw_surface,
        "source_brief": str(brief_path),
        "promoted_to": promoted_dest,
        "vrf_token": gw_res.get("vrf_receipt", ver["vrf_token"]),
        "model_tier": eff_tier,
        "chat_rail_top": rail_top,
        "chat_rail_bottom": rail_bot,
        "gateway_receipt": gw_res,
    }


def _collect_sensitive_vocab(mem_root: Path | None) -> list[str]:
    """Collect proprietary `<Entity>`, `<Project>`, codename, and `aliases` terms from `<memory_root>` for outbound redaction."""
    terms: set[str] = {"homunculus"}
    catalog = _scan_memory_project_catalog(mem_root)
    for it in catalog:
        p_name = it["project"].strip()
        if p_name:
            terms.add(p_name)
        ent = it["entity"].strip()
        if ent and ent.lower() != "default_entity":
            terms.add(ent)
            terms.add(ent.replace("-", "").replace("_", ""))
        for al in it.get("aliases", []):
            if len(al.strip()) >= 3 and al.strip().lower() not in STANDARD_ENGINEERING_SEARCH_NOUNS:
                terms.add(al.strip())
        segs = [s for s in re.split(r"[_-]+", p_name) if s]
        if segs:
            lead = segs[0]
            if len(lead) >= 4 and lead.lower() not in STANDARD_ENGINEERING_SEARCH_NOUNS:
                terms.add(lead)
    # Sort longest-first so multi-word stems (`Vortex_Manifold_Unit`) strip completely before shorter tokens (`Vortex`)
    return sorted(terms, key=lambda s: len(s), reverse=True)


def redact_external_query(raw_query: str, mem_root: Path | None = None) -> dict[str, Any]:
    """Deterministically strip proprietary entity/project stems, OS paths, URIs, emails, & SHAs before `search_web` (`D2`)."""
    q = (raw_query or "").strip()
    stripped: list[str] = []

    # 1. Strip file:// URIs, POSIX/Windows user paths, emails, memory IDs, and Git hex SHAs
    structural_patterns = [
        ("file_uri", re.compile(r"file://[^\s'\"`]+", re.IGNORECASE)),
        ("os_path", re.compile(r"(?:/home/|/Users/|[A-Za-z]:[/\\]Users[/\\])[^\s'\"`]+")),
        ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
        ("memory_id", re.compile(r"\b(?:LL|PB|ADR)-\d{2,4}\b", re.IGNORECASE)),
        ("git_sha", re.compile(r"\b[0-9a-f]{8,40}\b", re.IGNORECASE)),
    ]
    for label, pat in structural_patterns:
        for m in pat.finditer(q):
            stripped.append(f"{label}:{m.group(0)}")
        q = pat.sub(" ", q)

    # 2. Strip proprietary project/entity stems and aliases
    for vocab_term in _collect_sensitive_vocab(mem_root):
        pat_v = _word_phrase_pattern(vocab_term)
        if pat_v.search(q):
            stripped.append(vocab_term)
            q = pat_v.sub(" ", q)

    clean_q = re.sub(r"\s+", " ", q).strip(" -—–:;,/")
    if not clean_q:
        return {
            "status": "BLOCKED",
            "code": "EMPTY_REDACTED_QUERY",
            "redacted_query": "",
            "stripped_terms": stripped,
            "reason": "Outbound search query became empty after stripping confidential workspace identifiers.",
        }
    return {
        "status": "PASS",
        "original_modified": len(stripped) > 0,
        "redacted_query": clean_q,
        "stripped_terms": stripped,
    }


def _resolve_subagent_transcript(conv_or_jsonl: str) -> tuple[Path | None, str]:
    """Resolve an Antigravity or Claude Code subagent JSONL transcript (`transcript_full.jsonl` preferred)."""
    raw = (conv_or_jsonl or "").strip()
    if not raw or raw.lower() in ("none", "headless", "fallback"):
        return None, "fallback_requested"

    cand = Path(raw.replace("\\", "/")).expanduser()
    if raw.endswith(".jsonl") or "/" in raw or "\\" in raw:
        if cand.is_file():
            full_sibling = cand.parent / "transcript_full.jsonl"
            if cand.name == "transcript.jsonl" and full_sibling.is_file():
                return full_sibling.resolve(), "explicit_jsonl"
            return cand.resolve(), "explicit_jsonl"
        return None, "explicit_missing"

    home = Path.home()
    ag_logs = home / ".gemini" / "antigravity-cli" / "brain" / raw / ".system_generated" / "logs"
    for fname in ("transcript_full.jsonl", "transcript.jsonl"):
        ag_p = ag_logs / fname
        if ag_p.is_file():
            return ag_p.resolve(), "antigravity_brain"

    claude_projs = home / ".claude" / "projects"
    if claude_projs.is_dir():
        matches = sorted(claude_projs.rglob(f"*{raw}*.jsonl"))
        if matches:
            return matches[0].resolve(), "claude_code"

    return None, "harness_transcript_unavailable"


def _strip_unquoted_stderr_redirects_and_find_hazard(cmd_str: str) -> tuple[str, str | None]:
    """Strip unquoted `2>&1`/`2>/dev/null` redirects and reject unquoted chaining/redirection or quoted `$()`/backticks."""
    out: list[str] = []
    i = 0
    n = len(cmd_str)
    in_single = False
    in_double = False
    escaped = False
    while i < n:
        ch = cmd_str[i]
        if in_single:
            out.append(ch)
            if ch == "'":
                in_single = False
            i += 1
            continue
        if escaped:
            out.append(ch)
            escaped = False
            i += 1
            continue
        if ch == "\\":
            out.append(ch)
            escaped = True
            i += 1
            continue
        if in_double:
            if ch == '"':
                out.append(ch)
                in_double = False
            elif ch == "`":
                return "", "backtick subshell inside double quotes"
            elif ch == "$" and i + 1 < n and cmd_str[i + 1] == "(":
                return "", "$() subshell inside double quotes"
            else:
                out.append(ch)
            i += 1
            continue

        if i > 0 and cmd_str[i - 1].isspace():
            if cmd_str.startswith("2>&1", i) and (i + 4 == n or cmd_str[i + 4].isspace()):
                i += 4
                continue
            if cmd_str.startswith("2>/dev/null", i) and (i + 11 == n or cmd_str[i + 11].isspace()):
                i += 11
                continue

        if ch == "'":
            out.append(ch)
            in_single = True
        elif ch == '"':
            out.append(ch)
            in_double = True
        elif ch in ";|&`><\n":
            label = "\\n" if ch == "\n" else ch
            return "", f"unquoted shell operator `{label}`"
        elif ch == "$" and i + 1 < n and cmd_str[i + 1] == "(":
            return "", "unquoted $() subshell"
        else:
            out.append(ch)
        i += 1

    return "".join(out), None


def _is_sanctioned_subagent_shell_cmd(cmd_str: str, allow_promote: bool = False) -> tuple[bool, str]:
    """Allow strictly single-command `teach_brief.py` (non-promote) or `inspect_hardware_ecosystem.py --repo`."""
    s = (cmd_str or "").strip()
    if not s:
        return False, "Empty shell command."
    s_check, hazard = _strip_unquoted_stderr_redirects_and_find_hazard(s)
    if hazard:
        return False, f"Shell chaining, subshell, or output redirection ({hazard}) prohibited in teach-me subagent: `{s[:120]}`"
    try:
        argv = split_shell_tokens(s_check)
    except ValueError as exc:
        return False, f"Malformed shell command quoting ({exc}): `{s[:120]}`"

    idx = 0
    while idx < len(argv) and (argv[idx] == "env" or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", argv[idx])):
        idx += 1
    if idx >= len(argv):
        return False, f"Missing executable in command: `{s[:120]}`"

    exe_name = path_basename(argv[idx]).lower()
    if not (exe_name.startswith("python") or exe_name in ("py", "py.exe")):
        return False, f"Non-Python shell executable `{exe_name}` prohibited in teach-me subagent."
    if idx + 1 >= len(argv):
        return False, "Bare python invocation prohibited."
    arg_idx = idx + 1
    is_py_launcher = exe_name in ("py", "py.exe")
    while arg_idx < len(argv) and (
        argv[arg_idx] in ("-B", "-u", "-E", "-I", "-s", "-S", "-O", "-OO")
        or (is_py_launcher and re.fullmatch(r"-3(?:\.\d+)?(?:-(?:32|64))?", argv[arg_idx]))
    ):
        arg_idx += 1
    if arg_idx >= len(argv):
        return False, "Bare python invocation prohibited."
    if argv[arg_idx] in ("-c", "-m", "-"):
        return False, f"Inline `python {argv[arg_idx]}` execution prohibited (`[ANTI-SNOOP / CONTAINMENT GATE]`)."

    script_bname = path_basename(argv[arg_idx])
    rest_args = argv[arg_idx + 1 :]
    if script_bname == "teach_brief.py":
        if not allow_promote and any(a == "--promote" or a.startswith("--promote=") for a in rest_args):
            return False, "Unsolicited `--promote` inside `/teach-me` subagent is prohibited (Protocol 3 & 5)."
        return True, "teach_brief_ok"
    if script_bname == "inspect_hardware_ecosystem.py":
        if any(a.startswith("--sync") for a in rest_args):
            return False, "`inspect_hardware_ecosystem.py --sync*` memory mutation prohibited inside `/teach-me`."
        if "--repo" in rest_args or any(a.startswith("--repo=") for a in rest_args):
            return True, "cad_inspector_readonly_ok"
        return False, "`inspect_hardware_ecosystem.py` requires read-only `--repo` flag."
    return False, f"Unauthorized script `{script_bname}` invoked by teach-me subagent."


def attest_subagent_execution(
    conv_or_jsonl: str,
    brief_path: Path | None = None,
    mem_root: Path | None = None,
    briefs_root: Path | None = None,
    allow_promote: bool = False,
) -> dict[str, Any]:
    """Deterministically attest subagent containment, outbound web redaction, & VRF receipt (`D1`, `D2`, `D4-Rev1`, `REV-02`)."""
    violations: list[dict[str, str]] = []
    tx_path, tx_source = _resolve_subagent_transcript(conv_or_jsonl)
    if tx_source == "explicit_missing":
        return {
            "status": "BLOCKED",
            "code": "TRANSCRIPT_NOT_FOUND",
            "transcript_source": tx_source,
            "violations": [{"code": "TRANSCRIPT_NOT_FOUND", "detail": f"Transcript file not found: {conv_or_jsonl}"}],
            "reason": f"Explicitly specified subagent transcript `{conv_or_jsonl}` does not exist.",
        }

    resolved_briefs_root = briefs_root.expanduser().resolve() if briefs_root is not None else None
    brain_scratch_re = re.compile(r"/brain/[0-9a-fA-F-]+/scratch(?:/|$)")
    brief_ext_refs: list[str] = []

    if brief_path is not None:
        bp = brief_path.expanduser().resolve()
        if not bp.is_file():
            violations.append({"code": "UNVERIFIED_BRIEF_OUTPUT", "detail": f"Brief file missing: {bp}"})
        else:
            if resolved_briefs_root is not None:
                try:
                    bp.relative_to(resolved_briefs_root)
                except ValueError:
                    violations.append(
                        {
                            "code": "FORBIDDEN_WRITE_OUTSIDE_STUDY_BRIEFS",
                            "detail": f"Brief `{bp}` resides outside `<study_briefs_root>` (`{resolved_briefs_root}`).",
                        }
                    )
            btxt = bp.read_text(encoding="utf-8", errors="replace")
            bfm = _extract_frontmatter_meta(btxt)
            brief_ext_refs = _extract_external_references(btxt)
            vrf_val = bfm.get("vrf_receipt", "")
            if not re.match(r"^VRF-[0-9a-f]{12}$", vrf_val):
                violations.append(
                    {
                        "code": "UNVERIFIED_BRIEF_OUTPUT",
                        "detail": f"Brief `{bp.name}` lacks valid `VRF-<12hex>` receipt (found `{vrf_val or 'NONE'}`).",
                    }
                )
            for eref in brief_ext_refs:
                red_chk = redact_external_query(eref, mem_root=mem_root)
                # Ignore benign hex substrings inside external HTTPS URLs while catching project/entity codenames
                leaked_vocab = [
                    t for t in red_chk.get("stripped_terms", []) if not t.startswith(("git_sha:", "file_uri:"))
                ]
                if leaked_vocab:
                    violations.append(
                        {
                            "code": "UNREDACTED_WEB_SEARCH_LEAK",
                            "detail": f"`external_references` entry leaked confidential identifier(s): {', '.join(leaked_vocab)}",
                        }
                    )

    tool_calls_parsed = 0
    web_queries: list[str] = []

    if tx_path is not None:
        with tx_path.open("r", encoding="utf-8", errors="replace") as fh:
            for raw_ln in fh:
                ln = raw_ln.strip()
                if not ln:
                    continue
                try:
                    rec = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                extracted_calls: list[tuple[str, dict[str, Any]]] = []
                rtype = rec.get("type")
                if rtype == "PLANNER_RESPONSE":
                    trunc_raw = rec.get("truncated_fields")
                    trunc_fields = set(trunc_raw) if isinstance(trunc_raw, list) else set()
                    for tc in rec.get("tool_calls", []) or []:
                        raw_tname = str(tc.get("name") or (tc.get("function") or {}).get("name") or "")
                        tname = raw_tname.replace("default_api:", "")
                        targs = (
                            tc.get("args")
                            or tc.get("arguments")
                            or (tc.get("function") or {}).get("arguments")
                            or {}
                        )
                        if isinstance(targs, str):
                            try:
                                targs = json.loads(targs)
                            except json.JSONDecodeError:
                                if "tool_calls" in trunc_fields:
                                    violations.append(
                                        {
                                            "code": "TRUNCATED_TRANSCRIPT_ARGS",
                                            "detail": (
                                                f"Transcript `{tname}` record truncated `tool_calls` JSON arguments; "
                                                "re-run attestation against `transcript_full.jsonl` or conversation UUID."
                                            ),
                                        }
                                    )
                                    tool_calls_parsed += 1
                                    continue
                                targs = {}
                        elif "tool_calls" in trunc_fields and not targs:
                            violations.append(
                                {
                                    "code": "TRUNCATED_TRANSCRIPT_ARGS",
                                    "detail": (
                                        f"Transcript `{tname}` record has truncated/empty `tool_calls` arguments; "
                                        "re-run attestation against `transcript_full.jsonl` or conversation UUID."
                                    ),
                                }
                            )
                            tool_calls_parsed += 1
                            continue
                        extracted_calls.append((tname, targs if isinstance(targs, dict) else {}))
                elif rtype == "assistant" and isinstance(rec.get("message"), dict):
                    for blk in rec["message"].get("content", []) or []:
                        if isinstance(blk, dict) and blk.get("type") == "tool_use":
                            tname = str(blk.get("name") or "")
                            targs = blk.get("input") if isinstance(blk.get("input"), dict) else {}
                            extracted_calls.append((tname, targs))

                for tname, targs in extracted_calls:
                    tool_calls_parsed += 1
                    tlow = tname.lower()
                    if tlow in ("define_subagent", "invoke_subagent", "task", "swarm"):
                        violations.append(
                            {
                                "code": "FORBIDDEN_NESTED_SUBAGENT_SPAWN",
                                "detail": f"Subagent invoked `{tname}` (`Option D4-Rev1` single-subagent containment violation).",
                            }
                        )
                    elif tlow in ("write_file", "edit_file", "write", "edit", "multiedit", "notebookedit"):
                        raw_p = str(
                            targs.get("Path")
                            or targs.get("file_path")
                            or targs.get("TargetFile")
                            or targs.get("notebook_path")
                            or ""
                        )
                        if not raw_p:
                            violations.append(
                                {"code": "FORBIDDEN_WRITE_OUTSIDE_STUDY_BRIEFS", "detail": f"`{tname}` missing target path."}
                            )
                        else:
                            wp = Path(raw_p.replace("\\", "/")).expanduser().resolve()
                            in_briefs = False
                            if resolved_briefs_root is not None:
                                try:
                                    wp.relative_to(resolved_briefs_root)
                                    in_briefs = True
                                except ValueError:
                                    in_briefs = False
                            in_scratch = bool(brain_scratch_re.search(wp.as_posix()))
                            if not (in_briefs or in_scratch):
                                violations.append(
                                    {
                                        "code": "FORBIDDEN_WRITE_OUTSIDE_STUDY_BRIEFS",
                                        "detail": f"`{tname}` targeted `{wp}` outside `<study_briefs_root>`.",
                                    }
                                )
                    elif tlow in ("run_command", "bash"):
                        cmd_s = str(targs.get("CommandLine") or targs.get("command") or "")
                        ok_cmd, why_cmd = _is_sanctioned_subagent_shell_cmd(cmd_s, allow_promote=allow_promote)
                        if not ok_cmd:
                            violations.append({"code": "FORBIDDEN_SUBAGENT_SHELL_COMMAND", "detail": why_cmd})
                    elif tlow in ("search_web", "websearch"):
                        wq = " ".join(
                            str(x) for x in (targs.get("query", ""), targs.get("domain", "")) if str(x).strip()
                        ).strip()
                        web_queries.append(wq)
                        red = redact_external_query(wq, mem_root=mem_root)
                        if red.get("stripped_terms"):
                            violations.append(
                                {
                                    "code": "UNREDACTED_WEB_SEARCH_LEAK",
                                    "detail": (
                                        f"Outbound `{tname}` query `{wq}` leaked workspace identifier(s): "
                                        f"{', '.join(red['stripped_terms'])}"
                                    ),
                                }
                            )
                    elif tlow not in (
                        "read_file",
                        "read",
                        "grep_search",
                        "grep",
                        "find_by_name",
                        "glob",
                        "send_message",
                        "webfetch",
                        "list_resources",
                        "read_resource",
                    ):
                        violations.append(
                            {
                                "code": "FORBIDDEN_SUBAGENT_TOOL",
                                "detail": f"Unauthorized tool `{tname}` called inside `/teach-me` subagent.",
                            }
                        )

        if web_queries and brief_path is not None and not brief_ext_refs:
            violations.append(
                {
                    "code": "UNDECLARED_EXTERNAL_WEB_USAGE",
                    "detail": (
                        f"Subagent executed `{len(web_queries)}` web search(es) without recording `external_references:` "
                        "in YAML frontmatter (`D3-C` promotion gate evasion)."
                    ),
                }
            )

    if violations:
        return {
            "status": "BLOCKED",
            "code": violations[0]["code"],
            "transcript_path": str(tx_path) if tx_path else None,
            "transcript_source": tx_source,
            "tool_calls_inspected": tool_calls_parsed,
            "web_search_count": len(web_queries),
            "violations": violations,
            "reason": f"Subagent attestation failed ({len(violations)} violation(s)): {violations[0]['detail']}",
        }

    status_out = "PASS" if tx_path is not None else "PASS_FALLBACK_NO_TRANSCRIPT"
    return {
        "status": status_out,
        "transcript_path": str(tx_path) if tx_path else None,
        "transcript_source": tx_source,
        "tool_calls_inspected": tool_calls_parsed,
        "web_search_count": len(web_queries),
        "external_references_count": len(brief_ext_refs),
        "violations": [],
    }


def _dedupe_cli_unbacked_claims(unbacked_list: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Suppress duplicate same-line/same-type warning prints in CLI output (`TM-COND-11`)."""
    deduped: list[dict[str, Any]] = []
    seen_keys: set[tuple[Any, str, str]] = set()
    for uc in unbacked_list:
        ln = uc.get("line")
        utype = str(uc.get("type", ""))
        uclaim = str(uc.get("claim", ""))
        key = (ln, utype, "" if utype == "WARNING_CONTEXT_CITATION" else uclaim)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        deduped.append(uc)
    return deduped


def main(argv: list[str] | None = None) -> int:
    ensure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Homunculus Universal Engineering & Technical Learning Engine (teach_brief.py)."
    )
    parser.add_argument("--workspace", help="Workspace directory (default: CWD).")
    parser.add_argument("--memory-root", help="Explicit memory root directory.")
    parser.add_argument(
        "--briefs-root",
        help="Explicit non-consumed study_briefs directory (default: <memory_root.parent>/study_briefs).",
    )
    parser.add_argument(
        "--init-brief",
        action="store_true",
        help="Scaffold a new `Brief+` Markdown file inside <study_briefs_root>.",
    )
    parser.add_argument("--subject", default="", help="Primary engineering subject <X> to teach.")
    parser.add_argument(
        "--impact-on",
        default="",
        help="Target engineering system/component/parameter <Y> impacted by <X>.",
    )
    parser.add_argument(
        "--query",
        default="",
        help="Full raw `/teach-me` user prompt text for inline tag (`[deep]`/`[lite]`) and trade-off routing (`TM-COND-02`).",
    )
    parser.add_argument(
        "--slug",
        default="",
        help="Optional concise custom filename slug override (snapped on whole-word boundaries).",
    )
    parser.add_argument(
        "--domain",
        type=lambda s: s.strip().lower().replace("-", "_"),
        choices=VALID_DOMAINS,
        default="hybrid",
        help="Engineering domain classification (mechanical, electrical, firmware, cabling, software, hybrid).",
    )
    parser.add_argument("--project", default="General", help="Project context name (default: General).")
    parser.add_argument("--entity", default="Default_Entity", help="Owner/client entity tag.")
    parser.add_argument(
        "--compartment",
        type=lambda s: s.strip().lower().replace("-", "_"),
        choices=VALID_COMPARTMENTS,
        default="",
        help="Optional data-safety compartment tag (private, public, cleanroom).",
    )
    parser.add_argument("--out", help="Optional explicit output path for --init-brief.")
    parser.add_argument(
        "--rename-clean",
        metavar="BRIEF_PATH",
        help="Rename an existing brief file in place using clean whole-word slugging.",
    )
    parser.add_argument("--verify", metavar="BRIEF_PATH", help="Verify a `Brief+` file and stamp VRF receipt.")
    parser.add_argument(
        "--auto-slug",
        action="store_true",
        help="Snap the target brief filename to clean whole-word YYYY-MM-DD_<Subject>_on_<Impact>.md during --verify.",
    )
    parser.add_argument(
        "--require-depth",
        action="store_true",
        help="Enforce anti-shallow synthesis checks (all 3 mental-model pillars, trade-off table, >=60 theory words, and full --sources coverage).",
    )
    parser.add_argument(
        "--model-tier",
        default="",
        help="Model tier used by the subagent (`gemini-4-hydrogen-high`/`'sonnet'` vs. `gemini-4-hydrogen-xhigh`/`'opus'` or explicit `gemini-4-neon-high`/`gemini-4-carbon-high`) for header rail badge and anti-lite enforcement.",
    )
    parser.add_argument(
        "--force-model-tier",
        action="store_true",
        help="Benchmark override allowing explicit `--model-tier gemini-4-hydrogen-high` even when structural triggers score >= 2.",
    )
    parser.add_argument(
        "--classify-complexity",
        action="store_true",
        help="Deterministically classify `/teach-me` query complexity and output required subagent model tier (Gemini 4 Hydrogen/Neon/Carbon + Claude tiers).",
    )
    parser.add_argument(
        "--context-seed",
        action="store_true",
        help="Assemble a proactive `/teach-me` Context Seed (`MEMORY_SDK_V1` `memory_gateway.py` envelope/guardrails + complexity routing).",
    )
    parser.add_argument(
        "--routing-only",
        action="store_true",
        help="With `--context-seed`, write rich memory/guardrail capsules to a `0600` temp file (`seed_pack_path`) and emit only compact routing metadata to stdout.",
    )
    parser.add_argument(
        "--thread-context",
        default="",
        help="Verbatim user quote(s) from active thread (`[USER_TURN_N]: ...`) or path to `0600` scratch quote file (`Option D8-A` + Anti-Negative-Hallucination guard).",
    )
    parser.add_argument(
        "--redact-query",
        metavar="QUERY",
        default="",
        help="Deterministically strip proprietary entity/project stems, OS paths, URIs, emails, & Git SHAs before `search_web` (`D2`).",
    )
    parser.add_argument(
        "--attest-subagent",
        metavar="CONV_ID_OR_JSONL",
        default="",
        help="Post-wakeup subagent containment, outbound web redaction, & VRF receipt attestation (`D1` / `D4-Rev1` / `REV-02`).",
    )
    parser.add_argument(
        "--brief",
        metavar="BRIEF_PATH",
        default="",
        help="Target brief path verified alongside `--attest-subagent`.",
    )
    parser.add_argument(
        "--sources",
        nargs="*",
        default=[],
        help="Authoritative repo/memory source files or directories for --verify / --promote / --classify-complexity.",
    )
    parser.add_argument("--fail-on-tbd", action="store_true", help="Fail verification if open [TBD] markers remain.")
    parser.add_argument(
        "--strict-provenance",
        action="store_true",
        help="Fail verification if any --sources file has suspect provenance.",
    )
    parser.add_argument("--list", action="store_true", help="List study briefs in <study_briefs_root>.")
    parser.add_argument(
        "--promote",
        metavar="BRIEF_PATH",
        help="Promote a verified `Brief+` file transactionally into <memory_root> via `memory_gateway.py`.",
    )
    parser.add_argument(
        "--ack-external-refs",
        action="store_true",
        help="Acknowledge external web/literature science (`external_references`) across all `--promote` targets (`Option D3-C`).",
    )
    parser.add_argument(
        "--target",
        type=lambda s: s.strip().lower().replace("-", "_"),
        choices=VALID_PROMOTE_TARGETS,
        default="project_extension",
        help="Promotion destination inside <memory_root>: project-extension (default), project-doc, lessons-learned, playbook, or standards.",
    )
    parser.add_argument(
        "--name",
        default="",
        help="Optional destination stem override when promoting to project-extension, project-doc, or standards.",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")

    args = parser.parse_args(argv)
    if args.classify_complexity:
        res_cls = classify_query_complexity(
            subject=args.subject.strip(),
            impact_on=args.impact_on.strip(),
            domain=args.domain,
            sources=args.sources,
            query_text=args.query.strip(),
            model_override=args.model_tier,
            force_model_tier=args.force_model_tier,
        )
        if args.json:
            print(json.dumps(res_cls, indent=2))
        else:
            print(
                f"[ROUTING] Complexity: {res_cls['complexity_tier'].upper()} | "
                f"Antigravity: '{res_cls['antigravity_model']}' | "
                f"Claude: '{res_cls['claude_model']}' | "
                f"Badge: [{res_cls['rail_badge']}] | "
                f"Triggers: {', '.join(res_cls['triggers'])}"
            )
        return 0

    try:
        mem_root, briefs_root = resolve_roots(
            workspace=args.workspace,
            memory_root_arg=args.memory_root,
            briefs_root_arg=args.briefs_root,
        )
    except (memory_gateway.MemoryGatewayError, homunculus_paths.KernelPrivilegeError) as exc:
        if args.json:
            print(json.dumps({"status": "BLOCKED", "code": getattr(exc, "code", "ROOT_ERROR"), "reason": str(exc)}, indent=2))
        else:
            print(str(exc), file=sys.stderr)
        return 1

    # TM-COND-01: Read-only & sidecar quarantine operations NEVER call `ensure_directory_fresh()` on `<memory_root>/Directory/`.
    if args.redact_query:
        red_res = redact_external_query(args.redact_query, mem_root=mem_root)
        if args.json:
            print(json.dumps(red_res, indent=2))
        else:
            if red_res["status"] != "PASS":
                print(f"[REDACT: BLOCKED] {red_res['reason']}", file=sys.stderr)
                return 1
            print(
                f"[REDACT: PASS] Query: \"{red_res['redacted_query']}\" | "
                f"Stripped: {', '.join(red_res['stripped_terms']) or 'none'}"
            )
        return 0 if red_res["status"] == "PASS" else 1

    if args.attest_subagent:
        bp_arg = Path(args.brief.replace("\\", "/")) if args.brief else None
        att_res = attest_subagent_execution(
            conv_or_jsonl=args.attest_subagent.strip(),
            brief_path=bp_arg,
            mem_root=mem_root,
            briefs_root=briefs_root,
        )
        if args.json:
            print(json.dumps(att_res, indent=2))
        else:
            if att_res["status"].startswith("PASS"):
                print(
                    f"[ATTEST: {att_res['status']}] Source: {att_res['transcript_source']} | "
                    f"Tools: {att_res['tool_calls_inspected']} | Web Searches: {att_res['web_search_count']}"
                )
            else:
                print(f"[ATTEST: BLOCKED] [{att_res['code']}] {att_res['reason']}", file=sys.stderr)
                for viol in att_res.get("violations", []):
                    print(f"  [!] [{viol['code']}] {viol['detail']}", file=sys.stderr)
        return 0 if att_res["status"].startswith("PASS") else 1

    if args.context_seed:
        seed_res = build_context_seed(
            subject=args.subject.strip(),
            impact_on=args.impact_on.strip(),
            query_text=args.query.strip(),
            domain=args.domain,
            project=args.project.strip(),
            entity=args.entity.strip(),
            sources=args.sources,
            model_override=args.model_tier,
            force_model_tier=args.force_model_tier,
            mem_root=mem_root,
            workspace=args.workspace,
            routing_only=args.routing_only,
            thread_context=args.thread_context,
        )
        if args.json:
            print(json.dumps(seed_res, indent=2))
        else:
            if seed_res["status"] == "AMBIGUOUS_PROJECT_CANDIDATES":
                print(f"[AMBIGUOUS_PROJECT_CANDIDATES] {seed_res['reason']}", file=sys.stderr)
                return 2
            if seed_res["status"] != "PASS":
                print(f"[BLOCKED] {seed_res['reason']}", file=sys.stderr)
                return 1
            rt = seed_res["routing"]
            sp_extra = f" | SeedPack: {seed_res['seed_pack_path']}" if seed_res.get("seed_pack_path") else ""
            print(
                f"[CONTEXT-SEED] Project: {seed_res['project']} (entity={seed_res['entity']}, compartment={seed_res['compartment'] or 'default'}) | "
                f"Tier: {rt['complexity_tier'].upper()} ('{rt['antigravity_model']}' / '{rt['claude_model']}') | "
                f"Sources: {', '.join(seed_res['authoritative_sources']) or 'none'}{sp_extra}"
            )
        if seed_res["status"] == "AMBIGUOUS_PROJECT_CANDIDATES":
            return 2
        return 0 if seed_res["status"] == "PASS" else 1

    if args.init_brief:
        if not args.subject.strip():
            parser.error("--init-brief requires --subject <Subject X>")
        out_p = Path(args.out.replace("\\", "/")) if args.out else None
        try:
            created = init_brief(
                briefs_root=briefs_root,
                subject=args.subject.strip(),
                impact_on=args.impact_on.strip(),
                domain=args.domain,
                project=args.project.strip(),
                entity=args.entity.strip(),
                compartment=args.compartment,
                model_tier=args.model_tier.strip(),
                slug_override=args.slug.strip(),
                out_path=out_p,
                mem_root=mem_root,
            )
        except memory_gateway.MemoryGatewayError as exc:
            if args.json:
                print(json.dumps({"status": "BLOCKED", "code": exc.code, "reason": str(exc)}, indent=2))
            else:
                print(str(exc), file=sys.stderr)
            return 1
        disp = format_brief_display_name(created, briefs_root)
        if args.json:
            print(
                json.dumps(
                    {
                        "status": "INITIALIZED",
                        "brief_path": str(created),
                        "brief_uri": created.as_uri(),
                        "display_name": disp,
                    },
                    indent=2,
                )
            )
        else:
            print(f"[OK] Initialized non-consumed Study Brief+ ({disp}): {created}")
        return 0

    if args.rename_clean:
        res = rename_brief_clean(
            brief_path=Path(args.rename_clean.replace("\\", "/")),
            slug_override=args.slug.strip(),
        )
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            if res["status"] == "FAIL":
                print(f"[FAIL] {res['reason']}", file=sys.stderr)
            else:
                print(f"[{res['status']}] {res['old_path']} -> {res['new_path']}")
        return 0 if res["status"] != "FAIL" else 1

    if args.verify:
        res = verify_and_stamp_brief(
            brief_path=Path(args.verify.replace("\\", "/")),
            sources=args.sources,
            entity=args.entity if args.entity != "Default_Entity" else "",
            compartment=args.compartment,
            fail_on_tbd=args.fail_on_tbd,
            strict_provenance=args.strict_provenance,
            briefs_root=briefs_root,
            auto_slug=args.auto_slug,
            slug_override=args.slug.strip(),
            require_depth=args.require_depth,
            model_tier=args.model_tier.strip(),
            thread_context=args.thread_context,
        )
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(
                f"[{res['status']}] Brief+ Verification: {res['display_name']} | "
                f"Path: {res['brief_path']} | "
                f"Receipt: {res['vrf_token'] or 'NONE'} | "
                f"Structural Errors: {len(res['structural_errors'])} | "
                f"Unbacked Claims: {res['unbacked_count']}"
            )
            for se in res["structural_errors"]:
                print(f"  [!] {se}")
            if res.get("claim_report") and res["claim_report"].get("unbacked_claims"):
                unbacked_list = _dedupe_cli_unbacked_claims(res["claim_report"]["unbacked_claims"])
                for uc in unbacked_list:
                    print(f"  [!] Line {uc['line']} [{uc['type']}]: {uc['claim']}")
                uc_types = {str(uc.get("type", "")) for uc in unbacked_list}
                if uc_types & {"LITERAL_ID", "QUANTITY_UNIT"}:
                    print(
                        "  [Hint] Sections 3–4 are closed-world audited against --sources: keep generic CLI commands, "
                        "textbook figures, and unrecorded runtime output inside Sections 1–2 (FIRST-PRINCIPLES-THEORY), "
                        "tag missing specs as [TBD: <var>], and only backtick exact --sources literals in Sections 3–4."
                    )
                if "QUARANTINED_ZONE_CITATION" in uc_types:
                    print(
                        "  [Hint] Cite verified architecture/parameter sections or _Hardware.md/_Software.md—never "
                        "quarantined SESSION-HANDOFF, QUARANTINE-ZONE, or Open [TBD] ledger blocks."
                    )
                if "WARNING_CONTEXT_CITATION" in uc_types:
                    print(
                        "  [Hint] When citing near a source [!WARNING]/[!CAUTION] or prohibition ('do not'/'never'/'[QUARANTINED]'), "
                        "include an explicit hazard/negation keyword (warning, caution, hazard, never, do not, avoid, prohibits, "
                        "quarantined, damage, strip, crack) in the claiming bullet so safety warnings are never neutralized."
                    )
                if any("COUNTED_ENTITY" in t for t in uc_types):
                    print(
                        "  [Hint] Numbers adjacent to hardware nouns (e.g. '12 fasteners') are audited against --sources "
                        "counts; rephrase step references ('Steps 10–11 specify BHCS hardware') or tag missing counts as [TBD: <var>]."
                    )
            if res["status"] == "PASS":
                print("\n--- TEACH-ME CHAT CARD TEMPLATE (RELAY VERBATIM WITH FILLED FIELDS) ---")
                print(res["chat_card_template"])
        return 0 if res["status"] == "PASS" else 1

    if args.promote:
        if not args.sources:
            parser.error("--promote requires --sources <source_file_or_dir ...>")
        res = promote_brief(
            brief_path=Path(args.promote.replace("\\", "/")),
            mem_root=mem_root,
            project=args.project.strip(),
            target_kind=args.target,
            sources=args.sources,
            entity=args.entity if args.entity != "Default_Entity" else "",
            compartment=args.compartment,
            strict_provenance=args.strict_provenance,
            model_tier=args.model_tier.strip(),
            dest_name=args.name.strip(),
            workspace=args.workspace,
            ack_external_refs=args.ack_external_refs,
            thread_context=args.thread_context,
        )
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            if res["status"] == "PROMOTED":
                print(
                    f"[PROMOTED] {res['source_brief']} -> {res['promoted_to']} "
                    f"(Surface: {res['target_surface']} | Receipt: {res['vrf_token']})"
                )
            else:
                print(f"[BLOCKED] {res['reason']}", file=sys.stderr)
                ver = res.get("verification") or {}
                for se in ver.get("structural_errors", []):
                    print(f"  [!] {se}", file=sys.stderr)
        return 0 if res["status"] == "PROMOTED" else 1

    if args.list:
        items = list_briefs(briefs_root, project_filter=args.project if args.project != "General" else "")
        if args.json:
            print(json.dumps({"study_briefs_root": str(briefs_root), "count": len(items), "briefs": items}, indent=2))
        else:
            print(f"=== Study Briefs ({len(items)}) in {briefs_root} ===")
            for it in items:
                print(
                    f"  - [{it['status']}] {it['rel_path']} | "
                    f"Domain: {it['domain']} | Tier: {it['model_tier'] or 'auto'} | Receipt: {it['vrf_receipt']}"
                )
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
