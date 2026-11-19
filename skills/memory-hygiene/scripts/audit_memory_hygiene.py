#!/usr/bin/env python3
"""
Homunculus Ring-0 Engineering Memory Hygiene, Anti-Poisoning & Curation Auditor (`audit_memory_hygiene.py`).

Governing Priority Law:
    1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed
Supported Operating Systems:
    Windows, macOS, and Linux (100% Python 3.10+ standard library; zero third-party pip packages).

Provides two-speed deterministic memory hygiene enforcement:
  1. `--check-commit` (< 100 ms fast pre-commit gate): Blocks dead repository file anchors
     (with `git log --diff-filter=R` rename hints), stale `.py` CLI flags in active guardrails,
     active numeric parameter-spec divergences against authoritative project sources (while exempting
     `- **Historical Context (Inert Origin):**`), `TIER2` window cap breaches, and entity/project bleed
     inside `<memory_root>/Principles/`.
  2. `--audit` / `--suggest-promotions`: Full curation & lineage maturation scan across active lessons,
     `SUBSYSTEM-INVARIANTS`, `Version_Logs/*.md`, and `Principles/`, emitting a 5-Column Curation &
     Principle Promotion Proposal Table for mutual Engineer <-> AI review.

=== DEVELOPER & AI NAVIGATION MAP ===
  Owning Module : `skills/memory-hygiene/`
  Callers       : `skills/memory-hygiene/SKILL.md`, `skills/pre-commit-gate/SKILL.md`, `tests/test_v037_memory_hygiene.py`
  Callees       : `homunculus_paths.py`, `sync_memory.py`
  Contract      : `scripts/script_contracts.json` [`audit_memory_hygiene.py`]
  CLI Flags     : --memory-root, --workspace, --homunculus-root, --project, --repo, --repo-path, --check-commit, --audit, --suggest-promotions, --strict, --json
  Symbol Index  (jump directly via read_file StartLine/EndLine):
    - def _load_sync_memory_module (#L229-L254)      | def _resolve_memory_root (#L257-L283)
    - def _norm_spec_key (#L286-L288)                | def _norm_unit (#L291-L295)
    - def _extract_authoritative_spec_map (#L298-L386) | def _index_repo_files_and_flags (#L389-L430)
    - def _query_git_rename_map (#L433-L457)         | def _extract_active_guardrail_lines (#L460-L495)
    - def _is_exempt_file_token (#L498-L546)         | def audit_project_hygiene (#L549-L940)
    - def audit_principles_hygiene (#L943-L1046)     | def render_curation_table (#L1049-L1061)
    - def run_hygiene_audit (#L1064-L1138)           | def main (#L1141-L1212)
=== END NAVIGATION MAP ===
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Any

SCRIPT_DIR = Path(os.path.realpath(__file__)).resolve().parent
HOMUNCULUS_ROOT = SCRIPT_DIR.parents[2]
for _cand_p in (str(SCRIPT_DIR), str(HOMUNCULUS_ROOT / "scripts")):
    if _cand_p not in sys.path:
        sys.path.insert(0, _cand_p)

import homunculus_paths  # noqa: E402

_SYNC_MOD_MEMO: dict[str, Any] = {}

_INERT_HISTORY_LINE_RE = re.compile(
    r"^\s*(?:[-*]\s+)?\*\*(?:Historical Context\s*\(Inert Origin\)|Lineage|Lineage-Receipt|Superseded-By|Retirement Provenance[^*]*):\*\*",
    re.IGNORECASE,
)
_NON_GUARDRAIL_FIELD_RE = re.compile(
    r"^\s*(?:[-*]\s+)?\*\*(?:Scope|Symptom(?:\s*/\s*Trap)?|Root Cause|Hypothesis\s*/\s*Path Tried|"
    r"Why It Failed[^*]*|Decision Context\s*&\s*Options|Why Chosen Path Won[^*]*|"
    r"Bottleneck\s*/\s*Challenge|Mechanism\s*&\s*Measured Gain):\*\*",
    re.IGNORECASE,
)
_GUARDRAIL_FIELD_RE = re.compile(
    r"^\s*(?:[-*]\s+)?\*\*(?:Verified Resolution[^*]*|Permanent Guardrail[^*]*|Guardrail[^*]*|"
    r"Hardened Solution[^*]*|Transferable Lesson[^*]*|Transferable Rule[^*]*|"
    r"Reusable Pattern[^*]*|Ordered Execution Procedure[^*]*|Verification Gate[^*]*):\*\*",
    re.IGNORECASE,
)
_NEGATIVE_RETIRED_RE = re.compile(
    r"\b(?:retired|removed|deleted|banned|deprecated|superseded|replaced|legacy|formerly|"
    r"instead\s+of|rather\s+than|never\s+re-add|do\s+not|was\s+previously|previously|old)\b",
    re.IGNORECASE,
)
_DUAL_BOUND_ANCHOR_RE = re.compile(
    r"`([A-Za-z0-9_./-]+\.[A-Za-z0-9]{1,8})`\s*\(\[`[^`]+\.md`\]\([^)]+\)\)"
)
_BACKTICK_PATH_RE = re.compile(
    r"`([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+\.[A-Za-z0-9]{1,8}|[A-Za-z0-9_-]{3,}\.(?:py|sh|ps1|cfg|step|stp|stl|3mf|kicad_pcb|sch|rs|go|ts|js))`"
)
_PLACEHOLDER_FILE_STEMS = frozenset(
    {
        "example",
        "sample",
        "foo",
        "bar",
        "baz",
        "dummy",
        "placeholder",
        "template",
        "deliverable",
        "deliverable1",
        "deliverable2",
        "draft",
        "target",
        "source",
        "spec",
        "diagram",
        "report",
        "ab_comparison",
        "transcript",
        "script",
        "module",
        "part",
        "config",
    }
)
_VAULT_PREFIXES = (
    "memory/",
    "vault/",
    "projects/",
    "standards_and_specs/",
    "directory/",
    "tasks/",
    "templates/",
    "principles/",
    "archive/",
    "quarantine/",
    "extensions/",
    "diagrams/",
    "profile/",
    "study_briefs/",
    "addon_staging/",
    ".cache/",
    ".gemini/",
    ".claude/",
    ".cursor/",
    ".agents/",
)
_GENERIC_SPEC_KEYS_IGNORE = frozenset(
    {
        "line",
        "lines",
        "step",
        "steps",
        "tier",
        "rank",
        "date",
        "year",
        "month",
        "version",
        "schema_version",
        "count",
        "step_count",
        "stl_count",
        "firmware_count",
        "words",
        "word_count",
        "page",
        "pages",
        "index",
        "phase",
        "stage",
        "pass",
        "passes",
        "item",
        "items",
        "section",
        "sections",
        "score",
        "status",
        "mode",
        "type",
        "project_type",
        "last_synced",
        "created",
        "updated",
    }
)
_UNIT_ALIASES: dict[str, str] = {
    "degc": "c",
    "°c": "c",
    "celsius": "c",
    "c": "c",
    "degf": "f",
    "°f": "f",
    "vdc": "v",
    "vac": "v",
    "volts": "v",
    "volt": "v",
    "v": "v",
    "amps": "a",
    "amp": "a",
    "a": "a",
    "ma": "ma",
    "watts": "w",
    "watt": "w",
    "w": "w",
    "bytes": "b",
    "byte": "b",
    "b": "b",
    "kb": "kb",
    "mb": "mb",
    "mm": "mm",
    "cm": "cm",
    "ms": "ms",
    "sec": "s",
    "secs": "s",
    "s": "s",
    "hz": "hz",
    "khz": "khz",
    "mhz": "mhz",
    "rpm": "rpm",
    "%": "%",
    "pct": "%",
    "percent": "%",
}
_KV_SPEC_LINE_RE = re.compile(
    r"^\s*(?:[-*]\s*)?(?:\*\*|`)?([A-Za-z][A-Za-z0-9_ -]{2,40}?)(?:\*\*|`)?\s*[:=]\s*"
    r"`?([+-]?\d+(?:\.\d+)?)\s*(°?[A-Za-z%]{0,8})`?\s*(?:[#;(]|$)"
)
_MD_TABLE_KV_RE = re.compile(
    r"^\s*\|\s*(?:\*\*|`)?([A-Za-z][A-Za-z0-9_ /()-]{2,42}?)(?:\*\*|`)?\s*\|\s*"
    r"`?([+-]?\d+(?:\.\d+)?)\s*(°?[A-Za-z%]{0,8})`?\s*\|"
)
_GUARDRAIL_KV_CLAIM_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])`?([A-Za-z][A-Za-z0-9_]{2,38})`?\s*(?:[:=]|must\s+be|set\s+to|locked\s+at|pinned\s+at)\s*"
    r"`?([+-]?\d+(?:\.\d+)?)\s*(°?[A-Za-z%]{0,8})`?(?![A-Za-z0-9_./-])",
    re.IGNORECASE,
)


def _load_sync_memory_module(fw_root: Path) -> Any:
    """Load sibling `skills/project-memory/scripts/sync_memory.py` across repo and `--prefer-copy` layouts."""
    candidates = [
        fw_root / "skills" / "project-memory" / "scripts" / "sync_memory.py",
        SCRIPT_DIR.parents[1] / "project-memory" / "scripts" / "sync_memory.py",
        SCRIPT_DIR / "sync_memory.py",
    ]
    target: Path | None = None
    for cand in candidates:
        if cand.is_file():
            target = cand.resolve()
            break
    if target is None:
        raise FileNotFoundError("Could not locate `skills/project-memory/scripts/sync_memory.py`.")
    key = str(target)
    if key in _SYNC_MOD_MEMO:
        return _SYNC_MOD_MEMO[key]
    if str(target.parent) not in sys.path:
        sys.path.insert(0, str(target.parent))
    spec = importlib.util.spec_from_file_location("homunculus_sync_memory_hygiene", key)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load spec for `{target}`.")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _SYNC_MOD_MEMO[key] = mod
    return mod


def _resolve_memory_root(
    raw_mem: str | None,
    raw_ws: str | None,
    fw_root: Path,
) -> Path:
    if raw_mem:
        return Path(str(raw_mem).replace("\\", "/")).expanduser().resolve()
    env_m = os.environ.get("HOMUNCULUS_MEMORY_ROOT", "").strip()
    if env_m:
        return Path(env_m.replace("\\", "/")).expanduser().resolve()
    try:
        cfg = homunculus_paths.resolve_workspace_config(
            workspace_dir=str(raw_ws).replace("\\", "/") if raw_ws else None,
            homunculus_root=fw_root,
        )
        m_dir = str(cfg.get("memory_dir") or cfg.get("memory_root") or "").strip()
        if m_dir:
            cand = Path(m_dir).expanduser().resolve()
            if cand.is_dir():
                return cand
    except Exception:
        pass
    base = Path(str(raw_ws).replace("\\", "/")).expanduser().resolve() if raw_ws else Path.cwd().resolve()
    for sub in ("memory", "vault"):
        if (base / sub).is_dir():
            return (base / sub).resolve()
    return (base / "memory").resolve()


def _norm_spec_key(raw_key: str) -> str:
    k = re.sub(r"[^a-z0-9]+", "_", (raw_key or "").strip().lower()).strip("_")
    return k


def _norm_unit(raw_unit: str) -> str:
    u = (raw_unit or "").strip().lower()
    if not u:
        return ""
    return _UNIT_ALIASES.get(u, u)


def _extract_authoritative_spec_map(
    mem_root: Path,
    hub_path: Path,
    mounted_repo: Path | None,
    sm_mod: Any,
) -> dict[str, dict[str, Any]]:
    """
    Build a deterministic map of unambiguous single-valued `(param_key -> {val, unit, anchor})`
    from `<Project>.md` (outside quarantine/handoff), `_Hardware.md`, `_Software.md`, `BOM.md`, and `*.cfg`.
    """
    proj_name = hub_path.stem
    proj_dir = hub_path.parent
    candidates: list[tuple[Path, str, bool]] = [(hub_path, f"Projects/{proj_name}/{hub_path.name}", True)]
    for comp_s in (f"{proj_name}_Hardware.md", f"{proj_name}_Software.md"):
        cp = proj_dir / comp_s
        if cp.is_file():
            candidates.append((cp, f"Projects/{proj_name}/{comp_s}", False))
    if mounted_repo is not None and mounted_repo.is_dir():
        bom_p = mounted_repo / "BOM.md"
        if bom_p.is_file():
            candidates.append((bom_p, "BOM.md", False))
        cfg_count = 0
        for rw, dw, fw in os.walk(mounted_repo):
            dw[:] = [d for d in sorted(dw) if d not in sm_mod.IGNORED_TREE_DIRS and not d.startswith(".")]
            for fn in sorted(fw):
                if fn.lower().endswith(".cfg") and not fn.startswith("."):
                    fp = Path(rw) / fn
                    candidates.append((fp, fp.relative_to(mounted_repo).as_posix(), False))
                    cfg_count += 1
                    if cfg_count >= 16:
                        break
            if cfg_count >= 16:
                break

    raw_seen: dict[str, list[tuple[float, str, str]]] = {}
    for src_p, rel_lbl, filter_hub_zones in candidates:
        try:
            lines = src_p.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        fm_end = sm_mod._frontmatter_end_line(lines) if src_p.suffix.lower() == ".md" else 0
        in_fence = False
        in_quar = False
        for idx in range(fm_end, len(lines)):
            ln = lines[idx]
            s = ln.strip()
            lineno = idx + 1
            if src_p.suffix.lower() == ".md":
                if s.startswith("```"):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                if filter_hub_zones:
                    if "<!-- QUARANTINE-ZONE:START -->" in s or "<!-- SESSION-HANDOFF:START -->" in s:
                        in_quar = True
                        continue
                    if "<!-- QUARANTINE-ZONE:END -->" in s or "<!-- SESSION-HANDOFF:END -->" in s:
                        in_quar = False
                        continue
                    if in_quar or "[TBD" in ln or "[CONFLICT" in ln:
                        continue
            elif s.startswith(("#", ";")):
                continue

            matched_kv = _KV_SPEC_LINE_RE.match(ln) or _MD_TABLE_KV_RE.match(ln)
            if not matched_kv:
                continue
            k_norm = _norm_spec_key(matched_kv.group(1))
            if len(k_norm) < 4 or k_norm in _GENERIC_SPEC_KEYS_IGNORE:
                continue
            try:
                fval = float(matched_kv.group(2))
            except ValueError:
                continue
            u_norm = _norm_unit(matched_kv.group(3))
            raw_seen.setdefault(k_norm, []).append((fval, u_norm, f"{rel_lbl}#L{lineno}"))

    unambiguous: dict[str, dict[str, Any]] = {}
    for k_norm, occurrences in raw_seen.items():
        first_v, first_u, first_anc = occurrences[0]
        all_same = all(
            abs(v - first_v) <= 1e-6 and (not u or not first_u or u == first_u)
            for v, u, _a in occurrences[1:]
        )
        if all_same:
            eff_u = first_u or next((u for _v, u, _a in occurrences if u), "")
            unambiguous[k_norm] = {"value": first_v, "unit": eff_u, "anchor": first_anc}
    return unambiguous


def _index_repo_files_and_flags(
    mounted_repo: Path | None,
    fw_root: Path,
    sm_mod: Any,
) -> tuple[set[str], set[str], dict[str, set[str]], set[str]]:
    """Return `(repo_rel_paths_low, repo_basenames_low, py_flags_by_bname, fw_tool_basenames_low)`."""
    rel_paths_low: set[str] = set()
    bnames_low: set[str] = set()
    py_flags: dict[str, set[str]] = {}
    fw_bnames_low: set[str] = set()

    for sub in ("scripts", "skills", "addons"):
        s_dir = fw_root / sub
        if not s_dir.is_dir():
            continue
        for rw, dw, fw in os.walk(s_dir):
            dw[:] = [d for d in sorted(dw) if d not in sm_mod.IGNORED_TREE_DIRS and d != "tests"]
            for fn in fw:
                fw_bnames_low.add(fn.lower())
                if fn.endswith(".py"):
                    ast_info = homunculus_paths.inspect_python_ast_and_map(Path(rw) / fn)
                    fls = {str(x).strip() for x in (ast_info.get("cli_flags") or []) if str(x).startswith("--")}
                    if fls:
                        py_flags.setdefault(fn.lower(), set()).update(fls)

    if mounted_repo is not None and mounted_repo.is_dir():
        for rw, dw, fw in os.walk(mounted_repo):
            dw[:] = [d for d in sorted(dw) if d not in sm_mod.IGNORED_TREE_DIRS and not d.startswith(".")]
            for fn in fw:
                if fn.startswith(".") and fn not in (".homunculus.json", ".homunculus_brand.json"):
                    continue
                fp = Path(rw) / fn
                rel_p = fp.relative_to(mounted_repo).as_posix().lower()
                rel_paths_low.add(rel_p)
                bnames_low.add(fn.lower())
                if fn.endswith(".py"):
                    ast_info = homunculus_paths.inspect_python_ast_and_map(fp)
                    fls = {str(x).strip() for x in (ast_info.get("cli_flags") or []) if str(x).startswith("--")}
                    if fls:
                        py_flags.setdefault(fn.lower(), set()).update(fls)

    return rel_paths_low, bnames_low, py_flags, fw_bnames_low


def _query_git_rename_map(mounted_repo: Path | None) -> dict[str, str]:
    """Lazily query recent `git log --diff-filter=R` renames only when a dead file anchor is encountered."""
    if mounted_repo is None or not (mounted_repo / ".git").exists():
        return {}
    try:
        proc = subprocess.run(
            ["git", "-C", str(mounted_repo), "log", "-n", "60", "--diff-filter=R", "--name-status", "--pretty=format:"],
            capture_output=True,
            text=True,
            timeout=1.5,
            check=False,
        )
    except Exception:
        return {}
    if proc.returncode != 0:
        return {}
    rename_map: dict[str, str] = {}
    for ln in proc.stdout.splitlines():
        parts = ln.strip().split("\t")
        if len(parts) >= 3 and parts[0].startswith("R"):
            old_p = parts[1].strip()
            new_p = parts[2].strip()
            rename_map.setdefault(old_p.lower(), new_p)
            rename_map.setdefault(os.path.basename(old_p).lower(), new_p)
    return rename_map


def _extract_active_guardrail_lines(
    raw_lines: list[str],
    start_line: int,
    end_line: int,
) -> list[tuple[int, str]]:
    """
    Return `(lineno, line_text)` strictly for active Guardrail / Resolution / Transferable Rule lines,
    exempting `- **Historical Context (Inert Origin):**`, `Symptom`, `Root Cause`, `Lineage`, and fenced code blocks.
    """
    out: list[tuple[int, str]] = []
    in_fence = False
    in_guardrail_zone = False
    for offset, raw_ln in enumerate(raw_lines[start_line - 1 : end_line]):
        lineno = start_line + offset
        s = raw_ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not s or s.startswith("###"):
            continue
        if _INERT_HISTORY_LINE_RE.match(s):
            in_guardrail_zone = False
            continue
        if _NON_GUARDRAIL_FIELD_RE.match(s):
            in_guardrail_zone = False
            continue
        if _GUARDRAIL_FIELD_RE.match(s):
            in_guardrail_zone = True
            out.append((lineno, raw_ln))
            continue
        if not raw_ln.startswith("  ") and s.startswith("- **"):
            in_guardrail_zone = False
            continue
        if in_guardrail_zone:
            out.append((lineno, raw_ln))
    return out


def _is_exempt_file_token(
    cand: str,
    proj_name: str,
    proj_dir: Path,
    mem_root: Path,
    mounted_repo: Path | None,
    fw_root: Path,
    fw_tool_bnames_low: set[str],
) -> bool:
    c_clean = cand.strip().strip("`'\"").replace("\\", "/").lstrip("./")
    if not c_clean or "<" in c_clean or ">" in c_clean or "*" in c_clean or ".." in c_clean:
        return True
    c_low = c_clean.lower()
    if c_low.startswith(("http://", "https://", "file://", *_VAULT_PREFIXES)):
        return True
    bname_low = os.path.basename(c_low)
    stem_low = Path(bname_low).stem.lower()
    if stem_low in _PLACEHOLDER_FILE_STEMS:
        return True
    p_low = proj_name.lower()
    if bname_low in {
        f"{p_low}.md",
        f"{p_low}_lessons_learned.md",
        f"{p_low}_lessons_archive.md",
        f"{p_low}_playbooks.md",
        f"{p_low}_software.md",
        f"{p_low}_hardware.md",
        "agents.md",
        "claude.md",
        "gemini.md",
        "decision_profile.md",
        "engineering_principles.md",
        "directory_index.md",
        "standards_index.md",
        ".homunculus.json",
        "homunculus_safety.json",
    }:
        return True
    if (proj_dir / c_clean).exists() or (mem_root / c_clean).exists():
        return True
    is_repo_homunculus = (
        mounted_repo is not None
        and fw_root.is_dir()
        and mounted_repo.resolve() == fw_root.resolve()
    )
    if not is_repo_homunculus:
        if bname_low in fw_tool_bnames_low or (fw_root / c_clean).exists():
            return True
    return False


def audit_project_hygiene(
    mem_root: Path,
    proj_name: str,
    fw_root: Path,
    sm_mod: Any,
    *,
    repo_override: Path | None = None,
    check_commit_only: bool = False,
    suggest_promotions: bool = False,
) -> dict[str, Any]:
    """Audit a single project's active memory surfaces for dead anchors, spec drift, overcrowding, and promotion candidates."""
    hub_path, mounted_repo, fm, repo_stage = sm_mod.resolve_project_repo_state(mem_root, proj_name, repo_override)
    canonical_proj = hub_path.stem
    proj_dir = hub_path.parent
    defects: list[dict[str, Any]] = []
    advisories: list[dict[str, Any]] = []
    proposals: list[dict[str, str]] = []

    rel_paths_low, bnames_low, py_flags, fw_bnames_low = _index_repo_files_and_flags(mounted_repo, fw_root, sm_mod)
    spec_map = _extract_authoritative_spec_map(mem_root, hub_path, mounted_repo, sm_mod)
    git_renames: dict[str, str] | None = None

    def _lookup_rename(missing_tok: str) -> str:
        nonlocal git_renames
        if git_renames is None:
            git_renames = _query_git_rename_map(mounted_repo)
        m_low = missing_tok.replace("\\", "/").lstrip("./").lower()
        return git_renames.get(m_low) or git_renames.get(os.path.basename(m_low), "")

    def _check_repo_file_exists(cand_tok: str) -> bool:
        if mounted_repo is None or not mounted_repo.is_dir():
            return True
        c_norm = cand_tok.replace("\\", "/").lstrip("./").lower()
        if "/" in c_norm:
            return c_norm in rel_paths_low
        return c_norm in bnames_low

    ll_path = proj_dir / f"{canonical_proj}_Lessons_Learned.md"
    arch_path = proj_dir / "Archive" / f"{canonical_proj}_Lessons_Archive.md"
    pb_path = proj_dir / f"{canonical_proj}_Playbooks.md"
    p_books = sm_mod._iter_project_lesson_files(proj_dir, canonical_proj)
    max_page_b = int(sm_mod.MEMORY_SCORING_CONFIG.get("page_hard_max_bytes", 24576))
    unscoped_cap = int(sm_mod.MEMORY_SCORING_CONFIG.get("lessons_unscoped_tier2_max", 12))
    unscoped_soft = int(sm_mod.MEMORY_SCORING_CONFIG.get("lessons_unscoped_tier2_soft_warn", 10))
    per_scope_cap = int(sm_mod.MEMORY_SCORING_CONFIG.get("lessons_per_scope_max", 6))
    total_t2_cap = int(sm_mod.MEMORY_SCORING_CONFIG.get("lessons_total_tier2_max", 30))

    inv_covered_ids: set[str] = set()
    all_main_secs: list[dict[str, Any]] = []
    if p_books["main"]:
        if ll_path.is_file():
            ll_raw = ll_path.read_text(encoding="utf-8", errors="ignore")
            ll_lines = ll_raw.splitlines()
            inv_block = sm_mod.extract_marker_block(ll_raw, "SUBSYSTEM-INVARIANTS")
            inv_covered_ids = sm_mod._extract_invariant_covered_ll_ids(inv_block)

            # 1. Check SUBSYSTEM-INVARIANTS Must-Keep & Anchor columns (never Retired Bloat column [2])
            if inv_block and mounted_repo is not None and mounted_repo.is_dir():
                inv_start = 1
                for idx_l, raw_l in enumerate(ll_lines, start=1):
                    if "SUBSYSTEM-INVARIANTS:START" in raw_l:
                        inv_start = idx_l + 1
                        break
                for off_i, r_inv in enumerate(inv_block.splitlines()):
                    s_inv = r_inv.strip()
                    if not s_inv.startswith("|") or re.match(r"^\|\s*[-:]+\s*\|", s_inv):
                        continue
                    cells = [c.strip() for c in re.split(r"(?<!\\)\|", s_inv.strip("|"))]
                    if len(cells) < 4 or "Subsystem" in cells[0] or "Must-Keep" in cells[1]:
                        continue
                    lineno_inv = inv_start + off_i
                    for cell_txt in (cells[1], cells[3]):
                        for m_db in _DUAL_BOUND_ANCHOR_RE.finditer(cell_txt):
                            ftok = m_db.group(1)
                            if not _is_exempt_file_token(ftok, canonical_proj, proj_dir, mem_root, mounted_repo, fw_root, fw_bnames_low):
                                if not _check_repo_file_exists(ftok):
                                    ren = _lookup_rename(ftok)
                                    hint = f" (git rename detected -> `{ren}`)" if ren else ""
                                    defects.append({
                                        "code": "DEAD_REPO_FILE_ANCHOR",
                                        "file": str(ll_path),
                                        "line": lineno_inv,
                                        "lesson_id": "TIER1:SUBSYSTEM-INVARIANTS",
                                        "missing_target": ftok,
                                        "renamed_to": ren or None,
                                        "detail": f"`SUBSYSTEM-INVARIANTS` cites missing repo file `{ftok}`{hint}.",
                                    })

        # 2. Check TIER0 & decoupled TIER2 caps across ALL active paginated pages + per-page 24KB size budget
        for page_f in p_books["main"]:
            pg_raw = page_f.read_text(encoding="utf-8", errors="ignore")
            pg_bytes = len(pg_raw.encode("utf-8"))
            if not check_commit_only and pg_bytes > max_page_b:
                advisories.append({
                    "code": "LEGACY_OVERSIZED_PAGE_CEILING",
                    "file": str(page_f),
                    "line": 1,
                    "detail": (
                        f"`{page_f.name}` is `{pg_bytes:,} B` (`> {max_page_b:,} B` per-page target); "
                        "run `--migrate-option-d-plus` to slim Quick-Lookup tables or paginate."
                    ),
                })
            _mp, pg_secs, _ms = sm_mod._parse_lesson_sections(pg_raw, default_tier="TIER2")
            all_main_secs.extend(pg_secs)

        t0_secs = [s for s in all_main_secs if s["tier"] == "TIER0"]
        t2_secs = [s for s in all_main_secs if s["tier"] == "TIER2"]
        t2_unscoped = [s for s in t2_secs if not s.get("scope")]
        scope_counts: dict[str, int] = {}
        for s in t2_secs:
            sc = str(s.get("scope") or "").strip().lower()
            if sc:
                scope_counts[sc] = scope_counts.get(sc, 0) + 1
        over_scopes = {k: v for k, v in scope_counts.items() if v > per_scope_cap}

        if len(t0_secs) > 3 or len(t2_unscoped) > unscoped_cap or len(t2_secs) > total_t2_cap or over_scopes:
            scope_msg = f", `over_scope={over_scopes}` (max {per_scope_cap}/scope)" if over_scopes else ""
            defects.append({
                "code": "TIER2_CAP_BREACH",
                "file": str(ll_path if ll_path.is_file() else p_books["main"][0]),
                "line": 1,
                "lesson_id": canonical_proj,
                "detail": (
                    f"`{canonical_proj}` breaches active book cap: `TIER0={len(t0_secs)}/3`, "
                    f"`unscoped_TIER2={len(t2_unscoped)}/{unscoped_cap}`, `total_TIER2={len(t2_secs)}/{total_t2_cap}`{scope_msg}."
                ),
            })
        elif len(t2_unscoped) >= unscoped_soft:
            band = f"CRITICAL ({len(t2_unscoped)}/{unscoped_cap})" if len(t2_unscoped) >= unscoped_cap - 1 else f"WATCH ({len(t2_unscoped)}/{unscoped_cap})"
            advisories.append({
                "code": "TIER2_OVERCROWDING_CURATION_DUE",
                "file": str(ll_path if ll_path.is_file() else p_books["main"][0]),
                "line": 1,
                "detail": (
                    f"`{canonical_proj}` unscoped `TIER2` window is at `{band}` (`total={len(t2_secs)}/{total_t2_cap}`); "
                    "review oldest/stabilized entries for `TIER3` compaction or `Principles/` promotion."
                ),
            })
            for cand_s in t2_unscoped[:2]:
                cid = cand_s["id"]
                in_t1 = cid in inv_covered_ids
                act_str = (
                    "Compact to `TIER3` (`--compact-memory`) or `--promote-principle`"
                    if in_t1
                    else "Upsert `TIER1` invariant or `--promote-principle` before `TIER3` graduation"
                )
                proposals.append({
                    "id_and_tier": f"`{cid}` (`TIER2`)",
                    "archetype": f"`[{cand_s.get('archetype', 'trap').upper()}]`",
                    "signal": f"`TIER2` window `{band}` ({'mapped in TIER1' if in_t1 else 'unmapped in TIER1'})",
                    "proposed_action": act_str,
                    "destination_and_gate": f"`Archive/{canonical_proj}_Lessons_Archive.md` or `Principles/` (`--user-confirmed`)",
                })

    if not check_commit_only:
        for arch_f in p_books["archive"]:
            a_bytes = arch_f.stat().st_size
            if a_bytes > max_page_b:
                advisories.append({
                    "code": "LEGACY_OVERSIZED_PAGE_CEILING",
                    "file": str(arch_f),
                    "line": 1,
                    "detail": (
                        f"Archive `{arch_f.name}` is `{a_bytes:,} B` (`> {max_page_b:,} B` per-page ceiling); "
                        "run `--migrate-option-d-plus` to split into `*_Vol_NN.md` book pages."
                    ),
                })

    # 3. Scan active (`TIER0`–`TIER4`, non-`TIER5`) lesson & playbook sections across ALL paginated pages
    scan_targets: list[tuple[Path, str, str]] = (
        [(p, "TIER2", "main") for p in p_books["main"]]
        + [(p, "TIER3", "archive") for p in p_books["archive"]]
        + [(p, "TIER2", "playbooks") for p in p_books["playbooks"]]
    )
    for src_f, def_t, loc_lbl in scan_targets:
        if not src_f.is_file():
            continue
        raw_txt = src_f.read_text(encoding="utf-8", errors="ignore")
        raw_lines = raw_txt.splitlines()
        spans = sm_mod._parse_lessons_with_line_spans(
            src_f,
            mem_root,
            default_tier=def_t,
            location_label=loc_lbl,
            include_vectors=False,
            preloaded_text=raw_txt,
            retain_body_lines=True,
        )
        for sec in spans:
            stier = sec["tier"]
            if stier == "TIER5":
                continue
            sid = sec["id"]
            s_arch = sec.get("archetype", "trap")
            s_scope = str(sec.get("scope", "")).strip().lower()
            is_pattern_scoped = s_scope.startswith("pattern:")
            gr_lines = _extract_active_guardrail_lines(raw_lines, sec["start_line"], sec["end_line"])

            # 3a. Omnibus lesson advisory (audit mode)
            if not check_commit_only and loc_lbl == "main" and stier == "TIER2":
                body_words = sum(len(x.split()) for x in sec.get("_body_lines", []))
                if len(sec.get("touched_files", [])) >= 4 and body_words > 240:
                    advisories.append({
                        "code": "OMNIBUS_BUNDLED_LESSON",
                        "file": str(src_f),
                        "line": sec["start_line"],
                        "lesson_id": sid,
                        "detail": f"`{sid}` bundles `{len(sec['touched_files'])}` files and `{body_words}` words; consider splitting or scoping.",
                    })

            # 3b. Check file anchors, stale CLI flags, and numeric spec divergences on active Guardrail lines
            seen_missing_for_sec: set[str] = set()
            for lineno, gr_ln in gr_lines:
                has_neg = bool(_NEGATIVE_RETIRED_RE.search(gr_ln))

                # Dead repo file anchors
                if mounted_repo is not None and mounted_repo.is_dir() and not has_neg:
                    cand_files: list[str] = [m.group(1) for m in _DUAL_BOUND_ANCHOR_RE.finditer(gr_ln)]
                    if not is_pattern_scoped:
                        for m_bt in _BACKTICK_PATH_RE.finditer(gr_ln):
                            bt_tok = m_bt.group(1)
                            if bt_tok not in cand_files:
                                cand_files.append(bt_tok)
                    for ftok in cand_files:
                        if ftok.lower() in seen_missing_for_sec:
                            continue
                        if _is_exempt_file_token(ftok, canonical_proj, proj_dir, mem_root, mounted_repo, fw_root, fw_bnames_low):
                            continue
                        if not _check_repo_file_exists(ftok):
                            seen_missing_for_sec.add(ftok.lower())
                            ren = _lookup_rename(ftok)
                            hint = f" (git rename hint: `{ren}`)" if ren else ""
                            is_pb = loc_lbl == "playbooks" or sid.upper().startswith("PB-")
                            rem_cmd = (
                                f"Run `--update-playbook {sid}` (re-anchor to `{ren or 'live repo files'}`)."
                                if is_pb
                                else f"Run `--supersede-lesson {sid}` (re-anchor to `{ren or '<Project>.md --scope pattern:<topic>'}`)."
                            )
                            prop_act = (
                                (f"`--update-playbook {sid}` -> re-anchor to `{ren}`" if ren else f"`--update-playbook {sid}` (update steps/files in place)")
                                if is_pb
                                else (
                                    f"`--supersede-lesson {sid}` -> re-anchor to `{ren}`"
                                    if ren
                                    else f"`--supersede-lesson {sid}` (`--scope pattern:<topic>`) or retire `TIER5`"
                                )
                            )
                            dest_gate = (
                                f"`{canonical_proj}_Playbooks.md` (`{stier}`, in-place `--update-playbook`)"
                                if is_pb
                                else f"`Archive/{canonical_proj}_Lessons_Archive.md` (`TIER5`) + new `LL` (`--user-confirmed`)"
                            )
                            defects.append({
                                "code": "DEAD_REPO_FILE_ANCHOR",
                                "file": str(src_f),
                                "line": lineno,
                                "lesson_id": sid,
                                "missing_target": ftok,
                                "renamed_to": ren or None,
                                "detail": f"Active `{stier}` guardrail `{sid}` references missing repo file `{ftok}`{hint}. {rem_cmd}",
                            })
                            proposals.append({
                                "id_and_tier": f"`{sid}` (`{stier}`)",
                                "archetype": "`[PLAYBOOK]`" if is_pb else f"`[{s_arch.upper()}]`",
                                "signal": f"`DEAD_REPO_FILE_ANCHOR`: `{ftok}` missing{hint}",
                                "proposed_action": prop_act,
                                "destination_and_gate": dest_gate,
                            })

                # Dead CLI flags on `.py` scripts (active TIER0-TIER2)
                if stier in ("TIER0", "TIER1", "TIER2") and not has_neg and ".py" in gr_ln and "--" in gr_ln:
                    for seg in re.split(r"(?=\b[A-Za-z0-9_.-]+\.py\b)", gr_ln):
                        m_seg = re.match(r"^([A-Za-z0-9_.-]+\.py)\b(.*)", seg)
                        if not m_seg:
                            continue
                        s_key = m_seg.group(1).lower()
                        valid_fls = py_flags.get(s_key)
                        if not valid_fls:
                            continue
                        m_cmd = re.match(r"^([^`\n|;]+)", m_seg.group(2))
                        cmd_slice = m_cmd.group(1) if m_cmd else m_seg.group(2)
                        for fl_m in re.finditer(r"(?<![A-Za-z0-9_-])(--[a-z][a-z0-9-]{1,})\b", cmd_slice):
                            fl_name = fl_m.group(1)
                            if fl_name not in valid_fls:
                                defects.append({
                                    "code": "DEAD_REPO_SYMBOL_OR_FLAG",
                                    "file": str(src_f),
                                    "line": lineno,
                                    "lesson_id": sid,
                                    "detail": (
                                        f"Active `{stier}` guardrail `{sid}` invokes `{m_seg.group(1)} ... {fl_name}`, "
                                        f"which is absent from live `{m_seg.group(1)}` AST `cli_flags`."
                                    ),
                                })

                # Active numeric parameter-spec divergence against authoritative project sources
                if spec_map and not has_neg:
                    for m_kv in _GUARDRAIL_KV_CLAIM_RE.finditer(gr_ln):
                        k_claim = _norm_spec_key(m_kv.group(1))
                        auth_rec = spec_map.get(k_claim)
                        if auth_rec is None:
                            continue
                        try:
                            v_claim = float(m_kv.group(2))
                        except ValueError:
                            continue
                        u_claim = _norm_unit(m_kv.group(3))
                        u_auth = auth_rec["unit"]
                        if u_claim and u_auth and u_claim != u_auth:
                            continue
                        if abs(v_claim - float(auth_rec["value"])) > 1e-6:
                            defects.append({
                                "code": "ACTIVE_NUMERIC_SPEC_DIVERGENCE",
                                "file": str(src_f),
                                "line": lineno,
                                "lesson_id": sid,
                                "parameter": k_claim,
                                "memory_value": v_claim,
                                "authoritative_value": auth_rec["value"],
                                "authoritative_anchor": auth_rec["anchor"],
                                "detail": (
                                    f"Active `{stier}` guardrail `{sid}` states `{m_kv.group(1)} = {m_kv.group(2)}"
                                    f"{(' ' + m_kv.group(3)) if m_kv.group(3) else ''}`, diverging from authoritative "
                                    f"`{auth_rec['value']}{(' ' + u_auth) if u_auth else ''}` at `{auth_rec['anchor']}`."
                                ),
                            })
                            proposals.append({
                                "id_and_tier": f"`{sid}` (`{stier}`)",
                                "archetype": f"`[{s_arch.upper()}]`",
                                "signal": f"`ACTIVE_NUMERIC_SPEC_DIVERGENCE` on `{k_claim}` (`{v_claim}` vs `{auth_rec['value']}`)",
                                "proposed_action": f"`--supersede-lesson {sid}` (move historical `{v_claim}` to `Historical Context`)",
                                "destination_and_gate": f"`{auth_rec['anchor']}` verified (`--user-confirmed`)",
                            })

            # 3c. Mutual `[PROMOTION_SUGGESTED]` candidate scan (`--suggest-promotions`)
            if suggest_promotions and loc_lbl in ("main", "archive") and stier in ("TIER0", "TIER2", "TIER3"):
                gr_joined = " ".join(txt for _ln, txt in gr_lines)
                if len(gr_joined.split()) >= 12 and "Initial Dual-Mode Memory Onboarding" not in sec["title"]:
                    bleed_toks = sm_mod._scan_principle_entity_bleed(mem_root, f"{sec['title']}\n{gr_joined}")
                    decontam_note = (
                        "Ready (0 entity/project tokens)"
                        if not bleed_toks
                        else f"Sanitize `{', '.join(bleed_toks[:3])}` -> generic domain terms"
                    )
                    advisories.append({
                        "code": "PROMOTION_SUGGESTED",
                        "file": str(src_f),
                        "line": sec["start_line"],
                        "lesson_id": sid,
                        "archetype": s_arch,
                        "decontamination_status": decontam_note,
                        "detail": f"[PROMOTION_SUGGESTED] `{sid}` (`[{s_arch.upper()}]`) candidate for `Principles/` ({decontam_note}).",
                    })
                    if len([p for p in proposals if "PROMOTION_SUGGESTED" in p["signal"]]) < 4:
                        proposals.append({
                            "id_and_tier": f"`{sid}` (`{stier}`)",
                            "archetype": f"`[{s_arch.upper()}]`",
                            "signal": f"`[PROMOTION_SUGGESTED]` ({decontam_note})",
                            "proposed_action": f"`--promote-principle {sid}` (`--keep-source-active` or `--retire-source`)",
                            "destination_and_gate": "`Principles/Engineering_Principles.md` (`--user-confirmed`)",
                        })

    # 4. Scan `Projects/<Project>/Version_Logs/*.md` in `--audit` mode for unharvested dead-ends / trade-offs / wins
    if not check_commit_only:
        vlogs_dir = proj_dir / "Version_Logs"
        if vlogs_dir.is_dir():
            harvest_rx = re.compile(
                r"\b(dead[- ]end|abandoned|rejected\s+option|trade[- ]off|why\s+chosen|measured\s+speedup|latency\s+drop)\b",
                re.IGNORECASE,
            )
            for vf in sorted(vlogs_dir.glob("*.md"))[:8]:
                vtxt = vf.read_text(encoding="utf-8", errors="ignore")
                m_hv = harvest_rx.search(vtxt)
                if m_hv and not re.search(r"\b(?:LL|PRIN)-(?:[A-Z0-9]+-)?\d+\b", vtxt):
                    advisories.append({
                        "code": "UNHARVESTED_WORKLOG_ARCHETYPE",
                        "file": str(vf),
                        "line": 1,
                        "detail": (
                            f"Version log `{vf.name}` mentions `{m_hv.group(1)}` without a linked `LL-*` / `PRIN-*` ID; "
                            "consider harvesting via `--add-lesson --archetype {dead-end,trade-off,win}`."
                        ),
                    })

    return {
        "project": canonical_proj,
        "repo_stage": repo_stage,
        "mounted_repo": str(mounted_repo) if mounted_repo else "",
        "defects": defects,
        "advisories": advisories,
        "proposals": proposals,
    }


def audit_principles_hygiene(mem_root: Path, sm_mod: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Verify paginated `<memory_root>/Principles/` zero-entity-bleed invariants and active book caps."""
    defects: list[dict[str, Any]] = []
    advisories: list[dict[str, Any]] = []
    p_books = sm_mod._iter_principles_files(mem_root)
    if not (p_books["active"] or p_books["archive"]):
        return defects, advisories

    t0_total = 0
    t2_un_total = 0
    t2_total = 0
    unscoped_cap = int(sm_mod.MEMORY_SCORING_CONFIG.get("principles_unscoped_tier2_max", 15))
    total_cap = int(sm_mod.MEMORY_SCORING_CONFIG.get("principles_total_tier2_max", 24))
    max_page_b = int(sm_mod.MEMORY_SCORING_CONFIG.get("page_hard_max_bytes", 24576))
    for pf, is_main in ([(p, True) for p in p_books["active"]] + [(p, False) for p in p_books["archive"]]):
        raw = pf.read_text(encoding="utf-8", errors="ignore")
        fm, body = sm_mod.parse_stdlib_frontmatter(raw)
        if (
            str(fm.get("entity", "")).strip().lower() != "shared"
            or str(fm.get("compartment", "")).strip().lower() != "cleanroom"
            or fm.get("authoritative") is not False
        ):
            defects.append({
                "code": "INVALID_PRINCIPLES_FRONTMATTER",
                "file": str(pf),
                "line": 1,
                "detail": f"`{pf.name}` must declare `entity: \"shared\"`, `compartment: \"cleanroom\"`, and `authoritative: false`.",
            })
        bleed = sm_mod._scan_principle_entity_bleed(mem_root, body)
        if bleed:
            defects.append({
                "code": "PRINCIPLE_ENTITY_BLEED_BLOCKED",
                "file": str(pf),
                "line": 1,
                "bleed_tokens": bleed,
                "detail": f"`{pf.relative_to(mem_root).as_posix()}` contains entity/project/path bleed token(s): `{', '.join(bleed)}`.",
            })
        if is_main:
            _pp, p_secs, _ps = sm_mod._parse_lesson_sections(raw, default_tier="TIER2")
            t0_total += sum(1 for s in p_secs if s["tier"] == "TIER0")
            t2_total += sum(1 for s in p_secs if s["tier"] == "TIER2")
            t2_un_total += sum(1 for s in p_secs if s["tier"] == "TIER2" and not s.get("scope"))
            if len(raw.encode("utf-8")) > max_page_b:
                advisories.append({
                    "code": "LEGACY_OVERSIZED_PAGE_CEILING",
                    "file": str(pf),
                    "line": 1,
                    "detail": f"`{pf.name}` exceeds `{max_page_b:,} B`; paginate into `Principles/Pages/`.",
                })
    if t0_total > 3 or t2_un_total > unscoped_cap or t2_total > total_cap:
        defects.append({
            "code": "TIER2_CAP_BREACH",
            "file": str(p_books["active"][0] if p_books["active"] else mem_root / "Principles" / "Engineering_Principles.md"),
            "line": 1,
            "detail": (
                f"`Principles/` exceeds book cap (`TIER0={t0_total}/3`, "
                f"`unscoped_TIER2={t2_un_total}/{unscoped_cap}`, `total_TIER2={t2_total}/{total_cap}`)."
            ),
        })
    elif t2_un_total >= max(1, unscoped_cap - 2) or t2_total >= max(1, total_cap - 4):
        advisories.append({
            "code": "TIER2_OVERCROWDING_CURATION_DUE",
            "file": str(p_books["active"][0]),
            "line": 1,
            "detail": f"`Principles/` approaching cap (`unscoped={t2_un_total}/{unscoped_cap}`, `total={t2_total}/{total_cap}`).",
        })

    hr_books = sm_mod._iter_host_runtime_files(mem_root)
    hr_t2_total = 0
    max_hr = int(sm_mod.MEMORY_SCORING_CONFIG.get("host_runtime_total_tier2_max", 30))
    for hf, is_hr_main in ([(p, True) for p in hr_books["active"]] + [(p, False) for p in hr_books["archive"]]):
        raw_h = hf.read_text(encoding="utf-8", errors="ignore")
        fm_h, body_h = sm_mod.parse_stdlib_frontmatter(raw_h)
        if (
            str(fm_h.get("entity", "")).strip().lower() != "shared"
            or str(fm_h.get("compartment", "")).strip().lower() != "private"
            or fm_h.get("authoritative") is not False
        ):
            defects.append({
                "code": "INVALID_HOST_RUNTIME_FRONTMATTER",
                "file": str(hf),
                "line": 1,
                "detail": f"`{hf.name}` must declare `entity: \"shared\"`, `compartment: \"private\"`, and `authoritative: false`.",
            })
        h_bleed = sm_mod._scan_host_runtime_bleed(mem_root, body_h)
        if h_bleed:
            defects.append({
                "code": "HOST_RUNTIME_ENTITY_BLEED",
                "file": str(hf),
                "line": 1,
                "bleed_tokens": h_bleed,
                "detail": f"`{hf.relative_to(mem_root).as_posix()}` contains client/hardware/secret bleed: `{', '.join(h_bleed)}`.",
            })
        if is_hr_main:
            _, h_secs, _ = sm_mod._parse_lesson_sections(raw_h, default_tier="TIER2")
            hr_t2_total += sum(1 for s in h_secs if s["tier"] in ("TIER0", "TIER2"))
    if hr_t2_total > max_hr:
        defects.append({
            "code": "TIER2_CAP_BREACH",
            "file": str(hr_books["active"][0]),
            "line": 1,
            "detail": f"`Host_Runtime/` exceeds active total cap (`{hr_t2_total}/{max_hr}`).",
        })
    return defects, advisories


def render_curation_table(proposals: list[dict[str, str]]) -> str:
    """Render the canonical 5-Column Curation & Principle Promotion Table."""
    if not proposals:
        return ""
    lines = [
        "| ID & Current Tier | Archetype | Hygiene Signal / Trigger | Proposed Action | Target Destination & Governance Gate |",
        "| :--- | :---: | :--- | :--- | :--- |",
    ]
    for p in proposals:
        lines.append(
            f"| {p['id_and_tier']} | {p['archetype']} | {p['signal']} | {p['proposed_action']} | {p['destination_and_gate']} |"
        )
    return "\n".join(lines)


def run_hygiene_audit(
    mem_root: Path,
    fw_root: Path,
    *,
    project: str = "",
    repo_override: Path | None = None,
    check_commit_only: bool = False,
    suggest_promotions: bool = False,
) -> dict[str, Any]:
    """Execute deterministic memory hygiene audit across target project(s) and `Principles/`."""
    t0 = time.perf_counter()
    sm_mod = _load_sync_memory_module(fw_root)
    if not mem_root.is_dir():
        return {
            "status": "FAIL",
            "code": "MEMORY_ROOT_NOT_FOUND",
            "memory_root": str(mem_root),
            "detail": f"Memory root directory not found: `{mem_root}`.",
            "defect_count": 1,
            "advisory_count": 0,
            "defects": [{"code": "MEMORY_ROOT_NOT_FOUND", "file": str(mem_root), "line": 1, "detail": "Missing memory root."}],
            "advisories": [],
            "proposals": [],
        }

    target_projects: list[str] = []
    if project.strip():
        target_projects.append(project.strip())
    else:
        projects_dir = mem_root / "Projects"
        if projects_dir.is_dir():
            for pdir in sorted(projects_dir.iterdir()):
                if pdir.is_dir() and (pdir / f"{pdir.name}.md").is_file():
                    target_projects.append(pdir.name)

    all_defects: list[dict[str, Any]] = []
    all_advisories: list[dict[str, Any]] = []
    all_proposals: list[dict[str, str]] = []
    proj_reports: list[dict[str, Any]] = []

    for pname in target_projects:
        prep = audit_project_hygiene(
            mem_root,
            pname,
            fw_root,
            sm_mod,
            repo_override=repo_override if project.strip() else None,
            check_commit_only=check_commit_only,
            suggest_promotions=suggest_promotions,
        )
        proj_reports.append(prep)
        all_defects.extend(prep["defects"])
        all_advisories.extend(prep["advisories"])
        all_proposals.extend(prep["proposals"])

    p_defects, p_advisories = audit_principles_hygiene(mem_root, sm_mod)
    all_defects.extend(p_defects)
    all_advisories.extend(p_advisories)

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    status = "FAIL" if all_defects else "PASS"
    return {
        "status": status,
        "mode": "check-commit" if check_commit_only else "audit",
        "memory_root": str(mem_root),
        "projects_scanned": [r["project"] for r in proj_reports],
        "principles_present": (mem_root / "Principles" / "Engineering_Principles.md").is_file(),
        "elapsed_ms": elapsed_ms,
        "defect_count": len(all_defects),
        "advisory_count": len(all_advisories),
        "defects": all_defects,
        "advisories": all_advisories,
        "proposals": all_proposals,
        "proposal_table_markdown": render_curation_table(all_proposals),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Homunculus Ring-0 Engineering Memory Hygiene, Anti-Poisoning & Curation Auditor"
    )
    parser.add_argument("--memory-root", default=None, help="Path to `<memory_root>` (`./memory` or `./vault`).")
    parser.add_argument("--workspace", default=None, help="Optional workspace root directory.")
    parser.add_argument("--homunculus-root", default=None, help="Optional explicit Homunculus framework root.")
    parser.add_argument("--project", default="", help="Optional project name filter (audits all indexed projects when omitted).")
    parser.add_argument("--repo", dest="repo_path", default=None, help="Optional explicit repository path override for `--project`.")
    parser.add_argument("--repo-path", dest="repo_path", default=None, help=argparse.SUPPRESS)
    parser.add_argument(
        "--check-commit",
        action="store_true",
        help="Run fast (< 100 ms) pre-commit memory poisoning check (dead repo anchors, stale flags, numeric spec drift, entity bleed).",
    )
    parser.add_argument(
        "--audit",
        action="store_true",
        help="Run full memory hygiene & curation audit across active lessons, invariants, `Version_Logs/`, and `Principles/`.",
    )
    parser.add_argument(
        "--suggest-promotions",
        action="store_true",
        help="Surface `[PROMOTION_SUGGESTED]` cross-cutting principle candidates in the 5-Column Proposal Table.",
    )
    parser.add_argument("--strict", action="store_true", help="Return non-zero exit code when curation advisories are present.")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON report.")
    args = parser.parse_args(argv)

    fw_root = (
        Path(str(args.homunculus_root).replace("\\", "/")).expanduser().resolve()
        if args.homunculus_root
        else HOMUNCULUS_ROOT
    )
    if hasattr(homunculus_paths, "enforce_kernel_seal"):
        homunculus_paths.enforce_kernel_seal(fw_root)

    mem_root = _resolve_memory_root(args.memory_root, args.workspace, fw_root)
    repo_ov = Path(str(args.repo_path).replace("\\", "/")).expanduser().resolve() if args.repo_path else None
    check_commit_mode = bool(args.check_commit and not args.audit)

    report = run_hygiene_audit(
        mem_root,
        fw_root,
        project=args.project,
        repo_override=repo_ov,
        check_commit_only=check_commit_mode,
        suggest_promotions=bool(args.suggest_promotions),
    )

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(
            f"[{report['status']}] Memory Hygiene ({report['mode']}) | "
            f"Projects: {', '.join(report['projects_scanned']) or 'none'} | "
            f"Defects: {report['defect_count']} | Advisories: {report['advisory_count']} | "
            f"Time: {report['elapsed_ms']} ms"
        )
        for d in report["defects"]:
            print(f"  [!] {d['code']} @ {d['file']}#L{d['line']}: {d['detail']}")
        for a in report["advisories"]:
            print(f"  [~] {a['code']} @ {a['file']}#L{a['line']}: {a['detail']}")
        if report.get("proposal_table_markdown"):
            print("\n### 5-Column Memory Curation & Principle Promotion Proposal")
            print(report["proposal_table_markdown"])

    if report["defect_count"] > 0:
        return 1
    if args.strict and report["advisory_count"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
