#!/usr/bin/env python3
"""
Homunculus Dual-Mode Engineering Memory Manager & Containment Auditor (`sync_memory.py`).

Governing Priority Law:
    1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed
Supported Operating Systems:
    Windows, macOS, and Linux (100% Python 3.10+ standard library; zero PyYAML/pip dependencies).

Key Architectural Guarantees:
    - Pure-Stdlib Frontmatter Engine: Uses pure-stdlib YAML frontmatter parsing/serialization (zero `import yaml`).
    - Editable Template Scaffolding: Scaffolds all memory notes from editable `Homunculus/templates/memory/*.md`.
    - Separate Domain Telemetry Functions:
        1. `sync_hardware_telemetry()` (`--sync-hardware`) -> `<Project>_Hardware.md`
        2. `sync_software_telemetry()` (`--sync-software`) -> `<Project>_Software.md`
    - Multi-Customer / Peer-Entity Containment (`--audit`):
        Detects and blocks `[CROSS_ENTITY_CONTAMINATION]` across projects belonging to different `entity:` scopes.
    - First-Class Quarantine Zone (`Quarantine/` + `## Quarantine Zone`), Sparse Local `Templates/` Overrides (`--eject-templates`), and On-Demand Per-Project `Templates/` (`--create-project-template`).

=== DEVELOPER & AI NAVIGATION MAP ===
  Owning Module : `project-memory` (`skills/project-memory/SKILL.md`)
  Callers       : `homunculus_paths.py` (`ensure_directory_fresh`), `pre-commit.sh`, `post-worktree-sync.sh`, `pre-commit-gate` (Stage X), `test_project_memory.py`, `test_claim_verification.py`
  Callees       : `homunculus_paths.py` (`parse_frontmatter_full`, `ensure_directory_fresh`), `inspect_hardware_ecosystem.py` (`--sync-manifest` subprocess)
  Contract      : `scripts/script_contracts.json` [`sync_memory.py`]
  CLI Flags     : --memory-root, --vault, --init-memory, --init-vault, --mode, --convert-mode, --default-entity, --eject-templates, --init-project, --project, --section, --invariants, --add-lesson, --reinforce-lesson, --add-playbook, --update-playbook, --playbook-id, --title, --trigger, --steps, --verification-gate, --force-new, --lesson-disposition, --verify-checkpoints, --lesson-id, --symptom, --root-cause, --guardrail, --anchor, --subsystem, --must-keep, --retired-bloat, --repo-path, --type, --entity, --compartment, --sync-hardware, --sync-software, --sync-tree, --sync-trees, --check-stale, --save-handoff, --stopped-at, --receipt, --blockers, --next-steps, --discussion, --handoff-file, --kickstart, --create-project-template, --tasks, --recommend, --umbrella, --tbd-ledger, --sync-tasks, --sync-directory, --sync-visuals, --export-canvas, --canvas-out-dir, --tier, --set-tier, --reason, --user-confirmed, --compact-memory, --keep-tier2, --preflight, --recall, --files, --top-k, --include-tier5, --repair-memory, --lock-memory-rules, --unlock-memory-rules, --seal-governance, --rebind-station, --dry-run, --audit, --scope, --test-receipt, --remote-turnkey, --init-principles, --init-host-runtime, --add-host-runtime-lesson, --migrate-option-d-plus, --archetype, --historical-context, --supersede-lesson, --promote-principle, --principle-id, --keep-source-active, --retire-source, --trace-lineage, --check, --json
  Symbol Index  (jump directly via read_file StartLine/EndLine):
    - def clear_inprocess_memory_caches (#L187-L196) | def _stat_settled_signature (#L199-L234)
    - def _get_cached_file_snapshot (#L237-L282)     | def today_iso (#L285-L286)
    - def atomic_write_text (#L289-L319)             | def sanitize_entity_filename (#L322-L325)
    - def parse_stdlib_frontmatter (#L328-L331)      | def update_frontmatter_fields (#L334-L362)
    - def replace_marker_block (#L365-L376)          | def extract_marker_block (#L379-L388)
    - def get_git_worktree_state (#L391-L410)        | def _sanitize_handoff_checkboxes (#L413-L433)
    - def render_template (#L436-L454)               | def get_git_head_sha (#L457-L462)
    - def _collect_structural_tree_entries (#L478-L570) | def build_repo_auto_tree (#L573-L595)
    - def build_ascii_directory_tree (#L598-L642)    | def init_principles_hub (#L645-L693)
    - def _natural_vol_sort_key (#L696-L699)         | def _iter_project_lesson_files (#L702-L724)
    - def _iter_principles_files (#L727-L742)        | def _iter_host_runtime_files (#L745-L758)
    - def init_host_runtime (#L761-L807)             | def init_memory_root (#L810-L874)
    - def _hex_to_obsidian_rgb (#L877-L878)          | def _detect_memory_mode (#L881-L890)
    - def sync_obsidian_visual_brain (#L893-L1208)   | def _write_obsidian_extras (#L1211-L1214)
    - def convert_memory_mode (#L1217-L1239)         | def init_project (#L1242-L1376)
    - def resolve_project_repo_state (#L1379-L1461)  | def _resolve_project_repo (#L1464-L1471)
    - def rebind_station_paths (#L1474-L1572)        | def _extract_markdown_sections (#L1606-L1639)
    - def _extract_project_tasks_from_umbrella (#L1642-L1668) | def query_project_section (#L1671-L1808)
    - def _detect_step_unit_scale (#L1814-L1834)     | def _parse_step_metrics (#L1837-L1870)
    - def _parse_stl_metrics (#L1873-L1898)          | def _sync_clean_bom_into_hardware_note (#L1902-L1944)
    - def sync_hardware_telemetry (#L1947-L2089)     | def _inspect_python_module (#L2095-L2130)
    - def sync_software_telemetry (#L2133-L2311)     | def sync_project_tree (#L2314-L2353)
    - def sync_all_project_trees (#L2356-L2419)      | def check_project_staleness (#L2422-L2446)
    - def save_session_handoff (#L2449-L2620)        | def _extract_compact_invariant_table (#L2623-L2646)
    - def query_subsystem_invariants (#L2649-L2770)  | def _normalize_memory_scope (#L2892-L2899)
    - def render_scoring_reference_markdown (#L2902-L2956) | def _norm_worktree_cat (#L2985-L2991)
    - def _truncate_markdown_safe (#L2994-L3012)     | def _write_protected_archive (#L3015-L3029)
    - def _resolve_preflight_receipts (#L3032-L3064) | def _compute_lessons_digest (#L3067-L3101)
    - def _compute_retired_tier5_hashes (#L3104-L3154) | def _scrub_lesson_fluff (#L3157-L3167)
    - def _extract_invariant_covered_ll_ids (#L3170-L3184) | def _adjust_relative_links (#L3187-L3225)
    - def _extract_inline_scope (#L3228-L3237)       | def _norm_subsystem_key (#L3240-L3244)
    - def _merge_invariant_clauses (#L3247-L3260)    | def _upsert_subsystem_invariant_row (#L3263-L3320)
    - def _normalize_lesson_archetype (#L3323-L3327) | def _extract_heading_archetype (#L3330-L3338)
    - def _infer_body_archetype (#L3341-L3352)       | def _format_lesson_heading (#L3355-L3371)
    - def _parse_lesson_sections (#L3374-L3460)      | def _render_lesson_file (#L3463-L3478)
    - def _ensure_principles_archive_file (#L3481-L3505) | def _ensure_archive_file (#L3508-L3538)
    - def _ensure_host_runtime_archive_file (#L3541-L3564) | def _resolve_writable_book_page (#L3567-L3626)
    - def _validate_and_format_lesson_anchor (#L3630-L3797) | def _ensure_playbooks_file (#L3800-L3831)
    - def _check_near_duplicate_entry (#L3834-L3871) | def find_bare_numeric_shorthands (#L3929-L4015)
    - def _next_sequential_id (#L4070-L4085)         | def add_project_lesson (#L4088-L4465)
    - def supersede_project_lesson (#L4468-L4788)    | def _scan_principle_entity_bleed (#L4791-L4866)
    - def _scan_host_runtime_bleed (#L4869-L4921)    | def add_host_runtime_lesson (#L4924-L5103)
    - def _load_or_init_lineage_registry (#L5106-L5124) | def promote_cross_cutting_principle (#L5127-L5497)
    - def trace_principle_lineage (#L5500-L5573)     | def reinforce_project_lesson (#L5577-L5677)
    - def add_project_playbook (#L5680-L5824)        | def update_project_playbook (#L5827-L5960)
    - def _sync_quick_lookup_table_tier (#L5963-L5981) | def _collect_protected_governance_files (#L5984-L5999)
    - def _compute_invariant_row_hashes (#L6002-L6011) | def _compute_governance_state_snapshot (#L6014-L6039)
    - def _compute_seal_root_digest (#L6042-L6056)   | def _enforce_governance_tty_gate (#L6059-L6085)
    - def set_memory_rules_lock_state (#L6088-L6138) | def _append_governance_audit_entry (#L6141-L6253)
    - def seal_memory_governance (#L6256-L6355)      | def _build_gov_seal_cache_key (#L6361-L6408)
    - def verify_governance_seal (#L6411-L6643)      | def compact_project_lessons (#L6646-L6771)
    - def set_lesson_tier (#L6774-L7056)             | def _stem_token (#L7103-L7130)
    - def _strip_numeric_and_extract_ids (#L7168-L7184) | def _tokenize_for_bm25 (#L7192-L7248)
    - def _char_ngrams (#L7251-L7273)                | def _extract_word_trigrams (#L7276-L7299)
    - def _cosine_sim (#L7302-L7317)                 | def _extract_file_tokens (#L7320-L7327)
    - def _extract_qualified_and_bare_files (#L7330-L7354) | def _split_lesson_fields (#L7357-L7477)
    - def _build_dynamic_evidence_snippet (#L7480-L7512) | def _build_1line_capsule (#L7515-L7583)
    - def _load_hit_telemetry (#L7586-L7607)         | def _save_hit_telemetry (#L7610-L7617)
    - def _compute_activity_modifier (#L7624-L7668)  | def _compute_tier2_taper_weight (#L7671-L7717)
    - def _evaluate_promotion_signals (#L7720-L7746) | def _parse_lessons_with_line_spans (#L7749-L7870)
    - def _compute_project_scoring_vectors (#L7873-L7968) | def build_memory_index (#L7971-L8312)
    - def check_manual_memory_edits (#L8315-L8421)   | def repair_project_memory (#L8424-L8496)
    - def _load_shared_shelf_entries (#L8499-L8574)  | def _load_principles_entries (#L8577-L8586)
    - def _load_host_runtime_entries (#L8589-L8598)  | def query_lesson_by_id (#L8601-L8875)
    - def _hydrate_entity_vectors_from_markdown (#L8878-L9022) | def _load_entity_index_with_vectors (#L9025-L9102)
    - def _infer_fabric_domain_tags (#L9136-L9144)   | def _parse_md_table_rows_in_range (#L9147-L9189)
    - def _parse_h2_sections_with_spans (#L9192-L9229) | def _frontmatter_end_line (#L9232-L9237)
    - def _classify_hub_section_key (#L9240-L9254)   | def _resolve_context_fabric_cache_paths (#L9257-L9264)
    - def load_entity_context_fabric (#L9267-L9837)  | def _load_lesson_fields_on_demand (#L9840-L9880)
    - def _select_mmr_candidates (#L9883-L9950)      | def _kickstart_marker_path (#L9953-L9957)
    - def _record_kickstart_marker (#L9960-L9980)    | def _has_kickstart_marker (#L9983-L9995)
    - def recall_project_memory (#L9998-L11208)      | def preflight_script_edit (#L11211-L11375)
    - def kickstart_project (#L11378-L11575)         | def create_project_template (#L11578-L11618)
    - def _strip_inert_backtick_tbd (#L11629-L11631) | def _count_hub_open_tbd_items (#L11634-L11668)
    - def _extract_compact_handoff_pulse (#L11671-L11739) | def sync_task_rollups (#L11742-L11869)
    - def query_open_tasks (#L11872-L12011)          | def query_tbd_ledger (#L12017-L12162)
    - def sync_root_project_index (#L12165-L12207)   | def _strip_last_synced_line (#L12210-L12212)
    - def sync_directory_trees (#L12215-L12467)      | def audit_memory (#L12474-L13442)
    - def migrate_vault_option_d_plus (#L13445-L13872) | def main (#L13875-L14940)
=== END NAVIGATION MAP ===
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
HOMUNCULUS_ROOT = SCRIPT_DIR.parents[2]
for _p in (str(SCRIPT_DIR), str(HOMUNCULUS_ROOT / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import homunculus_paths  # noqa: E402

FRONTMATTER_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
CHECKBOX_LINE_RE = re.compile(r"^\s*-\s*\[([ xX])\]\s+")
STEP_CARTESIAN_PT_RE = re.compile(
    r"CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)\s*\)\s*\)"
)
STEP_INDEXED_PT_RE = re.compile(
    r"#(\d+)\s*=\s*CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)\s*\)\s*\)",
    re.IGNORECASE,
)
STEP_VERTEX_PT_RE = re.compile(
    r"VERTEX_POINT\s*\(\s*'[^']*'\s*,\s*#(\d+)\s*\)",
    re.IGNORECASE,
)
CFG_SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]\s*$")
CFG_KV_RE = re.compile(r"^\s*([a-zA-Z0-9_]+)\s*[:=]\s*(.+?)\s*$")

IGNORED_TREE_DIRS = {
    ".git",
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
    "addon_staging",
}

_COARSE_CLOCK_SETTLE_NS = 50_000_000  # 50 ms settle window guards coarse-clock same-size writes
_MEMO_MAX_ENTRIES = 256
_MEMO_WRITE_EPOCH = 0
# path_str -> (mtime_ns, ctime_ns, ino, size, settled, sha16, norm_text, lines_tuple, frontmatter_dict)
_FILE_SNAPSHOT_MEMO: dict[str, tuple[int, int, int, int, bool, str, str, tuple[str, ...], dict[str, Any]]] = {}
# (idx_path_str, ent_safe) -> (idx_sig, vec_sig, idx_data_dict)
_ENTITY_INDEX_MEMO: dict[tuple[str, str], tuple[tuple[int, int, int, int, bool, str], tuple[int, int, int, int, bool, str], dict[str, Any]]] = {}
# (fabric_key_str, ent_safe) -> (inputs_digest, fabric_dict)
_CONTEXT_FABRIC_MEMO: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}
# cache_file_str -> (stat_settled_sig, telemetry_dict)
_HIT_TELEMETRY_MEMO: dict[str, tuple[tuple[int, int, int, int, bool, str], dict[str, Any]]] = {}
# memory_root_str -> (combined_sha_sig, principles_bundle_dict)
_PRINCIPLES_MEMO: dict[str, tuple[str, dict[str, Any]]] = {}
# memory_root_str -> (combined_sha_sig, host_runtime_bundle_dict)
_HOST_RUNTIME_MEMO: dict[str, tuple[str, dict[str, Any]]] = {}
# pure deterministic word -> frozenset(_tokenize_for_bm25(word))
_WORD_BM25_MEMO: dict[str, frozenset[str]] = {}


def clear_inprocess_memory_caches() -> None:
    """Invalidate all in-process file, entity-index, and context-fabric memoization tables."""
    global _MEMO_WRITE_EPOCH
    _MEMO_WRITE_EPOCH += 1
    _FILE_SNAPSHOT_MEMO.clear()
    _ENTITY_INDEX_MEMO.clear()
    _CONTEXT_FABRIC_MEMO.clear()
    _HIT_TELEMETRY_MEMO.clear()
    _PRINCIPLES_MEMO.clear()
    _HOST_RUNTIME_MEMO.clear()


def _stat_settled_signature(
    path: Path,
    prev_sig: tuple[int, int, int, int, bool, str] | None = None,
) -> tuple[int, int, int, int, bool, str]:
    """
    Linearizable file-stat signature (`(mtime_ns, ctime_ns, ino, size, settled, sha16)`):
      - Tracks `mtime_ns`, `ctime_ns`, and `st_ino` so `git checkout` / `cp -p` / `os.utime` / `os.replace`
        invalidates cache even when `mtime_ns` is back-dated and `size` is identical.
      - While `now_ns - max(mtime_ns, ctime_ns) <= 50 ms` (or before `settled` transitions to True), hashes
        file bytes so rapid sub-millisecond same-size overwrites never serve stale data.
    """
    try:
        st = path.stat()
    except OSError:
        return (-1, -1, -1, -1, True, "MISSING")
    mtime_ns = int(st.st_mtime_ns)
    ctime_ns = int(getattr(st, "st_ctime_ns", mtime_ns))
    ino = int(getattr(st, "st_ino", 0))
    size = int(st.st_size)
    now_ns = time.time_ns()
    is_old = (now_ns - max(mtime_ns, ctime_ns)) > _COARSE_CLOCK_SETTLE_NS
    if (
        prev_sig is not None
        and prev_sig[4]
        and prev_sig[0] == mtime_ns
        and prev_sig[1] == ctime_ns
        and prev_sig[2] == ino
        and prev_sig[3] == size
    ):
        return prev_sig
    try:
        raw = path.read_bytes()
    except OSError:
        return (-1, -1, -1, -1, True, "MISSING")
    sha16 = hashlib.sha256(raw).hexdigest()[:16]
    return (mtime_ns, ctime_ns, ino, size, is_old, sha16)


def _get_cached_file_snapshot(path: Path) -> tuple[str, tuple[str, ...], str, dict[str, Any]]:
    """Return `(norm_lf_text, lines_tuple, sha16, parsed_frontmatter)` with linearizable stat+settle caching."""
    key = os.path.abspath(os.fspath(path))
    prev = _FILE_SNAPSHOT_MEMO.get(key)
    try:
        st = path.stat()
    except OSError:
        _FILE_SNAPSHOT_MEMO.pop(key, None)
        return ("", (), "", {})
    mtime_ns = int(st.st_mtime_ns)
    ctime_ns = int(getattr(st, "st_ctime_ns", mtime_ns))
    ino = int(getattr(st, "st_ino", 0))
    size = int(st.st_size)
    now_ns = time.time_ns()
    is_old = (now_ns - max(mtime_ns, ctime_ns)) > _COARSE_CLOCK_SETTLE_NS
    if (
        prev is not None
        and prev[4]
        and prev[0] == mtime_ns
        and prev[1] == ctime_ns
        and prev[2] == ino
        and prev[3] == size
    ):
        return (prev[6], prev[7], prev[5], dict(prev[8]))

    raw_text = path.read_text(encoding="utf-8", errors="ignore")
    sha16 = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()[:16]
    if (
        prev is not None
        and prev[0] == mtime_ns
        and prev[1] == ctime_ns
        and prev[2] == ino
        and prev[3] == size
        and prev[5] == sha16
    ):
        if is_old and not prev[4]:
            _FILE_SNAPSHOT_MEMO[key] = (mtime_ns, ctime_ns, ino, size, True, sha16, prev[6], prev[7], prev[8])
        return (prev[6], prev[7], sha16, dict(prev[8]))

    norm_text = raw_text.replace("\r\n", "\n")
    lines_tup = tuple(norm_text.splitlines())
    fm, _ = parse_stdlib_frontmatter(norm_text)
    if len(_FILE_SNAPSHOT_MEMO) >= _MEMO_MAX_ENTRIES:
        _FILE_SNAPSHOT_MEMO.pop(next(iter(_FILE_SNAPSHOT_MEMO)), None)
    _FILE_SNAPSHOT_MEMO[key] = (mtime_ns, ctime_ns, ino, size, is_old, sha16, norm_text, lines_tup, fm)
    return (norm_text, lines_tup, sha16, dict(fm))


def today_iso() -> str:
    return dt.date.today().isoformat()


def atomic_write_text(path: Path, content: str, mode: int | None = None) -> None:
    """Atomically write UTF-8 text via same-directory temp file + os.replace."""
    global _MEMO_WRITE_EPOCH
    path.parent.mkdir(parents=True, exist_ok=True)
    target_mode: int | None = mode
    if target_mode is None and path.exists():
        try:
            target_mode = path.stat().st_mode & 0o777
        except OSError:
            target_mode = None
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        if target_mode is not None and os.name != "nt":
            os.chmod(tmp_path, target_mode)
        os.replace(tmp_path, path)
        _MEMO_WRITE_EPOCH += 1
        _FILE_SNAPSHOT_MEMO.pop(os.path.abspath(os.fspath(path)), None)
        try:
            _FILE_SNAPSHOT_MEMO.pop(str(path.resolve()), None)
        except OSError:
            pass
    except Exception:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
        raise


def sanitize_entity_filename(entity: str) -> str:
    """Convert an entity/client name into a filesystem-safe identifier."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", entity.strip())
    return cleaned.strip("_") or "Default_Entity"


def parse_stdlib_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse simple YAML frontmatter using 100% Python stdlib."""
    meta, body, _start_line = homunculus_paths.parse_frontmatter_full(text, coerce_bools=True)
    return meta, body


def update_frontmatter_fields(text: str, updates: dict[str, Any]) -> str:
    """Update specific YAML frontmatter keys in-place without PyYAML."""
    match = FRONTMATTER_RE.match(text)
    if not match:
        lines = ["---"]
        for k, v in updates.items():
            lines.append(f'{k}: "{v}"' if isinstance(v, str) else f"{k}: {str(v).lower()}")
        lines.append("---\n")
        return "\n".join(lines) + text

    raw_lines = match.group(1).splitlines()
    body = text[match.end() :]
    seen: set[str] = set()
    out_lines: list[str] = []
    for line in raw_lines:
        if ":" in line and not line.lstrip().startswith("#"):
            k = line.split(":", 1)[0].strip()
            if k in updates:
                v = updates[k]
                formatted = f'{k}: "{v}"' if isinstance(v, str) else f"{k}: {str(v).lower()}"
                out_lines.append(formatted)
                seen.add(k)
                continue
        out_lines.append(line)
    for k, v in updates.items():
        if k not in seen:
            formatted = f'{k}: "{v}"' if isinstance(v, str) else f"{k}: {str(v).lower()}"
            out_lines.append(formatted)
    return "---\n" + "\n".join(out_lines) + "\n---\n" + body


def replace_marker_block(text: str, marker_name: str, new_inner: str) -> str:
    """Replace content between <!-- MARKER:START --> and <!-- MARKER:END -->."""
    start_tag = f"<!-- {marker_name}:START -->"
    end_tag = f"<!-- {marker_name}:END -->"
    pattern = re.compile(
        re.escape(start_tag) + r".*?" + re.escape(end_tag),
        re.DOTALL,
    )
    replacement = f"{start_tag}\n{new_inner.rstrip()}\n{end_tag}"
    if pattern.search(text):
        return pattern.sub(lambda _m: replacement, text, count=1)
    return text.rstrip() + f"\n\n{replacement}\n"


def extract_marker_block(text: str, marker_name: str) -> str:
    """Extract content between <!-- MARKER:START --> and <!-- MARKER:END --> if present."""
    start_tag = f"<!-- {marker_name}:START -->"
    end_tag = f"<!-- {marker_name}:END -->"
    pattern = re.compile(
        re.escape(start_tag) + r"(.*?)" + re.escape(end_tag),
        re.DOTALL,
    )
    match = pattern.search(text)
    return match.group(1).strip() if match else ""


def get_git_worktree_state(repo_path: Path) -> tuple[str, list[str]]:
    """Return ('clean' or 'dirty (<N> files)', list_of_changed_paths) for a git repo."""
    if not repo_path.is_dir() or not (repo_path / ".git").exists():
        return "untracked", []
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_path), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if proc.returncode == 0:
            lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
            if not lines:
                return "clean", []
            return f"dirty ({len(lines)} files)", lines
    except Exception:
        pass
    return "untracked", []


def _sanitize_handoff_checkboxes(text: str) -> str:
    """
    Convert accidental `- [ ]` / `- [x]` lines inside a SESSION-HANDOFF block into
    `- [OPEN]` / `- [DONE]` bullets so multi-paragraph handoffs never violate
    `CHECKBOX_IN_PROJECT_HUB` (preserving single-writer Task Umbrellas).
    """
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            out.append(line)
            continue
        if not in_fence:
            m = re.match(r"^(\s*-\s*)\[([ xX])\](\s+.*)$", line)
            if m:
                tag = "[DONE]" if m.group(2).lower() == "x" else "[OPEN]"
                out.append(f"{m.group(1)}{tag}{m.group(3)}")
                continue
        out.append(line)
    return "\n".join(out)


def render_template(template_name: str, context: dict[str, str], memory_root: Path | None = None) -> str:
    """Load template from <memory_root>/Templates/ if customized, else Homunculus/templates/memory/."""
    candidate_paths: list[Path] = []
    if memory_root is not None:
        candidate_paths.append(memory_root / "Templates" / template_name)
    candidate_paths.append(HOMUNCULUS_ROOT / "templates" / "memory" / template_name)

    template_text = ""
    for p in candidate_paths:
        if p.is_file():
            template_text = p.read_text(encoding="utf-8")
            break
    if not template_text:
        raise FileNotFoundError(f"Memory template not found: {template_name}")

    rendered = template_text
    for key, val in context.items():
        rendered = rendered.replace(f"{{{{{key}}}}}", str(val))
    return rendered


def get_git_head_sha(repo_path: Path) -> str:
    """Return short git HEAD SHA or 'UNTRACKED' if not a git repo (fast ~0.06ms direct .git/HEAD read)."""
    if not repo_path.is_dir() or not (repo_path / ".git").exists():
        return "UNTRACKED"
    sha = homunculus_paths.read_git_head_sha(repo_path, length=12)
    return sha if sha else "UNTRACKED"


ALLOWED_DOTFILES = frozenset({
    ".gitignore",
    ".gitattributes",
    ".editorconfig",
    ".npmrc",
    ".cursorignore",
    ".claudeignore",
    ".geminiignore",
    ".homunculus.json",
})
ALLOWED_DOTDIRS = frozenset({".github"})


def _collect_structural_tree_entries(
    root_path: Path,
    max_depth: int = 3,
    max_entries: int = 160,
    allowed_top_dirs: set[str] | None = None,
    allowed_projects: set[str] | None = None,
    allowed_task_files: set[str] | None = None,
    allowed_directory_files: set[str] | None = None,
    allowed_diagram_files: set[str] | None = None,
    include_git_excluded_display: bool = False,
) -> tuple[list[str], list[str], bool]:
    """
    Shared deterministic pre-order structural tree walker for both `build_repo_auto_tree`
    and `build_ascii_directory_tree` so `<Project>.md` (`tree_hash`) and `<Entity>_Directory.md`
    (`Tree: <hash>`) always compute the exact same 12-hex SHA-256 structural digest.
    """
    flat_manifest: list[str] = []
    ascii_lines: list[str] = []
    entry_count = 0
    truncated = False

    def _walk_dir(cur_dir: Path, prefix: str, depth: int) -> None:
        nonlocal entry_count, truncated
        if truncated or depth > max_depth:
            return
        try:
            raw_items = sorted(cur_dir.iterdir(), key=lambda p: (p.name.lower(), p.name))
        except OSError:
            return

        subdirs: list[Path] = []
        files: list[Path] = []
        rel_cur = cur_dir.relative_to(root_path)
        rel_cur_posix = rel_cur.as_posix()

        for item in raw_items:
            name = item.name
            if item.is_dir():
                if name in IGNORED_TREE_DIRS or name.startswith(".cache") or name == ".obsidian":
                    continue
                if name.startswith(".") and name not in ALLOWED_DOTDIRS:
                    continue
                if depth == 0 and allowed_top_dirs is not None and name not in allowed_top_dirs:
                    continue
                if depth == 1 and rel_cur_posix == "Projects" and allowed_projects is not None:
                    if name not in allowed_projects:
                        continue
                subdirs.append(item)
            elif item.is_file():
                if name.startswith(".") and name not in ALLOWED_DOTFILES:
                    continue
                if depth == 1 and rel_cur_posix == "Projects" and name.endswith(".base"):
                    continue
                if depth == 1 and rel_cur_posix == "Tasks" and allowed_task_files is not None:
                    if name not in allowed_task_files:
                        continue
                if depth == 1 and rel_cur_posix == "Directory" and allowed_directory_files is not None:
                    if name not in allowed_directory_files:
                        continue
                if depth == 1 and rel_cur_posix == "Diagrams" and allowed_diagram_files is not None:
                    if name not in allowed_diagram_files:
                        continue
                files.append(item)

        entries: list[tuple[str, Path | None, str | None]] = []
        for d in subdirs:
            rel_d = f"{(rel_cur / d.name).as_posix()}/" if rel_cur_posix != "." else f"{d.name}/"
            entries.append((f"{d.name}/", d, rel_d))
        if include_git_excluded_display and depth == 0 and (cur_dir / ".git").exists():
            entries.append((".git/ (excluded)", None, None))
        for f in files:
            rel_f = (rel_cur / f.name).as_posix() if rel_cur_posix != "." else f.name
            entries.append((f.name, None, rel_f))

        for idx, (label, dir_obj, canon_rel) in enumerate(entries):
            if entry_count >= max_entries:
                truncated = True
                ascii_lines.append(f"{prefix}└── ... (truncated at {max_entries} entries)")
                return
            is_last = idx == len(entries) - 1
            connector = "└── " if is_last else "├── "
            ascii_lines.append(f"{prefix}{connector}{label}")
            if canon_rel is not None:
                flat_manifest.append(canon_rel)
                entry_count += 1
            if dir_obj is not None and depth < max_depth:
                child_prefix = prefix + ("    " if is_last else "│   ")
                _walk_dir(dir_obj, child_prefix, depth + 1)
                if truncated:
                    return

    _walk_dir(root_path, "", 0)
    return flat_manifest, ascii_lines, truncated


def build_repo_auto_tree(repo_path: Path, max_depth: int = 3, max_entries: int = 160) -> tuple[str, str]:
    """Generate a deterministic POSIX file tree and SHA-256 structural tree_hash for repo_path."""
    if not repo_path.is_dir():
        return f"Repository path not found on disk: {repo_path.as_posix()}", "MISSING"

    rel_entries, _ascii, truncated = _collect_structural_tree_entries(
        repo_path,
        max_depth=max_depth,
        max_entries=max_entries,
        include_git_excluded_display=False,
    )
    digest = hashlib.sha256("\n".join(rel_entries).encode("utf-8")).hexdigest()[:12]
    head_sha = get_git_head_sha(repo_path)
    lines = [
        "```text",
        f"Repository: {repo_path.name} | HEAD SHA: {head_sha} | Tree Hash: {digest}",
    ]
    for entry in rel_entries:
        lines.append(f"  {entry}")
    if truncated:
        lines.append(f"  ... (truncated at {max_entries} entries)")
    lines.append("```")
    return "\n".join(lines), digest


def build_ascii_directory_tree(
    root_path: Path,
    max_depth: int = 3,
    max_entries: int = 180,
    allowed_top_dirs: set[str] | None = None,
    allowed_projects: set[str] | None = None,
    allowed_task_files: set[str] | None = None,
    allowed_directory_files: set[str] | None = None,
    allowed_diagram_files: set[str] | None = None,
) -> tuple[str, str]:
    """
    Render a box-header ASCII directory tree (`├──` / `└──`) matching the Homunculus Directory standard,
    plus a deterministic 12-hex SHA-256 structural tree hash matching `build_repo_auto_tree()`.
    """
    banner = "+------------------------------------------------------------+"
    header = [
        "```text",
        banner,
        "            --- DIRECTORY STRUCTURE ---",
        banner,
        "",
        "./",
    ]
    if not root_path.is_dir():
        header.append(f"└── [missing on disk: {root_path.name}]")
        header.append(banner)
        header.append("```")
        return "\n".join(header), "MISSING"

    flat_manifest, ascii_lines, _truncated = _collect_structural_tree_entries(
        root_path,
        max_depth=max_depth,
        max_entries=max_entries,
        allowed_top_dirs=allowed_top_dirs,
        allowed_projects=allowed_projects,
        allowed_task_files=allowed_task_files,
        allowed_directory_files=allowed_directory_files,
        allowed_diagram_files=allowed_diagram_files,
        include_git_excluded_display=True,
    )
    header.extend(ascii_lines)
    header.append(banner)
    header.append("```")
    digest = hashlib.sha256("\n".join(flat_manifest).encode("utf-8")).hexdigest()[:12]
    return "\n".join(header), digest


def init_principles_hub(
    memory_root: Path,
    title: str = "Engineering Memory",
    sync_trees: bool = False,
) -> dict[str, Any]:
    """Ensure `<memory_root>/Principles/Engineering_Principles.md` exists (`entity: shared`, `compartment: cleanroom`, `0` upstream history)."""
    memory_root = memory_root.resolve()
    prin_dir = memory_root / "Principles"
    prin_dir.mkdir(parents=True, exist_ok=True)
    prin_path = prin_dir / "Engineering_Principles.md"
    created = False
    if not prin_path.is_file():
        ctx = {
            "MEMORY_TITLE": title,
            "MEMORY_MODE": _detect_memory_mode(memory_root),
            "DEFAULT_ENTITY": "shared",
            "DATE": today_iso(),
        }
        try:
            rendered = render_template("Engineering_Principles.md", ctx, memory_root)
        except FileNotFoundError:
            rendered = (
                "---\n"
                f'title: "{title} — Cross-Cutting Engineering Principles"\n'
                'entity: "shared"\n'
                'compartment: "cleanroom"\n'
                'note_type: "engineering_principles"\n'
                "authoritative: false\n"
                f'last_synced: "{today_iso()}"\n'
                "---\n\n"
                f"# {title} — Cross-Cutting Engineering Principles (`PRIN-xxx`)\n\n"
                "## 1. Cross-Cutting Principles Ledger (`4` Archetypes: `trap` · `dead-end` · `trade-off` · `win`)\n\n"
                "| ID | Archetype | Tier | Date | Scope | Transferable Principle Summary | Lineage Receipt |\n"
                "| :--- | :---: | :---: | :--- | :--- | :--- | :--- |\n\n"
                "---\n\n"
                "## 2. Active Cross-Cutting Principles (`TIER0` & `TIER2`)\n"
            )
        atomic_write_text(prin_path, rendered)
        created = True
    if sync_trees:
        try:
            sync_directory_trees(memory_root)
        except Exception:
            pass
    return {
        "status": "PASS",
        "principles_file": str(prin_path),
        "created": created,
    }


def _natural_vol_sort_key(p: Path) -> tuple[int, str]:
    """Order `Vol_01` / base file `< Vol_02 < ... < Vol_10` naturally."""
    m = re.search(r"_Vol_(\d+)\.md$", p.name, re.IGNORECASE)
    return (int(m.group(1)) if m else 1, p.name.lower())


def _iter_project_lesson_files(proj_dir: Path, canonical_proj: str) -> dict[str, list[Path]]:
    """Return ordered active pages, archive volumes, and playbooks for `Projects/<Project>`."""
    main_pages: list[Path] = []
    v1 = proj_dir / f"{canonical_proj}_Lessons_Learned.md"
    if v1.is_file():
        main_pages.append(v1)
    pages_dir = proj_dir / "Pages"
    if pages_dir.is_dir():
        main_pages.extend(sorted(pages_dir.glob(f"{canonical_proj}_Lessons_Vol_*.md"), key=_natural_vol_sort_key))

    arch_pages: list[Path] = []
    arch_dir = proj_dir / "Archive"
    arch_v1 = arch_dir / f"{canonical_proj}_Lessons_Archive.md"
    if arch_v1.is_file():
        arch_pages.append(arch_v1)
    if arch_dir.is_dir():
        arch_pages.extend(sorted(arch_dir.glob(f"{canonical_proj}_Lessons_Archive_Vol_*.md"), key=_natural_vol_sort_key))

    pb_pages: list[Path] = []
    pb_v1 = proj_dir / f"{canonical_proj}_Playbooks.md"
    if pb_v1.is_file():
        pb_pages.append(pb_v1)
    return {"main": main_pages, "archive": arch_pages, "playbooks": pb_pages}


def _iter_principles_files(memory_root: Path) -> dict[str, list[Path]]:
    """Return paginated `Principles/` active and archive book pages."""
    prin_dir = memory_root.resolve() / "Principles"
    active: list[Path] = []
    archive: list[Path] = []
    if (prin_dir / "Engineering_Principles.md").is_file():
        active.append(prin_dir / "Engineering_Principles.md")
    if (prin_dir / "Pages").is_dir():
        active.extend(sorted((prin_dir / "Pages").glob("Engineering_Principles_Vol_*.md"), key=_natural_vol_sort_key))
    if (prin_dir / "Archive" / "Engineering_Principles_Archive.md").is_file():
        archive.append(prin_dir / "Archive" / "Engineering_Principles_Archive.md")
    if (prin_dir / "Archive").is_dir():
        archive.extend(
            sorted((prin_dir / "Archive").glob("Engineering_Principles_Archive_Vol_*.md"), key=_natural_vol_sort_key)
        )
    return {"active": active, "archive": archive}


def _iter_host_runtime_files(memory_root: Path) -> dict[str, list[Path]]:
    """Return paginated `Host_Runtime/` workstation-shared active and archive book pages."""
    hr_dir = memory_root.resolve() / "Host_Runtime"
    active: list[Path] = []
    archive: list[Path] = []
    if (hr_dir / "Host_Runtime_Lessons.md").is_file():
        active.append(hr_dir / "Host_Runtime_Lessons.md")
    if (hr_dir / "Pages").is_dir():
        active.extend(sorted((hr_dir / "Pages").glob("Host_Runtime_Lessons_Vol_*.md"), key=_natural_vol_sort_key))
    if (hr_dir / "Archive" / "Host_Runtime_Archive.md").is_file():
        archive.append(hr_dir / "Archive" / "Host_Runtime_Archive.md")
    if (hr_dir / "Archive").is_dir():
        archive.extend(sorted((hr_dir / "Archive").glob("Host_Runtime_Archive_Vol_*.md"), key=_natural_vol_sort_key))
    return {"active": active, "archive": archive}


def init_host_runtime(
    memory_root: Path,
    title: str = "Engineering Memory",
    sync_trees: bool = False,
) -> dict[str, Any]:
    """Ensure `<memory_root>/Host_Runtime/Host_Runtime_Lessons.md` exists (`entity: shared`, `compartment: private`)."""
    memory_root = memory_root.resolve()
    hr_dir = memory_root / "Host_Runtime"
    hr_dir.mkdir(parents=True, exist_ok=True)
    hr_path = hr_dir / "Host_Runtime_Lessons.md"
    created = False
    if not hr_path.is_file():
        rendered = (
            "---\n"
            f'title: "{title} — Workstation Host & Local-Model Runtime Shelf"\n'
            'entity: "shared"\n'
            'compartment: "private"\n'
            'note_type: "host_runtime_lessons"\n'
            "authoritative: false\n"
            f'last_synced: "{today_iso()}"\n'
            "---\n\n"
            "# Host_Runtime — Shared Workstation & Local-Model Runtime Ledger (`LL-HOST-xxx` / `LL-WS-xx`)\n\n"
            "> **Cross-Project Host Shelf (`entity: shared`, `compartment: private`, `authoritative: false`)**: "
            "Stores workstation-wide tool constraints and local LLM behavioral bounds shared across repositories on this machine. "
            "Never stores client secrets, proprietary project specs, or non-portable `Principles/` prose.\n\n"
            "<!-- SUBSYSTEM-INVARIANTS:START -->\n"
            "| Subsystem / Runtime | Must-Keep Invariants (`Chesterton's Fence`) | Retired Bloat / Anti-Patterns (`Never Re-Add`) | Governing `LL-IDs` |\n"
            "| :--- | :--- | :--- | :--- |\n"
            "<!-- SUBSYSTEM-INVARIANTS:END -->\n\n"
            "## 1. Quick-Lookup Runtime Index\n\n"
            "| ID | Tier | Archetype | Date | Scope | Guardrail Summary | Location |\n"
            "| :--- | :---: | :---: | :--- | :--- | :--- | :--- |\n\n"
            "---\n\n"
            "## 2. Active Host & Local-Model Runtime Entries (`TIER0` & `TIER2`)\n"
        )
        atomic_write_text(hr_path, rendered)
        created = True
    if sync_trees:
        try:
            sync_directory_trees(memory_root)
        except Exception:
            pass
    return {
        "status": "PASS",
        "host_runtime_file": str(hr_path),
        "created": created,
    }


def init_memory_root(
    memory_root: Path,
    mode: str = "headless",
    default_entity: str = "Default_Entity",
    title: str = "Engineering Memory",
    eject_templates: bool = False,
) -> dict[str, Any]:
    """Scaffold a Dual-Mode (`headless` or `obsidian`) memory root directory (`Templates/` stays sparse unless `eject_templates=True`)."""
    memory_root = memory_root.resolve()
    for subdir in ("Directory", "Profile", "Principles", "Projects", "Tasks", "Standards_and_Specs", "Templates", "Diagrams"):
        (memory_root / subdir).mkdir(parents=True, exist_ok=True)

    # Keep `<memory_root>/Templates/` sparse by default so `Homunculus/templates/memory/` upgrades are never shadowed;
    # copy canonical `.md` templates only when explicitly requested via `--eject-templates`.
    src_templates = HOMUNCULUS_ROOT / "templates" / "memory"
    copied_templates: list[str] = []
    if eject_templates and src_templates.is_dir():
        for tmpl in sorted(src_templates.glob("*.md")):
            dst = memory_root / "Templates" / tmpl.name
            if not dst.exists():
                shutil.copy2(tmpl, dst)
                copied_templates.append(str(dst))

    ctx = {
        "MEMORY_TITLE": title,
        "MEMORY_MODE": mode,
        "DEFAULT_ENTITY": default_entity,
        "DATE": today_iso(),
    }
    readme_path = memory_root / "README.md"
    if not readme_path.exists():
        readme_path.write_text(render_template("Memory_Map_README.md", ctx, memory_root), encoding="utf-8")

    standards_path = memory_root / "Standards_and_Specs" / "Standards_Index.md"
    if not standards_path.exists():
        standards_path.write_text(render_template("Global_Standards_Index.md", ctx, memory_root), encoding="utf-8")

    profile_path = memory_root / "Profile" / "Decision_Profile.md"
    if not profile_path.exists():
        try:
            profile_path.write_text(render_template("Decision_Profile.md", ctx, memory_root), encoding="utf-8")
        except FileNotFoundError:
            pass

    agents_md_path = memory_root / "AGENTS.md"
    if not agents_md_path.exists():
        try:
            agents_md_path.write_text(render_template("AGENTS.md", ctx, memory_root), encoding="utf-8")
        except FileNotFoundError:
            pass

    prin_res = init_principles_hub(memory_root, title=title, sync_trees=False)

    sync_directory_trees(memory_root)
    if mode == "obsidian":
        _write_obsidian_extras(memory_root)

    return {
        "status": "PASS",
        "memory_root": str(memory_root),
        "mode": mode,
        "default_entity": default_entity,
        "principles_file": prin_res["principles_file"],
        "templates_seeded": len(copied_templates),
    }


def _hex_to_obsidian_rgb(hex_code: str) -> int:
    return int(hex_code.lstrip("#"), 16)


def _detect_memory_mode(memory_root: Path) -> str:
    readme_path = memory_root / "README.md"
    if readme_path.is_file():
        fm, _ = parse_stdlib_frontmatter(readme_path.read_text(encoding="utf-8", errors="ignore"))
        mode_val = str(fm.get("memory_mode", "")).strip().lower()
        if mode_val in ("headless", "obsidian"):
            return mode_val
    if (memory_root / ".obsidian").is_dir() or (memory_root / "Projects" / "Projects_Directory.base").is_file():
        return "obsidian"
    return "headless"


def sync_obsidian_visual_brain(
    memory_root: Path,
    export_canvas: bool = False,
    canvas_out_dir: Path | None = None,
) -> dict[str, Any]:
    """
    Dynamic Obsidian Visual-Brain Generator (`--sync-visuals` in `obsidian` mode & `--export-canvas`):
    100% dynamically discovers indexed entities, project hubs, telemetry manifests, and task umbrellas to build:
      1. `Projects/Projects_Directory.base` (with dynamic per-entity filtered views + universal portfolio views)
      2. `.obsidian/graph.json` semantic colorGroups (preserving existing user physics/zoom settings)
      3. `Diagrams/Project_Ecosystem_Map.canvas` (JSON Canvas 1.0 topology grouped by entity with zero cross-entity edges)
    """
    memory_root = memory_root.resolve()
    projects_dir = memory_root / "Projects"
    projects_dir.mkdir(parents=True, exist_ok=True)
    written_files: list[str] = []

    # Discover all indexed project hubs grouped by entity
    entities_map: dict[str, list[dict[str, Any]]] = {}
    for hub in sorted(projects_dir.glob("*/*.md")):
        if hub.stem != hub.parent.name:
            continue
        text = hub.read_text(encoding="utf-8", errors="ignore")
        fm, _ = parse_stdlib_frontmatter(text)
        proj = hub.stem
        ent = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
        comp = str(fm.get("compartment", "private")).strip()
        ptype = str(fm.get("project_type", "software")).strip()
        worktree = str(fm.get("checkpoint_worktree", fm.get("status", "clean"))).strip()
        has_tbd = bool(re.search(r"\[(?:TBD|CONFLICT)", text, re.IGNORECASE))
        has_hw = (hub.parent / f"{proj}_Hardware.md").is_file()
        has_sw = (hub.parent / f"{proj}_Software.md").is_file()
        entities_map.setdefault(ent, []).append({
            "project": proj,
            "entity": ent,
            "compartment": comp,
            "project_type": ptype,
            "worktree": worktree,
            "has_tbd": has_tbd,
            "has_hw": has_hw,
            "has_sw": has_sw,
            "rel_hub": f"Projects/{proj}/{proj}.md",
        })

    # 1. Generate dynamic `Projects/Projects_Directory.base`
    base_lines = [
        "# Auto-generated by Homunculus sync_memory.py (Dual-Mode Obsidian Visual-Brain)",
        "filters:",
        "  and:",
        '    - file.inFolder("Projects")',
        '    - file.ext == "md"',
        '    - "project != null"',
        "",
        "properties:",
        "  file.name:",
        '    displayName: "Project Dossier"',
        "  note.entity:",
        '    displayName: "Entity"',
        "  note.compartment:",
        '    displayName: "Compartment"',
        "  note.project_type:",
        '    displayName: "Archetype"',
        "  note.status:",
        '    displayName: "Status"',
        "  note.repo_head_sha:",
        '    displayName: "HEAD SHA"',
        "  note.checkpoint_worktree:",
        '    displayName: "Worktree State"',
        "  note.last_synced:",
        '    displayName: "Last Synced"',
        "  note.local_path:",
        '    displayName: "Repository Path"',
        "",
        "views:",
        "  - type: table",
        '    name: "All Indexed Projects"',
        "    order:",
        "      - file.name",
        "      - note.entity",
        "      - note.compartment",
        "      - note.project_type",
        "      - note.status",
        "      - note.repo_head_sha",
        "      - note.checkpoint_worktree",
        "      - note.last_synced",
        "      - note.local_path",
    ]
    for ent_name in sorted(entities_map.keys()):
        base_lines.extend([
            "  - type: table",
            f'    name: "Entity: {ent_name}"',
            "    filters:",
            "      and:",
            f"        - 'entity == \"{ent_name}\"'",
            "    order:",
            "      - file.name",
            "      - note.compartment",
            "      - note.project_type",
            "      - note.status",
            "      - note.repo_head_sha",
            "      - note.checkpoint_worktree",
            "      - note.local_path",
        ])
    base_lines.extend([
        "  - type: cards",
        '    name: "Session Handoff & Checkpoint Cards"',
        "    order:",
        "      - file.name",
        "      - note.entity",
        "      - note.compartment",
        "      - note.repo_head_sha",
        "      - note.checkpoint_worktree",
    ])
    projects_base = projects_dir / "Projects_Directory.base"
    projects_base.write_text("\n".join(base_lines) + "\n", encoding="utf-8")
    written_files.append(str(projects_base))

    # 2. Update `.obsidian/graph.json` semantic colorGroups if `.obsidian/` exists or in obsidian mode
    obs_dir = memory_root / ".obsidian"
    obs_dir.mkdir(parents=True, exist_ok=True)
    graph_path = obs_dir / "graph.json"
    color_groups: list[dict[str, Any]] = [
        {"query": 'path:"Directory"', "color": {"a": 1, "rgb": _hex_to_obsidian_rgb("#03A6D9")}},
        {"query": 'path:"Tasks"', "color": {"a": 1, "rgb": _hex_to_obsidian_rgb("#FE8019")}},
        {"query": "file:_Hardware", "color": {"a": 1, "rgb": _hex_to_obsidian_rgb("#8EC07C")}},
        {"query": "file:_Software", "color": {"a": 1, "rgb": _hex_to_obsidian_rgb("#83A598")}},
        {"query": "file:_Lessons_Learned", "color": {"a": 1, "rgb": _hex_to_obsidian_rgb("#D3869B")}},
        {"query": 'path:"Quarantine"', "color": {"a": 1, "rgb": _hex_to_obsidian_rgb("#FB4934")}},
        {"query": 'path:"Standards_and_Specs"', "color": {"a": 1, "rgb": _hex_to_obsidian_rgb("#FABD2F")}},
        {"query": 'path:"Templates"', "color": {"a": 1, "rgb": _hex_to_obsidian_rgb("#B8BB26")}},
    ]
    entity_palette = ("#FF3985", "#03A6D9", "#B8BB26", "#D3869B", "#83A598", "#FABD2F")
    for idx, ent_name in enumerate(sorted(entities_map.keys())):
        hex_col = entity_palette[idx % len(entity_palette)]
        color_groups.append(
            {"query": f'["entity":"{ent_name}"]', "color": {"a": 1, "rgb": _hex_to_obsidian_rgb(hex_col)}}
        )
    color_groups.append({"query": 'path:"Projects"', "color": {"a": 1, "rgb": _hex_to_obsidian_rgb("#FF3985")}})

    gdata: dict[str, Any] = {}
    if graph_path.is_file():
        try:
            gdata = json.loads(graph_path.read_text(encoding="utf-8"))
        except Exception:
            gdata = {}
    gdata["colorGroups"] = color_groups
    gdata["collapse-color-groups"] = False
    graph_path.write_text(json.dumps(gdata, indent=2) + "\n", encoding="utf-8")
    written_files.append(str(graph_path))

    # 3. Optional JSON Canvas 1.0 Topology Map (`--export-canvas`)
    canvas_path_str = ""
    if export_canvas or canvas_out_dir is not None:
        out_dir = canvas_out_dir.resolve() if canvas_out_dir is not None else (memory_root / "Diagrams")
        out_dir.mkdir(parents=True, exist_ok=True)
        canvas_file = out_dir / "Project_Ecosystem_Map.canvas"

        nodes: list[dict[str, Any]] = [
            {
                "id": "nd-root-readme",
                "type": "file",
                "file": "README.md",
                "x": 0,
                "y": -380,
                "width": 520,
                "height": 240,
                "color": "#FABD2F",
            },
            {
                "id": "nd-projects-base",
                "type": "file",
                "file": "Projects/Projects_Directory.base",
                "x": 580,
                "y": -380,
                "width": 480,
                "height": 240,
                "color": "#8EC07C",
            },
        ]
        edges: list[dict[str, Any]] = []

        cur_y = -60
        for e_idx, ent_name in enumerate(sorted(entities_map.keys())):
            projs = entities_map[ent_name]
            ent_safe = sanitize_entity_filename(ent_name)
            ent_color = entity_palette[e_idx % len(entity_palette)]
            cols = max(1, min(4, len(projs)))
            rows_cnt = (len(projs) + cols - 1) // cols
            grp_width = max(620, cols * 440 + 420)
            grp_height = max(420, rows_cnt * 460 + 100)
            grp_id = f"grp-entity-{ent_safe.lower()}"

            nodes.append({
                "id": grp_id,
                "type": "group",
                "label": f"Entity Compartment: {ent_name} ({len(projs)} Projects — Zero Cross-Entity Links)",
                "x": -60,
                "y": cur_y,
                "width": grp_width,
                "height": grp_height,
                "color": ent_color,
            })

            umb_rel = f"Tasks/{ent_safe}_Tasks.md"
            umb_id = f"nd-tasks-{ent_safe.lower()}"
            if (memory_root / umb_rel).is_file():
                nodes.append({
                    "id": umb_id,
                    "type": "file",
                    "file": umb_rel,
                    "x": -20,
                    "y": cur_y + 50,
                    "width": 340,
                    "height": 320,
                    "color": "#FE8019",
                })

            for p_idx, p_info in enumerate(projs):
                col = p_idx % cols
                row = p_idx // cols
                px = 360 + col * 430
                py = cur_y + 50 + row * 440
                pname = p_info["project"]
                pid = f"nd-proj-{pname.lower()}"

                # Health color: orange if dirty, yellow if open TBD, green if clean
                wt_low = p_info["worktree"].lower()
                if "dirty" in wt_low:
                    p_color = "#FE8019"
                elif p_info["has_tbd"]:
                    p_color = "#FABD2F"
                else:
                    p_color = "#8EC07C"

                nodes.append({
                    "id": pid,
                    "type": "file",
                    "file": p_info["rel_hub"],
                    "x": px,
                    "y": py,
                    "width": 380,
                    "height": 220,
                    "color": p_color,
                })

                if (memory_root / umb_rel).is_file():
                    edges.append({
                        "id": f"ed-task-{pname.lower()}",
                        "fromNode": umb_id,
                        "fromSide": "right",
                        "toNode": pid,
                        "toSide": "left",
                        "toEnd": "arrow",
                        "label": "Single-Writer Tasks",
                        "color": "#FE8019",
                    })

                if p_info["has_hw"]:
                    hw_id = f"nd-hw-{pname.lower()}"
                    nodes.append({
                        "id": hw_id,
                        "type": "file",
                        "file": f"Projects/{pname}/{pname}_Hardware.md",
                        "x": px,
                        "y": py + 240,
                        "width": 380,
                        "height": 150,
                        "color": "#8EC07C",
                    })
                    edges.append({
                        "id": f"ed-hw-{pname.lower()}",
                        "fromNode": hw_id,
                        "fromSide": "top",
                        "toNode": pid,
                        "toSide": "bottom",
                        "toEnd": "arrow",
                        "label": "CAD / CFG Telemetry",
                        "color": "#8EC07C",
                    })
                elif p_info["has_sw"]:
                    sw_id = f"nd-sw-{pname.lower()}"
                    nodes.append({
                        "id": sw_id,
                        "type": "file",
                        "file": f"Projects/{pname}/{pname}_Software.md",
                        "x": px,
                        "y": py + 240,
                        "width": 380,
                        "height": 150,
                        "color": "#83A598",
                    })
                    edges.append({
                        "id": f"ed-sw-{pname.lower()}",
                        "fromNode": sw_id,
                        "fromSide": "top",
                        "toNode": pid,
                        "toSide": "bottom",
                        "toEnd": "arrow",
                        "label": "Software Telemetry",
                        "color": "#83A598",
                    })

            cur_y += grp_height + 80

        canvas_payload = {"nodes": nodes, "edges": edges}
        canvas_file.write_text(json.dumps(canvas_payload, indent=2) + "\n", encoding="utf-8")
        canvas_path_str = str(canvas_file)
        written_files.append(canvas_path_str)

    return {
        "status": "PASS",
        "entities_indexed": len(entities_map),
        "projects_indexed": sum(len(v) for v in entities_map.values()),
        "canvas_file": canvas_path_str,
        "written_files": written_files,
    }


def _write_obsidian_extras(memory_root: Path) -> list[str]:
    """Create or refresh Obsidian `.base` and `.obsidian/graph.json` files when operating in `obsidian` vault mode."""
    res = sync_obsidian_visual_brain(memory_root, export_canvas=False)
    return res["written_files"]


def convert_memory_mode(memory_root: Path, target_mode: str) -> dict[str, Any]:
    """Switch an existing memory tree between `headless` and `obsidian` modes non-destructively."""
    readme_path = memory_root / "README.md"
    if readme_path.is_file():
        updated = update_frontmatter_fields(
            readme_path.read_text(encoding="utf-8"),
            {"memory_mode": target_mode, "last_synced": today_iso()},
        )
        readme_path.write_text(updated, encoding="utf-8")

    extras: list[str] = []
    base_file = memory_root / "Projects" / "Projects_Directory.base"
    if target_mode == "obsidian":
        extras = _write_obsidian_extras(memory_root)
    elif target_mode == "headless" and base_file.is_file():
        base_file.unlink()

    return {
        "status": "PASS",
        "memory_root": str(memory_root),
        "converted_to": target_mode,
        "obsidian_extras": extras,
    }


def init_project(
    memory_root: Path,
    project_name: str,
    repo_path: Path | None = None,
    project_type: str = "software",
    entity: str = "Default_Entity",
    compartment: str = "private",
) -> dict[str, Any]:
    """
    Scaffold a self-contained project folder under `<memory_root>/Projects/<Project>/`:
      - `<Project>.md` (Hub Dossier + `AUTO-TREE` + `Quarantine Zone`)
      - `<Project>_Hardware.md` (if `project_type` in `("hardware", "hybrid")`)
      - `<Project>_Software.md` (if `project_type` in `("software", "hybrid")`)
      - `<Project>_Lessons_Learned.md` & `<Project>_Playbooks.md`
      - `Quarantine/Quarantine_README.md` (`quarantine: true` unverified holding zone; `Templates/` created lazily via `--create-project-template`)
      - Registers project inside `Tasks/<Entity>_Tasks.md` and `<memory_root>/README.md`.
    """
    memory_root = memory_root.resolve()
    if not (memory_root / "Projects").is_dir():
        init_memory_root(memory_root, mode="headless", default_entity=entity)

    proj_dir = memory_root / "Projects" / project_name
    proj_dir.mkdir(parents=True, exist_ok=True)
    (proj_dir / "Quarantine").mkdir(parents=True, exist_ok=True)

    resolved_repo = repo_path.resolve() if repo_path else proj_dir
    try:
        local_path_str = os.path.relpath(resolved_repo, memory_root).replace("\\", "/")
    except ValueError:
        local_path_str = resolved_repo.as_posix()

    head_sha = get_git_head_sha(resolved_repo)
    tree_block, tree_hash = build_repo_auto_tree(resolved_repo)
    wt_init, _ = get_git_worktree_state(resolved_repo)
    entity_safe = sanitize_entity_filename(entity)

    telemetry_rows: list[str] = []
    if project_type in ("hardware", "hybrid"):
        telemetry_rows.append(
            f"| **Hardware Telemetry (`_Hardware.md`)** | [`{project_name}_Hardware.md`]({project_name}_Hardware.md) | "
            "Verified CAD geometry (`.step`/`.stl`), fasteners, and `.cfg`/PCB pinouts. |\n"
        )
    if project_type in ("software", "hybrid"):
        telemetry_rows.append(
            f"| **Software Telemetry (`_Software.md`)** | [`{project_name}_Software.md`]({project_name}_Software.md) | "
            "Verified runtime entrypoints, CLI flag contracts, schemas, and test receipts. |\n"
        )

    ctx = {
        "PROJECT": project_name,
        "ENTITY": entity,
        "ENTITY_SAFE": entity_safe,
        "COMPARTMENT": compartment,
        "PROJECT_TYPE": project_type,
        "LOCAL_PATH": local_path_str,
        "REPO_HEAD_SHA": head_sha,
        "TREE_HASH": tree_hash,
        "INVENTORY_SHA256": "UNSYNCED",
        "TELEMETRY_ROWS": "".join(telemetry_rows),
        "DATE": today_iso(),
    }

    created_files: list[str] = []
    hub_path = proj_dir / f"{project_name}.md"
    if not hub_path.exists():
        hub_text = render_template("Project_Hub.md", ctx, memory_root)
        hub_text = replace_marker_block(hub_text, "AUTO-TREE", tree_block)
        hub_text = update_frontmatter_fields(hub_text, {"checkpoint_worktree": wt_init if wt_init != "untracked" else "clean"})
        hub_path.write_text(hub_text, encoding="utf-8")
        created_files.append(str(hub_path))

    if project_type in ("hardware", "hybrid"):
        hw_path = proj_dir / f"{project_name}_Hardware.md"
        if not hw_path.exists():
            hw_path.write_text(render_template("Project_Hardware.md", ctx, memory_root), encoding="utf-8")
            created_files.append(str(hw_path))

    if project_type in ("software", "hybrid"):
        sw_path = proj_dir / f"{project_name}_Software.md"
        if not sw_path.exists():
            sw_path.write_text(render_template("Project_Software.md", ctx, memory_root), encoding="utf-8")
            created_files.append(str(sw_path))

    ll_path = proj_dir / f"{project_name}_Lessons_Learned.md"
    if not ll_path.exists():
        ll_path.write_text(render_template("Project_Lessons_Learned.md", ctx, memory_root), encoding="utf-8")
        created_files.append(str(ll_path))

    pb_path = proj_dir / f"{project_name}_Playbooks.md"
    if not pb_path.exists():
        try:
            pb_path.write_text(render_template("Project_Playbooks.md", ctx, memory_root), encoding="utf-8")
            created_files.append(str(pb_path))
        except FileNotFoundError:
            pass

    quar_path = proj_dir / "Quarantine" / "Quarantine_README.md"
    if not quar_path.exists():
        quar_path.write_text(render_template("Quarantine_Note.md", ctx, memory_root), encoding="utf-8")
        created_files.append(str(quar_path))

    # Register in entity-specific Task Umbrella (`Tasks/<Entity>_Tasks.md`)
    task_file = memory_root / "Tasks" / f"{entity_safe}_Tasks.md"
    if not task_file.exists():
        task_file.write_text(render_template("Task_Umbrella.md", ctx, memory_root), encoding="utf-8")
        created_files.append(str(task_file))
    else:
        t_text = task_file.read_text(encoding="utf-8")
        proj_heading = f"### [`{project_name}`](../Projects/{project_name}/{project_name}.md)"
        if proj_heading not in t_text:
            new_sec = (
                f"{proj_heading} (`entity: {entity}`)\n"
                f"- [ ] Complete initial domain telemetry sync for `{project_name}`."
            )
            if "<!-- AUTO-PROJECT-TASKS:END -->" in t_text:
                t_text = t_text.replace(
                    "<!-- AUTO-PROJECT-TASKS:END -->",
                    f"\n{new_sec}\n<!-- AUTO-PROJECT-TASKS:END -->",
                )
            else:
                t_text = t_text.rstrip() + f"\n\n{new_sec}\n"
            task_file.write_text(t_text, encoding="utf-8")

    sync_task_rollups(memory_root)
    sync_root_project_index(memory_root)
    sync_directory_trees(memory_root)

    return {
        "status": "PASS",
        "project": project_name,
        "entity": entity,
        "compartment": compartment,
        "project_type": project_type,
        "created_files": created_files,
    }


def resolve_project_repo_state(
    memory_root: Path,
    project_name: str,
    repo_override: Path | None = None,
) -> tuple[Path, Path | None, dict[str, Any], str]:
    """
    3-Stage Station & Cloud-Detached Repository Resolver:
      - Stage 1 (`DIRECT_STATION`): `Path(local_path).is_dir()` exists on the current station -> use directly.
      - Stage 2 (`REANCHORED_WORKSPACE`): `local_path` from another station is missing -> check candidate
        workspace roots (`HOMUNCULUS_WORKSPACE_ROOT`, `<memory_root.parent>/<repo>`, or `<memory_root.parent.parent>/<group>/<repo>`).
      - Stage 3 (`DETACHED_CACHE`): Repo is not cloned locally (Cloud / Web / Detached mode) -> return `None`
        for `mounted_repo` (never fall back to `hub_path.parent` as a fake git repository).
    """
    memory_root = memory_root.resolve()
    hub_path = memory_root / "Projects" / project_name / f"{project_name}.md"
    if not hub_path.is_file():
        projects_dir = memory_root / "Projects"
        q_low = project_name.strip().lower()
        matched_hub: Path | None = None
        if projects_dir.is_dir():
            for cand_hub in sorted(projects_dir.glob("*/*.md")):
                if cand_hub.stem != cand_hub.parent.name:
                    continue
                if cand_hub.stem.lower() == q_low:
                    matched_hub = cand_hub
                    break
            if matched_hub is None:
                for cand_hub in sorted(projects_dir.glob("*/*.md")):
                    if cand_hub.stem != cand_hub.parent.name:
                        continue
                    fm_c, _ = parse_stdlib_frontmatter(cand_hub.read_text(encoding="utf-8", errors="ignore"))
                    proj_c = str(fm_c.get("project", "")).lower()
                    if q_low in cand_hub.stem.lower() or (proj_c and q_low in proj_c):
                        matched_hub = cand_hub
                        break
        if matched_hub is not None:
            hub_path = matched_hub
        else:
            raise FileNotFoundError(f"Project hub dossier not found: {hub_path}")
    _hub_txt, _hub_lines, _hub_sha, fm = _get_cached_file_snapshot(hub_path)
    if repo_override is not None:
        if repo_override.is_dir():
            return hub_path, repo_override.resolve(), fm, "DIRECT_STATION"
        return hub_path, None, fm, "DETACHED_CACHE"

    local_path_str = str(fm.get("local_path", "")).strip().replace("\\", "/")
    if local_path_str:
        cand = Path(local_path_str)
        if not cand.is_absolute():
            cand = Path(os.path.normpath(os.path.join(os.fspath(memory_root), local_path_str)))
        if cand.is_dir():
            cand_real = Path(os.path.realpath(cand))
            if cand_real != Path(os.path.realpath(hub_path.parent)):
                return hub_path, cand_real, fm, "DIRECT_STATION"

        # Stage 2: Cross-Machine Workspace Re-Anchor
        if os.environ.get("HOMUNCULUS_DISABLE_AUTO_REANCHOR", "").strip() != "1":
            raw_parts = [p for p in local_path_str.split("/") if p]
            repo_basename = raw_parts[-1] if raw_parts else hub_path.stem
            parent_group = raw_parts[-2] if len(raw_parts) >= 2 else ""
            candidate_roots: list[Path] = []
            env_ws = os.environ.get("HOMUNCULUS_WORKSPACE_ROOT", "").strip()
            if env_ws:
                ws_p = Path(env_ws.replace("\\", "/")).expanduser().resolve()
                if parent_group:
                    candidate_roots.append(ws_p / parent_group / repo_basename)
                candidate_roots.append(ws_p / repo_basename)
            if memory_root.parent.is_dir():
                candidate_roots.append(memory_root.parent / repo_basename)
                if parent_group:
                    candidate_roots.append(memory_root.parent / parent_group / repo_basename)
            if memory_root.parent.parent.is_dir():
                if parent_group:
                    candidate_roots.append(memory_root.parent.parent / parent_group / repo_basename)
                candidate_roots.append(memory_root.parent.parent / repo_basename)
            if repo_basename.lower() == "homunculus" and HOMUNCULUS_ROOT.is_dir():
                candidate_roots.append(HOMUNCULUS_ROOT)
            for re_cand in candidate_roots:
                if re_cand.is_dir() and re_cand.resolve() != hub_path.parent.resolve() and re_cand.resolve() != memory_root:
                    return hub_path, re_cand.resolve(), fm, "REANCHORED_WORKSPACE"

    # Stage 3: Cloud / Detached Cache Fallback
    return hub_path, None, fm, "DETACHED_CACHE"


def _resolve_project_repo(
    memory_root: Path,
    project_name: str,
    repo_override: Path | None = None,
) -> tuple[Path, Path, dict[str, Any]]:
    """Return (hub_path, repo_dir, frontmatter_dict) for backward-compatible callers."""
    hub_path, mounted_repo, fm, _stage = resolve_project_repo_state(memory_root, project_name, repo_override)
    return hub_path, (mounted_repo if mounted_repo is not None else hub_path.parent), fm


def rebind_station_paths(
    memory_root: Path,
    new_workspace_root: Path,
    project_filter: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Station Migration Re-Binder (`--rebind-station <new_workspace_root> [--dry-run]`):
    Re-links `local_path` across all indexed `Projects/<P>/<P>.md` (and companion `_Hardware.md` / `_Software.md`)
    when migrating a Parent Memory Vault to a new workstation directory layout.
    """
    memory_root = memory_root.resolve()
    new_root = new_workspace_root.expanduser().resolve()
    projects_dir = memory_root / "Projects"
    rebound: list[dict[str, str]] = []
    unchanged: list[str] = []
    detached: list[str] = []

    if not projects_dir.is_dir():
        return {
            "status": "PASS",
            "new_workspace_root": new_root.as_posix(),
            "dry_run": dry_run,
            "rebound_projects": rebound,
            "unchanged_projects": unchanged,
            "detached_projects": detached,
        }

    for hub in sorted(projects_dir.glob("*/*.md")):
        if hub.stem != hub.parent.name:
            continue
        proj = hub.stem
        if project_filter and proj.lower() != project_filter.strip().lower():
            continue
        text = hub.read_text(encoding="utf-8")
        fm, _ = parse_stdlib_frontmatter(text)
        old_path = str(fm.get("local_path", "")).strip().replace("\\", "/")
        if not old_path:
            detached.append(proj)
            continue

        raw_parts = [p for p in old_path.split("/") if p]
        repo_basename = raw_parts[-1] if raw_parts else proj
        parent_group = raw_parts[-2] if len(raw_parts) >= 2 else ""

        candidates: list[Path] = []
        if new_root.name == repo_basename:
            candidates.append(new_root)
        if parent_group:
            candidates.append(new_root / parent_group / repo_basename)
        candidates.append(new_root / repo_basename)
        if new_root.parent.is_dir():
            if parent_group:
                candidates.append(new_root.parent / parent_group / repo_basename)
            candidates.append(new_root.parent / repo_basename)
        if repo_basename.lower() == "homunculus" and HOMUNCULUS_ROOT.is_dir():
            candidates.append(HOMUNCULUS_ROOT)

        matched_target: Path | None = None
        for cand in candidates:
            if cand.is_dir() and cand.resolve() != hub.parent.resolve() and cand.resolve() != memory_root:
                matched_target = cand.resolve()
                break

        if matched_target is None:
            detached.append(proj)
            continue

        new_path_str = matched_target.as_posix()
        if new_path_str == old_path:
            unchanged.append(proj)
            continue

        rebound.append({"project": proj, "old_path": old_path, "new_path": new_path_str})
        if not dry_run:
            updated_hub = update_frontmatter_fields(text, {"local_path": new_path_str, "last_synced": today_iso()})
            hub.write_text(updated_hub, encoding="utf-8")
            for comp_suffix in ("_Hardware.md", "_Software.md"):
                comp_file = hub.parent / f"{proj}{comp_suffix}"
                if comp_file.is_file():
                    c_text = comp_file.read_text(encoding="utf-8")
                    c_text = update_frontmatter_fields(c_text, {"local_path": new_path_str})
                    c_text = re.sub(
                        r"^(- \*\*Repository Path:\*\*\s*`)[^`]+(`)",
                        rf"\g<1>{new_path_str}\2",
                        c_text,
                        flags=re.MULTILINE,
                    )
                    comp_file.write_text(c_text, encoding="utf-8")

    return {
        "status": "PASS",
        "new_workspace_root": new_root.as_posix(),
        "dry_run": dry_run,
        "rebound_count": len(rebound),
        "rebound_projects": rebound,
        "unchanged_projects": unchanged,
        "detached_projects": detached,
    }


SECTION_QUERY_CHOICES = (
    "all",
    "concept",
    "root",
    "inventory",
    "specs",
    "hazards",
    "architecture",
    "tbd",
    "tasks",
    "lessons",
    "playbooks",
    "invariants",
    "handoff",
    "hardware",
    "software",
)

SECTION_HEADING_KEYWORDS: dict[str, tuple[str, ...]] = {
    "concept": ("concept", "design philosophy", "executive architecture"),
    "root": ("concept", "design philosophy", "executive architecture"),
    "inventory": ("repository", "file inventory", "repository file tree", "auto-tree"),
    "specs": ("verified specs", "cots", "print matrix", "locked specifications", "key parameters"),
    "hazards": ("paramount assembly", "hazards", "mechanical \"whys\"", "critical"),
    "architecture": ("architectural decisions", "kinematic", "companion", "executive architecture"),
    "tbd": ("provenance status", "open [tbd]", "[conflict] ledger", "quarantine zone"),
    "tasks": ("active tasks", "task umbrella"),
    "handoff": ("session handoff", "kickstart", "session-handoff"),
}


def _extract_markdown_sections(text: str) -> list[tuple[int, str, str]]:
    """Return list of (heading_level, raw_heading_title, section_markdown_including_children)."""
    lines = text.replace("\r\n", "\n").split("\n")
    in_fm = False
    in_code = False
    headings: list[tuple[int, int, str]] = []
    for idx, ln in enumerate(lines):
        s = ln.strip()
        if idx == 0 and s == "---":
            in_fm = True
            continue
        if in_fm:
            if s == "---":
                in_fm = False
            continue
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = re.match(r"^(#{1,6})[ \t]+(.+?)[ \t]*$", ln)
        if m:
            headings.append((idx, len(m.group(1)), m.group(2).strip()))

    sections: list[tuple[int, str, str]] = []
    for i, (start_idx, lvl, raw_h) in enumerate(headings):
        end_idx = len(lines)
        for next_idx, next_lvl, _ in headings[i + 1 :]:
            if next_lvl <= lvl:
                end_idx = next_idx
                break
        body = "\n".join(lines[start_idx:end_idx]).rstrip()
        sections.append((lvl, raw_h, body))
    return sections


def _extract_project_tasks_from_umbrella(memory_root: Path, hub_path: Path, fm: dict[str, Any], project_name: str) -> tuple[str, str]:
    """Locate the owning task umbrella and extract the section matching `project_name`."""
    umbrella_rel = str(fm.get("task_umbrella", "")).strip().replace("\\", "/")
    task_path: Path | None = None
    if umbrella_rel:
        cand = (hub_path.parent / umbrella_rel.split("#", 1)[0]).resolve()
        if cand.is_file():
            task_path = cand
    if task_path is None:
        entity = str(fm.get("entity", "Default_Entity"))
        ent_safe = sanitize_entity_filename(entity)
        cand = memory_root / "Tasks" / f"{ent_safe}_Tasks.md"
        if cand.is_file():
            task_path = cand
    if task_path is None or not task_path.is_file():
        return "", ""

    rel_task = task_path.relative_to(memory_root).as_posix()
    t_text = task_path.read_text(encoding="utf-8", errors="ignore")
    t_sections = _extract_markdown_sections(t_text)
    p_low = project_name.lower()
    for lvl, raw_h, body in t_sections:
        if lvl in (2, 3):
            clean_h = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", raw_h).replace("`", "").strip().lower()
            if p_low == clean_h or p_low in clean_h:
                return rel_task, body
    return rel_task, ""


def query_project_section(
    memory_root: Path,
    project_name: str,
    section: str = "all",
    repo_override: Path | None = None,
) -> dict[str, Any]:
    """
    Targeted Memory Dossier & Section Reader (`--project <Name> --section <Section>`):
    Reads a project hub dossier or companion note (`lessons`, `hardware`, `software`) and expands
    transcluded `Tasks/<Entity>_Tasks.md#<Project>` items inline in a single read-only call.
    """
    memory_root = memory_root.resolve()
    hub_path, _repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    proj_dir = hub_path.parent
    rel_hub = hub_path.relative_to(memory_root).as_posix()
    sec_norm = section.strip().lower().replace("-", "_")
    if sec_norm not in SECTION_QUERY_CHOICES:
        raise ValueError(f"Unsupported --section '{section}'. Choose from: {', '.join(SECTION_QUERY_CHOICES)}")

    # Companion file sections: lessons, invariants, hardware, software
    if sec_norm == "invariants":
        return query_subsystem_invariants(memory_root, canonical_proj, "", repo_override)
    companion_map = {
        "lessons": (proj_dir / f"{canonical_proj}_Lessons_Learned.md", "Project Lessons Learned"),
        "playbooks": (proj_dir / f"{canonical_proj}_Playbooks.md", "Project Procedural Playbooks"),
        "hardware": (proj_dir / f"{canonical_proj}_Hardware.md", "Project Hardware Telemetry"),
        "software": (proj_dir / f"{canonical_proj}_Software.md", "Project Software Telemetry"),
    }
    if sec_norm in companion_map:
        comp_path, label = companion_map[sec_norm]
        if not comp_path.is_file():
            return {
                "status": "FAIL",
                "project": canonical_proj,
                "section": sec_norm,
                "source_file": comp_path.relative_to(memory_root).as_posix(),
                "header": f"[WARN] No companion `{comp_path.name}` found in `Projects/{canonical_proj}/`.",
                "content": "",
            }
        rel_comp = comp_path.relative_to(memory_root).as_posix()
        comp_text = comp_path.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip()
        return {
            "status": "PASS",
            "project": canonical_proj,
            "entity": str(fm.get("entity", "Default_Entity")),
            "compartment": str(fm.get("compartment", "private")),
            "section": sec_norm,
            "source_file": rel_comp,
            "header": f"=== {label}: {rel_comp} ===",
            "content": comp_text,
        }

    raw_text = hub_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    rel_task, task_body = _extract_project_tasks_from_umbrella(memory_root, hub_path, fm, canonical_proj)

    # Inline-expand Active Task Queue transclusion pointer when present
    expanded_text = raw_text
    if task_body:
        transcluded_block = f"<!-- Transcluded from {rel_task}#{canonical_proj} -->\n{task_body}"
        if "> **Active Task Queue**:" in expanded_text:
            expanded_text = re.sub(
                r"(> \*\*Active Task Queue\*\*:[^\n]*)",
                lambda m: f"{m.group(1)}\n\n{transcluded_block}",
                expanded_text,
                count=1,
            )
        elif "## 🎯 Active Tasks" not in expanded_text:
            expanded_text = expanded_text.rstrip() + f"\n\n## Active Tasks (Transcluded from `{rel_task}`)\n\n{transcluded_block}\n"

    if sec_norm == "all":
        return {
            "status": "PASS",
            "project": canonical_proj,
            "entity": str(fm.get("entity", "Default_Entity")),
            "compartment": str(fm.get("compartment", "private")),
            "section": "all",
            "source_file": rel_hub,
            "header": f"=== Dossier: {rel_hub} (Transclusions Expanded Inline) ===",
            "content": expanded_text.rstrip(),
        }

    if sec_norm == "tasks":
        if task_body:
            return {
                "status": "PASS",
                "project": canonical_proj,
                "entity": str(fm.get("entity", "Default_Entity")),
                "compartment": str(fm.get("compartment", "private")),
                "section": "tasks",
                "source_file": f"{rel_task}#{canonical_proj}",
                "header": f"=== Dossier Section [tasks]: {rel_task}#{canonical_proj} ===",
                "content": task_body,
            }

    sections = _extract_markdown_sections(expanded_text)
    kws = SECTION_HEADING_KEYWORDS.get(sec_norm, (sec_norm,))
    matched_blocks = [
        body for lvl, raw_h, body in sections if lvl == 2 and any(k in raw_h.lower() for k in kws)
    ]

    # Fallback to explicit marker blocks for handoff, inventory, or tbd if heading wording differs
    if not matched_blocks:
        if sec_norm == "handoff":
            blk = extract_marker_block(expanded_text, "SESSION-HANDOFF")
            if blk:
                matched_blocks.append(blk)
        elif sec_norm == "inventory":
            blk = extract_marker_block(expanded_text, "AUTO-TREE")
            if blk:
                matched_blocks.append(blk)
        elif sec_norm == "tbd":
            blk = extract_marker_block(expanded_text, "QUARANTINE-ZONE")
            if blk:
                matched_blocks.append(blk)

    if not matched_blocks:
        return {
            "status": "FAIL",
            "project": canonical_proj,
            "entity": str(fm.get("entity", "Default_Entity")),
            "compartment": str(fm.get("compartment", "private")),
            "section": sec_norm,
            "source_file": rel_hub,
            "header": f"[WARN] No section matching '{sec_norm}' in {rel_hub}",
            "content": "",
        }

    return {
        "status": "PASS",
        "project": canonical_proj,
        "entity": str(fm.get("entity", "Default_Entity")),
        "compartment": str(fm.get("compartment", "private")),
        "section": sec_norm,
        "source_file": rel_hub,
        "header": f"=== Dossier Section [{sec_norm}]: {rel_hub} ===",
        "content": "\n\n".join(matched_blocks),
    }


# ============================================================================
# Function 1 of 2: Dedicated Hardware Telemetry (`sync_hardware_telemetry`)
# ============================================================================
def _detect_step_unit_scale(
    text: str,
    xs: list[float],
    ys: list[float],
    zs: list[float],
) -> float:
    """Detect STEP file coordinate unit scale factor to millimeters (1.0=mm, 1000.0=m, 10.0=cm, 25.4=inch)."""
    if re.search(r"SI_UNIT\s*\(\s*\$\s*,\s*\.METRE\.\s*\)", text, re.IGNORECASE):
        return 1000.0
    if re.search(r"SI_UNIT\s*\(\s*\.CENTI\.\s*,\s*\.METRE\.\s*\)", text, re.IGNORECASE):
        return 10.0
    if re.search(r"CONVERSION_BASED_UNIT\s*\(\s*'INCH'", text, re.IGNORECASE):
        return 25.4
    if re.search(r"SI_UNIT\s*\(\s*\.MILLI\.\s*,\s*\.METRE\.\s*\)", text, re.IGNORECASE):
        return 1.0
    if xs and ys and zs:
        max_abs = max(max(abs(v) for v in xs), max(abs(v) for v in ys), max(abs(v) for v in zs))
        span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
        if 0.0 < max_abs <= 1.5 and 0.0 < span <= 1.5:
            return 1000.0
    return 1.0


def _parse_step_metrics(step_file: Path) -> tuple[str, str]:
    """Extract unit-scaled outer bounding box (X x Y x Z mm) from an ASCII STEP file (bbox-only stdlib fallback)."""
    text = step_file.read_text(encoding="utf-8", errors="ignore")
    vertex_refs = set(STEP_VERTEX_PT_RE.findall(text))
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    if vertex_refs:
        for m in STEP_INDEXED_PT_RE.finditer(text):
            if m.group(1) not in vertex_refs:
                continue
            try:
                xs.append(float(m.group(2)))
                ys.append(float(m.group(3)))
                zs.append(float(m.group(4)))
            except ValueError:
                continue
    if not xs:
        for m in STEP_CARTESIAN_PT_RE.finditer(text):
            try:
                xs.append(float(m.group(1)))
                ys.append(float(m.group(2)))
                zs.append(float(m.group(3)))
            except ValueError:
                continue
    unit_scale = _detect_step_unit_scale(text, xs, ys, zs)
    if xs and ys and zs:
        dx = (max(xs) - min(xs)) * unit_scale
        dy = (max(ys) - min(ys)) * unit_scale
        dz = (max(zs) - min(zs)) * unit_scale
        bbox = f"`{dx:.2f} x {dy:.2f} x {dz:.2f} mm`"
    else:
        bbox = "`[TBD: step_bbox]`"
    return bbox, "—"


def _parse_stl_metrics(stl_file: Path) -> str:
    """Extract bounding box (X x Y x Z mm) from binary or ASCII STL."""
    raw = stl_file.read_bytes()
    xs: list[float] = []
    ys: list[float] = []
    zs: list[float] = []
    if len(raw) >= 84 and not raw[:5].lower().startswith(b"solid"):
        tri_count = struct.unpack("<I", raw[80:84])[0]
        expected_len = 84 + tri_count * 50
        if len(raw) >= expected_len and tri_count > 0:
            offset = 84
            for _ in range(min(tri_count, 50000)):
                vals = struct.unpack("<12fH", raw[offset : offset + 50])
                xs.extend((vals[3], vals[6], vals[9]))
                ys.extend((vals[4], vals[7], vals[10]))
                zs.extend((vals[5], vals[8], vals[11]))
                offset += 50
    if not xs:
        text = raw.decode("utf-8", errors="ignore")
        for m in re.finditer(r"vertex\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)", text):
            xs.append(float(m.group(1)))
            ys.append(float(m.group(2)))
            zs.append(float(m.group(3)))
    if xs and ys and zs:
        return f"`{max(xs) - min(xs):.2f} x {max(ys) - min(ys):.2f} x {max(zs) - min(zs):.2f} mm`"
    return "`[TBD: stl_bbox]`"



def _sync_clean_bom_into_hardware_note(hw_path: Path, hub_path: Path, repo_dir: Path) -> None:
    """Sync verified `BOM.md` table rows into `AUTO-HARDWARE-BOM` ONLY when `BOM.md` is git-clean and conflict-free."""
    if not hw_path.is_file():
        return
    hw_txt = hw_path.read_text(encoding="utf-8", errors="ignore")
    bom_file = repo_dir / "BOM.md" if repo_dir.is_dir() else None
    if bom_file is None or not bom_file.is_file():
        if "<!-- AUTO-HARDWARE-BOM:START -->" in hw_txt:
            empty_bom = (
                "| Sub-Assembly / Category | Fastener / Component Spec | Verified Qty | Source Anchor (`path#Lstart-Lend`) | Notes |\n"
                "| :--- | :--- | :--- | :--- | :--- |\n"
                "| *(No `BOM.md` file present in repository)* | — | — | — | — |"
            )
            hw_path.write_text(replace_marker_block(hw_txt, "AUTO-HARDWARE-BOM", empty_bom), encoding="utf-8")
        return

    _wt, dirty_paths = get_git_worktree_state(repo_dir)
    bom_dirty = any(p.endswith("BOM.md") for p in dirty_paths)
    hub_txt = hub_path.read_text(encoding="utf-8", errors="ignore") if hub_path.is_file() else ""
    bom_conflicted = bool(re.search(r"\[(?:TBD:\s*)?CONFLICT[^\]]*BOM", hub_txt, flags=re.IGNORECASE))

    if bom_dirty or bom_conflicted:
        reason_tag = "unstaged git modifications in `BOM.md`" if bom_dirty else "active `[TBD: CONFLICT]` on `BOM.md` in project hub"
        withheld_block = (
            "| Status | Provenance Gate |\n"
            "| :--- | :--- |\n"
            f"| *(BOM.md sync withheld — {reason_tag}; resolve before promoting to authoritative `_Hardware.md`)* | `BOM.md` |"
        )
        if "<!-- AUTO-HARDWARE-BOM:START -->" in hw_txt:
            hw_path.write_text(replace_marker_block(hw_txt, "AUTO-HARDWARE-BOM", withheld_block), encoding="utf-8")
        return

    bom_lines_raw = bom_file.read_text(encoding="utf-8", errors="ignore").splitlines()
    extracted_tables: list[str] = []
    for idx_b, bln in enumerate(bom_lines_raw, start=1):
        sb = bln.strip()
        if sb.startswith("|"):
            extracted_tables.append(bln)
    if not extracted_tables:
        return
    bom_payload = "\n".join(extracted_tables)
    if "<!-- AUTO-HARDWARE-BOM:START -->" in hw_txt:
        hw_path.write_text(replace_marker_block(hw_txt, "AUTO-HARDWARE-BOM", bom_payload), encoding="utf-8")


def sync_hardware_telemetry(
    memory_root: Path,
    project_name: str,
    repo_override: Path | None = None,
) -> dict[str, Any]:
    """
    Single-Responsibility Hardware Telemetry Synchronizer (`--sync-hardware`).
    Scans CAD (`.step`/`.stp`/`.stl`/`.3mf`) and hardware config (`.cfg`/`.kicad_pcb`) files
    and updates `<Project>_Hardware.md` without touching software telemetry tables.
    """
    memory_root = memory_root.resolve()
    hub_path, repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    proj_dir = hub_path.parent
    hw_path = proj_dir / f"{project_name}_Hardware.md"
    if not hw_path.is_file():
        ctx = {
            "PROJECT": project_name,
            "ENTITY": str(fm.get("entity", "Default_Entity")),
            "COMPARTMENT": str(fm.get("compartment", "private")),
            "LOCAL_PATH": str(fm.get("local_path", repo_dir.as_posix())),
            "INVENTORY_SHA256": "INIT",
            "DATE": today_iso(),
        }
        hw_path.write_text(render_template("Project_Hardware.md", ctx, memory_root), encoding="utf-8")

    inspect_hw_candidates = list((HOMUNCULUS_ROOT / "skills").glob("*/scripts/inspect_hardware_ecosystem.py")) + list(
        (HOMUNCULUS_ROOT / "addons").glob("*/scripts/inspect_hardware_ecosystem.py")
    )
    inspect_hw_script = inspect_hw_candidates[0] if inspect_hw_candidates else (HOMUNCULUS_ROOT / "scripts" / "inspect_hardware_ecosystem.py")
    if inspect_hw_script.is_file():
        cmd = [
            sys.executable,
            str(inspect_hw_script),
            "--memory-root",
            str(memory_root),
            "--project",
            project_name,
            "--repo",
            str(repo_dir),
            "--sync-manifest",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode == 0:
            _sync_clean_bom_into_hardware_note(hw_path, hub_path, repo_dir)
            ent_hw = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
            sync_directory_trees(memory_root, entity_filter=ent_hw)
            hw_fm = parse_stdlib_frontmatter(hw_path.read_text(encoding="utf-8", errors="ignore"))[0]
            cad_c = int(hw_fm.get("step_count", 0) or 0) + int(hw_fm.get("stl_count", 0) or 0)
            cfg_c = int(hw_fm.get("firmware_count", 0) or 0)
            return {
                "status": "PASS",
                "telemetry_domain": "hardware",
                "project": project_name,
                "hardware_note": str(hw_path),
                "cad_files_indexed": cad_c,
                "cfg_files_indexed": cfg_c,
                "inventory_sha256": str(hw_fm.get("inventory_sha256", "")),
            }

    cad_rows: list[str] = [
        "| File Path | Format | Bounding Box (`X x Y x Z mm`) | Cylindrical Bore / Feature Summary | SHA-256 Prefix |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    cfg_rows: list[str] = [
        "| Config / Schematic File | Section / Component | Parameter / Pin | Verified Value | Line Anchor |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    hash_inputs: list[str] = []
    cad_count = 0
    cfg_count = 0

    for root, dirs, files in os.walk(repo_dir):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_TREE_DIRS and d != "Quarantine")
        for fname in sorted(files):
            fpath = Path(root) / fname
            rel_path = fpath.relative_to(repo_dir).as_posix()
            ext = fpath.suffix.lower()
            if ext in (".step", ".stp", ".stl", ".3mf"):
                cad_count += 1
                sha_prefix = hashlib.sha256(fpath.read_bytes()).hexdigest()[:10]
                hash_inputs.append(f"{rel_path}:{sha_prefix}")
                if ext in (".step", ".stp"):
                    bbox, bores = _parse_step_metrics(fpath)
                elif ext == ".stl":
                    bbox, bores = _parse_stl_metrics(fpath), "—"
                else:
                    bbox, bores = "`[3MF Archive]`", "—"
                cad_rows.append(f"| `{rel_path}` | `{ext.lstrip('.').upper()}` | {bbox} | {bores} | `{sha_prefix}` |")
            elif ext == ".cfg":
                cfg_count += 1
                sha_prefix = hashlib.sha256(fpath.read_bytes()).hexdigest()[:10]
                hash_inputs.append(f"{rel_path}:{sha_prefix}")
                current_sec = "global"
                in_multiline_val = False
                for lineno, line in enumerate(fpath.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
                    sec_m = CFG_SECTION_RE.match(line)
                    if sec_m:
                        current_sec = sec_m.group(1).strip()
                        in_multiline_val = False
                        continue
                    if line[:1] in (" ", "\t"):
                        if in_multiline_val:
                            continue
                    else:
                        in_multiline_val = False
                    if line.lstrip().startswith(("#", ";")):
                        continue
                    if re.match(r"^\s*[a-zA-Z0-9_]+\s*[:=]\s*$", line):
                        in_multiline_val = True
                        continue
                    kv_m = CFG_KV_RE.match(line)
                    if kv_m:
                        k = kv_m.group(1).strip()
                        v = kv_m.group(2).split("#", 1)[0].strip()
                        if k.lower() != "gcode" and v:
                            cfg_rows.append(
                                f"| `{rel_path}` | `[{current_sec}]` | `{k}` | `{v}` | `{rel_path}#L{lineno}-L{lineno}` |"
                            )

    if cad_count == 0:
        cad_rows.append("| *(No CAD files found in repository)* | — | — | — | — |")
    if len(cfg_rows) == 2:
        cfg_rows.append("| *(No hardware config parameters found in repository)* | — | — | — | — |")

    inv_sha = hashlib.sha256("\n".join(hash_inputs).encode("utf-8")).hexdigest()[:12]
    hw_text = hw_path.read_text(encoding="utf-8")
    hw_text = replace_marker_block(hw_text, "AUTO-HARDWARE-CAD", "\n".join(cad_rows))
    hw_text = replace_marker_block(hw_text, "AUTO-HARDWARE-CFG", "\n".join(cfg_rows))
    hw_text = update_frontmatter_fields(hw_text, {"inventory_sha256": inv_sha, "last_synced": today_iso()})
    hw_path.write_text(hw_text, encoding="utf-8")
    _sync_clean_bom_into_hardware_note(hw_path, hub_path, repo_dir)
    ent_hw_fb = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
    sync_directory_trees(memory_root, entity_filter=ent_hw_fb)

    return {
        "status": "PASS",
        "telemetry_domain": "hardware",
        "project": project_name,
        "hardware_note": str(hw_path),
        "cad_files_indexed": cad_count,
        "cfg_files_indexed": cfg_count,
        "inventory_sha256": inv_sha,
    }


# ============================================================================
# Function 2 of 2: Dedicated Software Telemetry (`sync_software_telemetry`)
# ============================================================================
def _inspect_python_module(py_file: Path) -> tuple[str, int]:
    """Extract CLI flags (`add_argument`) and top-level public functions/classes with `#Lstart-Lend` anchors via Unified AST Kernel."""
    info = homunculus_paths.inspect_python_ast_and_map(py_file)
    line_count = int(info.get("line_count", 0))
    cli_flags: list[str] = list(info.get("cli_flags", []))
    pub_syms = [s for s in info.get("symbols", []) if s.get("is_public")]

    # Prioritize classes and primary entrypoints alongside initial public helpers (up to 12 symbols)
    if len(pub_syms) > 12:
        head_syms = pub_syms[:5]
        head_names = {s["name"] for s in head_syms}
        tail_candidates = [
            s
            for s in pub_syms[5:]
            if s["name"] not in head_names
            and (
                s["kind"] == "class"
                or s["name"] == "main"
                or s["name"].startswith(("audit_", "verify_", "render_", "sync_", "inspect_", "build_", "resolve_", "ensure_"))
            )
        ]
        selected_syms = head_syms + tail_candidates[:7]
    else:
        selected_syms = pub_syms

    formatted_syms = [
        f"`{s['name']}()` (`#L{s['start_line']}-L{s['end_line']}`)" for s in selected_syms
    ]
    summary_parts: list[str] = []
    if cli_flags:
        shown_fl = "`, `".join(cli_flags[:25])
        more_fl = f" *(+{len(cli_flags) - 25} more)*" if len(cli_flags) > 25 else ""
        summary_parts.append(f"Flags: `{shown_fl}`{more_fl}")
    if formatted_syms:
        summary_parts.append("Symbols: " + ", ".join(formatted_syms))
    return (" — ".join(summary_parts) if summary_parts else "Module"), line_count


def sync_software_telemetry(
    memory_root: Path,
    project_name: str,
    repo_override: Path | None = None,
    test_receipt: str = "",
) -> dict[str, Any]:
    """
    Single-Responsibility Software Telemetry Synchronizer (`--sync-software`).
    Scans runtime entrypoints (`.py`, `.sh`, `.ps1`, `.ts`, `.js`, `.rs`, `.go`),
    configuration schemas (`.json`, `.toml`), and AST `def test_*` suites (`tests/test_*.py` / `test_*.py`),
    and updates `<Project>_Software.md` without touching hardware CAD/pinout tables.
    """
    memory_root = memory_root.resolve()
    hub_path, mounted_repo, fm, res_stage = resolve_project_repo_state(memory_root, project_name, repo_override)
    proj_dir = hub_path.parent
    sw_path = proj_dir / f"{project_name}_Software.md"
    if mounted_repo is None:
        return {
            "status": "DETACHED_CACHE",
            "resolution_stage": res_stage,
            "project": project_name,
            "software_file": str(sw_path),
            "detail": f"Repository path `{fm.get('local_path', 'UNSET')}` not mounted; cached `{sw_path.name}` preserved.",
        }
    repo_dir = mounted_repo
    if not sw_path.is_file():
        ctx = {
            "PROJECT": project_name,
            "ENTITY": str(fm.get("entity", "Default_Entity")),
            "COMPARTMENT": str(fm.get("compartment", "private")),
            "LOCAL_PATH": str(fm.get("local_path", repo_dir.as_posix())),
            "INVENTORY_SHA256": "INIT",
            "DATE": today_iso(),
        }
        sw_path.write_text(render_template("Project_Software.md", ctx, memory_root), encoding="utf-8")

    mod_rows: list[str] = [
        "| Script / Module Path | Language / Runtime | CLI Flags / Public Symbols | Line Count | SHA-256 Prefix |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    schema_rows: list[str] = [
        "| Schema / Config File | Format | Top-Level Keys / Contract Version | SHA-256 Prefix |",
        "| :--- | :--- | :--- | :--- |",
    ]
    test_rows: list[str] = [
        "| Test File | Test Classes | AST test_* Count | SHA-256 Prefix |",
        "| :--- | :--- | :---: | :---: |",
    ]
    hash_inputs: list[str] = []
    mod_count = 0
    schema_count = 0
    test_file_count = 0
    test_method_count = 0

    code_exts = {
        ".py": "Python 3.10+",
        ".sh": "POSIX Bash",
        ".ps1": "PowerShell",
        ".ts": "TypeScript",
        ".js": "JavaScript",
        ".rs": "Rust",
        ".go": "Go",
    }

    for root, dirs, files in os.walk(repo_dir):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_TREE_DIRS and d != "Quarantine")
        for fname in sorted(files):
            fpath = Path(root) / fname
            rel_path = fpath.relative_to(repo_dir).as_posix()
            ext = fpath.suffix.lower()
            if ext in code_exts:
                mod_count += 1
                if ext == ".py" and os.access(fpath, os.W_OK):
                    homunculus_paths.sync_script_navigation_map(fpath, write=True)
                sha_prefix = hashlib.sha256(fpath.read_bytes()).hexdigest()[:10]
                hash_inputs.append(f"{rel_path}:{sha_prefix}")
                if ext == ".py":
                    summary, lines = _inspect_python_module(fpath)
                else:
                    lines = len(fpath.read_text(encoding="utf-8", errors="ignore").splitlines())
                    summary = "Executable Script / Source"
                mod_rows.append(f"| `{rel_path}` | `{code_exts[ext]}` | {summary} | `{lines}` | `{sha_prefix}` |")
                is_test_py = ext == ".py" and fname.startswith("test_") and (
                    rel_path == fname or rel_path.startswith("tests/") or "/tests/" in rel_path
                )
                if is_test_py:
                    test_file_count += 1
                    try:
                        tree = ast.parse(fpath.read_text(encoding="utf-8", errors="ignore"))
                        cls_names = [
                            n.name for n in tree.body if isinstance(n, ast.ClassDef)
                        ] or [
                            n.name for n in ast.walk(tree) if isinstance(n, ast.ClassDef)
                        ]
                        t_cnt = sum(
                            1
                            for n in ast.walk(tree)
                            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_")
                        )
                    except SyntaxError:
                        cls_names = []
                        t_cnt = 0
                    test_method_count += t_cnt
                    cls_cell = ", ".join(f"`{cn}`" for cn in cls_names[:8])
                    if len(cls_names) > 8:
                        cls_cell += f" *(+{len(cls_names) - 8})*"
                    if not cls_cell:
                        cls_cell = "—"
                    test_rows.append(f"| `{rel_path}` | {cls_cell} | `{t_cnt}` | `{sha_prefix}` |")
            elif ext == ".json" and not fname.startswith("."):
                schema_count += 1
                raw_bytes = fpath.read_bytes()
                sha_prefix = hashlib.sha256(raw_bytes).hexdigest()[:10]
                hash_inputs.append(f"{rel_path}:{sha_prefix}")
                try:
                    data = json.loads(raw_bytes.decode("utf-8", errors="ignore"))
                    if isinstance(data, dict):
                        keys = ", ".join(f"`{k}`" for k in list(data.keys())[:6]) or "`{}` (empty object)"
                    else:
                        keys = f"`{type(data).__name__}`"
                except Exception:
                    keys = "JSON payload"
                schema_rows.append(f"| `{rel_path}` | `JSON` | {keys} | `{sha_prefix}` |")

    if mod_count == 0:
        mod_rows.append("| *(No software modules found in repository)* | — | — | — | — |")
    if schema_count == 0:
        schema_rows.append("| *(No JSON/config schemas found in repository)* | — | — | — |")
    if test_file_count == 0:
        test_rows.append("| *(No `test_*.py` suites indexed yet)* | — | `0` | — |")

    sw_text = sw_path.read_text(encoding="utf-8")
    receipt_clean = (test_receipt or "").strip()
    if receipt_clean:
        test_rows.append("")
        test_rows.append(f"**Latest Verified Test Receipt (`{today_iso()}`):** {receipt_clean}")
    else:
        prev_test_blk = extract_marker_block(sw_text, "AUTO-SOFTWARE-TESTS")
        for pln in prev_test_blk.splitlines():
            if pln.strip().startswith("**Latest Verified Test Receipt"):
                test_rows.append("")
                test_rows.append(pln.strip())
                break

    inv_sha = hashlib.sha256("\n".join(hash_inputs).encode("utf-8")).hexdigest()[:12]
    sw_text = replace_marker_block(sw_text, "AUTO-SOFTWARE-MODULES", "\n".join(mod_rows))
    sw_text = replace_marker_block(sw_text, "AUTO-SOFTWARE-SCHEMAS", "\n".join(schema_rows))
    tests_inner = "\n".join(test_rows)
    if "<!-- AUTO-SOFTWARE-TESTS:START -->" in sw_text:
        sw_text = replace_marker_block(sw_text, "AUTO-SOFTWARE-TESTS", tests_inner)
    else:
        s3_match = re.search(r"(?m)^##\s+3\..*$", sw_text)
        wrapped = f"<!-- AUTO-SOFTWARE-TESTS:START -->\n{tests_inner.rstrip()}\n<!-- AUTO-SOFTWARE-TESTS:END -->"
        if s3_match:
            after_pos = s3_match.end()
            next_h2 = re.search(r"(?m)^##\s+\d+\.", sw_text[after_pos:])
            if next_h2:
                sw_text = sw_text[:after_pos] + f"\n\n{wrapped}\n\n" + sw_text[after_pos + next_h2.start():]
            else:
                sw_text = sw_text[:after_pos] + f"\n\n{wrapped}\n"
        else:
            sw_text = sw_text.rstrip() + f"\n\n---\n\n## 3. Deterministic Test & Verification Receipts\n\n{wrapped}\n"
    sw_text = update_frontmatter_fields(sw_text, {"inventory_sha256": inv_sha, "last_synced": today_iso()})
    sw_path.write_text(sw_text, encoding="utf-8")
    ent_sw = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
    sync_directory_trees(memory_root, entity_filter=ent_sw)

    return {
        "status": "PASS",
        "telemetry_domain": "software",
        "project": project_name,
        "software_note": str(sw_path),
        "modules_indexed": mod_count,
        "schemas_indexed": schema_count,
        "test_files_indexed": test_file_count,
        "test_methods_counted": test_method_count,
        "test_receipt": receipt_clean,
        "inventory_sha256": inv_sha,
    }


def sync_project_tree(memory_root: Path, project_name: str, repo_override: Path | None = None) -> dict[str, Any]:
    """Refresh the `AUTO-TREE` block and `repo_head_sha` inside `Projects/<Project>/<Project>.md` (write-if-changed)."""
    hub_path, mounted_repo, _fm, res_stage = resolve_project_repo_state(memory_root, project_name, repo_override)
    if mounted_repo is None:
        return {
            "status": "DETACHED_CACHE",
            "resolution_stage": res_stage,
            "project": hub_path.stem,
            "updated": False,
            "repo_head_sha": str(_fm.get("repo_head_sha", "UNTRACKED")),
            "tree_hash": str(_fm.get("tree_hash", "UNTRACKED")),
            "directory_files_written": [],
        }
    repo_dir = mounted_repo
    tree_block, tree_hash = build_repo_auto_tree(repo_dir)
    head_sha = get_git_head_sha(repo_dir)
    orig_text = hub_path.read_text(encoding="utf-8")
    cur_tree_block = extract_marker_block(orig_text, "AUTO-TREE")
    cur_head = str(_fm.get("repo_head_sha", ""))
    cur_hash = str(_fm.get("tree_hash", ""))
    updated = False
    if cur_tree_block != tree_block.strip() or cur_head != head_sha or cur_hash != tree_hash:
        text = replace_marker_block(orig_text, "AUTO-TREE", tree_block)
        text = update_frontmatter_fields(
            text,
            {"repo_head_sha": head_sha, "tree_hash": tree_hash, "last_synced": today_iso()},
        )
        atomic_write_text(hub_path, text)
        updated = True
    ent_pt = str(_fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
    dir_res = sync_directory_trees(memory_root, entity_filter=ent_pt)
    return {
        "status": "PASS",
        "resolution_stage": res_stage,
        "project": hub_path.stem,
        "updated": updated,
        "repo_head_sha": head_sha,
        "tree_hash": tree_hash,
        "directory_files_written": dir_res.get("written_files", []),
    }


def sync_all_project_trees(memory_root: Path) -> dict[str, Any]:
    """
    Batch All-Project `AUTO-TREE` Synchronizer (`--sync-trees` / `--sync-tree` without `--project`):
    Iterates over all indexed `Projects/<P>/<P>.md` dossiers, skips any project whose `local_path` repository
    is currently unmounted/missing (preserving its existing `AUTO-TREE`), and updates only dossiers whose
    `AUTO-TREE`, `repo_head_sha`, or `tree_hash` actually changed.
    """
    memory_root = memory_root.resolve()
    projects_dir = memory_root / "Projects"
    if not projects_dir.is_dir():
        return {
            "status": "PASS",
            "projects_checked": 0,
            "updated_projects": [],
            "unchanged_projects": [],
            "skipped_missing_repos": [],
        }

    updated_projects: list[str] = []
    unchanged_projects: list[str] = []
    skipped_missing: list[str] = []
    hub_files = sorted(hub for hub in projects_dir.glob("*/*.md") if hub.stem == hub.parent.name)

    for hub in hub_files:
        proj = hub.stem
        orig_text = hub.read_text(encoding="utf-8")
        fm, _ = parse_stdlib_frontmatter(orig_text)
        local_path_str = str(fm.get("local_path", "")).strip().replace("\\", "/")
        if not local_path_str:
            skipped_missing.append(proj)
            continue
        repo_cand = Path(local_path_str)
        if not repo_cand.is_absolute():
            repo_cand = (memory_root / repo_cand).resolve()
        if not repo_cand.is_dir():
            skipped_missing.append(proj)
            continue

        tree_block, tree_hash = build_repo_auto_tree(repo_cand)
        head_sha = get_git_head_sha(repo_cand)
        cur_tree_block = extract_marker_block(orig_text, "AUTO-TREE")
        cur_head = str(fm.get("repo_head_sha", ""))
        cur_hash = str(fm.get("tree_hash", ""))

        if cur_tree_block == tree_block.strip() and cur_head == head_sha and cur_hash == tree_hash:
            unchanged_projects.append(proj)
            continue

        new_text = replace_marker_block(orig_text, "AUTO-TREE", tree_block)
        new_text = update_frontmatter_fields(
            new_text,
            {"repo_head_sha": head_sha, "tree_hash": tree_hash, "last_synced": today_iso()},
        )
        atomic_write_text(hub, new_text)
        updated_projects.append(proj)

    sync_directory_trees(memory_root)
    return {
        "status": "PASS",
        "projects_checked": len(hub_files),
        "updated_projects": updated_projects,
        "unchanged_projects": unchanged_projects,
        "skipped_missing_repos": skipped_missing,
    }


def check_project_staleness(memory_root: Path, project_name: str, repo_override: Path | None = None) -> dict[str, Any]:
    """Sub-10ms single-project staleness check comparing recorded `repo_head_sha` against live `git HEAD`."""
    hub_path, mounted_repo, fm, res_stage = resolve_project_repo_state(memory_root, project_name, repo_override)
    recorded_sha = str(fm.get("repo_head_sha", "UNTRACKED"))
    if mounted_repo is None:
        return {
            "status": "DETACHED_CACHE",
            "resolution_stage": res_stage,
            "project": project_name,
            "hub_path": str(hub_path),
            "recorded_head_sha": recorded_sha,
            "live_head_sha": recorded_sha,
            "is_stale": False,
        }
    live_sha = get_git_head_sha(mounted_repo)
    is_stale = recorded_sha != live_sha and live_sha != "UNTRACKED"
    return {
        "status": "STALE" if is_stale else "FRESH",
        "resolution_stage": res_stage,
        "project": project_name,
        "hub_path": str(hub_path),
        "recorded_head_sha": recorded_sha,
        "live_head_sha": live_sha,
        "is_stale": is_stale,
    }


def save_session_handoff(
    memory_root: Path,
    project_name: str,
    repo_override: Path | None = None,
    stopped_at: str = "",
    receipt: str = "",
    blockers: str = "None",
    next_steps: str = "",
    discussion: str = "",
    handoff_file: Path | None = None,
    lesson_disposition: str = "",
    user_confirmed: bool = False,
) -> dict[str, Any]:
    """
    End-of-Session Handoff Writer (`--save-handoff`):
    Captures live `checkpoint_head_sha`, `checkpoint_tree_hash`, and `checkpoint_worktree`
    and overwrites `<!-- SESSION-HANDOFF:START/END -->` in `<Project>.md` in place (`O(1)` size;
    supports rich 500–800+ word stopping context and Project State Ledger snapshots without
    growing the file chronologically across multi-week projects).
    """
    hub_path, mounted_repo, fm, res_stage = resolve_project_repo_state(memory_root, project_name, repo_override)
    if mounted_repo is not None:
        live_sha = get_git_head_sha(mounted_repo)
        _tree_block, live_tree_hash = build_repo_auto_tree(mounted_repo)
        worktree_state, _dirty_files = get_git_worktree_state(mounted_repo)
    else:
        live_sha = str(fm.get("checkpoint_head_sha") or fm.get("repo_head_sha") or "UNTRACKED")
        live_tree_hash = str(fm.get("checkpoint_tree_hash") or fm.get("tree_hash") or "UNSET")
        worktree_state = "detached_cache"
    timestamp = today_iso()
    canonical_proj = hub_path.stem
    saved_head = str(fm.get("checkpoint_head_sha") or fm.get("repo_head_sha") or "UNTRACKED")
    saved_tree = str(fm.get("checkpoint_tree_hash") or fm.get("tree_hash") or "UNSET")
    saved_wt = str(fm.get("checkpoint_worktree") or "unknown")
    saved_digest = str(fm.get("checkpoint_lessons_digest") or "")
    live_digest = _compute_lessons_digest(memory_root, canonical_proj)
    if mounted_repo is not None:
        head_changed = (saved_head not in ("", "UNTRACKED")) and (live_sha not in ("", "UNTRACKED")) and (live_sha != saved_head)
        tree_or_wt_changed = bool(saved_digest) and (
            (saved_tree not in ("", "UNSET", "UNTRACKED") and live_tree_hash != saved_tree)
            or (_norm_worktree_cat(worktree_state) == "dirty" and _norm_worktree_cat(saved_wt) == "clean")
        )
        if head_changed or tree_or_wt_changed:
            digest_advanced = (live_digest != saved_digest) if saved_digest else False
            disp_clean = lesson_disposition.strip()
            if not digest_advanced and not disp_clean:
                return {
                    "status": "FAIL",
                    "code": "LESSON_DISPOSITION_REQUIRED",
                    "project": canonical_proj,
                    "detail": (
                        f"Repository state changed since last checkpoint (`{saved_head}` -> `{live_sha}`), "
                        "but no new lesson or invariant reinforcement was recorded. Run `--add-lesson`, "
                        "`--reinforce-lesson <LL-ID> --retired-bloat \"...\"`, or pass explicit "
                        "`--lesson-disposition \"NONE:<verified non-defect reason>\"`."
                    ),
                }
            if not digest_advanced and disp_clean.upper().startswith("NONE:"):
                git_msgs = ""
                if head_changed and (mounted_repo / ".git").exists():
                    gp = subprocess.run(
                        ["git", "-C", str(mounted_repo), "log", f"{saved_head}..{live_sha}", "--pretty=%B"],
                        capture_output=True, text=True, timeout=3, check=False,
                    )
                    if gp.returncode == 0:
                        git_msgs = gp.stdout
                combined_evidence = f"{git_msgs}\n{stopped_at}"
                m_def = _DEFECT_FIX_COMMIT_RE.search(combined_evidence)
                if m_def and not user_confirmed:
                    return {
                        "status": "FAIL",
                        "code": "DEFECT_FIX_REQUIRES_LESSON_OR_REINFORCE",
                        "project": canonical_proj,
                        "matched_keyword": m_def.group(0),
                        "detail": (
                            f"`--lesson-disposition NONE` rejected because commit/handoff evidence contains defect/safety "
                            f"indicator `{m_def.group(0)}`. Log a root-cause post-mortem via `--add-lesson`, reinforce an "
                            "existing lesson via `--reinforce-lesson <LL-ID>`, or pass `--user-confirmed` if purely cosmetic."
                        ),
                    }
    receipt_val = receipt.strip() or "[TBD: receipt_or_test_id]"

    header_lines = [
        f"- **Last Session Timestamp**: `{timestamp}`",
        f"- **Checkpoint Provenance**: `HEAD SHA: {live_sha}` | `Tree Hash: {live_tree_hash}` | `Worktree: {worktree_state}` | `Last Verification: {receipt_val}`",
    ]

    if handoff_file is not None and handoff_file.is_file():
        custom_body = _sanitize_handoff_checkboxes(handoff_file.read_text(encoding="utf-8").strip())
        payload = "\n".join(header_lines) + "\n" + custom_body
    else:
        stopped_text = _sanitize_handoff_checkboxes(
            stopped_at.strip() or "[TBD: concise_or_multi_paragraph_summary_of_completed_milestone]"
        )
        blocker_text = _sanitize_handoff_checkboxes(blockers.strip() or "None")
        next_raw = next_steps.strip() or "1. [TBD: first_concrete_action_to_resume]"
        next_items = [item.strip() for item in next_raw.split("|") if item.strip()] if "|" in next_raw else [
            ln.strip() for ln in next_raw.splitlines() if ln.strip()
        ]
        formatted_next: list[str] = []
        for idx, item in enumerate(next_items, start=1):
            clean_item = re.sub(r"^\d+\.\s*", "", _sanitize_handoff_checkboxes(item))
            formatted_next.append(f"  {idx}. {clean_item}")

        body_lines = [
            "- **Where We Stopped (Verified State & Context)**:",
        ]
        for ln in stopped_text.splitlines():
            body_lines.append(f"  {ln}" if not ln.startswith("  ") else ln)
        body_lines.append(f"- **Active Project State Ledger & Blockers**: {blocker_text}")
        body_lines.append("- **Next Session Kickstart & Discussion Points**:")
        body_lines.extend(formatted_next)
        if discussion.strip():
            disc_clean = _sanitize_handoff_checkboxes(discussion.strip())
            body_lines.append(f"- **Open Discussion / Alignment Questions**: {disc_clean}")
        payload = "\n".join(header_lines + body_lines)

    word_count = len(payload.split())
    text = hub_path.read_text(encoding="utf-8")
    if "<!-- SESSION-HANDOFF:START -->" not in text:
        section_header = (
            "## 3. Session Handoff & Multi-Session Kickstart (`SESSION-HANDOFF`)\n\n"
            "<!-- SESSION-HANDOFF:START -->\n<!-- SESSION-HANDOFF:END -->\n\n---\n\n"
        )
        if "## 3. " in text:
            text = text.replace("## 3. ", section_header + "## 4. ", 1)
        else:
            text = text.rstrip() + "\n\n" + section_header

    text = replace_marker_block(text, "SESSION-HANDOFF", payload)
    if mounted_repo is not None and "<!-- AUTO-TREE:START -->" in text:
        text = replace_marker_block(text, "AUTO-TREE", _tree_block)
    text = update_frontmatter_fields(
        text,
        {
            "repo_head_sha": live_sha,
            "tree_hash": live_tree_hash,
            "checkpoint_head_sha": live_sha,
            "checkpoint_tree_hash": live_tree_hash,
            "checkpoint_worktree": worktree_state,
            "checkpoint_lessons_digest": live_digest,
            "last_synced": timestamp,
        },
    )
    atomic_write_text(hub_path, text)
    _resolve_preflight_receipts(memory_root, canonical_proj)
    ent_ho = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
    sync_directory_trees(memory_root, entity_filter=ent_ho)
    sync_task_rollups(memory_root, entity_filter=ent_ho)
    sync_root_project_index(memory_root)

    lessons_path = hub_path.parent / f"{hub_path.stem}_Lessons_Learned.md"
    lessons_last_synced = "MISSING"
    if lessons_path.is_file():
        l_fm, _ = parse_stdlib_frontmatter(lessons_path.read_text(encoding="utf-8", errors="ignore"))
        lessons_last_synced = str(l_fm.get("last_synced", "UNSET"))
    lessons_updated_today = lessons_last_synced == timestamp

    return {
        "status": "PASS",
        "project": project_name,
        "entity": str(fm.get("entity", "Default_Entity")),
        "hub_path": str(hub_path),
        "hub_file": str(hub_path),
        "checkpoint_lessons_digest": live_digest,
        "checkpoint_head_sha": live_sha,
        "checkpoint_tree_hash": live_tree_hash,
        "checkpoint_worktree": worktree_state,
        "handoff_word_count": word_count,
        "lessons_last_synced": lessons_last_synced,
        "lessons_updated_today": lessons_updated_today,
    }


def _extract_compact_invariant_table(inv_block: str) -> str:
    """Return the top Markdown summary table from `SUBSYSTEM-INVARIANTS` for compact `--kickstart` display."""
    if not inv_block.strip():
        return ""
    lines = inv_block.strip().splitlines()
    table_lines: list[str] = []
    sub_headings: list[str] = []
    in_table = False
    for ln in lines:
        s = ln.strip()
        if s.startswith("|"):
            in_table = True
            table_lines.append(ln)
        elif in_table and not s.startswith("|"):
            if s.startswith("### "):
                sub_headings.append(s[4:].strip())
        elif s.startswith("### "):
            sub_headings.append(s[4:].strip())
    if table_lines:
        out = "\n".join(table_lines)
        if sub_headings:
            out += "\n\nDetailed Rebuild Blueprints Available (`--invariants <name>`): " + " | ".join(sub_headings)
        return out
    return inv_block.strip()


def query_subsystem_invariants(
    memory_root: Path,
    project_name: str,
    subsystem_query: str = "",
    repo_override: Path | None = None,
) -> dict[str, Any]:
    """
    Subsystem Rebuild & Invariant Matrix Reader (`--invariants [SUBSYSTEM_QUERY]`):
    Reads `<!-- SUBSYSTEM-INVARIANTS:START/END -->` (and matching `LL-xxx` entries when filtered)
    from `<Project>_Lessons_Learned.md` so any refactor or sectional rebuild starts with verified
    `Must-Keep Invariants (Chesterton's Fence)` and `Retired Bloat / Anti-Patterns (Never Re-Add)`.
    """
    memory_root = memory_root.resolve()
    hub_path, _repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    lessons_path = hub_path.parent / f"{canonical_proj}_Lessons_Learned.md"
    rel_lessons = lessons_path.relative_to(memory_root).as_posix()
    if not lessons_path.is_file():
        return {
            "status": "FAIL",
            "project": canonical_proj,
            "section": "invariants",
            "query": subsystem_query,
            "source_file": rel_lessons,
            "header": f"[WARN] Missing `{lessons_path.name}` in `Projects/{canonical_proj}/`.",
            "content": "",
        }
    l_text = lessons_path.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n")
    inv_block = extract_marker_block(l_text, "SUBSYSTEM-INVARIANTS")
    if not inv_block:
        return {
            "status": "FAIL",
            "project": canonical_proj,
            "section": "invariants",
            "query": subsystem_query,
            "source_file": rel_lessons,
            "header": f"[WARN] Missing `<!-- SUBSYSTEM-INVARIANTS:START/END -->` block in `{rel_lessons}`.",
            "content": "",
        }

    q_clean = subsystem_query.strip()
    if not q_clean or q_clean.lower() == "all":
        return {
            "status": "PASS",
            "project": canonical_proj,
            "entity": str(fm.get("entity", "Default_Entity")),
            "compartment": str(fm.get("compartment", "private")),
            "section": "invariants",
            "query": "all",
            "source_file": rel_lessons,
            "header": f"=== Subsystem Rebuild & Invariant Matrix: {rel_lessons} ===",
            "content": inv_block.strip(),
        }

    q_low = q_clean.lower()
    matched_parts: list[str] = []

    # 1. Filter Markdown table rows inside SUBSYSTEM-INVARIANTS
    inv_lines = inv_block.splitlines()
    tbl_header: list[str] = []
    tbl_matches: list[str] = []
    for ln in inv_lines:
        s = ln.strip()
        if s.startswith("|"):
            if len(tbl_header) < 2:
                tbl_header.append(ln)
            elif q_low in s.lower():
                tbl_matches.append(ln)
    if tbl_matches:
        matched_parts.append("\n".join(tbl_header + tbl_matches))

    # 2. Filter `### ...` subsections inside SUBSYSTEM-INVARIANTS
    for lvl, raw_h, body in _extract_markdown_sections(inv_block):
        if lvl == 3 and (q_low in raw_h.lower() or q_low in body.lower()):
            matched_parts.append(body)

    # 3. Also surface matching post-mortem rows or `### LL-...` / `### 1.x` sections in the rest of the file
    outside_inv = l_text.split("<!-- SUBSYSTEM-INVARIANTS:END -->", 1)[-1] if "<!-- SUBSYSTEM-INVARIANTS:END -->" in l_text else l_text
    pm_matches: list[str] = []
    for lvl, raw_h, body in _extract_markdown_sections(outside_inv):
        if lvl == 3 and (q_low in raw_h.lower() or q_low in body.lower()):
            pm_matches.append(body)
    if not pm_matches:
        pm_tbl_hdr: list[str] = []
        pm_tbl_rows: list[str] = []
        for ln in outside_inv.splitlines():
            s = ln.strip()
            if s.startswith("|"):
                if len(pm_tbl_hdr) < 2 and ("Symptom" in s or ":---" in s or "Architectural Principle" in s):
                    pm_tbl_hdr.append(ln)
                elif q_low in s.lower():
                    pm_tbl_rows.append(ln)
        if pm_tbl_rows:
            pm_matches.append("\n".join(pm_tbl_hdr + pm_tbl_rows))
    if pm_matches:
        matched_parts.append("### Matching Lessons Learned Post-Mortems\n\n" + "\n\n".join(pm_matches[:6]))

    if not matched_parts:
        return {
            "status": "PASS",
            "project": canonical_proj,
            "entity": str(fm.get("entity", "Default_Entity")),
            "compartment": str(fm.get("compartment", "private")),
            "section": "invariants",
            "query": q_clean,
            "source_file": rel_lessons,
            "header": f"=== Subsystem Invariants [{q_clean}]: {rel_lessons} (No specific filter match — showing summary matrix) ===",
            "content": _extract_compact_invariant_table(inv_block),
        }

    return {
        "status": "PASS",
        "project": canonical_proj,
        "entity": str(fm.get("entity", "Default_Entity")),
        "compartment": str(fm.get("compartment", "private")),
        "section": "invariants",
        "query": q_clean,
        "matched_invariants": len(tbl_matches),
        "source_file": rel_lessons,
        "header": f"=== Subsystem Rebuild & Invariant Blueprint [{q_clean}]: {rel_lessons} ===",
        "content": "\n\n".join(matched_parts),
    }


MEMORY_SCORING_CONFIG: dict[str, Any] = {
    "tier_weights": {
        "TIER0": 4.0,
        "TIER1": 5.0,
        "TIER2": 1.65,
        "TIER3": 1.0,
        "TIER4": 0.5,
        "TIER5": 0.0,
    },
    "tier4_high_evidence_weight": 0.85,
    "tier2_specificity_parity_gate": 0.80,
    "tier5_opt_in_weight": 0.25,
    "project_idf_blend": 0.70,
    "entity_idf_blend": 0.30,
    "bm25_k1": 1.5,
    "bm25_b": 0.75,
    "bm25_sat_k": 1.6,
    "r_base_bm25_weight": 0.50,
    "r_base_ngram_weight": 0.30,
    "r_base_file_weight": 0.20,
    "r_base_no_file_bm25_weight": 0.625,
    "r_base_no_file_ngram_weight": 0.375,
    "r_base_floor": 0.13,
    "sibling_project_weight": 0.52,
    "sibling_explicit_project_weight": 0.90,
    "sibling_r_base_floor": 0.20,
    "principle_cross_cutting_weight": 0.78,
    "principle_domain_match_weight": 1.00,
    "principle_r_base_floor": 0.18,
    "host_runtime_cross_cutting_weight": 0.82,
    "host_runtime_domain_weight": 0.95,
    "host_runtime_r_base_floor": 0.18,
    "activity_mod_floor": 0.85,
    "activity_mod_ceiling": 1.25,
    "activity_halflife_days": 30.0,
    "tier2_taper_grace_days": 14.0,
    "tier2_taper_halflife_days": 32.0,
    "tier2_taper_floor_weight": 0.98,
    "tier2_trap_taper_floor_weight": 1.48,
    "mmr_archetype_novelty_bonus": 0.09,
    "mmr_archetype_min_score_ratio": 0.60,
    "near_duplicate_cosine_gate": 0.72,
    "tier0_active_r_base_gate": 0.24,
    "tier5_suppressed_gate_sat": 0.35,
    "adaptive_topk_base": 3,
    "adaptive_topk_max": 6,
    "adaptive_topk_r_base_gate": 0.33,
    "adaptive_topk_rel_gate": 0.45,
    "s6_hydrate_r_base_gate": 0.48,
    "s6_hydrate_max_chars": 1350,
    "s2_evidence_snippet_chars": 155,
    "duty_char_budgets": {
        "radar": 2200,
        "packet": 7200,
        "cold_load": 12000,
    },
    "rank1_tier1_must_keep_chars": 850,
    "rank1_tier1_never_add_chars": 450,
    "rank2_tier1_must_keep_chars": 520,
    "rank2_tier1_never_add_chars": 300,
    "capsule_symptom_chars": 110,
    "capsule_guardrail_chars": 340,
    "capsule_max_chars": 460,
    "tier0_pinned_chars": 360,
    "lesson_field_max_words": (120, 120, 140),
    "playbook_field_max_words": (100, 180, 120),
    "agents_md_max_words": 180,
    "agents_md_max_bytes": 2200,
    "decision_profile_max_lines": 60,
    "lessons_active_max_lines": 320,
    "lessons_active_max_sections": 12,
    "page_max_bytes": 22528,
    "page_hard_max_bytes": 24576,
    "archive_page_max_sections": 18,
    "lessons_unscoped_tier2_soft_warn": 10,
    "lessons_unscoped_tier2_max": 12,
    "lessons_per_scope_max": 6,
    "lessons_total_tier2_max": 30,
    "principles_unscoped_tier2_max": 15,
    "principles_total_tier2_max": 24,
    "host_runtime_total_tier2_max": 30,
}

VALID_MEMORY_TIERS = ("TIER0", "TIER1", "TIER2", "TIER3", "TIER4", "TIER5")
VALID_LESSON_ARCHETYPES = ("trap", "dead-end", "trade-off", "win")
LESSON_ARCHETYPE_META: dict[str, dict[str, str]] = {
    "trap": {
        "badge": "[TRAP]",
        "field1": "Symptom / Trap",
        "field2": "Root Cause",
        "field3": "Verified Resolution & Permanent Guardrail",
        "field3_matured": "Verified Resolution, Guardrail & Applicability Boundary",
    },
    "dead-end": {
        "badge": "[DEAD-END]",
        "field1": "Hypothesis / Path Tried",
        "field2": "Why It Failed (Empirical Receipt)",
        "field3": "Transferable Lesson & Revisit Condition",
        "field3_matured": "Transferable Lesson & Revisit Condition",
    },
    "trade-off": {
        "badge": "[TRADE-OFF]",
        "field1": "Decision Context & Options",
        "field2": "Why Chosen Path Won (& Cost Paid)",
        "field3": "Transferable Rule & Invalidation Boundary",
        "field3_matured": "Transferable Rule & Invalidation Boundary",
    },
    "win": {
        "badge": "[WIN]",
        "field1": "Bottleneck / Challenge",
        "field2": "Mechanism & Measured Gain",
        "field3": "Reusable Pattern & Integration Blueprint",
        "field3_matured": "Reusable Pattern & Integration Blueprint",
    },
}
TIER_GRAVITY_WEIGHTS: dict[str, float] = dict(MEMORY_SCORING_CONFIG["tier_weights"])
_SCOPE_VALID_RE = re.compile(r"^[a-z0-9_.-]+:[a-z0-9_.-]+$")


def _normalize_memory_scope(scope: str) -> tuple[str, str | None]:
    """Validate and normalize optional `<kind>:<name>` scope tag (`''` when unscoped)."""
    raw = (scope or "").strip().lower()
    if not raw:
        return "", None
    if not _SCOPE_VALID_RE.match(raw):
        return "", f"INVALID_MEMORY_SCOPE: `{scope}` must match `^[a-z0-9_.-]+:[a-z0-9_.-]+$` (e.g., `skill:teach-me`, `subsys:audit_memory`)."
    return raw, None


def render_scoring_reference_markdown(ref_date: str | None = None) -> str:
    """Render the canonical Markdown weight/scoring reference table directly from `MEMORY_SCORING_CONFIG`."""
    c = MEMORY_SCORING_CONFIG
    tw = c["tier_weights"]
    db = c["duty_char_budgets"]
    lw = c["lesson_field_max_words"]
    pw = c["playbook_field_max_words"]
    ds = ref_date or today_iso()
    return "\n".join([
        "---",
        'title: "Homunculus Memory Weight, Scoring & Headroom Reference"',
        'project: "Homunculus"',
        'parent_note: "Homunculus"',
        'entity: "Alchemical-3D"',
        'compartment: "private"',
        "authoritative: false",
        f'last_synced: "{ds}"',
        "---",
        "",
        "# ⚖️ Homunculus — Memory Weight, Scoring & Headroom Reference",
        "",
        "> **Maintainer Reference Only (`authoritative: false`)**: Auto-rendered reference chart reflecting active constants in `MEMORY_SCORING_CONFIG` (`skills/project-memory/scripts/sync_memory.py`). Excluded from `verify_claims.py` quantitative whitelists (`authoritative: false`) and parity-checked by `--audit` (`SCORING_DOC_CONFIG_DRIFT`).",
        "",
        "---",
        "",
        "## 1. Gravity Tier Multipliers & Gates (`TIER0`–`TIER5`)",
        "",
        "| Tier | Active Multiplier | Storage Location | Entry / Suppression Gate |",
        "| :--- | :---: | :--- | :--- |",
        f"| `TIER0` | `{tw['TIER0']:.1f}` | `<Project>_Lessons_Learned.md` (`<= 3` sections) | Shown in `[TIER0 Pinned Project Laws]` (`<= {c['tier0_pinned_chars']}` chars); enters active match when `r_base >= {c['tier0_active_r_base_gate']:.2f}` or exact ID queried. |",
        f"| `TIER1` | `{tw['TIER1']:.1f}` | `SUBSYSTEM-INVARIANTS` table | Rendered in `[TIER1 Subsystem Invariants]` (`Rank #1`: `{c['rank1_tier1_must_keep_chars']}` / `{c['rank1_tier1_never_add_chars']}` chars; `Rank #2`: `{c['rank2_tier1_must_keep_chars']}` / `{c['rank2_tier1_never_add_chars']}` chars). |",
        f"| `TIER2` | `{tw['TIER2']:.2f}` | `<Project>_Lessons_Learned.md` (`<= 9` sections) | Active dev-cycle full-context lessons (`r_base >= {c['r_base_floor']:.2f}`; `>= 4`-term pure-text boost tapers below `max(bm25_norm, qcov) = {c['tier2_specificity_parity_gate']:.2f}`). |",
        f"| `TIER3` | `{tw['TIER3']:.1f}` | `Archive/<Project>_Lessons_Archive.md` (`0444`) | Graduated invariant-backed lessons (`r_base >= {c['r_base_floor']:.2f}`). |",
        f"| `TIER4` | `{tw['TIER4']:.1f}` (`{c['tier4_high_evidence_weight']:.2f}` high-evidence) | `Archive/<Project>_Lessons_Archive.md` (`0444`) | Isolated polish / edge-case history (`r_base >= {c['r_base_floor']:.2f}`). |",
        f"| `TIER5` | `{tw['TIER5']:.1f}` (`{c['tier5_opt_in_weight']:.2f}` opt-in) | `Archive/<Project>_Lessons_Archive.md` (`0444`, sealed) | Excluded by default; emits zero-value-leak `[TIER5_SUPPRESSED]` ID-only footer when `bm25_sat >= {c['tier5_suppressed_gate_sat']:.2f}`. |",
        "",
        "---",
        "",
        "## 2. Hybrid Retrieval Formula & Duty Char Budgets",
        "",
        "| Parameter | Config Key | Locked Value | Purpose |",
        "| :--- | :--- | :---: | :--- |",
        f"| Project / Entity IDF Blend | `project_idf_blend` / `entity_idf_blend` | `{c['project_idf_blend']:.2f}` / `{c['entity_idf_blend']:.2f}` | `{c['project_idf_blend']:.2f}` project IDF + `{c['entity_idf_blend']:.2f}` same-entity smoothed IDF. |",
        f"| BM25 `k1` / `b` / `sat_k` | `bm25_k1` / `bm25_b` / `bm25_sat_k` | `{c['bm25_k1']}` / `{c['bm25_b']}` / `{c['bm25_sat_k']}` | Saturation curve `bm25_sat = raw / (raw + {c['bm25_sat_k']})`. |",
        f"| `R_base` Component Weights | `r_base_*_weight` | `{c['r_base_bm25_weight']:.2f}` / `{c['r_base_ngram_weight']:.2f}` / `{c['r_base_file_weight']:.2f}` | BM25 / N-gram / FileGraph (`{c['r_base_no_file_bm25_weight']}` / `{c['r_base_no_file_ngram_weight']}` when `q_files` empty; floor `{c['r_base_floor']:.2f}`). |",
        f"| Same-Entity Sibling Inheritance | `sibling_*_weight` | `{c['sibling_project_weight']:.2f}` / `{c['sibling_explicit_project_weight']:.2f}` | Intra-ecosystem sibling transfer (`{c['sibling_project_weight']:.2f}` implicit, `{c['sibling_explicit_project_weight']:.2f}` explicit companion, floor `{c['sibling_r_base_floor']:.2f}`). |",
        f"| Telemetry Activity Modifier | `activity_mod_*` | `{c['activity_mod_floor']:.2f}` – `{c['activity_mod_ceiling']:.2f}` | `TIER2`–`TIER4` recency (`{c['activity_halflife_days']}d` halflife) + reinforcement (`TIER0`/`TIER1` locked at `1.00`). |",
        f"| Adaptive Top-K / Hydration | `adaptive_topk_*` / `s6_hydrate_*` | `{c['adaptive_topk_base']}`–`{c['adaptive_topk_max']}` (`r_base >= {c['adaptive_topk_r_base_gate']:.2f}`) | Adaptive Top-K (`rel >= {c['adaptive_topk_rel_gate']:.2f}`); full hydration `r_base >= {c['s6_hydrate_r_base_gate']:.2f}` (max `{c['s6_hydrate_max_chars']}` chars; S2 `{c['s2_evidence_snippet_chars']}` chars). |",
        f"| Duty Char Budgets | `duty_char_budgets` | `{db['radar']}` / `{db['packet']}` / `{db['cold_load']}` chars | Hard char ceilings: `radar <= {db['radar']}`, `packet <= {db['packet']}`, `cold_load <= {db['cold_load']}` (`--recall`/`--preflight`/`--kickstart`/`--audit`). |",
        f"| Capsule Character Budget | `capsule_*_chars` | `{c['capsule_symptom_chars']}` / `{c['capsule_guardrail_chars']}` / `{c['capsule_max_chars']}` | Guardrail-First 1-line capsule (`Symptom <= {c['capsule_symptom_chars']}` -> `Guardrail <= {c['capsule_guardrail_chars']}`, max `{c['capsule_max_chars']}` chars). |",
        f"| Pre-Write Deduplication Gate | `near_duplicate_cosine_gate` | `{c['near_duplicate_cosine_gate']:.2f}` | Blocks duplicate `LL-*`/`PB-*` (`Cosine >= {c['near_duplicate_cosine_gate']:.2f}`) and redirects to `--reinforce-lesson` / `--update-playbook`. |",
        f"| Lesson / Playbook Word Caps | `lesson_field_max_words` / `playbook_field_max_words` | `{lw[0]}/{lw[1]}/{lw[2]}w` / `{pw[0]}/{pw[1]}/{pw[2]}w` | Active prose field word caps on `--add-lesson` & `--add-playbook` (`authoritative: false` for playbooks). |",
        f"| Active Governance Ceilings | `agents_md_max_*` / `decision_profile_max_lines` / `lessons_active_*` | `{c['agents_md_max_words']}w`/`{c['agents_md_max_bytes']}B` / `{c['decision_profile_max_lines']}L` / `{c['lessons_active_max_lines']}L`/`{c['lessons_active_max_sections']}` | `memory/AGENTS.md <= {c['agents_md_max_words']}`w (`{c['agents_md_max_bytes']}` B), `Decision_Profile.md <= {c['decision_profile_max_lines']}`L, `_Lessons_Learned.md <= {c['lessons_active_max_lines']}`L (`<= {c['lessons_active_max_sections']}` sections). |",
        "",
    ])

_FLUFF_CLAUSE_RE = re.compile(
    r"(?i)\b(?:initially we thought|after discussing with the user|we tried several approaches|"
    r"as we discussed earlier|in our previous conversation|at first glance we assumed)\b[^.;\n]*[.;]?\s*"
)

LESSON_SEC_HEADING_RE = re.compile(
    r"^###\s+(?:`?((?:LL|PB|PRIN)-(?:[A-Z0-9]+-)?\d+)`?|(\d+\.\d+))(?:\s*\[(TIER[0-5])\])?\s*(?:[—–:-]\s*)?(.*)$"
)
_HEADING_ARCHETYPE_PREFIX_RE = re.compile(
    r"^\s*\[(TRAP|DEAD-END|TRADE-OFF|WIN)\]\s*(?:[—–:-]\s*)?",
    re.IGNORECASE,
)

_LESSON_ID_WHOLE_RE = re.compile(r"\b((?:LL|ADR|PB|PRIN)-(?:[A-Z0-9]+-)?\d+)\b", re.IGNORECASE)
_ISO_DATE_STRIP_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T\s]\d{2}:\d{2}(?::\d{2})?)?\b")
_DIGIT_INITIAL_MAGNITUDE_RE = re.compile(
    r"^[+-]?\d+(?:[.,]\d+)?(?:%|°[cfk]?|mm|cm|m|um|nm|in|ft|c|f|k|v|mv|kv|a|ma|ua|w|kw|mw|"
    r"ohm|ohms|kohm|mohm|hz|khz|mhz|ghz|pa|kpa|mpa|bar|psi|rpm|deg|rad|g|kg|mg|lb|oz|n|nm|"
    r"s|ms|us|ns|min|hr|h|d|b|kb|mb|gb|tb|tok|tokens|x|w|l|ml|lpm)?$",
    re.IGNORECASE,
)
_DEFECT_FIX_COMMIT_RE = re.compile(
    r"\b(?:fix|fixed|fixes|bug|safety|fault|runaway|crash|corrupt|bypass|hazard|defect|regression|vuln|leak)\b",
    re.IGNORECASE,
)


def _norm_worktree_cat(wt: str) -> str:
    w = (wt or "").strip().lower()
    if w.startswith("dirty"):
        return "dirty"
    if w in ("clean", "untracked", "detached_cache"):
        return w
    return w or "unknown"


def _truncate_markdown_safe(text: str, max_chars: int) -> str:
    """Truncate text on whole-word boundaries without leaving unclosed inline backticks or dangling links."""
    s = re.sub(r"\s+", " ", (text or "").strip())
    if len(s) <= max_chars:
        return s
    cut = s[: max(1, max_chars - 3)]
    # Avoid slicing inside an open backtick span
    if cut.count("`") % 2 == 1:
        last_bt = cut.rfind("`")
        if last_bt > max_chars // 3:
            cut = cut[:last_bt]
        else:
            cut = cut + "`"
    # Snap back to last whitespace if reasonable
    if len(s) > len(cut) and cut and not cut[-1].isspace():
        sp_idx = cut.rfind(" ")
        if sp_idx > int(max_chars * 0.55) and cut[sp_idx:].count("`") == 0:
            cut = cut[:sp_idx]
    return cut.rstrip(" ,;:-—") + "..."


def _write_protected_archive(archive_path: Path, content: str) -> None:
    """Atomically write `Archive/<Project>_Lessons_Archive.md` and enforce `0444` read-only protection at rest."""
    archive_dir = archive_path.parent
    archive_dir.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        try:
            archive_dir.chmod(0o755)
        except OSError:
            pass
    if archive_path.exists() and os.name != "nt":
        try:
            archive_path.chmod(0o644)
        except OSError:
            pass
    atomic_write_text(archive_path, content, mode=0o444 if os.name != "nt" else None)


def _resolve_preflight_receipts(memory_root: Path, project_name: str, target_files: list[str] | None = None) -> None:
    """Mark matching `.cache/preflight_state.json` receipts disposed and refresh blob SHA after lesson/handoff."""
    pfile = memory_root.resolve() / ".cache" / "preflight_state.json"
    if not pfile.is_file():
        return
    try:
        data = json.loads(pfile.read_text(encoding="utf-8"))
    except Exception:
        return
    receipts = data.get("receipts", {})
    if not isinstance(receipts, dict):
        return
    tset = {os.path.basename(f).lower() for f in (target_files or []) if f}
    changed = False
    for _k, rec in receipts.items():
        if not isinstance(rec, dict):
            continue
        r_proj = str(rec.get("project", "")).strip()
        r_scr = str(rec.get("script", "")).strip().lower()
        if r_proj and r_proj.lower() != project_name.lower():
            continue
        if tset and r_scr not in tset:
            continue
        abs_p = str(rec.get("abs_path", "")).strip()
        if abs_p and Path(abs_p).is_file():
            rec["pre_edit_blob_sha256"] = hashlib.sha256(Path(abs_p).read_bytes()).hexdigest()[:16]
        rec["disposed"] = True
        changed = True
    if changed:
        try:
            atomic_write_text(pfile, json.dumps(data, indent=2, sort_keys=True) + "\n", mode=0o600)
        except OSError:
            pass


def _compute_lessons_digest(memory_root: Path, project_name: str) -> str:
    """Compute digest of active TIER0-TIER4 lesson/playbook IDs + SUBSYSTEM-INVARIANTS + regression_near_misses (excludes TIER5)."""
    proj_dir = memory_root.resolve() / "Projects" / project_name
    ll_path = proj_dir / f"{project_name}_Lessons_Learned.md"
    arch_path = proj_dir / "Archive" / f"{project_name}_Lessons_Archive.md"
    pb_path = proj_dir / f"{project_name}_Playbooks.md"
    active_ids: list[str] = []
    inv_hashes: list[str] = []
    if ll_path.is_file():
        ltxt = ll_path.read_text(encoding="utf-8", errors="ignore")
        inv_hashes = _compute_invariant_row_hashes(extract_marker_block(ltxt, "SUBSYSTEM-INVARIANTS"))
        _, msecs, _ = _parse_lesson_sections(ltxt, default_tier="TIER2")
        for s in msecs:
            if s["tier"] != "TIER5":
                active_ids.append(f"{s['id']}:{s['tier']}")
    if arch_path.is_file():
        atxt = arch_path.read_text(encoding="utf-8", errors="ignore")
        _, asecs, _ = _parse_lesson_sections(atxt, default_tier="TIER3")
        for s in asecs:
            if s["tier"] != "TIER5":
                active_ids.append(f"{s['id']}:{s['tier']}")
    if pb_path.is_file():
        ptxt = pb_path.read_text(encoding="utf-8", errors="ignore")
        _, psecs, _ = _parse_lesson_sections(ptxt, default_tier="TIER2")
        for s in psecs:
            if s["tier"] != "TIER5":
                pb_body_sha = hashlib.sha256("\n".join(s["body_lines"]).encode("utf-8")).hexdigest()[:8]
                active_ids.append(f"{s['id']}:{s['tier']}:{pb_body_sha}")
    hit_proj = _load_hit_telemetry(memory_root).get(project_name, {})
    near_miss_total = sum(int(v.get("regression_near_misses", 0)) for v in hit_proj.values() if isinstance(v, dict))
    payload = json.dumps(
        {"active_ids": sorted(active_ids), "inv_hashes": inv_hashes, "near_misses": near_miss_total},
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _compute_retired_tier5_hashes(memory_root: Path) -> dict[str, list[str]]:
    """Compute monotonic SHA-256 digests of `(lesson_id, TIER5, norm_retirement_provenance)` per project, `Principles/`, and `Host_Runtime/`."""
    out: dict[str, list[str]] = {}
    mem_resolved = memory_root.resolve()
    projects_dir = mem_resolved / "Projects"
    if projects_dir.is_dir():
        for hub in sorted(projects_dir.glob("*/*.md")):
            if hub.stem != hub.parent.name:
                continue
            proj = hub.stem
            p_hashes: set[str] = set()
            p_books = _iter_project_lesson_files(hub.parent, proj)
            for lf, def_t in ([(p, "TIER2") for p in p_books["main"]] + [(p, "TIER3") for p in p_books["archive"]]):
                if not lf.is_file():
                    continue
                _, secs, _ = _parse_lesson_sections(lf.read_text(encoding="utf-8", errors="ignore"), default_tier=def_t)
                for s in secs:
                    if s["tier"] != "TIER5":
                        continue
                    prov_lines = [
                        re.sub(r"\s+", " ", ln.strip())
                        for ln in s["body_lines"]
                        if "Retirement Provenance" in ln
                    ]
                    sig = f"{s['id']}|TIER5|{' || '.join(prov_lines)}"
                    p_hashes.add(hashlib.sha256(sig.encode("utf-8")).hexdigest()[:20])
            if p_hashes:
                out[proj] = sorted(p_hashes)

    for key_lbl, book_dict in (
        ("__principles__", _iter_principles_files(mem_resolved)),
        ("__host_runtime__", _iter_host_runtime_files(mem_resolved)),
    ):
        sh_hashes: set[str] = set()
        for pf, pdef_t in ([(p, "TIER2") for p in book_dict["active"]] + [(p, "TIER3") for p in book_dict["archive"]]):
            if not pf.is_file():
                continue
            _, psecs, _ = _parse_lesson_sections(pf.read_text(encoding="utf-8", errors="ignore"), default_tier=pdef_t)
            for ps in psecs:
                if ps["tier"] != "TIER5":
                    continue
                pprov_lines = [
                    re.sub(r"\s+", " ", ln.strip())
                    for ln in ps["body_lines"]
                    if "Retirement Provenance" in ln
                ]
                psig = f"{ps['id']}|TIER5|{' || '.join(pprov_lines)}"
                sh_hashes.add(hashlib.sha256(psig.encode("utf-8")).hexdigest()[:20])
        if sh_hashes:
            out[key_lbl] = sorted(sh_hashes)
    return out


def _scrub_lesson_fluff(text: str, max_words: int = 120, field_name: str = "field") -> str:
    """Strip conversational filler and validate field word ceiling without silent destructive truncation."""
    cleaned = _FLUFF_CLAUSE_RE.sub("", text.strip())
    cleaned = re.sub(r"\s+", " ", cleaned.replace("|", "\\|")).strip()
    words = cleaned.split()
    if len(words) > max_words:
        raise ValueError(
            f"LESSON_FIELD_TOO_LONG: `--{field_name}` has {len(words)} words (max {max_words} words). "
            "Condense the engineering statement so zero guardrails are silently truncated on disk."
        )
    return cleaned


def _extract_invariant_covered_ll_ids(inv_block: str) -> set[str]:
    """Extract all `LL-xxx` IDs cited in `SUBSYSTEM-INVARIANTS`, expanding ranges like `LL-017`–`LL-021`."""
    covered: set[str] = set()
    if not inv_block:
        return covered
    for m_rng in re.finditer(r"`?(LL-(?:[A-Z]+-)?)(\d+)`?\s*[–—-]\s*`?(?:LL-(?:[A-Z]+-)?)?(\d+)`?", inv_block):
        prefix, start_s, end_s = m_rng.group(1), m_rng.group(2), m_rng.group(3)
        start_n, end_n = int(start_s), int(end_s)
        width = len(start_s)
        if start_n <= end_n and (end_n - start_n) <= 200:
            for n in range(start_n, end_n + 1):
                covered.add(f"{prefix}{n:0{width}d}")
    for m_id in re.finditer(r"\b(LL-(?:[A-Z]+-)?\d+)\b", inv_block):
        covered.add(m_id.group(1))
    return covered


def _adjust_relative_links(text: str, source_dir: Path, target_dir: Path) -> str:
    """Rewrite relative Markdown links (including `[`code`](rel.md)` labels) when moving between `<P>/` and `Archive/`."""
    if source_dir.resolve() == target_dir.resolve():
        return text

    link_or_code_re = re.compile(r"(`+[^`]+`+)|(?<!!)\[(?:`[^`]*`|[^\]])+\]\(([^)]+)\)")

    def _repl(match: re.Match[str]) -> str:
        if match.group(1) is not None:
            return match.group(0)
        full = match.group(0)
        raw_target = match.group(2).strip()
        if not raw_target or raw_target.startswith(("http://", "https://", "mailto:", "#", "file://")):
            return full
        parts = raw_target.split("#", 1)
        clean_target = parts[0].strip()
        anchor_suffix = f"#{parts[1]}" if len(parts) > 1 else ""
        if not clean_target or "{{" in clean_target:
            return full
        resolved = (source_dir / clean_target).resolve()
        if not resolved.exists():
            return full
        new_rel = os.path.relpath(resolved, target_dir).replace("\\", "/")
        prefix = full[: match.start(2) - match.start(0)]
        suffix = full[match.end(2) - match.start(0) :]
        return f"{prefix}{new_rel}{anchor_suffix}{suffix}"

    out_lines: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            out_lines.append(line)
            continue
        if in_fence:
            out_lines.append(line)
            continue
        out_lines.append(link_or_code_re.sub(_repl, line))
    return "\n".join(out_lines)


def _extract_inline_scope(body_or_lines: str | list[str]) -> str:
    """Extract normalized `<kind>:<name>` scope tag from `- **Scope:**` bullet or `[scope: ...]` marker."""
    text = "\n".join(body_or_lines) if isinstance(body_or_lines, list) else (body_or_lines or "")
    m_b = re.search(r"^\s*-\s*\*\*Scope:\*\*\s*`?([a-z0-9_.-]+:[a-z0-9_.-]+)`?", text, re.IGNORECASE | re.MULTILINE)
    if m_b:
        return m_b.group(1).strip().lower()
    m_i = re.search(r"\[scope:\s*([a-z0-9_.-]+:[a-z0-9_.-]+)\]", text, re.IGNORECASE)
    if m_i:
        return m_i.group(1).strip().lower()
    return ""


def _norm_subsystem_key(raw: str) -> str:
    """Normalize a subsystem cell key for 1-row-per-subsystem upserts while preserving `*` globs."""
    s = re.sub(r"\[scope:\s*[^\]]+\]", "", raw or "", flags=re.IGNORECASE)
    s = re.sub(r"\*{2,}", "", s).replace("`", "")
    return _WHITESPACE_RUN_RE.sub(" ", s).strip().lower()


def _merge_invariant_clauses(cur_val: str, new_val: str) -> str:
    """Merge non-empty invariant clauses cleanly into a single `; `-joined table cell."""
    nv = (new_val or "").strip()
    if not nv or nv == "—":
        return cur_val.strip() or "—"
    cv = (cur_val or "").strip()
    if not cv or cv == "—":
        return nv
    if nv.lower() in cv.lower():
        return cv
    existing = [p.strip().lower() for p in re.split(r"\s*;\s*", cv) if p.strip()]
    if nv.lower() in existing:
        return cv
    return f"{cv}; {nv}"


def _upsert_subsystem_invariant_row(
    inv_block: str,
    sub_label: str,
    must_keep: str,
    retired_bloat: str,
    anchor_val: str,
    lesson_id: str,
    scope: str = "",
) -> str:
    """Upsert 1 normalized row per subsystem into `SUBSYSTEM-INVARIANTS` instead of duplicating subsystem rows."""
    clean_base = re.sub(r"\[scope:\s*[^\]]+\]", "", (sub_label or ""), flags=re.IGNORECASE).replace("|", "\\|").strip()
    clean_base = re.sub(r"\*{2,}", "", clean_base).strip()
    mk_clean = (must_keep.strip() or "—").replace("|", "\\|")
    rb_clean = (retired_bloat.strip() or "—").replace("|", "\\|")
    eff_scope, _ = _normalize_memory_scope(scope)
    target_key = _norm_subsystem_key(clean_base)
    inv_lines = inv_block.splitlines()

    if target_key:
        for idx, ln in enumerate(inv_lines):
            s = ln.strip()
            if not s.startswith("|") or s.startswith("| ---") or s.startswith("| :---") or "Subsystem" in s.split("|")[1:2]:
                continue
            parts = [c.strip() for c in re.split(r"(?<!\\)\|", s.strip("|"))]
            if len(parts) < 4:
                continue
            hdr_low = parts[0].lower()
            if hdr_low.startswith(("---", ":---", "subsystem")):
                continue
            if _norm_subsystem_key(parts[0]) == target_key:
                cur_scope = _extract_inline_scope(parts[0])
                use_scope = eff_scope or cur_scope
                base_disp = re.sub(r"\[scope:\s*[^\]]+\]", "", parts[0], flags=re.IGNORECASE).strip()
                if not base_disp.startswith("**"):
                    base_disp = f"**{base_disp}**"
                sub_cell = f"{base_disp} [scope: {use_scope}]" if use_scope else base_disp
                merged_mk = _merge_invariant_clauses(parts[1], mk_clean)
                merged_rb = _merge_invariant_clauses(parts[2], rb_clean)
                cur_anc = parts[3].strip()
                new_anc = f"{anchor_val} (`{lesson_id}`)"
                if lesson_id not in cur_anc:
                    if anchor_val in cur_anc:
                        merged_anc = f"{cur_anc} (`{lesson_id}`)"
                    else:
                        merged_anc = f"{cur_anc}; {new_anc}" if cur_anc and cur_anc != "—" else new_anc
                else:
                    merged_anc = cur_anc
                inv_lines[idx] = f"| {sub_cell} | {merged_mk} | {merged_rb} | {merged_anc} |"
                return "\n".join(inv_lines)

    scope_suffix = f" [scope: {eff_scope}]" if eff_scope else ""
    new_row = f"| **{clean_base}**{scope_suffix} | {mk_clean} | {rb_clean} | {anchor_val} (`{lesson_id}`) |"
    insert_idx = len(inv_lines)
    for idx, ln in enumerate(inv_lines):
        if ln.strip().startswith("|"):
            insert_idx = idx + 1
    inv_lines.insert(insert_idx, new_row)
    return "\n".join(inv_lines)


def _normalize_lesson_archetype(archetype: str) -> tuple[str, str | None]:
    raw = (archetype or "trap").strip().lower().replace("_", "-")
    if raw not in VALID_LESSON_ARCHETYPES:
        return "", f"INVALID_LESSON_ARCHETYPE: `{archetype}` must be one of {VALID_LESSON_ARCHETYPES}."
    return raw, None


def _extract_heading_archetype(rest_title: str) -> tuple[str, bool, str]:
    """Extract optional leading `[TRAP|DEAD-END|TRADE-OFF|WIN]` badge from a section heading remainder."""
    s = (rest_title or "").strip()
    m_a = _HEADING_ARCHETYPE_PREFIX_RE.match(s)
    if m_a:
        arch = m_a.group(1).strip().lower()
        cleaned = s[m_a.end() :].strip()
        return arch, True, cleaned
    return "trap", False, s


def _infer_body_archetype(body_lines: list[str], heading_arch: str = "trap") -> str:
    if heading_arch in ("dead-end", "trade-off", "win"):
        return heading_arch
    for ln in body_lines[:8]:
        low = ln.strip().lower()
        if "hypothesis / path tried" in low or "why it failed" in low:
            return "dead-end"
        if "decision context & options" in low or "why chosen path won" in low:
            return "trade-off"
        if "bottleneck / challenge" in low or "mechanism & measured gain" in low:
            return "win"
    return heading_arch or "trap"


def _format_lesson_heading(
    lid: str,
    tier: str,
    title: str,
    *,
    archetype: str = "trap",
    show_archetype_badge: bool = False,
) -> str:
    r"""Render canonical `### \`LL-xxx\` / \`PB-xxx\` / \`PRIN-xxx\` [TIERx] [[ARCHETYPE]] — <Title>` heading."""
    _a_in, had_in, stripped_t = _extract_heading_archetype(re.sub(r"\s*\[(TIER[0-5])\]\s*", " ", title).strip())
    eff_arch = (archetype or _a_in or "trap").strip().lower()
    if eff_arch not in LESSON_ARCHETYPE_META:
        eff_arch = "trap"
    id_tok = f"`{lid}`" if lid.upper().startswith(("LL-", "PB-", "PRIN-")) else lid
    emit_badge = bool(show_archetype_badge or had_in or eff_arch != "trap" or lid.upper().startswith("PRIN-"))
    arch_part = f" {LESSON_ARCHETYPE_META[eff_arch]['badge']}" if emit_badge else ""
    return f"### {id_tok} [{tier}]{arch_part} — {stripped_t}" if stripped_t else f"### {id_tok} [{tier}]{arch_part}"


def _parse_lesson_sections(md_text: str, default_tier: str = "TIER2") -> tuple[str, list[dict[str, Any]], str]:
    """
    Split a Lessons Learned, Principles, or Archive Markdown file into `(prefix_text, sections_list, suffix_text)`.
    Each entry in `sections_list` is:
      `{"id": str, "tier": str, "archetype": str, "has_archetype_badge": bool, "title": str, "heading": str, "body_lines": list[str], "scope": str}`
    """
    lines = md_text.splitlines()
    first_sec_idx: int | None = None
    suffix_start_idx: int = len(lines)

    in_fence = False
    for idx, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if first_sec_idx is None:
            if LESSON_SEC_HEADING_RE.match(s):
                first_sec_idx = idx
        else:
            if s.startswith("## ") and not s.startswith("### "):
                suffix_start_idx = idx
                if idx > first_sec_idx and lines[idx - 1].strip() == "---":
                    suffix_start_idx = idx - 1
                    while suffix_start_idx > first_sec_idx and not lines[suffix_start_idx - 1].strip():
                        suffix_start_idx -= 1
                break

    if first_sec_idx is None:
        return md_text.rstrip() + "\n", [], ""

    prefix_text = "\n".join(lines[:first_sec_idx]).rstrip() + "\n\n"
    suffix_text = ("\n" + "\n".join(lines[suffix_start_idx:]).strip() + "\n") if suffix_start_idx < len(lines) else ""

    sec_region = lines[first_sec_idx:suffix_start_idx]
    sections: list[dict[str, Any]] = []
    cur_sec: dict[str, Any] | None = None
    in_fence = False
    for ln in sec_region:
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
        if not in_fence:
            m_h = LESSON_SEC_HEADING_RE.match(s)
            if m_h:
                if cur_sec is not None:
                    while cur_sec["body_lines"] and not cur_sec["body_lines"][-1].strip():
                        cur_sec["body_lines"].pop()
                    cur_sec["scope"] = _extract_inline_scope(cur_sec["body_lines"])
                    cur_sec["archetype"] = _infer_body_archetype(cur_sec["body_lines"], cur_sec["archetype"])
                    sections.append(cur_sec)
                lid = m_h.group(1) or m_h.group(2) or ""
                tier_found = m_h.group(3)
                rest_title = m_h.group(4) or ""
                if not tier_found:
                    m_inline_t = re.search(r"\[(TIER[0-5])\]", rest_title)
                    if m_inline_t:
                        tier_found = m_inline_t.group(1)
                tier_val = tier_found if tier_found in VALID_MEMORY_TIERS else default_tier
                no_tier_title = re.sub(r"\s*\[(TIER[0-5])\]\s*", " ", rest_title).strip()
                arch_val, has_arch_b, clean_title = _extract_heading_archetype(no_tier_title)
                cur_sec = {
                    "id": lid,
                    "tier": tier_val,
                    "archetype": arch_val,
                    "has_archetype_badge": has_arch_b,
                    "title": clean_title,
                    "heading": _format_lesson_heading(
                        lid, tier_val, clean_title, archetype=arch_val, show_archetype_badge=has_arch_b
                    ),
                    "body_lines": [],
                    "scope": "",
                }
                continue
        if cur_sec is not None:
            cur_sec["body_lines"].append(ln)

    if cur_sec is not None:
        while cur_sec["body_lines"] and not cur_sec["body_lines"][-1].strip():
            cur_sec["body_lines"].pop()
        cur_sec["scope"] = _extract_inline_scope(cur_sec["body_lines"])
        cur_sec["archetype"] = _infer_body_archetype(cur_sec["body_lines"], cur_sec["archetype"])
        sections.append(cur_sec)

    return prefix_text, sections, suffix_text


def _render_lesson_file(prefix_text: str, sections: list[dict[str, Any]], suffix_text: str) -> str:
    """Reassemble a Lessons Learned, Principles, or Archive Markdown file from prefix, sections, and suffix."""
    sec_blocks: list[str] = []
    for sec in sections:
        heading = _format_lesson_heading(
            sec["id"],
            sec["tier"],
            sec["title"],
            archetype=str(sec.get("archetype", "trap")),
            show_archetype_badge=bool(sec.get("has_archetype_badge", False)),
        )
        body = "\n".join(sec["body_lines"]).rstrip()
        sec_blocks.append(f"{heading}\n{body}" if body else heading)
    middle = "\n\n".join(sec_blocks)
    out = prefix_text.rstrip() + ("\n\n" + middle if middle else "") + ("\n" + suffix_text if suffix_text else "\n")
    return out.rstrip() + "\n"


def _ensure_principles_archive_file(memory_root: Path) -> Path:
    """Ensure `<memory_root>/Principles/Archive/Engineering_Principles_Archive.md` exists (`0444`)."""
    prin_dir = memory_root.resolve() / "Principles"
    arch_dir = prin_dir / "Archive"
    arch_dir.mkdir(parents=True, exist_ok=True)
    arch_path = arch_dir / "Engineering_Principles_Archive.md"
    if not arch_path.is_file():
        header = (
            "---\n"
            'title: "Graduated & Retired Cross-Cutting Engineering Principles Archive"\n'
            'parent_note: "Engineering_Principles"\n'
            'entity: "shared"\n'
            'compartment: "cleanroom"\n'
            'note_type: "engineering_principles_archive"\n'
            "authoritative: false\n"
            f'last_synced: "{today_iso()}"\n'
            "---\n\n"
            "# 🗄️ Cross-Cutting Engineering Principles Archive (`TIER3`–`TIER5`)\n\n"
            "> **Sealed Clean-Room Principles Archive (`0444`)**: Companion to [`Engineering_Principles.md`](../Engineering_Principles.md). "
            "Stores graduated `TIER3`–`TIER4` and retired `TIER5` `PRIN-xxx` principles (`<= 30`-line read cap; query via `--lesson-id PRIN-xx`).\n\n"
            "---\n\n"
            "## 1. Archived Cross-Cutting Principles (`TIER3`–`TIER5`)\n"
        )
        _write_protected_archive(arch_path, header)
    return arch_path


def _ensure_archive_file(lessons_path: Path, fm: dict[str, Any]) -> Path:
    """Ensure `Projects/<Project>/Archive/<Project>_Lessons_Archive.md` exists with valid frontmatter."""
    proj_dir = lessons_path.parent
    proj_name = proj_dir.name
    archive_dir = proj_dir / "Archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    archive_path = archive_dir / f"{proj_name}_Lessons_Archive.md"
    if not archive_path.is_file():
        ent = str(fm.get("entity", "Default_Entity"))
        comp = str(fm.get("compartment", "private"))
        header = (
            "---\n"
            f'project: "{proj_name}"\n'
            f'parent_note: "{proj_name}_Lessons_Learned"\n'
            f'entity: "{ent}"\n'
            f'compartment: "{comp}"\n'
            'note_type: "lessons_archive"\n'
            'authoritative: false\n'
            f'last_synced: "{today_iso()}"\n'
            "---\n\n"
            f"# 🗄️ {proj_name} — Graduated & Historical Lessons Archive (`TIER3`–`TIER5`)\n\n"
            f"> **Single-Source Tiered Archive**: Companion to [`{proj_name}_Lessons_Learned.md`](../{proj_name}_Lessons_Learned.md). "
            "Stores full-context narratives for stabilized `TIER3`, isolated-polish `TIER4`, and retired `TIER5` lessons so the active "
            "`<Project>_Lessons_Learned.md` window stays compact (`<= 3 TIER0 + <= 12 unscoped / <= 6 per-scope / <= 30 total TIER2` across paginated `Pages/`). "
            "Query any entry on demand via `sync_memory.py --project "
            f"{proj_name} --lesson-id <LL-xxx>` or promote back to active memory via `--set-tier <LL-xxx> TIER2`.\n\n"
            "---\n\n"
            "## 1. Archived Full-Context Post-Mortems (`TIER3`–`TIER5`)\n"
        )
        _write_protected_archive(archive_path, header)
    return archive_path


def _ensure_host_runtime_archive_file(memory_root: Path) -> Path:
    """Ensure `<memory_root>/Host_Runtime/Archive/Host_Runtime_Archive.md` exists (`0444`)."""
    hr_dir = memory_root.resolve() / "Host_Runtime"
    arch_dir = hr_dir / "Archive"
    arch_dir.mkdir(parents=True, exist_ok=True)
    arch_path = arch_dir / "Host_Runtime_Archive.md"
    if not arch_path.is_file():
        header = (
            "---\n"
            'title: "Graduated & Retired Host Runtime Archive"\n'
            'parent_note: "Host_Runtime_Lessons"\n'
            'entity: "shared"\n'
            'compartment: "private"\n'
            'note_type: "host_runtime_archive"\n'
            "authoritative: false\n"
            f'last_synced: "{today_iso()}"\n'
            "---\n\n"
            "# Host_Runtime — Graduated & Retired Archive (`TIER3`–`TIER5`)\n\n"
            "> **Sealed Host Runtime Archive (`0444`)**: Companion to [`Host_Runtime_Lessons.md`](../Host_Runtime_Lessons.md).\n\n"
            "---\n\n"
            "## 1. Archived Host & Local-Model Entries (`TIER3`–`TIER5`)\n"
        )
        _write_protected_archive(arch_path, header)
    return arch_path


def _resolve_writable_book_page(
    existing_pages: list[Path],
    page_dir: Path,
    stem_prefix: str,
    incoming_section_bytes: int,
    *,
    default_tier: str,
    frontmatter_dict: dict[str, Any],
    book_title: str,
    vol1_link: str,
    section_heading: str,
    max_bytes: int | None = None,
    max_sections: int | None = None,
    is_archive: bool = False,
    vol1_reserved_bytes: int = 0,
) -> Path:
    """Return latest volume if under byte/section budgets; otherwise mint next sequential `*_Vol_NN.md` page."""
    lim_bytes = int(max_bytes if max_bytes is not None else MEMORY_SCORING_CONFIG.get("page_max_bytes", 22528))
    lim_secs = int(
        max_sections
        if max_sections is not None
        else MEMORY_SCORING_CONFIG.get("archive_page_max_sections" if is_archive else "page_max_sections", 12)
    )
    if existing_pages:
        cur = existing_pages[-1]
        cur_txt = cur.read_text(encoding="utf-8", errors="ignore")
        cur_bytes = len(cur_txt.encode("utf-8"))
        _, cur_secs, _ = _parse_lesson_sections(cur_txt, default_tier=default_tier)
        eff_lim_bytes = max(4096, lim_bytes - max(0, int(vol1_reserved_bytes))) if (len(existing_pages) == 1 and not is_archive) else lim_bytes
        if len(cur_secs) < lim_secs and (cur_bytes + max(0, incoming_section_bytes) + 8) <= eff_lim_bytes:
            return cur
        max_vol = max(_natural_vol_sort_key(p)[0] for p in existing_pages)
    else:
        max_vol = 1

    next_vol = max(2, max_vol + 1)
    page_dir.mkdir(parents=True, exist_ok=True)
    new_page = page_dir / f"{stem_prefix}_Vol_{next_vol:02d}.md"
    fm_lines = ["---"]
    for fk, fv in frontmatter_dict.items():
        if isinstance(fv, bool):
            fm_lines.append(f"{fk}: {'true' if fv else 'false'}")
        else:
            fm_lines.append(f'{fk}: "{fv}"')
    fm_lines.append(f"volume: {next_vol}")
    fm_lines.append(f'last_synced: "{today_iso()}"')
    fm_lines.append("---\n")
    body = (
        f"# {book_title} — Volume {next_vol:02d}\n\n"
        f"> **Paginated Continuation of [`{Path(vol1_link).name}`]({vol1_link})**: "
        f"Overflow book page (`<= {lim_bytes // 1024} KB` / `<= {lim_secs}` entries per page).\n\n"
        "---\n\n"
        f"{section_heading}\n"
    )
    page_txt = "\n".join(fm_lines) + body
    if is_archive:
        _write_protected_archive(new_page, page_txt)
    else:
        atomic_write_text(new_page, page_txt)
    return new_page



def _validate_and_format_lesson_anchor(
    memory_root: Path,
    hub_path: Path,
    mounted_repo: Path | None,
    fm: dict[str, Any],
    raw_files: list[str] | None,
    raw_anchor: str,
    receipt: str = "",
) -> tuple[str, list[str]]:
    """
    Subject 3.3 (`Unified-A`):
      - Input Gate (`Combo-2`): Validates `--files` (and legacy `--anchor` file links) against `mounted_repo`,
        `AUTO-TREE`, or same-entity `<memory_root>/` (`<= 4` files max; blocks typos and cross-entity escapes).
      - Output Renderer (`Combo-1`): Formats verified repo files as portable `<memory_root>/`-internal dual-bound
        anchors (`` `a.py` ([`Proj_Software.md`](Proj_Software.md)) ``) so `audit_memory()` passes even in `DETACHED_CACHE`.
    """
    canonical_proj = hub_path.stem
    proj_dir = hub_path.parent
    proj_ent = str(fm.get("entity", "Default_Entity")).strip()
    hub_txt = hub_path.read_text(encoding="utf-8", errors="ignore")
    auto_tree_txt = extract_marker_block(hub_txt, "AUTO-TREE")
    tree_entries: set[str] = set()
    for ln in auto_tree_txt.splitlines():
        s = ln.strip()
        if s and not s.startswith(("```", "Repository:", "... (truncated")):
            tree_entries.add(s.rstrip("/"))
            tree_entries.add(os.path.basename(s.rstrip("/")))

    candidates: list[str] = [f.strip() for f in (raw_files or []) if f.strip()]
    anchor_s = raw_anchor.strip()

    # Extract file targets from legacy `--anchor "[a.py](a.py)"` or bare filename `--anchor "a.py"`
    legacy_non_file_anchor = ""
    if anchor_s and not candidates:
        md_links = list(MD_LINK_RE.finditer(anchor_s))
        if md_links:
            all_internal_valid = True
            for m_lk in md_links:
                t_raw = m_lk.group(1).split("#", 1)[0].strip()
                if not t_raw or t_raw.startswith(("http://", "https://", "mailto:", "file://")):
                    continue
                cand_mem = (proj_dir / t_raw).resolve()
                if cand_mem.exists():
                    try:
                        rel_m = cand_mem.relative_to(memory_root).parts
                        if len(rel_m) >= 2 and rel_m[0] == "Projects" and rel_m[1] != canonical_proj:
                            other_hub = memory_root / "Projects" / rel_m[1] / f"{rel_m[1]}.md"
                            if other_hub.is_file():
                                ofm, _ = parse_stdlib_frontmatter(other_hub.read_text(encoding="utf-8", errors="ignore"))
                                oent = str(ofm.get("entity", "")).strip()
                                if oent and oent.lower() != "shared" and oent != proj_ent:
                                    raise ValueError(
                                        f"CROSS_ENTITY_CONTAMINATION: Lesson anchor `{t_raw}` crosses from `{proj_ent}` into `{oent}`."
                                    )
                    except ValueError:
                        raise ValueError(f"CROSS_ENTITY_CONTAMINATION: Lesson anchor `{t_raw}` escapes `<memory_root>/`.")
                else:
                    all_internal_valid = False
                    candidates.append(t_raw)
            if all_internal_valid and not candidates:
                legacy_non_file_anchor = anchor_s
        elif _FILE_TOKEN_RE.fullmatch(anchor_s):
            candidates.append(anchor_s)
        else:
            legacy_non_file_anchor = anchor_s

    if len(candidates) > 4:
        raise ValueError(
            f"LESSON_FILE_BROADCAST_CAP: `--files` specifies {len(candidates)} files (max 4 per lesson to prevent graph-overlap dilution)."
        )

    verified_basenames: list[str] = []
    formatted_parts: list[str] = []
    hw_exists = (proj_dir / f"{canonical_proj}_Hardware.md").is_file()
    sw_exists = (proj_dir / f"{canonical_proj}_Software.md").is_file()

    for c_raw in candidates:
        c_norm = c_raw.replace("\\", "/").strip()
        if ".." in Path(c_norm).parts:
            # First check if this is a repo-escape attempt when mounted_repo exists and path does not target valid memory folders
            cand_rel_mem = (proj_dir / c_norm).resolve()
            try:
                rel_parts = cand_rel_mem.relative_to(memory_root).parts
            except ValueError:
                raise ValueError(
                    f"CROSS_ENTITY_CONTAMINATION: Path `{c_raw}` escapes `<memory_root>/` and project repository."
                )
            if not rel_parts or rel_parts[0] not in ("Projects", "Principles", "Standards_and_Specs", "Directory", "Tasks", "Templates"):
                raise ValueError(
                    f"CROSS_ENTITY_CONTAMINATION: Path `{c_raw}` escapes repository / authorized `<memory_root>/` compartments."
                )
            if len(rel_parts) >= 2 and rel_parts[0] == "Projects" and rel_parts[1] != canonical_proj:
                other_hub = memory_root / "Projects" / rel_parts[1] / f"{rel_parts[1]}.md"
                if other_hub.is_file():
                    ofm, _ = parse_stdlib_frontmatter(other_hub.read_text(encoding="utf-8", errors="ignore"))
                    oent = str(ofm.get("entity", "")).strip()
                    if oent and oent.lower() != "shared" and oent != proj_ent:
                        raise ValueError(
                            f"CROSS_ENTITY_CONTAMINATION: Path `{c_raw}` belongs to `entity: {oent}` (`!= {proj_ent}`)."
                        )
                else:
                    raise ValueError(
                        f"CROSS_ENTITY_CONTAMINATION: Path `{c_raw}` targets unindexed or foreign project `{rel_parts[1]}`."
                    )
            if not cand_rel_mem.exists():
                raise ValueError(f"INVALID_LESSON_FILE: File `{c_raw}` does not exist in `<memory_root>/`.")
            rel_to_proj = os.path.relpath(cand_rel_mem, proj_dir).replace("\\", "/")
            bname = cand_rel_mem.name
            verified_basenames.append(bname)
            formatted_parts.append(f"[`{bname}`]({rel_to_proj})")
            continue

        # Check project memory folder first
        if (proj_dir / c_norm).is_file():
            bname = os.path.basename(c_norm)
            verified_basenames.append(bname)
            formatted_parts.append(f"[`{bname}`]({c_norm})")
            continue

        # Validate against mounted_repo or AUTO-TREE or HOMUNCULUS_ROOT (when project is Homunculus)
        found_in_repo = False
        if mounted_repo is not None and mounted_repo.is_dir():
            cand_rp = (mounted_repo / c_norm).resolve()
            try:
                cand_rp.relative_to(mounted_repo.resolve())
            except ValueError:
                raise ValueError(f"CROSS_ENTITY_CONTAMINATION: Path `{c_raw}` escapes repository `{mounted_repo.name}`.")
            if cand_rp.is_file():
                found_in_repo = True
            else:
                # Search by basename inside mounted_repo if bare filename was given
                if "/" not in c_norm:
                    for r_w, d_w, f_w in os.walk(mounted_repo):
                        d_w[:] = [d for d in d_w if d not in IGNORED_TREE_DIRS]
                        if c_norm in f_w:
                            found_in_repo = True
                            break
        elif c_norm in tree_entries or os.path.basename(c_norm) in tree_entries:
            found_in_repo = True
        elif canonical_proj.lower() == "homunculus" and HOMUNCULUS_ROOT.is_dir() and (HOMUNCULUS_ROOT / c_norm).is_file():
            found_in_repo = True

        if not found_in_repo:
            raise ValueError(
                f"INVALID_LESSON_FILE: `{c_raw}` not found in project repository or `AUTO-TREE` for `{canonical_proj}`."
            )

        bname = os.path.basename(c_norm)
        verified_basenames.append(bname)
        ext_low = Path(bname).suffix.lower()
        if ext_low in (".step", ".stp", ".stl", ".3mf", ".cfg", ".kicad_pcb", ".sch") and hw_exists:
            companion = f"{canonical_proj}_Hardware.md"
        elif ext_low in (".py", ".sh", ".ps1", ".ts", ".js", ".rs", ".go", ".json", ".toml") and sw_exists:
            companion = f"{canonical_proj}_Software.md"
        else:
            companion = f"{canonical_proj}.md"
        formatted_parts.append(f"`{c_norm}` ([`{companion}`]({companion}))")

    if formatted_parts:
        out_anchor = ", ".join(formatted_parts)
    elif legacy_non_file_anchor:
        out_anchor = legacy_non_file_anchor
    else:
        out_anchor = f"[`{canonical_proj}.md`]({canonical_proj}.md)"

    if receipt.strip():
        out_anchor = f"{out_anchor} (`{receipt.strip()}`)"
    return out_anchor, verified_basenames


def _ensure_playbooks_file(proj_dir: Path, fm: dict[str, Any], memory_root: Path) -> Path:
    """Ensure `Projects/<Project>/<Project>_Playbooks.md` exists with valid `authoritative: false` frontmatter."""
    proj_name = proj_dir.name
    pb_path = proj_dir / f"{proj_name}_Playbooks.md"
    if not pb_path.is_file():
        ent = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
        comp = str(fm.get("compartment", "private")).strip() or "private"
        ctx = {
            "PROJECT": proj_name,
            "ENTITY": ent,
            "COMPARTMENT": comp,
            "DATE": today_iso(),
        }
        try:
            pb_path.write_text(render_template("Project_Playbooks.md", ctx, memory_root), encoding="utf-8")
        except FileNotFoundError:
            pb_path.write_text(
                "---\n"
                f'project: "{proj_name}"\n'
                f'entity: "{ent}"\n'
                f'compartment: "{comp}"\n'
                'note_type: "procedural_playbooks"\n'
                "authoritative: false\n"
                f'last_synced: "{today_iso()}"\n'
                "---\n\n"
                f"# {proj_name} — Procedural Engineering Playbooks (`PB-xx`)\n\n"
                "## 1. Procedural Playbooks Ledger (`Trigger -> Ordered Procedure -> Verification Gate`)\n\n"
                "| ID | Tier | Date | Trigger / Task Pattern | Verification Gate | Target Files / Anchor |\n"
                "| :--- | :---: | :--- | :--- | :--- | :--- |\n",
                encoding="utf-8",
            )
    return pb_path


def _check_near_duplicate_entry(
    candidate_text: str,
    sections: list[dict[str, Any]],
    threshold: float = 0.72,
) -> tuple[dict[str, Any] | None, float]:
    """
    Option #3-Lite (Pre-Write Deduplication Gate):
    Computes character n-gram cosine similarity between `candidate_text` and existing active (`TIER0`–`TIER4`)
    sections (skipping initial onboarding stub `LL-01`), returning `(matched_sec, best_sim)` if `best_sim >= threshold`.
    """
    cand_ng = _char_ngrams(candidate_text)
    if len(cand_ng) < 10:
        return None, 0.0
    best_sec: dict[str, Any] | None = None
    best_sim = 0.0
    for sec in sections:
        if sec.get("tier") == "TIER5":
            continue
        title_s = str(sec.get("title", ""))
        if "Initial Dual-Mode Memory Onboarding" in title_s:
            continue
        cleaned_body: list[str] = []
        for bln in sec.get("body_lines", []):
            raw_b = bln.strip()
            if not raw_b or raw_b == "---":
                continue
            s_b = re.sub(r"^-\s*\*\*[^*]+\*\*:?\s*", "", raw_b)
            s_b = re.sub(r"\((?:\[`[^`]+`\]|`[^`]+`\s+\(\[)[\s\S]*\)\.?\s*$", "", s_b).strip()
            if s_b:
                cleaned_body.append(s_b)
        sec_ng = _char_ngrams(" ".join(cleaned_body) or title_s)
        sim = _cosine_sim(cand_ng, sec_ng)
        if sim > best_sim:
            best_sim = sim
            best_sec = sec
    if best_sec is not None and best_sim >= threshold:
        return best_sec, best_sim
    return None, best_sim


_EXTRUSION_SHORTHAND_DIMS: dict[str, str] = {
    "1515": "15x15",
    "2020": "20x20",
    "2040": "20x40",
    "3030": "30x30",
    "3060": "30x60",
    "4040": "40x40",
    "4080": "40x80",
}
_FAN_SHORTHAND_DIMS: dict[str, str] = {
    "2510": "25x10",
    "3007": "30x7",
    "3010": "30x10",
    "4010": "40x10",
    "4020": "40x20",
    "4028": "40x28",
    "5010": "50x10",
    "5015": "50x15",
    "5020": "50x20",
    "6015": "60x15",
    "6025": "60x25",
    "7530": "75x30",
    "12032": "120x32",
}
_EXTRUSION_SHORTHAND_RE = re.compile(r"(?<![A-Za-z0-9_./:#-])(1515|2020|2040|3030|3060|4040|4080)(?![A-Za-z0-9_./:-])")
_FAN_SHORTHAND_RE = re.compile(
    r"(?<![A-Za-z0-9_./:#-])(2510|3007|3010|4010|4020|4028|5010|5015|5020|6015|6025|7530|12032)(?![A-Za-z0-9_./:-])"
)
_BELT_SHORTHAND_RE = re.compile(r"(?<![A-Za-z0-9_./:#-])(2GT|3GT|5GT)(?![A-Za-z0-9_./:-])", re.IGNORECASE)
_OCTAL_SHORTHAND_RE = re.compile(r"(?<![A-Za-z0-9_./:#xX-])(0444|0644|0600|0700|0755|0777)(?![A-Za-z0-9_./:-])")
_YEAR_OR_STD_PREFIX_RE = re.compile(
    r"(?:\b(?:copyright|since|year|in|from|until|during|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|"
    r"january|february|march|april|june|july|august|september|october|november|december|"
    r"iso|iec|rfc|astm|din|ansi|sae|port|rev|id|line|lines)\s*$|(?:©|\(c\))\s*$)",
    re.IGNORECASE,
)
_EXTRUSION_NOUN_RE = re.compile(
    r"\b(?:extrusion|extrusions|profile|profiles|t-slot|v-slot|makerbeam|misumi|aluminum|aluminium|frame|framing|rail|rails)\b",
    re.IGNORECASE,
)
_FAN_NOUN_RE = re.compile(
    r"\b(?:fan|fans|blower|blowers|impeller|axial|radial|centrifugal|part-cooling|cooling)\b",
    re.IGNORECASE,
)
_BELT_NOUN_RE = re.compile(
    r"\b(?:belt|belts|pulley|pulleys|idler|idlers|tooth|teeth|toothed|pitch|pinion|synchronous|gates)\b",
    re.IGNORECASE,
)
_OCTAL_NOUN_RE = re.compile(
    r"\b(?:chmod|permission|permissions|mode|octal|read-only|readonly|write-protect|write-protected|"
    r"lock|locked|unlock|unlocked|mask|archive|surface|surfaces)\b",
    re.IGNORECASE,
)


def find_bare_numeric_shorthands(text: str, check_hardware_profiles: bool = True) -> list[dict[str, str]]:
    """
    Point-2 Non-Blocking Review Advisory (`[BARE_NUMERIC_SHORTHAND_NOUN_MISSING]`):
    Detects bare digit-initial engineering shorthands (`2020`, `5015`, `2GT`, `0444`, etc.) that carry `0.0`
    weight under strict non-numeric BM25/trigram scoring when they lack an adjacent semantic noun/dimension.
    """
    if not text:
        return []
    findings: list[dict[str, str]] = []
    seen_tokens: set[str] = set()
    for raw_ln in text.splitlines():
        s = raw_ln.strip()
        if not s or s.startswith("```"):
            continue
        clean_ln = re.sub(r"https?://\S+", " ", raw_ln)
        if check_hardware_profiles:
            for m_ex in _EXTRUSION_SHORTHAND_RE.finditer(clean_ln):
                tok = m_ex.group(1)
                if tok in seen_tokens:
                    continue
                pre = clean_ln[max(0, m_ex.start() - 32) : m_ex.start()]
                post = clean_ln[m_ex.end() : min(len(clean_ln), m_ex.end() + 18)]
                if _YEAR_OR_STD_PREFIX_RE.search(pre) or re.match(r"^\s*(?:[–-]\s*20\d{2}|s\b|px\b|p\b|hz\b|rpm\b|mm\b)", post, re.IGNORECASE):
                    continue
                win = clean_ln[max(0, m_ex.start() - 65) : min(len(clean_ln), m_ex.end() + 65)]
                dim_str = _EXTRUSION_SHORTHAND_DIMS[tok]
                dim_rx = re.compile(dim_str.replace("x", r"\s*[x×]\s*"), re.IGNORECASE)
                if not (_EXTRUSION_NOUN_RE.search(win) and dim_rx.search(win)):
                    seen_tokens.add(tok)
                    findings.append({
                        "code": "BARE_NUMERIC_SHORTHAND_NOUN_MISSING",
                        "token": tok,
                        "detail": (
                            f"Bare profile shorthand `{tok}` has `0.0` non-numeric memory weight and omits explicit "
                            f"cross-section/noun context; spell out `{dim_str} mm aluminum extrusion`."
                        ),
                    })
            for m_fn in _FAN_SHORTHAND_RE.finditer(clean_ln):
                tok = m_fn.group(1)
                if tok in seen_tokens:
                    continue
                pre = clean_ln[max(0, m_fn.start() - 28) : m_fn.start()]
                if _YEAR_OR_STD_PREFIX_RE.search(pre):
                    continue
                win = clean_ln[max(0, m_fn.start() - 65) : min(len(clean_ln), m_fn.end() + 65)]
                if not _FAN_NOUN_RE.search(win):
                    seen_tokens.add(tok)
                    dim_str = _FAN_SHORTHAND_DIMS[tok]
                    findings.append({
                        "code": "BARE_NUMERIC_SHORTHAND_NOUN_MISSING",
                        "token": tok,
                        "detail": (
                            f"Bare fan/blower shorthand `{tok}` has `0.0` non-numeric memory weight without an adjacent "
                            f"semantic noun; spell out `{dim_str} mm radial blower / axial fan`."
                        ),
                    })
            for m_bt in _BELT_SHORTHAND_RE.finditer(clean_ln):
                tok = m_bt.group(1)
                if tok.upper() in seen_tokens:
                    continue
                win = clean_ln[max(0, m_bt.start() - 65) : min(len(clean_ln), m_bt.end() + 65)]
                if not _BELT_NOUN_RE.search(win):
                    seen_tokens.add(tok.upper())
                    findings.append({
                        "code": "BARE_NUMERIC_SHORTHAND_NOUN_MISSING",
                        "token": tok,
                        "detail": (
                            f"Digit-initial shorthand `{tok}` has `0.0` non-numeric memory weight without an adjacent "
                            "semantic noun; include `toothed belt / pulley`."
                        ),
                    })
        for m_oc in _OCTAL_SHORTHAND_RE.finditer(clean_ln):
            tok = m_oc.group(1)
            if tok in seen_tokens:
                continue
            win = clean_ln[max(0, m_oc.start() - 65) : min(len(clean_ln), m_oc.end() + 65)]
            if not _OCTAL_NOUN_RE.search(win):
                seen_tokens.add(tok)
                findings.append({
                    "code": "BARE_NUMERIC_SHORTHAND_NOUN_MISSING",
                    "token": tok,
                    "detail": (
                        f"Octal shorthand `{tok}` has `0.0` non-numeric memory weight without an adjacent semantic noun; "
                        f"include `read-only chmod permission ({tok})`."
                    ),
                })
    return findings


_PRINCIPLE_GENERIC_STEM_ALLOWLIST: frozenset[str] = frozenset(
    {
        "service",
        "project",
        "system",
        "module",
        "router",
        "server",
        "client",
        "gateway",
        "sandbox",
        "memory",
        "engine",
        "platform",
        "studio",
        "hardware",
        "software",
        "firmware",
        "thermal",
        "motor",
        "sensor",
        "assembly",
        "gantry",
        "toolhead",
        "rotational",
        "bowden",
        "remote",
        "profile",
        "brand",
        "extras",
        "maker",
        "tools",
        "docs",
        "web",
        "test",
        "bench",
        "core",
        "alpha",
        "beta",
        "omega",
        "delta",
        "gamma",
        "portal",
        "organization",
        "workstation",
        "workspace",
        "operations",
        "station",
    }
)


def _next_sequential_id(prefix_default: str, combined_text: str, id_pattern: str) -> str:
    existing_ids = re.findall(id_pattern, combined_text)
    if existing_ids:
        max_num = 0
        prefix = prefix_default
        width = 2
        for eid in existing_ids:
            m_id = re.match(r"^([A-Z]+-(?:[A-Z]+-)?)(\d+)$", eid)
            if m_id:
                cand_num = int(m_id.group(2))
                if cand_num >= max_num:
                    max_num = cand_num
                    prefix = m_id.group(1)
                    width = max(width, len(m_id.group(2)))
        return f"{prefix}{max_num + 1:0{width}d}" if max_num > 0 else f"{prefix_default}{len(existing_ids) + 1:02d}"
    return f"{prefix_default}01"


def add_project_lesson(
    memory_root: Path,
    project_name: str,
    symptom: str,
    root_cause: str,
    guardrail: str,
    lesson_id: str = "",
    anchor: str = "",
    files: list[str] | None = None,
    receipt: str = "",
    subsystem: str = "",
    must_keep: str = "",
    retired_bloat: str = "",
    tier: str = "TIER2",
    force_new: bool = False,
    repo_override: Path | None = None,
    scope: str = "",
    archetype: str = "trap",
    historical_context: str = "",
) -> dict[str, Any]:
    """
    Deterministic Lesson & Invariant Writer (`--add-lesson`):
    Supports 4 canonical archetypes (`trap`, `dead-end`, `trade-off`, `win`), scrubs conversational fluff,
    enforces `#3-Lite` near-duplicate consolidation (`Cosine >= 0.72` -> `--reinforce-lesson`),
    appends a full-context lesson tagged with `TIER0`–`TIER5` + `[ARCHETYPE]` + optional `D-1A` `--scope`,
    and optionally upserts `SUBSYSTEM-INVARIANTS` (`1` row/subsystem).
    """
    memory_root = memory_root.resolve()
    tier_norm = tier.strip().upper() if tier else "TIER2"
    if tier_norm not in VALID_MEMORY_TIERS:
        raise ValueError(f"Invalid memory tier `{tier}` (must be one of {VALID_MEMORY_TIERS}).")
    arch_norm, arch_err = _normalize_lesson_archetype(archetype)
    if arch_err:
        return {"status": "FAIL", "code": "INVALID_LESSON_ARCHETYPE", "project": project_name, "detail": arch_err}
    scope_norm, scope_err = _normalize_memory_scope(scope)
    if scope_err:
        return {"status": "FAIL", "code": "INVALID_MEMORY_SCOPE", "project": project_name, "detail": scope_err}

    hub_path, mounted_repo, fm, _stage = resolve_project_repo_state(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    lessons_path = hub_path.parent / f"{canonical_proj}_Lessons_Learned.md"
    if not lessons_path.is_file():
        raise FileNotFoundError(f"Lessons learned file not found: {lessons_path}")

    try:
        anchor_val, verified_files = _validate_and_format_lesson_anchor(
            memory_root, hub_path, mounted_repo, fm, files, anchor, receipt
        )
        max_w_sym, max_w_rc, max_w_gr = MEMORY_SCORING_CONFIG["lesson_field_max_words"]
        clean_sym = _scrub_lesson_fluff(symptom, max_words=int(max_w_sym), field_name="symptom")
        clean_rc = _scrub_lesson_fluff(root_cause, max_words=int(max_w_rc), field_name="root-cause")
        clean_gr = _scrub_lesson_fluff(guardrail, max_words=int(max_w_gr), field_name="guardrail")
        clean_hist = (
            _scrub_lesson_fluff(historical_context, max_words=45, field_name="historical-context")
            if historical_context.strip()
            else ""
        )
    except ValueError as exc:
        code_str = str(exc).split(":", 1)[0].strip() if ":" in str(exc) else "INVALID_LESSON_INPUT"
        return {"status": "FAIL", "code": code_str, "project": canonical_proj, "detail": str(exc)}

    text = lessons_path.read_text(encoding="utf-8")
    p_books = _iter_project_lesson_files(lessons_path.parent, canonical_proj)
    all_main_texts: list[str] = []
    main_secs_dedup: list[dict[str, Any]] = []
    for mp in p_books["main"]:
        mt = mp.read_text(encoding="utf-8", errors="ignore")
        all_main_texts.append(mt)
        main_secs_dedup.extend(_parse_lesson_sections(mt, default_tier="TIER2")[1])
    all_arch_texts: list[str] = []
    arch_secs_dedup: list[dict[str, Any]] = []
    for ap in p_books["archive"]:
        at = ap.read_text(encoding="utf-8", errors="ignore")
        all_arch_texts.append(at)
        arch_secs_dedup.extend(_parse_lesson_sections(at, default_tier="TIER3")[1])
    archive_text = "\n".join(all_arch_texts)
    timestamp = today_iso()

    # Option #3-Lite: Pre-Write Deduplication Gate (across all active pages + archive volumes)
    if not force_new:
        dedup_gate = float(MEMORY_SCORING_CONFIG.get("near_duplicate_cosine_gate", 0.72))
        dup_sec, dup_sim = _check_near_duplicate_entry(
            f"{clean_sym} {clean_rc} {clean_gr}",
            main_secs_dedup + arch_secs_dedup,
            threshold=dedup_gate,
        )
        if dup_sec is not None:
            return {
                "status": "FAIL",
                "code": "NEAR_DUPLICATE_LESSON_DETECTED",
                "project": canonical_proj,
                "matched_lesson_id": dup_sec["id"],
                "matched_tier": dup_sec["tier"],
                "cosine_similarity": round(dup_sim, 3),
                "detail": (
                    f"Candidate lesson closely matches existing `{dup_sec['id']}` (`{dup_sec['tier']}`, "
                    f"`cosine={dup_sim:.2f} >= {dedup_gate:.2f}`). Reinforce it in place via "
                    f"`--reinforce-lesson {dup_sec['id']} --retired-bloat \"...\" --must-keep \"...\"` "
                    "or pass `--force-new` if this is a genuinely distinct root cause."
                ),
            }

    hr_id_texts: list[str] = []
    if not lesson_id.strip():
        local_id_block = "\n".join(all_main_texts + all_arch_texts)
        local_prefixes = {
            m_p.group(1)
            for m_p in re.finditer(r"\b(LL-(?:[A-Z]+-)?)\d+\b", local_id_block)
        }
        hr_books = _iter_host_runtime_files(memory_root)
        for hr_f in hr_books["active"] + hr_books["archive"]:
            _hp, hr_secs, _hsuf = _parse_lesson_sections(hr_f.read_text(encoding="utf-8", errors="ignore"), default_tier="TIER2")
            for hsec in hr_secs:
                hb_txt = "\n".join(hsec.get("body_lines", []))
                is_origin_match = f"- **Migrated-From:** `{canonical_proj}`" in hb_txt
                m_hp = re.match(r"^(LL-(?:[A-Z]+-)?)(\d+)$", hsec.get("id", ""))
                is_scoped_prefix = bool(m_hp and len(m_hp.group(1)) > 3 and m_hp.group(1) in local_prefixes)
                if is_origin_match or is_scoped_prefix:
                    hr_id_texts.append(hsec["id"])
    lid = lesson_id.strip() or _next_sequential_id(
        "LL-", "\n".join(all_main_texts + all_arch_texts + hr_id_texts), r"\b(LL-(?:[A-Z]+-)?\d+)\b"
    )

    # Optionally upsert 1 normalized row per subsystem inside `<!-- SUBSYSTEM-INVARIANTS:START/END -->`
    invariant_updated = False
    if subsystem.strip() and (must_keep.strip() or retired_bloat.strip()):
        inv_block = extract_marker_block(text, "SUBSYSTEM-INVARIANTS")
        if inv_block:
            updated_inv = _upsert_subsystem_invariant_row(
                inv_block,
                subsystem.strip(),
                must_keep,
                retired_bloat,
                anchor_val,
                lid,
                scope=scope_norm,
            )
            text = replace_marker_block(text, "SUBSYSTEM-INVARIANTS", updated_inv)
            invariant_updated = True

    arch_meta = LESSON_ARCHETYPE_META[arch_norm]
    arch_badge = arch_meta["badge"]
    scope_line = f"- **Scope:** `{scope_norm}`\n" if scope_norm else ""
    hist_line = f"- **Historical Context (Inert Origin):** {clean_hist}\n" if clean_hist else ""
    f3_label = arch_meta["field3_matured"] if (arch_norm != "trap" or clean_hist) else arch_meta["field3"]
    heading_str = _format_lesson_heading(
        lid,
        tier_norm,
        f"{_truncate_markdown_safe(clean_sym, 110)} (`{timestamp}`)",
        archetype=arch_norm,
        show_archetype_badge=True,
    )
    section_entry = (
        f"\n{heading_str}\n"
        f"{scope_line}"
        f"{hist_line}"
        f"- **{arch_meta['field1']}:** {clean_sym}\n"
        f"- **{arch_meta['field2']}:** {clean_rc}\n"
        f"- **{f3_label}:** {clean_gr} ({anchor_val}).\n"
    )

    target_written_file = lessons_path
    if tier_norm in ("TIER3", "TIER4", "TIER5"):
        if invariant_updated and os.name != "nt" and lessons_path.exists() and (lessons_path.stat().st_mode & 0o222) == 0:
            return {
                "status": "FAIL",
                "code": "LESSONS_FILE_READ_ONLY",
                "project": canonical_proj,
                "detail": f"Refusing write: `{lessons_path}` is read-only (`0444`).",
            }
        if not p_books["archive"]:
            _ensure_archive_file(lessons_path, fm)
            p_books = _iter_project_lesson_files(lessons_path.parent, canonical_proj)
        arch_file = _resolve_writable_book_page(
            p_books["archive"],
            lessons_path.parent / "Archive",
            f"{canonical_proj}_Lessons_Archive",
            len(section_entry.encode("utf-8")),
            default_tier="TIER3",
            frontmatter_dict={
                "project": canonical_proj,
                "parent_note": f"{canonical_proj}_Lessons_Learned",
                "entity": str(fm.get("entity", "Default_Entity")),
                "compartment": str(fm.get("compartment", "private")),
                "note_type": "lessons_archive",
                "authoritative": False,
            },
            book_title=f"{canonical_proj} Archive",
            vol1_link=f"../{canonical_proj}_Lessons_Learned.md",
            section_heading="## 1. Archived Full-Context Post-Mortems (`TIER3`–`TIER5`)",
            is_archive=True,
        )
        arch_txt = arch_file.read_text(encoding="utf-8")
        arch_Entry = _adjust_relative_links(section_entry.lstrip(), lessons_path.parent, arch_file.parent)
        arch_txt = update_frontmatter_fields(arch_txt.rstrip() + "\n\n" + arch_Entry + "\n", {"last_synced": timestamp})
        _write_protected_archive(arch_file, arch_txt)
        target_written_file = arch_file
        text = update_frontmatter_fields(text, {"last_synced": timestamp})
        atomic_write_text(lessons_path, text)
    else:
        if os.name != "nt" and lessons_path.exists() and (lessons_path.stat().st_mode & 0o222) == 0:
            return {
                "status": "FAIL",
                "code": "LESSONS_FILE_READ_ONLY",
                "project": canonical_proj,
                "detail": f"Refusing write: `{lessons_path}` is read-only (`0444`).",
            }
        existing_main_pages = set(p_books["main"])
        dest_page = _resolve_writable_book_page(
            p_books["main"],
            lessons_path.parent / "Pages",
            f"{canonical_proj}_Lessons",
            len(section_entry.encode("utf-8")),
            default_tier="TIER2",
            frontmatter_dict={
                "project": canonical_proj,
                "parent_note": f"{canonical_proj}_Lessons_Learned",
                "entity": str(fm.get("entity", "Default_Entity")),
                "compartment": str(fm.get("compartment", "private")),
                "note_type": "lessons_learned_page",
            },
            book_title=f"{canonical_proj} — Lessons Learned",
            vol1_link=f"../{canonical_proj}_Lessons_Learned.md",
            section_heading="## 2. Active Lessons Continuation (`TIER0` & `TIER2`)",
            is_archive=False,
            vol1_reserved_bytes=5120,
        )
        created_new_page = dest_page not in existing_main_pages
        prev_dest_text: str | None = (
            dest_page.read_text(encoding="utf-8")
            if (not created_new_page and dest_page != lessons_path and dest_page.is_file())
            else None
        )
        target_written_file = dest_page
        if dest_page == lessons_path:
            # Append 1-line slim summary to Vol 1 Quick-Lookup table (never full duplicated prose!)
            lines = text.splitlines()
            ledger_table_end: int | None = None
            in_inv = False
            for idx, ln in enumerate(lines):
                s = ln.strip()
                if "<!-- SUBSYSTEM-INVARIANTS:START -->" in s:
                    in_inv = True
                    continue
                if "<!-- SUBSYSTEM-INVARIANTS:END -->" in s:
                    in_inv = False
                    continue
                if in_inv:
                    continue
                if s.startswith("|") and ("LL-" in s or "Symptom" in s or ":---" in s or "Summary" in s):
                    ledger_table_end = idx + 1
            if ledger_table_end is not None and f"| `{lid}`" not in text and f"**`{lid}`**" not in text:
                arch_tbl_prefix = f"{arch_badge} " if arch_norm != "trap" else ""
                if "| ID & Tier | Archetype | Scope |" in text:
                    sc_d = f"`{scope_norm}`" if scope_norm else "`global`"
                    slim_row = f"| **`{lid}`** (`{tier_norm}`) | `[{arch_norm.upper()}]` | {sc_d} | {_truncate_markdown_safe(clean_sym, 115)} |"
                    lines.insert(ledger_table_end, slim_row)
                    text = "\n".join(lines) + "\n"
                elif "## 2. Verified Lessons Learned Registry" in text:
                    quick_row = f"| **`{lid}`** (`{tier_norm}`) | {arch_tbl_prefix}{_truncate_markdown_safe(clean_sym, 110)} | {anchor_val} | {_truncate_markdown_safe(clean_gr, 120)} |"
                    lines.insert(ledger_table_end, quick_row)
                    text = "\n".join(lines) + "\n"
                else:
                    new_row = (
                        f"| `{lid}` (`{tier_norm}`) | `{timestamp}` | {arch_tbl_prefix}{_truncate_markdown_safe(clean_sym, 95)} | "
                        f"{_truncate_markdown_safe(clean_rc, 90)} | {_truncate_markdown_safe(clean_gr, 110)} | {anchor_val} |"
                    )
                    lines.insert(ledger_table_end, new_row)
                    text = "\n".join(lines) + "\n"

            if "## 3. Parent-System Validation" in text:
                text = text.replace("## 3. Parent-System Validation", section_entry.lstrip() + "\n---\n\n## 3. Parent-System Validation", 1)
            elif "## 2. Architectural Decision Records" in text:
                text = text.replace("## 2. Architectural Decision Records", section_entry.lstrip() + "\n---\n\n## 2. Architectural Decision Records", 1)
            else:
                text = text.rstrip() + "\n" + section_entry
            text = update_frontmatter_fields(text, {"last_synced": timestamp})
            atomic_write_text(lessons_path, text)
        else:
            page_txt = dest_page.read_text(encoding="utf-8")
            page_entry = _adjust_relative_links(section_entry.lstrip(), lessons_path.parent, dest_page.parent)
            page_txt = update_frontmatter_fields(page_txt.rstrip() + "\n\n" + page_entry + "\n", {"last_synced": timestamp})
            # Register slim pointer row in Vol 1 Quick-Lookup before committing either file to disk
            lines = text.splitlines()
            ledger_table_end_p: int | None = None
            in_inv_p = False
            for idx, ln in enumerate(lines):
                s = ln.strip()
                if "<!-- SUBSYSTEM-INVARIANTS:START -->" in s:
                    in_inv_p = True
                    continue
                if "<!-- SUBSYSTEM-INVARIANTS:END -->" in s:
                    in_inv_p = False
                    continue
                if not in_inv_p and s.startswith("|") and ("LL-" in s or "Symptom" in s or ":---" in s or "Summary" in s):
                    ledger_table_end_p = idx + 1
            if ledger_table_end_p is not None and f"| `{lid}`" not in text and f"**`{lid}`**" not in text:
                rel_pg = dest_page.relative_to(lessons_path.parent).as_posix()
                arch_tbl_prefix = f"{arch_badge} " if arch_norm != "trap" else ""
                if "| ID & Tier | Archetype | Scope |" in text:
                    sc_d = f"`{scope_norm}`" if scope_norm else "`global`"
                    p_row = f"| **`{lid}`** (`{tier_norm}`) | `[{arch_norm.upper()}]` | {sc_d} | [`{dest_page.name}`]({rel_pg}): {_truncate_markdown_safe(clean_sym, 72)} |"
                elif "## 2. Verified Lessons Learned Registry" in text:
                    p_row = f"| **`{lid}`** (`{tier_norm}`) | {arch_tbl_prefix}{_truncate_markdown_safe(clean_sym, 100)} | [{dest_page.name}]({rel_pg}) | {_truncate_markdown_safe(clean_gr, 110)} |"
                else:
                    p_row = (
                        f"| `{lid}` (`{tier_norm}`) | `{timestamp}` | {arch_tbl_prefix}{_truncate_markdown_safe(clean_sym, 90)} | "
                        f"Pages | {_truncate_markdown_safe(clean_gr, 105)} | [{dest_page.name}]({rel_pg}) |"
                    )
                lines.insert(ledger_table_end_p, p_row)
                text = "\n".join(lines) + "\n"
            text = update_frontmatter_fields(text, {"last_synced": timestamp})
            try:
                atomic_write_text(dest_page, page_txt)
                atomic_write_text(lessons_path, text)
            except Exception as exc:
                try:
                    if created_new_page:
                        if dest_page.exists():
                            dest_page.unlink()
                    elif prev_dest_text is not None:
                        atomic_write_text(dest_page, prev_dest_text)
                except Exception:
                    pass
                return {
                    "status": "FAIL",
                    "code": "ATOMIC_WRITE_ROLLED_BACK",
                    "project": canonical_proj,
                    "lesson_id": lid,
                    "detail": f"Rolled back `Pages/` write after `Vol 1 -> Pages/` atomic commit failed: {exc}",
                }

    # Signal 2 (Issue 3C): Check if new lesson is a near-miss / regression of an existing TIER3/TIER4 lesson
    promotion_candidates: list[dict[str, Any]] = []
    try:
        new_ngrams = _char_ngrams(f"{clean_sym} {clean_rc}")
        _ap, arch_secs_chk, _as = _parse_lesson_sections(archive_text, default_tier="TIER3") if archive_text else ("", [], "")
        hit_data = _load_hit_telemetry(memory_root)
        proj_hits = hit_data.setdefault(canonical_proj, {})
        for asec in arch_secs_chk:
            if asec["tier"] in ("TIER3", "TIER4"):
                asec_ng = _char_ngrams(f"{asec['title']} {' '.join(asec['body_lines'])}")
                sim = _cosine_sim(new_ngrams, asec_ng)
                if sim >= 0.65:
                    entry = proj_hits.setdefault(asec["id"], {"drilldown_count": 0, "drilldown_dates": [], "regression_near_misses": 0})
                    entry["regression_near_misses"] = int(entry.get("regression_near_misses", 0)) + 1
                    promotion_candidates.append({
                        "lesson_id": asec["id"],
                        "current_tier": asec["tier"],
                        "signal": f"REGRESSION_NEAR_MISS (cosine={sim:.2f} vs new {lid})",
                    })
        if promotion_candidates:
            _save_hit_telemetry(memory_root, hit_data)
        ent_ll = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
        sync_directory_trees(memory_root, entity_filter=ent_ll)
    except Exception:
        pass
    _resolve_preflight_receipts(memory_root, canonical_proj, verified_files or None)
    shorthand_advisories = find_bare_numeric_shorthands(
        f"{clean_sym}\n{clean_rc}\n{clean_gr}\n{must_keep}\n{retired_bloat}",
        check_hardware_profiles=True,
    )

    return {
        "status": "PASS",
        "project": canonical_proj,
        "entity": str(fm.get("entity", "Default_Entity")),
        "lessons_file": str(lessons_path),
        "lesson_id": lid,
        "tier": tier_norm,
        "archetype": arch_norm,
        "scope": scope_norm,
        "invariant_updated": invariant_updated,
        "subsystem_updated": invariant_updated,
        "promotion_candidates": promotion_candidates,
        "advisories": shorthand_advisories,
        "last_synced": timestamp,
    }


def supersede_project_lesson(
    memory_root: Path,
    project_name: str,
    old_lesson_id: str,
    symptom: str,
    root_cause: str,
    guardrail: str,
    *,
    archetype: str = "trap",
    historical_context: str = "",
    new_lesson_id: str = "",
    anchor: str = "",
    files: list[str] | None = None,
    receipt: str = "",
    subsystem: str = "",
    must_keep: str = "",
    retired_bloat: str = "",
    tier: str = "TIER2",
    scope: str = "",
    reason: str = "",
    user_confirmed: bool = False,
    force_new: bool = False,
    repo_override: Path | None = None,
    remote_turnkey: str = "",
) -> dict[str, Any]:
    """
    Atomic Lineage Supersession (`--supersede-lesson <OLD_ID>`):
      - Requires explicit mutual sign-off (`--user-confirmed` + `--reason`).
      - Moves the UNEDITED original `<OLD_ID>` into `0444` `TIER5` `Archive/` stamped with
        `Retirement Provenance` + `Superseded-By: <NEW_ID>` (preserving 100% of original prose & monotonic `retired_tier5_hashes`).
      - Mints `<NEW_ID>` (`Derived from <OLD_ID>` + 1-sentence `Historical Context (Inert Origin)`) on live files
        or `<Project>.md` + `--scope pattern:<topic>`.
    """
    memory_root = memory_root.resolve()
    old_id_clean = old_lesson_id.strip()
    if not user_confirmed or not reason.strip():
        return {
            "status": "FAIL",
            "code": "GOVERNANCE_EVENT_REQUIRED",
            "project": project_name,
            "old_lesson_id": old_id_clean,
            "detail": (
                f"Superseding `{old_id_clean}` retires the original to `0444` `TIER5` and requires "
                "`--user-confirmed` plus a non-empty `--reason \"<Maturation rationale>\"`."
            ),
        }
    tier_norm = (tier or "TIER2").strip().upper()
    if tier_norm not in ("TIER0", "TIER2", "TIER3"):
        return {
            "status": "FAIL",
            "code": "INVALID_TIER",
            "project": project_name,
            "detail": f"Matured replacement lesson must target `TIER0`, `TIER2`, or `TIER3` (got `{tier}`).",
        }
    arch_norm, arch_err = _normalize_lesson_archetype(archetype)
    if arch_err:
        return {"status": "FAIL", "code": "INVALID_LESSON_ARCHETYPE", "project": project_name, "detail": arch_err}
    scope_norm, scope_err = _normalize_memory_scope(scope)
    if scope_err:
        return {"status": "FAIL", "code": "INVALID_MEMORY_SCOPE", "project": project_name, "detail": scope_err}

    tty_err, _tk_rec = _enforce_governance_tty_gate(
        memory_root,
        f"--supersede-lesson:{old_id_clean}",
        remote_turnkey=remote_turnkey,
    )
    if tty_err is not None:
        return tty_err

    hub_path, mounted_repo, fm, _stage = resolve_project_repo_state(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    lessons_path = hub_path.parent / f"{canonical_proj}_Lessons_Learned.md"
    if not lessons_path.is_file():
        raise FileNotFoundError(f"Lessons learned file not found: {lessons_path}")

    main_text = lessons_path.read_text(encoding="utf-8")
    m_prefix, main_secs, m_suffix = _parse_lesson_sections(main_text, default_tier="TIER2")
    archive_path = hub_path.parent / "Archive" / f"{canonical_proj}_Lessons_Archive.md"
    if archive_path.is_file():
        arch_text = archive_path.read_text(encoding="utf-8")
        a_prefix, arch_secs, a_suffix = _parse_lesson_sections(arch_text, default_tier="TIER3")
    else:
        arch_text = ""
        a_prefix, arch_secs, a_suffix = "", [], ""

    found_old: dict[str, Any] | None = None
    found_in = ""
    for s in main_secs:
        if s["id"].lower() == old_id_clean.lower():
            found_old = s
            found_in = "main"
            break
    if found_old is None:
        for s in arch_secs:
            if s["id"].lower() == old_id_clean.lower():
                found_old = s
                found_in = "archive"
                break
    if found_old is None:
        return {
            "status": "FAIL",
            "code": "LESSON_NOT_FOUND",
            "project": canonical_proj,
            "old_lesson_id": old_id_clean,
            "detail": f"Lesson `{old_id_clean}` not found in `{lessons_path.name}` or `{archive_path.name}`.",
        }
    if found_old["tier"] == "TIER5":
        return {
            "status": "FAIL",
            "code": "LESSON_ALREADY_RETIRED_TIER5",
            "project": canonical_proj,
            "old_lesson_id": found_old["id"],
            "detail": f"Lesson `{found_old['id']}` is already retired (`TIER5`) and sealed; supersede active `TIER0`–`TIER4` entries only.",
        }

    canonical_old_id = found_old["id"]
    old_tier = found_old["tier"]
    current_t0_ids = [s["id"] for s in main_secs if s["tier"] == "TIER0" and s["id"] != canonical_old_id]
    if tier_norm == "TIER0" and len(current_t0_ids) >= 3:
        return {
            "status": "FAIL",
            "code": "TIER0_SLOT_LIMIT_REACHED",
            "project": canonical_proj,
            "detail": f"`{lessons_path.name}` already has `3` `TIER0` sections ({', '.join(current_t0_ids)}).",
        }

    eff_files = list(files or [])
    if not eff_files and not anchor.strip() and scope_norm.startswith("pattern:"):
        eff_files = [f"{canonical_proj}.md"]

    try:
        anchor_val, verified_files = _validate_and_format_lesson_anchor(
            memory_root, hub_path, mounted_repo, fm, eff_files, anchor, receipt
        )
        max_w_sym, max_w_rc, max_w_gr = MEMORY_SCORING_CONFIG["lesson_field_max_words"]
        clean_sym = _scrub_lesson_fluff(symptom, max_words=int(max_w_sym), field_name="symptom")
        clean_rc = _scrub_lesson_fluff(root_cause, max_words=int(max_w_rc), field_name="root-cause")
        clean_gr = _scrub_lesson_fluff(guardrail, max_words=int(max_w_gr), field_name="guardrail")
        default_origin = f"Matured from `{canonical_old_id}` ({_CAPSULE_TRAILING_DATE_RE.sub('', found_old['title']).strip()})."
        raw_hist = historical_context.strip() or _truncate_markdown_safe(default_origin, 180)
        clean_hist = _scrub_lesson_fluff(raw_hist, max_words=45, field_name="historical-context")
    except ValueError as exc:
        code_str = str(exc).split(":", 1)[0].strip() if ":" in str(exc) else "INVALID_LESSON_INPUT"
        return {"status": "FAIL", "code": code_str, "project": canonical_proj, "detail": str(exc)}

    if not force_new:
        other_secs = [s for s in (main_secs + arch_secs) if s["id"] != canonical_old_id and s["tier"] != "TIER5"]
        dedup_gate = float(MEMORY_SCORING_CONFIG.get("near_duplicate_cosine_gate", 0.72))
        dup_sec, dup_sim = _check_near_duplicate_entry(f"{clean_sym} {clean_rc} {clean_gr}", other_secs, threshold=dedup_gate)
        if dup_sec is not None:
            return {
                "status": "FAIL",
                "code": "NEAR_DUPLICATE_LESSON_DETECTED",
                "project": canonical_proj,
                "matched_lesson_id": dup_sec["id"],
                "detail": f"Replacement lesson matches existing `{dup_sec['id']}` (`cosine={dup_sim:.2f}`); pass `--force-new` if distinct.",
            }

    timestamp = today_iso()
    minted_id = new_lesson_id.strip() or _next_sequential_id("LL-", main_text + "\n" + arch_text, r"\b(LL-(?:[A-Z]+-)?\d+)\b")

    # 1. Move untouched OLD_ID to 0444 Archive/ at TIER5 with Retirement Provenance + Superseded-By header
    archive_path = _ensure_archive_file(lessons_path, fm)
    if not a_prefix:
        arch_text = archive_path.read_text(encoding="utf-8")
        a_prefix, arch_secs, a_suffix = _parse_lesson_sections(arch_text, default_tier="TIER3")

    untouched_body = "\n".join(found_old["body_lines"])
    if found_in == "main":
        main_secs = [s for s in main_secs if s["id"] != canonical_old_id]
        untouched_body = _adjust_relative_links(untouched_body, lessons_path.parent, archive_path.parent)

    prov_header = [
        f"- **Retirement Provenance (`TIER5` — `{timestamp}`):** Superseded by `{minted_id}` — {reason.strip()}",
        f"- **Superseded-By:** `{minted_id}`",
    ]
    archived_old_sec = {
        "id": canonical_old_id,
        "tier": "TIER5",
        "archetype": found_old.get("archetype", "trap"),
        "has_archetype_badge": bool(found_old.get("has_archetype_badge", False)),
        "title": found_old["title"],
        "heading": _format_lesson_heading(
            canonical_old_id,
            "TIER5",
            found_old["title"],
            archetype=str(found_old.get("archetype", "trap")),
            show_archetype_badge=bool(found_old.get("has_archetype_badge", False)),
        ),
        "body_lines": prov_header + untouched_body.splitlines(),
        "scope": found_old.get("scope", ""),
    }
    arch_secs = [s for s in arch_secs if s["id"] != canonical_old_id] + [archived_old_sec]
    rendered_arch = _render_lesson_file(a_prefix, arch_secs, a_suffix)
    rendered_arch = update_frontmatter_fields(rendered_arch, {"last_synced": timestamp})
    _write_protected_archive(archive_path, rendered_arch)

    # Compute exact `#Lstart-Lend` span of archived OLD_ID inside Archive/
    arch_spans = _parse_lessons_with_line_spans(
        archive_path, memory_root, default_tier="TIER3", location_label="archive", include_vectors=False, preloaded_text=rendered_arch
    )
    old_span_item = next((x for x in arch_spans if x["id"] == canonical_old_id), None)
    old_line_range = old_span_item["line_range"] if old_span_item else "#L1-L1"
    rel_arch_from_main = f"Archive/{archive_path.name}{old_line_range}"

    # 2. Mint NEW_ID with Derived-From lineage & inert Historical Context
    arch_meta = LESSON_ARCHETYPE_META[arch_norm]
    new_body_lines: list[str] = []
    if scope_norm:
        new_body_lines.append(f"- **Scope:** `{scope_norm}`")
    new_body_lines.append(f"- **Historical Context (Inert Origin):** {clean_hist}")
    new_body_lines.append(f"- **Lineage:** Derived from `{canonical_old_id}` ([`{rel_arch_from_main}`]({rel_arch_from_main}))")
    new_body_lines.append(f"- **{arch_meta['field1']}:** {clean_sym}")
    new_body_lines.append(f"- **{arch_meta['field2']}:** {clean_rc}")
    new_body_lines.append(f"- **{arch_meta['field3_matured']}:** {clean_gr} ({anchor_val}).")

    new_title_str = f"{_truncate_markdown_safe(clean_sym, 110)} (`{timestamp}`)"
    new_sec_obj = {
        "id": minted_id,
        "tier": tier_norm,
        "archetype": arch_norm,
        "has_archetype_badge": True,
        "title": new_title_str,
        "heading": _format_lesson_heading(minted_id, tier_norm, new_title_str, archetype=arch_norm, show_archetype_badge=True),
        "body_lines": new_body_lines,
        "scope": scope_norm,
    }

    if tier_norm == "TIER3":
        adj_new_body = _adjust_relative_links("\n".join(new_body_lines), lessons_path.parent, archive_path.parent)
        new_sec_arch = dict(new_sec_obj, body_lines=adj_new_body.splitlines())
        arch_secs.append(new_sec_arch)
        rendered_arch = _render_lesson_file(a_prefix, arch_secs, a_suffix)
        rendered_arch = update_frontmatter_fields(rendered_arch, {"last_synced": timestamp})
        _write_protected_archive(archive_path, rendered_arch)
    else:
        main_secs.append(new_sec_obj)

    m_prefix = _sync_quick_lookup_table_tier(m_prefix, canonical_old_id, "TIER5")
    pref_lines = m_prefix.splitlines()
    tbl_end: int | None = None
    in_inv_p = False
    for idx_p, ln_p in enumerate(pref_lines):
        sp = ln_p.strip()
        if "<!-- SUBSYSTEM-INVARIANTS:START -->" in sp:
            in_inv_p = True
            continue
        if "<!-- SUBSYSTEM-INVARIANTS:END -->" in sp:
            in_inv_p = False
            continue
        if not in_inv_p and sp.startswith("|") and ("LL-" in sp or "Symptom" in sp or ":---" in sp):
            tbl_end = idx_p + 1
    if tbl_end is not None:
        arch_tbl_p = f"{arch_meta['badge']} " if arch_norm != "trap" else ""
        if "## 2. Verified Lessons Learned Registry" in m_prefix:
            pref_lines.insert(
                tbl_end,
                f"| **`{minted_id}`** (`{tier_norm}`) | {arch_tbl_p}{_truncate_markdown_safe(clean_sym, 110)} | {anchor_val} | {_truncate_markdown_safe(clean_gr, 120)} |",
            )
        else:
            pref_lines.insert(
                tbl_end,
                f"| `{minted_id}` (`{tier_norm}`) | `{timestamp}` | {arch_tbl_p}{clean_sym} | {clean_rc} | {clean_gr} | {anchor_val} |",
            )
        m_prefix = "\n".join(pref_lines) + "\n\n"

    invariant_updated = False
    if subsystem.strip() and (must_keep.strip() or retired_bloat.strip()):
        inv_block = extract_marker_block(m_prefix, "SUBSYSTEM-INVARIANTS")
        if inv_block:
            updated_inv = _upsert_subsystem_invariant_row(
                inv_block, subsystem.strip(), must_keep, retired_bloat, anchor_val, minted_id, scope=scope_norm
            )
            m_prefix = replace_marker_block(m_prefix, "SUBSYSTEM-INVARIANTS", updated_inv)
            invariant_updated = True

    rendered_main = _render_lesson_file(m_prefix, main_secs, m_suffix)
    rendered_main = update_frontmatter_fields(rendered_main, {"last_synced": timestamp})
    atomic_write_text(lessons_path, rendered_main)

    try:
        _append_governance_audit_entry(
            memory_root,
            event_type="LESSON_TIER_GOVERNANCE",
            target=f"{canonical_proj}:{canonical_old_id}->{minted_id}",
            reason=reason.strip(),
            details={
                "action": "supersede_lesson",
                "old_lesson_id": canonical_old_id,
                "old_tier": old_tier,
                "new_lesson_id": minted_id,
                "new_tier": tier_norm,
                "archetype": arch_norm,
                "user_confirmed": True,
            },
        )
    except homunculus_paths.KernelPrivilegeError as exc:
        return {"status": "FAIL", "code": exc.code, "detail": exc.detail, "project": canonical_proj}

    _resolve_preflight_receipts(memory_root, canonical_proj, verified_files or None)
    ent_ss = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
    try:
        sync_directory_trees(memory_root, entity_filter=ent_ss)
    except Exception:
        pass

    return {
        "status": "PASS",
        "project": canonical_proj,
        "entity": ent_ss,
        "old_lesson_id": canonical_old_id,
        "old_tier": old_tier,
        "archived_to": f"Projects/{canonical_proj}/Archive/{archive_path.name}{old_line_range}",
        "new_lesson_id": minted_id,
        "new_tier": tier_norm,
        "archetype": arch_norm,
        "scope": scope_norm,
        "invariant_updated": invariant_updated,
        "lessons_file": str(lessons_path),
        "archive_file": str(archive_path),
    }


def _scan_principle_entity_bleed(memory_root: Path, candidate_text: str) -> list[str]:
    """
    Deterministic Zero-Entity-Bleed Decontamination Scanner (`[PRINCIPLE_ENTITY_BLEED_BLOCKED]`):
    Rejects any entity name, project identifier, `LL-*`/`PB-*`/`ADR-*` ticket ID, local OS path,
    or clean-room forbidden SHA-256 digest inside candidate `Principles/` content.
    """
    memory_root = memory_root.resolve()
    text = candidate_text or ""
    if not text.strip():
        return []
    hits: list[str] = []

    # 1. Local OS paths, Projects/<X> / Tasks/<X> vault paths, git remotes, emails
    if re.search(r"(?:/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+|[A-Za-z]:\\Users\\[A-Za-z0-9_.-]+|/root/)", text):
        hits.append("local_os_user_path")
    if re.search(r"\b(?:Projects|Tasks)/[A-Za-z0-9_.-]+", text):
        hits.append("vault_project_or_task_path")
    if re.search(r"\bgit@[A-Za-z0-9_.-]+:", text) or re.search(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", text):
        hits.append("git_remote_or_email_identifier")

    # 2. Project-scoped lesson/ADR/playbook IDs (`LL-*`, `ADR-*`, `PB-*`)
    for m_lid in re.finditer(r"\b((?:LL|ADR|PB)-[A-Za-z0-9_-]+)\b", text, re.IGNORECASE):
        tok_l = m_lid.group(1)
        if tok_l.upper() not in ("LL-XXX", "PB-XXX", "ADR-XXX"):
            hits.append(f"project_ticket_id:{tok_l}")

    # 3. Clean-Room SHA-256 forbidden token blocklist
    forbidden_shas = getattr(homunculus_paths, "CLEANROOM_FORBIDDEN_SHA256", frozenset())
    if forbidden_shas:
        for w_tok in set(re.findall(r"[A-Za-z0-9_.-]{3,}", text)):
            w_clean = w_tok.strip("._-").lower()
            if w_clean and hashlib.sha256(w_clean.encode("utf-8")).hexdigest() in forbidden_shas:
                hits.append(f"cleanroom_forbidden_token:{w_tok}")

    # 4. Dynamic full-vault entity & project name discovery
    forbidden_terms: dict[str, str] = {}

    def _register_variants(raw_name: str, kind_label: str) -> None:
        n = raw_name.strip()
        if not n or n.lower() in ("shared", "default_entity", "public", "private", "cleanroom", "general", "unset"):
            return
        for variant in {n, n.replace("_", "-"), n.replace("-", "_"), re.sub(r"[_-]+", "", n)}:
            v_low = variant.strip().lower()
            if len(v_low) >= 3 and v_low not in _PRINCIPLE_GENERIC_STEM_ALLOWLIST:
                forbidden_terms.setdefault(v_low, f"{kind_label}:{n}")

    projects_dir = memory_root / "Projects"
    if projects_dir.is_dir():
        for hub in sorted(projects_dir.glob("*/*.md")):
            if hub.stem != hub.parent.name:
                continue
            p_name = hub.stem
            _register_variants(p_name, "project")
            # Also block distinctive proper first-token stems (e.g. `Vortex` in `Vortex_Switch`, `Cobalt` in `Cobalt_Router`)
            parts = [pt for pt in re.split(r"[_-]+", p_name) if pt]
            if len(parts) >= 2 and len(parts[0]) >= 4 and parts[0].lower() not in _PRINCIPLE_GENERIC_STEM_ALLOWLIST:
                forbidden_terms.setdefault(parts[0].lower(), f"project_stem:{p_name}")
            fm, _ = parse_stdlib_frontmatter(hub.read_text(encoding="utf-8", errors="ignore"))
            ent_v = str(fm.get("entity", "")).strip()
            if ent_v:
                _register_variants(ent_v, "entity")

    tasks_dir = memory_root / "Tasks"
    if tasks_dir.is_dir():
        for tf in sorted(tasks_dir.glob("*_Tasks.md")):
            tfm, _ = parse_stdlib_frontmatter(tf.read_text(encoding="utf-8", errors="ignore"))
            tent = str(tfm.get("entity", "")).strip() or tf.stem[: -len("_Tasks")]
            if tent:
                _register_variants(tent, "entity")

    low_text = text.lower()
    for term_low, label in sorted(forbidden_terms.items()):
        if re.search(rf"(?<![a-z0-9]){re.escape(term_low)}(?![a-z0-9])", low_text):
            hits.append(label)

    return sorted(set(hits))


def _scan_host_runtime_bleed(memory_root: Path, candidate_text: str) -> list[str]:
    """
    Validate `Host_Runtime/` shelf: permits generic workstation/local-model/tool rules,
    while blocking client/product/CAD entities, project secrets, and raw tokens.
    """
    memory_root = memory_root.resolve()
    text = candidate_text or ""
    if not text.strip():
        return []
    hits: list[str] = []
    if re.search(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|client_secret|refresh_token|access_token|Bearer\s+[A-Za-z0-9._-]{12,}", text):
        hits.append("credential_or_secret_token")
    forbidden_terms: dict[str, str] = {}
    safe_entities = {"shared", "default_entity"}
    safe_project_names = {"homunculus"}
    cfg_obj = homunculus_paths.resolve_workspace_config(memory_root.parent) if hasattr(homunculus_paths, "resolve_workspace_config") else {}
    cfg_allow = (cfg_obj.get("host_runtime_allow_names") if isinstance(cfg_obj, dict) else None) or []
    for _an in cfg_allow:
        if isinstance(_an, str) and _an.strip():
            safe_project_names.add(_an.strip().lower())
    projects_dir = memory_root / "Projects"
    if projects_dir.is_dir():
        for hub in sorted(projects_dir.glob("*/*.md")):
            if hub.stem != hub.parent.name:
                continue
            p_name = hub.stem
            fm, _ = parse_stdlib_frontmatter(hub.read_text(encoding="utf-8", errors="ignore"))
            ent_v = str(fm.get("entity", "")).strip()
            comp_v = str(fm.get("compartment", "private")).strip().lower()
            ptype_v = str(fm.get("project_type", "")).strip().lower()
            is_host_source = (
                bool(fm.get("host_runtime_source"))
                or (comp_v != "client" and ptype_v != "hardware" and any(kw in p_name.lower() for kw in ("workstation", "host_runtime")))
            )
            block_project = comp_v == "client" or ptype_v == "hardware" or (not is_host_source and p_name.lower() not in safe_project_names)
            if block_project:
                for variant in {p_name, p_name.replace("_", "-"), p_name.replace("-", "_")}:
                    vl = variant.strip().lower()
                    if len(vl) >= 4 and vl not in _PRINCIPLE_GENERIC_STEM_ALLOWLIST:
                        forbidden_terms.setdefault(vl, f"project:{p_name}")
                first_tok = next((pt for pt in re.split(r"[_-]+", p_name) if pt), "")
                if len(first_tok) >= 5 and first_tok.lower() not in _PRINCIPLE_GENERIC_STEM_ALLOWLIST and first_tok.lower() not in safe_project_names:
                    forbidden_terms.setdefault(first_tok.lower(), f"project_stem:{p_name}")
            if ent_v and ent_v.lower() not in safe_entities:
                for variant in {ent_v, ent_v.replace("_", "-"), ent_v.replace("-", "_")}:
                    vl = variant.strip().lower()
                    if len(vl) >= 4 and vl not in _PRINCIPLE_GENERIC_STEM_ALLOWLIST:
                        forbidden_terms.setdefault(vl, f"entity:{ent_v}")
    low_text = text.lower()
    for term_low, label in sorted(forbidden_terms.items()):
        if re.search(rf"(?<![a-z0-9]){re.escape(term_low)}(?![a-z0-9])", low_text):
            hits.append(label)
    return sorted(set(hits))


def add_host_runtime_lesson(
    memory_root: Path,
    *,
    symptom: str,
    root_cause: str,
    guardrail: str,
    title: str = "",
    archetype: str = "trap",
    scope: str = "",
    historical_context: str = "",
    tier: str = "TIER2",
    lesson_id: str = "",
    anchor: str = "Host Runtime Configuration",
    force_new: bool = False,
) -> dict[str, Any]:
    """Append a shared workstation/local-model entry to paginated `Host_Runtime/` Shelf 1B."""
    memory_root = memory_root.resolve()
    init_host_runtime(memory_root, sync_trees=False)
    tier_norm = (tier or "TIER2").strip().upper()
    if tier_norm not in VALID_MEMORY_TIERS:
        return {"status": "FAIL", "code": "INVALID_TIER", "detail": f"Invalid tier `{tier}`."}
    arch_norm, arch_err = _normalize_lesson_archetype(archetype)
    if arch_err:
        return {"status": "FAIL", "code": "INVALID_LESSON_ARCHETYPE", "detail": arch_err}
    scope_norm, scope_err = _normalize_memory_scope(scope)
    if scope_err:
        return {"status": "FAIL", "code": "INVALID_MEMORY_SCOPE", "detail": scope_err}
    try:
        max_w_sym, max_w_rc, max_w_gr = MEMORY_SCORING_CONFIG["lesson_field_max_words"]
        clean_sym = _scrub_lesson_fluff(symptom, max_words=int(max_w_sym), field_name="symptom")
        clean_rc = _scrub_lesson_fluff(root_cause, max_words=int(max_w_rc), field_name="root-cause")
        clean_gr = _scrub_lesson_fluff(guardrail, max_words=int(max_w_gr), field_name="guardrail")
        clean_hist = (
            _scrub_lesson_fluff(historical_context, max_words=45, field_name="historical-context")
            if historical_context.strip()
            else ""
        )
    except ValueError as exc:
        code_str = str(exc).split(":", 1)[0].strip() if ":" in str(exc) else "INVALID_LESSON_INPUT"
        return {"status": "FAIL", "code": code_str, "detail": str(exc)}

    bleed = _scan_host_runtime_bleed(memory_root, f"{title}\n{clean_hist}\n{clean_sym}\n{clean_rc}\n{clean_gr}\n{anchor}")
    if bleed:
        return {
            "status": "FAIL",
            "code": "HOST_RUNTIME_ENTITY_BLEED",
            "bleed_tokens": bleed,
            "detail": f"Host_Runtime entry contains client/hardware/secret bleed: `{', '.join(bleed)}`.",
        }

    hr_files = _iter_host_runtime_files(memory_root)
    all_texts: list[str] = []
    all_secs: list[dict[str, Any]] = []
    for hf in hr_files["active"] + hr_files["archive"]:
        ht = hf.read_text(encoding="utf-8", errors="ignore")
        all_texts.append(ht)
        all_secs.extend(_parse_lesson_sections(ht, default_tier="TIER2")[1])

    if not force_new:
        dedup_gate = float(MEMORY_SCORING_CONFIG.get("near_duplicate_cosine_gate", 0.72))
        dup_sec, dup_sim = _check_near_duplicate_entry(
            f"{clean_sym} {clean_rc} {clean_gr}",
            [s for s in all_secs if s["tier"] != "TIER5"],
            threshold=dedup_gate,
        )
        if dup_sec is not None:
            return {
                "status": "FAIL",
                "code": "NEAR_DUPLICATE_LESSON_DETECTED",
                "matched_lesson_id": dup_sec["id"],
                "detail": f"Closely matches `{dup_sec['id']}` (`cosine={dup_sim:.2f}`); pass `force_new=True` if distinct.",
            }

    timestamp = today_iso()
    lid = lesson_id.strip() or _next_sequential_id("LL-HOST-", "\n".join(all_texts), r"\b(LL-(?:[A-Z0-9]+-)?\d+)\b")
    arch_meta = LESSON_ARCHETYPE_META[arch_norm]
    f3_label = arch_meta["field3_matured"] if (arch_norm != "trap" or clean_hist) else arch_meta["field3"]
    scope_line = f"- **Scope:** `{scope_norm}`\n" if scope_norm else ""
    hist_line = f"- **Historical Context (Inert Origin):** {clean_hist}\n" if clean_hist else ""
    head_t = (title.strip() or _truncate_markdown_safe(clean_sym, 110))
    heading_str = _format_lesson_heading(lid, tier_norm, f"{head_t} (`{timestamp}`)", archetype=arch_norm, show_archetype_badge=True)
    sec_block = (
        f"\n{heading_str}\n"
        f"{scope_line}"
        f"{hist_line}"
        f"- **{arch_meta['field1']}:** {clean_sym}\n"
        f"- **{arch_meta['field2']}:** {clean_rc}\n"
        f"- **{f3_label}:** {clean_gr} ({anchor.strip()}).\n"
    )
    hr_v1 = memory_root / "Host_Runtime" / "Host_Runtime_Lessons.md"
    is_arch_dest = tier_norm in ("TIER3", "TIER4", "TIER5")
    if is_arch_dest:
        if not hr_files["archive"]:
            _ensure_host_runtime_archive_file(memory_root)
            hr_files = _iter_host_runtime_files(memory_root)
        dest_file = _resolve_writable_book_page(
            hr_files["archive"],
            memory_root / "Host_Runtime" / "Archive",
            "Host_Runtime_Archive",
            len(sec_block.encode("utf-8")),
            default_tier="TIER3",
            frontmatter_dict={
                "title": "Graduated & Retired Host Runtime Archive",
                "parent_note": "Host_Runtime_Lessons",
                "entity": "shared",
                "compartment": "private",
                "note_type": "host_runtime_archive",
                "authoritative": False,
            },
            book_title="Host_Runtime Archive",
            vol1_link="Host_Runtime_Archive.md",
            section_heading="## 1. Archived Host & Local-Model Entries (`TIER3`–`TIER5`)",
            is_archive=True,
        )
    else:
        dest_file = _resolve_writable_book_page(
            hr_files["active"],
            memory_root / "Host_Runtime" / "Pages",
            "Host_Runtime_Lessons",
            len(sec_block.encode("utf-8")),
            default_tier="TIER2",
            frontmatter_dict={
                "title": "Workstation Host & Local-Model Runtime Shelf",
                "parent_note": "Host_Runtime_Lessons",
                "entity": "shared",
                "compartment": "private",
                "note_type": "host_runtime_lessons",
                "authoritative": False,
            },
            book_title="Host_Runtime Shelf",
            vol1_link="../Host_Runtime_Lessons.md",
            section_heading="## 2. Active Host & Local-Model Runtime Entries (`TIER0` & `TIER2`)",
            is_archive=False,
        )
    dest_txt = dest_file.read_text(encoding="utf-8")
    dest_txt = update_frontmatter_fields(dest_txt.rstrip() + "\n" + sec_block, {"last_synced": timestamp})
    if is_arch_dest:
        _write_protected_archive(dest_file, dest_txt)
    else:
        atomic_write_text(dest_file, dest_txt)

    if not is_arch_dest and hr_v1.is_file():
        v1_txt = hr_v1.read_text(encoding="utf-8")
        v1_lines = v1_txt.splitlines()
        tbl_end: int | None = None
        in_inv_hr = False
        for idx_h, ln_h in enumerate(v1_lines):
            sh = ln_h.strip()
            if "<!-- SUBSYSTEM-INVARIANTS:START -->" in sh:
                in_inv_hr = True
                continue
            if "<!-- SUBSYSTEM-INVARIANTS:END -->" in sh:
                in_inv_hr = False
                continue
            if not in_inv_hr and sh.startswith("|"):
                tbl_end = idx_h + 1
        if tbl_end is not None and f"| `{lid}`" not in v1_txt and f"**`{lid}`**" not in v1_txt:
            scope_disp = f"`{scope_norm}`" if scope_norm else "`global`"
            rel_loc = dest_file.relative_to(memory_root / "Host_Runtime").as_posix()
            q_row = (
                f"| **`{lid}`** | `{tier_norm}` | `{arch_meta['badge']}` | `{timestamp}` | {scope_disp} | "
                f"{_truncate_markdown_safe(clean_gr, 115)} | [{dest_file.name}]({rel_loc}) |"
            )
            v1_lines.insert(tbl_end, q_row)
            atomic_write_text(hr_v1, update_frontmatter_fields("\n".join(v1_lines) + "\n", {"last_synced": timestamp}))

    _HOST_RUNTIME_MEMO.clear()
    if (memory_root / "Directory").is_dir():
        try:
            sync_directory_trees(memory_root)
        except Exception:
            pass
    return {
        "status": "PASS",
        "lesson_id": lid,
        "tier": tier_norm,
        "archetype": arch_norm,
        "scope": scope_norm,
        "target_file": str(dest_file),
    }


def _load_or_init_lineage_registry(memory_root: Path) -> tuple[Path, dict[str, Any]]:
    dir_root = memory_root.resolve() / "Directory"
    dir_root.mkdir(parents=True, exist_ok=True)
    reg_path = dir_root / "lineage_registry.json"
    if reg_path.is_file():
        try:
            obj = json.loads(reg_path.read_text(encoding="utf-8"))
            if isinstance(obj, dict) and isinstance(obj.get("records"), dict) and obj.get("salt_hex"):
                return reg_path, obj
        except Exception:
            pass
    salt_hex = os.urandom(32).hex()
    init_obj: dict[str, Any] = {
        "schema_version": "1.0",
        "salt_hex": salt_hex,
        "records": {},
    }
    atomic_write_text(reg_path, json.dumps(init_obj, indent=2, sort_keys=True) + "\n", mode=0o600)
    return reg_path, init_obj


def promote_cross_cutting_principle(
    memory_root: Path,
    *,
    symptom: str,
    root_cause: str,
    guardrail: str,
    title: str = "",
    archetype: str = "trap",
    scope: str = "",
    historical_context: str = "",
    tier: str = "TIER2",
    source_project: str = "",
    source_lesson_id: str = "",
    keep_source_active: bool = False,
    retire_source: bool = False,
    reason: str = "",
    user_confirmed: bool = False,
    force_new: bool = False,
    principle_id: str = "",
    repo_override: Path | None = None,
    remote_turnkey: str = "",
) -> dict[str, Any]:
    """
    Mutual Engineer <-> AI Cross-Cutting Principle Promoter (`--promote-principle`):
      - Enforces `--user-confirmed` + `--reason` (`GOVERNANCE_EVENT_REQUIRED`).
      - Fails closed (`PRINCIPLE_ENTITY_BLEED_BLOCKED`) if any entity/project/path/ticket token appears in `Principles/`.
      - Mints `PRIN-xxx` in paginated `<memory_root>/Principles/Engineering_Principles.md` (`<= 3 TIER0 + <= 15 unscoped / <= 24 total TIER2`,
        rolling `Pages/Engineering_Principles_Vol_NN.md` and graduating overflow to `0444` `Principles/Archive/Engineering_Principles_Archive*.md`).
      - Records salted opaque `LIN-<12hex>` receipt in `0600` `Directory/lineage_registry.json`.
      - Supports `--keep-source-active` (default) or atomic `--retire-source` (`0444` `TIER5` in source project).
    """
    memory_root = memory_root.resolve()
    if keep_source_active and retire_source:
        return {
            "status": "FAIL",
            "code": "CONFLICTING_DISPOSITION_FLAGS",
            "detail": "Pass either `--keep-source-active` or `--retire-source`, never both.",
        }
    if not user_confirmed or not reason.strip():
        return {
            "status": "FAIL",
            "code": "GOVERNANCE_EVENT_REQUIRED",
            "detail": (
                "Promoting a cross-cutting principle into `Principles/` requires mutual sign-off: "
                "`--user-confirmed --reason \"<Approved transferability rationale>\"`."
            ),
        }
    tier_norm = (tier or "TIER2").strip().upper()
    if tier_norm not in ("TIER0", "TIER2", "TIER3"):
        return {
            "status": "FAIL",
            "code": "INVALID_TIER",
            "detail": f"Principles must target `TIER0`, `TIER2`, or `TIER3` (got `{tier}`).",
        }
    arch_norm, arch_err = _normalize_lesson_archetype(archetype)
    if arch_err:
        return {"status": "FAIL", "code": "INVALID_LESSON_ARCHETYPE", "detail": arch_err}
    scope_norm, scope_err = _normalize_memory_scope(scope)
    if scope_err:
        return {"status": "FAIL", "code": "INVALID_MEMORY_SCOPE", "detail": scope_err}

    if tier_norm == "TIER0" or retire_source:
        tty_err, _tk = _enforce_governance_tty_gate(
            memory_root,
            f"--promote-principle:{source_lesson_id or 'NEW'}",
            remote_turnkey=remote_turnkey,
        )
        if tty_err is not None:
            return tty_err

    try:
        max_w_sym, max_w_rc, max_w_gr = MEMORY_SCORING_CONFIG["lesson_field_max_words"]
        clean_sym = _scrub_lesson_fluff(symptom, max_words=int(max_w_sym), field_name="symptom")
        clean_rc = _scrub_lesson_fluff(root_cause, max_words=int(max_w_rc), field_name="root-cause")
        clean_gr = _scrub_lesson_fluff(guardrail, max_words=int(max_w_gr), field_name="guardrail")
        clean_title = _scrub_lesson_fluff(title.strip() or _truncate_markdown_safe(clean_sym, 100), max_words=28, field_name="title")
        clean_hist = (
            _scrub_lesson_fluff(historical_context, max_words=45, field_name="historical-context")
            if historical_context.strip()
            else ""
        )
    except ValueError as exc:
        code_str = str(exc).split(":", 1)[0].strip() if ":" in str(exc) else "INVALID_PRINCIPLE_INPUT"
        return {"status": "FAIL", "code": code_str, "detail": str(exc)}

    # Deterministic Zero-Entity-Bleed Gate BEFORE touching disk!
    combined_candidate = "\n".join([clean_title, clean_sym, clean_rc, clean_gr, clean_hist, scope_norm])
    bleed_hits = _scan_principle_entity_bleed(memory_root, combined_candidate)
    if bleed_hits:
        return {
            "status": "FAIL",
            "code": "PRINCIPLE_ENTITY_BLEED_BLOCKED",
            "bleed_tokens": bleed_hits,
            "detail": (
                "Blocked cross-cutting principle promotion: candidate text contains entity/project/path token(s) "
                f"`{', '.join(bleed_hits)}`. Rewrite in 100% generic domain terms before promoting to `Principles/`."
            ),
        }

    # Verify source lesson exists if specified (before writing Principles/)
    src_proj_canonical = ""
    src_ent = "shared"
    src_comp = "cleanroom"
    src_lid_canonical = source_lesson_id.strip() if source_lesson_id.strip().upper() not in ("", "NEW", "NONE") else ""
    if source_project.strip():
        s_hub, _s_repo, s_fm = _resolve_project_repo(memory_root, source_project.strip(), repo_override)
        src_proj_canonical = s_hub.stem
        src_ent = str(s_fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
        src_comp = str(s_fm.get("compartment", "private")).strip() or "private"
        if src_lid_canonical:
            p_books_src = _iter_project_lesson_files(s_hub.parent, src_proj_canonical)
            s_secs: list[dict[str, Any]] = []
            for s_mp in p_books_src["main"]:
                s_secs.extend(_parse_lesson_sections(s_mp.read_text(encoding="utf-8", errors="ignore"), default_tier="TIER2")[1])
            for s_ap in p_books_src["archive"]:
                s_secs.extend(_parse_lesson_sections(s_ap.read_text(encoding="utf-8", errors="ignore"), default_tier="TIER3")[1])
            s_found = next((x for x in s_secs if x["id"].lower() == src_lid_canonical.lower()), None)
            if s_found is None:
                return {
                    "status": "FAIL",
                    "code": "SOURCE_LESSON_NOT_FOUND",
                    "detail": f"Source lesson `{src_lid_canonical}` not found in project `{src_proj_canonical}`.",
                }
            src_lid_canonical = s_found["id"]
    elif src_lid_canonical:
        return {
            "status": "FAIL",
            "code": "PROJECT_REQUIRED_FOR_SOURCE_LESSON",
            "detail": f"Pass `--project <SourceProject>` alongside `--promote-principle {src_lid_canonical}`.",
        }

    init_principles_hub(memory_root, sync_trees=False)
    prin_path = memory_root / "Principles" / "Engineering_Principles.md"
    prin_arch_path = memory_root / "Principles" / "Archive" / "Engineering_Principles_Archive.md"
    p_books = _iter_principles_files(memory_root)
    p_text = prin_path.read_text(encoding="utf-8")
    p_pref, p_secs, p_suf = _parse_lesson_sections(p_text, default_tier="TIER2")
    all_prin_active_secs: list[dict[str, Any]] = []
    all_prin_active_texts: list[str] = []
    for ap_f in p_books["active"]:
        apt = ap_f.read_text(encoding="utf-8", errors="ignore")
        all_prin_active_texts.append(apt)
        all_prin_active_secs.extend(_parse_lesson_sections(apt, default_tier="TIER2")[1])
    all_prin_arch_secs: list[dict[str, Any]] = []
    all_prin_arch_texts: list[str] = []
    for pa_f in p_books["archive"]:
        pat = pa_f.read_text(encoding="utf-8", errors="ignore")
        all_prin_arch_texts.append(pat)
        all_prin_arch_secs.extend(_parse_lesson_sections(pat, default_tier="TIER3")[1])
    pa_pref, pa_secs, pa_suf = _parse_lesson_sections(all_prin_arch_texts[0], default_tier="TIER3") if all_prin_arch_texts else ("", [], "")

    if tier_norm == "TIER0" and sum(1 for s in all_prin_active_secs if s["tier"] == "TIER0") >= 3:
        return {
            "status": "FAIL",
            "code": "TIER0_SLOT_LIMIT_REACHED",
            "detail": "`Principles/` already has the maximum `3` `TIER0` sections.",
        }

    if not force_new:
        dedup_gate = float(MEMORY_SCORING_CONFIG.get("near_duplicate_cosine_gate", 0.72))
        dup_p, dup_sim = _check_near_duplicate_entry(
            f"{clean_sym} {clean_rc} {clean_gr}",
            [s for s in (all_prin_active_secs + all_prin_arch_secs) if s["tier"] != "TIER5"],
            threshold=dedup_gate,
        )
        if dup_p is not None:
            return {
                "status": "FAIL",
                "code": "NEAR_DUPLICATE_PRINCIPLE_DETECTED",
                "matched_principle_id": dup_p["id"],
                "detail": f"Candidate closely matches existing `{dup_p['id']}` (`cosine={dup_sim:.2f}`); pass `--force-new` if distinct.",
            }

    timestamp = today_iso()
    pid = principle_id.strip() or _next_sequential_id(
        "PRIN-", "\n".join(all_prin_active_texts + all_prin_arch_texts), r"\b(PRIN-(?:[A-Z]+-)?\d+)\b"
    )

    # Mint non-invertible salted `LIN-<12hex>` receipt in `0600` `Directory/lineage_registry.json`
    reg_path, reg_obj = _load_or_init_lineage_registry(memory_root)
    salt_hex = str(reg_obj["salt_hex"])
    lin_seed = f"{salt_hex}|{pid}|{src_ent}|{src_proj_canonical}|{src_lid_canonical}|{timestamp}"
    lin_id = "LIN-" + hashlib.sha256(lin_seed.encode("utf-8")).hexdigest()[:12]
    disposition_str = "retired-tier5" if (retire_source and src_lid_canonical) else "keep-active"

    arch_meta = LESSON_ARCHETYPE_META[arch_norm]
    p_body: list[str] = []
    if scope_norm:
        p_body.append(f"- **Scope:** `{scope_norm}`")
    if clean_hist:
        p_body.append(f"- **Historical Context (Inert Origin):** {clean_hist}")
    p_body.append(f"- **Lineage-Receipt:** `{lin_id}`")
    p_body.append(f"- **{arch_meta['field1']}:** {clean_sym}")
    p_body.append(f"- **{arch_meta['field2']}:** {clean_rc}")
    p_body.append(f"- **{arch_meta['field3_matured']}:** {clean_gr}")

    p_heading_title = f"{clean_title} (`{timestamp}`)"
    new_p_sec = {
        "id": pid,
        "tier": tier_norm,
        "archetype": arch_norm,
        "has_archetype_badge": True,
        "title": p_heading_title,
        "heading": _format_lesson_heading(pid, tier_norm, p_heading_title, archetype=arch_norm, show_archetype_badge=True),
        "body_lines": p_body,
        "scope": scope_norm,
    }
    new_sec_bytes = len((new_p_sec["heading"] + "\n" + "\n".join(p_body) + "\n").encode("utf-8"))

    graduated_prin_ids: list[str] = []
    dest_prin_file = prin_path
    if tier_norm == "TIER3":
        prin_arch_path = _ensure_principles_archive_file(memory_root)
        p_books = _iter_principles_files(memory_root)
        dest_prin_arch = _resolve_writable_book_page(
            p_books["archive"],
            memory_root / "Principles" / "Archive",
            "Engineering_Principles_Archive",
            new_sec_bytes,
            default_tier="TIER3",
            frontmatter_dict={
                "title": "Graduated & Retired Cross-Cutting Engineering Principles Archive",
                "parent_note": "Engineering_Principles",
                "entity": "shared",
                "compartment": "cleanroom",
                "note_type": "engineering_principles_archive",
                "authoritative": False,
            },
            book_title="Engineering Principles Archive",
            vol1_link="Engineering_Principles_Archive.md",
            section_heading="## 1. Archived Cross-Cutting Principles (`TIER3`–`TIER5`)",
            is_archive=True,
        )
        dpa_pref, dpa_secs, dpa_suf = _parse_lesson_sections(dest_prin_arch.read_text(encoding="utf-8"), default_tier="TIER3")
        dpa_secs.append(new_p_sec)
        new_pa_txt = update_frontmatter_fields(_render_lesson_file(dpa_pref, dpa_secs, dpa_suf), {"last_synced": timestamp})
        _write_protected_archive(dest_prin_arch, new_pa_txt)
        dest_prin_file = dest_prin_arch
    else:
        dest_prin_file = _resolve_writable_book_page(
            p_books["active"],
            memory_root / "Principles" / "Pages",
            "Engineering_Principles",
            new_sec_bytes,
            default_tier="TIER2",
            frontmatter_dict={
                "title": "Cross-Cutting Engineering Principles",
                "parent_note": "Engineering_Principles",
                "entity": "shared",
                "compartment": "cleanroom",
                "note_type": "engineering_principles",
                "authoritative": False,
            },
            book_title="Cross-Cutting Engineering Principles",
            vol1_link="../Engineering_Principles.md",
            section_heading="## 2. Active Cross-Cutting Principles (`TIER0` & `TIER2`)",
            is_archive=False,
        )
        if dest_prin_file == prin_path:
            p_secs.append(new_p_sec)
        else:
            op_pref, op_secs, op_suf = _parse_lesson_sections(dest_prin_file.read_text(encoding="utf-8"), default_tier="TIER2")
            op_secs.append(new_p_sec)
            new_op_txt = update_frontmatter_fields(_render_lesson_file(op_pref, op_secs, op_suf), {"last_synced": timestamp})
            atomic_write_text(dest_prin_file, new_op_txt)

        # Option D+: Paginated Principles shelf raises unscoped ceiling to `principles_unscoped_tier2_max` (default 15)
        max_prin_un = int(MEMORY_SCORING_CONFIG.get("principles_unscoped_tier2_max", 15))
        unscoped_t2 = [s for s in (all_prin_active_secs + ([new_p_sec] if tier_norm == "TIER2" and not scope_norm else [])) if s["tier"] == "TIER2" and not s.get("scope")]
        if len(unscoped_t2) > max_prin_un and dest_prin_file == prin_path:
            overflow = unscoped_t2[:-max_prin_un]
            overflow_ids = {s["id"] for s in overflow}
            prin_arch_path = _ensure_principles_archive_file(memory_root)
            if not pa_pref:
                pa_pref, pa_secs, pa_suf = _parse_lesson_sections(prin_arch_path.read_text(encoding="utf-8"), default_tier="TIER3")
            for osec in overflow:
                osec_c = dict(osec, tier="TIER3")
                pa_secs.append(osec_c)
                graduated_prin_ids.append(osec["id"])
                p_pref = _sync_quick_lookup_table_tier(p_pref, osec["id"], "TIER3")
            p_secs = [s for s in p_secs if s["id"] not in overflow_ids]
            new_pa_txt = update_frontmatter_fields(_render_lesson_file(pa_pref, pa_secs, pa_suf), {"last_synced": timestamp})
            _write_protected_archive(prin_arch_path, new_pa_txt)

    # Insert ledger summary row in `Principles/Engineering_Principles.md`
    p_pref_lines = p_pref.splitlines()
    p_tbl_end: int | None = None
    for idx_pl, ln_pl in enumerate(p_pref_lines):
        if ln_pl.strip().startswith("|"):
            p_tbl_end = idx_pl + 1
    if p_tbl_end is not None:
        scope_disp = f"`{scope_norm}`" if scope_norm else "`global`"
        p_row = (
            f"| **`{pid}`** | `{arch_meta['badge']}` | `{tier_norm}` | `{timestamp}` | {scope_disp} | "
            f"{_truncate_markdown_safe(clean_gr, 125)} | `{lin_id}` |"
        )
        p_pref_lines.insert(p_tbl_end, p_row)
        p_pref = "\n".join(p_pref_lines) + "\n\n"

    new_p_txt = update_frontmatter_fields(_render_lesson_file(p_pref, p_secs, p_suf), {"last_synced": timestamp})
    atomic_write_text(prin_path, new_p_txt)

    # Persist lineage record in `0600` `Directory/lineage_registry.json`
    reg_obj["records"][lin_id] = {
        "lineage_id": lin_id,
        "principle_id": pid,
        "archetype": arch_norm,
        "tier": tier_norm,
        "scope": scope_norm,
        "source_project": src_proj_canonical or None,
        "source_entity": src_ent,
        "source_compartment": src_comp,
        "source_lesson_id": src_lid_canonical or None,
        "source_disposition": disposition_str,
        "promoted_at": timestamp,
        "reason": reason.strip(),
    }
    atomic_write_text(reg_path, json.dumps(reg_obj, indent=2, sort_keys=True) + "\n", mode=0o600)

    source_retire_result: dict[str, Any] | None = None
    if retire_source and src_proj_canonical and src_lid_canonical:
        source_retire_result = set_lesson_tier(
            memory_root,
            src_proj_canonical,
            lesson_id=src_lid_canonical,
            target_tier="TIER5",
            reason=f"Promoted to cross-cutting principle `{pid}` (`{lin_id}`) — {reason.strip()}",
            user_confirmed=True,
            repo_override=repo_override,
            remote_turnkey=remote_turnkey,
        )
        if source_retire_result.get("status") != "PASS":
            return source_retire_result

    try:
        _append_governance_audit_entry(
            memory_root,
            event_type="LESSON_TIER_GOVERNANCE",
            target=f"Principles:{pid}",
            reason=reason.strip(),
            details={
                "action": "promote_principle",
                "principle_id": pid,
                "lineage_id": lin_id,
                "archetype": arch_norm,
                "tier": tier_norm,
                "source_disposition": disposition_str,
                "user_confirmed": True,
            },
        )
    except homunculus_paths.KernelPrivilegeError as exc:
        return {"status": "FAIL", "code": exc.code, "detail": exc.detail}

    clear_inprocess_memory_caches()
    try:
        sync_directory_trees(memory_root)
    except Exception:
        pass

    return {
        "status": "PASS",
        "principle_id": pid,
        "lineage_id": lin_id,
        "archetype": arch_norm,
        "tier": tier_norm,
        "scope": scope_norm,
        "principles_file": str(prin_path),
        "lineage_registry": str(reg_path),
        "source_disposition": disposition_str,
        "graduated_to_tier3": graduated_prin_ids,
    }


def trace_principle_lineage(
    memory_root: Path,
    target_id: str,
    *,
    caller_project: str = "",
    caller_entity: str = "",
    user_confirmed: bool = False,
    repo_override: Path | None = None,
) -> dict[str, Any]:
    """
    Authorized Lineage Trace (`--trace-lineage <PRIN-ID|LIN-ID>`):
    Resolves `LIN-<12hex>` or `PRIN-xxx` inside `0600` `Directory/lineage_registry.json`, enforcing
    strict entity-clearance (`LINEAGE_ENTITY_CLEARANCE_REQUIRED`) when called from a foreign entity context.
    """
    memory_root = memory_root.resolve()
    q_clean = (target_id or "").strip()
    reg_path = memory_root / "Directory" / "lineage_registry.json"
    if not reg_path.is_file():
        return {
            "status": "FAIL",
            "code": "LINEAGE_NOT_FOUND",
            "query": q_clean,
            "detail": "No `Directory/lineage_registry.json` records exist in this memory vault yet.",
        }
    try:
        reg_obj = json.loads(reg_path.read_text(encoding="utf-8"))
        records: dict[str, Any] = reg_obj.get("records", {}) if isinstance(reg_obj, dict) else {}
    except Exception as exc:
        return {"status": "FAIL", "code": "CORRUPT_LINEAGE_REGISTRY", "detail": str(exc)}

    matched_rec: dict[str, Any] | None = None
    for k_lin, rec in records.items():
        if k_lin.lower() == q_clean.lower() or str(rec.get("principle_id", "")).lower() == q_clean.lower():
            matched_rec = dict(rec)
            break
    if matched_rec is None:
        return {
            "status": "FAIL",
            "code": "LINEAGE_NOT_FOUND",
            "query": q_clean,
            "detail": f"No lineage entry matching `{q_clean}` in `Directory/lineage_registry.json`.",
        }

    eff_caller_ent = caller_entity.strip()
    if caller_project.strip() and caller_project.strip().lower() != "general":
        c_hub, _cr, c_fm = _resolve_project_repo(memory_root, caller_project.strip(), repo_override)
        eff_caller_ent = str(c_fm.get("entity", eff_caller_ent or "Default_Entity")).strip()

    src_ent = str(matched_rec.get("source_entity") or "shared").strip()
    if (
        eff_caller_ent
        and eff_caller_ent.lower() != "shared"
        and src_ent.lower() != "shared"
        and eff_caller_ent.lower() != src_ent.lower()
        and not user_confirmed
    ):
        return {
            "status": "FAIL",
            "code": "LINEAGE_ENTITY_CLEARANCE_REQUIRED",
            "principle_id": matched_rec.get("principle_id"),
            "lineage_id": matched_rec.get("lineage_id"),
            "caller_entity": eff_caller_ent,
            "detail": (
                f"`{matched_rec.get('principle_id')}` (`{matched_rec.get('lineage_id')}`) originated outside "
                f"`entity: {eff_caller_ent}` (`[LINEAGE_CROSS_ENTITY_REDACTED]`). Pass `--user-confirmed` "
                "only when the human operator explicitly authorizes cross-entity provenance inspection."
            ),
        }

    return {
        "status": "PASS",
        "query": q_clean,
        "record": matched_rec,
    }



def reinforce_project_lesson(
    memory_root: Path,
    project_name: str,
    lesson_id: str,
    subsystem: str = "",
    must_keep: str = "",
    retired_bloat: str = "",
    files: list[str] | None = None,
    receipt: str = "",
    repo_override: Path | None = None,
    scope: str = "",
) -> dict[str, Any]:
    """
    Option 4D (`--reinforce-lesson <LL-ID>`):
      - Reinforces an existing `TIER0`–`TIER4` lesson when a recurring anti-pattern or variant is fixed.
      - Rejects `TIER5` retired lessons (`CANNOT_REINFORCE_RETIRED_TIER5`).
      - Upserts 1 normalized row per subsystem in `SUBSYSTEM-INVARIANTS`, increments `regression_near_misses`
        in `.cache/hit_telemetry.json` (`Issue 3C` Signal 2), resolves preflight receipts, and advances
        `checkpoint_lessons_digest` withoutTouching `0444` `Archive/` files.
    """
    memory_root = memory_root.resolve()
    scope_norm, scope_err = _normalize_memory_scope(scope)
    if scope_err:
        return {"status": "FAIL", "code": "INVALID_MEMORY_SCOPE", "project": project_name, "detail": scope_err}
    hub_path, mounted_repo, fm, _st = resolve_project_repo_state(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    ll_path = hub_path.parent / f"{canonical_proj}_Lessons_Learned.md"
    p_books = _iter_project_lesson_files(hub_path.parent, canonical_proj)
    if not ll_path.is_file():
        return {"status": "FAIL", "code": "MISSING_LESSONS_LEARNED_FILE", "detail": f"Missing {ll_path}"}

    lid = lesson_id.strip()
    all_secs: list[dict[str, Any]] = []
    for mp_f in p_books["main"]:
        all_secs.extend(_parse_lesson_sections(mp_f.read_text(encoding="utf-8", errors="ignore"), default_tier="TIER2")[1])
    for ap_f in p_books["archive"]:
        all_secs.extend(_parse_lesson_sections(ap_f.read_text(encoding="utf-8", errors="ignore"), default_tier="TIER3")[1])
    matched = next((s for s in all_secs if s["id"].lower() == lid.lower()), None)
    if matched is None:
        return {"status": "FAIL", "code": "LESSON_NOT_FOUND", "project": canonical_proj, "detail": f"Lesson `{lid}` not found."}
    if matched["tier"] == "TIER5":
        return {
            "status": "FAIL",
            "code": "CANNOT_REINFORCE_RETIRED_TIER5",
            "project": canonical_proj,
            "lesson_id": matched["id"],
            "detail": f"Lesson `{matched['id']}` is retired (`TIER5`) and cannot be reinforced; log a new active lesson via `--add-lesson`.",
        }
    if not (must_keep.strip() or retired_bloat.strip()):
        return {
            "status": "FAIL",
            "code": "REINFORCE_GUARDRAIL_REQUIRED",
            "project": canonical_proj,
            "detail": "`--reinforce-lesson` requires `--retired-bloat` and/or `--must-keep` describing the newly caught variant.",
        }

    try:
        anchor_val, verified_files = _validate_and_format_lesson_anchor(
            memory_root, hub_path, mounted_repo, fm, files, "", receipt
        )
    except ValueError as exc:
        code_str = str(exc).split(":", 1)[0].strip() if ":" in str(exc) else "INVALID_LESSON_FILE"
        return {"status": "FAIL", "code": code_str, "project": canonical_proj, "detail": str(exc)}

    eff_scope = scope_norm or str(matched.get("scope", ""))
    l_txt = ll_path.read_text(encoding="utf-8")
    inv_block = extract_marker_block(l_txt, "SUBSYSTEM-INVARIANTS")
    sub_label = subsystem.strip() or ", ".join(verified_files) or canonical_proj
    if inv_block:
        updated_inv = _upsert_subsystem_invariant_row(
            inv_block,
            sub_label,
            must_keep,
            retired_bloat,
            anchor_val,
            matched["id"],
            scope=eff_scope,
        )
        l_txt = replace_marker_block(l_txt, "SUBSYSTEM-INVARIANTS", updated_inv)
    l_txt = update_frontmatter_fields(l_txt, {"last_synced": today_iso()})
    atomic_write_text(ll_path, l_txt)

    hit_data = _load_hit_telemetry(memory_root)
    proj_hits = hit_data.setdefault(canonical_proj, {})
    h_entry = proj_hits.setdefault(matched["id"], {"drilldown_count": 0, "drilldown_dates": [], "regression_near_misses": 0})
    h_entry["regression_near_misses"] = int(h_entry.get("regression_near_misses", 0)) + 1
    _save_hit_telemetry(memory_root, hit_data)
    _resolve_preflight_receipts(memory_root, canonical_proj, verified_files or None)
    ent_rl = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
    sync_directory_trees(memory_root, entity_filter=ent_rl)

    promo_sigs = _evaluate_promotion_signals(matched["tier"], verified_files, h_entry)
    return {
        "status": "PASS",
        "project": canonical_proj,
        "lesson_id": matched["id"],
        "tier": matched["tier"],
        "scope": eff_scope,
        "regression_near_misses": h_entry["regression_near_misses"],
        "promotion_signals": promo_sigs,
    }


def add_project_playbook(
    memory_root: Path,
    project_name: str,
    trigger: str,
    steps: str,
    verification_gate: str,
    playbook_id: str = "",
    title: str = "",
    anchor: str = "",
    files: list[str] | None = None,
    receipt: str = "",
    tier: str = "TIER2",
    force_new: bool = False,
    repo_override: Path | None = None,
    scope: str = "",
) -> dict[str, Any]:
    """
    Option #5B (`--add-playbook`):
      - Writes a portable procedural workflow (`Trigger -> Ordered Execution Procedure -> Verification Gate`)
        to `Projects/<Project>/<Project>_Playbooks.md` (`authoritative: false`, `0` Turn-1 token overhead).
      - Enforces `#3-Lite` near-duplicate consolidation (`Cosine >= 0.72` -> `--update-playbook <PB-ID>`).
      - Indexes the playbook as a 1-line `[PLAYBOOK]` radar capsule in `<Entity>_memory_index.json` so companion
        projects in the same `entity:` ecosystem automatically inherit it via `Option #1`.
    """
    memory_root = memory_root.resolve()
    tier_norm = tier.strip().upper() if tier else "TIER2"
    if tier_norm not in VALID_MEMORY_TIERS:
        raise ValueError(f"Invalid memory tier `{tier}` (must be one of {VALID_MEMORY_TIERS}).")
    scope_norm, scope_err = _normalize_memory_scope(scope)
    if scope_err:
        return {"status": "FAIL", "code": "INVALID_MEMORY_SCOPE", "project": project_name, "detail": scope_err}

    hub_path, mounted_repo, fm, _stage = resolve_project_repo_state(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    pb_path = _ensure_playbooks_file(hub_path.parent, fm, memory_root)

    try:
        anchor_val, verified_files = _validate_and_format_lesson_anchor(
            memory_root, hub_path, mounted_repo, fm, files, anchor, receipt
        )
        max_w_trig, max_w_steps, max_w_gate = MEMORY_SCORING_CONFIG.get("playbook_field_max_words", (100, 180, 120))
        clean_trig = _scrub_lesson_fluff(trigger, max_words=int(max_w_trig), field_name="trigger")
        clean_steps = _scrub_lesson_fluff(steps, max_words=int(max_w_steps), field_name="steps")
        clean_gate = _scrub_lesson_fluff(verification_gate, max_words=int(max_w_gate), field_name="verification-gate")
    except ValueError as exc:
        code_str = str(exc).split(":", 1)[0].strip() if ":" in str(exc) else "INVALID_PLAYBOOK_INPUT"
        return {"status": "FAIL", "code": code_str, "project": canonical_proj, "detail": str(exc)}

    text = pb_path.read_text(encoding="utf-8")
    timestamp = today_iso()

    if not force_new:
        _, existing_pb_secs, _ = _parse_lesson_sections(text, default_tier="TIER2")
        dedup_gate = float(MEMORY_SCORING_CONFIG.get("near_duplicate_cosine_gate", 0.72))
        dup_pb, dup_sim = _check_near_duplicate_entry(
            f"{clean_trig} {clean_steps} {clean_gate}",
            existing_pb_secs,
            threshold=dedup_gate,
        )
        if dup_pb is not None:
            return {
                "status": "FAIL",
                "code": "NEAR_DUPLICATE_PLAYBOOK_DETECTED",
                "project": canonical_proj,
                "matched_playbook_id": dup_pb["id"],
                "matched_tier": dup_pb["tier"],
                "cosine_similarity": round(dup_sim, 3),
                "detail": (
                    f"Candidate playbook closely matches existing `{dup_pb['id']}` (`{dup_pb['tier']}`, "
                    f"`cosine={dup_sim:.2f} >= {dedup_gate:.2f}`). Update it in place via "
                    f"`--update-playbook {dup_pb['id']} --steps \"...\" --verification-gate \"...\"` "
                    "or pass `--force-new` if this is a genuinely distinct workflow."
                ),
            }

    pbid = playbook_id.strip().upper()
    if pbid and not pbid.startswith("PB-"):
        pbid = f"PB-{pbid}"
    if not pbid:
        existing_ids = re.findall(r"\b(PB-(?:[A-Z0-9]+-)?\d+)\b", text)
        if existing_ids:
            max_num = 0
            prefix = "PB-"
            width = 2
            for eid in existing_ids:
                m_id = re.match(r"^(PB-(?:[A-Z0-9]+-)?)(\d+)$", eid)
                if m_id:
                    cand_num = int(m_id.group(2))
                    if cand_num >= max_num:
                        max_num = cand_num
                        prefix = m_id.group(1)
                        width = max(width, len(m_id.group(2)))
            pbid = f"{prefix}{max_num + 1:0{width}d}" if max_num > 0 else f"PB-{len(existing_ids) + 1:02d}"
        else:
            pbid = "PB-01"

    lines = text.splitlines()
    table_end_idx: int | None = None
    for idx, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("|") and ("PB-" in s or "Trigger" in s or ":---" in s):
            table_end_idx = idx + 1
    if table_end_idx is not None and f"| `{pbid}`" not in text:
        new_row = (
            f"| `{pbid}` | `{tier_norm}` | `{timestamp}` | "
            f"{_truncate_markdown_safe(clean_trig, 110)} | "
            f"{_truncate_markdown_safe(clean_gate, 120)} | {anchor_val} |"
        )
        lines.insert(table_end_idx, new_row)
        text = "\n".join(lines) + "\n"

    heading_title = _truncate_markdown_safe(title.strip(), 110) if title.strip() else _truncate_markdown_safe(clean_trig, 110)
    scope_line = f"- **Scope:** `{scope_norm}`\n" if scope_norm else ""
    sec_block = (
        f"\n### `{pbid}` [{tier_norm}] — {heading_title} (`{timestamp}`)\n"
        f"{scope_line}"
        f"- **Trigger / Task Pattern:** {clean_trig}\n"
        f"- **Ordered Execution Procedure:** {clean_steps}\n"
        f"- **Verification Gate:** {clean_gate} ({anchor_val}).\n"
    )
    text = update_frontmatter_fields(text.rstrip() + "\n" + sec_block, {"last_synced": timestamp})
    atomic_write_text(pb_path, text)

    _resolve_preflight_receipts(memory_root, canonical_proj, verified_files or None)
    try:
        ent_pb = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
        sync_directory_trees(memory_root, entity_filter=ent_pb)
    except Exception:
        pass
    pb_advisories = find_bare_numeric_shorthands(
        f"{title}\n{clean_trig}\n{clean_steps}\n{clean_gate}",
        check_hardware_profiles=True,
    )

    return {
        "status": "PASS",
        "project": canonical_proj,
        "entity": str(fm.get("entity", "Default_Entity")),
        "playbooks_file": str(pb_path),
        "playbook_id": pbid,
        "tier": tier_norm,
        "scope": scope_norm,
        "advisories": pb_advisories,
        "last_synced": timestamp,
    }


def update_project_playbook(
    memory_root: Path,
    project_name: str,
    playbook_id: str,
    trigger: str = "",
    steps: str = "",
    verification_gate: str = "",
    anchor: str = "",
    files: list[str] | None = None,
    receipt: str = "",
    tier: str = "",
    repo_override: Path | None = None,
    scope: str = "",
) -> dict[str, Any]:
    """
    Option #5B + #3-Lite (`--update-playbook <PB-ID>`):
    Updates an existing `PB-xx` procedural playbook in `<Project>_Playbooks.md` in place without
    duplicating sections, increments activity telemetry, and refreshes the entity memory index.
    """
    memory_root = memory_root.resolve()
    scope_norm, scope_err = _normalize_memory_scope(scope)
    if scope_err:
        return {"status": "FAIL", "code": "INVALID_MEMORY_SCOPE", "project": project_name, "detail": scope_err}
    hub_path, mounted_repo, fm, _stage = resolve_project_repo_state(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    pb_path = hub_path.parent / f"{canonical_proj}_Playbooks.md"
    if not pb_path.is_file():
        return {"status": "FAIL", "code": "PLAYBOOK_NOT_FOUND", "project": canonical_proj, "detail": f"Missing {pb_path.name}."}

    pbid = playbook_id.strip().upper()
    if pbid and not pbid.startswith("PB-"):
        pbid = f"PB-{pbid}"

    text = pb_path.read_text(encoding="utf-8")
    prefix_t, pb_secs, suffix_t = _parse_lesson_sections(text, default_tier="TIER2")
    matched = next((s for s in pb_secs if s["id"].upper() == pbid), None)
    if matched is None:
        return {
            "status": "FAIL",
            "code": "PLAYBOOK_NOT_FOUND",
            "project": canonical_proj,
            "playbook_id": pbid,
            "detail": f"Playbook `{pbid}` not found in `{pb_path.name}`.",
        }

    cur_trig = ""
    cur_steps = ""
    cur_gate = ""
    for bln in matched["body_lines"]:
        sb = bln.strip()
        if sb.startswith("- **Trigger"):
            cur_trig = re.sub(r"^-\s*\*\*[^*]+\*\*:?\s*", "", sb).strip()
        elif sb.startswith("- **Ordered Execution"):
            cur_steps = re.sub(r"^-\s*\*\*[^*]+\*\*:?\s*", "", sb).strip()
        elif sb.startswith("- **Verification Gate"):
            cur_gate = re.sub(r"^-\s*\*\*[^*]+\*\*:?\s*", "", sb).strip()
            cur_gate = re.sub(r"\s*\(\[`?[^)]+\)\.?\s*$", "", cur_gate).strip()

    try:
        anchor_val, verified_files = _validate_and_format_lesson_anchor(
            memory_root, hub_path, mounted_repo, fm, files, anchor, receipt
        )
        max_w_trig, max_w_steps, max_w_gate = MEMORY_SCORING_CONFIG.get("playbook_field_max_words", (100, 180, 120))
        new_trig = _scrub_lesson_fluff(trigger, max_words=int(max_w_trig), field_name="trigger") if trigger.strip() else cur_trig
        new_steps = _scrub_lesson_fluff(steps, max_words=int(max_w_steps), field_name="steps") if steps.strip() else cur_steps
        new_gate = (
            _scrub_lesson_fluff(verification_gate, max_words=int(max_w_gate), field_name="verification-gate")
            if verification_gate.strip()
            else cur_gate
        )
    except ValueError as exc:
        code_str = str(exc).split(":", 1)[0].strip() if ":" in str(exc) else "INVALID_PLAYBOOK_INPUT"
        return {"status": "FAIL", "code": code_str, "project": canonical_proj, "detail": str(exc)}

    timestamp = today_iso()
    new_tier = tier.strip().upper() if tier.strip() else matched["tier"]
    if new_tier not in VALID_MEMORY_TIERS:
        return {"status": "FAIL", "code": "INVALID_TIER", "project": canonical_proj, "detail": f"Invalid tier `{tier}`."}

    eff_scope = scope_norm or str(matched.get("scope", ""))
    matched["tier"] = new_tier
    matched["scope"] = eff_scope
    matched["title"] = f"{_truncate_markdown_safe(new_trig, 110)} (`{timestamp}`)"
    matched["heading"] = _format_lesson_heading(matched["id"], new_tier, matched["title"])
    new_body_lines: list[str] = []
    if eff_scope:
        new_body_lines.append(f"- **Scope:** `{eff_scope}`")
    new_body_lines.extend([
        f"- **Trigger / Task Pattern:** {new_trig}",
        f"- **Ordered Execution Procedure:** {new_steps}",
        f"- **Verification Gate:** {new_gate} ({anchor_val}).",
    ])
    matched["body_lines"] = new_body_lines

    # Update summary row in prefix_t
    pbid_esc = re.escape(matched["id"])
    row_re = re.compile(rf"^\|\s*(?:\*\*)?`?{pbid_esc}`?(?:\*\*)?\b")
    upd_pref_lines: list[str] = []
    for pln in prefix_t.splitlines():
        if row_re.match(pln.strip()):
            pln = (
                f"| `{matched['id']}` | `{new_tier}` | `{timestamp}` | "
                f"{_truncate_markdown_safe(new_trig, 110)} | "
                f"{_truncate_markdown_safe(new_gate, 120)} | {anchor_val} |"
            )
        upd_pref_lines.append(pln)
    new_prefix = "\n".join(upd_pref_lines) + "\n\n"

    rendered = _render_lesson_file(new_prefix, pb_secs, suffix_t)
    rendered = update_frontmatter_fields(rendered, {"last_synced": timestamp})
    atomic_write_text(pb_path, rendered)

    hit_data = _load_hit_telemetry(memory_root)
    proj_hits = hit_data.setdefault(canonical_proj, {})
    h_entry = proj_hits.setdefault(matched["id"], {"drilldown_count": 0, "drilldown_dates": [], "regression_near_misses": 0})
    h_entry["regression_near_misses"] = int(h_entry.get("regression_near_misses", 0)) + 1
    _save_hit_telemetry(memory_root, hit_data)
    _resolve_preflight_receipts(memory_root, canonical_proj, verified_files or None)
    try:
        ent_pb = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
        sync_directory_trees(memory_root, entity_filter=ent_pb)
    except Exception:
        pass

    return {
        "status": "PASS",
        "project": canonical_proj,
        "playbook_id": matched["id"],
        "tier": new_tier,
        "scope": eff_scope,
        "playbooks_file": str(pb_path),
        "regression_near_misses": h_entry["regression_near_misses"],
        "last_synced": timestamp,
    }


def _sync_quick_lookup_table_tier(text: str, lesson_id: str, target_tier: str) -> str:
    """Synchronize or prune (when `TIER5`) a lesson's 1-line summary row in `<Project>_Lessons_Learned.md`."""
    lid_esc = re.escape(lesson_id)
    row_re = re.compile(rf"^\|\s*(?:\*\*)?`?{lid_esc}`?(?:\*\*)?\b")
    out_lines: list[str] = []
    in_inv = False
    for ln in text.splitlines():
        s = ln.strip()
        if "<!-- SUBSYSTEM-INVARIANTS:START -->" in s:
            in_inv = True
        elif "<!-- SUBSYSTEM-INVARIANTS:END -->" in s:
            in_inv = False
        if not in_inv and row_re.match(s):
            if target_tier == "TIER5":
                continue
            if re.search(r"\(`?TIER[0-5]`?\)", ln):
                ln = re.sub(r"\(`?TIER[0-5]`?\)", f"(`{target_tier}`)", ln, count=1)
        out_lines.append(ln)
    return "\n".join(out_lines) + ("\n" if text.endswith("\n") else "")


def _collect_protected_governance_files(memory_root: Path) -> list[Path]:
    """Return sorted Protected Memory Governance Surfaces (`AGENTS.md`, `Decision_Profile.md`, `Standards_and_Specs/*.md`)."""
    protected: list[Path] = []
    agents_p = memory_root / "AGENTS.md"
    if agents_p.is_file():
        protected.append(agents_p)
    prof_p = memory_root / "Profile" / "Decision_Profile.md"
    if prof_p.is_file():
        protected.append(prof_p)
    stds_dir = memory_root / "Standards_and_Specs"
    if stds_dir.is_dir():
        with os.scandir(stds_dir) as st_it:
            md_names = sorted(e.name for e in st_it if e.is_file() and e.name.endswith(".md"))
        for m_name in md_names:
            protected.append(stds_dir / m_name)
    return protected


def _compute_invariant_row_hashes(inv_block: str) -> list[str]:
    """Compute sorted SHA-256 digests of normalized table/bullet rows inside `SUBSYSTEM-INVARIANTS`."""
    hashes: set[str] = set()
    for ln in (inv_block or "").splitlines():
        s = re.sub(r"\s+", " ", ln.strip())
        if not s or re.match(r"^\|\s*[-:|\s]+\|$", s) or ("Subsystem" in s and "Must-Keep" in s):
            continue
        if s.startswith(("|", "- ", "### ")):
            hashes.add(hashlib.sha256(s.encode("utf-8")).hexdigest()[:16])
    return sorted(hashes)


def _compute_governance_state_snapshot(memory_root: Path) -> dict[str, Any]:
    """Snapshot SHA-256 digests of all protected governance files and `SUBSYSTEM-INVARIANTS` rows."""
    memory_root = memory_root.resolve()
    protected_map: dict[str, str] = {}
    for pfile in _collect_protected_governance_files(memory_root):
        rel = pfile.relative_to(memory_root).as_posix()
        protected_map[rel] = hashlib.sha256(pfile.read_bytes()).hexdigest()

    proj_inv_map: dict[str, dict[str, Any]] = {}
    projects_dir = memory_root / "Projects"
    if projects_dir.is_dir():
        for ll_f in sorted(projects_dir.glob("*/*_Lessons_Learned.md")):
            proj = ll_f.parent.name
            if ll_f.name != f"{proj}_Lessons_Learned.md":
                continue
            inv_b = extract_marker_block(ll_f.read_text(encoding="utf-8", errors="ignore"), "SUBSYSTEM-INVARIANTS")
            row_hashes = _compute_invariant_row_hashes(inv_b)
            proj_inv_map[proj] = {
                "block_sha256": hashlib.sha256((inv_b or "").strip().encode("utf-8")).hexdigest(),
                "row_hashes": row_hashes,
            }
    return {
        "protected_files": protected_map,
        "project_invariants": proj_inv_map,
        "retired_tier5_hashes": _compute_retired_tier5_hashes(memory_root),
    }


def _compute_seal_root_digest(
    protected_files: dict[str, str],
    project_invariants: dict[str, Any],
    latest_audit_sha: str,
    retired_tier5_hashes: dict[str, list[str]] | None = None,
) -> str:
    base_dict: dict[str, Any] = {
        "protected_files": protected_files,
        "project_invariants": {k: v.get("row_hashes", []) for k, v in sorted(project_invariants.items())},
        "latest_audit_entry_sha256": latest_audit_sha,
    }
    if retired_tier5_hashes is not None:
        base_dict["retired_tier5_hashes"] = {k: sorted(v) for k, v in sorted(retired_tier5_hashes.items())}
    payload = json.dumps(base_dict, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _enforce_governance_tty_gate(
    memory_root: Path,
    action_label: str,
    remote_turnkey: str = "",
    *,
    defer_turnkey_burn: bool = False,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Enforce `tty_turnkey` / `--remote-turnkey` protection on privileged memory governance actions."""
    pol_info = homunculus_paths.resolve_sudo_policy(HOMUNCULUS_ROOT, target_root=memory_root)
    try:
        tk_receipt = homunculus_paths._require_interactive_tty_if_needed(
            HOMUNCULUS_ROOT,
            pol_info,
            action_label,
            remote_turnkey=remote_turnkey,
            target_root=memory_root,
            defer_turnkey_burn=defer_turnkey_burn,
        )
        return None, tk_receipt
    except homunculus_paths.KernelPrivilegeError as exc:
        return {
            "status": "FAIL",
            "code": exc.code,
            "policy": pol_info.get("policy"),
            "policy_source": pol_info.get("source"),
            "detail": exc.detail,
        }, None


def set_memory_rules_lock_state(
    memory_root: Path,
    lock: bool,
    remote_turnkey: str = "",
    _skip_tty_check: bool = False,
) -> dict[str, Any]:
    """Toggle `0444` read-only OS protection across Protected Memory Rule Surfaces + seal/audit files."""
    memory_root = memory_root.resolve()
    tk_receipt: dict[str, Any] | None = None
    if not lock and not _skip_tty_check:
        tty_err, tk_receipt = _enforce_governance_tty_gate(memory_root, "--unlock-memory-rules", remote_turnkey=remote_turnkey)
        if tty_err is not None:
            return tty_err
    targets = _collect_protected_governance_files(memory_root)
    seal_file = memory_root / "Directory" / "governance_seal.json"
    log_file = memory_root / "Directory" / "governance_audit_log.jsonl"
    for extra in (seal_file, log_file):
        if extra.is_file():
            targets.append(extra)
    projects_dir = memory_root / "Projects"
    if projects_dir.is_dir():
        for p_dir_it in sorted(p for p in projects_dir.iterdir() if p.is_dir()):
            targets.extend(_iter_project_lesson_files(p_dir_it, p_dir_it.name)["archive"])
    targets.extend(_iter_principles_files(memory_root)["archive"])
    targets.extend(_iter_host_runtime_files(memory_root)["archive"])

    mode = 0o444 if lock else 0o644
    updated: list[str] = []
    if seal_file.is_file():
        try:
            seal_file.chmod(0o644)
            s_obj = json.loads(seal_file.read_text(encoding="utf-8"))
            if bool(s_obj.get("locked")) != lock:
                s_obj["locked"] = lock
                seal_file.write_text(json.dumps(s_obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        except Exception:
            pass
    for t in targets:
        try:
            t.chmod(mode)
            updated.append(t.relative_to(memory_root).as_posix())
        except OSError:
            continue
    return {
        "status": "PASS",
        "locked": lock,
        "mode_octal": oct(mode),
        "files_updated": len(updated),
        "files": updated,
        **({"turnkey_receipt": tk_receipt} if tk_receipt else {}),
    }


def _append_governance_audit_entry(
    memory_root: Path,
    event_type: str,
    target: str,
    reason: str,
    details: dict[str, Any] | None = None,
    *,
    update_existing_seal: bool = True,
) -> str:
    """Append a hash-chained JSONL entry to `Directory/governance_audit_log.jsonl` and return `entry_sha256`."""
    memory_root = memory_root.resolve()
    dir_root = memory_root / "Directory"
    dir_root.mkdir(parents=True, exist_ok=True)
    log_file = dir_root / "governance_audit_log.jsonl"
    seal_file = dir_root / "governance_seal.json"
    was_locked = False
    if log_file.is_file():
        was_locked = (log_file.stat().st_mode & 0o222) == 0
        if was_locked:
            log_file.chmod(0o644)

    prev_sha = "GENESIS"
    if log_file.is_file():
        lines = [ln.strip() for ln in log_file.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
        if lines:
            try:
                prev_sha = str(json.loads(lines[-1]).get("entry_sha256", "GENESIS"))
            except Exception:
                prev_sha = "CORRUPT_PREV"

    record_core = {
        "date": today_iso(),
        "details": details or {},
        "event_type": event_type,
        "prev_entry_sha256": prev_sha,
        "reason": reason.strip(),
        "target": target,
    }
    entry_sha = hashlib.sha256(json.dumps(record_core, sort_keys=True).encode("utf-8")).hexdigest()
    full_record = {**record_core, "entry_sha256": entry_sha}
    with log_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(full_record, sort_keys=True) + "\n")

    # If governance_seal.json already exists, refresh its latest_audit_entry_sha256 & seal_root_sha256 if signing authority permits
    if update_existing_seal and seal_file.is_file():
        seal_locked = (seal_file.stat().st_mode & 0o222) == 0
        try:
            s_obj = json.loads(seal_file.read_text(encoding="utf-8"))
            existing_inline_sig = str(s_obj.get("ssh_signature", "")).strip()
            has_signed_meta = "ssh_signed" in s_obj
            was_ssh_signed = bool(existing_inline_sig) or bool(s_obj.get("ssh_signed", False))
            in_masked_sandbox = (
                os.environ.get("HOMUNCULUS_SANDBOX_ACTIVE", "").strip() == "1"
                or os.environ.get("AGY_SANDBOX_ACTIVE", "").strip() == "1"
            )
            pol_info = homunculus_paths.resolve_sudo_policy(HOMUNCULUS_ROOT, target_root=memory_root)
            seal_mode = str(pol_info.get("seal_signing", "off")).strip().lower()
            if seal_mode == "off" and (was_ssh_signed or (in_masked_sandbox and not has_signed_meta)):
                if was_locked and log_file.is_file():
                    log_file.chmod(0o444)
                return entry_sha

            s_obj["latest_audit_entry_sha256"] = entry_sha
            t5_arg: dict[str, list[str]] | None = None
            if "retired_tier5_hashes" in s_obj or event_type == "LESSON_TIER_GOVERNANCE":
                live_t5 = _compute_retired_tier5_hashes(memory_root)
                prev_t5 = s_obj.get("retired_tier5_hashes", {}) or {}
                merged_t5: dict[str, list[str]] = {}
                for pk in sorted(set(prev_t5.keys()) | set(live_t5.keys())):
                    merged_t5[pk] = sorted(set(prev_t5.get(pk, [])) | set(live_t5.get(pk, [])))
                s_obj["retired_tier5_hashes"] = merged_t5
                t5_arg = merged_t5
            s_obj["seal_root_sha256"] = _compute_seal_root_digest(
                s_obj.get("protected_files", {}),
                s_obj.get("project_invariants", {}),
                entry_sha,
                retired_tier5_hashes=t5_arg,
            )
            s_obj.pop("ssh_signature", None)
            sig_meta = homunculus_paths.sign_seal_document(
                seal_file,
                homunculus_paths.canonical_governance_seal_signing_bytes(s_obj),
                namespace=homunculus_paths.GOVERNANCE_SEAL_SIGN_NAMESPACE,
                policy_info=pol_info,
            )
            if was_ssh_signed and not sig_meta.get("signed"):
                if was_locked and log_file.is_file():
                    log_file.chmod(0o444)
                return entry_sha
            if sig_meta.get("signed"):
                s_obj["ssh_signed"] = True
            if sig_meta.get("inline_signature"):
                s_obj["ssh_signature"] = sig_meta["inline_signature"]
            if seal_locked:
                seal_file.chmod(0o644)
            atomic_write_text(seal_file, json.dumps(s_obj, indent=2, sort_keys=True) + "\n")
            if seal_locked or bool(s_obj.get("locked")):
                seal_file.chmod(0o444)
                log_file.chmod(0o444)
        except homunculus_paths.KernelPrivilegeError:
            if seal_locked and seal_file.is_file():
                seal_file.chmod(0o444)
            if was_locked and log_file.is_file():
                log_file.chmod(0o444)
            raise
        except Exception:
            if seal_locked and seal_file.is_file():
                seal_file.chmod(0o444)
            if was_locked and log_file.is_file():
                log_file.chmod(0o444)
    elif was_locked:
        log_file.chmod(0o444)
    return entry_sha


def seal_memory_governance(
    memory_root: Path,
    reason: str,
    user_confirmed: bool = False,
    lock_after: bool = True,
    remote_turnkey: str = "",
) -> dict[str, Any]:
    """
    Create or refresh `Directory/governance_seal.json` after an approved Memory Governance Event (`Rules 6 & 7`).
    Requires `--user-confirmed` and a non-empty `--reason`, enforces `tty_turnkey` when active,
    appends to hash-chained `governance_audit_log.jsonl`, and locks Protected Governance Surfaces (`0444`).
    """
    memory_root = memory_root.resolve()
    if not user_confirmed or not reason.strip():
        return {
            "status": "FAIL",
            "code": "GOVERNANCE_EVENT_REQUIRED",
            "detail": (
                "Sealing memory governance requires an explicit Governing Event with both "
                "`--user-confirmed` and a non-empty `--reason \"<Approved rationale>\"`."
            ),
        }
    tty_err, tk_receipt = _enforce_governance_tty_gate(
        memory_root,
        "--seal-governance",
        remote_turnkey=remote_turnkey,
        defer_turnkey_burn=True,
    )
    if tty_err is not None:
        return tty_err
    pol_info = homunculus_paths.resolve_sudo_policy(HOMUNCULUS_ROOT, target_root=memory_root)
    if pol_info.get("seal_signing") == "required":
        try:
            homunculus_paths._validate_and_parse_ssh_pubkey_file(pol_info.get("signing_key_path", ""))
        except homunculus_paths.KernelPrivilegeError as exc:
            return {"status": "FAIL", "code": exc.code, "detail": exc.detail, "memory_root": str(memory_root)}
    dir_root = memory_root / "Directory"
    dir_root.mkdir(parents=True, exist_ok=True)
    seal_file = dir_root / "governance_seal.json"
    was_seal_locked = seal_file.is_file() and (seal_file.stat().st_mode & 0o222) == 0
    if was_seal_locked:
        seal_file.chmod(0o644)

    snap = _compute_governance_state_snapshot(memory_root)
    # Defer seal_file signature/write until final seal_obj is assembled below
    audit_sha = _append_governance_audit_entry(
        memory_root,
        event_type="GOVERNANCE_SEAL",
        target="Directory/governance_seal.json",
        reason=reason,
        details={"protected_file_count": len(snap["protected_files"]), "projects_sealed": len(snap["project_invariants"])},
        update_existing_seal=False,
    )
    seal_root = _compute_seal_root_digest(
        snap["protected_files"], snap["project_invariants"], audit_sha, retired_tier5_hashes=snap["retired_tier5_hashes"]
    )
    seal_obj = {
        "schema_version": "1.1",
        "last_sealed": today_iso(),
        "locked": bool(lock_after),
        "latest_audit_entry_sha256": audit_sha,
        "seal_root_sha256": seal_root,
        "required_files": sorted(snap["protected_files"].keys()),
        "protected_files": snap["protected_files"],
        "project_invariants": snap["project_invariants"],
        "retired_tier5_hashes": snap["retired_tier5_hashes"],
    }
    try:
        sig_meta = homunculus_paths.sign_seal_document(
            seal_file,
            homunculus_paths.canonical_governance_seal_signing_bytes(seal_obj),
            namespace=homunculus_paths.GOVERNANCE_SEAL_SIGN_NAMESPACE,
            policy_info=pol_info,
        )
    except homunculus_paths.KernelPrivilegeError as exc:
        if was_seal_locked and seal_file.is_file():
            seal_file.chmod(0o444)
        return {"status": "FAIL", "code": exc.code, "detail": exc.detail, "memory_root": str(memory_root)}
    if tk_receipt and tk_receipt.get("deferred_burn"):
        tk_receipt = homunculus_paths._consume_remote_turnkey(remote_turnkey, HOMUNCULUS_ROOT, "--seal-governance", pol_info)
    seal_obj["ssh_signed"] = bool(sig_meta.get("signed"))
    if sig_meta.get("inline_signature"):
        seal_obj["ssh_signature"] = sig_meta["inline_signature"]
    if seal_file.is_file() and (seal_file.stat().st_mode & 0o222) == 0:
        seal_file.chmod(0o644)
    atomic_write_text(seal_file, json.dumps(seal_obj, indent=2, sort_keys=True) + "\n")
    lock_res = set_memory_rules_lock_state(memory_root, lock=lock_after, _skip_tty_check=True)
    return {
        "status": "PASS",
        "seal_file": str(seal_file),
        "seal_root_sha256": seal_root,
        "latest_audit_entry_sha256": audit_sha,
        "protected_files_sealed": len(snap["protected_files"]),
        "projects_invariants_sealed": len(snap["project_invariants"]),
        "locked": lock_after,
        "files_locked": lock_res["files_updated"],
        "ssh_signed": bool(sig_meta.get("signed")),
        "signature_storage": sig_meta.get("storage", "none"),
        **({"turnkey_receipt": tk_receipt} if tk_receipt else {}),
    }


_GOV_SEAL_MEM_CACHE: dict[tuple[Any, ...], list[dict[str, Any]]] = {}


def _build_gov_seal_cache_key(memory_root: Path) -> tuple[Any, ...]:
    """Compute a fast linearizable stat+SHA16+mode state key across all governance-watched files."""
    seal_file = memory_root / "Directory" / "governance_seal.json"
    log_file = memory_root / "Directory" / "governance_audit_log.jsonl"
    watched: list[Path] = [seal_file, log_file, *_collect_protected_governance_files(memory_root)]
    projects_dir = memory_root / "Projects"
    if projects_dir.is_dir():
        with os.scandir(projects_dir) as p_it:
            proj_dirs = sorted((e for e in p_it if e.is_dir()), key=lambda e: e.name)
        for p_de in proj_dirs:
            pd = Path(p_de.path)
            p_bk = _iter_project_lesson_files(pd, p_de.name)
            watched.extend(p_bk["main"] or [pd / f"{p_de.name}_Lessons_Learned.md"])
            watched.extend(p_bk["archive"] or [pd / "Archive" / f"{p_de.name}_Lessons_Archive.md"])
    p_sh = _iter_principles_files(memory_root)
    watched.extend(p_sh["active"] or [memory_root / "Principles" / "Engineering_Principles.md"])
    watched.extend(p_sh["archive"] or [memory_root / "Principles" / "Archive" / "Engineering_Principles_Archive.md"])
    hr_sh = _iter_host_runtime_files(memory_root)
    watched.extend(hr_sh["active"])
    watched.extend(hr_sh["archive"])
    items: list[tuple[str, int, str]] = []
    seen_p: set[str] = set()
    for p in watched:
        ps = os.path.abspath(os.fspath(p))
        if ps in seen_p:
            continue
        seen_p.add(ps)
        try:
            st = p.stat()
        except OSError:
            items.append((ps, -1, ""))
            continue
        st_mode = st.st_mode & 0o777
        prev_snap = _FILE_SNAPSHOT_MEMO.get(ps)
        if (
            prev_snap is not None
            and prev_snap[4]
            and prev_snap[0] == int(st.st_mtime_ns)
            and prev_snap[1] == int(getattr(st, "st_ctime_ns", st.st_mtime_ns))
            and prev_snap[2] == int(getattr(st, "st_ino", 0))
            and prev_snap[3] == int(st.st_size)
        ):
            b_sha16 = prev_snap[5]
        else:
            _nt, _nl, b_sha16, _fm = _get_cached_file_snapshot(p)
        items.append((ps, st_mode, b_sha16))
    sig_tok = homunculus_paths.get_seal_signing_state_token(HOMUNCULUS_ROOT, target_root=memory_root)
    return (os.path.abspath(os.fspath(memory_root)), tuple(items), sig_tok)


def verify_governance_seal(memory_root: Path) -> list[dict[str, Any]]:
    """Verify `Directory/governance_seal.json`, hash-chained `governance_audit_log.jsonl`, `0444` locks, and `SUBSYSTEM-INVARIANTS`."""
    memory_root = memory_root.resolve()
    cache_key = _build_gov_seal_cache_key(memory_root)
    cached_v = _GOV_SEAL_MEM_CACHE.get(cache_key)
    if cached_v is not None:
        return [dict(v) for v in cached_v]
    seal_file = memory_root / "Directory" / "governance_seal.json"
    log_file = memory_root / "Directory" / "governance_audit_log.jsonl"
    violations: list[dict[str, Any]] = []

    if not seal_file.is_file():
        if log_file.is_file():
            has_prior_seal_event = False
            for ln_lg in log_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                if "\"GOVERNANCE_SEAL\"" in ln_lg:
                    has_prior_seal_event = True
                    break
            if has_prior_seal_event:
                violations.append({
                    "code": "MEMORY_RULE_GOVERNANCE_BREACH",
                    "file": str(seal_file),
                    "line": 1,
                    "detail": "`Directory/governance_seal.json` is missing while `governance_audit_log.jsonl` records a prior `GOVERNANCE_SEAL` (seal deletion detected).",
                })
        if len(_GOV_SEAL_MEM_CACHE) > 64:
            _GOV_SEAL_MEM_CACHE.clear()
        _GOV_SEAL_MEM_CACHE[cache_key] = [dict(v) for v in violations]
        return violations

    try:
        seal_obj = json.loads(seal_file.read_text(encoding="utf-8"))
    except Exception as exc:
        return [{
            "code": "MEMORY_RULE_GOVERNANCE_BREACH",
            "file": str(seal_file),
            "line": 1,
            "detail": f"Corrupted `Directory/governance_seal.json`: {exc}",
        }]

    prot_files: dict[str, str] = seal_obj.get("protected_files", {})
    proj_invs: dict[str, Any] = seal_obj.get("project_invariants", {})
    expected_audit_sha = str(seal_obj.get("latest_audit_entry_sha256", ""))
    expected_root_sha = str(seal_obj.get("seal_root_sha256", ""))
    expect_locked = bool(seal_obj.get("locked", False))

    # 1. Verify seal_root_sha256 self-consistency against hand-edited seal files
    sealed_t5_raw = seal_obj.get("retired_tier5_hashes") if "retired_tier5_hashes" in seal_obj else None
    actual_root_sha = _compute_seal_root_digest(prot_files, proj_invs, expected_audit_sha, retired_tier5_hashes=sealed_t5_raw)
    if actual_root_sha != expected_root_sha:
        violations.append({
            "code": "MEMORY_RULE_GOVERNANCE_BREACH",
            "file": str(seal_file),
            "line": 1,
            "detail": "`governance_seal.json` internal `seal_root_sha256` mismatch (direct tampering with seal file detected).",
        })
    else:
        pol_info = homunculus_paths.resolve_sudo_policy(HOMUNCULUS_ROOT, target_root=memory_root)
        sig_ok, sig_detail = homunculus_paths.verify_seal_document_signature(
            seal_file,
            homunculus_paths.canonical_governance_seal_signing_bytes(seal_obj),
            inline_signature=str(seal_obj.get("ssh_signature", "")),
            namespace=homunculus_paths.GOVERNANCE_SEAL_SIGN_NAMESPACE,
            policy_info=pol_info,
        )
        if not sig_ok:
            violations.append({
                "code": "MEMORY_RULE_GOVERNANCE_BREACH",
                "file": str(seal_file),
                "line": 1,
                "detail": f"`governance_seal.json` invalid or missing SSH seal signature ({sig_detail}).",
            })

    # 2. Verify hash-chained governance_audit_log.jsonl integrity
    if not log_file.is_file():
        violations.append({
            "code": "MEMORY_RULE_GOVERNANCE_BREACH",
            "file": str(log_file),
            "line": 1,
            "detail": "Missing `Directory/governance_audit_log.jsonl` required by active `governance_seal.json`.",
        })
    else:
        raw_lines = [ln.strip() for ln in log_file.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
        running_prev = "GENESIS"
        last_sha = ""
        for l_idx, raw_ln in enumerate(raw_lines, start=1):
            try:
                rec = json.loads(raw_ln)
            except Exception:
                violations.append({
                    "code": "MEMORY_RULE_GOVERNANCE_BREACH",
                    "file": str(log_file),
                    "line": l_idx,
                    "detail": f"Malformed JSON entry in `governance_audit_log.jsonl#L{l_idx}`.",
                })
                break
            rec_prev = str(rec.get("prev_entry_sha256", ""))
            rec_sha = str(rec.get("entry_sha256", ""))
            core_check = {k: v for k, v in rec.items() if k != "entry_sha256"}
            recomputed = hashlib.sha256(json.dumps(core_check, sort_keys=True).encode("utf-8")).hexdigest()
            if rec_prev != running_prev or rec_sha != recomputed:
                violations.append({
                    "code": "MEMORY_RULE_GOVERNANCE_BREACH",
                    "file": str(log_file),
                    "line": l_idx,
                    "detail": f"Broken cryptographic hash chain in `governance_audit_log.jsonl#L{l_idx}`.",
                })
                break
            running_prev = rec_sha
            last_sha = rec_sha
        if not violations and last_sha != expected_audit_sha:
            violations.append({
                "code": "MEMORY_RULE_GOVERNANCE_BREACH",
                "file": str(log_file),
                "line": max(1, len(raw_lines)),
                "detail": "`governance_audit_log.jsonl` head SHA does not match `governance_seal.json` (`latest_audit_entry_sha256`).",
            })

    # 3. Verify every sealed rule/standard file (including Governance_and_Constraint_Architecture.md) + newly added unsealed files
    live_prot_paths = {p.relative_to(memory_root).as_posix(): p for p in _collect_protected_governance_files(memory_root)}
    for rel_p, sealed_sha in sorted(prot_files.items()):
        abs_p = memory_root / rel_p
        if not abs_p.is_file():
            violations.append({
                "code": "MEMORY_RULE_GOVERNANCE_BREACH",
                "file": str(abs_p),
                "line": 1,
                "detail": f"Protected governance file `{rel_p}` was deleted or moved without a Governing Event.",
            })
            continue
        live_sha = hashlib.sha256(abs_p.read_bytes()).hexdigest()
        if live_sha != sealed_sha:
            violations.append({
                "code": "MEMORY_RULE_GOVERNANCE_BREACH",
                "file": str(abs_p),
                "line": 1,
                "detail": (
                    f"Unsealed edit detected on protected governance surface `{rel_p}` "
                    "(halt, review with user, and run `--seal-governance --user-confirmed --reason ...`)."
                ),
            })
        if expect_locked and os.name != "nt" and (abs_p.stat().st_mode & 0o222) != 0:
            violations.append({
                "code": "UNLOCKED_GOVERNANCE_SURFACE",
                "file": str(abs_p),
                "line": 1,
                "detail": f"Protected governance surface `{rel_p}` is writable while seal is locked; run `--lock-memory-rules`.",
            })

    for rel_p, abs_p in sorted(live_prot_paths.items()):
        if rel_p not in prot_files:
            violations.append({
                "code": "MEMORY_RULE_GOVERNANCE_BREACH",
                "file": str(abs_p),
                "line": 1,
                "detail": f"Unsealed standard/rule file `{rel_p}` added to protected directory without `--seal-governance`.",
            })

    if expect_locked and os.name != "nt":
        for meta_f in (seal_file, log_file):
            if meta_f.is_file() and (meta_f.stat().st_mode & 0o222) != 0:
                violations.append({
                    "code": "UNLOCKED_GOVERNANCE_SURFACE",
                    "file": str(meta_f),
                    "line": 1,
                    "detail": f"`{meta_f.name}` is writable while seal is locked; run `--lock-memory-rules`.",
                })

    # 4. Verify monotonic preservation of sealed `SUBSYSTEM-INVARIANTS` rows (additive rows allowed; deletions/edits blocked)
    for proj, inv_rec in sorted(proj_invs.items()):
        ll_f = memory_root / "Projects" / proj / f"{proj}_Lessons_Learned.md"
        if not ll_f.is_file():
            violations.append({
                "code": "MEMORY_RULE_GOVERNANCE_BREACH",
                "file": str(ll_f),
                "line": 1,
                "detail": f"Sealed `<Project>_Lessons_Learned.md` for `{proj}` is missing.",
            })
            continue
        inv_b = extract_marker_block(ll_f.read_text(encoding="utf-8", errors="ignore"), "SUBSYSTEM-INVARIANTS")
        live_rows = set(_compute_invariant_row_hashes(inv_b))
        sealed_rows = set(inv_rec.get("row_hashes", []))
        if not sealed_rows.issubset(live_rows):
            violations.append({
                "code": "MEMORY_RULE_GOVERNANCE_BREACH",
                "file": str(ll_f),
                "line": 1,
                "detail": (
                    f"Existing `TIER1` `SUBSYSTEM-INVARIANTS` constraint(s) in `{ll_f.name}` were removed or altered "
                    "without an approved Governing Event (`--seal-governance --user-confirmed --reason ...`)."
                ),
            })

    # 5. Verify 0444 read-only protection on Archive/*_Lessons_Archive.md (+ Principles/Archive/) and monotonic TIER5 retirement hashes
    projects_dir_chk = memory_root / "Projects"
    if expect_locked and os.name != "nt":
        arch_candidates: list[Path] = []
        if projects_dir_chk.is_dir():
            arch_candidates.extend(sorted(projects_dir_chk.glob("*/Archive/*_Lessons_Archive.md")))
        prin_arch_chk = memory_root / "Principles" / "Archive" / "Engineering_Principles_Archive.md"
        if prin_arch_chk.is_file():
            arch_candidates.append(prin_arch_chk)
        for arch_chk in arch_candidates:
            if arch_chk.is_file() and (arch_chk.stat().st_mode & 0o222) != 0:
                violations.append({
                    "code": "UNLOCKED_GOVERNANCE_SURFACE",
                    "file": str(arch_chk),
                    "line": 1,
                    "detail": f"Lessons archive `{arch_chk.relative_to(memory_root).as_posix()}` is writable while seal is locked; run `--lock-memory-rules`.",
                })
    if isinstance(sealed_t5_raw, dict):
        live_t5_map = _compute_retired_tier5_hashes(memory_root)
        for proj_t5, req_hashes in sorted(sealed_t5_raw.items()):
            live_set_t5 = set(live_t5_map.get(proj_t5, []))
            if not set(req_hashes).issubset(live_set_t5):
                if proj_t5 == "__principles__":
                    arch_t5_p = memory_root / "Principles" / "Archive" / "Engineering_Principles_Archive.md"
                else:
                    arch_t5_p = memory_root / "Projects" / proj_t5 / "Archive" / f"{proj_t5}_Lessons_Archive.md"
                violations.append({
                    "code": "MEMORY_RULE_GOVERNANCE_BREACH",
                    "file": str(arch_t5_p),
                    "line": 1,
                    "detail": (
                        f"Sealed `[TIER5]` retired lesson or `Retirement Provenance` in `{proj_t5}` was altered or deleted "
                        "without an approved Governing Event (`--seal-governance --user-confirmed --reason ...`)."
                    ),
                })

    if len(_GOV_SEAL_MEM_CACHE) > 64:
        _GOV_SEAL_MEM_CACHE.clear()
    _GOV_SEAL_MEM_CACHE[cache_key] = [dict(v) for v in violations]
    return violations


def compact_project_lessons(
    memory_root: Path,
    project_name: str,
    keep_tier2: int = 7,
    dry_run: bool = False,
    repo_override: Path | None = None,
) -> dict[str, Any]:
    """
    Full-Context Lifecycle & Compaction Gate (`--compact-memory [--keep-tier2 7]`):
      - Preserves all `TIER0` User-Pinned sections (`<= 3`, `0%` decay, immune to auto-demotion).
      - Graduates any section explicitly tagged `[TIER3]`, `[TIER4]`, or `[TIER5]` in the main file FIRST.
      - Keeps the most recent `keep_tier2` (default `7`) `TIER2` full-context sections in `<Project>_Lessons_Learned.md`.
      - Verifies older `TIER2` candidates are cited in `<!-- SUBSYSTEM-INVARIANTS:START/END -->`; if an older lesson
        is NOT yet mapped in `SUBSYSTEM-INVARIANTS`, pins it in `<Project>_Lessons_Learned.md` with `PINNED_UNMAPPED_LESSON`
        warning so zero engineering knowledge is silently lost.
      - Moves invariant-verified older full-context sections to `Projects/<Project>/Archive/<Project>_Lessons_Archive.md`
        tagged `[TIER3]`, synchronizing 1-line summary rows in `<Project>_Lessons_Learned.md`.
    """
    memory_root = memory_root.resolve()
    hub_path, _repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    lessons_path = hub_path.parent / f"{canonical_proj}_Lessons_Learned.md"
    if not lessons_path.is_file():
        raise FileNotFoundError(f"Lessons learned file not found: {lessons_path}")

    text = lessons_path.read_text(encoding="utf-8")
    inv_block = extract_marker_block(text, "SUBSYSTEM-INVARIANTS")
    covered_ids = _extract_invariant_covered_ll_ids(inv_block)

    prefix_text, main_sections, suffix_text = _parse_lesson_sections(text, default_tier="TIER2")
    tier0_secs = [s for s in main_sections if s["tier"] == "TIER0"]
    explicit_arch_secs = [s for s in main_sections if s["tier"] in ("TIER3", "TIER4", "TIER5")]
    tier2_pool = [s for s in main_sections if s["tier"] not in ("TIER0", "TIER3", "TIER4", "TIER5")]

    if not explicit_arch_secs and len(tier2_pool) <= keep_tier2:
        # Ensure explicit [TIERx] tags are normalized on headings
        if not dry_run and main_sections:
            norm_text = _render_lesson_file(prefix_text, main_sections, suffix_text)
            if norm_text != text:
                lessons_path.write_text(norm_text, encoding="utf-8")
        return {
            "status": "PASS",
            "project": canonical_proj,
            "lessons_file": str(lessons_path),
            "tier0_retained": [s["id"] for s in tier0_secs],
            "tier2_retained": [s["id"] for s in tier2_pool],
            "graduated_to_tier3": [],
            "pinned_unmapped_lessons": [],
            "dry_run": dry_run,
        }

    # Older TIER2 candidates vs newest keep_tier2
    older_candidates = tier2_pool[:-keep_tier2] if keep_tier2 > 0 else tier2_pool
    newest_tier2 = tier2_pool[-keep_tier2:] if keep_tier2 > 0 else []

    graduated_secs: list[dict[str, Any]] = []
    pinned_unmapped: list[str] = []
    retained_older: list[dict[str, Any]] = []

    for sec in explicit_arch_secs:
        sid = sec["id"]
        if sid.startswith("LL-") and sid not in covered_ids and sec["tier"] != "TIER5":
            pinned_unmapped.append(sid)
            retained_older.append(sec)
        else:
            graduated_secs.append(dict(sec))

    for sec in older_candidates:
        sid = sec["id"]
        if sid.startswith("LL-") and sid not in covered_ids:
            pinned_unmapped.append(sid)
            retained_older.append(sec)
        else:
            grad_copy = dict(sec)
            grad_copy["tier"] = "TIER3" if sec["tier"] in ("TIER1", "TIER2") else sec["tier"]
            graduated_secs.append(grad_copy)

    for sec in newest_tier2:
        if sec["tier"] not in ("TIER0", "TIER1"):
            sec["tier"] = "TIER2"

    new_main_sections = tier0_secs + retained_older + newest_tier2

    archive_path = hub_path.parent / "Archive" / f"{canonical_proj}_Lessons_Archive.md"
    if not dry_run and graduated_secs:
        archive_path = _ensure_archive_file(lessons_path, fm)
        arch_text = archive_path.read_text(encoding="utf-8")
        arch_prefix, arch_sections, arch_suffix = _parse_lesson_sections(arch_text, default_tier="TIER3")
        existing_arch_map = {s["id"]: s for s in arch_sections}
        upd_prefix = prefix_text
        for gsec in graduated_secs:
            adj_body = _adjust_relative_links("\n".join(gsec["body_lines"]), lessons_path.parent, archive_path.parent)
            gsec_adj = {
                "id": gsec["id"],
                "tier": gsec["tier"],
                "title": gsec["title"],
                "heading": _format_lesson_heading(gsec["id"], gsec["tier"], gsec["title"]),
                "body_lines": adj_body.splitlines(),
            }
            existing_arch_map[gsec["id"]] = gsec_adj
            upd_prefix = _sync_quick_lookup_table_tier(upd_prefix, gsec["id"], gsec["tier"])

        merged_arch_secs = list(existing_arch_map.values())
        new_arch_text = _render_lesson_file(arch_prefix, merged_arch_secs, arch_suffix)
        new_arch_text = update_frontmatter_fields(new_arch_text, {"last_synced": today_iso()})
        _write_protected_archive(archive_path, new_arch_text)

        new_main_text = _render_lesson_file(upd_prefix, new_main_sections, suffix_text)
        new_main_text = update_frontmatter_fields(new_main_text, {"last_synced": today_iso()})
        lessons_path.write_text(new_main_text, encoding="utf-8")
        try:
            sync_directory_trees(memory_root)
        except Exception:
            pass

    return {
        "status": "PASS",
        "project": canonical_proj,
        "lessons_file": str(lessons_path),
        "archive_file": str(archive_path),
        "tier0_retained": [s["id"] for s in tier0_secs],
        "tier2_retained": [s["id"] for s in newest_tier2],
        "graduated_to_tier3": [s["id"] for s in graduated_secs],
        "pinned_unmapped_lessons": pinned_unmapped,
        "dry_run": dry_run,
    }


def set_lesson_tier(
    memory_root: Path,
    project_name: str,
    lesson_id: str,
    target_tier: str,
    reason: str = "",
    user_confirmed: bool = False,
    repo_override: Path | None = None,
    remote_turnkey: str = "",
) -> dict[str, Any]:
    r"""
    Bidirectional Single-Source Tier Promoter / Demoter (`--set-tier <LL-xxx> <TIER0..TIER5>`):
      - Enforces `TIER0_USER_PIN_IMMUNITY`: Demoting a `TIER0` lesson requires explicit `--user-confirmed`.
      - Enforces `Single-Source Transaction`: Moves the `### \`LL-xxx\`` full-context block cleanly between
        `<Project>_Lessons_Learned.md` (`TIER0` / `TIER2`) and `Archive/<Project>_Lessons_Archive.md` (`TIER3`–`TIER5`)
        so zero duplicate `### \`LL-xxx\`` blocks ever exist across files.
      - Enforces `TIER0 <= 3`, `unscoped TIER2 <= 12`, `per_scope <= 6`, and `total TIER2 <= 30` paginated active-book ceilings.
    """
    memory_root = memory_root.resolve()
    lid = lesson_id.strip()
    t_tier = target_tier.strip().upper()
    if t_tier not in VALID_MEMORY_TIERS:
        return {
            "status": "FAIL",
            "code": "INVALID_TIER",
            "detail": f"Invalid target tier `{target_tier}`; expected one of {VALID_MEMORY_TIERS}.",
        }

    hub_path, _repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    lessons_path = hub_path.parent / f"{canonical_proj}_Lessons_Learned.md"
    if not lessons_path.is_file():
        raise FileNotFoundError(f"Lessons learned file not found: {lessons_path}")

    p_books = _iter_project_lesson_files(hub_path.parent, canonical_proj)
    vol1_text = lessons_path.read_text(encoding="utf-8")
    vol1_prefix, _vol1_secs, vol1_suffix = _parse_lesson_sections(vol1_text, default_tier="TIER2")

    found_sec: dict[str, Any] | None = None
    found_in: str = ""
    src_file_path: Path = lessons_path
    src_prefix, src_secs, src_suffix = vol1_prefix, [], vol1_suffix
    all_main_secs: list[dict[str, Any]] = []

    for mp_f in p_books["main"]:
        mp_txt = mp_f.read_text(encoding="utf-8", errors="ignore")
        mp_p, mp_secs, mp_s = _parse_lesson_sections(mp_txt, default_tier="TIER2")
        all_main_secs.extend(mp_secs)
        for s in mp_secs:
            if s["id"].lower() == lid.lower():
                found_sec = s
                found_in = "main"
                src_file_path = mp_f
                src_prefix, src_secs, src_suffix = mp_p, mp_secs, mp_s
                break

    archive_path = hub_path.parent / "Archive" / f"{canonical_proj}_Lessons_Archive.md"
    if found_sec is None:
        for ap_f in p_books["archive"]:
            ap_txt = ap_f.read_text(encoding="utf-8", errors="ignore")
            ap_p, ap_secs, ap_s = _parse_lesson_sections(ap_txt, default_tier="TIER3")
            for s in ap_secs:
                if s["id"].lower() == lid.lower():
                    found_sec = s
                    found_in = "archive"
                    archive_path = ap_f
                    src_file_path = ap_f
                    src_prefix, src_secs, src_suffix = ap_p, ap_secs, ap_s
                    break
            if found_sec is not None:
                break

    if found_sec is None:
        return {
            "status": "FAIL",
            "code": "LESSON_NOT_FOUND",
            "project": canonical_proj,
            "lesson_id": lid,
            "detail": f"Lesson `{lid}` not found in `{lessons_path.name}`, `Pages/`, or `Archive/`.",
        }

    old_tier = found_sec["tier"]
    canonical_id = found_sec["id"]

    # Guardrail 1: TIER0 User-Pin Immunity
    if old_tier == "TIER0" and t_tier != "TIER0" and not user_confirmed:
        return {
            "status": "FAIL",
            "code": "TIER0_USER_PIN_IMMUNITY",
            "project": canonical_proj,
            "lesson_id": canonical_id,
            "old_tier": old_tier,
            "target_tier": t_tier,
            "detail": (
                f"Lesson `{canonical_id}` is pinned at `TIER0` (Foundational / Repeat-Offender Immunity). "
                "Pass `--user-confirmed` to confirm manual demotion."
            ),
        }

    # Guardrail 1b: Mandatory Governing Event for TIER5 Retirement (`0.0x` active governance removal)
    if t_tier == "TIER5" and (not user_confirmed or not reason.strip()):
        return {
            "status": "FAIL",
            "code": "GOVERNANCE_EVENT_REQUIRED",
            "project": canonical_proj,
            "lesson_id": canonical_id,
            "old_tier": old_tier,
            "target_tier": t_tier,
            "detail": (
                f"Retiring `{canonical_id}` to `TIER5` (`0.0x` active recall weight) removes it from active governance "
                "and requires a Governing Event (`--user-confirmed --reason \"<Why retired + active replacement>\"`)."
            ),
        }

    # Guardrail 2: TIER0 Slot Cap (<= 3 full-context sections across active book)
    current_tier0_ids = [s["id"] for s in all_main_secs if s["tier"] == "TIER0" and s["id"] != canonical_id]
    if t_tier == "TIER0" and len(current_tier0_ids) >= 3:
        return {
            "status": "FAIL",
            "code": "TIER0_SLOT_LIMIT_REACHED",
            "project": canonical_proj,
            "lesson_id": canonical_id,
            "active_tier0": current_tier0_ids,
            "detail": (
                f"`{canonical_proj}` already has the maximum `3` `TIER0` full-context sections "
                f"({', '.join(current_tier0_ids)}). Demote one via `--set-tier <LL-xxx> TIER2 --user-confirmed` first."
            ),
        }

    if old_tier == "TIER0" or t_tier in ("TIER0", "TIER5"):
        tty_err, _tk_rec = _enforce_governance_tty_gate(
            memory_root,
            f"--set-tier:{canonical_id}->{t_tier}",
            remote_turnkey=remote_turnkey,
        )
        if tty_err is not None:
            return tty_err

    dest_is_main = t_tier in ("TIER0", "TIER1", "TIER2")
    found_sec["tier"] = t_tier
    found_sec["heading"] = _format_lesson_heading(canonical_id, t_tier, found_sec["title"])
    upd_v1_prefix = _sync_quick_lookup_table_tier(vol1_prefix, canonical_id, t_tier)

    # Stamp inline Retirement Provenance when demoting to TIER5 (`Rule 3`)
    if t_tier == "TIER5" and reason.strip():
        has_prov = any("Retirement Provenance" in ln for ln in found_sec["body_lines"][:3])
        if not has_prov:
            prov_line = f"- **Retirement Provenance (`TIER5` — `{today_iso()}`):** {reason.strip()}"
            found_sec["body_lines"] = [prov_line] + list(found_sec["body_lines"])

    sec_bytes_est = len((found_sec["heading"] + "\n" + "\n".join(found_sec["body_lines"]) + "\n").encode("utf-8"))
    if dest_is_main:
        if found_in == "archive":
            # Remove from source archive volume first
            rem_arch = [s for s in src_secs if s["id"] != canonical_id]
            new_arch_text = update_frontmatter_fields(_render_lesson_file(src_prefix, rem_arch, src_suffix), {"last_synced": today_iso()})
            _write_protected_archive(src_file_path, new_arch_text)

            dest_main_f = _resolve_writable_book_page(
                p_books["main"],
                lessons_path.parent / "Pages",
                f"{canonical_proj}_Lessons",
                sec_bytes_est,
                default_tier="TIER2",
                frontmatter_dict={
                    "project": canonical_proj,
                    "parent_note": f"{canonical_proj}_Lessons_Learned",
                    "entity": str(fm.get("entity", "Default_Entity")),
                    "compartment": str(fm.get("compartment", "private")),
                    "note_type": "lessons_learned_page",
                },
                book_title=f"{canonical_proj} — Lessons Learned",
                vol1_link=f"../{canonical_proj}_Lessons_Learned.md",
                section_heading="## 2. Active Lessons Continuation (`TIER0` & `TIER2`)",
                is_archive=False,
            )
            adj_body = _adjust_relative_links("\n".join(found_sec["body_lines"]), src_file_path.parent, dest_main_f.parent)
            found_sec["body_lines"] = adj_body.splitlines()
            if dest_main_f == lessons_path:
                _, v1_secs_cur, v1_suf_cur = _parse_lesson_sections(vol1_text, default_tier="TIER2")
                v1_secs_cur.append(found_sec)
                new_main_text = update_frontmatter_fields(_render_lesson_file(upd_v1_prefix, v1_secs_cur, v1_suf_cur), {"last_synced": today_iso()})
                atomic_write_text(lessons_path, new_main_text)
            else:
                dm_p, dm_secs, dm_s = _parse_lesson_sections(dest_main_f.read_text(encoding="utf-8"), default_tier="TIER2")
                dm_secs.append(found_sec)
                atomic_write_text(dest_main_f, update_frontmatter_fields(_render_lesson_file(dm_p, dm_secs, dm_s), {"last_synced": today_iso()}))
                if upd_v1_prefix != vol1_prefix:
                    _, v1_secs_cur, v1_suf_cur = _parse_lesson_sections(vol1_text, default_tier="TIER2")
                    atomic_write_text(lessons_path, update_frontmatter_fields(_render_lesson_file(upd_v1_prefix, v1_secs_cur, v1_suf_cur), {"last_synced": today_iso()}))
        else:
            # Updated in-place on its active page + sync Quick-Lookup on Vol 1
            for s in src_secs:
                if s["id"] == canonical_id:
                    s["tier"] = t_tier
                    s["heading"] = found_sec["heading"]
            use_pref = upd_v1_prefix if src_file_path == lessons_path else src_prefix
            atomic_write_text(src_file_path, update_frontmatter_fields(_render_lesson_file(use_pref, src_secs, src_suffix), {"last_synced": today_iso()}))
            if src_file_path != lessons_path and upd_v1_prefix != vol1_prefix:
                _, v1_secs_cur, v1_suf_cur = _parse_lesson_sections(vol1_text, default_tier="TIER2")
                atomic_write_text(lessons_path, update_frontmatter_fields(_render_lesson_file(upd_v1_prefix, v1_secs_cur, v1_suf_cur), {"last_synced": today_iso()}))
    else:
        if not p_books["archive"]:
            _ensure_archive_file(lessons_path, fm)
            p_books = _iter_project_lesson_files(hub_path.parent, canonical_proj)
        if found_in == "main":
            dest_arch_f = _resolve_writable_book_page(
                p_books["archive"],
                lessons_path.parent / "Archive",
                f"{canonical_proj}_Lessons_Archive",
                sec_bytes_est,
                default_tier="TIER3",
                frontmatter_dict={
                    "project": canonical_proj,
                    "parent_note": f"{canonical_proj}_Lessons_Learned",
                    "entity": str(fm.get("entity", "Default_Entity")),
                    "compartment": str(fm.get("compartment", "private")),
                    "note_type": "lessons_archive",
                    "authoritative": False,
                },
                book_title=f"{canonical_proj} Archive",
                vol1_link=f"../{canonical_proj}_Lessons_Learned.md",
                section_heading="## 1. Archived Full-Context Post-Mortems (`TIER3`–`TIER5`)",
                is_archive=True,
            )
            archive_path = dest_arch_f
            da_p, da_secs, da_s = _parse_lesson_sections(dest_arch_f.read_text(encoding="utf-8"), default_tier="TIER3")
            adj_body = _adjust_relative_links("\n".join(found_sec["body_lines"]), src_file_path.parent, dest_arch_f.parent)
            found_sec["body_lines"] = adj_body.splitlines()
            da_secs = [s for s in da_secs if s["id"] != canonical_id] + [found_sec]
            _write_protected_archive(dest_arch_f, update_frontmatter_fields(_render_lesson_file(da_p, da_secs, da_s), {"last_synced": today_iso()}))

            rem_main = [s for s in src_secs if s["id"] != canonical_id]
            use_pref = upd_v1_prefix if src_file_path == lessons_path else src_prefix
            atomic_write_text(src_file_path, update_frontmatter_fields(_render_lesson_file(use_pref, rem_main, src_suffix), {"last_synced": today_iso()}))
            if src_file_path != lessons_path and upd_v1_prefix != vol1_prefix:
                _, v1_secs_cur, v1_suf_cur = _parse_lesson_sections(vol1_text, default_tier="TIER2")
                atomic_write_text(lessons_path, update_frontmatter_fields(_render_lesson_file(upd_v1_prefix, v1_secs_cur, v1_suf_cur), {"last_synced": today_iso()}))
        else:
            for s in src_secs:
                if s["id"] == canonical_id:
                    s["tier"] = t_tier
                    s["heading"] = _format_lesson_heading(canonical_id, t_tier, s["title"])
                    s["body_lines"] = found_sec["body_lines"]
            _write_protected_archive(src_file_path, update_frontmatter_fields(_render_lesson_file(src_prefix, src_secs, src_suffix), {"last_synced": today_iso()}))
            if upd_v1_prefix != vol1_prefix:
                _, v1_secs_cur, v1_suf_cur = _parse_lesson_sections(vol1_text, default_tier="TIER2")
                atomic_write_text(lessons_path, update_frontmatter_fields(_render_lesson_file(upd_v1_prefix, v1_secs_cur, v1_suf_cur), {"last_synced": today_iso()}))

    if old_tier == "TIER0" or t_tier in ("TIER0", "TIER5"):
        try:
            _append_governance_audit_entry(
                memory_root,
                event_type="LESSON_TIER_GOVERNANCE",
                target=f"{canonical_proj}:{canonical_id}",
                reason=reason.strip() or f"Tier changed {old_tier} -> {t_tier}",
                details={"old_tier": old_tier, "new_tier": t_tier, "user_confirmed": user_confirmed},
            )
        except homunculus_paths.KernelPrivilegeError as exc:
            return {
                "status": "FAIL",
                "code": exc.code,
                "detail": exc.detail,
                "project": canonical_proj,
                "lesson_id": canonical_id,
            }

    try:
        sync_directory_trees(memory_root)
    except Exception:
        pass

    return {
        "status": "PASS",
        "project": canonical_proj,
        "lesson_id": canonical_id,
        "old_tier": old_tier,
        "new_tier": t_tier,
        "location": "main" if dest_is_main else "archive",
        "reason": reason.strip() or "Tier updated via --set-tier",
        "lessons_file": str(lessons_path),
        "archive_file": str(archive_path),
    }


_BM25_STOPWORDS = frozenset({
    "the", "and", "for", "with", "that", "this", "from", "into", "when", "where",
    "were", "was", "are", "is", "be", "to", "of", "in", "on", "at", "by", "an",
    "or", "as", "it", "its", "not", "via", "only", "all", "any", "can", "will",
    "how", "does", "do", "did", "why", "what", "who", "which", "after", "before",
    "during", "while", "about", "over", "under", "between", "through", "again",
    "further", "then", "once", "here", "there", "some", "such", "no", "nor", "too",
    "very", "just", "should", "would", "could", "have", "has", "had", "having",
    "been", "being", "each", "both", "few", "more", "most", "other", "same", "than",
    "also", "make", "made", "use", "used", "using",
})

_FILE_TOKEN_RE = re.compile(
    r"\b([A-Za-z0-9_.-]+\.(?:py|md|cfg|stl|step|stp|json|sh|ps1|svg|toml|yaml|yml))\b"
)
# Captures Voron/Alchemical alphabetic accent CAD parts (`[a]_*.stl`) + optional parent directory qualifier (`0` digits in prefix).
_ACCENT_FILE_TOKEN_RE = re.compile(
    r"(?:(?<=\s)|(?<=^)|(?<=[`(\"'/,]))(\[[A-Za-z]+\]_[A-Za-z0-9_.-]+\.(?:stl|step|stp)|[A-Za-z0-9_./-]+\.(?:py|md|cfg|stl|step|stp|json|sh|ps1|svg|toml|yaml|yml))\b"
)

_DECOMPOUND_MAP: dict[str, tuple[str, str]] = {
    "cleanroom": ("clean", "room"),
    "worktree": ("work", "tree"),
    "heatset": ("heat", "set"),
    "toolhead": ("tool", "head"),
    "threadlocker": ("thread", "locker"),
    "frontmatter": ("front", "matter"),
    "canbus": ("can", "bus"),
    "pinout": ("pin", "out"),
    "hotend": ("hot", "end"),
    "backtick": ("back", "tick"),
    "subagent": ("sub", "agent"),
    "allowlist": ("allow", "list"),
    "whitelist": ("white", "list"),
    "runbook": ("run", "book"),
    "codebase": ("code", "base"),
    "playbooks": ("play", "book"),
    "playbook": ("play", "book"),
    "fastpath": ("fast", "path"),
    "teachme": ("teach", "me"),
    "trigram": ("tri", "gram"),
    "readonly": ("read", "only"),
}

def _stem_token(w: str) -> str:
    """Lightweight deterministic non-numeric English/identifier stemmer unifying silent-e, -ied/-y, -ed/-ing, and -ation/-tion."""
    w = w.lower().strip("_-")
    if len(w) <= 3:
        return w
    _has_v = lambda s: any(c in "aeiouy" for c in s)
    _collapse = lambda s: s[:-1] if len(s) >= 4 and s[-1] == s[-2] and s[-1].isalpha() and s[-1] not in "lsz" else s
    if w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("ied") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("ation") and len(w) > 6:
        w = w[:-5] + "at"
    elif w.endswith("tion") and len(w) > 5:
        w = w[:-3]
    elif w.endswith("ing") and len(w) > 5 and _has_v(w[:-3]):
        w = _collapse(w[:-3])
    elif w.endswith("ed") and not w.endswith("eed") and len(w) > 4 and _has_v(w[:-2]):
        w = _collapse(w[:-2])
    elif w.endswith(("ches", "shes", "xes", "zes", "sses")) and len(w) > 4:
        w = w[:-2]
    elif w.endswith("s") and not w.endswith(("ss", "us", "is")) and len(w) > 3:
        w = w[:-1]
    if len(w) >= 4 and w.endswith("e") and not w.endswith(("ee", "ie", "ye", "oe")) and _has_v(w[:-1]):
        w = w[:-1]
    if len(w) >= 5 and w.endswith("y") and w[-2] not in "aeiou":
        w = w[:-1]
    return w


_LOW_SPEC_GENERIC_TOKENS = frozenset(_stem_token(w) for w in (
    "check", "mode", "config", "schema", "file", "files", "system", "data",
    "test", "update", "rule", "rules", "code", "path", "state", "run", "pass",
    "work", "full", "symptom", "trap", "root", "cause", "guardrail", "verify",
    "verified", "resolution", "issue", "problem", "error", "project", "lesson",
    "section",
))
_AMBIGUOUS_DOC_BNAMES = frozenset({
    "skill.md", "readme.md", "bom.md", "assembly_guide.md", "print_settings.md", "hooks.json",
})


_BM25_UNIT_STOPWORDS = frozenset({
    "mm", "cm", "um", "nm", "in", "ft", "ohm", "ohms", "kohm", "mohm",
    "hz", "khz", "mhz", "ghz", "pa", "kpa", "mpa", "bar", "psi", "rpm",
    "deg", "rad", "sec", "secs", "min", "mins", "hr", "hrs", "ms", "us", "ns",
    "kb", "mb", "gb", "tb", "kg", "mg", "mv", "kv", "ma", "ua", "kw", "mw",
    "lpm", "tok", "tokens", "word", "words", "char", "chars", "line", "lines", "pct",
})
_BM25_ALL_STOPWORDS = _BM25_STOPWORDS | _BM25_UNIT_STOPWORDS
_BM25_RAW_WORD_RE = re.compile(r"\[[A-Za-z]+\]_[A-Za-z0-9_.-]+|[A-Za-z0-9_%°.-]{2,}")
_TRIGRAM_RAW_WORD_RE = re.compile(r"[A-Za-z0-9_%°.-]{3,}")
_CAMEL_LOWER_UPPER_RE = re.compile(r"([a-z0-9])([A-Z])")
_CAMEL_ACRONYM_RE = re.compile(r"([A-Z]+)([A-Z][a-z])")
_NON_ALNUM_SPLIT_RE = re.compile(r"[^A-Za-z0-9]+")
_NON_LOWER_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_CAPSULE_TRAILING_DATE_RE = re.compile(r"\(\s*`?\d{4}-\d{2}-\d{2}`?\s*\)\s*$")
_WHITESPACE_RUN_RE = re.compile(r"\s+")
_BOLD_BULLET_PREFIX_RE = re.compile(r"^-\s*\*\*[^*]+\*\*:?\s*")
_LIST_ITEM_PREFIX_RE = re.compile(r"^(?:-\s*|\d+\.\s*)(?:\*\*[^*]+\*\*:?\s*)?")
_MD_LINK_UNWRAP_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_INLINE_TIER_BRACKET_RE = re.compile(r"\[(TIER[0-5])\]")
_INLINE_TIER_STRIP_RE = re.compile(r"\s*\[(TIER[0-5])\]\s*")


def _strip_numeric_and_extract_ids(text: str) -> tuple[list[str], str]:
    """
    Subject 2.1-B + N1 (`100%` Non-Numeric Semantic Recall):
      1. Extracts intact `LL-*` / `PB-*` / `ADR-*` IDs without shredding internal acronyms (`LL-PTC-05` -> `ll-ptc-05` ONLY).
      2. Strips ISO dates (`2026-11-09`), bare numbers, digit-initial magnitudes (`115C`, `24V`, `10000`, `2020`, `0444`, `2GT`, `3-gram`),
         and universal bare unit words (`mm`, `ohm`, `kpa`, `ms`) so coincidental unit/number overlap scores `0.0`.
      3. Preserves letter-initial hardware/pin/part designators (`PB11`, `PA1`, `TMC2209`, `M3`, `PC4`) and splits `CamelCase` / `snake_case`.
    """
    intact_ids: list[str] = []

    def _id_repl(m: re.Match[str]) -> str:
        intact_ids.append(m.group(1).lower())
        return " "

    scrubbed = _LESSON_ID_WHOLE_RE.sub(_id_repl, text or "")
    scrubbed = _ISO_DATE_STRIP_RE.sub(" ", scrubbed)
    return intact_ids, scrubbed


_TOK_CACHE_MAX = 4096
_BM25_TOK_CACHE: dict[str, dict[str, int]] = {}
_WORD_TRIGRAM_CACHE: dict[tuple[str, bool], list[list[str]]] = {}


def _tokenize_for_bm25(text: str) -> dict[str, int]:
    """Extract strict non-numeric stemmed semantic tokens, bidirectional compound terms, and intact LL-*/PB-*/ADR-* IDs."""
    cached = _BM25_TOK_CACHE.get(text)
    if cached is not None:
        return dict(cached)
    counts: dict[str, int] = {}
    intact_ids, scrubbed = _strip_numeric_and_extract_ids(text)
    for lid_tok in intact_ids:
        counts[lid_tok] = counts.get(lid_tok, 0) + 2

    all_stops = _BM25_ALL_STOPWORDS
    for raw_word in _BM25_RAW_WORD_RE.findall(scrubbed):
        w_clean = raw_word.strip("._-")
        if not w_clean or len(w_clean) < 2:
            continue
        # Strict Point-2 N1 gate: unconditional rejection of any digit-initial token or numeric magnitude
        if w_clean[0].isdigit() or _DIGIT_INITIAL_MAGNITUDE_RE.match(w_clean):
            continue
        camel_split = _CAMEL_LOWER_UPPER_RE.sub(r"\1 \2", w_clean)
        camel_split = _CAMEL_ACRONYM_RE.sub(r"\1 \2", camel_split)
        parts = [p for p in _NON_ALNUM_SPLIT_RE.split(camel_split.lower()) if len(p) >= 2]
        whole_alnum = _NON_LOWER_ALNUM_RE.sub("", w_clean.lower())
        if len(whole_alnum) >= 2 and not whole_alnum[0].isdigit() and whole_alnum not in all_stops:
            st_w = _stem_token(whole_alnum)
            if st_w and not st_w[0].isdigit() and st_w not in all_stops:
                counts[st_w] = counts.get(st_w, 0) + 1
            if whole_alnum in _DECOMPOUND_MAP:
                for sub_p in _DECOMPOUND_MAP[whole_alnum]:
                    sp_st = _stem_token(sub_p)
                    counts[sp_st] = counts.get(sp_st, 0) + 1
        if len(parts) > 1:
            joined = "".join(p for p in parts if not p[0].isdigit())
            if joined in _DECOMPOUND_MAP:
                j_st = _stem_token(joined)
                counts[j_st] = counts.get(j_st, 0) + 1
            for part in parts:
                if part[0].isdigit() or _DIGIT_INITIAL_MAGNITUDE_RE.match(part) or part in all_stops:
                    continue
                pst = _stem_token(part)
                if pst and not pst[0].isdigit() and pst not in all_stops:
                    counts[pst] = counts.get(pst, 0) + 1
                if part in _DECOMPOUND_MAP:
                    for sub_p in _DECOMPOUND_MAP[part]:
                        sp_st = _stem_token(sub_p)
                        counts[sp_st] = counts.get(sp_st, 0) + 1

    words_seq = [w.lower() for w in re.findall(r"[A-Za-z]{2,}", scrubbed) if w.lower() not in all_stops]
    for i in range(len(words_seq) - 1):
        pair_fused = words_seq[i] + words_seq[i + 1]
        if pair_fused in _DECOMPOUND_MAP:
            pf_st = _stem_token(pair_fused)
            counts[pf_st] = counts.get(pf_st, 0) + 1
    if len(text) <= 8192:
        if len(_BM25_TOK_CACHE) >= _TOK_CACHE_MAX:
            _BM25_TOK_CACHE.clear()
        _BM25_TOK_CACHE[text] = dict(counts)
    return counts


def _char_ngrams(text: str, n: int = 3) -> dict[str, int]:
    """Extract strict non-numeric character n-gram frequencies (rejecting digit-initial hyphenated tokens before splitting)."""
    intact_ids, scrubbed = _strip_numeric_and_extract_ids(text)
    grams: dict[str, int] = {}
    all_stops = _BM25_ALL_STOPWORDS
    for lid_tok in intact_ids:
        padded_id = f"<{lid_tok}>"
        for i in range(max(1, len(padded_id) - n + 1)):
            g = padded_id[i : i + n]
            grams[g] = grams.get(g, 0) + 1
    for raw_w in _TRIGRAM_RAW_WORD_RE.findall(scrubbed):
        wc = raw_w.strip("._-")
        if not wc or wc[0].isdigit() or _DIGIT_INITIAL_MAGNITUDE_RE.match(wc):
            continue
        camel_expanded = _CAMEL_LOWER_UPPER_RE.sub(r"\1 \2", wc)
        for word in _NON_ALNUM_SPLIT_RE.sub(" ", camel_expanded).lower().split():
            if len(word) < 2 or word[0].isdigit() or _DIGIT_INITIAL_MAGNITUDE_RE.match(word) or word in all_stops:
                continue
            padded = f"<{word}>"
            for i in range(max(1, len(padded) - n + 1)):
                g = padded[i : i + n]
                grams[g] = grams.get(g, 0) + 1
    return grams


def _extract_word_trigrams(text: str, unique_words: bool = True) -> list[list[str]]:
    """Extract per-word 3-gram sets (serialized as sorted lists) with strict pre-split digit-initial rejection."""
    key = (text, unique_words)
    cached = _WORD_TRIGRAM_CACHE.get(key)
    if cached is not None:
        return [list(g) for g in cached]
    _, scrubbed = _strip_numeric_and_extract_ids(text)
    all_stops = _BM25_ALL_STOPWORDS
    words_found: list[str] = []
    for rw in _TRIGRAM_RAW_WORD_RE.findall(scrubbed):
        wc = rw.strip("._-")
        if not wc or wc[0].isdigit() or _DIGIT_INITIAL_MAGNITUDE_RE.match(wc):
            continue
        camel_expanded = _CAMEL_LOWER_UPPER_RE.sub(r"\1 \2", wc)
        for sub_w in re.findall(r"[A-Za-z0-9]{3,}", camel_expanded.lower()):
            if not sub_w[0].isdigit() and not _DIGIT_INITIAL_MAGNITUDE_RE.match(sub_w) and sub_w not in all_stops:
                words_found.append(sub_w)
    seq = sorted(set(words_found)) if unique_words else words_found
    out = [sorted({f"<{w}>"[i : i + 3] for i in range(len(w))}) for w in seq if len(w) >= 3]
    if len(text) <= 8192:
        if len(_WORD_TRIGRAM_CACHE) >= _TOK_CACHE_MAX:
            _WORD_TRIGRAM_CACHE.clear()
        _WORD_TRIGRAM_CACHE[key] = [list(g) for g in out]
    return out


def _cosine_sim(vec_a: dict[str, int], vec_b: dict[str, int]) -> float:
    """Compute cosine similarity between two sparse frequency dictionaries."""
    if not vec_a or not vec_b:
        return 0.0
    dot = 0.0
    for k, va in vec_a.items():
        vb = vec_b.get(k)
        if vb:
            dot += va * vb
    if dot == 0.0:
        return 0.0
    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _extract_file_tokens(text: str) -> list[str]:
    """Extract sorted unique script/doc/CAD basenames (including Voron/Alchemical `[a]_*.stl` accent parts)."""
    found: set[str] = set()
    for m in _ACCENT_FILE_TOKEN_RE.finditer(text or ""):
        bname = os.path.basename(m.group(1).strip().strip("./"))
        if bname:
            found.add(bname)
    return sorted(found)


def _extract_qualified_and_bare_files(text: str, self_proj: str = "") -> tuple[set[str], set[str]]:
    """Extract `(parent/basename, basename)` lowercased sets while excluding self companion telemetry notes."""
    p_low = (self_proj or "").lower()
    self_ignore = {
        f"{p_low}.md",
        f"{p_low}_lessons_learned.md",
        f"{p_low}_lessons_archive.md",
        f"{p_low}_playbooks.md",
        f"{p_low}_software.md",
        f"{p_low}_hardware.md",
    }
    qual: set[str] = set()
    bare: set[str] = set()
    for m in _ACCENT_FILE_TOKEN_RE.finditer(text or ""):
        raw = m.group(1).strip().strip("./")
        bname = os.path.basename(raw)
        if not bname or bname.lower() in self_ignore:
            continue
        if bname.endswith(("_Lessons_Learned.md", "_Lessons_Archive.md", "_Playbooks.md", "_memory_index.json", "_Decision_Router.md")):
            continue
        bare.add(bname.lower())
        parts = [p for p in raw.replace("\\", "/").split("/") if p]
        if len(parts) >= 2:
            qual.add(f"{parts[-2].lower()}/{parts[-1].lower()}")
    return qual, bare


def _split_lesson_fields(
    title_raw: str,
    lid: str,
    raw_body: str,
    fallback_lines: list[str] | None = None,
    max_hyd_chars: int | None = None,
) -> dict[str, str]:
    """Parse structured lesson/playbook fields (`title`, `symptom`, `root_cause`, `guardrail`, `hydrated_budgeted`)."""
    title = _CAPSULE_TRAILING_DATE_RE.sub("", title_raw or "").strip()
    raw_lines = (raw_body or "").splitlines()
    if raw_lines and raw_lines[0].lstrip().startswith("###"):
        body_lines = raw_lines[1:]
    else:
        body_lines = list(fallback_lines or raw_lines)

    sym_parts: list[str] = []
    rc_parts: list[str] = []
    gr_parts: list[str] = []
    cur_zone: str | None = None
    for ln in body_lines:
        s = ln.strip()
        if not s or s == "---":
            continue
        low = s.lower()
        is_top_bullet = (not ln.startswith("  ")) and s.startswith("- ")
        if is_top_bullet and low.startswith((
            "- **scope:",
            "- scope:",
            "- **historical context",
            "- **lineage:",
            "- **lineage-receipt:",
            "- **superseded-by:",
            "- **retirement provenance",
        )):
            cur_zone = None
            continue
        if is_top_bullet and any(
            k in low
            for k in (
                "symptom",
                "trigger / task pattern",
                "trap:",
                "hypothesis / path tried",
                "decision context & options",
                "bottleneck / challenge",
            )
        ):
            cur_zone = "sym"
            c = _MD_LINK_UNWRAP_RE.sub(r"\1", _BOLD_BULLET_PREFIX_RE.sub("", s)).strip()
            if c:
                sym_parts.append(c)
        elif is_top_bullet and any(
            k in low
            for k in (
                "root cause",
                "ordered execution procedure",
                "why:",
                "why it failed",
                "why chosen path won",
                "mechanism & measured gain",
            )
        ):
            cur_zone = "rc"
            c = _MD_LINK_UNWRAP_RE.sub(r"\1", _BOLD_BULLET_PREFIX_RE.sub("", s)).strip()
            if c:
                rc_parts.append(c)
        elif is_top_bullet and any(
            k in low
            for k in (
                "guardrail",
                "verified resolution",
                "hardened solution",
                "verification gate",
                "canonical owner",
                "fix:",
                "transferable lesson",
                "transferable rule",
                "reusable pattern",
            )
        ):
            cur_zone = "gr"
            c = _MD_LINK_UNWRAP_RE.sub(r"\1", _BOLD_BULLET_PREFIX_RE.sub("", s)).strip()
            if c:
                gr_parts.append(c)
        else:
            c_sub = _MD_LINK_UNWRAP_RE.sub(r"\1", s).strip()
            if cur_zone == "sym":
                sym_parts.append(c_sub)
            elif cur_zone == "rc":
                rc_parts.append(c_sub)
            elif cur_zone == "gr":
                gr_parts.append(c_sub)

    sym = " ".join(sym_parts).strip() or title
    rc = " ".join(rc_parts).strip()
    gr = " ".join(gr_parts).strip()
    if not gr and body_lines:
        gr = _MD_LINK_UNWRAP_RE.sub(r"\1", body_lines[-1].strip())

    max_hyd = int(max_hyd_chars if max_hyd_chars is not None else MEMORY_SCORING_CONFIG.get("s6_hydrate_max_chars", 1350))
    full_md = (raw_body or "").strip()
    if full_md and len(full_md) <= max_hyd:
        hydrated_budgeted = full_md
    else:
        hdr_line = raw_lines[0].strip() if raw_lines else f"### `{lid}` — {title}"
        s_b = _truncate_markdown_safe(sym, 340)
        r_b = _truncate_markdown_safe(rc, 380)
        g_b = _truncate_markdown_safe(gr, 520)
        hydrated_budgeted = (
            f"{hdr_line}\n"
            f"      - **Symptom / Trap:** {s_b}\n"
            + (f"      - **Root Cause:** {r_b}\n" if r_b else "")
            + f"      - **Guardrail:** {g_b}"
        )
    return {
        "title": title,
        "symptom": sym,
        "root_cause": rc,
        "guardrail": gr,
        "hydrated_budgeted": hydrated_budgeted,
    }


def _build_dynamic_evidence_snippet(fields: dict[str, str], missing_q_stems: list[str], max_chars: int = 155) -> str:
    """S2: Extract a compact window around the highest-IDF query stem missing from the base capsule."""
    if not missing_q_stems:
        return ""
    search_pool = f"{fields.get('root_cause', '')} | {fields.get('symptom', '')} | {fields.get('guardrail', '')}"
    words = search_pool.split()
    if not words:
        return ""
    pool_stems = _tokenize_for_bm25(search_pool)
    present_stems = [ts for ts in missing_q_stems if ts in pool_stems]
    if not present_stems:
        return ""
    best_idx = -1
    for target_stem in present_stems:
        for idx, raw_w in enumerate(words):
            w_stems = _WORD_BM25_MEMO.get(raw_w)
            if w_stems is None:
                w_stems = frozenset(_tokenize_for_bm25(raw_w).keys())
                if len(_WORD_BM25_MEMO) >= 4096:
                    _WORD_BM25_MEMO.clear()
                _WORD_BM25_MEMO[raw_w] = w_stems
            if target_stem in w_stems:
                best_idx = idx
                break
        if best_idx >= 0:
            break
    if best_idx < 0:
        return ""
    start_w = max(0, best_idx - 7)
    end_w = min(len(words), best_idx + 14)
    snippet = " ".join(words[start_w:end_w])
    prefix = "..." if start_w > 0 else ""
    return _truncate_markdown_safe(prefix + snippet, max_chars)


def _build_1line_capsule(sec: dict[str, Any], max_chars: int | None = None) -> str:
    """Build a Guardrail-First 1-Line Radar Capsule (`Symptom <= 110c -> Guardrail <= 340c` or `[PLAYBOOK] Trigger -> Procedure | Gate`)."""
    eff_max = int(max_chars if max_chars is not None else MEMORY_SCORING_CONFIG.get("capsule_max_chars", 460))
    raw_title = _CAPSULE_TRAILING_DATE_RE.sub("", sec.get("title", "")).strip()
    h_arch, _has_h_badge, stripped_title = _extract_heading_archetype(raw_title)
    title = _WHITESPACE_RUN_RE.sub(" ", stripped_title).strip()
    eff_arch = str(sec.get("archetype") or h_arch or _infer_body_archetype(sec.get("body_lines", []))).lower()
    is_pb = str(sec.get("id", "")).upper().startswith("PB-")
    guardrail_snippet = ""
    if is_pb:
        proc_part = ""
        gate_part = ""
        for ln in sec.get("body_lines", []):
            s = ln.strip()
            if "Ordered Execution Procedure" in s:
                proc_part = _BOLD_BULLET_PREFIX_RE.sub("", s).strip()
            elif "Verification Gate" in s:
                gate_part = _BOLD_BULLET_PREFIX_RE.sub("", s).strip()
        if proc_part and gate_part:
            guardrail_snippet = f"{proc_part} | Gate: {gate_part}"
        else:
            guardrail_snippet = proc_part or gate_part
    for ln in sec.get("body_lines", []):
        if guardrail_snippet:
            break
        s = ln.strip()
        if any(
            k in s
            for k in (
                "Verified Resolution",
                "Hardened Solution",
                "Permanent Guardrail",
                "Canonical Owner",
                "Transferable Lesson",
                "Transferable Rule",
                "Reusable Pattern",
            )
        ):
            cleaned = _BOLD_BULLET_PREFIX_RE.sub("", s)
            guardrail_snippet = _WHITESPACE_RUN_RE.sub(" ", cleaned).strip()
            break
    if not guardrail_snippet:
        for ln in sec.get("body_lines", []):
            s = ln.strip()
            low_s = s.lower()
            if low_s.startswith((
                "- **scope:",
                "- scope:",
                "- **historical context",
                "- **lineage",
                "- **superseded-by:",
                "- **retirement provenance",
            )):
                continue
            if s.startswith("- ") or s.startswith("1. "):
                cleaned = _LIST_ITEM_PREFIX_RE.sub("", s)
                guardrail_snippet = _WHITESPACE_RUN_RE.sub(" ", cleaned).strip()
                if guardrail_snippet:
                    break
    title = _MD_LINK_UNWRAP_RE.sub(r"\1", title)
    guardrail_snippet = _MD_LINK_UNWRAP_RE.sub(r"\1", guardrail_snippet)
    sym_short = _truncate_markdown_safe(title, int(MEMORY_SCORING_CONFIG["capsule_symptom_chars"]))
    if is_pb:
        sym_short = f"[PLAYBOOK] {sym_short}"
    elif eff_arch in ("dead-end", "trade-off", "win"):
        sym_short = f"{LESSON_ARCHETYPE_META[eff_arch]['badge']} {sym_short}"
    gr_short = _truncate_markdown_safe(guardrail_snippet, int(MEMORY_SCORING_CONFIG["capsule_guardrail_chars"]))
    combined = f"{sym_short} -> {gr_short}" if (sym_short and gr_short) else (gr_short or sym_short)
    return _truncate_markdown_safe(combined, eff_max)


def _load_hit_telemetry(memory_root: Path) -> dict[str, Any]:
    cache_file = memory_root / ".cache" / "hit_telemetry.json"
    key = os.path.abspath(os.fspath(cache_file))
    prev = _HIT_TELEMETRY_MEMO.get(key)
    sig = _stat_settled_signature(cache_file, prev[0] if prev is not None else None)
    if sig[5] == "MISSING":
        _HIT_TELEMETRY_MEMO.pop(key, None)
        return {}
    if prev is not None and prev[0][5] == sig[5] and prev[0][:4] == sig[:4]:
        if sig[4] and not prev[0][4]:
            _HIT_TELEMETRY_MEMO[key] = (sig, prev[1])
        return prev[1]
    try:
        parsed = json.loads(cache_file.read_text(encoding="utf-8"))
        if not isinstance(parsed, dict):
            parsed = {}
    except Exception:
        parsed = {}
    if len(_HIT_TELEMETRY_MEMO) >= 32:
        _HIT_TELEMETRY_MEMO.pop(next(iter(_HIT_TELEMETRY_MEMO)), None)
    _HIT_TELEMETRY_MEMO[key] = (sig, parsed)
    return parsed


def _save_hit_telemetry(memory_root: Path, data: dict[str, Any]) -> None:
    cache_file = memory_root / ".cache" / "hit_telemetry.json"
    try:
        cache_dir = cache_file.parent
        cache_dir.mkdir(parents=True, exist_ok=True)
        atomic_write_text(cache_file, json.dumps(data, indent=2, sort_keys=True) + "\n", mode=0o600)
    except OSError as exc:
        print(f"[TELEMETRY_WRITE_FAILED] {cache_file}: {exc}", file=sys.stderr)


_ISO_DATE_EXACT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ISO_DATE_SEARCH_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


def _compute_activity_modifier(
    tier: str,
    title_or_location: str,
    hit_entry: dict[str, Any],
    ref_date_iso: str | None = None,
    ref_date_obj: dt.date | None = None,
) -> float:
    """
    Option #2B (Bounded Telemetry Activity Modifier for TIER2-TIER4):
      - TIER0 and TIER1 are 100% exempt (returns 1.00; 0% decay on foundational laws & invariants).
      - For TIER2-TIER4, combines recency (from last drilldown date or lesson heading date, 30d halflife,
        neutral 1.00 when undated) with reinforcement telemetry (`regression_near_misses` and `drilldown_count`),
        clamped strictly to `[0.85, 1.25]`.
    """
    if tier in ("TIER0", "TIER1"):
        return 1.00
    floor_v = float(MEMORY_SCORING_CONFIG.get("activity_mod_floor", 0.85))
    ceil_v = float(MEMORY_SCORING_CONFIG.get("activity_mod_ceiling", 1.25))
    halflife = float(MEMORY_SCORING_CONFIG.get("activity_halflife_days", 30.0))

    near_misses = int(hit_entry.get("regression_near_misses", 0)) if hit_entry else 0
    drilldowns = int(hit_entry.get("drilldown_count", 0)) if hit_entry else 0
    dd_dates = hit_entry.get("drilldown_dates", []) if hit_entry else ()

    candidate_dates: list[str] = []
    if dd_dates and isinstance(dd_dates, list):
        candidate_dates.extend(str(d) for d in dd_dates if _ISO_DATE_EXACT_RE.match(str(d)))
    m_dt = _ISO_DATE_SEARCH_RE.search(title_or_location or "")
    if m_dt:
        candidate_dates.append(m_dt.group(1))

    recency_base = 1.00
    if candidate_dates:
        latest_s = max(candidate_dates)
        try:
            ref_d = ref_date_obj if ref_date_obj is not None else dt.date.fromisoformat(ref_date_iso or today_iso())
            touch_d = dt.date.fromisoformat(latest_s)
            delta_days = max(0, (ref_d - touch_d).days)
            recency_base = 0.90 + 0.10 * math.exp(-float(delta_days) / max(1.0, halflife))
        except ValueError:
            recency_base = 1.00

    reinforce_boost = (0.08 * math.log(1.0 + 2.0 * near_misses + 1.0 * drilldowns)) if (near_misses or drilldowns) else 0.0
    raw_mod = recency_base + reinforce_boost
    return round(max(floor_v, min(ceil_v, raw_mod)), 3)


def _compute_tier2_taper_weight(
    tier: str,
    raw_w_tier: float,
    archetype: str,
    title_or_location: str,
    hit_entry: dict[str, Any],
    ref_date_obj: dt.date | None = None,
) -> float:
    """
    Proposal B: Smoothly taper un-reinforced stale `TIER2` gravity (`1.65x` fresh `<14d` -> `~0.98x` non-trap
    or `1.15x` trap past `~60-120d`) so aging un-graduated `TIER2` lessons yield fairly to strong `TIER3` truth
    while `TIER0`/`TIER1` remain `0%` decay and reinforcement restores recency.
    """
    if tier != "TIER2" or not bool(MEMORY_SCORING_CONFIG.get("enable_tier2_taper", True)):
        return raw_w_tier
    near_misses = int(hit_entry.get("regression_near_misses", 0)) if hit_entry else 0
    drilldowns = int(hit_entry.get("drilldown_count", 0)) if hit_entry else 0
    dd_dates = hit_entry.get("drilldown_dates", []) if hit_entry else ()
    candidate_dates: list[str] = []
    if dd_dates and isinstance(dd_dates, list):
        candidate_dates.extend(str(d) for d in dd_dates if _ISO_DATE_EXACT_RE.match(str(d)))
    m_dt = _ISO_DATE_SEARCH_RE.search(title_or_location or "")
    if m_dt:
        candidate_dates.append(m_dt.group(1))
    if not candidate_dates:
        return raw_w_tier
    try:
        ref_d = ref_date_obj if ref_date_obj is not None else dt.date.today()
        touch_d = dt.date.fromisoformat(max(candidate_dates))
        raw_days = max(0, (ref_d - touch_d).days)
    except ValueError:
        return raw_w_tier

    eff_age = max(0.0, float(raw_days) - (21.0 * near_misses + 10.0 * drilldowns))
    grace = float(MEMORY_SCORING_CONFIG.get("tier2_taper_grace_days", 14.0))
    if eff_age <= grace:
        return raw_w_tier
    halflife = max(1.0, float(MEMORY_SCORING_CONFIG.get("tier2_taper_halflife_days", 32.0)))
    is_trap = str(archetype or "trap").strip().lower() == "trap"
    floor_w = float(
        MEMORY_SCORING_CONFIG.get("tier2_trap_taper_floor_weight", 1.48)
        if is_trap
        else MEMORY_SCORING_CONFIG.get("tier2_taper_floor_weight", 0.98)
    )
    floor_w = min(raw_w_tier, floor_w)
    decay_f = math.exp(-(eff_age - grace) / halflife)
    return round(floor_w + (raw_w_tier - floor_w) * decay_f, 4)


def _evaluate_promotion_signals(
    tier: str,
    touched_files: list[str],
    hit_entry: dict[str, Any],
) -> list[str]:
    """
    Issue 3C (`3-Signal True Friction Detector`):
    Passive radar listing in `--recall`/`--preflight` NEVER counts as friction.
    Fires only on lower-tier (`TIER3`/`TIER4`) lessons when >= 1 True Friction Signal is met:
      1. `REPEATED_DRILLDOWN`: `>= 2` distinct drill-down dates or `>= 3` explicit `--lesson-id` drill-downs.
      2. `REGRESSION_NEAR_MISS`: `regression_near_misses >= 1` (`Cosine >= 0.65` during `--add-lesson`).
      3. `CROSS_SCRIPT_COUPLING_GROWTH`: Touches `>= 3` distinct `.py` scripts.
    """
    if tier not in ("TIER3", "TIER4"):
        return []
    signals: list[str] = []
    dates = hit_entry.get("drilldown_dates", [])
    d_count = int(hit_entry.get("drilldown_count", 0))
    if len(dates) >= 2 or d_count >= 3:
        signals.append(f"SIGNAL_1_REPEATED_DRILLDOWN (drilldowns={d_count}, distinct_dates={len(dates)})")
    near_misses = int(hit_entry.get("regression_near_misses", 0))
    if near_misses >= 1:
        signals.append(f"SIGNAL_2_REGRESSION_NEAR_MISS (count={near_misses})")
    py_scripts = [f for f in touched_files if f.endswith(".py")]
    if d_count >= 1 and len(py_scripts) >= 3:
        signals.append(f"SIGNAL_3_CROSS_SCRIPT_COUPLING (drilldowns={d_count}, scripts={len(py_scripts)}: {', '.join(py_scripts[:4])})")
    return signals


def _parse_lessons_with_line_spans(
    file_path: Path,
    memory_root: Path,
    default_tier: str,
    location_label: str,
    valid_file_basenames: set[str] | None = None,
    exclude_self_basenames: set[str] | None = None,
    include_vectors: bool = True,
    preloaded_text: str | None = None,
    retain_body_lines: bool = False,
) -> list[dict[str, Any]]:
    """Parse all `### LL-xxx` / `### 1.x` sections in `file_path` with exact `#Lstart-Lend` line numbers."""
    if preloaded_text is None:
        if not file_path.is_file():
            return []
        text = file_path.read_text(encoding="utf-8", errors="ignore")
    else:
        text = preloaded_text
    lines = text.splitlines()
    rel_file = file_path.relative_to(memory_root).as_posix()
    entries: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    in_fence = False

    for idx, ln in enumerate(lines, start=1):
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
        if not in_fence:
            if cur is not None and s.startswith("## ") and not s.startswith("### "):
                end_ln = idx - 1
                while end_ln > cur["start_line"] and lines[end_ln - 1].strip() in ("", "---"):
                    end_ln -= 1
                cur["end_line"] = end_ln
                entries.append(cur)
                cur = None
                break
            m_h = LESSON_SEC_HEADING_RE.match(s)
            if m_h:
                if cur is not None:
                    end_ln = idx - 1
                    while end_ln > cur["start_line"] and not lines[end_ln - 1].strip():
                        end_ln -= 1
                    cur["end_line"] = end_ln
                    entries.append(cur)
                lid = m_h.group(1) or m_h.group(2) or ""
                tier_found = m_h.group(3)
                rest_title = m_h.group(4) or ""
                if not tier_found:
                    m_in = _INLINE_TIER_BRACKET_RE.search(rest_title)
                    if m_in:
                        tier_found = m_in.group(1)
                tier_val = tier_found if tier_found in VALID_MEMORY_TIERS else default_tier
                clean_title_raw = _INLINE_TIER_STRIP_RE.sub(" ", rest_title).strip()
                h_arch, _has_h_badge_sp, clean_title = _extract_heading_archetype(clean_title_raw)
                cur = {
                    "id": lid,
                    "tier": tier_val,
                    "heading_archetype": h_arch,
                    "location": location_label,
                    "file": rel_file,
                    "start_line": idx,
                    "end_line": idx,
                    "title": clean_title,
                    "body_lines": [],
                }
                continue
        if cur is not None:
            cur["body_lines"].append(ln)

    if cur is not None:
        end_ln = len(lines)
        while end_ln > cur["start_line"] and not lines[end_ln - 1].strip():
            end_ln -= 1
        cur["end_line"] = end_ln
        entries.append(cur)

    out: list[dict[str, Any]] = []
    excl_lower = {x.lower() for x in (exclude_self_basenames or set())}
    valid_lower = {x.lower() for x in valid_file_basenames} if valid_file_basenames is not None else None
    for item in entries:
        eff_arch = item.get("heading_archetype") or _infer_body_archetype(item["body_lines"])
        item["archetype"] = eff_arch
        full_text = item["title"] + "\n" + "\n".join(item["body_lines"])
        raw_tfiles = _extract_file_tokens(full_text)
        filtered_tfiles: list[str] = []
        for tf in raw_tfiles:
            tfl = tf.lower()
            if tfl in excl_lower or tf.startswith("_"):
                continue
            if valid_lower is not None and tfl not in valid_lower:
                continue
            filtered_tfiles.append(tf)
        if include_vectors:
            id_and_text = f"{item['id']} {full_text}"
            tf_dict = _tokenize_for_bm25(id_and_text)
            ng_dict = _char_ngrams(id_and_text)
            cap_1line = _build_1line_capsule(item)
        else:
            tf_dict = {}
            ng_dict = {}
            cap_1line = _build_1line_capsule(item) if item["tier"] == "TIER0" else ""
        rec_out: dict[str, Any] = {
            "id": item["id"],
            "tier": item["tier"],
            "archetype": eff_arch,
            "scope": _extract_inline_scope(item["body_lines"]),
            "location": item["location"],
            "file": item["file"],
            "line_range": f"#L{item['start_line']}-L{item['end_line']}",
            "start_line": item["start_line"],
            "end_line": item["end_line"],
            "title": item["title"],
            "capsule_1line": cap_1line,
            "touched_files": filtered_tfiles,
            "bm25_tf": tf_dict,
            "char_ngrams": ng_dict,
        }
        if retain_body_lines:
            rec_out["_body_lines"] = list(item["body_lines"])
        out.append(rec_out)
    return out


def _compute_project_scoring_vectors(
    proj_name: str,
    invariants_list: list[dict[str, Any]],
    lessons_with_body: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Single shared vector builder (`S4 BM25F` + `TIER1 -> governing_lls` coupling + `dw_tris`) used by both
    `build_memory_index()` and `_hydrate_entity_vectors_from_markdown()` so warm `.cache/` and cold hydration
    always produce bit-for-bit identical scores while keeping `Directory/<Entity>_memory_index.json` slim.
    """
    gov_ll_to_sub_tf: dict[str, dict[str, int]] = {}
    invariant_bm25_tf: list[dict[str, int]] = []
    invariant_sub_tf: list[dict[str, int]] = []
    for inv in invariants_list:
        sub_name = str(inv.get("subsystem", ""))
        gov_ids = list(inv.get("governing_lls", []))
        gov_str = " ".join(gov_ids)
        row_txt = f"{sub_name} {inv.get('must_keep', '')} {inv.get('retired_bloat', '')} {gov_str}"
        itf = inv.get("bm25_tf") or _tokenize_for_bm25(row_txt)
        stf = _tokenize_for_bm25(sub_name)
        inv["bm25_tf"] = itf
        inv["sub_tf"] = stf
        invariant_bm25_tf.append(itf)
        invariant_sub_tf.append(stf)
        for gid in gov_ids:
            m_tf = gov_ll_to_sub_tf.setdefault(gid, {})
            for kt, vt in stf.items():
                m_tf[kt] = m_tf.get(kt, 0) + vt

    proj_doc_freq: dict[str, int] = {}
    proj_doc_len = 0
    proj_bm25f_len = 0.0
    lesson_vectors: dict[str, dict[str, Any]] = {}
    fallback_vectors: dict[str, dict[str, Any]] = {}

    for l_entry in lessons_with_body:
        lid = str(l_entry.get("id", ""))
        title_s = str(l_entry.get("title", ""))
        b_lines = l_entry.get("_body_lines", [])
        raw_body = title_s + ("\n" + "\n".join(b_lines) if b_lines else "")
        id_and_text = f"{lid} {raw_body}"
        tf_map = l_entry.get("bm25_tf") or _tokenize_for_bm25(id_and_text)
        ng_map = l_entry.get("char_ngrams") or _char_ngrams(id_and_text)
        fq_fc, fb_fc = _extract_qualified_and_bare_files(raw_body, proj_name)
        for tfile in l_entry.get("touched_files", []):
            tb = os.path.basename(tfile).lower()
            if tb:
                fb_fc.add(tb)
        fields = _split_lesson_fields(title_s, lid, raw_body, b_lines)

        z_head = _tokenize_for_bm25(f"{lid} {fields['title']} {' '.join(sorted(fb_fc))}")
        for sk, sv in gov_ll_to_sub_tf.get(lid, {}).items():
            z_head[sk] = z_head.get(sk, 0) + sv
        z_sg = _tokenize_for_bm25(f"{fields['symptom']} {fields['guardrail']}")
        z_rc = _tokenize_for_bm25(fields["root_cause"])
        bm25f_tf: dict[str, float] = {}
        for k, v in z_head.items():
            bm25f_tf[k] = round(bm25f_tf.get(k, 0.0) + 2.5 * v, 3)
        for k, v in z_sg.items():
            bm25f_tf[k] = round(bm25f_tf.get(k, 0.0) + 1.5 * v, 3)
        for k, v in z_rc.items():
            bm25f_tf[k] = round(bm25f_tf.get(k, 0.0) + 1.0 * v, 3)
        for k, v in tf_map.items():
            if k not in bm25f_tf:
                bm25f_tf[k] = round(0.8 * v, 3)

        dw_tris = _extract_word_trigrams(raw_body, unique_words=True)
        proj_doc_len += sum(tf_map.values())
        proj_bm25f_len += sum(bm25f_tf.values())
        for tok in tf_map.keys():
            proj_doc_freq[tok] = proj_doc_freq.get(tok, 0) + 1

        vec_rec = {
            "bm25_tf": tf_map,
            "bm25f_tf": bm25f_tf,
            "char_ngrams": ng_map,
            "dw_tris": dw_tris,
            "fq_fc": sorted(fq_fc),
            "fb_fc": sorted(fb_fc),
        }
        vkey = f"{l_entry.get('location')}:{lid}:{l_entry.get('start_line')}"
        fkey = f"{l_entry.get('location')}:{lid}"
        lesson_vectors[vkey] = vec_rec
        fallback_vectors[fkey] = vec_rec

    n_docs = len(lessons_with_body)
    return {
        "proj_doc_freq": proj_doc_freq,
        "proj_doc_len": proj_doc_len,
        "proj_avg_doc_len": round((proj_doc_len / n_docs) if n_docs else 1.0, 2),
        "proj_avg_bm25f_len": round((proj_bm25f_len / n_docs) if n_docs else 80.0, 2),
        "invariant_bm25_tf": invariant_bm25_tf,
        "invariant_sub_tf": invariant_sub_tf,
        "lesson_vectors": lesson_vectors,
        "fallback_vectors": fallback_vectors,
    }


def build_memory_index(memory_root: Path, entity_filter: str | None = None) -> dict[str, Any]:
    """
    Entity-Partitioned Hybrid Index & Decision Router Builder (`Sprint 3`):
    Writes physical per-entity `Directory/<Entity_Safe>_memory_index.json` and Zero-CLI
    `Directory/<Entity_Safe>_Decision_Router.md` files (`0%` cross-entity index bleed).
    """
    memory_root = memory_root.resolve()
    dir_root = memory_root / "Directory"
    dir_root.mkdir(parents=True, exist_ok=True)
    projects_dir = memory_root / "Projects"
    if not projects_dir.is_dir():
        return {"status": "PASS", "entities_indexed": 0, "index_files": [], "router_files": []}

    profile_path = memory_root / "Profile" / "Decision_Profile.md"
    profile_summary: list[str] = []
    profile_sha_entry: dict[str, Any] | None = None
    if profile_path.is_file():
        p_raw = profile_path.read_text(encoding="utf-8", errors="ignore")
        profile_sha_entry = {
            "sha256": hashlib.sha256(p_raw.encode("utf-8")).hexdigest()[:16],
            "lines": len(p_raw.splitlines()),
            "sections": 0,
        }
        for ln in p_raw.splitlines():
            s = ln.strip()
            if s.startswith("- **") or re.match(r"^\d+\.\s+\*\*", s):
                profile_summary.append(_truncate_markdown_safe(s, 360))

    entities_projects: dict[str, list[Path]] = {}
    for hub in sorted(projects_dir.glob("*/*.md")):
        if hub.stem != hub.parent.name:
            continue
        fm, _ = parse_stdlib_frontmatter(hub.read_text(encoding="utf-8", errors="ignore"))
        ent = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
        if entity_filter and ent.lower() != entity_filter.strip().lower():
            continue
        entities_projects.setdefault(ent, []).append(hub)

    written_indexes: list[str] = []
    written_routers: list[str] = []
    comp_rank = {"cleanroom": 3, "public": 2, "private": 1}

    base_shared_bnames: set[str] = set()
    for shared_root in (HOMUNCULUS_ROOT, memory_root):
        if shared_root.is_dir():
            for _rw, dw, fw in os.walk(shared_root):
                dw[:] = [d for d in dw if d not in IGNORED_TREE_DIRS]
                base_shared_bnames.update(fw)
    repo_bnames_cache: dict[str, set[str]] = {}

    for ent, hubs in sorted(entities_projects.items()):
        ent_safe = sanitize_entity_filename(ent)
        strictest_comp = "private"
        source_sha256_map: dict[str, dict[str, Any]] = {}
        if profile_sha_entry is not None:
            source_sha256_map["Profile/Decision_Profile.md"] = profile_sha_entry

        projects_payload: dict[str, Any] = {}
        doc_freq: dict[str, int] = {}
        total_doc_len = 0
        total_docs = 0

        for hub in hubs:
            proj = hub.stem
            proj_dir = hub.parent
            h_text = hub.read_text(encoding="utf-8", errors="ignore")
            h_fm, _ = parse_stdlib_frontmatter(h_text)
            p_comp = str(h_fm.get("compartment", "private")).strip() or "private"
            if comp_rank.get(p_comp, 1) > comp_rank.get(strictest_comp, 1):
                strictest_comp = p_comp

            # Record SHA-256 provenance for all memory files + paginated book volumes in this project
            ll_path = proj_dir / f"{proj}_Lessons_Learned.md"
            p_books = _iter_project_lesson_files(proj_dir, proj)
            hw_path = proj_dir / f"{proj}_Hardware.md"
            sw_path = proj_dir / f"{proj}_Software.md"
            mfile_texts: dict[Path, str] = {hub: h_text}
            project_mfiles = [hub, *p_books["main"], *p_books["archive"], *p_books["playbooks"], hw_path, sw_path]
            for mfile in project_mfiles:
                if mfile == hub or mfile.is_file():
                    m_raw = mfile_texts.get(mfile)
                    if m_raw is None:
                        m_raw = mfile.read_text(encoding="utf-8", errors="ignore")
                        mfile_texts[mfile] = m_raw
                    _, m_secs, _ = (
                        _parse_lesson_sections(m_raw)
                        if ("Lessons_" in mfile.name or mfile.name.endswith("_Playbooks.md"))
                        else ("", [], "")
                    )
                    source_sha256_map[mfile.relative_to(memory_root).as_posix()] = {
                        "sha256": hashlib.sha256(m_raw.encode("utf-8")).hexdigest()[:16],
                        "lines": len(m_raw.splitlines()),
                        "sections": len(m_secs),
                    }

            invariants_list: list[dict[str, Any]] = []
            if ll_path in mfile_texts:
                ll_text = mfile_texts[ll_path]
                inv_block = extract_marker_block(ll_text, "SUBSYSTEM-INVARIANTS")
                for ln in inv_block.splitlines():
                    s = ln.strip()
                    if not s.startswith("|") or re.match(r"^\|\s*[-:]+\s*\|", s):
                        continue
                    cells = [c.strip() for c in re.split(r"(?<!\\)\|", s.strip("|"))]
                    if len(cells) >= 3 and "Subsystem" not in cells[0] and "Must-Keep" not in cells[1]:
                        inv_scope = _extract_inline_scope(cells[0])
                        sub_raw = re.sub(r"\[scope:\s*[^\]]+\]", "", cells[0], flags=re.IGNORECASE)
                        sub_name = re.sub(r"\*{2,}", "", sub_raw).strip()
                        mk_val = cells[1]
                        rb_val = cells[2]
                        gov_val = cells[3] if len(cells) >= 4 else ""
                        row_txt = f"{sub_name} {mk_val} {rb_val} {gov_val}"
                        invariants_list.append({
                            "subsystem": sub_name,
                            "tier": "TIER1",
                            "scope": inv_scope,
                            "must_keep": mk_val,
                            "retired_bloat": rb_val,
                            "governing_lls": sorted(_extract_invariant_covered_ll_ids(gov_val)),
                            "touched_files": _extract_file_tokens(row_txt),
                            "bm25_tf": _tokenize_for_bm25(row_txt),
                            "sub_tf": _tokenize_for_bm25(sub_name),
                        })

            _, mounted_repo_dir, _, _ = resolve_project_repo_state(memory_root, proj)
            self_hub_names = {
                f"{proj}.md",
                f"{proj}_Lessons_Learned.md",
                f"{proj}_Lessons_Archive.md",
                f"{proj}_Playbooks.md",
                f"{proj}_Software.md",
                f"{proj}_Hardware.md",
            }
            for pf_extra in p_books["main"] + p_books["archive"] + p_books["playbooks"]:
                self_hub_names.add(pf_extra.name)
            valid_repo_bnames: set[str] | None = None
            if mounted_repo_dir is not None and mounted_repo_dir.is_dir():
                r_key = str(mounted_repo_dir.resolve())
                repo_only = repo_bnames_cache.get(r_key)
                if repo_only is None:
                    repo_only = set()
                    for _rw, dw, fw in os.walk(mounted_repo_dir):
                        dw[:] = [d for d in dw if d not in IGNORED_TREE_DIRS]
                        repo_only.update(fw)
                    repo_bnames_cache[r_key] = repo_only
                valid_repo_bnames = base_shared_bnames | repo_only

            lessons_main: list[dict[str, Any]] = []
            for mp_f in p_books["main"]:
                lessons_main.extend(
                    _parse_lessons_with_line_spans(
                        mp_f,
                        memory_root,
                        default_tier="TIER2",
                        location_label="main",
                        valid_file_basenames=valid_repo_bnames,
                        exclude_self_basenames=self_hub_names,
                        preloaded_text=mfile_texts.get(mp_f),
                        retain_body_lines=True,
                    )
                )
            lessons_arch: list[dict[str, Any]] = []
            for ap_f in p_books["archive"]:
                lessons_arch.extend(
                    _parse_lessons_with_line_spans(
                        ap_f,
                        memory_root,
                        default_tier="TIER3",
                        location_label="archive",
                        valid_file_basenames=valid_repo_bnames,
                        exclude_self_basenames=self_hub_names,
                        preloaded_text=mfile_texts.get(ap_f),
                        retain_body_lines=True,
                    )
                )
            lessons_pb: list[dict[str, Any]] = []
            for pb_f in p_books["playbooks"]:
                lessons_pb.extend(
                    _parse_lessons_with_line_spans(
                        pb_f,
                        memory_root,
                        default_tier="TIER2",
                        location_label="playbooks",
                        valid_file_basenames=valid_repo_bnames,
                        exclude_self_basenames=self_hub_names,
                        preloaded_text=mfile_texts.get(pb_f),
                        retain_body_lines=True,
                    )
                )
            all_lessons = lessons_main + lessons_arch + lessons_pb
            computed_vecs = _compute_project_scoring_vectors(proj, invariants_list, all_lessons)
            proj_doc_freq = computed_vecs["proj_doc_freq"]
            proj_doc_len = int(computed_vecs["proj_doc_len"])
            total_doc_len += proj_doc_len
            total_docs += len(all_lessons)
            for tok, df_c in proj_doc_freq.items():
                doc_freq[tok] = doc_freq.get(tok, 0) + df_c

            slim_lessons = [
                {k: v for k, v in l_entry.items() if k not in ("bm25_tf", "char_ngrams", "_body_lines")}
                for l_entry in all_lessons
            ]
            slim_invariants = [
                {k: v for k, v in inv.items() if k not in ("bm25_tf", "sub_tf")}
                for inv in invariants_list
            ]

            projects_payload[proj] = {
                "project": proj,
                "entity": ent,
                "compartment": p_comp,
                "proj_total_docs": len(all_lessons),
                "proj_avg_doc_len": computed_vecs["proj_avg_doc_len"],
                "invariants": slim_invariants,
                "lessons": slim_lessons,
                "_vectors": {
                    "proj_doc_freq": proj_doc_freq,
                    "proj_avg_bm25f_len": computed_vecs["proj_avg_bm25f_len"],
                    "invariant_bm25_tf": computed_vecs["invariant_bm25_tf"],
                    "invariant_sub_tf": computed_vecs["invariant_sub_tf"],
                    "lesson_vectors": computed_vecs["lesson_vectors"],
                },
            }

        vectors_projects_payload: dict[str, Any] = {}
        slim_projects_payload: dict[str, Any] = {}
        for p_k, p_v in projects_payload.items():
            pv_copy = dict(p_v)
            vectors_projects_payload[p_k] = pv_copy.pop("_vectors", {})
            slim_projects_payload[p_k] = pv_copy

        vectors_digest = hashlib.sha256(
            json.dumps({"v": "1.3", "sources": source_sha256_map}, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]
        vectors_cache_rel = f".cache/{ent_safe}_scoring_vectors.json"
        avg_doc_len = (total_doc_len / total_docs) if total_docs > 0 else 1.0

        idx_json_path = dir_root / f"{ent_safe}_memory_index.json"
        existing_idx_obj: dict[str, Any] = {}
        if idx_json_path.is_file():
            try:
                existing_idx_obj = json.loads(idx_json_path.read_text(encoding="utf-8", errors="ignore"))
            except Exception:
                existing_idx_obj = {}

        sync_date = today_iso()
        index_obj = {
            "schema_version": "1.1",
            "entity": ent,
            "compartment": strictest_comp,
            "last_synced": sync_date,
            "total_docs": total_docs,
            "avg_doc_len": round(avg_doc_len, 2),
            "vectors_digest": vectors_digest,
            "vectors_cache_rel": vectors_cache_rel,
            "decision_profile_tier0": profile_summary[:8],
            "source_sha256_map": source_sha256_map,
            "projects": slim_projects_payload,
        }
        if existing_idx_obj:
            cmp_old = {k: v for k, v in existing_idx_obj.items() if k != "last_synced"}
            cmp_new = {k: v for k, v in index_obj.items() if k != "last_synced"}
            if cmp_old == cmp_new and "last_synced" in existing_idx_obj:
                index_obj["last_synced"] = existing_idx_obj["last_synced"]

        rendered_json = json.dumps(index_obj, indent=2, sort_keys=True) + "\n"
        if not idx_json_path.is_file() or idx_json_path.read_text(encoding="utf-8", errors="ignore") != rendered_json:
            atomic_write_text(idx_json_path, rendered_json)
        written_indexes.append(str(idx_json_path))

        vectors_obj = {
            "schema_version": "1.3",
            "entity": ent,
            "vectors_digest": vectors_digest,
            "doc_freq": doc_freq,
            "projects": vectors_projects_payload,
        }
        vec_cache_path = memory_root / ".cache" / f"{ent_safe}_scoring_vectors.json"
        try:
            rendered_vecs = json.dumps(vectors_obj, sort_keys=True, separators=(",", ":")) + "\n"
            if not vec_cache_path.is_file() or vec_cache_path.read_text(encoding="utf-8", errors="ignore") != rendered_vecs:
                atomic_write_text(vec_cache_path, rendered_vecs)
        except OSError:
            pass
        _ENTITY_INDEX_MEMO.pop((str(idx_json_path.resolve()), ent_safe), None)
        _CONTEXT_FABRIC_MEMO.pop((str(memory_root), ent_safe), None)

        # Write Zero-CLI `Directory/<Entity_Safe>_Decision_Router.md`
        router_path = dir_root / f"{ent_safe}_Decision_Router.md"
        r_lines = [
            "---",
            f'title: "{ent} — Zero-CLI Front-of-Decision Memory Router"',
            f'entity: "{ent}"',
            f'compartment: "{strictest_comp}"',
            'type: "decision-router"',
            'authoritative: false',
            f'last_synced: "{today_iso()}"',
            "---",
            "",
            f"# 🧭 `{ent}` — Front-of-Decision Memory Router (`TIER0`–`TIER4`)",
            "",
            "> **Zero-CLI & Turn-1 Decision Radar**: Maintained automatically by `sync_memory.py`. "
            "Lists `TIER0` pinned laws, `TIER1` subsystem invariants, and `1-Line Radar Capsules` for `"
            + ent
            + "` projects. Use `sync_memory.py --project <P> --recall \"<query>\"` in CLI sessions or scan this table directly in Zero-CLI web sessions.",
            "",
            "---",
            "",
            "## 1. `TIER0` Co-Engineering Decision Profile",
            "",
        ]
        for p_line in profile_summary[:6]:
            r_lines.append(p_line)
        r_lines.extend(["", "---", "", "## 2. Project Lesson Radar Capsules (`TIER0`–`TIER4`)", ""])
        for proj_name, pdata in sorted(slim_projects_payload.items()):
            r_lines.append(f"### [`{proj_name}`](../Projects/{proj_name}/{proj_name}.md)")
            r_lines.append("")
            r_lines.append("| ID | Tier | Location | Touched Files | 1-Line Radar Capsule |")
            r_lines.append("| :--- | :---: | :--- | :--- | :--- |")
            for l_item in pdata["lessons"]:
                if l_item["tier"] == "TIER5":
                    continue
                t_files = ", ".join(f"`{f}`" for f in l_item["touched_files"][:3]) or "—"
                rel_link = f"../{l_item['file']}{l_item['line_range']}"
                cap_clean = l_item["capsule_1line"].replace("|", "\\|")
                scope_lbl = f" (`{l_item['scope']}`)" if l_item.get("scope") else ""
                r_lines.append(
                    f"| **`{l_item['id']}`** | `{l_item['tier']}`{scope_lbl} | [`{os.path.basename(l_item['file'])}{l_item['line_range']}`]({rel_link}) | {t_files} | {cap_clean} |"
                )
            r_lines.append("")
        rendered_router = "\n".join(r_lines).rstrip() + "\n"
        existing_router = router_path.read_text(encoding="utf-8", errors="ignore") if router_path.is_file() else ""
        if _strip_last_synced_line(existing_router) != _strip_last_synced_line(rendered_router):
            atomic_write_text(router_path, rendered_router)
        written_routers.append(str(router_path))

    return {
        "status": "PASS",
        "entities_indexed": len(entities_projects),
        "index_files": written_indexes,
        "router_files": written_routers,
    }


def check_manual_memory_edits(
    memory_root: Path,
    project_name: str,
    repo_override: Path | None = None,
    _preloaded: tuple[Path, dict[str, Any], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Issue 3B (`AI/CLI-Preferred Memory Contract & Manual-Edit Impact Detector`):
    Detects if `<Project>_Lessons_Learned.md`, `Archive/<Project>_Lessons_Archive.md`, or `<Project>.md`
    was hand-edited outside `sync_memory.py`, computes the impact delta, and checks for structural issues.
    """
    if _preloaded is not None:
        hub_path, fm, idx_data = _preloaded
        canonical_proj = hub_path.stem
        ent = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
        ent_safe = sanitize_entity_filename(ent)
        if not idx_data:
            return {"status": "CLEAN", "manual_edits_detected": False, "drifted_files": [], "structural_impacts": []}
    else:
        memory_root = memory_root.resolve()
        hub_path, _repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
        canonical_proj = hub_path.stem
        ent = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
        ent_safe = sanitize_entity_filename(ent)
        idx_path = memory_root / "Directory" / f"{ent_safe}_memory_index.json"
        if not idx_path.is_file():
            try:
                build_memory_index(memory_root, entity_filter=ent)
            except OSError:
                pass
        if not idx_path.is_file():
            return {"status": "CLEAN", "manual_edits_detected": False, "drifted_files": [], "structural_impacts": []}
        idx_data = _load_entity_index_with_vectors(memory_root, ent)
    sha_map = idx_data.get("source_sha256_map", {})
    proj_dir = hub_path.parent
    ll_path = proj_dir / f"{canonical_proj}_Lessons_Learned.md"
    arch_path = proj_dir / "Archive" / f"{canonical_proj}_Lessons_Archive.md"
    pb_path = proj_dir / f"{canonical_proj}_Playbooks.md"

    drifted_files: list[dict[str, Any]] = []
    structural_impacts: list[str] = []

    for mfile in (hub_path, ll_path, arch_path, pb_path):
        if not mfile.is_file():
            continue
        rel_p = mfile.relative_to(memory_root).as_posix()
        raw_txt, raw_lines_tup, live_sha, _fm_unused = _get_cached_file_snapshot(mfile)
        rec = sha_map.get(rel_p)
        if rec and rec.get("sha256") != live_sha:
            live_lines = len(raw_lines_tup)
            _, live_secs, _ = (
                _parse_lesson_sections(raw_txt)
                if ("Lessons_" in mfile.name or mfile.name.endswith("_Playbooks.md"))
                else ("", [], "")
            )
            line_delta = live_lines - int(rec.get("lines", live_lines))
            sec_delta = len(live_secs) - int(rec.get("sections", len(live_secs)))
            drifted_files.append({
                "file": rel_p,
                "recorded_sha256": rec.get("sha256"),
                "live_sha256": live_sha,
                "line_delta": line_delta,
                "section_delta": sec_delta,
            })
            if "Lessons_" in mfile.name or mfile.name.endswith("_Playbooks.md"):
                # Check actual `### LL-xxx` heading lines for missing explicit `[TIER0..5]` badges (never match table rows)
                untagged: list[str] = []
                in_fence_chk = False
                for raw_ln in raw_lines_tup:
                    s_chk = raw_ln.strip()
                    if s_chk.startswith("```"):
                        in_fence_chk = not in_fence_chk
                        continue
                    if in_fence_chk:
                        continue
                    mh_chk = LESSON_SEC_HEADING_RE.match(s_chk)
                    if mh_chk:
                        h_id = mh_chk.group(1) or mh_chk.group(2) or ""
                        has_badge = bool(mh_chk.group(3) or re.search(r"\[(TIER[0-5])\]", mh_chk.group(4) or ""))
                        if h_id and not has_badge:
                            untagged.append(h_id)
                if untagged:
                    structural_impacts.append(
                        f"`{mfile.name}` contains hand-edited section(s) missing explicit `[TIER0..5]` gravity badges: {', '.join(untagged)}."
                    )
                max_ll_secs_m = int(MEMORY_SCORING_CONFIG.get("lessons_active_max_sections", 12))
                if mfile == ll_path and len(live_secs) > max_ll_secs_m:
                    structural_impacts.append(
                        f"`{mfile.name}` has `{len(live_secs)}` active full-context sections (`> {max_ll_secs_m}` ceiling)."
                    )
            structural_impacts.append(
                f"`{rel_p}` was modified outside `sync_memory.py` (`line_delta={line_delta:+d}`, `section_delta={sec_delta:+d}`); "
                f"`{ent_safe}_memory_index.json` line anchors and BM25 vectors require synchronization."
            )

    return {
        "status": "MANUAL_EDIT_DETECTED" if drifted_files else "CLEAN",
        "project": canonical_proj,
        "entity": ent,
        "manual_edits_detected": bool(drifted_files),
        "drifted_files": drifted_files,
        "structural_impacts": structural_impacts,
        "remediation_cmd": (
            f"python3 {Path(__file__).resolve().as_posix()} --memory-root {memory_root.as_posix()} "
            f"--project {canonical_proj} --repair-memory"
        ),
    }


def repair_project_memory(
    memory_root: Path,
    project_name: str,
    repo_override: Path | None = None,
) -> dict[str, Any]:
    r"""
    Cooperative Memory Repair & Re-Indexer (`--repair-memory` — Issue 3B):
      1. Inspects manual hand-edits via `check_manual_memory_edits()`.
      2. Normalizes all `### \`LL-xxx\` [TIERx]` headings in `<Project>_Lessons_Learned.md` and `Archive/`.
      3. Resolves any cross-tier duplicate `LL-xxx` sections (keeping the active main version).
      4. Repairs relative Markdown links inside `Archive/<Project>_Lessons_Archive.md`.
      5. Rebuilds `Directory/<Entity_Safe>_memory_index.json` and `<Entity_Safe>_Decision_Router.md`.
    """
    memory_root = memory_root.resolve()
    pre_check = check_manual_memory_edits(memory_root, project_name, repo_override)
    hub_path, _repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    ent = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
    ll_path = hub_path.parent / f"{canonical_proj}_Lessons_Learned.md"
    arch_path = hub_path.parent / "Archive" / f"{canonical_proj}_Lessons_Archive.md"

    repaired_actions: list[str] = []
    if ll_path.is_file():
        m_txt = ll_path.read_text(encoding="utf-8")
        m_pref, m_secs, m_suf = _parse_lesson_sections(m_txt, default_tier="TIER2")
        main_ids = {s["id"] for s in m_secs}
        norm_m = _render_lesson_file(m_pref, m_secs, m_suf)
        if norm_m != m_txt:
            norm_m = update_frontmatter_fields(norm_m, {"last_synced": today_iso()})
            ll_path.write_text(norm_m, encoding="utf-8")
            repaired_actions.append(f"Normalized `[TIERx]` section headings in `{ll_path.name}`.")

        if arch_path.is_file():
            a_txt = arch_path.read_text(encoding="utf-8")
            a_pref, a_secs, a_suf = _parse_lesson_sections(a_txt, default_tier="TIER3")
            dedup_a_secs: list[dict[str, Any]] = []
            for asec in a_secs:
                if asec["id"] in main_ids:
                    repaired_actions.append(
                        f"Removed duplicate `{asec['id']}` from `{arch_path.name}` (already active in `{ll_path.name}`)."
                    )
                    continue
                adj_b = _adjust_relative_links("\n".join(asec["body_lines"]), ll_path.parent, arch_path.parent)
                asec["body_lines"] = adj_b.splitlines()
                dedup_a_secs.append(asec)
            norm_a = _render_lesson_file(a_pref, dedup_a_secs, a_suf)
            if norm_a != a_txt:
                norm_a = update_frontmatter_fields(norm_a, {"last_synced": today_iso()})
                _write_protected_archive(arch_path, norm_a)
                repaired_actions.append(f"Normalized headings and relative links in `Archive/{arch_path.name}`.")

    pb_path = hub_path.parent / f"{canonical_proj}_Playbooks.md"
    if pb_path.is_file():
        pb_txt = pb_path.read_text(encoding="utf-8")
        pb_pref, pb_secs, pb_suf = _parse_lesson_sections(pb_txt, default_tier="TIER2")
        if pb_secs:
            norm_pb = _render_lesson_file(pb_pref, pb_secs, pb_suf)
            if norm_pb != pb_txt:
                norm_pb = update_frontmatter_fields(norm_pb, {"last_synced": today_iso()})
                pb_path.write_text(norm_pb, encoding="utf-8")
                repaired_actions.append(f"Normalized `[TIERx]` section headings in `{pb_path.name}`.")

    idx_res = build_memory_index(memory_root, entity_filter=ent)
    repaired_actions.append(f"Rebuilt `{ent}` hybrid memory index and decision router (`source_sha256_map` synced).")
    return {
        "status": "PASS",
        "project": canonical_proj,
        "entity": ent,
        "prior_manual_edits": pre_check["drifted_files"],
        "prior_structural_impacts": pre_check["structural_impacts"],
        "repaired_actions": repaired_actions,
        "index_files": idx_res["index_files"],
    }


def _load_shared_shelf_entries(
    memory_root: Path,
    shelf_name: str,
    book_files: dict[str, list[Path]],
    memo_cache: dict[str, tuple[str, dict[str, Any]]],
    active_loc: str,
    archive_loc: str,
) -> dict[str, Any]:
    """Load and vectorize all paginated volumes of a shared shelf (`Principles/` or `Host_Runtime/`) with SHA-16 memoization."""
    memory_root = memory_root.resolve()
    active_paths = book_files.get("active", [])
    archive_paths = book_files.get("archive", [])
    snaps: list[tuple[Path, str, str, str]] = []
    sigs: list[str] = []
    for p_f in active_paths:
        txt, _lines, sha, _fm = _get_cached_file_snapshot(p_f)
        if sha:
            snaps.append((p_f, txt, "TIER2", active_loc))
            sigs.append(f"A:{p_f.name}:{sha}")
    for p_f in archive_paths:
        txt, _lines, sha, _fm = _get_cached_file_snapshot(p_f)
        if sha:
            snaps.append((p_f, txt, "TIER3", archive_loc))
            sigs.append(f"R:{p_f.name}:{sha}")

    memo_k = os.path.abspath(os.fspath(memory_root))
    comb_sig = "|".join(sigs) if sigs else "NONE"
    prev = memo_cache.get(memo_k)
    if prev is not None and prev[0] == comb_sig:
        return prev[1]

    if not snaps:
        empty_b: dict[str, Any] = {
            "entries": [],
            "proj_doc_freq": {},
            "proj_total_docs": 0,
            "proj_avg_bm25f_len": 80.0,
        }
        memo_cache[memo_k] = (comb_sig, empty_b)
        return empty_b

    excl_self = {p.name.lower() for p, _t, _dt, _loc in snaps}
    entries_wb: list[dict[str, Any]] = []
    for p_f, txt, def_t, loc_lbl in snaps:
        entries_wb.extend(
            _parse_lessons_with_line_spans(
                p_f,
                memory_root,
                default_tier=def_t,
                location_label=loc_lbl,
                exclude_self_basenames=excl_self,
                include_vectors=True,
                preloaded_text=txt,
                retain_body_lines=True,
            )
        )
    vec_bundle = _compute_project_scoring_vectors(shelf_name, [], entries_wb)
    l_vecs = vec_bundle.get("lesson_vectors", {})
    out_entries: list[dict[str, Any]] = []
    for item in entries_wb:
        vkey = f"{item.get('location')}:{item.get('id')}:{item.get('start_line')}"
        vrec = l_vecs.get(vkey, {})
        merged = {k: v for k, v in item.items() if k != "_body_lines"}
        merged.update(vrec)
        out_entries.append(merged)

    bundle = {
        "entries": out_entries,
        "proj_doc_freq": vec_bundle.get("proj_doc_freq", {}),
        "proj_total_docs": max(1, int(vec_bundle.get("proj_total_docs", len(out_entries) or 1))),
        "proj_avg_bm25f_len": float(vec_bundle.get("proj_avg_bm25f_len", 80.0)) or 80.0,
    }
    if len(memo_cache) >= 32:
        memo_cache.pop(next(iter(memo_cache)), None)
    memo_cache[memo_k] = (comb_sig, bundle)
    return bundle


def _load_principles_entries(memory_root: Path) -> dict[str, Any]:
    """Load and vectorize paginated `<memory_root>/Principles/` (`Engineering_Principles*.md`)."""
    return _load_shared_shelf_entries(
        memory_root,
        "Principles",
        _iter_principles_files(memory_root),
        _PRINCIPLES_MEMO,
        "principles",
        "principles_archive",
    )


def _load_host_runtime_entries(memory_root: Path) -> dict[str, Any]:
    """Load and vectorize paginated `<memory_root>/Host_Runtime/` workstation & local-model runtime entries."""
    return _load_shared_shelf_entries(
        memory_root,
        "Host_Runtime",
        _iter_host_runtime_files(memory_root),
        _HOST_RUNTIME_MEMO,
        "host_runtime",
        "host_runtime_archive",
    )


def query_lesson_by_id(
    memory_root: Path,
    project_name: str,
    lesson_id: str,
    repo_override: Path | None = None,
    record_telemetry: bool = True,
) -> dict[str, Any]:
    """
    On-Demand Full-Context Lesson Reader (`--lesson-id <LL-xxx|PRIN-xxx>` — Issue 3A & Issue 3C):
    Fetches the complete Full-Context narrative for `<LL-xxx>`, `<PB-xxx>`, or `<PRIN-xxx>`,
    records an explicit drill-down in `.cache/hit_telemetry.json`, and evaluates the 3-Signal True Friction Detector.
    """
    memory_root = memory_root.resolve()
    lid = lesson_id.strip()
    lid_low = lid.lower()

    def _hydrate_shared_match(matched_e: dict[str, Any], shelf_proj: str, tel_bucket: str, mode_tag: str, hdr_label: str) -> dict[str, Any]:
        src_p = memory_root / matched_e["file"]
        _ptxt, p_lines, _psha, _pfm = _get_cached_file_snapshot(src_p)
        p_block = "\n".join(p_lines[matched_e["start_line"] - 1 : matched_e["end_line"]])
        hit_data = _load_hit_telemetry(memory_root)
        existing_ph = (hit_data.get(tel_bucket) or {}).get(matched_e["id"])
        if record_telemetry:
            p_hits = hit_data.setdefault(tel_bucket, {})
            ph_entry = p_hits.setdefault(
                matched_e["id"],
                {"drilldown_count": 0, "drilldown_dates": [], "regression_near_misses": 0},
            )
            ph_entry["drilldown_count"] = int(ph_entry.get("drilldown_count", 0)) + 1
            p_dates = list(ph_entry.get("drilldown_dates", []))
            t_iso = today_iso()
            if t_iso not in p_dates:
                p_dates.append(t_iso)
            ph_entry["drilldown_dates"] = p_dates
            _save_hit_telemetry(memory_root, hit_data)
        else:
            ph_entry = dict(existing_ph) if isinstance(existing_ph, dict) else {"drilldown_count": 0, "drilldown_dates": [], "regression_near_misses": 0}
            p_dates = list(ph_entry.get("drilldown_dates", []))
        eff_proj = (project_name or "").strip() or shelf_proj
        return {
            "status": "PASS",
            "project": eff_proj,
            "matched_project": shelf_proj,
            "entity": "shared",
            "lesson_id": matched_e["id"],
            "tier": matched_e["tier"],
            "archetype": matched_e.get("archetype", "trap"),
            "location": matched_e["location"],
            "hydration_mode": mode_tag,
            "source_anchor": f"{matched_e['file']}{matched_e['line_range']}",
            "drilldown_count": ph_entry["drilldown_count"],
            "distinct_drilldown_dates": len(p_dates),
            "promotion_signals": [],
            "header": (
                f"=== 📖 {hdr_label}: {matched_e['id']} [{matched_e['tier']}] "
                f"({matched_e['file']}{matched_e['line_range']}) ==="
            ),
            "content": p_block,
        }

    # Fast-path for project-agnostic cross-cutting `PRIN-*` entries (works with or without `--project`)
    if lid_low.startswith("prin-"):
        prin_bundle = _load_principles_entries(memory_root)
        matched_p = next((e for e in prin_bundle.get("entries", []) if str(e.get("id", "")).lower() == lid_low), None)
        eff_proj = (project_name or "").strip() or "Principles"
        if matched_p is None:
            return {
                "status": "FAIL",
                "project": eff_proj,
                "lesson_id": lid,
                "header": f"=== [FAIL] Principle `{lid}` not found in `Principles/` ===",
                "content": "",
            }
        return _hydrate_shared_match(matched_p, "Principles", "__principles__", "o1_principles_span", "Full-Context Principle Drill-Down")

    # Fast-path for `LL-HOST-*` or when `--project` is omitted / `Host_Runtime`
    if lid_low.startswith("ll-host-") or (project_name or "").strip().lower() in ("host_runtime", ""):
        hr_bundle = _load_host_runtime_entries(memory_root)
        matched_hr = next((e for e in hr_bundle.get("entries", []) if str(e.get("id", "")).lower() == lid_low), None)
        if matched_hr is not None:
            return _hydrate_shared_match(matched_hr, "Host_Runtime", "__host_runtime__", "o1_host_runtime_span", "Full-Context Host Runtime Drill-Down")
        if (project_name or "").strip().lower() in ("host_runtime", ""):
            return {
                "status": "FAIL",
                "project": (project_name or "").strip() or "Host_Runtime",
                "lesson_id": lid,
                "header": f"=== [FAIL] Host Runtime entry `{lid}` not found in `Host_Runtime/` ===",
                "content": "",
            }

    hub_path, _repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    ent = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
    ll_path = hub_path.parent / f"{canonical_proj}_Lessons_Learned.md"
    arch_path = hub_path.parent / "Archive" / f"{canonical_proj}_Lessons_Archive.md"
    pb_path = hub_path.parent / f"{canonical_proj}_Playbooks.md"

    matched: dict[str, Any] | None = None
    matched_proj = canonical_proj
    full_block: str | None = None
    hydration_mode = "parsed_fallback"

    # O(1) Self-Verifying Index Span Fast Path (`v0.3.0`):
    # Resolves `(file, start_line, end_line)` from memoized `<Entity>_memory_index.json` when SHA-256 & heading match.
    idx_data = _load_entity_index_with_vectors(memory_root, ent)
    sha_map = idx_data.get("source_sha256_map", {}) if isinstance(idx_data, dict) else {}
    projs_idx = idx_data.get("projects", {}) if isinstance(idx_data, dict) else {}

    def _try_o1_span(l_cand: dict[str, Any]) -> str | None:
        rel_f = str(l_cand.get("file", "")).strip()
        s_ln = int(l_cand.get("start_line", 0) or 0)
        e_ln = int(l_cand.get("end_line", 0) or 0)
        if not rel_f or s_ln < 1 or e_ln < s_ln:
            return None
        cand_fp = memory_root / rel_f
        if not cand_fp.is_file():
            return None
        _ntxt, src_lines_tup, live_sha, _fm_u = _get_cached_file_snapshot(cand_fp)
        if e_ln > len(src_lines_tup):
            return None
        rec_sha = str((sha_map.get(rel_f) or {}).get("sha256", ""))
        if not rec_sha or rec_sha != live_sha:
            return None
        mh_first = LESSON_SEC_HEADING_RE.match(src_lines_tup[s_ln - 1].strip())
        if not mh_first:
            return None
        found_id = (mh_first.group(1) or mh_first.group(2) or "").strip()
        if found_id.lower() != str(l_cand.get("id", "")).lower():
            return None
        return "\n".join(src_lines_tup[s_ln - 1 : e_ln])

    if canonical_proj in projs_idx:
        for l_cand in projs_idx[canonical_proj].get("lessons", []):
            if str(l_cand.get("id", "")).lower() == lid_low:
                o1_txt = _try_o1_span(l_cand)
                if o1_txt is not None:
                    matched = l_cand
                    matched_proj = canonical_proj
                    full_block = o1_txt
                    hydration_mode = "o1_index_span"
                break

    if matched is None and projs_idx:
        for s_proj in sorted(projs_idx.keys()):
            if s_proj == canonical_proj:
                continue
            s_pdata = projs_idx[s_proj]
            if str(s_pdata.get("entity", "")).strip().lower() != ent.lower():
                continue
            for l_cand in s_pdata.get("lessons", []):
                if str(l_cand.get("id", "")).lower() == lid_low:
                    o1_txt = _try_o1_span(l_cand)
                    if o1_txt is not None:
                        matched = l_cand
                        matched_proj = s_proj
                        full_block = o1_txt
                        hydration_mode = "o1_index_span"
                    break
            if matched is not None:
                break

    # Automatic Full-Parse Fallback across ALL paginated pages when unindexed or hand-edited out-of-band (`rec_sha != live_sha`)
    if matched is None:
        c_books = _iter_project_lesson_files(hub_path.parent, canonical_proj)
        all_entries: list[dict[str, Any]] = []
        for mf in c_books["main"]:
            all_entries.extend(_parse_lessons_with_line_spans(mf, memory_root, default_tier="TIER2", location_label="main", include_vectors=False))
        for af in c_books["archive"]:
            all_entries.extend(_parse_lessons_with_line_spans(af, memory_root, default_tier="TIER3", location_label="archive", include_vectors=False))
        for pf_b in c_books["playbooks"]:
            all_entries.extend(_parse_lessons_with_line_spans(pf_b, memory_root, default_tier="TIER2", location_label="playbooks", include_vectors=False))
        for entry in all_entries:
            if entry["id"].lower() == lid_low:
                matched = entry
                matched_proj = canonical_proj
                break

    # Option #1: If not in `canonical_proj`, search same-entity companion projects (`0%` cross-entity bleed)
    if matched is None:
        projects_dir = memory_root / "Projects"
        if projects_dir.is_dir():
            for sib_hub in sorted(projects_dir.glob("*/*.md")):
                if sib_hub.stem != sib_hub.parent.name or sib_hub.stem == canonical_proj:
                    continue
                _stxt, _slines, _ssha, sib_fm = _get_cached_file_snapshot(sib_hub)
                sib_ent = str(sib_fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
                if sib_ent.lower() != ent.lower():
                    continue
                s_proj = sib_hub.stem
                s_books = _iter_project_lesson_files(sib_hub.parent, s_proj)
                s_entries: list[dict[str, Any]] = []
                for mf in s_books["main"]:
                    s_entries.extend(_parse_lessons_with_line_spans(mf, memory_root, default_tier="TIER2", location_label="main", include_vectors=False))
                for af in s_books["archive"]:
                    s_entries.extend(_parse_lessons_with_line_spans(af, memory_root, default_tier="TIER3", location_label="archive", include_vectors=False))
                for pf_b in s_books["playbooks"]:
                    s_entries.extend(_parse_lessons_with_line_spans(pf_b, memory_root, default_tier="TIER2", location_label="playbooks", include_vectors=False))
                for s_entry in s_entries:
                    if s_entry["id"].lower() == lid_low:
                        matched = s_entry
                        matched_proj = s_proj
                        break
                if matched is not None:
                    break

    # Also check shared `Host_Runtime/` shelf when querying e.g. a migrated `LL-WS-*` or `LL-HOST-*` inside a project
    if matched is None:
        hr_bundle = _load_host_runtime_entries(memory_root)
        matched_hr2 = next((e for e in hr_bundle.get("entries", []) if str(e.get("id", "")).lower() == lid_low), None)
        if matched_hr2 is not None:
            return _hydrate_shared_match(matched_hr2, "Host_Runtime", "__host_runtime__", "o1_host_runtime_span", "Full-Context Host Runtime Drill-Down")

    if matched is None:
        return {
            "status": "FAIL",
            "project": canonical_proj,
            "lesson_id": lid,
            "header": f"=== [FAIL] Lesson/Playbook `{lid}` not found in `{canonical_proj}` (or `{ent}` ecosystem) ===",
            "content": "",
        }

    if full_block is None:
        src_file = memory_root / matched["file"]
        _ntxt, src_lines, _lsha, _fmu = _get_cached_file_snapshot(src_file)
        slice_lines = src_lines[matched["start_line"] - 1 : matched["end_line"]]
        full_block = "\n".join(slice_lines)

    # Record explicit drill-down in .cache/hit_telemetry.json only when record_telemetry=True (R0-TM-08)
    hit_data = _load_hit_telemetry(memory_root)
    existing_h = (hit_data.get(matched_proj) or {}).get(matched['id'])
    if record_telemetry:
        proj_hits = hit_data.setdefault(matched_proj, {})
        h_entry = proj_hits.setdefault(
            matched["id"],
            {"drilldown_count": 0, "drilldown_dates": [], "regression_near_misses": 0},
        )
        h_entry["drilldown_count"] = int(h_entry.get("drilldown_count", 0)) + 1
        dates_list = list(h_entry.get("drilldown_dates", []))
        today_s = today_iso()
        if today_s not in dates_list:
            dates_list.append(today_s)
        h_entry["drilldown_dates"] = dates_list
        _save_hit_telemetry(memory_root, hit_data)
    else:
        h_entry = dict(existing_h) if isinstance(existing_h, dict) else {'drilldown_count': 0, 'drilldown_dates': [], 'regression_near_misses': 0}
        dates_list = list(h_entry.get('drilldown_dates', []))

    promo_signals = _evaluate_promotion_signals(matched["tier"], matched["touched_files"], h_entry)
    promo_banner = ""
    if promo_signals:
        promo_banner = (
            f"\n[TIER_PROMOTION_CANDIDATE] Lesson `{matched['id']}` (`{matched['tier']}`) triggered True Friction: "
            f"{'; '.join(promo_signals)}. Consider promoting via: "
            f"`sync_memory.py --project {canonical_proj} --set-tier {matched['id']} TIER2` (or `TIER0`)."
        )

    return {
        "status": "PASS",
        "project": canonical_proj,
        "matched_project": matched_proj,
        "entity": ent,
        "lesson_id": matched["id"],
        "tier": matched["tier"],
        "location": matched["location"],
        "hydration_mode": hydration_mode,
        "source_anchor": f"{matched['file']}{matched['line_range']}",
        "drilldown_count": h_entry["drilldown_count"],
        "distinct_drilldown_dates": len(dates_list),
        "promotion_signals": promo_signals,
        "header": (
            f"=== 📖 Full-Context Lesson Drill-Down: {matched['id']} [{matched['tier']}] "
            f"({matched['file']}{matched['line_range']}) ==="
        ),
        "content": full_block + promo_banner,
    }


def _hydrate_entity_vectors_from_markdown(
    memory_root: Path,
    ent: str,
    idx_data: dict[str, Any],
) -> dict[str, Any]:
    """
    Transparently rebuild BM25F, word-trigram, and 3-gram scoring vectors in-memory from Markdown dossiers
    when `.cache/<Entity_Safe>_scoring_vectors.json` is absent, stale, or on an EROFS mount.
    """
    ent_safe = sanitize_entity_filename(ent)
    doc_freq: dict[str, int] = {}
    vectors_projects_payload: dict[str, Any] = {}

    base_shared_bnames: set[str] = set()
    for shared_root in (HOMUNCULUS_ROOT, memory_root):
        if shared_root.is_dir():
            for _rw, dw, fw in os.walk(shared_root):
                dw[:] = [d for d in dw if d not in IGNORED_TREE_DIRS]
                base_shared_bnames.update(fw)
    repo_bnames_cache: dict[str, set[str]] = {}

    for proj_name, p_data in idx_data.get("projects", {}).items():
        proj_dir = memory_root / "Projects" / proj_name
        ll_path = proj_dir / f"{proj_name}_Lessons_Learned.md"
        arch_path = proj_dir / "Archive" / f"{proj_name}_Lessons_Archive.md"
        pb_path = proj_dir / f"{proj_name}_Playbooks.md"

        _, mounted_repo_dir, _, _ = resolve_project_repo_state(memory_root, proj_name)
        self_hub_names = {
            f"{proj_name}.md",
            f"{proj_name}_Lessons_Learned.md",
            f"{proj_name}_Lessons_Archive.md",
            f"{proj_name}_Playbooks.md",
            f"{proj_name}_Software.md",
            f"{proj_name}_Hardware.md",
        }
        valid_repo_bnames: set[str] | None = None
        if mounted_repo_dir is not None and mounted_repo_dir.is_dir():
            r_key = str(mounted_repo_dir.resolve())
            repo_only = repo_bnames_cache.get(r_key)
            if repo_only is None:
                repo_only = set()
                for _rw, dw, fw in os.walk(mounted_repo_dir):
                    dw[:] = [d for d in dw if d not in IGNORED_TREE_DIRS]
                    repo_only.update(fw)
                repo_bnames_cache[r_key] = repo_only
            valid_repo_bnames = base_shared_bnames | repo_only

        parsed_all = (
            _parse_lessons_with_line_spans(
                ll_path,
                memory_root,
                default_tier="TIER2",
                location_label="main",
                valid_file_basenames=valid_repo_bnames,
                exclude_self_basenames=self_hub_names,
                retain_body_lines=True,
            )
            + _parse_lessons_with_line_spans(
                arch_path,
                memory_root,
                default_tier="TIER3",
                location_label="archive",
                valid_file_basenames=valid_repo_bnames,
                exclude_self_basenames=self_hub_names,
                retain_body_lines=True,
            )
            + _parse_lessons_with_line_spans(
                pb_path,
                memory_root,
                default_tier="TIER2",
                location_label="playbooks",
                valid_file_basenames=valid_repo_bnames,
                exclude_self_basenames=self_hub_names,
                retain_body_lines=True,
            )
        )
        invariants_ref = p_data.get("invariants", [])
        computed_vecs = _compute_project_scoring_vectors(proj_name, invariants_ref, parsed_all)
        proj_doc_freq = computed_vecs["proj_doc_freq"]
        for tok, df_c in proj_doc_freq.items():
            doc_freq[tok] = doc_freq.get(tok, 0) + df_c

        p_data["proj_doc_freq"] = proj_doc_freq
        p_data["proj_avg_bm25f_len"] = computed_vecs["proj_avg_bm25f_len"]
        exact_map = computed_vecs["lesson_vectors"]
        fallback_map = computed_vecs["fallback_vectors"]
        lesson_vectors_out: dict[str, dict[str, Any]] = {}
        for l_item in p_data.get("lessons", []):
            vkey = f"{l_item.get('location')}:{l_item.get('id')}:{l_item.get('start_line')}"
            fkey = f"{l_item.get('location')}:{l_item.get('id')}"
            vec = exact_map.get(vkey) or fallback_map.get(fkey)
            if vec is None:
                synth_txt = f"{l_item.get('id', '')} {l_item.get('title', '')} {l_item.get('capsule_1line', '')}"
                tf_s = _tokenize_for_bm25(synth_txt)
                vec = {
                    "bm25_tf": tf_s,
                    "bm25f_tf": {k: float(v) for k, v in tf_s.items()},
                    "char_ngrams": _char_ngrams(synth_txt),
                    "dw_tris": _extract_word_trigrams(synth_txt, unique_words=True),
                    "fq_fc": [],
                    "fb_fc": list(l_item.get("touched_files", [])),
                }
            l_item["bm25_tf"] = vec["bm25_tf"]
            l_item["bm25f_tf"] = vec.get("bm25f_tf") or vec["bm25_tf"]
            l_item["char_ngrams"] = vec["char_ngrams"]
            l_item["dw_tris"] = vec.get("dw_tris", [])
            l_item["_dw_sets"] = tuple(frozenset(g) for g in l_item["dw_tris"])
            l_item["fq_fc"] = vec.get("fq_fc", [])
            l_item["fb_fc"] = vec.get("fb_fc", list(l_item.get("touched_files", [])))
            lesson_vectors_out[vkey] = vec

        inv_tfs = computed_vecs["invariant_bm25_tf"]
        inv_subs = computed_vecs["invariant_sub_tf"]
        for i_idx, inv in enumerate(invariants_ref):
            inv["bm25_tf"] = inv_tfs[i_idx] if i_idx < len(inv_tfs) else _tokenize_for_bm25(str(inv.get("subsystem", "")))
            inv["sub_tf"] = inv_subs[i_idx] if i_idx < len(inv_subs) else _tokenize_for_bm25(str(inv.get("subsystem", "")))

        vectors_projects_payload[proj_name] = {
            "proj_doc_freq": proj_doc_freq,
            "proj_avg_bm25f_len": computed_vecs["proj_avg_bm25f_len"],
            "invariant_bm25_tf": inv_tfs,
            "invariant_sub_tf": inv_subs,
            "lesson_vectors": lesson_vectors_out,
        }

    idx_data["doc_freq"] = doc_freq
    vectors_digest = str(idx_data.get("vectors_digest", ""))
    if vectors_digest:
        vec_cache_path = memory_root / ".cache" / f"{ent_safe}_scoring_vectors.json"
        vectors_obj = {
            "schema_version": "1.3",
            "entity": ent,
            "vectors_digest": vectors_digest,
            "doc_freq": doc_freq,
            "projects": vectors_projects_payload,
        }
        try:
            atomic_write_text(
                vec_cache_path,
                json.dumps(vectors_obj, sort_keys=True, separators=(",", ":")) + "\n",
            )
        except OSError:
            pass
    return idx_data


def _load_entity_index_with_vectors(memory_root: Path, ent: str) -> dict[str, Any]:
    """Load slim `Directory/<Entity_Safe>_memory_index.json` and attach `.cache/` `v1.3` scoring vectors (with linearizable memoization)."""
    ent_safe = sanitize_entity_filename(ent)
    idx_path = memory_root / "Directory" / f"{ent_safe}_memory_index.json"
    if not idx_path.is_file():
        try:
            build_memory_index(memory_root, entity_filter=ent)
        except OSError:
            pass
    if not idx_path.is_file():
        return {}

    vec_cache_path = memory_root / ".cache" / f"{ent_safe}_scoring_vectors.json"
    memo_key = (os.path.abspath(os.fspath(idx_path)), ent_safe)
    prev_memo = _ENTITY_INDEX_MEMO.get(memo_key)
    idx_sig = _stat_settled_signature(idx_path, prev_memo[0] if prev_memo else None)
    vec_sig = _stat_settled_signature(vec_cache_path, prev_memo[1] if prev_memo else None)
    if (
        prev_memo is not None
        and idx_sig[5] == prev_memo[0][5]
        and idx_sig[3] == prev_memo[0][3]
        and vec_sig[5] == prev_memo[1][5]
        and vec_sig[3] == prev_memo[1][3]
    ):
        if (idx_sig[4] and not prev_memo[0][4]) or (vec_sig[4] and not prev_memo[1][4]):
            _ENTITY_INDEX_MEMO[memo_key] = (idx_sig, vec_sig, prev_memo[2])
        return prev_memo[2]

    idx_data = json.loads(idx_path.read_text(encoding="utf-8"))
    if "doc_freq" in idx_data:
        _ENTITY_INDEX_MEMO[memo_key] = (idx_sig, vec_sig, idx_data)
        return idx_data

    expected_digest = str(idx_data.get("vectors_digest", ""))
    if vec_cache_path.is_file() and expected_digest:
        try:
            vec_obj = json.loads(vec_cache_path.read_text(encoding="utf-8"))
            if vec_obj.get("schema_version") == "1.3" and vec_obj.get("vectors_digest") == expected_digest:
                idx_data["doc_freq"] = vec_obj.get("doc_freq", {})
                v_projs = vec_obj.get("projects", {})
                for p_name, p_data in idx_data.get("projects", {}).items():
                    pv = v_projs.get(p_name, {})
                    p_data["proj_doc_freq"] = pv.get("proj_doc_freq", {})
                    p_data["proj_avg_bm25f_len"] = pv.get("proj_avg_bm25f_len", p_data.get("proj_avg_doc_len", 80.0))
                    inv_tfs = pv.get("invariant_bm25_tf", [])
                    inv_subs = pv.get("invariant_sub_tf", [])
                    for i_idx, inv in enumerate(p_data.get("invariants", [])):
                        if i_idx < len(inv_tfs):
                            inv["bm25_tf"] = inv_tfs[i_idx]
                        else:
                            row_txt = f"{inv.get('subsystem', '')} {inv.get('must_keep', '')} {inv.get('retired_bloat', '')}"
                            inv["bm25_tf"] = _tokenize_for_bm25(row_txt)
                        if i_idx < len(inv_subs):
                            inv["sub_tf"] = inv_subs[i_idx]
                        else:
                            inv["sub_tf"] = _tokenize_for_bm25(str(inv.get("subsystem", "")))
                    l_vecs = pv.get("lesson_vectors", {})
                    for l_item in p_data.get("lessons", []):
                        vkey = f"{l_item.get('location')}:{l_item.get('id')}:{l_item.get('start_line')}"
                        lv = l_vecs.get(vkey)
                        if lv is None:
                            raise KeyError(vkey)
                        l_item["bm25_tf"] = lv.get("bm25_tf", {})
                        l_item["bm25f_tf"] = lv.get("bm25f_tf") or lv.get("bm25_tf", {})
                        l_item["char_ngrams"] = lv.get("char_ngrams", {})
                        l_item["dw_tris"] = lv.get("dw_tris", [])
                        l_item["_dw_sets"] = tuple(frozenset(g) for g in l_item["dw_tris"])
                        l_item["fq_fc"] = lv.get("fq_fc", [])
                        l_item["fb_fc"] = lv.get("fb_fc", list(l_item.get("touched_files", [])))
                _ENTITY_INDEX_MEMO[memo_key] = (idx_sig, vec_sig, idx_data)
                return idx_data
        except Exception:
            pass

    hydrated = _hydrate_entity_vectors_from_markdown(memory_root, ent, idx_data)
    vec_sig_after = _stat_settled_signature(vec_cache_path, None)
    _ENTITY_INDEX_MEMO[memo_key] = (idx_sig, vec_sig_after, hydrated)
    return hydrated


_DOMAIN_ROUTING_KEYWORDS: dict[str, tuple[str, ...]] = {
    "mechanical": (
        "step", "stl", "cad", "fastener", "insert", "torque", "extrusion", "print",
        "infill", "tpu", "abs", "asa", "gantry", "pneumatic", "bore", "mesh", "enclosure",
    ),
    "electrical": (
        "voltage", "current", "awg", "wire", "molex", "connector", "pinout", "pcb",
        "kicad", "psu", "harness", "solenoid", "power",
    ),
    "firmware": (
        "klipper", "cfg", "mcu", "gcode", "macro", "fan_generic", "heater_fan",
        "stepper", "thermistor", "pin", "firmware",
    ),
    "cabling": (
        "cat6", "cat6a", "patch", "rj45", "fiber", "conduit", "rack", "mdf", "idf", "cable", "vlan",
    ),
    "software": (
        "python", "cli", "script", "json", "schema", "ast", "unittest", "sandbox", "adapter", "gateway", "hook",
    ),
    "docs": (
        "readme", "bom", "assembly_guide", "markdown", "alert", "card", "image", "diagram", "svg", "storefront",
    ),
    "voice": (
        "voice", "cadence", "stylometric", "prose", "tone", "lexicon", "exemplar", "author",
    ),
    "governance": (
        "governance", "compartment", "boundary", "safety", "quarantine", "tbd", "claim", "accuracy", "sudo", "seal",
    ),
}


def _infer_fabric_domain_tags(title_or_path: str, body_sample: str) -> list[str]:
    """Deterministically tag a section/note with routing domains (`mechanical`, `firmware`, `software`, etc.)."""
    blob = f"{title_or_path} {body_sample[:1200]}".lower()
    tokens = set(re.findall(r"[a-z0-9_]+", blob))
    tags: list[str] = []
    for dom, kws in _DOMAIN_ROUTING_KEYWORDS.items():
        if any(kw in tokens or kw in blob for kw in kws):
            tags.append(dom)
    return tags or ["general"]


def _parse_md_table_rows_in_range(
    lines_tup: tuple[str, ...],
    start_marker: str = "",
    end_marker: str = "",
) -> list[tuple[int, list[str], list[str]]]:
    """
    Extract Markdown table rows `(line_no_1based, header_cells, row_cells)` across `lines_tup`
    (optionally scoped inside `<!-- <start_marker> -->` .. `<!-- <end_marker> -->`).
    """
    in_scope = not bool(start_marker)
    in_fence = False
    cur_headers: list[str] = []
    rows_out: list[tuple[int, list[str], list[str]]] = []
    for idx, raw_ln in enumerate(lines_tup, start=1):
        s = raw_ln.strip()
        if start_marker and f"<!-- {start_marker}" in s:
            in_scope = True
            cur_headers = []
            continue
        if end_marker and f"<!-- {end_marker}" in s:
            if start_marker:
                break
        if not in_scope:
            continue
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if not (s.startswith("|") and s.endswith("|")):
            if s and not s.startswith("|"):
                cur_headers = []
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(re.fullmatch(r"[-:\s]*", c) for c in cells):
            continue
        if not cur_headers:
            cur_headers = cells
            continue
        if cells and cells[0].startswith("*("):
            continue
        rows_out.append((idx, list(cur_headers), cells))
    return rows_out


def _parse_h2_sections_with_spans(
    lines_tup: tuple[str, ...],
    fm_end_line: int = 0,
) -> list[dict[str, Any]]:
    """Parse `##` sections with exact `(start_line, end_line)` 1-based line coordinates and quarantine flags."""
    secs: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    in_fence = False
    for idx, raw_ln in enumerate(lines_tup, start=1):
        if idx <= fm_end_line:
            continue
        s = raw_ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
        if not in_fence and s.startswith("## ") and not s.startswith("### "):
            if cur is not None:
                end_ln = idx - 1
                while end_ln > cur["start_line"] and lines_tup[end_ln - 1].strip() in ("", "---"):
                    end_ln -= 1
                cur["end_line"] = end_ln
                secs.append(cur)
            heading_txt = s[3:].strip()
            cur = {
                "heading": heading_txt,
                "start_line": idx,
                "end_line": idx,
                "body_lines": [],
            }
            continue
        if cur is not None:
            cur["body_lines"].append(raw_ln)
    if cur is not None:
        end_ln = len(lines_tup)
        while end_ln > cur["start_line"] and lines_tup[end_ln - 1].strip() in ("", "---"):
            end_ln -= 1
        cur["end_line"] = end_ln
        secs.append(cur)
    return secs


def _frontmatter_end_line(lines_tup: tuple[str, ...]) -> int:
    if lines_tup and lines_tup[0].strip() == "---":
        for idx in range(1, len(lines_tup)):
            if lines_tup[idx].strip() == "---":
                return idx + 1
    return 0


def _classify_hub_section_key(heading: str, body_txt: str) -> tuple[str, bool]:
    """Map a Project Hub `##` heading to its canonical lens section key and `(key, is_quarantined)`."""
    h_low = heading.lower()
    if "quarantine" in h_low or "tbd" in h_low or "conflict" in h_low or "<!-- QUARANTINE-ZONE:START -->" in body_txt:
        return ("tbd", True)
    if "handoff" in h_low or "<!-- SESSION-HANDOFF:START -->" in body_txt:
        return ("handoff", True)
    if "companion notes" in h_low or "project navigation" in h_low:
        return ("navigation", False)
    for sec_key, kws in SECTION_HEADING_KEYWORDS.items():
        if sec_key in ("all", "tasks", "lessons", "playbooks", "hardware", "software", "invariants"):
            continue
        if any(k in h_low for k in kws):
            return (sec_key, sec_key in ("tbd", "handoff"))
    return ("architecture", False)


def _resolve_context_fabric_cache_paths(memory_root: Path, ent_safe: str) -> list[Path]:
    """Return primary `<memory_root>/.cache/` sidecar path plus `/tmp` EROFS fallback path."""
    root_hash = hashlib.sha256(str(memory_root.resolve()).encode("utf-8")).hexdigest()[:10]
    tmp_fallback = Path(tempfile.gettempdir()) / "homunculus_context_fabric" / f"{root_hash}_{ent_safe}_context_fabric.json"
    return [
        memory_root / ".cache" / f"{ent_safe}_context_fabric.json",
        tmp_fallback,
    ]


def load_entity_context_fabric(
    memory_root: Path,
    ent: str,
    force_rebuild: bool = False,
) -> dict[str, Any]:
    """
    Multi-Lens Entity Context Fabric Builder & Loader (`v0.3.0`):
      - Indexes Hub sections/specs/hazards/companion topology, `_Hardware.md` CAD/CFG/BOM rows,
        `_Software.md` CLI/symbol/schema rows, entity-filtered `Standards_and_Specs/*.md` + `Decision_Profile.md`,
        and `Projects/<Project>/Extensions/*.md` with `0%` cross-entity bleed and `Quarantine/` exclusion.
      - Uses linearizable `fabric_digest` + in-process `_CONTEXT_FABRIC_MEMO` (`< 0.2ms` warm) + untracked
        `.cache/<Entity_Safe>_context_fabric.json` (`EROFS`-safe fallback to `/tmp` + in-memory).
    """
    memory_root = memory_root.resolve()
    ent_clean = ent.strip() or "Default_Entity"
    ent_low = ent_clean.lower()
    ent_safe = sanitize_entity_filename(ent_clean)
    projects_dir = memory_root / "Projects"
    standards_dir = memory_root / "Standards_and_Specs"
    profile_path = memory_root / "Profile" / "Decision_Profile.md"
    task_path = memory_root / "Tasks" / f"{ent_safe}_Tasks.md"

    # 1. Discover all projects & build entity map so cross-entity companion links and extensions are strictly blocked
    all_proj_entities: dict[str, str] = {}
    ent_hubs: list[Path] = []
    if projects_dir.is_dir():
        with os.scandir(projects_dir) as p_it:
            proj_dirs = sorted((e for e in p_it if e.is_dir()), key=lambda e: e.name)
        for p_ent_d in proj_dirs:
            hub = Path(p_ent_d.path) / f"{p_ent_d.name}.md"
            _htxt, _hlines, hsha_chk, hfm = _get_cached_file_snapshot(hub)
            if not hsha_chk:
                continue
            h_ent = str(hfm.get("entity", "Default_Entity")).strip() or "Default_Entity"
            all_proj_entities[p_ent_d.name] = h_ent
            if h_ent.lower() == ent_low:
                ent_hubs.append(hub)

    # 2. Collect input SHA-256 map across entity-owned project files + entity-compatible standards
    inputs_sha_map: dict[str, str] = {}
    std_files_kept: list[Path] = []
    _ptxt, _plines, psha, pfm = _get_cached_file_snapshot(profile_path)
    if psha:
        p_ent = str(pfm.get("entity", "shared")).strip() or "shared"
        if p_ent.lower() in ("shared", ent_low):
            inputs_sha_map["Profile/Decision_Profile.md"] = psha

    if standards_dir.is_dir():
        with os.scandir(standards_dir) as s_it:
            std_entries = sorted(
                (e for e in s_it if e.is_file() and e.name.endswith(".md") and e.name.lower() != "standards_index.md"),
                key=lambda e: e.name,
            )
        for s_de in std_entries:
            sf = Path(s_de.path)
            _stxt, _slines, ssha, sfm = _get_cached_file_snapshot(sf)
            if not ssha:
                continue
            s_ent = str(sfm.get("entity", "shared")).strip() or "shared"
            if s_ent.lower() not in ("shared", ent_low):
                continue
            std_files_kept.append(sf)
            inputs_sha_map[f"Standards_and_Specs/{s_de.name}"] = ssha

    _ttxt, _tlines, tsha, tfm = _get_cached_file_snapshot(task_path)
    if tsha:
        t_ent = str(tfm.get("entity", ent_clean)).strip() or ent_clean
        if t_ent.lower() in ("shared", ent_low):
            inputs_sha_map[f"Tasks/{ent_safe}_Tasks.md"] = tsha

    prin_main_f = memory_root / "Principles" / "Engineering_Principles.md"
    prin_arch_f = memory_root / "Principles" / "Archive" / "Engineering_Principles_Archive.md"
    for pf_cand, pf_rel in (
        (prin_main_f, "Principles/Engineering_Principles.md"),
        (prin_arch_f, "Principles/Archive/Engineering_Principles_Archive.md"),
    ):
        _prtxt, _prlines, prsha, prfm = _get_cached_file_snapshot(pf_cand)
        if prsha and str(prfm.get("entity", "shared")).strip().lower() == "shared":
            inputs_sha_map[pf_rel] = prsha

    proj_ext_files: dict[str, list[Path]] = {}
    for hub in ent_hubs:
        p_name = hub.stem
        p_dir = hub.parent
        for cand_f in (
            hub,
            p_dir / f"{p_name}_Hardware.md",
            p_dir / f"{p_name}_Software.md",
        ):
            _ctxt, _clines, csha, _cfm = _get_cached_file_snapshot(cand_f)
            if csha:
                inputs_sha_map[f"Projects/{p_name}/{cand_f.name}"] = csha
        ext_dir = p_dir / "Extensions"
        kept_exts: list[Path] = []
        if ext_dir.is_dir():
            with os.scandir(ext_dir) as ex_it:
                ex_entries = sorted((e for e in ex_it if e.is_file() and e.name.endswith(".md")), key=lambda e: e.name)
            for ex_de in ex_entries:
                ef = Path(ex_de.path)
                _etxt, _elines, esha, efm = _get_cached_file_snapshot(ef)
                if not esha:
                    continue
                e_ent = str(efm.get("entity", "")).strip()
                # Block cross-entity extension notes from entering the fabric
                if e_ent and e_ent.lower() not in (ent_low, "shared"):
                    continue
                kept_exts.append(ef)
                inputs_sha_map[f"Projects/{p_name}/Extensions/{ex_de.name}"] = esha
        proj_ext_files[p_name] = kept_exts

    digest_payload = f"1.0|{ent_clean}|" + "|".join(f"{k}:{inputs_sha_map[k]}" for k in sorted(inputs_sha_map))
    fabric_digest = hashlib.sha256(digest_payload.encode("utf-8")).hexdigest()[:16]

    memo_key = (str(memory_root), ent_safe)
    if not force_rebuild:
        prev_fab = _CONTEXT_FABRIC_MEMO.get(memo_key)
        if prev_fab is not None and prev_fab[0] == fabric_digest:
            return prev_fab[1]
        for cache_cand in _resolve_context_fabric_cache_paths(memory_root, ent_safe):
            if cache_cand.is_file():
                try:
                    c_obj = json.loads(cache_cand.read_text(encoding="utf-8"))
                    if c_obj.get("schema_version") == "1.0" and c_obj.get("fabric_digest") == fabric_digest:
                        _CONTEXT_FABRIC_MEMO[memo_key] = (fabric_digest, c_obj)
                        return c_obj
                except Exception:
                    pass

    # 3. Build Entity Standards & Profile Index
    standards_payload: list[dict[str, Any]] = []
    if profile_path.is_file() and profile_path.relative_to(memory_root).as_posix() in inputs_sha_map:
        ptxt, plines, _psha, pfm = _get_cached_file_snapshot(profile_path)
        pfm_end = _frontmatter_end_line(plines)
        body_lines_p = [ln.strip() for ln in plines[pfm_end:] if ln.strip() and not ln.strip().startswith("#")]
        summary_p = _truncate_markdown_safe(" ".join(body_lines_p[:6]), 380)
        standards_payload.append({
            "id": "Standard:Decision_Profile#root",
            "file": "Profile/Decision_Profile.md",
            "stem": "Decision_Profile",
            "title": str(pfm.get("title", "Co-Engineering Decision Profile")),
            "section_heading": "Decision Profile",
            "start_line": max(1, pfm_end + 1),
            "end_line": max(1, len(plines)),
            "line_range": f"#L{max(1, pfm_end + 1)}-L{max(1, len(plines))}",
            "entity": str(pfm.get("entity", "shared")) or "shared",
            "compartment": str(pfm.get("compartment", "private")) or "private",
            "authoritative": bool(pfm.get("authoritative", False)),
            "domain_tags": ["governance"],
            "summary": summary_p,
            "bm25_tf": _tokenize_for_bm25(f"Decision_Profile {summary_p}"),
        })

    for sf in std_files_kept:
        rel_sf = sf.relative_to(memory_root).as_posix()
        stxt, slines, _ssha, sfm = _get_cached_file_snapshot(sf)
        sfm_end = _frontmatter_end_line(slines)
        s_title = str(sfm.get("title", sf.stem.replace("_", " ")))
        s_ent = str(sfm.get("entity", "shared")) or "shared"
        s_comp = str(sfm.get("compartment", "public")) or "public"
        s_auth = sfm.get("authoritative") is not False and str(sfm.get("status", "")).upper() != "NON_AUTHORITATIVE_REFERENCE"
        h2_secs = _parse_h2_sections_with_spans(slines, sfm_end)
        if not h2_secs:
            body_s = "\n".join(slines[sfm_end:]).strip()
            clean_s = _WHITESPACE_RUN_RE.sub(" ", _MD_LINK_UNWRAP_RE.sub(r"\1", body_s))
            standards_payload.append({
                "id": f"Standard:{sf.stem}#root",
                "file": rel_sf,
                "stem": sf.stem,
                "title": s_title,
                "section_heading": s_title,
                "start_line": max(1, sfm_end + 1),
                "end_line": max(1, len(slines)),
                "line_range": f"#L{max(1, sfm_end + 1)}-L{max(1, len(slines))}",
                "entity": s_ent,
                "compartment": s_comp,
                "authoritative": s_auth,
                "domain_tags": _infer_fabric_domain_tags(f"{sf.stem} {s_title}", body_s),
                "summary": _truncate_markdown_safe(clean_s, 380),
                "bm25_tf": _tokenize_for_bm25(f"{sf.stem} {s_title} {body_s}"),
            })
        else:
            for sec in h2_secs:
                sec_body = "\n".join(sec["body_lines"]).strip()
                slug = re.sub(r"[^a-z0-9]+", "-", sec["heading"].lower()).strip("-") or "section"
                clean_b = _WHITESPACE_RUN_RE.sub(" ", _MD_LINK_UNWRAP_RE.sub(r"\1", sec_body))
                standards_payload.append({
                    "id": f"Standard:{sf.stem}#{slug}",
                    "file": rel_sf,
                    "stem": sf.stem,
                    "title": s_title,
                    "section_heading": sec["heading"],
                    "start_line": sec["start_line"],
                    "end_line": sec["end_line"],
                    "line_range": f"#L{sec['start_line']}-L{sec['end_line']}",
                    "entity": s_ent,
                    "compartment": s_comp,
                    "authoritative": s_auth,
                    "domain_tags": _infer_fabric_domain_tags(f"{sf.stem} {s_title} {sec['heading']}", sec_body),
                    "summary": _truncate_markdown_safe(clean_b, 360),
                    "bm25_tf": _tokenize_for_bm25(f"{sf.stem} {s_title} {sec['heading']} {sec_body}"),
                })

    # 4. Build Per-Project Multi-Lens Fabric Entries
    projects_fabric: dict[str, Any] = {}
    for hub in ent_hubs:
        p_name = hub.stem
        p_dir = hub.parent
        rel_hub = hub.relative_to(memory_root).as_posix()
        htxt, hlines, _hsha, hfm = _get_cached_file_snapshot(hub)
        hfm_end = _frontmatter_end_line(hlines)
        _, mounted_repo, _, repo_stage = resolve_project_repo_state(memory_root, p_name)
        p_comp = str(hfm.get("compartment", "private")).strip() or "private"
        p_type = str(hfm.get("project_type", "software")).strip() or "software"

        # Parse same-entity companion projects & linked standards from Hub (outside fenced code & Quarantine)
        companion_projects: list[dict[str, str]] = []
        seen_comp_projs: set[str] = set()
        standards_applied: list[str] = []
        seen_stds: set[str] = set()
        in_fence_h = False
        in_quarantine_h = False
        for raw_ln in hlines[hfm_end:]:
            s_ln = raw_ln.strip()
            if s_ln.startswith("```"):
                in_fence_h = not in_fence_h
                continue
            if in_fence_h:
                continue
            if "<!-- QUARANTINE-ZONE:START -->" in s_ln or "<!-- SESSION-HANDOFF:START -->" in s_ln:
                in_quarantine_h = True
                continue
            if "<!-- QUARANTINE-ZONE:END -->" in s_ln or "<!-- SESSION-HANDOFF:END -->" in s_ln:
                in_quarantine_h = False
                continue
            if in_quarantine_h:
                continue
            for m_lk in MD_LINK_RE.finditer(raw_ln):
                t_raw = m_lk.group(1).split("#", 1)[0].strip()
                if not t_raw or t_raw.startswith(("http://", "https://", "mailto:", "file://")):
                    continue
                cand_t = (p_dir / t_raw).resolve()
                try:
                    t_parts = cand_t.relative_to(memory_root).parts
                except ValueError:
                    continue
                if len(t_parts) >= 2 and t_parts[0] == "Projects" and t_parts[1] != p_name:
                    other_p = t_parts[1]
                    if other_p not in seen_comp_projs and all_proj_entities.get(other_p, "").lower() == ent_low:
                        seen_comp_projs.add(other_p)
                        companion_projects.append({
                            "project": other_p,
                            "hub": f"Projects/{other_p}/{other_p}.md",
                        })
                elif len(t_parts) == 2 and t_parts[0] == "Standards_and_Specs" and cand_t.is_file():
                    rel_std = cand_t.relative_to(memory_root).as_posix()
                    if rel_std not in seen_stds and rel_std in inputs_sha_map:
                        seen_stds.add(rel_std)
                        standards_applied.append(rel_std)

        # Parse Hub H2 sections (marking tbd / handoff as quarantined=True)
        hub_sections_out: list[dict[str, Any]] = []
        for hsec in _parse_h2_sections_with_spans(hlines, hfm_end):
            raw_b = "\n".join(hsec["body_lines"]).strip()
            # Strip huge AUTO-TREE ASCII block from text summary while keeping exact line_range
            b_no_tree = re.sub(r"<!-- AUTO-TREE:START -->[\s\S]*?<!-- AUTO-TREE:END -->", "[AUTO-TREE indexed]", raw_b)
            sec_key, is_q = _classify_hub_section_key(hsec["heading"], raw_b)
            clean_hb = _WHITESPACE_RUN_RE.sub(" ", _MD_LINK_UNWRAP_RE.sub(r"\1", b_no_tree)).strip()
            hub_sections_out.append({
                "id": f"Hub:{sec_key}",
                "section_key": sec_key,
                "heading": hsec["heading"],
                "file": rel_hub,
                "start_line": hsec["start_line"],
                "end_line": hsec["end_line"],
                "line_range": f"#L{hsec['start_line']}-L{hsec['end_line']}",
                "quarantined": is_q,
                "summary": _truncate_markdown_safe(clean_hb, 420),
                "bm25_tf": _tokenize_for_bm25(f"{sec_key} {hsec['heading']} {b_no_tree}"),
            })

        # Active open tasks from Tasks/<Entity_Safe>_Tasks.md#<Project>
        _rel_task_u, task_body_u = _extract_project_tasks_from_umbrella(memory_root, hub, hfm, p_name)
        open_tasks_out: list[str] = []
        for tln in task_body_u.splitlines():
            ts = tln.strip()
            if ts.startswith("- [ ]"):
                open_tasks_out.append(_truncate_markdown_safe(ts, 240))
                if len(open_tasks_out) >= 10:
                    break

        # Hardware Telemetry (`_Hardware.md`)
        hw_path = p_dir / f"{p_name}_Hardware.md"
        hw_payload: dict[str, Any] = {"present": False}
        if hw_path.is_file():
            rel_hw = hw_path.relative_to(memory_root).as_posix()
            _hwtxt, hwlines, _hwsha, hwfm = _get_cached_file_snapshot(hw_path)
            cad_rows: list[dict[str, Any]] = []
            for ln_no, hdrs, cells in _parse_md_table_rows_in_range(hwlines, "AUTO-HARDWARE-CAD:START", "AUTO-HARDWARE-CAD:END"):
                part_raw = cells[0].strip("` ") if cells else ""
                if not part_raw:
                    continue
                kind = "stl" if part_raw.lower().endswith(".stl") else ("step" if part_raw.lower().endswith((".step", ".stp")) else "cad")
                env_mm = ""
                extra_info = ""
                if len(cells) >= 5 and kind == "stl":
                    env_mm = cells[1].strip("` ")
                    extra_info = f"vol={cells[2].strip('` ')}cm3 | sync={cells[4].strip('` ')}"
                elif len(cells) >= 4 and kind == "step":
                    env_mm = cells[2].strip("` ")
                    extra_info = cells[3].strip()
                elif len(cells) >= 3:
                    env_mm = cells[2].strip("` ")
                    extra_info = " | ".join(c.strip("` ") for c in cells[3:] if c.strip())
                stem_clean = Path(part_raw).stem
                row_txt = f"{part_raw} {stem_clean} {env_mm} {extra_info}"
                cad_rows.append({
                    "id": f"Hardware:{part_raw}",
                    "part_file": part_raw,
                    "stem": stem_clean,
                    "kind": kind,
                    "envelope_mm": env_mm,
                    "detail": _truncate_markdown_safe(extra_info, 220),
                    "file": rel_hw,
                    "line_number": ln_no,
                    "line_range": f"#L{ln_no}-L{ln_no}",
                    "bm25_tf": _tokenize_for_bm25(row_txt),
                })

            cfg_rows: list[dict[str, Any]] = []
            for ln_no, _hdrs, cells in _parse_md_table_rows_in_range(hwlines, "AUTO-HARDWARE-CFG:START", "AUTO-HARDWARE-CFG:END"):
                cfg_name = cells[0].strip("` ") if cells else ""
                if not cfg_name:
                    continue
                pins_s = cells[1].strip() if len(cells) > 1 else ""
                fans_s = cells[2].strip() if len(cells) > 2 else ""
                macros_s = cells[3].strip() if len(cells) > 3 else ""
                scalars_s = cells[4].strip() if len(cells) > 4 else ""
                row_txt = f"{cfg_name} {pins_s} {fans_s} {macros_s} {scalars_s}"
                cfg_rows.append({
                    "id": f"Hardware:{cfg_name}",
                    "config_file": cfg_name,
                    "pins": pins_s,
                    "fans": fans_s,
                    "macros": macros_s,
                    "scalars": _truncate_markdown_safe(scalars_s, 360),
                    "file": rel_hw,
                    "line_number": ln_no,
                    "line_range": f"#L{ln_no}-L{ln_no}",
                    "bm25_tf": _tokenize_for_bm25(row_txt),
                })

            bom_rows: list[dict[str, Any]] = []
            for ln_no, _hdrs, cells in _parse_md_table_rows_in_range(hwlines, "AUTO-HARDWARE-BOM:START", "AUTO-HARDWARE-BOM:END"):
                if not cells or "withheld" in cells[0].lower():
                    continue
                joined_c = " | ".join(c for c in cells if c)
                bom_rows.append({
                    "row": _truncate_markdown_safe(joined_c, 260),
                    "file": rel_hw,
                    "line_number": ln_no,
                    "line_range": f"#L{ln_no}-L{ln_no}",
                    "bm25_tf": _tokenize_for_bm25(joined_c),
                })

            hw_payload = {
                "present": True,
                "source_file": rel_hw,
                "inventory_sha256": str(hwfm.get("inventory_sha256", "")),
                "parity_status": str(hwfm.get("parity_status", "")),
                "step_count": int(hwfm.get("step_count", 0) or 0),
                "stl_count": int(hwfm.get("stl_count", 0) or 0),
                "firmware_count": int(hwfm.get("firmware_count", 0) or 0),
                "cad_rows": cad_rows,
                "cfg_rows": cfg_rows,
                "bom_rows": bom_rows,
            }

        # Software Telemetry (`_Software.md`)
        sw_path = p_dir / f"{p_name}_Software.md"
        sw_payload: dict[str, Any] = {"present": False}
        if sw_path.is_file():
            rel_sw = sw_path.relative_to(memory_root).as_posix()
            _swtxt, swlines, _swsha, swfm = _get_cached_file_snapshot(sw_path)
            mod_rows: list[dict[str, Any]] = []
            for ln_no, _hdrs, cells in _parse_md_table_rows_in_range(swlines, "AUTO-SOFTWARE-MODULES:START", "AUTO-SOFTWARE-MODULES:END"):
                spath = cells[0].strip("` ") if cells else ""
                if not spath:
                    continue
                bname_s = os.path.basename(spath)
                runtime_s = cells[1].strip("` ") if len(cells) > 1 else ""
                flags_syms = cells[2].strip() if len(cells) > 2 else ""
                lcount_s = cells[3].strip("` ") if len(cells) > 3 else ""
                sha_p = cells[4].strip("` ") if len(cells) > 4 else ""
                row_txt = f"{spath} {bname_s} {runtime_s} {flags_syms}"
                mod_rows.append({
                    "id": f"Software:{bname_s}",
                    "script_path": spath,
                    "basename": bname_s,
                    "runtime": runtime_s,
                    "cli_flags_and_symbols": _truncate_markdown_safe(flags_syms, 420),
                    "line_count": lcount_s,
                    "sha256_prefix": sha_p,
                    "file": rel_sw,
                    "line_number": ln_no,
                    "line_range": f"#L{ln_no}-L{ln_no}",
                    "bm25_tf": _tokenize_for_bm25(row_txt),
                })

            schema_rows: list[dict[str, Any]] = []
            for ln_no, _hdrs, cells in _parse_md_table_rows_in_range(swlines, "AUTO-SOFTWARE-SCHEMAS:START", "AUTO-SOFTWARE-SCHEMAS:END"):
                sc_path = cells[0].strip("` ") if cells else ""
                if not sc_path:
                    continue
                fmt_s = cells[1].strip("` ") if len(cells) > 1 else ""
                keys_s = cells[2].strip() if len(cells) > 2 else ""
                row_txt = f"{sc_path} {fmt_s} {keys_s}"
                schema_rows.append({
                    "id": f"Schema:{os.path.basename(sc_path)}",
                    "schema_path": sc_path,
                    "format": fmt_s,
                    "keys": _truncate_markdown_safe(keys_s, 260),
                    "file": rel_sw,
                    "line_number": ln_no,
                    "line_range": f"#L{ln_no}-L{ln_no}",
                    "bm25_tf": _tokenize_for_bm25(row_txt),
                })

            sw_payload = {
                "present": True,
                "source_file": rel_sw,
                "inventory_sha256": str(swfm.get("inventory_sha256", "")),
                "module_rows": mod_rows,
                "schema_rows": schema_rows,
            }

        # Extension Notes (`Projects/<Project>/Extensions/*.md`)
        extensions_out: list[dict[str, Any]] = []
        verified_ext_sources: list[str] = []
        for ef in proj_ext_files.get(p_name, []):
            rel_ef = ef.relative_to(memory_root).as_posix()
            etxt, elines, _esha, efm = _get_cached_file_snapshot(ef)
            efm_end = _frontmatter_end_line(elines)
            addon_id = str(efm.get("addon_id", ef.stem)).strip() or ef.stem
            e_comp = str(efm.get("compartment", p_comp)).strip() or p_comp
            raw_ebody = "\n".join(elines[efm_end:]).strip()
            ext_refs_raw = str(efm.get("external_references", "")).strip()
            has_ext_refs = bool(ext_refs_raw and ext_refs_raw not in ("[]", "none", "null"))
            is_external_ext = bool(
                has_ext_refs
                or str(efm.get("epistemic_tag", "")).strip().upper() == "EXTERNAL"
                or efm.get("external") is True
                or str(efm.get("external", "")).strip().lower() == "true"
                or "[EXTERNAL SCIENCE]" in raw_ebody.upper()
                or "[EXTERNAL-REF:" in raw_ebody.upper()
            )
            vrf_rec = str(efm.get("vrf_receipt", "")).strip()
            tel_sha = str(efm.get("telemetry_sha256", "")).strip()
            has_proof = bool(
                re.fullmatch(r"VRF-[0-9a-f]{12}", vrf_rec)
                or re.fullmatch(r"[0-9a-f]{12,64}", tel_sha)
            )
            # Fail-closed anti-poisoning (`LL-021`): only treat an extension as authoritative when proof is stamped and non-external!
            e_auth = bool(efm.get("authoritative") is True and has_proof and not is_external_ext)
            if e_auth:
                verified_ext_sources.append(rel_ef)
            ebody_no_theory = re.sub(
                r"<!--\s*FIRST-PRINCIPLES-THEORY:START\s*-->[\s\S]*?<!--\s*FIRST-PRINCIPLES-THEORY:END\s*-->",
                " ",
                raw_ebody,
                flags=re.IGNORECASE,
            )
            ebody = "\n".join(
                ln_e for ln_e in ebody_no_theory.splitlines()
                if "[EXTERNAL SCIENCE]" not in ln_e.upper() and "[EXTERNAL-REF:" not in ln_e.upper()
            ).strip()
            clean_eb = _WHITESPACE_RUN_RE.sub(" ", _MD_LINK_UNWRAP_RE.sub(r"\1", ebody)).strip()
            e_title = str(efm.get("title", ef.stem.replace("_", " ")))
            extensions_out.append({
                "id": f"Extension:{addon_id}:{ef.stem}",
                "addon_id": addon_id,
                "file": rel_ef,
                "title": e_title,
                "compartment": e_comp,
                "authoritative": e_auth,
                "epistemic_tag": "EXTERNAL" if is_external_ext else "LOCAL_VERIFIED",
                "vrf_receipt": vrf_rec,
                "telemetry_sha256": tel_sha,
                "start_line": max(1, efm_end + 1),
                "end_line": max(1, len(elines)),
                "line_range": f"#L{max(1, efm_end + 1)}-L{max(1, len(elines))}",
                "domain_tags": _infer_fabric_domain_tags(f"{addon_id} {e_title}", ebody),
                "summary": _truncate_markdown_safe(clean_eb, 380),
                "bm25_tf": _tokenize_for_bm25(f"{addon_id} {e_title} {ebody}"),
            })

        # Ready-to-pass `authoritative_sources` array for `verify_claims.py --sources`
        # Strictly excludes Quarantine/, *_Lessons_Learned.md, *_Lessons_Archive.md, *_Playbooks.md, and unverified/non-authoritative notes!
        auth_sources: list[str] = [rel_hub]
        if hw_payload.get("present"):
            auth_sources.append(str(hw_payload["source_file"]))
        if sw_payload.get("present"):
            auth_sources.append(str(sw_payload["source_file"]))
        for rel_std in standards_applied:
            _st_u, _sl_u, _ss_u, sfm_u = _get_cached_file_snapshot(memory_root / rel_std)
            if sfm_u.get("authoritative") is not False and str(sfm_u.get("status", "")).upper() != "NON_AUTHORITATIVE_REFERENCE":
                auth_sources.append(rel_std)
        auth_sources.extend(verified_ext_sources)

        projects_fabric[p_name] = {
            "envelope": {
                "project": p_name,
                "entity": ent_clean,
                "compartment": p_comp,
                "project_type": p_type,
                "status": str(hfm.get("status", "Active")),
                "local_path": str(hfm.get("local_path", "")),
                "mounted_repo": str(mounted_repo) if mounted_repo is not None else "",
                "repo_stage": repo_stage,
                "repo_head_sha": str(hfm.get("repo_head_sha", "UNTRACKED")),
                "tree_hash": str(hfm.get("tree_hash", "")),
                "checkpoint_worktree": _norm_worktree_cat(str(hfm.get("checkpoint_worktree", ""))),
                "companion_projects": companion_projects,
                "standards_applied": standards_applied,
                "authoritative_sources": auth_sources,
            },
            "hub_sections": hub_sections_out,
            "active_tasks": open_tasks_out,
            "hardware_telemetry": hw_payload,
            "software_telemetry": sw_payload,
            "extensions": extensions_out,
        }

    prin_bundle_fab = _load_principles_entries(memory_root)
    principles_payload: list[dict[str, Any]] = []
    for pe in prin_bundle_fab.get("entries", []):
        if pe.get("tier") == "TIER5":
            continue
        principles_payload.append({
            "id": pe["id"],
            "tier": pe["tier"],
            "archetype": pe.get("archetype", "trap"),
            "scope": pe.get("scope", ""),
            "file": pe["file"],
            "start_line": pe["start_line"],
            "end_line": pe["end_line"],
            "line_range": pe["line_range"],
            "title": pe["title"],
            "capsule_1line": pe["capsule_1line"],
            "authoritative": False,
        })

    fabric_obj: dict[str, Any] = {
        "schema_version": "1.0",
        "entity": ent_clean,
        "fabric_digest": fabric_digest,
        "generated_on": today_iso(),
        "standards": standards_payload,
        "principles": principles_payload,
        "projects": projects_fabric,
    }
    _CONTEXT_FABRIC_MEMO[memo_key] = (fabric_digest, fabric_obj)
    if ent_clean == "Default_Entity" and not ent_hubs and bool(all_proj_entities):
        return fabric_obj
    serialized_fab = json.dumps(fabric_obj, sort_keys=True, separators=(",", ":")) + "\n"
    for cache_cand in _resolve_context_fabric_cache_paths(memory_root, ent_safe):
        try:
            atomic_write_text(cache_cand, serialized_fab)
            break
        except OSError:
            continue
    return fabric_obj


def _load_lesson_fields_on_demand(
    memory_root: Path,
    l_item: dict[str, Any],
    max_hyd_chars: int = 1350,
) -> dict[str, str]:
    """
    On-demand slice reader for `S6_Budgeted` & `S2` evidence snippets:
    Reads strictly `src_lines[start_line - 1 : end_line]` (`<= 30` lines) from `<memory_root>/<file>`
    without keeping full-body prose in `Directory/<Entity>_memory_index.json`.
    """
    rel_f = str(l_item.get("file", "")).strip()
    s_ln = int(l_item.get("start_line", 0) or 0)
    e_ln = int(l_item.get("end_line", 0) or 0)
    if rel_f and s_ln >= 1 and e_ln >= s_ln:
        src_p = memory_root / rel_f
        if src_p.is_file():
            try:
                _ntxt, raw_lines_tup, lsha, _fmu = _get_cached_file_snapshot(src_p)
                fmemo = l_item.get("_fields_memo")
                if fmemo is not None and fmemo[0] == lsha and fmemo[1] == max_hyd_chars:
                    return fmemo[2]
                slice_lines = list(raw_lines_tup[s_ln - 1 : e_ln])
                parsed_f = _split_lesson_fields(
                    str(l_item.get("title", "")),
                    str(l_item.get("id", "")),
                    "\n".join(slice_lines),
                    slice_lines[1:] if slice_lines else [],
                    max_hyd_chars=max_hyd_chars,
                )
                l_item["_fields_memo"] = (lsha, max_hyd_chars, parsed_f)
                return parsed_f
            except OSError:
                pass
    cap_fb = str(l_item.get("capsule_1line", ""))
    return {
        "title": str(l_item.get("title", "")),
        "symptom": "",
        "root_cause": "",
        "guardrail": cap_fb,
        "hydrated_budgeted": _truncate_markdown_safe(cap_fb, max_hyd_chars),
    }


def _select_mmr_candidates(
    cands: list[dict[str, Any]],
    k: int,
    *,
    design_intent: bool = False,
) -> list[dict[str, Any]]:
    """`S5` + Proposal D Submodular Query-Facet, File & Archetype Maximal Marginal Relevance (`MMR`) selector."""
    if len(cands) <= 1 or k <= 1:
        return cands[:k]
    selected = [cands[0]]
    covered_toks = set(cands[0].get("matched_q_terms") or ())
    covered_files = {x.lower() for x in (cands[0].get("_matched_files") or ())} - _AMBIGUOUS_DOC_BNAMES
    covered_archetypes = {str(cands[0].get("archetype") or "trap").strip().lower()}
    use_arch_div = bool(MEMORY_SCORING_CONFIG.get("enable_mmr_archetype_diversity", True))
    arch_bonus_val = float(MEMORY_SCORING_CONFIG.get("mmr_archetype_novelty_bonus", 0.09))
    arch_min_ratio = float(MEMORY_SCORING_CONFIG.get("mmr_archetype_min_score_ratio", 0.60))
    # Bugfix/safety guard: protect Slots 1-2 for peak relevance unless query expresses design/tradeoff exploration
    min_slots_for_arch_div = 1 if design_intent else 2
    remaining = list(cands[1:])
    r1_ref = max(0.01, float(cands[0]["score"]))
    while remaining and len(selected) < k:
        best_idx = 0
        best_mmr = -1e9
        allow_arch_here = use_arch_div and (len(selected) >= min_slots_for_arch_div)
        for idx, cand in enumerate(remaining):
            if cand.get("exact_id_match"):
                best_idx = idx
                break
            q_idfs_c = cand.get("_q_idfs") or {}
            tot_q_idf_c = max(0.01, float(cand.get("_tot_q_idf") or 1.0))
            new_tok_idf = sum(float(q_idfs_c.get(t, 0.0)) for t in (cand.get("matched_q_terms") or ()) if t not in covered_toks)
            new_tok_ratio = new_tok_idf / tot_q_idf_c
            cand_mfiles = {x.lower() for x in (cand.get("_matched_files") or ())} - _AMBIGUOUS_DOC_BNAMES
            new_file_bonus = 0.16 if (cand_mfiles - covered_files) else 0.0
            score_ratio = float(cand["score"]) / r1_ref
            cand_arch = str(cand.get("archetype") or "trap").strip().lower()
            arch_bonus = (
                arch_bonus_val
                if (allow_arch_here and cand_arch not in covered_archetypes and score_ratio >= arch_min_ratio)
                else 0.0
            )
            max_jacc = 0.0
            c_tf = cand.get("_tf_keys")
            if not isinstance(c_tf, frozenset):
                c_tf = frozenset(c_tf or ())
                cand["_tf_keys"] = c_tf
            len_c = len(c_tf)
            for sel in selected:
                s_tf = sel.get("_tf_keys")
                if not isinstance(s_tf, frozenset):
                    s_tf = frozenset(s_tf or ())
                    sel["_tf_keys"] = s_tf
                inter_n = len(c_tf & s_tf)
                union_n = len_c + len(s_tf) - inter_n
                if union_n:
                    jacc = inter_n / union_n
                    if jacc > max_jacc:
                        max_jacc = jacc
            mmr = score_ratio + (0.28 * new_tok_ratio) + new_file_bonus + arch_bonus - (0.12 * max_jacc)
            if mmr > best_mmr:
                best_mmr = mmr
                best_idx = idx
        chosen = remaining.pop(best_idx)
        selected.append(chosen)
        covered_toks.update(chosen.get("matched_q_terms") or ())
        covered_files.update({x.lower() for x in (chosen.get("_matched_files") or ())} - _AMBIGUOUS_DOC_BNAMES)
        covered_archetypes.add(str(chosen.get("archetype") or "trap").strip().lower())
    return selected


def _kickstart_marker_path(memory_root: Path) -> Path:
    """Return user- and memory-root-scoped `0600` temp marker path for M-1 cold-recall detection (`0` writes in memory)."""
    uid = os.getuid() if hasattr(os, "getuid") else "u"
    m_hash = hashlib.sha256(os.path.abspath(os.fspath(memory_root)).encode("utf-8")).hexdigest()[:12]
    return Path(tempfile.gettempdir()) / f"homunculus_kickstart_{uid}_{m_hash}.json"


def _record_kickstart_marker(memory_root: Path, project_name: str, head_sha: str = "") -> None:
    """Record a session kickstart marker in `tempfile.gettempdir()` (`0600`, non-fatal on read-only `/tmp`)."""
    mpath = _kickstart_marker_path(memory_root)
    now_ts = time.time()
    payload: dict[str, Any] = {"memory_root": os.path.abspath(os.fspath(memory_root)), "projects": {}}
    if mpath.is_file():
        try:
            old = json.loads(mpath.read_text(encoding="utf-8"))
            if isinstance(old, dict) and isinstance(old.get("projects"), dict):
                payload["projects"] = {
                    k: v
                    for k, v in old["projects"].items()
                    if isinstance(v, dict) and (now_ts - float(v.get("ts", 0.0))) <= 43200.0
                }
        except Exception:
            pass
    payload["projects"][project_name] = {"ts": now_ts, "head": head_sha}
    try:
        atomic_write_text(mpath, json.dumps(payload, sort_keys=True) + "\n", mode=0o600)
    except OSError:
        pass


def _has_kickstart_marker(memory_root: Path, project_name: str, ttl_sec: int = 43200) -> bool:
    """Return True if `--kickstart` ran for `(memory_root, project_name)` within the current session TTL."""
    mpath = _kickstart_marker_path(memory_root)
    if not mpath.is_file():
        return False
    try:
        data = json.loads(mpath.read_text(encoding="utf-8"))
        entry = (data.get("projects") or {}).get(project_name)
        if not isinstance(entry, dict):
            return False
        return (time.time() - float(entry.get("ts", 0.0))) <= float(ttl_sec)
    except Exception:
        return False


def recall_project_memory(
    memory_root: Path,
    project_name: str,
    query: str,
    target_files: list[str] | None = None,
    top_k: int | None = None,
    include_tier5: bool = False,
    repo_override: Path | None = None,
    preflight_primary_script: str = "",
    scope: str = "",
) -> dict[str, Any]:
    """
    Front-of-Decision Multiplicative `TIER0`–`TIER5` Memory Recall (`17_Combo_C9_HeldT0` + Option A + `D-1A`/`D-3A`):
      - `N1`: `100%` non-numeric semantic & identifier recall (`0.0` weight on numbers/dates/magnitudes).
      - `BM25F` field-zone weighting (`2.5x` Heading/ID/Files, `1.5x` Symptom+Guardrail+`TIER1`, `1.0x` Root Cause),
        damped relative BM25 norm, query IDF coverage, and word-level 3-gram fuzzy matching (`Dice >= 0.52`).
      - Option A Two-Lane `TIER0` Routing + `M-1`: `TIER0` laws sort by relevance (`[:3]`, never cannibalizing `Top-K` slots);
        active matches expand, while unmatched `TIER0`s emit ID-only when `--kickstart` ran in session or `<= 220`-char cold capsules otherwise.
      - `D-1A` Scope Isolation + `D-3A` Duty Char Budgets (`<= 7,200` chars packet ceiling) + `S6_Budgeted` (`<= 1,350c`).
    """
    scope_norm, scope_err = _normalize_memory_scope(scope)
    if scope_err:
        return {
            "status": "FAIL",
            "code": "INVALID_MEMORY_SCOPE",
            "project": project_name,
            "detail": scope_err,
        }
    memory_root = Path(os.path.abspath(os.fspath(memory_root)))
    hub_path, _repo_dir, fm = _resolve_project_repo(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    ent = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
    idx_data = _load_entity_index_with_vectors(memory_root, ent)
    manual_chk = check_manual_memory_edits(
        memory_root,
        canonical_proj,
        repo_override,
        _preloaded=(hub_path, fm, idx_data),
    )

    proj_data = idx_data.get("projects", {}).get(canonical_proj, {})
    lessons = proj_data.get("lessons", [])
    invariants = proj_data.get("invariants", [])
    ent_doc_freq = idx_data.get("doc_freq", {})
    ent_total_docs = max(1, int(idx_data.get("total_docs", len(lessons) or 1)))
    proj_doc_freq = proj_data.get("proj_doc_freq") or ent_doc_freq
    proj_total_docs = max(1, int(proj_data.get("proj_total_docs", len(lessons) or 1)))
    avg_bm25f_dl = float(
        proj_data.get("proj_avg_bm25f_len")
        or proj_data.get("proj_avg_doc_len")
        or idx_data.get("avg_doc_len", 80.0)
    ) or 80.0

    raw_tf_list = [f.strip().replace("\\", "/").lstrip("./") for f in (target_files or []) if f.strip()]
    file_list = [os.path.basename(f) for f in raw_tf_list]
    p_low_self = canonical_proj.lower()
    self_companion_ignore = {
        f"{p_low_self}.md",
        f"{p_low_self}_lessons_learned.md",
        f"{p_low_self}_lessons_archive.md",
        f"{p_low_self}_playbooks.md",
        f"{p_low_self}_software.md",
        f"{p_low_self}_hardware.md",
    }
    corpus_generic_tokens: set[str] = set(_LOW_SPEC_GENERIC_TOKENS)
    if proj_total_docs >= 10:
        for tok_k, df_v in proj_doc_freq.items():
            if float(df_v) / float(proj_total_docs) >= 0.55:
                corpus_generic_tokens.add(tok_k)
    if ent_total_docs >= 12:
        for tok_k, df_v in ent_doc_freq.items():
            if float(df_v) / float(ent_total_docs) >= 0.50:
                corpus_generic_tokens.add(tok_k)

    q_tf = _tokenize_for_bm25(query)
    q_non_gen = {qt for qt in q_tf if qt not in corpus_generic_tokens}
    explicit_ids_queried = {m.group(1).lower() for m in _LESSON_ID_WHOLE_RE.finditer(query or "")}
    q_ngrams = _char_ngrams(query) if explicit_ids_queried else {}
    qw_tris = _extract_word_trigrams(query or "", unique_words=False)
    q_qual, q_bare = _extract_qualified_and_bare_files(f"{query or ''} {' '.join(raw_tf_list)}", canonical_proj)
    for tf_p in raw_tf_list:
        bn_tf = os.path.basename(tf_p).lower()
        if not bn_tf or bn_tf in self_companion_ignore:
            continue
        if bn_tf.endswith(("_lessons_learned.md", "_lessons_archive.md", "_playbooks.md", "_memory_index.json", "_decision_router.md")):
            continue
        q_bare.add(bn_tf)
        parts_tf = [p for p in tf_p.replace("\\", "/").split("/") if p]
        if len(parts_tf) >= 2:
            q_qual.add(f"{parts_tf[-2].lower()}/{parts_tf[-1].lower()}")
    pf_primary_base = os.path.basename(preflight_primary_script.strip()).lower() if preflight_primary_script.strip() else ""

    active_scopes: set[str] = set()
    if scope_norm:
        active_scopes.add(scope_norm)
    for scope_txt in raw_tf_list + ([preflight_primary_script] if preflight_primary_script.strip() else []) + [query or ""]:
        for sm_m in re.finditer(r"(?:^|[/\s`\"'(])(skills|addons)/([a-z0-9_.-]+)(?:/|\b)", scope_txt, re.IGNORECASE):
            s_pref = "skill" if sm_m.group(1).lower() == "skills" else "addon"
            active_scopes.add(f"{s_pref}:{sm_m.group(2).lower()}")
    contract_cands = list(raw_tf_list)
    if preflight_primary_script.strip():
        contract_cands.append(preflight_primary_script.strip())
    contract_cands.extend(sorted(q_bare))
    for sc_cand in contract_cands:
        if not sc_cand:
            continue
        sc_info = homunculus_paths.load_script_contract(HOMUNCULUS_ROOT, Path(sc_cand))
        if sc_info:
            sc_rel = str(sc_info.get("script_rel_path", ""))
            for sm_r in re.finditer(r"(skills|addons)/([a-z0-9_.-]+)/", sc_rel, re.IGNORECASE):
                s_pref = "skill" if sm_r.group(1).lower() == "skills" else "addon"
                active_scopes.add(f"{s_pref}:{sm_r.group(2).lower()}")
            ow_m = str(sc_info.get("owning_module", "")).strip().lower()
            if ow_m:
                active_scopes.add(ow_m)
                if ":" not in ow_m:
                    active_scopes.update({f"skill:{ow_m}", f"addon:{ow_m}", f"subsys:{ow_m}", f"module:{ow_m}"})

    q_low_for_scope = (query or "").lower()
    scope_suppressed_ids: list[str] = []

    def _note_scope_suppressed(item_id: str) -> None:
        if item_id and item_id not in scope_suppressed_ids:
            scope_suppressed_ids.append(item_id)

    def _scope_unlocked(item_scope: str, *, exact_id_hit: bool = False, extra_ids: list[str] | tuple[str, ...] = ()) -> bool:
        sc_low = (item_scope or "").strip().lower()
        if not sc_low or exact_id_hit:
            return True
        if extra_ids and any(eid.lower() in explicit_ids_queried for eid in extra_ids):
            return True
        if sc_low in active_scopes or sc_low in q_low_for_scope:
            return True
        s_name = sc_low.split(":", 1)[1] if ":" in sc_low else sc_low
        if len(s_name) >= 3 and re.search(rf"(?<![a-z0-9_]){re.escape(s_name)}(?![a-z0-9_])", q_low_for_scope):
            return True
        return False

    k1 = float(MEMORY_SCORING_CONFIG["bm25_k1"])
    b = float(MEMORY_SCORING_CONFIG["bm25_b"])
    sat_k = float(MEMORY_SCORING_CONFIG["bm25_sat_k"])
    w_p_idf = float(MEMORY_SCORING_CONFIG["project_idf_blend"])
    w_e_idf = float(MEMORY_SCORING_CONFIG["entity_idf_blend"])

    # 1. Score TIER1 Subsystem Invariants first so coupled governing_lls receive bounded +0.075 boost
    matched_invariants: list[dict[str, Any]] = []
    inv_boosted_lls: set[str] = set()
    for inv in invariants:
        inv_scope = str(inv.get("scope", "")).strip().lower()
        inv_gov = inv.get("governing_lls", [])
        if not _scope_unlocked(inv_scope, extra_ids=inv_gov):
            if not inv_gov:
                sub_lbl = re.sub(r"\*{2,}", "", str(inv.get("subsystem", ""))).split("(")[0].replace("`", "").strip()
                _note_scope_suppressed(f"T1:{sub_lbl}" if sub_lbl else "T1:scoped")
            continue
        inv_tf = inv.get("bm25_tf", {})
        inv_sub_tf = inv.get("sub_tf") or _tokenize_for_bm25(str(inv.get("subsystem", "")))
        inv_files = {x.lower() for x in inv.get("touched_files", [])} - self_companion_ignore
        file_hit = bool(q_bare & inv_files)
        sub_hits = sum(2 for k in q_tf if k in inv_sub_tf)
        non_gen_inv_hits = sum(1 for k in q_tf if k in inv_tf and k not in corpus_generic_tokens)
        tok_hits = sum(1 for k in q_tf if k in inv_tf)
        if file_hit or sub_hits >= 2 or non_gen_inv_hits >= 2 or (len(q_tf) <= 2 and tok_hits >= 1):
            ps = (10 if file_hit else 0) + sub_hits + non_gen_inv_hits
            matched_invariants.append({
                "subsystem": inv["subsystem"],
                "must_keep": inv["must_keep"],
                "retired_bloat": inv["retired_bloat"],
                "governing_lls": inv["governing_lls"],
                "priority_score": ps,
            })
    matched_invariants.sort(key=lambda x: x["priority_score"], reverse=True)
    top_invariants = matched_invariants[:2]
    for tinv in top_invariants:
        if tinv["priority_score"] >= 4:
            inv_boosted_lls.update(tinv.get("governing_lls", []))

    def _compute_file_overlap(l_entry: dict[str, Any]) -> tuple[float, list[str]]:
        if not q_bare:
            return 0.0, []
        d_bare_all = l_entry.get("_d_bare_set")
        if d_bare_all is None:
            d_bare_all = frozenset(x.lower() for x in (l_entry.get("fb_fc") or l_entry.get("touched_files") or ()))
            l_entry["_d_bare_set"] = d_bare_all
        d_bare = d_bare_all - self_companion_ignore
        if not d_bare:
            return 0.0, []
        matched_b = sorted(q_bare & d_bare)
        if not matched_b:
            return 0.0, []
        d_qual = l_entry.get("_d_qual_set")
        if d_qual is None:
            d_qual = frozenset(x.lower() for x in (l_entry.get("fq_fc") or ()))
            l_entry["_d_qual_set"] = d_qual
        eff_num = 0.0
        for mb_low in matched_b:
            if mb_low in _AMBIGUOUS_DOC_BNAMES:
                q_has_q = any(qp.endswith("/" + mb_low) for qp in q_qual if "/" in qp)
                if q_has_q:
                    q_ok = any(qp.endswith("/" + mb_low) and qp in d_qual for qp in q_qual)
                    eff_num += 1.0 if q_ok else 0.15
                else:
                    eff_num += 0.30
            elif pf_primary_base:
                eff_num += 1.0 if mb_low == pf_primary_base else 0.22
            else:
                eff_num += 1.0
        denom_f = 1.0 if pf_primary_base else float(max(1, min(len(q_bare), len(d_bare))))
        raw_ov = min(1.0, eff_num / denom_f)
        b_pen = (1.0 / math.sqrt(len(d_bare) / 4.0)) if len(d_bare) > 4 else 1.0
        return min(1.0, raw_ov * b_pen), matched_b

    qw_sets = tuple((frozenset(qts_l), len(qts_l)) for qts_l in qw_tris)

    def _word_trigram_signal(l_entry: dict[str, Any]) -> tuple[float, int, float]:
        if not qw_sets:
            return 0.0, 0, 0.0
        dw_bundle = l_entry.get("_dw_inv_bundle")
        if dw_bundle is None:
            dw_sets = l_entry.get("_dw_sets")
            if dw_sets is None:
                raw_dw = l_entry.get("dw_tris")
                if not raw_dw:
                    l_entry["_dw_inv_bundle"] = ()
                    return 0.0, 0, 0.0
                dw_sets = tuple(frozenset(g) for g in raw_dw)
                l_entry["_dw_sets"] = dw_sets
            if not dw_sets:
                l_entry["_dw_inv_bundle"] = ()
                return 0.0, 0, 0.0
            dw_exact = frozenset(dw_sets)
            dw_lens = tuple(len(g) for g in dw_sets)
            inv_tmp: dict[str, list[int]] = {}
            for idx_d, dts in enumerate(dw_sets):
                for tri in dts:
                    lst = inv_tmp.get(tri)
                    if lst is None:
                        inv_tmp[tri] = [idx_d]
                    else:
                        lst.append(idx_d)
            inv_map = {k_t: tuple(v_l) for k_t, v_l in inv_tmp.items()}
            dw_bundle = (dw_exact, dw_lens, inv_map)
            l_entry["_dw_inv_bundle"] = dw_bundle
        if not dw_bundle:
            return 0.0, 0, 0.0
        dw_exact, dw_lens, inv_map = dw_bundle
        hits = 0
        best_d = 0.0
        wsims_sum = 0.0
        for qts, q_len in qw_sets:
            if qts in dw_exact:
                local_best = 1.0
            else:
                cand_counts: dict[int, int] = {}
                for tri in qts:
                    idxs = inv_map.get(tri)
                    if idxs is not None:
                        for idx_d in idxs:
                            cand_counts[idx_d] = cand_counts.get(idx_d, 0) + 1
                if not cand_counts:
                    local_best = 0.0
                else:
                    local_best = max((2.0 * inter) / (q_len + dw_lens[idx_d]) for idx_d, inter in cand_counts.items())
            if local_best > best_d:
                best_d = local_best
            if local_best >= 0.52:
                hits += 1
                wsims_sum += local_best
        return wsims_sum / len(qw_sets), hits, best_d

    # 2. Score local project lessons with BM25F + IDF coverage + word-trigram Dice + file overlap
    q_idf_map: dict[str, float] = {}
    for qt in q_tf:
        df_p = proj_doc_freq.get(qt, 1)
        df_e = ent_doc_freq.get(qt, 1)
        idf_p = math.log(1.0 + (proj_total_docs - df_p + 0.5) / (df_p + 0.5))
        idf_e = math.log(1.0 + (ent_total_docs - df_e + 0.5) / (df_e + 0.5))
        q_idf_map[qt] = w_p_idf * idf_p + w_e_idf * idf_e
    total_q_idf = sum(q_idf_map.values()) or 1.0
    total_ng_q_idf = sum(v for k, v in q_idf_map.items() if k not in corpus_generic_tokens) or 1.0

    raw_bm25_scores: list[float] = []
    q_idf_covs: list[float] = []
    ng_idf_covs: list[float] = []
    non_gen_counts: list[int] = []
    best_ng_idfs: list[float] = []
    lesson_item_by_key: dict[tuple[str, str], dict[str, Any]] = {}

    for l_item in lessons:
        lid_s = str(l_item.get("id", ""))
        lesson_item_by_key[(canonical_proj, lid_s)] = l_item
        d_tf = l_item.get("bm25f_tf") or l_item.get("bm25_tf") or {}
        dl = l_item.get("_dl")
        if dl is None:
            dl = sum(d_tf.values()) or 1.0
            l_item["_dl"] = dl
        score_b = 0.0
        matched_idf = 0.0
        matched_ng_idf = 0.0
        ng_hits = 0
        best_ng_i = 0.0
        for q_tok, q_cnt in q_tf.items():
            tf = float(d_tf.get(q_tok, 0.0))
            if tf <= 0.0:
                continue
            idf = q_idf_map[q_tok]
            matched_idf += idf
            if q_tok not in corpus_generic_tokens:
                ng_hits += 1
                matched_ng_idf += idf
                if idf > best_ng_i:
                    best_ng_i = idf
            denom = tf + k1 * (1.0 - b + b * (dl / avg_bm25f_dl))
            score_b += idf * ((tf * (k1 + 1.0)) / denom) * min(3, q_cnt)
        raw_bm25_scores.append(score_b)
        q_idf_covs.append(matched_idf / total_q_idf if q_tf else 0.0)
        ng_idf_covs.append(matched_ng_idf / total_ng_q_idf if q_non_gen else 0.0)
        non_gen_counts.append(ng_hits)
        best_ng_idfs.append(best_ng_i)

    active_raw_max = max(
        (rb for li, rb in zip(lessons, raw_bm25_scores) if li.get("tier") not in ("TIER4", "TIER5") or include_tier5),
        default=0.0,
    )
    max_bm25 = active_raw_max if active_raw_max > 0 else 1.0
    rel_conf = min(1.0, active_raw_max / 3.2) if active_raw_max > 0 else 0.0

    all_hit_telemetry = _load_hit_telemetry(memory_root)
    hit_data = all_hit_telemetry.get(canonical_proj, {})

    if q_bare:
        w_bm25_eff = float(MEMORY_SCORING_CONFIG["r_base_bm25_weight"])
        w_ngram_eff = float(MEMORY_SCORING_CONFIG["r_base_ngram_weight"])
        w_file_eff = float(MEMORY_SCORING_CONFIG["r_base_file_weight"])
    else:
        w_bm25_eff = float(MEMORY_SCORING_CONFIG["r_base_no_file_bm25_weight"])
        w_ngram_eff = float(MEMORY_SCORING_CONFIG["r_base_no_file_ngram_weight"])
        w_file_eff = 0.0

    scored_lessons: list[dict[str, Any]] = []
    tier0_candidates_all: list[dict[str, Any]] = []
    suppressed_tier5_ids: list[str] = []
    promotion_alerts: list[str] = []
    gov_breaches = verify_governance_seal(memory_root)
    today_date_obj = dt.date.today()
    t0_active_gate = float(MEMORY_SCORING_CONFIG.get("tier0_active_r_base_gate", 0.24))

    for l_item, raw_b, qcov, ng_qcov, ng_hits, best_ng_i in zip(
        lessons, raw_bm25_scores, q_idf_covs, ng_idf_covs, non_gen_counts, best_ng_idfs
    ):
        l_tier = str(l_item.get("tier", "TIER3"))
        lid_str = str(l_item.get("id", ""))
        l_scope = str(l_item.get("scope", "")).strip().lower()
        is_exact_id = lid_str.lower() in explicit_ids_queried
        bm25_sat = (raw_b / (raw_b + sat_k)) if raw_b > 0 else 0.0

        if l_tier == "TIER5" and not include_tier5:
            if bm25_sat >= float(MEMORY_SCORING_CONFIG["tier5_suppressed_gate_sat"]) or is_exact_id:
                suppressed_tier5_ids.append(lid_str)
            continue

        if not _scope_unlocked(l_scope, exact_id_hit=is_exact_id):
            _note_scope_suppressed(lid_str)
            continue

        bm25_norm = ((raw_b / max_bm25) * rel_conf) if raw_b > 0 else 0.0
        bm25_component = 0.65 * bm25_sat + 0.20 * bm25_norm + 0.15 * (qcov if raw_b > 0 else 0.0)

        word_dice_adj, fuzzy_w_hits, _max_dw = _word_trigram_signal(l_item)
        if explicit_ids_queried:
            cos_sim = _cosine_sim(q_ngrams, l_item.get("char_ngrams", {}))
            cos_adj = max(max(0.0, (cos_sim - 0.22) / 0.78), word_dice_adj)
        else:
            cos_adj = word_dice_adj
        overlap, matched_files_l = _compute_file_overlap(l_item)

        r_base = w_bm25_eff * bm25_component + w_ngram_eff * cos_adj + w_file_eff * overlap
        if lid_str in inv_boosted_lls and (raw_b > 0 or overlap > 0):
            r_base = min(1.0, r_base + 0.075)
        if is_exact_id:
            r_base = max(r_base, 0.95)
            bm25_sat = max(bm25_sat, 0.90)

        h_entry = hit_data.get(lid_str, {})
        activity_mod = _compute_activity_modifier(l_tier, str(l_item.get("title", "")), h_entry, ref_date_obj=today_date_obj)

        # Option A (`T0-5`) Dedicated Two-Lane `TIER0` Routing:
        # Local TIER0 laws never cannibalize Top-K slots unless explicitly queried by ID (`is_exact_id`).
        if l_tier == "TIER0":
            d_bare_t0 = ({x.lower() for x in (l_item.get("fb_fc") or l_item.get("touched_files") or ())} - self_companion_ignore)
            non_ambig_q = {f for f in q_bare if f not in _AMBIGUOUS_DOC_BNAMES}
            is_narrow_t0 = len(d_bare_t0) <= 3
            if pf_primary_base:
                primary_f_hit = is_narrow_t0 and (pf_primary_base in d_bare_t0)
            else:
                primary_f_hit = is_narrow_t0 and bool(non_ambig_q & d_bare_t0)
            t0_tangent_noise = (
                not is_exact_id
                and not primary_f_hit
                and len(q_tf) >= 3
                and (
                    (len(q_non_gen) >= 1 and ng_hits == 0 and cos_adj < 0.40)
                    or (len(q_non_gen) >= 3 and ng_hits <= 1 and ng_qcov < 0.34 and best_ng_i < 2.85 and cos_adj < 0.38)
                )
            )
            tier0_candidates_all.append({
                "id": lid_str,
                "project": canonical_proj,
                "tier": "TIER0",
                "r_base": round(r_base, 3),
                "bm25_sat": round(bm25_sat, 3),
                "activity_mod": activity_mod,
                "primary_file_hit": primary_f_hit,
                "is_active_match": bool((r_base >= t0_active_gate and not t0_tangent_noise) or primary_f_hit or is_exact_id),
                "location": f"{l_item['file']}{l_item['line_range']}",
                "touched_files": l_item.get("touched_files", []),
                "capsule_1line": l_item["capsule_1line"],
                "_l_item": l_item,
            })
            if not is_exact_id:
                continue

        # Multi-term specificity noise gate (suppresses pure-noise & single-weak-word false positives)
        if len(q_tf) >= 3 and not is_exact_id and not (include_tier5 and l_tier == "TIER5"):
            if len(q_non_gen) >= 1 and ng_hits == 0 and overlap == 0.0 and cos_adj < 0.40:
                continue
            if len(q_non_gen) >= 3 and ng_hits <= 1 and ng_qcov < 0.34 and best_ng_i < 2.85 and overlap == 0.0 and cos_adj < 0.38:
                continue

        l_arch = str(l_item.get("archetype", "trap")).strip().lower() or "trap"
        if l_tier == "TIER5" and include_tier5:
            w_tier = float(MEMORY_SCORING_CONFIG["tier5_opt_in_weight"])
        elif l_tier == "TIER4" and bm25_sat >= 0.78 and (overlap >= 0.5 or cos_adj >= 0.25):
            w_tier = float(MEMORY_SCORING_CONFIG.get("tier4_high_evidence_weight", 0.85))
        else:
            raw_w_t = TIER_GRAVITY_WEIGHTS.get(l_tier, 1.0)
            w_tier = _compute_tier2_taper_weight(
                l_tier,
                raw_w_t,
                l_arch,
                str(l_item.get("title", "")),
                h_entry,
                ref_date_obj=today_date_obj,
            )

        spec_gate = float(MEMORY_SCORING_CONFIG.get("tier2_specificity_parity_gate", 0.80))
        rel_cov_gate = (
            min(1.0, (max(bm25_norm, qcov) / spec_gate) ** 2)
            if (len(q_non_gen) >= 4 and overlap == 0.0 and spec_gate > 0.0)
            else 1.0
        )
        base_eff_w = (1.0 + (w_tier - 1.0) * min(1.0, bm25_sat / 0.45) * rel_cov_gate) if w_tier > 1.0 else w_tier
        effective_w = base_eff_w * activity_mod
        if is_exact_id:
            effective_w = max(effective_w, 3.0)
        final_score = (r_base * effective_w) if (r_base >= float(MEMORY_SCORING_CONFIG["r_base_floor"]) or is_exact_id) else 0.0
        if final_score <= 0.0:
            continue

        p_sigs = _evaluate_promotion_signals(l_tier, l_item.get("touched_files", []), h_entry)
        if p_sigs:
            promotion_alerts.append(
                f"[TIER_PROMOTION_CANDIDATE] `{lid_str}` (`{l_tier}`): {'; '.join(p_sigs)} "
                f"-> `sync_memory.py --project {canonical_proj} --set-tier {lid_str} TIER2`"
            )

        d_tf_keys = l_item.get("_tf_key_set")
        if d_tf_keys is None:
            d_tf_keys = frozenset((l_item.get("bm25_tf") or {}).keys())
            l_item["_tf_key_set"] = d_tf_keys
        d_active_tf = l_item.get("bm25f_tf") or l_item.get("bm25_tf") or {}
        matched_q_terms = sorted(
            [qt for qt in q_tf if qt in d_active_tf],
            key=lambda t: q_idf_map.get(t, 0.0),
            reverse=True,
        )
        scored_lessons.append({
            "id": lid_str,
            "project": canonical_proj,
            "is_sibling": False,
            "archetype": l_arch,
            "tier": l_tier,
            "r_base": round(r_base, 3),
            "bm25_sat": round(bm25_sat, 3),
            "file_overlap": round(overlap, 3),
            "activity_mod": activity_mod,
            "w_tier": round(effective_w, 2),
            "score": round(final_score, 3),
            "exact_id_match": is_exact_id,
            "location": f"{l_item['file']}{l_item['line_range']}",
            "touched_files": l_item.get("touched_files", []),
            "matched_q_terms": matched_q_terms,
            "capsule_1line": l_item["capsule_1line"],
            "promotion_signals": p_sigs,
            "_tf_keys": d_tf_keys,
            "_matched_files": matched_files_l,
            "_q_idfs": q_idf_map,
            "_tot_q_idf": total_q_idf,
        })

    # 3. Same-Entity (Same-Ecosystem) Cross-Project Radar Inheritance (`0%` cross-entity bleed)
    sibling_candidates: list[dict[str, Any]] = []
    q_low_raw = (query or "").lower()
    q_raw_words = frozenset(re.findall(r"[a-z0-9]+", q_low_raw))
    sib_floor = float(MEMORY_SCORING_CONFIG.get("sibling_r_base_floor", 0.20))
    all_ent_projects = idx_data.get("projects", {})
    any_explicit_sibling = False
    for sib_proj, sib_pdata in sorted(all_ent_projects.items()):
        if sib_proj == canonical_proj:
            continue
        if str(sib_pdata.get("entity", ent)).strip().lower() != ent.lower():
            continue
        sib_lessons = sib_pdata.get("lessons", [])
        if not sib_lessons:
            continue
        sib_all_words = [t for t in re.split(r"[^a-z0-9]+", sib_proj.lower()) if len(t) >= 3]
        sib_tokens = [
            t
            for t in sib_all_words
            if len(t) >= 4
            and t not in ("alchemical", "remote", "assembly", "toolhead", "rotational", "bowden", "docs", "tools", "profile")
        ]
        sib_multi_word_hits = sum(
            1 for w_s in sib_all_words if w_s != "alchemical" and w_s in q_raw_words
        )
        is_explicit_sib = (
            (sib_proj.lower() in q_low_raw)
            or (sib_multi_word_hits >= 2)
            or any(st in q_raw_words for st in sib_tokens)
        )
        if is_explicit_sib:
            any_explicit_sibling = True
        sib_scale = float(
            MEMORY_SCORING_CONFIG["sibling_explicit_project_weight"]
            if is_explicit_sib
            else MEMORY_SCORING_CONFIG["sibling_project_weight"]
        )
        sib_df = sib_pdata.get("proj_doc_freq") or ent_doc_freq
        sib_ndocs = max(1, int(sib_pdata.get("proj_total_docs", len(sib_lessons) or 1)))
        sib_avg_dl = float(sib_pdata.get("proj_avg_bm25f_len") or sib_pdata.get("proj_avg_doc_len") or avg_bm25f_dl) or 80.0
        sib_hits = all_hit_telemetry.get(sib_proj, {})

        sib_q_idf: dict[str, float] = {}
        for qt in q_tf:
            df_p = sib_df.get(qt, 1)
            df_e = ent_doc_freq.get(qt, 1)
            idf_p = math.log(1.0 + (sib_ndocs - df_p + 0.5) / (df_p + 0.5))
            idf_e = math.log(1.0 + (ent_total_docs - df_e + 0.5) / (df_e + 0.5))
            sib_q_idf[qt] = w_p_idf * idf_p + w_e_idf * idf_e
        sib_tot_idf = sum(sib_q_idf.values()) or 1.0
        sib_ng_tot_idf = sum(v for k, v in sib_q_idf.items() if k not in corpus_generic_tokens) or 1.0

        sib_raw_bm25: list[float] = []
        sib_qcovs: list[float] = []
        sib_ng_qcovs: list[float] = []
        sib_ng_counts: list[int] = []
        sib_best_ng_idfs: list[float] = []
        for s_item in sib_lessons:
            lesson_item_by_key[(sib_proj, str(s_item.get("id", "")))] = s_item
            sd_tf = s_item.get("bm25f_tf") or s_item.get("bm25_tf") or {}
            sdl = s_item.get("_dl")
            if sdl is None:
                sdl = sum(sd_tf.values()) or 1.0
                s_item["_dl"] = sdl
            s_score_b = 0.0
            s_m_idf = 0.0
            s_ng_idf = 0.0
            s_ngh = 0
            s_best_ng = 0.0
            for q_tok, q_cnt in q_tf.items():
                tf = float(sd_tf.get(q_tok, 0.0))
                if tf <= 0.0:
                    continue
                idf = sib_q_idf[q_tok]
                s_m_idf += idf
                if q_tok not in corpus_generic_tokens:
                    s_ngh += 1
                    s_ng_idf += idf
                    if idf > s_best_ng:
                        s_best_ng = idf
                denom = tf + k1 * (1.0 - b + b * (sdl / sib_avg_dl))
                s_score_b += idf * ((tf * (k1 + 1.0)) / denom) * min(3, q_cnt)
            sib_raw_bm25.append(s_score_b)
            sib_qcovs.append(s_m_idf / sib_tot_idf if q_tf else 0.0)
            sib_ng_qcovs.append(s_ng_idf / sib_ng_tot_idf if q_non_gen else 0.0)
            sib_ng_counts.append(s_ngh)
            sib_best_ng_idfs.append(s_best_ng)

        sib_active_max = max(
            (rb for li, rb in zip(sib_lessons, sib_raw_bm25) if li.get("tier") not in ("TIER4", "TIER5")),
            default=0.0,
        )
        sib_max_b = sib_active_max if sib_active_max > 0 else 1.0
        sib_rel_conf = min(1.0, sib_active_max / 3.2) if sib_active_max > 0 else 0.0

        for s_item, s_raw_b, s_qcov, s_ng_qcov, s_ngh, s_best_ng in zip(
            sib_lessons, sib_raw_bm25, sib_qcovs, sib_ng_qcovs, sib_ng_counts, sib_best_ng_idfs
        ):
            s_tier = str(s_item.get("tier", "TIER3"))
            s_id = str(s_item.get("id", ""))
            s_scope = str(s_item.get("scope", "")).strip().lower()
            s_exact = s_id.lower() in explicit_ids_queried
            if s_tier in ("TIER4", "TIER5") and not s_exact:
                continue
            if not _scope_unlocked(s_scope, exact_id_hit=s_exact):
                _note_scope_suppressed(s_id)
                continue
            s_sat = (s_raw_b / (s_raw_b + sat_k)) if s_raw_b > 0 else 0.0
            s_norm = ((s_raw_b / sib_max_b) * sib_rel_conf) if s_raw_b > 0 else 0.0
            s_bm25_comp = 0.65 * s_sat + 0.20 * s_norm + 0.15 * (s_qcov if s_raw_b > 0 else 0.0)
            sw_dice_adj, _sw_fuzzy_hits, _sw_max = _word_trigram_signal(s_item)
            if explicit_ids_queried:
                s_cos = _cosine_sim(q_ngrams, s_item.get("char_ngrams", {}))
                s_cos_adj = max(max(0.0, (s_cos - 0.22) / 0.78), sw_dice_adj)
            else:
                s_cos_adj = sw_dice_adj
            s_ov, s_matched_files = _compute_file_overlap(s_item)
            if not is_explicit_sib and not s_exact and not (s_ngh >= 1 or s_ov > 0.0):
                continue
            if len(q_tf) >= 3 and not s_exact:
                if len(q_non_gen) >= 1 and s_ngh == 0 and s_ov == 0.0 and s_cos_adj < 0.40:
                    continue
                if len(q_non_gen) >= 3 and s_ngh <= 1 and s_ng_qcov < 0.34 and s_best_ng < 2.85 and s_ov == 0.0 and s_cos_adj < 0.38:
                    continue
            s_r_base = w_bm25_eff * s_bm25_comp + w_ngram_eff * s_cos_adj + w_file_eff * s_ov
            if s_exact:
                s_r_base = max(s_r_base, 0.95)
                s_sat = max(s_sat, 0.90)
            if s_r_base < sib_floor and not s_exact:
                continue
            s_arch = str(s_item.get("archetype", "trap")).strip().lower() or "trap"
            if s_tier == "TIER0":
                if (s_sat < 0.60 or not (s_ngh >= 1 or s_ov > 0.0)) and not s_exact:
                    continue
                sw_tier = 2.0
            else:
                sw_tier = _compute_tier2_taper_weight(
                    s_tier,
                    TIER_GRAVITY_WEIGHTS.get(s_tier, 1.0),
                    s_arch,
                    str(s_item.get("title", "")),
                    sib_hits.get(s_id, {}),
                    ref_date_obj=today_date_obj,
                )
            s_act = _compute_activity_modifier(s_tier, str(s_item.get("title", "")), sib_hits.get(s_id, {}), ref_date_obj=today_date_obj)
            s_base_eff_w = (1.0 + (sw_tier - 1.0) * min(1.0, s_sat / 0.45)) if sw_tier > 1.0 else sw_tier
            s_eff_w = s_base_eff_w * s_act * sib_scale
            if s_exact:
                s_eff_w = max(s_eff_w, 3.0)
            s_final = s_r_base * s_eff_w
            sd_active_tf = s_item.get("bm25f_tf") or s_item.get("bm25_tf") or {}
            s_matched_q = sorted(
                [qt for qt in q_tf if qt in sd_active_tf],
                key=lambda t: sib_q_idf.get(t, 0.0),
                reverse=True,
            )
            sibling_candidates.append({
                "id": s_id,
                "project": sib_proj,
                "is_sibling": True,
                "explicit_sibling": is_explicit_sib,
                "archetype": s_arch,
                "tier": s_tier,
                "r_base": round(s_r_base, 3),
                "bm25_sat": round(s_sat, 3),
                "file_overlap": round(s_ov, 3),
                "activity_mod": s_act,
                "w_tier": round(s_eff_w, 2),
                "score": round(s_final, 3),
                "exact_id_match": s_exact,
                "location": f"{s_item['file']}{s_item['line_range']}",
                "touched_files": s_item.get("touched_files", []),
                "matched_q_terms": s_matched_q,
                "capsule_1line": f"[ECOSYSTEM SIBLING: {sib_proj}] {s_item['capsule_1line']}",
                "promotion_signals": [],
                "_tf_keys": s_item.get("_tf_key_set") or s_item.setdefault("_tf_key_set", frozenset((s_item.get("bm25_tf") or {}).keys())),
                "_matched_files": s_matched_files,
                "_q_idfs": sib_q_idf,
                "_tot_q_idf": sib_tot_idf,
            })

    # 3b & 3c. Unified Shared Shelf Scorer (`Principles/` Clean-Room + `Host_Runtime/` Shared Workstation/LLM Constraints)
    def _score_shared_shelf(
        shelf_bundle: dict[str, Any],
        *,
        shelf_project: str,
        tel_key: str,
        badge_prefix: str,
        floor_cfg: float,
        cc_w_cfg: float,
        dom_w_cfg: float,
        flag_key: str,
    ) -> tuple[list[dict[str, Any]], bool]:
        entries = shelf_bundle.get("entries", [])
        if not entries:
            return [], False
        any_explicit = False
        sh_df = shelf_bundle.get("proj_doc_freq") or ent_doc_freq
        sh_ndocs = max(1, int(shelf_bundle.get("proj_total_docs", len(entries) or 1)))
        sh_avg_dl = float(shelf_bundle.get("proj_avg_bm25f_len") or avg_bm25f_dl) or 80.0
        sh_hits_tel = all_hit_telemetry.get(tel_key, {})

        sh_q_idf: dict[str, float] = {}
        for qt in q_tf:
            df_p = sh_df.get(qt, 1)
            df_e = ent_doc_freq.get(qt, 1)
            idf_p = math.log(1.0 + (sh_ndocs - df_p + 0.5) / (df_p + 0.5))
            idf_e = math.log(1.0 + (ent_total_docs - df_e + 0.5) / (df_e + 0.5))
            sh_q_idf[qt] = w_p_idf * idf_p + w_e_idf * idf_e
        sh_tot_idf = sum(sh_q_idf.values()) or 1.0
        sh_ng_tot_idf = sum(v for k, v in sh_q_idf.items() if k not in corpus_generic_tokens) or 1.0

        raw_bm25: list[float] = []
        qcovs: list[float] = []
        ng_qcovs: list[float] = []
        ng_counts: list[int] = []
        best_ng_idfs: list[float] = []
        for s_it in entries:
            lesson_item_by_key[(shelf_project, str(s_it.get("id", "")))] = s_it
            pd_tf = s_it.get("bm25f_tf") or s_it.get("bm25_tf") or {}
            pdl = s_it.get("_dl")
            if pdl is None:
                pdl = sum(pd_tf.values()) or 1.0
                s_it["_dl"] = pdl
            p_score_b = 0.0
            p_m_idf = 0.0
            p_ng_idf = 0.0
            p_ngh = 0
            p_best_ng = 0.0
            for q_tok, q_cnt in q_tf.items():
                tf = float(pd_tf.get(q_tok, 0.0))
                if tf <= 0.0:
                    continue
                idf = sh_q_idf[q_tok]
                p_m_idf += idf
                if q_tok not in corpus_generic_tokens:
                    p_ngh += 1
                    p_ng_idf += idf
                    if idf > p_best_ng:
                        p_best_ng = idf
                denom = tf + k1 * (1.0 - b + b * (pdl / sh_avg_dl))
                p_score_b += idf * ((tf * (k1 + 1.0)) / denom) * min(3, q_cnt)
            raw_bm25.append(p_score_b)
            qcovs.append(p_m_idf / sh_tot_idf if q_tf else 0.0)
            ng_qcovs.append(p_ng_idf / sh_ng_tot_idf if q_non_gen else 0.0)
            ng_counts.append(p_ngh)
            best_ng_idfs.append(p_best_ng)

        active_max = max(
            (rb for li, rb in zip(entries, raw_bm25) if li.get("tier") not in ("TIER4", "TIER5") or include_tier5),
            default=0.0,
        )
        max_b = active_max if active_max > 0 else 1.0
        rel_conf = min(1.0, active_max / 3.2) if active_max > 0 else 0.0

        cands: list[dict[str, Any]] = []
        for s_it, p_raw_b, p_qcov, p_ng_qcov, p_ngh, p_best_ng in zip(
            entries, raw_bm25, qcovs, ng_qcovs, ng_counts, best_ng_idfs
        ):
            p_tier = str(s_it.get("tier", "TIER2"))
            p_id = str(s_it.get("id", ""))
            p_scope = str(s_it.get("scope", "")).strip().lower()
            p_arch = str(s_it.get("archetype", "trap")).strip().lower() or "trap"
            p_exact = p_id.lower() in explicit_ids_queried
            p_sat = (p_raw_b / (p_raw_b + sat_k)) if p_raw_b > 0 else 0.0
            if p_tier == "TIER5" and not include_tier5:
                if p_sat >= float(MEMORY_SCORING_CONFIG["tier5_suppressed_gate_sat"]) or p_exact:
                    suppressed_tier5_ids.append(p_id)
                continue
            if not _scope_unlocked(p_scope, exact_id_hit=p_exact):
                _note_scope_suppressed(p_id)
                continue
            p_norm = ((p_raw_b / max_b) * rel_conf) if p_raw_b > 0 else 0.0
            p_bm25_comp = 0.65 * p_sat + 0.20 * p_norm + 0.15 * (p_qcov if p_raw_b > 0 else 0.0)
            pw_dice_adj, _pw_hits, _pw_max = _word_trigram_signal(s_it)
            if explicit_ids_queried:
                p_cos = _cosine_sim(q_ngrams, s_it.get("char_ngrams", {}))
                p_cos_adj = max(max(0.0, (p_cos - 0.22) / 0.78), pw_dice_adj)
            else:
                p_cos_adj = pw_dice_adj
            p_ov, p_matched_files = _compute_file_overlap(s_it)
            if len(q_tf) >= 3 and not p_exact and not (include_tier5 and p_tier == "TIER5"):
                if len(q_non_gen) >= 1 and p_ngh == 0 and p_ov == 0.0 and p_cos_adj < 0.40:
                    continue
                if len(q_non_gen) >= 3 and p_ngh <= 1 and p_ng_qcov < 0.34 and p_best_ng < 2.85 and p_ov == 0.0 and p_cos_adj < 0.38:
                    continue
            p_r_base = w_bm25_eff * p_bm25_comp + w_ngram_eff * p_cos_adj + w_file_eff * p_ov
            if p_exact:
                p_r_base = max(p_r_base, 0.95)
                p_sat = max(p_sat, 0.90)
            if p_r_base < floor_cfg and not p_exact:
                continue
            is_domain_match = bool(p_exact or p_scope or p_ov > 0.0)
            if is_domain_match:
                any_explicit = True
            p_scale = dom_w_cfg if is_domain_match else cc_w_cfg
            if p_tier == "TIER5" and include_tier5:
                pw_tier = float(MEMORY_SCORING_CONFIG["tier5_opt_in_weight"])
            elif p_tier == "TIER0":
                pw_tier = 2.0
            else:
                pw_tier = _compute_tier2_taper_weight(
                    p_tier,
                    TIER_GRAVITY_WEIGHTS.get(p_tier, 1.0),
                    p_arch,
                    str(s_it.get("title", "")),
                    sh_hits_tel.get(p_id, {}),
                    ref_date_obj=today_date_obj,
                )
            p_act = _compute_activity_modifier(p_tier, str(s_it.get("title", "")), sh_hits_tel.get(p_id, {}), ref_date_obj=today_date_obj)
            p_base_eff_w = (1.0 + (pw_tier - 1.0) * min(1.0, p_sat / 0.45)) if pw_tier > 1.0 else pw_tier
            p_eff_w = p_base_eff_w * p_act * p_scale
            if p_exact:
                p_eff_w = max(p_eff_w, 3.0)
            p_final = p_r_base * p_eff_w
            pd_active_tf = s_it.get("bm25f_tf") or s_it.get("bm25_tf") or {}
            p_matched_q = sorted(
                [qt for qt in q_tf if qt in pd_active_tf],
                key=lambda t: sh_q_idf.get(t, 0.0),
                reverse=True,
            )
            cands.append({
                "id": p_id,
                "project": shelf_project,
                "is_sibling": False,
                "is_principle": (flag_key == "is_principle"),
                "is_host_runtime": (flag_key == "is_host_runtime"),
                "archetype": p_arch,
                "tier": p_tier,
                "r_base": round(p_r_base, 3),
                "bm25_sat": round(p_sat, 3),
                "file_overlap": round(p_ov, 3),
                "activity_mod": p_act,
                "w_tier": round(p_eff_w, 2),
                "score": round(p_final, 3),
                "exact_id_match": p_exact,
                "location": f"{s_it['file']}{s_it['line_range']}",
                "touched_files": s_it.get("touched_files", []),
                "matched_q_terms": p_matched_q,
                "capsule_1line": f"{badge_prefix} {s_it['capsule_1line']}",
                "promotion_signals": [],
                "_tf_keys": s_it.get("_tf_key_set") or s_it.setdefault("_tf_key_set", frozenset((s_it.get("bm25_tf") or {}).keys())),
                "_matched_files": p_matched_files,
                "_q_idfs": sh_q_idf,
                "_tot_q_idf": sh_tot_idf,
            })
        return cands, any_explicit

    principle_candidates, any_explicit_principle = _score_shared_shelf(
        _load_principles_entries(memory_root),
        shelf_project="Principles",
        tel_key="__principles__",
        badge_prefix="[PRINCIPLE]",
        floor_cfg=float(MEMORY_SCORING_CONFIG.get("principle_r_base_floor", 0.18)),
        cc_w_cfg=float(MEMORY_SCORING_CONFIG.get("principle_cross_cutting_weight", 0.78)),
        dom_w_cfg=float(MEMORY_SCORING_CONFIG.get("principle_domain_match_weight", 1.00)),
        flag_key="is_principle",
    )
    host_runtime_candidates: list[dict[str, Any]] = []
    any_explicit_host = False
    if bool(MEMORY_SCORING_CONFIG.get("enable_host_runtime_shelf", True)):
        host_runtime_candidates, any_explicit_host = _score_shared_shelf(
            _load_host_runtime_entries(memory_root),
            shelf_project="Host_Runtime",
            tel_key="__host_runtime__",
            badge_prefix="[HOST_RUNTIME]",
            floor_cfg=float(MEMORY_SCORING_CONFIG.get("host_runtime_r_base_floor", 0.18)),
            cc_w_cfg=float(MEMORY_SCORING_CONFIG.get("host_runtime_cross_cutting_weight", 0.82)),
            dom_w_cfg=float(MEMORY_SCORING_CONFIG.get("host_runtime_domain_weight", 0.95)),
            flag_key="is_host_runtime",
        )

    # 4. `S3` Adaptive Top-K (`3..6`) + `S5` Facet/File MMR + Archive Anti-Amnesia Slot
    scored_lessons.sort(key=lambda x: (1 if x.get("exact_id_match") else 0, x["score"], x["r_base"]), reverse=True)
    sibling_candidates.sort(key=lambda x: (1 if x.get("exact_id_match") else 0, x["score"], x["r_base"]), reverse=True)
    principle_candidates.sort(key=lambda x: (1 if x.get("exact_id_match") else 0, x["score"], x["r_base"]), reverse=True)
    host_runtime_candidates.sort(key=lambda x: (1 if x.get("exact_id_match") else 0, x["score"], x["r_base"]), reverse=True)

    base_k = int(MEMORY_SCORING_CONFIG.get("adaptive_topk_base", 3))
    max_k_cap = int(MEMORY_SCORING_CONFIG.get("adaptive_topk_max", 6))
    if top_k is not None:
        max_pool_k = max(1, int(top_k))
    else:
        max_pool_k = max_k_cap

    multi_strong_siblings = (
        len([s for s in sibling_candidates if s["r_base"] >= 0.30]) >= 2
        and (not scored_lessons or scored_lessons[0]["r_base"] < 0.30)
    )
    if any_explicit_sibling or multi_strong_siblings or any(s.get("exact_id_match") for s in sibling_candidates):
        combined_pool = scored_lessons + sibling_candidates
    else:
        max_implicit_sib = max(1, max_pool_k - len(scored_lessons)) if len(scored_lessons) < max_pool_k else 1
        combined_pool = scored_lessons + sibling_candidates[:max_implicit_sib]
    if principle_candidates:
        if any_explicit_principle or not scored_lessons or scored_lessons[0]["r_base"] < 0.30:
            combined_pool = combined_pool + principle_candidates
        else:
            max_implicit_prin = max(2, max_pool_k - len(scored_lessons))
            combined_pool = combined_pool + principle_candidates[:max_implicit_prin]
    if host_runtime_candidates:
        if any_explicit_host or not scored_lessons or scored_lessons[0]["r_base"] < 0.30:
            combined_pool = combined_pool + host_runtime_candidates
        else:
            max_implicit_hr = max(2, max_pool_k - len(scored_lessons))
            combined_pool = combined_pool + host_runtime_candidates[:max_implicit_hr]
    combined_pool.sort(key=lambda x: (1 if x.get("exact_id_match") else 0, x["score"], x["r_base"]), reverse=True)

    if top_k is not None:
        eff_k = max(1, int(top_k))
    else:
        eff_k = base_k
        if len(combined_pool) > base_k:
            s1 = combined_pool[0]["score"]
            rb_gate = float(MEMORY_SCORING_CONFIG.get("adaptive_topk_r_base_gate", 0.33))
            rel_gate = float(MEMORY_SCORING_CONFIG.get("adaptive_topk_rel_gate", 0.45))
            qualifying_cnt = sum(
                1
                for idx_c, c_ex in enumerate(combined_pool)
                if idx_c < base_k or (c_ex["r_base"] >= rb_gate and c_ex["score"] >= rel_gate * s1)
            )
            eff_k = min(max_pool_k, max(base_k, qualifying_cnt), len(combined_pool))

    is_design_query = bool(
        re.search(
            r"\b(?:tradeoff|trade-off|design|alternative|alternatives|architecture|approach|compare|strategy|pattern|patterns|options)\b",
            query or "",
            re.IGNORECASE,
        )
    )
    top_matches_raw = _select_mmr_candidates(combined_pool, eff_k, design_intent=is_design_query)

    # Archive Anti-Amnesia Slot: guarantee 1 slot for high-evidence local TIER3/TIER4 post-mortem when Top-K is all TIER2/Sibling
    if top_matches_raw and not any(m["tier"] in ("TIER3", "TIER4") and not m.get("is_sibling") for m in top_matches_raw):
        best_arch = next(
            (
                c
                for c in scored_lessons
                if c["tier"] in ("TIER3", "TIER4")
                and (c["r_base"] >= 0.42 or (c["bm25_sat"] >= 0.76 and c.get("file_overlap", 0.0) >= 0.5))
            ),
            None,
        )
        if best_arch is not None:
            if top_k is None and len(top_matches_raw) < max_pool_k:
                top_matches_raw.append(best_arch)
            elif len(top_matches_raw) >= 2 and best_arch["r_base"] >= top_matches_raw[-1]["r_base"] - 0.04:
                top_matches_raw[-1] = best_arch

    # Strip internal `_tf_keys` from public `top_matches` dicts
    top_matches: list[dict[str, Any]] = []
    for tm in top_matches_raw:
        tm_clean = {k: v for k, v in tm.items() if not k.startswith("_")}
        top_matches.append(tm_clean)

    # 5. Option A (`T0-5`) Relevance-Sorted `TIER0` Split (`Active Match` vs `Unmatched Session-Loaded IDs`)
    top_match_ids_all = {m["id"] for m in top_matches}
    tier0_candidates_all.sort(key=lambda x: (x["r_base"], x["bm25_sat"]), reverse=True)
    extra_t0_sorted = [p for p in tier0_candidates_all if p["id"] not in top_match_ids_all][:3]
    active_t0 = [p for p in extra_t0_sorted if p["is_active_match"]]
    unmatched_t0 = sorted([p for p in extra_t0_sorted if not p["is_active_match"]], key=lambda p: p["id"])

    t0_ledger_parts: list[str] = []
    for p_act in active_t0:
        t0_ledger_parts.append(f"{p_act['id']}(active)")
    for p_unm in unmatched_t0:
        t0_ledger_parts.append(f"{p_unm['id']}(held)")
    t0_ids_str = ", ".join(t0_ledger_parts) if t0_ledger_parts else "none"

    t1_sub_names = (
        ", ".join(re.sub(r"\*{2,}", "", inv["subsystem"].split("(")[0].replace("`", "")).strip() for inv in top_invariants)
        if top_invariants
        else "none"
    )
    hit_parts: list[str] = []
    for m_item in top_matches:
        if m_item.get("is_principle"):
            hit_parts.append(f"[PRINCIPLE] {m_item['id']}({m_item['score']:.2f})")
        elif m_item.get("is_host_runtime"):
            hit_parts.append(f"[HOST_RUNTIME] {m_item['id']}({m_item['score']:.2f})")
        elif m_item.get("is_sibling") and m_item.get("project"):
            hit_parts.append(f"[SIBLING:{m_item['project']}] {m_item['id']}({m_item['score']:.2f})")
        else:
            hit_parts.append(f"{m_item['id']}({m_item['score']:.2f})")
    hits_str = ", ".join(hit_parts) if hit_parts else "none"
    supp_str = f"T5({len(suppressed_tier5_ids)})" if suppressed_tier5_ids else "0"
    ledger_memory_line = (
        f"`{canonical_proj}` (`--recall`) -> "
        f"`T0`: `{t0_ids_str}` | `T1`: `{t1_sub_names}` | "
        f"`Hits`: `{hits_str}` | `Suppressed`: `{supp_str}`"
    )

    kickstart_seen = _has_kickstart_marker(memory_root, canonical_proj)

    # Pre-fetch on-demand disk slices only for selected Top-K + active TIER0s (never TIER5 unless include_tier5)
    hyd_max_cfg = int(MEMORY_SCORING_CONFIG.get("s6_hydrate_max_chars", 1350))
    hyd_gate_cfg = float(MEMORY_SCORING_CONFIG.get("s6_hydrate_r_base_gate", 0.48))
    fields_cache: dict[tuple[str, str], dict[str, str]] = {}
    for m_item in top_matches:
        m_key = (str(m_item.get("project", canonical_proj)), str(m_item["id"]))
        src_l = lesson_item_by_key.get(m_key)
        if src_l is not None and (src_l.get("tier") != "TIER5" or include_tier5):
            fields_cache[m_key] = _load_lesson_fields_on_demand(memory_root, src_l, max_hyd_chars=hyd_max_cfg)
    for p0 in active_t0:
        t0_key = (canonical_proj, str(p0["id"]))
        if t0_key not in fields_cache:
            fields_cache[t0_key] = _load_lesson_fields_on_demand(memory_root, p0["_l_item"], max_hyd_chars=hyd_max_cfg)

    # 6. Build `<MEMORY_DECISION_PACKET>` with `S6_Budgeted`, `S2`, `[GUARDRAIL CONTEXT ONLY]`, & 4-Pass Anti-Bombing Budgeter
    def _assemble_packet(
        r1_mk: int,
        r1_rb: int,
        r2_mk: int,
        r2_rb: int,
        cap_lim: int,
        hydrate_ranks: set[int],
        hydrate_t0_flag: bool,
        hyd_char_cap: int,
        s2_snip_cap: int,
    ) -> str:
        lines_p = [
            f"<MEMORY_DECISION_PACKET project=\"{canonical_proj}\" entity=\"{ent}\" query=\"{query}\">",
        ]
        if gov_breaches:
            lines_p.append("  [!] [MEMORY_RULE_GOVERNANCE_BREACH]:")
            for gb in gov_breaches[:2]:
                lines_p.append(f"      - {gb['code']}: {_truncate_markdown_safe(gb['detail'], 200)}")
        if manual_chk["manual_edits_detected"]:
            lines_p.append("  [!] [MANUAL_MEMORY_EDIT_DETECTED]:")
            for imp in manual_chk["structural_impacts"][:2]:
                lines_p.append(f"      - {_truncate_markdown_safe(imp, 180)}")
            lines_p.append(f"      - Repair Command: `{manual_chk['remediation_cmd']}`")

        if active_t0:
            lines_p.append("  [TIER0 Pinned Project Laws — ACTIVE QUERY MATCH]:")
            for p0 in active_t0:
                t0_f = fields_cache.get((canonical_proj, str(p0["id"])), {})
                if hydrate_t0_flag and p0["r_base"] >= 0.50 and hyd_char_cap > 0 and t0_f.get("hydrated_budgeted"):
                    hyd_t0 = _truncate_markdown_safe(t0_f["hydrated_budgeted"], hyd_char_cap)
                    lines_p.append(
                        f"    • [{p0['id']}] ({p0['location']} | R_base={p0['r_base']:.2f}) "
                        f"[FULL-CONTEXT HYDRATED | GUARDRAIL CONTEXT ONLY — verify live specs in repo/BOM/.cfg]:\n"
                        f"      {hyd_t0}"
                    )
                else:
                    t0_cap = _truncate_markdown_safe(
                        p0["capsule_1line"], min(cap_lim, int(MEMORY_SCORING_CONFIG["tier0_pinned_chars"]))
                    )
                    lines_p.append(f"    • [{p0['id']}] ({p0['location']} | R_base={p0['r_base']:.2f}): {t0_cap}")
        if unmatched_t0:
            if kickstart_seen:
                held_csv = ", ".join(p["id"] for p in unmatched_t0)
                lines_p.append(f"  [TIER0 Unmatched (Already Loaded at Session Start): {held_csv}]")
            else:
                lines_p.append("  [TIER0 Unmatched (Cold Session Baseline — --kickstart not run yet)]:")
                for p_cold in unmatched_t0:
                    c_cap = _truncate_markdown_safe(p_cold["capsule_1line"], 220)
                    lines_p.append(f"    • [{p_cold['id']}] ({p_cold['location']}): {c_cap}")

        if top_invariants:
            lines_p.append("  [TIER1 Subsystem Invariants (`SUBSYSTEM-INVARIANTS`)]:")
            for idx_inv, minv in enumerate(top_invariants):
                mk_lim = r1_mk if idx_inv == 0 else r2_mk
                rb_lim = r1_rb if idx_inv == 0 else r2_rb
                mk_s = _truncate_markdown_safe(minv["must_keep"], mk_lim)
                rb_s = _truncate_markdown_safe(minv["retired_bloat"], rb_lim)
                lines_p.append(f"    • {minv['subsystem']}:")
                lines_p.append(f"      - Must-Keep: {mk_s}")
                lines_p.append(f"      - Never Re-Add: {rb_s}")

        lines_p.append(
            f"  [Top-{len(top_matches)} Lesson Radar Capsules (`--lesson-id <ID>` for detail)]:"
        )
        if top_matches:
            for rank_idx, m_item in enumerate(top_matches, start=1):
                w_fmt = f"{m_item['w_tier']:.2f}".rstrip("0").rstrip(".")
                if "." not in w_fmt:
                    w_fmt += ".0"
                m_key = (str(m_item.get("project", canonical_proj)), str(m_item["id"]))
                mf = fields_cache.get(m_key, {})
                qualifies_hyd = (
                    rank_idx in hydrate_ranks
                    and hyd_char_cap > 0
                    and bool(mf.get("hydrated_budgeted"))
                    and (
                        m_item["r_base"] >= hyd_gate_cfg
                        or m_item.get("exact_id_match")
                        or (bool(pf_primary_base) and float(m_item.get("file_overlap", 0.0)) >= 0.75)
                    )
                )
                sib_prefix = (
                    "[CROSS-CUTTING PRINCIPLE] "
                    if m_item.get("is_principle")
                    else (
                        f"[ECOSYSTEM SIBLING: {m_item['project']}] "
                        if (m_item.get("is_sibling") and m_item.get("project"))
                        else ""
                    )
                )
                if qualifies_hyd:
                    hyd_body = _truncate_markdown_safe(mf["hydrated_budgeted"], hyd_char_cap)
                    lines_p.append(
                        f"    Rank #{rank_idx}: [{m_item['id']}] [{m_item['tier']}] "
                        f"(Score: {m_item['score']:.2f} = {m_item['r_base']:.2f} x {w_fmt} | {m_item['location']}) "
                        f"{sib_prefix}[FULL-CONTEXT HYDRATED | GUARDRAIL CONTEXT ONLY — verify live specs in repo/BOM/.cfg]\n"
                        f"      {hyd_body}"
                    )
                else:
                    cap_s = _truncate_markdown_safe(m_item["capsule_1line"], cap_lim)
                    prov_str = ""
                    snip_line = ""
                    if s2_snip_cap > 0:
                        f_prov = ",".join(m_item.get("touched_files", [])[:3]) or "—"
                        t_prov = ",".join(m_item.get("matched_q_terms", [])[:4]) or "—"
                        prov_str = f" [files={f_prov} | terms={t_prov}]"
                        src_cap_l = lesson_item_by_key.get(m_key)
                        if src_cap_l is not None and cap_s == m_item["capsule_1line"]:
                            cap_stems = src_cap_l.get("_cap_stems")
                            if cap_stems is None:
                                cap_stems = frozenset(_tokenize_for_bm25(cap_s).keys())
                                src_cap_l["_cap_stems"] = cap_stems
                        else:
                            cap_stems = frozenset(_tokenize_for_bm25(cap_s).keys())
                        missing_stems = sorted(
                            [qt for qt in m_item.get("matched_q_terms", []) if qt not in cap_stems],
                            key=lambda s: q_idf_map.get(s, 0.0),
                            reverse=True,
                        )
                        ev_snip = _build_dynamic_evidence_snippet(
                            mf, missing_stems, max_chars=s2_snip_cap
                        )
                        if ev_snip:
                            snip_line = f"\n      ↳ Evidence: {ev_snip}"
                    lines_p.append(
                        f"    Rank #{rank_idx}: [{m_item['id']}] [{m_item['tier']}] "
                        f"(Score: {m_item['score']:.2f} = {m_item['r_base']:.2f} x {w_fmt} | {m_item['location']})"
                        f"{prov_str} — {cap_s}{snip_line}"
                    )
        else:
            lines_p.append("    (No lesson exceeded R_base >= 0.13 semantic threshold for this query.)")

        if suppressed_tier5_ids:
            ids_csv = ", ".join(f"`{sid}`" for sid in suppressed_tier5_ids[:3])
            first_sid = suppressed_tier5_ids[0]
            lines_p.append(
                f"  [TIER5_SUPPRESSED]: Retired {ids_csv} matched (`0.0x` weight; inspect `--project {canonical_proj} --lesson-id {first_sid}` for history)."
            )

        if scope_suppressed_ids:
            sc_csv = ", ".join(scope_suppressed_ids[:5])
            sc_more = f", +{len(scope_suppressed_ids) - 5} more" if len(scope_suppressed_ids) > 5 else ""
            lines_p.append(f"  [SCOPE_SUPPRESSED: {len(scope_suppressed_ids)} ({sc_csv}{sc_more})]")

        if promotion_alerts:
            lines_p.append("  [Issue 3C True Friction Promotion Candidates]:")
            for pa in promotion_alerts[:2]:
                lines_p.append(f"    * {pa}")

        lines_p.append(f"  [LEDGER_MEMORY_LINE]: {ledger_memory_line}")
        lines_p.append("</MEMORY_DECISION_PACKET>")
        return "\n".join(lines_p)

    r1_mk = int(MEMORY_SCORING_CONFIG["rank1_tier1_must_keep_chars"])
    r1_rb = int(MEMORY_SCORING_CONFIG["rank1_tier1_never_add_chars"])
    r2_mk = int(MEMORY_SCORING_CONFIG["rank2_tier1_must_keep_chars"])
    r2_rb = int(MEMORY_SCORING_CONFIG["rank2_tier1_never_add_chars"])
    cap_def = int(MEMORY_SCORING_CONFIG.get("capsule_max_chars", 460))
    s2_def = int(MEMORY_SCORING_CONFIG.get("s2_evidence_snippet_chars", 155))
    duty_budgets = MEMORY_SCORING_CONFIG.get("duty_char_budgets", {})
    pkt_char_ceil = int(duty_budgets.get("packet", 7200))

    # Progressive Anti-Bombing Character Budgeter (`D-3A`): strictly enforces `len(packet_text) <= duty_char_budgets["packet"]`
    packet_text = _assemble_packet(r1_mk, r1_rb, r2_mk, r2_rb, cap_def, {1, 2}, True, hyd_max_cfg, s2_def)
    if len(packet_text) > pkt_char_ceil:
        packet_text = _assemble_packet(r1_mk, r1_rb, 460, 260, 420, {1, 2}, False, 1150, 130)
    if len(packet_text) > pkt_char_ceil:
        packet_text = _assemble_packet(720, 380, 320, 200, 340, {1}, False, 850, 95)
    if len(packet_text) > pkt_char_ceil:
        packet_text = _assemble_packet(480, 240, 160, 100, 180, set(), False, 0, 0)
    if len(packet_text) > pkt_char_ceil:
        packet_text = _assemble_packet(320, 180, 0, 0, 140, set(), False, 0, 0)
    pkt_chars = len(packet_text)
    tok_est = int(len(packet_text.split()) * 1.3)

    return {
        "status": "PASS",
        "project": canonical_proj,
        "entity": ent,
        "query": query,
        "scope": scope_norm,
        "target_files": file_list,
        "manual_edits_detected": manual_chk["manual_edits_detected"],
        "manual_edit_report": manual_chk,
        "matched_invariants": top_invariants,
        "top_matches": top_matches,
        "tier0_active_matches": [
            {k: v for k, v in p.items() if not k.startswith("_")} for p in active_t0
        ],
        "tier0_unmatched_ids": [p["id"] for p in unmatched_t0],
        "kickstart_seen_in_session": kickstart_seen,
        "suppressed_tier5_ids": suppressed_tier5_ids,
        "scope_suppressed_count": len(scope_suppressed_ids),
        "scope_suppressed_ids": scope_suppressed_ids,
        "promotion_alerts": promotion_alerts,
        "ledger_memory_line": ledger_memory_line,
        "packet_char_count": pkt_chars,
        "duty_budget_chars": pkt_char_ceil,
        "packet_token_estimate": tok_est,
        "header": f"=== 🧠 Front-of-Decision Memory Recall [{canonical_proj}]: {len(top_matches)} Radar Capsule(s) ===",
        "content": packet_text,
    }


def preflight_script_edit(
    memory_root: Path,
    project_name: str,
    script_query: str,
    repo_override: Path | None = None,
    scope: str = "",
) -> dict[str, Any]:
    """
    Unified Pre-Edit Contract & Memory Radar Gate (`--preflight <script.py>` — Decisions 4A, 4B, 4C):
      1. Resolves `<script.py>` inside the project repository or Homunculus framework root.
      2. Loads the TIER1 clean-room contract from `scripts/script_contracts.json` (`must_keep_invariants`,
         `retired_anti_patterns`, `coupled_functional_1hop`, `coupled_data_contracts`, `required_tests`).
      3. Records a preflight receipt in `.cache/preflight_state.json` bound to `(script_rel_path, pre_edit_blob_sha256, session_date)`.
      4. Derives effective `D-1A` scope (`skill:<mod>` / `addon:<mod>` for skill/addon scripts), calls `recall_project_memory()`,
         and enforces `duty_char_budgets["cold_load"]` (`<= 12,000` chars).
    """
    scope_norm, scope_err = _normalize_memory_scope(scope)
    if scope_err:
        return {
            "status": "FAIL",
            "code": "INVALID_MEMORY_SCOPE",
            "project": project_name,
            "detail": scope_err,
        }
    memory_root = memory_root.resolve()
    hub_path, mounted_repo, _fm, _stage = resolve_project_repo_state(memory_root, project_name, repo_override)
    canonical_proj = hub_path.stem
    search_root = mounted_repo if mounted_repo is not None else HOMUNCULUS_ROOT

    q_clean = script_query.strip()
    q_base = os.path.basename(q_clean)
    matched_script: Path | None = None
    for cand_root in (search_root, HOMUNCULUS_ROOT):
        cand_direct = (cand_root / q_clean).resolve()
        if cand_direct.is_file():
            matched_script = cand_direct
            break
        for sub in ("scripts", "skills", "addons"):
            sdir = cand_root / sub
            if sdir.is_dir():
                for py_f in sorted(sdir.rglob("*.py")):
                    if py_f.name.lower() == q_base.lower() or py_f.stem.lower() == q_base.lower():
                        matched_script = py_f
                        break
            if matched_script is not None:
                break
        if matched_script is None and cand_root.is_dir():
            for rw_p, dw_p, fw_p in os.walk(cand_root):
                dw_p[:] = sorted(d for d in dw_p if d not in IGNORED_TREE_DIRS and (Path(rw_p) / d).resolve() != memory_root)
                for fn_p in sorted(fw_p):
                    if Path(fn_p).suffix.lower() in (".py", ".sh", ".ps1") and (
                        fn_p.lower() == q_base.lower() or Path(fn_p).stem.lower() == q_base.lower()
                    ):
                        matched_script = Path(rw_p) / fn_p
                        break
                if matched_script is not None:
                    break
        if matched_script is not None:
            break

    contract: dict[str, Any] = {}
    pf_receipt: dict[str, Any] = {}
    if matched_script is not None:
        contract = homunculus_paths.load_script_contract(HOMUNCULUS_ROOT, matched_script)
        rc_root = search_root if matched_script.is_relative_to(search_root) else HOMUNCULUS_ROOT
        pf_receipt = homunculus_paths.record_preflight_receipt(rc_root, matched_script, memory_root, project_name=canonical_proj)
    else:
        contract = homunculus_paths.load_script_contract(HOMUNCULUS_ROOT, Path(q_base))

    effective_scope = scope_norm
    if not effective_scope:
        rel_cands: list[str] = []
        if contract.get("script_rel_path"):
            rel_cands.append(str(contract["script_rel_path"]).replace("\\", "/"))
        if matched_script is not None:
            rel_cands.append(matched_script.as_posix())
        for rel_c in rel_cands:
            m_sc = re.search(r"(?:^|/)(skills|addons)/([a-z0-9_.-]+)/", rel_c, re.IGNORECASE)
            if m_sc:
                s_pref = "skill" if m_sc.group(1).lower() == "skills" else "addon"
                effective_scope = f"{s_pref}:{m_sc.group(2).lower()}"
                break

    coupled_1hop = [os.path.basename(p) for p in contract.get("coupled_functional_1hop", [])]
    recall_files = [q_base] + coupled_1hop[:4]
    recall_res = recall_project_memory(
        memory_root,
        canonical_proj,
        query=f"{q_base} {q_base} {q_base} {' '.join(coupled_1hop[:3])}",
        target_files=recall_files,
        top_k=None,
        repo_override=repo_override,
        preflight_primary_script=q_base,
        scope=effective_scope,
    )

    c_lines: list[str] = []
    if contract:
        c_lines.append(f"<SCRIPT_CONTRACT script=\"{q_base}\" module=\"{contract.get('owning_module', 'unknown')}\">")
        for mk in contract.get("must_keep_invariants", []):
            c_lines.append(f"  + [MUST-KEEP] {mk}")
        for rb in contract.get("retired_anti_patterns", []):
            c_lines.append(f"  - [NEVER-ADD] {rb}")
        if contract.get("coupled_functional_1hop"):
            c_lines.append("  * [1-Hop Functional Coupling (Hub-Filtered)]: " + ", ".join(contract["coupled_functional_1hop"]))
        if contract.get("coupled_data_contracts"):
            c_lines.append("  * [Shared Data Contracts]: " + ", ".join(contract["coupled_data_contracts"]))
        if contract.get("required_tests"):
            c_lines.append("  * [Required Tests]: " + ", ".join(contract["required_tests"]))
        c_lines.append("</SCRIPT_CONTRACT>")
    if pf_receipt:
        c_lines.append(
            f"[PREFLIGHT_RECEIPT_RECORDED] {pf_receipt['script_rel_path']} | "
            f"Blob SHA: {pf_receipt['pre_edit_blob_sha256']} | Date: {pf_receipt['session_date']}"
        )

    cold_budget = int(MEMORY_SCORING_CONFIG.get("duty_char_budgets", {}).get("cold_load", 12000))
    c_block = "\n".join(c_lines)
    rec_body = recall_res.get("content", "")
    combined_content = (c_block + "\n\n" if c_block else "") + rec_body
    if len(combined_content) > cold_budget:
        compact_c: list[str] = []
        if contract:
            compact_c.append(f"<SCRIPT_CONTRACT script=\"{q_base}\" module=\"{contract.get('owning_module', 'unknown')}\">")
            for mk in contract.get("must_keep_invariants", [])[:4]:
                compact_c.append(f"  + [MUST-KEEP] {_truncate_markdown_safe(str(mk), 180)}")
            for rb in contract.get("retired_anti_patterns", [])[:3]:
                compact_c.append(f"  - [NEVER-ADD] {_truncate_markdown_safe(str(rb), 160)}")
            if contract.get("coupled_functional_1hop"):
                compact_c.append("  * [1-Hop]: " + ", ".join(contract["coupled_functional_1hop"][:3]))
            compact_c.append("</SCRIPT_CONTRACT>")
        if pf_receipt:
            compact_c.append(
                f"[PREFLIGHT_RECEIPT_RECORDED] {pf_receipt['script_rel_path']} | "
                f"Blob SHA: {pf_receipt['pre_edit_blob_sha256']} | Date: {pf_receipt['session_date']}"
            )
        c_block = "\n".join(compact_c)
        combined_content = (c_block + "\n\n" if c_block else "") + rec_body
    if len(combined_content) > cold_budget:
        prefix_c = c_block + "\n\n" if c_block else ""
        if len(prefix_c) >= cold_budget:
            combined_content = _truncate_markdown_safe(combined_content, cold_budget)
        else:
            avail_rec = cold_budget - len(prefix_c)
            end_tag = "\n</MEMORY_DECISION_PACKET>"
            if avail_rec > len(end_tag) + 40 and "</MEMORY_DECISION_PACKET>" in rec_body:
                rec_trim = _truncate_markdown_safe(rec_body.replace(end_tag, ""), avail_rec - len(end_tag))
                rec_body = rec_trim + end_tag
            else:
                rec_body = _truncate_markdown_safe(rec_body, avail_rec)
            combined_content = prefix_c + rec_body

    return {
        "status": "PASS",
        "project": canonical_proj,
        "script": q_base,
        "effective_scope": effective_scope,
        "contract": contract,
        "preflight_receipt": pf_receipt,
        "recall": recall_res,
        "preflight_char_count": len(combined_content),
        "duty_budget_chars": cold_budget,
        "header": f"=== 🛡️ Pre-Edit Contract & Memory Preflight [{canonical_proj} :: {q_base}] ===",
        "content": combined_content,
    }


def kickstart_project(
    memory_root: Path,
    project_name: str,
    repo_override: Path | None = None,
    read_only: bool = False,
) -> dict[str, Any]:
    """
    Turn-1 Cold-Resume Verification Oracle (`--kickstart`):
    Reads `<Project>.md` and `<Project>_Lessons_Learned.md`, extracts `SESSION-HANDOFF`, all `TIER0`
    Pinned Project Laws, and `SUBSYSTEM-INVARIANTS` (`Must-Keep Invariants` vs. `Retired Bloat`), and
    deterministically compares saved `checkpoint_head_sha` and `checkpoint_tree_hash` against the live
    repository in `<10ms` so sessions never resume on stale assumptions or lose `TIER0` Golden Rules.
    """
    hub_path, mounted_repo, fm, res_stage = resolve_project_repo_state(memory_root, project_name, repo_override)
    text = hub_path.read_text(encoding="utf-8")
    handoff_block = extract_marker_block(text, "SESSION-HANDOFF")

    lessons_path = hub_path.parent / f"{hub_path.stem}_Lessons_Learned.md"
    subsystem_invariants = ""
    lessons_last_synced = "MISSING"
    lessons_count = 0
    t0_ids_list: list[str] = []
    tier0_pinned_laws: list[dict[str, str]] = []
    inv_row_count = 0
    if lessons_path.is_file():
        l_text = lessons_path.read_text(encoding="utf-8", errors="ignore")
        l_fm, _ = parse_stdlib_frontmatter(l_text)
        lessons_last_synced = str(l_fm.get("last_synced", "UNSET"))
        raw_inv = extract_marker_block(l_text, "SUBSYSTEM-INVARIANTS")
        subsystem_invariants = _extract_compact_invariant_table(raw_inv)
        inv_row_count = sum(
            1
            for ln in subsystem_invariants.splitlines()
            if ln.strip().startswith("|")
            and "---" not in ln
            and "Subsystem / Script" not in ln
        )
        arch_p = hub_path.parent / "Archive" / f"{hub_path.stem}_Lessons_Archive.md"
        a_text = arch_p.read_text(encoding="utf-8", errors="ignore") if arch_p.is_file() else ""
        _, m_s_k, _ = _parse_lesson_sections(l_text, default_tier="TIER2")
        _, a_s_k, _ = _parse_lesson_sections(a_text, default_tier="TIER3") if a_text else ("", [], "")
        t0_cap_lim = int(MEMORY_SCORING_CONFIG.get("tier0_pinned_chars", 360))
        t0_parsed = [
            e
            for e in _parse_lessons_with_line_spans(
                lessons_path, memory_root, default_tier="TIER2", location_label="main", include_vectors=False, preloaded_text=l_text
            )
            if e.get("tier") == "TIER0" and e.get("id")
        ]
        for t0_e in t0_parsed:
            t0_ids_list.append(str(t0_e["id"]))
            tier0_pinned_laws.append({
                "id": str(t0_e["id"]),
                "location": f"{t0_e['file']}{t0_e['line_range']}",
                "capsule_1line": _truncate_markdown_safe(str(t0_e["capsule_1line"]), t0_cap_lim),
            })
        active_sec_ids = {s["id"] for s in (m_s_k + a_s_k) if s["tier"] != "TIER5" and s["id"]}
        ll_ids = set(re.findall(r"\bLL-(?:[A-Z0-9]+-)?\d+\b", l_text))
        lessons_count = max(len(active_sec_ids), len(ll_ids))

    saved_head = str(fm.get("checkpoint_head_sha", fm.get("repo_head_sha", "UNTRACKED")))
    saved_tree = str(fm.get("checkpoint_tree_hash", fm.get("tree_hash", "UNTRACKED")))
    saved_worktree = str(fm.get("checkpoint_worktree", "unknown"))

    if mounted_repo is None:
        live_head = saved_head
        live_tree = saved_tree
        live_worktree = "detached_cache"
        dirty_files: list[str] = []
        drift_detected = False
        drift_reasons: list[str] = []
        trees_refresh: dict[str, Any] = {"status": "DETACHED_CACHE"}
        status_str = "DETACHED_CACHE"
        repo_path_str = str(fm.get("local_path", "DETACHED_CACHE"))
        live_repo_files: list[str] = []
    else:
        live_head = get_git_head_sha(mounted_repo)
        _tree_block, live_tree = build_repo_auto_tree(mounted_repo)
        live_repo_files = [
            ln.strip()
            for ln in _tree_block.splitlines()
            if ln.startswith("  ")
            and not ln.strip().endswith("/")
            and not ln.strip().startswith("... (truncated")
        ][:30]
        live_worktree, dirty_files = get_git_worktree_state(mounted_repo)

        head_moved = (saved_head != live_head) and (live_head != "UNTRACKED")
        tree_changed = (saved_tree != live_tree) and (saved_tree not in ("UNTRACKED", "MISSING", ""))
        drift_detected = head_moved or tree_changed

        drift_reasons = []
        if head_moved:
            drift_reasons.append(f"HEAD_MOVED ({saved_head} -> {live_head})")
        if tree_changed:
            drift_reasons.append(f"TREE_HASH_CHANGED ({saved_tree} -> {live_tree})")

        # Auto-heal AUTO-TREE and Directory/*.md on Turn-1 kickstart AFTER recording drift truth
        trees_refresh = {"status": "SKIPPED_READ_ONLY" if read_only else "SKIPPED"}
        if not read_only and hasattr(homunculus_paths, "ensure_directory_fresh"):
            trees_refresh = homunculus_paths.ensure_directory_fresh(memory_root_override=memory_root)
        status_str = "DRIFT_DETECTED" if drift_detected else "VERIFIED_MATCH"
        repo_path_str = str(mounted_repo)

    if not read_only:
        _record_kickstart_marker(memory_root, hub_path.stem, head_sha=live_head)

    vlog_dir = hub_path.parent / "Version_Logs"
    version_log_files = [f"Version_Logs/{p.name}" for p in sorted(vlog_dir.glob("*.md"))[:15]] if vlog_dir.is_dir() else []
    extra_file_chars = (
        (len("  Live Repo Files (AUTO-TREE synced): ") + len(", ".join(live_repo_files)) + 1)
        if live_repo_files
        else 0
    ) + (
        (len("  Version_Logs Notes: ") + len(", ".join(version_log_files)) + 1)
        if version_log_files
        else 0
    )

    t0_str = ", ".join(t0_ids_list) if t0_ids_list else "none"
    ledger_memory_line = (
        f"[LEDGER_MEMORY_LINE] {project_name} (--kickstart) -> "
        f"T0: {t0_str} | T1: {inv_row_count} rows | "
        f"Checkpoint: {status_str} ({live_head})"
    )

    cold_budget = int(MEMORY_SCORING_CONFIG.get("duty_char_budgets", {}).get("cold_load", 12000))
    ho_disp = handoff_block or "(No SESSION-HANDOFF block recorded yet; run --save-handoff)"
    inv_disp = subsystem_invariants or "(No SUBSYSTEM-INVARIANTS block recorded yet)"

    def _kick_chars(ho_txt: str, t0_list: list[dict[str, str]], inv_txt: str) -> int:
        header_est = (
            len(f"[KICKSTART: {status_str}] Project: {project_name} (entity: {fm.get('entity', 'Default_Entity')} | compartment: {fm.get('compartment', 'private')})\n")
            + len(f"  Checkpoint HEAD: {saved_head} (Live: {live_head}) | Checkpoint Tree: {saved_tree} (Live: {live_tree}) | Live Worktree: {live_worktree}\n")
            + extra_file_chars
            + len("--- SESSION-HANDOFF ---\n\n-----------------------\n")
            + len(ledger_memory_line) + 160
        )
        t0_chars = sum(len(f"  • [{t['id']}] ({t['location']}): {t['capsule_1line']}\n") for t in t0_list)
        return header_est + len(ho_txt) + t0_chars + len(inv_txt)

    kc_chars = _kick_chars(ho_disp, tier0_pinned_laws, inv_disp)
    if kc_chars > cold_budget and "\n\nDetailed Rebuild Blueprints Available" in inv_disp:
        inv_disp = inv_disp.split("\n\nDetailed Rebuild Blueprints Available", 1)[0].rstrip()
        kc_chars = _kick_chars(ho_disp, tier0_pinned_laws, inv_disp)
    if kc_chars > cold_budget and "|" in inv_disp:
        inv_trimmed_lines: list[str] = []
        for rln in inv_disp.splitlines():
            rs = rln.strip()
            if rs.startswith("|") and not re.match(r"^\|\s*[-:]+\s*\|", rs) and "Subsystem" not in rs:
                cells_k = [c.strip() for c in re.split(r"(?<!\\)\|", rs.strip("|"))]
                cells_k = [_truncate_markdown_safe(c, 160) for c in cells_k]
                inv_trimmed_lines.append("| " + " | ".join(cells_k) + " |")
            else:
                inv_trimmed_lines.append(rln)
        inv_disp = "\n".join(inv_trimmed_lines)
        kc_chars = _kick_chars(ho_disp, tier0_pinned_laws, inv_disp)
    if kc_chars > cold_budget:
        excess = kc_chars - cold_budget
        new_ho_lim = max(400, len(ho_disp) - excess)
        ho_disp = _truncate_markdown_safe(ho_disp, new_ho_lim)
        kc_chars = _kick_chars(ho_disp, tier0_pinned_laws, inv_disp)
    if kc_chars > cold_budget:
        excess = kc_chars - cold_budget
        inv_disp = _truncate_markdown_safe(inv_disp, max(200, len(inv_disp) - excess))
        kc_chars = _kick_chars(ho_disp, tier0_pinned_laws, inv_disp)

    return {
        "status": status_str,
        "resolution_stage": res_stage,
        "project": project_name,
        "entity": str(fm.get("entity", "Default_Entity")),
        "compartment": str(fm.get("compartment", "private")),
        "project_type": str(fm.get("project_type", "software")),
        "hub_path": str(hub_path),
        "lessons_path": str(lessons_path),
        "lessons_last_synced": lessons_last_synced,
        "lessons_count": lessons_count,
        "tier0_pinned_laws": tier0_pinned_laws,
        "repo_path": repo_path_str,
        "checkpoint_head_sha": saved_head,
        "live_head_sha": live_head,
        "checkpoint_tree_hash": saved_tree,
        "live_tree_hash": live_tree,
        "checkpoint_worktree": saved_worktree,
        "live_worktree": live_worktree,
        "dirty_files": dirty_files[:20],
        "drift_detected": drift_detected,
        "drift_reasons": drift_reasons,
        "live_repo_files": live_repo_files,
        "version_log_files": version_log_files,
        "trees_auto_refreshed": trees_refresh.get("status", "SKIPPED"),
        "session_handoff": ho_disp,
        "subsystem_invariants": inv_disp,
        "kickstart_char_count": kc_chars,
        "duty_budget_chars": cold_budget,
        "ledger_memory_line": ledger_memory_line,
    }


def create_project_template(memory_root: Path, project_name: str, template_name: str) -> dict[str, Any]:
    """Create a custom deliverable template inside `Projects/<Project>/Templates/<TemplateName>.md`."""
    proj_dir = memory_root / "Projects" / project_name
    hub_path = proj_dir / f"{project_name}.md"
    if not hub_path.is_file():
        raise FileNotFoundError(f"Project hub dossier not found: {hub_path}")
    fm, _ = parse_stdlib_frontmatter(hub_path.read_text(encoding="utf-8"))
    entity = str(fm.get("entity", "Default_Entity"))
    compartment = str(fm.get("compartment", "private"))

    safe_name = template_name if template_name.endswith(".md") else f"{template_name}.md"
    tmpl_dir = proj_dir / "Templates"
    tmpl_dir.mkdir(parents=True, exist_ok=True)
    tmpl_path = tmpl_dir / safe_name

    content = (
        "---\n"
        f'template_name: "{safe_name}"\n'
        f'project: "{project_name}"\n'
        f'entity: "{entity}"\n'
        f'compartment: "{compartment}"\n'
        f'created: "{today_iso()}"\n'
        "---\n\n"
        f"# {project_name} Deliverable Template — `{safe_name}` (`entity: {entity}`)\n\n"
        "> **Reusable Project Template**: Maintained inside `Projects/"
        f"{project_name}/Templates/{safe_name}`. Replace `[TBD: ...]` placeholders with verified primary source values.\n\n"
        "## 1. Deliverable Summary\n"
        "- **Target Deliverable**: `[TBD: deliverable_title]`\n"
        "- **Primary Source Anchor**: `[TBD: source_file#Lstart-Lend]`\n\n"
        "## 2. Verification Table\n\n"
        "| Item / Parameter | Verified Value | Unit | Source Anchor |\n"
        "| :--- | :--- | :--- | :--- |\n"
        "| `[TBD: parameter_name]` | `[TBD: value]` | `[TBD: unit]` | `[TBD: path#L1-L1]` |\n"
    )
    tmpl_path.write_text(content, encoding="utf-8")
    return {
        "status": "PASS",
        "project": project_name,
        "entity": entity,
        "template_path": str(tmpl_path),
    }


_INERT_BACKTICK_TBD_RE = re.compile(
    r"`\[(?:TBD|CONFLICT|TODO|UNVERIFIED|CATALOG ADDITION REQUIRED)"
    r"(?::\s*(?:CONFLICT(?:\s*[—-]\s*(?:\.\.\.|…|<[^>]+>(?:\s+vs\s+<[^>]+>)?|(?:\b(?:source_A|source_B|val|variable|var)\b|<[^>]+>)(?:\s+vs\s+(?:\b(?:source_A|source_B|val|variable|var)\b|<[^>]+>))?))?"
    r"|(?:\.\.\.|…|<[^>]+>|\bvar\b)))?\]`",
    re.IGNORECASE,
)


def _strip_inert_backtick_tbd(line: str) -> str:
    """Strip backticked inert `[TBD]` / `[CONFLICT]` meta-placeholders matching `verify_claims.INERT_META_TBD_RE`."""
    return _INERT_BACKTICK_TBD_RE.sub("", line)


def _count_hub_open_tbd_items(hub_text: str) -> int:
    """Count open `[TBD]` / `[CONFLICT]` items in a single project hub dossier using `query_tbd_ledger` rules."""
    sections = _extract_markdown_sections(hub_text)
    seen_lines: set[str] = set()

    def _scan_block(raw_block: str) -> None:
        in_fence = False
        for ln in raw_block.splitlines():
            s = ln.strip()
            if not s:
                continue
            if s.startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence or s.startswith(("#", "<!--", ">")):
                continue
            s_no_code = _strip_inert_backtick_tbd(s)
            if s.lower() in ("none", "- none", "- none.", "*(none)*"):
                continue
            if "placeholder" in s.lower() and "replace `[tbd:" in s.lower():
                continue
            if TBD_TOKEN_RE.search(s_no_code):
                seen_lines.add(s)

    for lvl, raw_h, body in sections:
        if lvl == 2:
            h_low = raw_h.lower()
            if any(k in h_low for k in ("provenance", "open [tbd]", "[conflict] ledger", "quarantine zone")):
                _scan_block(body)
            elif "session handoff" not in h_low and "companion notes" not in h_low:
                _scan_block(body)
    quar_block = extract_marker_block(hub_text, "QUARANTINE-ZONE")
    if quar_block:
        _scan_block(quar_block)
    return len(seen_lines)


def _extract_compact_handoff_pulse(hub_text: str) -> str:
    """Extract a link-stripped, checkbox-free, single-line handoff/kickstart pulse (`<= 140` chars) for same-entity task rollups."""
    ho_block = extract_marker_block(hub_text, "SESSION-HANDOFF")
    if not ho_block:
        return "*(No session handoff recorded yet)*"

    def _clean_cell(raw_s: str) -> str:
        no_links = re.sub(r"!?\[([^\]]*)\]\([^)]+\)", r"\1", raw_s)
        no_wl = no_links.replace("[[", "").replace("]]", "")
        no_cb = _sanitize_handoff_checkboxes(no_wl)
        no_cb = re.sub(r"^\s*-\s*\[[ xX]\]\s*", "", no_cb)
        flat = " ".join(no_cb.replace("|", "·").split()).strip()
        return flat

    blocker_val = ""
    next_items: list[str] = []
    stopped_lines: list[str] = []
    mode = ""
    for raw_ln in ho_block.splitlines():
        s = raw_ln.strip()
        if not s:
            continue
        if s.startswith("- **Where We Stopped"):
            mode = "stopped"
            after = s.split(":**", 1)[-1].split("**:", 1)[-1].strip() if ":" in s else ""
            if after and not after.startswith("- **Where"):
                stopped_lines.append(after)
            continue
        if s.startswith("- **Active Project State Ledger & Blockers**:"):
            mode = "blockers"
            blocker_val = s.split(":", 1)[1].strip()
            continue
        if s.startswith("- **Next Session Kickstart"):
            mode = "next"
            continue
        if s.startswith("- **Open Discussion"):
            mode = "discussion"
            continue
        if s.startswith("- **"):
            mode = ""
            continue
        if mode == "next":
            next_items.append(re.sub(r"^\d+\.\s*", "", s))
        elif mode == "stopped":
            stopped_lines.append(s)

    parts: list[str] = []
    b_clean = _clean_cell(blocker_val)
    if b_clean and b_clean.lower() not in ("none", "none.", "`none`", "*(none)*"):
        parts.append(f"Blocker: {b_clean}")
    valid_next = [
        _clean_cell(x)
        for x in next_items
        if x
        and "[tbd:" not in x.lower()
        and not ("--kickstart" in x and "verify repository provenance" in x.lower())
    ]
    if valid_next:
        parts.append("Next: " + " · ".join(valid_next[:2]))
    elif stopped_lines:
        s_clean = _clean_cell(stopped_lines[0])
        if s_clean and "[tbd:" not in s_clean.lower():
            parts.append(s_clean)

    pulse = " | ".join(parts).replace("|", "·").strip() if parts else "Ready (`0` blockers)"
    if len(pulse) > 140:
        clipped = pulse[:137].rsplit(" ", 1)[0].rstrip("·,;:")
        pulse = clipped + "..."
    return pulse


def sync_task_rollups(memory_root: Path, entity_filter: str | None = None) -> dict[str, Any]:
    """
    Recalculate checkbox completion rollups AND entity-isolated per-project checkpoint/handoff
    status tables inside `Tasks/*_Tasks.md` (`<!-- AUTO-ROLLUP:START/END -->`) at write-time.
    """
    tasks_dir = memory_root / "Tasks"
    projects_dir = memory_root / "Projects"
    updated: list[str] = []
    if not tasks_dir.is_dir():
        return {"status": "PASS", "updated_task_files": []}

    ef_safe = sanitize_entity_filename(entity_filter.strip()).lower() if entity_filter and entity_filter.strip() else ""

    # Pre-collect project hub metadata grouped strictly by sanitized entity key (0% cross-entity bleed)
    entity_hubs: dict[str, list[dict[str, Any]]] = {}
    if projects_dir.is_dir():
        for hub in sorted(projects_dir.glob("*/*.md")):
            if hub.stem != hub.parent.name:
                continue
            hub_txt = hub.read_text(encoding="utf-8", errors="ignore")
            h_fm, _ = parse_stdlib_frontmatter(hub_txt)
            h_ent = str(h_fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
            h_key = sanitize_entity_filename(h_ent).lower()
            if ef_safe and h_key != ef_safe:
                continue
            raw_sha = str(h_fm.get("checkpoint_head_sha") or h_fm.get("repo_head_sha") or "UNTRACKED").strip()
            short_sha = raw_sha[:7] if len(raw_sha) >= 7 and raw_sha != "UNTRACKED" else raw_sha
            wt_raw = str(h_fm.get("checkpoint_worktree") or h_fm.get("status") or "clean").strip()
            wt_short = "clean" if _norm_worktree_cat(wt_raw) == "clean" else wt_raw
            synced_dt = str(h_fm.get("last_synced") or "").strip()
            entity_hubs.setdefault(h_key, []).append({
                "project": hub.stem,
                "short_sha": short_sha,
                "worktree": wt_short,
                "last_synced": synced_dt,
                "open_tbd": _count_hub_open_tbd_items(hub_txt),
                "pulse": _extract_compact_handoff_pulse(hub_txt),
            })

    for tfile in sorted(tasks_dir.glob("*.md")):
        if tfile.name.startswith("."):
            continue
        text = tfile.read_text(encoding="utf-8")
        t_fm, _ = parse_stdlib_frontmatter(text)
        t_ent = str(t_fm.get("entity", "")).strip()
        t_key = sanitize_entity_filename(t_ent).lower() if t_ent else tfile.stem.replace("_Tasks", "").lower()
        if ef_safe and t_key != ef_safe:
            continue

        # Strip existing AUTO-ROLLUP contents before counting active task checkboxes
        text_without_rollup = replace_marker_block(text, "AUTO-ROLLUP", "")
        total = 0
        done = 0
        proj_open_counts: dict[str, int] = {}
        active_proj_heading: str | None = None
        known_projs = {p["project"]: p["project"] for p in entity_hubs.get(t_key, [])}
        known_projs_low = {k.lower(): v for k, v in known_projs.items()}

        in_fence = False
        for line in text_without_rollup.splitlines():
            s = line.strip()
            if s.startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            if s.startswith("## ") or s.startswith("### "):
                h_clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s.lstrip("#").strip()).strip("` ")
                if h_clean.lower() in known_projs_low:
                    active_proj_heading = known_projs_low[h_clean.lower()]
            m = CHECKBOX_LINE_RE.match(line)
            if m:
                total += 1
                if m.group(1).lower() == "x":
                    done += 1
                elif active_proj_heading:
                    proj_open_counts[active_proj_heading] = proj_open_counts.get(active_proj_heading, 0) + 1

        pct = (done / total * 100.0) if total > 0 else 0.0
        open_cnt = total - done
        hubs_for_entity = entity_hubs.get(t_key, [])

        def _render_rollup(heading_lines_map: dict[str, int]) -> str:
            if not hubs_for_entity:
                return f"**Progress Summary**: `{done} / {total}` Tasks Complete (`{pct:.1f}%`) | Open: `{open_cnt}`"
            ent_tbd_total = sum(p["open_tbd"] for p in hubs_for_entity)
            out_lines = [
                f"**Progress Summary**: `{done} / {total}` Tasks Complete (`{pct:.1f}%`) | Open Tasks: `{open_cnt}` | Open `[TBD]`s: `{ent_tbd_total}`",
                "",
                "| Project | Checkpoint (`HEAD` · `Worktree`) | Open Tasks | Open `[TBD]`s | Latest Handoff / Next Kickstart |",
                "| :--- | :--- | :---: | :---: | :--- |",
            ]
            for p in hubs_for_entity:
                pname = p["project"]
                p_open = proj_open_counts.get(pname, 0)
                h_ln = heading_lines_map.get(pname)
                ln_badge = f" (`#L{h_ln}`)" if h_ln else ""
                dt_part = f", `{p['last_synced']}`" if p["last_synced"] else ""
                chk_cell = f"`{p['short_sha']}` (`{p['worktree']}`{dt_part})"
                out_lines.append(
                    f"| [`{pname}`](../Projects/{pname}/{pname}.md){ln_badge} | {chk_cell} | `{p_open}` | `{p['open_tbd']}` | {p['pulse']} |"
                )
            return "\n".join(out_lines)

        # Pass 1 -> Pass 2 fixed-point heading line computation so `(#L<n>)` matches exact written line numbers
        pass1_text = replace_marker_block(text, "AUTO-ROLLUP", _render_rollup({}))
        heading_line_map: dict[str, int] = {}
        in_fence_p2 = False
        for lineno, ln in enumerate(pass1_text.splitlines(), start=1):
            s = ln.strip()
            if s.startswith("```"):
                in_fence_p2 = not in_fence_p2
                continue
            if in_fence_p2:
                continue
            if s.startswith("## ") or s.startswith("### "):
                h_clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s.lstrip("#").strip()).strip("` ")
                if h_clean.lower() in known_projs_low and known_projs_low[h_clean.lower()] not in heading_line_map:
                    heading_line_map[known_projs_low[h_clean.lower()]] = lineno

        final_summary = _render_rollup(heading_line_map)
        new_text = replace_marker_block(text, "AUTO-ROLLUP", final_summary)
        new_text = update_frontmatter_fields(new_text, {"last_synced": today_iso()})
        if _strip_last_synced_line(text) != _strip_last_synced_line(new_text):
            atomic_write_text(tfile, new_text)
            updated.append(str(tfile))

    return {"status": "PASS", "updated_task_files": updated}


def query_open_tasks(memory_root: Path, umbrella: str = "all") -> dict[str, Any]:
    """
    Open Task & Domain Umbrella Reader (`--tasks` / `--recommend` + `--umbrella <Filter>`):
    Scans `Tasks/*.md` dynamically (zero hardcoded project/umbrella lists), skips fenced code blocks,
    and lists all open `- [ ]` tasks grouped by domain umbrella and section heading.
    """
    memory_root = memory_root.resolve()
    tasks_dir = memory_root / "Tasks"
    u_filter = (umbrella or "all").strip()
    u_low = u_filter.lower()
    if not tasks_dir.is_dir():
        return {
            "status": "FAIL",
            "umbrella_filter": u_filter,
            "total_open": 0,
            "umbrellas": [],
            "header": f"=== 🎯 Canonical Umbrella Open Task Queue (scope={u_filter}) ===",
            "warning": "No Tasks/*.md umbrella directory found yet.",
        }

    all_tfiles = sorted(p for p in tasks_dir.glob("*.md") if not p.name.startswith("."))
    if not all_tfiles:
        return {
            "status": "FAIL",
            "umbrella_filter": u_filter,
            "total_open": 0,
            "umbrellas": [],
            "header": f"=== 🎯 Canonical Umbrella Open Task Queue (scope={u_filter}) ===",
            "warning": "No Tasks/*.md umbrella files found yet.",
        }

    selected: list[tuple[Path, dict[str, Any], str]] = []
    for tfile in all_tfiles:
        text = tfile.read_text(encoding="utf-8", errors="ignore")
        fm, _ = parse_stdlib_frontmatter(text)
        entity_val = str(fm.get("entity", "")).strip()
        if u_low == "all":
            selected.append((tfile, fm, text))
        else:
            stem_low = tfile.stem.lower()
            ent_low = entity_val.lower()
            ent_safe_low = sanitize_entity_filename(entity_val).lower() if entity_val else ""
            if u_low in stem_low or (ent_low and u_low in ent_low) or (ent_safe_low and u_low in ent_safe_low):
                selected.append((tfile, fm, text))

    if not selected:
        return {
            "status": "FAIL",
            "umbrella_filter": u_filter,
            "total_open": 0,
            "umbrellas": [],
            "header": f"=== 🎯 Canonical Umbrella Open Task Queue (scope={u_filter}) ===",
            "warning": f"No Tasks/*.md umbrella matched filter '{u_filter}'.",
        }

    umbrellas_out: list[dict[str, Any]] = []
    total_open = 0
    for tfile, fm, text in selected:
        rel_path = tfile.relative_to(memory_root).as_posix()
        entity = str(fm.get("entity", "Default_Entity"))
        compartment = str(fm.get("compartment", "private"))
        cur_h = rel_path
        heading_lineno: dict[str, int] = {rel_path: 1}
        open_under_h: dict[str, list[str]] = {}
        entries_under_h: dict[str, list[dict[str, Any]]] = {}
        order_h: list[str] = []
        in_fm = False
        in_fence = False
        in_rollup = False

        for idx, line in enumerate(text.replace("\r\n", "\n").splitlines()):
            lineno = idx + 1
            s = line.strip()
            if idx == 0 and s == "---":
                in_fm = True
                continue
            if in_fm:
                if s == "---":
                    in_fm = False
                continue
            if "<!-- AUTO-ROLLUP:START -->" in s:
                in_rollup = True
                continue
            if "<!-- AUTO-ROLLUP:END -->" in s:
                in_rollup = False
                continue
            if in_rollup:
                continue
            if s.startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            if s.startswith("## ") or s.startswith("### "):
                raw_h = s.lstrip("#").strip()
                clean_h = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", raw_h)
                cur_h = f"{rel_path} :: {clean_h}"
                if cur_h not in open_under_h:
                    open_under_h[cur_h] = []
                    entries_under_h[cur_h] = []
                    heading_lineno[cur_h] = lineno
                    order_h.append(cur_h)
            else:
                m = CHECKBOX_LINE_RE.match(line)
                if m and m.group(1) == " ":
                    if cur_h not in open_under_h:
                        open_under_h[cur_h] = []
                        entries_under_h[cur_h] = []
                        heading_lineno.setdefault(cur_h, lineno)
                        order_h.append(cur_h)
                    task_body = re.sub(r"^\s*-\s*\[\s\]\s+", "", line).strip()
                    open_under_h[cur_h].append(task_body)
                    entries_under_h[cur_h].append({"line": lineno, "text": task_body})
                    total_open += 1

        sections_list = [
            {
                "heading": h,
                "heading_line": heading_lineno.get(h, 1),
                "open_tasks": open_under_h[h],
                "open_task_entries": entries_under_h[h],
            }
            for h in order_h
            if open_under_h[h]
        ]
        umbrellas_out.append({
            "file": rel_path,
            "entity": entity,
            "compartment": compartment,
            "open_count": sum(len(sec["open_tasks"]) for sec in sections_list),
            "sections": sections_list,
        })

    return {
        "status": "PASS",
        "umbrella_filter": u_filter,
        "total_open": total_open,
        "umbrellas": umbrellas_out,
        "header": f"=== 🎯 Canonical Umbrella Open Task Queue (scope={u_filter} | open={total_open}) ===",
    }


TBD_TOKEN_RE = re.compile(r"\[(?:TBD(?:\s*:\s*[^\]]+)?|CONFLICT[^\]]*)\]", re.IGNORECASE)


def query_tbd_ledger(
    memory_root: Path,
    umbrella_filter: str = "all",
    project_filter: str | None = None,
) -> dict[str, Any]:
    """
    Workspace-Wide Open `[TBD]` / `[CONFLICT]` Ledger (`--tbd-ledger`):
    Scans all indexed `Projects/<P>/<P>.md` dossiers, extracts live `[TBD: ...]` and `[CONFLICT]`
    items from both `## ... Open [TBD] / [CONFLICT] Ledger` sections, `<!-- QUARANTINE-ZONE -->`
    blocks, and inline specification bullets (skipping fenced code blocks and boilerplate callouts),
    and computes exact live open `[TBD]` counts without relying on stale frontmatter integers.
    """
    memory_root = memory_root.resolve()
    projects_dir = memory_root / "Projects"
    u_filter = (umbrella_filter or "all").strip()
    u_low = u_filter.lower()
    p_low = project_filter.strip().lower() if project_filter else ""

    if not projects_dir.is_dir():
        return {
            "status": "FAIL",
            "umbrella_filter": u_filter,
            "projects_scanned": 0,
            "total_open_tbd": 0,
            "projects": [],
            "header": "=== 🔍 Ecosystem Provenance & Open [TBD] / [CONFLICT] Ledger ===",
            "warning": "No Projects/ directory found in memory_root.",
        }

    hub_files = sorted(
        hub for hub in projects_dir.glob("*/*.md") if hub.stem == hub.parent.name
    )
    if not hub_files:
        return {
            "status": "FAIL",
            "umbrella_filter": u_filter,
            "projects_scanned": 0,
            "total_open_tbd": 0,
            "projects": [],
            "header": "=== 🔍 Ecosystem Provenance & Open [TBD] / [CONFLICT] Ledger ===",
            "warning": "No indexed project hub dossiers found in Projects/<P>/<P>.md.",
        }

    projects_out: list[dict[str, Any]] = []
    total_open_tbd = 0

    for hub in hub_files:
        text = hub.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n")
        fm, _ = parse_stdlib_frontmatter(text)
        proj_name = hub.stem
        entity = str(fm.get("entity", "Default_Entity")).strip()
        compartment = str(fm.get("compartment", "private")).strip()
        worktree = str(fm.get("checkpoint_worktree", fm.get("status", "unknown"))).strip()
        head_sha = str(fm.get("repo_head_sha", "UNTRACKED")).strip()

        if p_low and p_low not in proj_name.lower():
            continue
        if u_low != "all":
            ent_low = entity.lower()
            ent_safe_low = sanitize_entity_filename(entity).lower()
            if u_low not in ent_low and u_low not in ent_safe_low and u_low not in proj_name.lower():
                continue

        rel_hub = hub.relative_to(memory_root).as_posix()
        sections = _extract_markdown_sections(text)

        # Collect lines from dedicated Provenance / Open [TBD] / Quarantine sections + inline [TBD] bullets elsewhere
        ledger_lines: list[str] = []
        seen_lines: set[str] = set()

        def _collect_block_lines(raw_block: str, require_tbd_token: bool) -> None:
            in_fence = False
            for ln in raw_block.splitlines():
                s = ln.strip()
                if not s:
                    continue
                if s.startswith("```"):
                    in_fence = not in_fence
                    continue
                if in_fence:
                    continue
                if s.startswith("#") or s.startswith("<!--"):
                    continue
                # Skip admonition callouts / instructional blockquotes
                if s.startswith(">"):
                    continue
                s_no_inline_code_tbd = _strip_inert_backtick_tbd(s)
                if s.lower() in ("none", "- none", "- none.", "*(none)*"):
                    continue
                if "placeholder" in s.lower() and "replace `[tbd:" in s.lower():
                    continue
                if not TBD_TOKEN_RE.search(s_no_inline_code_tbd):
                    continue
                if s not in seen_lines:
                    seen_lines.add(s)
                    ledger_lines.append(s)

        for lvl, raw_h, body in sections:
            if lvl == 2:
                h_low = raw_h.lower()
                if any(k in h_low for k in ("provenance", "open [tbd]", "[conflict] ledger", "quarantine zone")):
                    _collect_block_lines(body, require_tbd_token=False)
                elif "session handoff" not in h_low and "companion notes" not in h_low:
                    _collect_block_lines(body, require_tbd_token=True)

        quar_block = extract_marker_block(text, "QUARANTINE-ZONE")
        if quar_block:
            _collect_block_lines(quar_block, require_tbd_token=False)

        # Count explicit [TBD...] / [CONFLICT...] lines
        tbd_item_count = sum(1 for item in ledger_lines if TBD_TOKEN_RE.search(_strip_inert_backtick_tbd(item)))
        total_open_tbd += tbd_item_count

        projects_out.append({
            "project": proj_name,
            "entity": entity,
            "compartment": compartment,
            "hub_file": rel_hub,
            "repo_head_sha": head_sha,
            "worktree": worktree,
            "open_tbd_count": tbd_item_count,
            "items": ledger_lines,
        })

    if not projects_out:
        return {
            "status": "FAIL",
            "umbrella_filter": u_filter,
            "projects_scanned": 0,
            "total_open_tbd": 0,
            "projects": [],
            "header": "=== 🔍 Ecosystem Provenance & Open [TBD] / [CONFLICT] Ledger ===",
            "warning": f"No projects matched filter (umbrella={u_filter}, project={project_filter}).",
        }

    return {
        "status": "PASS",
        "umbrella_filter": u_filter,
        "projects_scanned": len(projects_out),
        "total_open_tbd": total_open_tbd,
        "projects": projects_out,
        "header": (
            f"=== 🔍 Ecosystem Provenance & Open [TBD] / [CONFLICT] Ledger "
            f"(projects={len(projects_out)} | open_tbd={total_open_tbd}) ==="
        ),
    }


def sync_root_project_index(memory_root: Path) -> None:
    """Refresh the `AUTO-PROJECT-INDEX` table inside `<memory_root>/README.md` (metadata/counts only; zero cross-entity prose)."""
    readme_path = memory_root / "README.md"
    projects_dir = memory_root / "Projects"
    if not readme_path.is_file() or not projects_dir.is_dir():
        return

    rows = [
        "| Project | Entity | Compartment | Archetype | Checkpoint | Hub Dossier | Domain Telemetry | Task Umbrella |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for hub in sorted(projects_dir.glob("*/*.md")):
        if hub.stem != hub.parent.name:
            continue
        proj = hub.stem
        fm, _ = parse_stdlib_frontmatter(hub.read_text(encoding="utf-8"))
        ent = str(fm.get("entity", "Default_Entity"))
        comp = str(fm.get("compartment", "private"))
        ptype = str(fm.get("project_type", "software"))
        raw_sha = str(fm.get("checkpoint_head_sha") or fm.get("repo_head_sha") or "UNTRACKED").strip()
        short_sha = raw_sha[:7] if len(raw_sha) >= 7 and raw_sha != "UNTRACKED" else raw_sha
        wt_cat = _norm_worktree_cat(str(fm.get("checkpoint_worktree") or fm.get("status") or "clean"))
        chk_str = f"`{short_sha}` (`{wt_cat}`)"
        ent_safe = sanitize_entity_filename(ent)

        telem_links: list[str] = []
        if (hub.parent / f"{proj}_Hardware.md").is_file():
            telem_links.append(f"[`_Hardware.md`](Projects/{proj}/{proj}_Hardware.md)")
        if (hub.parent / f"{proj}_Software.md").is_file():
            telem_links.append(f"[`_Software.md`](Projects/{proj}/{proj}_Software.md)")
        telem_str = ", ".join(telem_links) if telem_links else "—"

        rows.append(
            f"| **{proj}** | `{ent}` | `{comp}` | `{ptype}` | {chk_str} | "
            f"[`{proj}.md`](Projects/{proj}/{proj}.md) | {telem_str} | "
            f"[`{ent_safe}_Tasks.md`](Tasks/{ent_safe}_Tasks.md) |"
        )

    old_text = readme_path.read_text(encoding="utf-8")
    new_text = replace_marker_block(old_text, "AUTO-PROJECT-INDEX", "\n".join(rows))
    new_text = update_frontmatter_fields(new_text, {"last_synced": today_iso()})
    if _strip_last_synced_line(old_text) != _strip_last_synced_line(new_text):
        atomic_write_text(readme_path, new_text)


def _strip_last_synced_line(text: str) -> str:
    """Mask `last_synced:` frontmatter lines so write-if-changed skips pure date-only churn."""
    return re.sub(r'^last_synced:\s*"[^"]*"\s*$', 'last_synced: "__KEEP__"', text, flags=re.MULTILINE)


def sync_directory_trees(memory_root: Path, entity_filter: str | None = None) -> dict[str, Any]:
    """
    Maintain `<memory_root>/Directory/` Turn-1 location lookup maps (`Directory_Index.md` +
    entity-isolated `<Entity_Safe>_Directory.md` box trees) using write-if-changed semantics so
    unchanged runs touch 0 disk bytes while resolving exact paths without `ls`/`find`/`os.listdir`.
    When `entity_filter` is set (single-project syncs) and `Directory_Index.md` already indexes that
    entity, scopes repository/index refreshes strictly to `entity_filter` instead of walking all entities.
    """
    memory_root = memory_root.resolve()
    dir_root = memory_root / "Directory"
    dir_root.mkdir(parents=True, exist_ok=True)
    projects_dir = memory_root / "Projects"
    today_str = today_iso()
    index_path = dir_root / "Directory_Index.md"

    scoped_entity: str | None = None
    if entity_filter and index_path.is_file():
        ef_clean = entity_filter.strip()
        existing_idx_txt = index_path.read_text(encoding="utf-8", errors="ignore")
        if f"| `{ef_clean}` |" in existing_idx_txt:
            scoped_entity = ef_clean

    # Group indexed projects by owning entity
    entities_projects: dict[str, list[dict[str, Any]]] = {}
    if projects_dir.is_dir():
        for hub in sorted(projects_dir.glob("*/*.md")):
            if hub.stem != hub.parent.name:
                continue
            proj = hub.stem
            fm, _ = parse_stdlib_frontmatter(hub.read_text(encoding="utf-8", errors="ignore"))
            ent = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
            if scoped_entity is not None and ent.lower() != scoped_entity.lower():
                continue
            comp = str(fm.get("compartment", "private")).strip() or "private"
            ptype = str(fm.get("project_type", "software")).strip() or "software"
            local_p = str(fm.get("local_path", "")).strip().replace("\\", "/")
            head_sha = str(fm.get("repo_head_sha", "UNTRACKED")).strip() or "UNTRACKED"
            repo_dir: Path | None = None
            if local_p:
                cand = Path(local_p)
                if not cand.is_absolute():
                    cand = (memory_root / cand).resolve()
                if cand.is_dir():
                    repo_dir = cand
                    live_sha = get_git_head_sha(cand)
                    if live_sha != "UNTRACKED":
                        head_sha = live_sha
            entities_projects.setdefault(ent, []).append({
                "project": proj,
                "entity": ent,
                "compartment": comp,
                "project_type": ptype,
                "local_path": local_p or f"../Projects/{proj}",
                "repo_dir": repo_dir,
                "head_sha": head_sha,
            })

    written_files: list[str] = []
    if not index_path.exists():
        index_path.write_text("# Memory & Workspace Directory Index\n", encoding="utf-8")

    expected_entity_files: set[str] = {"Directory_Index.md"}
    entity_rows: list[str] = [
        "| Entity Scope | Compartment | Projects Indexed | Entity Directory Map | Task Umbrella |",
        "| :--- | :--- | :---: | :--- | :--- |",
    ]
    comp_rank = {"cleanroom": 3, "public": 2, "private": 1}
    diagrams_dir = memory_root / "Diagrams"
    diagram_entities_by_stem: dict[str, str] = {}
    if diagrams_dir.is_dir():
        for diag_md in diagrams_dir.glob("*.md"):
            try:
                fm, _ = parse_stdlib_frontmatter(diag_md.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                continue
            diag_ent = str(fm.get("entity", "") or "").strip()
            if diag_ent:
                diagram_entities_by_stem[diag_md.stem] = diag_ent

    for ent in sorted(entities_projects.keys()):
        plist = entities_projects[ent]
        ent_safe = sanitize_entity_filename(ent)
        ent_fname = f"{ent_safe}_Directory.md"
        expected_entity_files.add(ent_fname)
        ent_path = dir_root / ent_fname
        if not ent_path.exists():
            ent_path.write_text(f"# {ent}\n", encoding="utf-8")
        strictest_comp = max((p["compartment"] for p in plist), key=lambda c: comp_rank.get(c, 1))
        proj_names = {p["project"] for p in plist}
        task_fname = f"{ent_safe}_Tasks.md"
        task_link = f"[`{task_fname}`](../Tasks/{task_fname})" if (memory_root / "Tasks" / task_fname).is_file() else "—"

        allowed_diagrams: set[str] | None = None
        if diagrams_dir.is_dir():
            allowed_diagrams = set()
            for diag_item in diagrams_dir.iterdir():
                if not diag_item.is_file():
                    continue
                owner_ent = diagram_entities_by_stem.get(diag_item.stem, "")
                if (
                    not owner_ent
                    or owner_ent.lower() == "shared"
                    or owner_ent == ent
                    or sanitize_entity_filename(owner_ent) == ent_safe
                ):
                    allowed_diagrams.add(diag_item.name)

        mem_tree, mem_hash = build_ascii_directory_tree(
            memory_root,
            max_depth=3,
            max_entries=180,
            allowed_projects=proj_names,
            allowed_task_files={task_fname},
            allowed_directory_files={
                "Directory_Index.md",
                ent_fname,
                f"{ent_safe}_Decision_Router.md",
                f"{ent_safe}_memory_index.json",
            },
            allowed_diagram_files=allowed_diagrams,
        )

        sec_lines = [
            "---",
            f'title: "{ent} — Memory & Repository Directory Tree"',
            f'entity: "{ent}"',
            f'compartment: "{strictest_comp}"',
            'type: "entity-directory"',
            f'tree_hash: "{mem_hash}"',
            f'last_synced: "{today_str}"',
            "---",
            "",
            f"# 🗂️ `{ent}` — Directory Lookup Map (`entity: {ent}`)",
            "",
            "> **Turn-1 Cold-Start Location Map (`pre-commit-gate` Stage X)**: Read this note on Turn 1 to resolve exact file paths across `<memory_root>/` and `"
            + ent
            + "` repositories without running `ls`, `find`, or `os.listdir` probes. Cross-entity repositories outside `"
            + ent
            + "` are strictly excluded (`CROSS_ENTITY_CONTAMINATION` firewall).",
            "",
            f"- **Directory Index**: [`Directory_Index.md`](Directory_Index.md) | **Task Umbrella**: {task_link}",
            "",
            "---",
            "",
            f"## 1. `{ent}` Memory Dossiers, Standards & Templates (`<memory_root>/`)",
            "",
            mem_tree,
            "",
            "---",
            "",
            f"## 2. `{ent}` Repository Directory Trees (`{len(plist)}` Indexed)",
            "",
        ]
        for p in plist:
            pname = p["project"]
            rdir = p["repo_dir"]
            if rdir is not None and rdir.is_dir():
                rtree, rhash = build_ascii_directory_tree(rdir, max_depth=3, max_entries=160)
            else:
                rtree = (
                    "```text\n"
                    "+------------------------------------------------------------+\n"
                    "            --- DIRECTORY STRUCTURE ---\n"
                    "+------------------------------------------------------------+\n\n"
                    "./\n"
                    f"└── [unmounted or external path: {p['local_path']}]\n"
                    "+------------------------------------------------------------+\n"
                    "```"
                )
                rhash = "UNMOUNTED"
            sec_lines.extend([
                f"### [`{pname}`](../Projects/{pname}/{pname}.md) (`{p['project_type']}` | `HEAD: {p['head_sha']}` | `Tree: {rhash}`)",
                f"- **Repository Location**: `{p['local_path']}`",
                "",
                rtree,
                "",
            ])

        rendered_ent = "\n".join(sec_lines).rstrip() + "\n"
        existing_ent = ent_path.read_text(encoding="utf-8", errors="ignore") if ent_path.is_file() else ""
        if _strip_last_synced_line(existing_ent) != _strip_last_synced_line(rendered_ent):
            atomic_write_text(ent_path, rendered_ent)
            written_files.append(str(ent_path))
        idx_task_link = f"[`{task_fname}`](../Tasks/{task_fname})" if (memory_root / "Tasks" / task_fname).is_file() else "—"
        entity_rows.append(
            f"| `{ent}` | `{strictest_comp}` | `{len(plist)}` | [`{ent_fname}`]({ent_fname}) | {idx_task_link} |"
        )

    # Prune stale entity directory files if an entity no longer exists (only on full vault scan)
    pruned_files: list[str] = []
    if scoped_entity is None:
        for existing_md in sorted(dir_root.glob("*_Directory.md")):
            if existing_md.name not in expected_entity_files:
                existing_md.unlink()
                pruned_files.append(str(existing_md))

        if len(entity_rows) == 2:
            entity_rows.append("| *(No projects onboarded yet — run `--init-project`)* | — | `0` | — | — |")

        shared_tree, shared_hash = build_ascii_directory_tree(
            memory_root,
            max_depth=3,
            max_entries=160,
            allowed_top_dirs={"Directory", "Host_Runtime", "Principles", "Standards_and_Specs", "Templates", "Diagrams"},
            allowed_directory_files={"Directory_Index.md"},
        )
        idx_lines = [
            "---",
            'title: "Memory & Workspace Directory Index"',
            'type: "directory-index"',
            f'tree_hash: "{shared_hash}"',
            f'last_synced: "{today_str}"',
            "---",
            "",
            "# 🗂️ Engineering Memory — Directory Lookup Hub (`Directory/`)",
            "",
            "> **Turn-1 Location Lookup (`Zero Shell Recon`)**: Maintained automatically by `sync_memory.py` (`--sync-trees` / `--sync-visuals` at `pre-commit-gate` Stage X). Agents read [`Directory_Index.md`](Directory_Index.md) or the active entity's `<Entity>_Directory.md` map on Turn 1 to locate standards, templates, dossiers, and repository files without `ls`, `find`, or `os.listdir` probes.",
            "",
            "- **Memory Hub**: [`README.md`](../README.md) | **Global Standards**: [`Standards_Index.md`](../Standards_and_Specs/Standards_Index.md)",
            "",
            "---",
            "",
            "## 1. Shared `<memory_root>/` Directory Structure",
            "",
            shared_tree,
            "",
            "---",
            "",
            "## 2. Entity-Isolated Directory Trees (`Multi-Customer Firewall`)",
            "",
            "> **Containment Rule**: Only open the `<Entity>_Directory.md` file matching the active task's `entity:` scope.",
            "",
            *entity_rows,
            "",
        ]
        rendered_idx = "\n".join(idx_lines)
        existing_idx = index_path.read_text(encoding="utf-8", errors="ignore") if index_path.is_file() else ""
        if _strip_last_synced_line(existing_idx) != _strip_last_synced_line(rendered_idx):
            atomic_write_text(index_path, rendered_idx)
            written_files.insert(0, str(index_path))

    # Build entity-partitioned hybrid memory index & decision routers
    idx_res = build_memory_index(memory_root, entity_filter=scoped_entity)

    return {
        "status": "PASS",
        "directory_root": str(dir_root),
        "entities_indexed": len(entities_projects),
        "written_files": written_files,
        "pruned_files": pruned_files,
        "memory_indexes": idx_res.get("index_files", []),
        "decision_routers": idx_res.get("router_files", []),
    }


_INLINE_CODE_SPAN_RE = re.compile(r"`[^`]*`")
_WIKILINK_RE = re.compile(r"\[\[([^\]]+)\]\]")


def audit_memory(memory_root: Path, verify_checkpoints: bool = False) -> dict[str, Any]:
    """
    Deterministic Memory Containment, Structure & Link Auditor (`--audit`):
      1. `CROSS_ENTITY_CONTAMINATION`: Blocks any link or project reference inside `Projects/<ProjA>/`
         or `Tasks/<EntityA>_Tasks.md` that points to a project or task umbrella belonging to a
         different customer/entity (`EntityB != EntityA`, excluding `shared`).
      2. `CHECKBOX_IN_PROJECT_HUB`: Blocks `- [ ]` / `- [x]` checkboxes inside `Projects/<Project>/<Project>.md`
         (preserving Single-Writer Task Umbrellas in `Tasks/<Entity>_Tasks.md`).
      3. `MISSING_ENTITY_FRONTMATTER`: Ensures every project hub declares `entity`, `compartment`, and `project_type`.
      4. `BROKEN_MEMORY_LINK`: Ensures all relative POSIX Markdown links resolve on disk.
    """
    memory_root = memory_root.resolve()
    violations: list[dict[str, Any]] = []
    projects_dir = memory_root / "Projects"

    # Build map of project -> entity and task_file -> entity
    project_entity_map: dict[str, str] = {}
    if projects_dir.is_dir():
        for hub in sorted(projects_dir.glob("*/*.md")):
            if hub.stem != hub.parent.name:
                continue
            fm, _ = parse_stdlib_frontmatter(hub.read_text(encoding="utf-8"))
            entity = str(fm.get("entity", "")).strip()
            compartment = str(fm.get("compartment", "")).strip()
            project_type = str(fm.get("project_type", "")).strip()
            if not entity or not compartment or not project_type:
                violations.append({
                    "code": "MISSING_ENTITY_FRONTMATTER",
                    "file": str(hub),
                    "line": 1,
                    "detail": f"Project hub `{hub.name}` must declare `entity`, `compartment`, and `project_type` in frontmatter.",
                })
            project_entity_map[hub.stem] = entity or "UNSET"
            raw_wt = str(fm.get("checkpoint_worktree", "")).strip()
            if raw_wt.startswith("(") or "[]" in raw_wt:
                violations.append({
                    "code": "MALFORMED_WORKTREE_TUPLE",
                    "file": str(hub),
                    "line": 1,
                    "detail": (
                        f"Project hub `{hub.name}` has stringified Python tuple `checkpoint_worktree: {raw_wt}` "
                        "instead of normalized scalar `clean`, `dirty`, `untracked`, or `detached_cache`."
                    ),
                })
            ll_companion = hub.parent / f"{hub.stem}_Lessons_Learned.md"
            if not ll_companion.is_file():
                violations.append({
                    "code": "MISSING_LESSONS_LEARNED_FILE",
                    "file": str(hub),
                    "line": 1,
                    "detail": f"Project `{hub.stem}` is missing required companion `{ll_companion.name}`.",
                })

    other_proj_patterns: list[tuple[str, str, re.Pattern[str]]] = [
        (p, ent, re.compile(rf"\bProjects/{re.escape(p)}\b"))
        for p, ent in project_entity_map.items()
        if ent and ent.lower() != "shared"
    ]

    top_quarantine = memory_root / "Quarantine"
    if top_quarantine.exists() or top_quarantine.is_symlink():
        violations.append({
            "code": "TOP_LEVEL_QUARANTINE_FORBIDDEN",
            "file": str(top_quarantine),
            "line": 1,
            "detail": (
                "Top-level `<memory_root>/Quarantine/` is forbidden (Phase 5 partition invariant). "
                "Store quarantine notes inside `Projects/<Project>/Quarantine/` via `memory_gateway.py quarantine-note`."
            ),
        })

    # Scan all Markdown files in memory_root
    md_files = sorted(memory_root.rglob("*.md"))
    for md_file in md_files:
        # Skip raw master templates in <memory_root>/Templates/ which contain {{PLACEHOLDERS}}
        if "Templates" in md_file.relative_to(memory_root).parts and md_file.parent == memory_root / "Templates":
            continue

        text = md_file.read_text(encoding="utf-8", errors="ignore")
        fm, _ = parse_stdlib_frontmatter(text)
        file_entity = str(fm.get("entity", "")).strip()

        rel_parts = md_file.relative_to(memory_root).parts
        owning_project: str | None = None
        if len(rel_parts) >= 2 and rel_parts[0] == "Projects":
            owning_project = rel_parts[1]
            expected_proj_ent = project_entity_map.get(owning_project, "")
            if not file_entity:
                file_entity = expected_proj_ent
            elif (
                expected_proj_ent
                and expected_proj_ent not in ("UNSET", "")
                and file_entity.lower() != "shared"
                and expected_proj_ent.lower() != "shared"
                and file_entity.lower() != expected_proj_ent.lower()
            ):
                violations.append({
                    "code": "CROSS_ENTITY_CONTAMINATION",
                    "file": str(md_file),
                    "line": 1,
                    "detail": (
                        f"Entity mismatch inside `Projects/{owning_project}/`: `{md_file.name}` declares "
                        f"`entity: {file_entity}`, but `{owning_project}` is owned by `entity: {expected_proj_ent}`."
                    ),
                })

        is_extension_file = (
            owning_project is not None
            and len(rel_parts) >= 3
            and rel_parts[2] == "Extensions"
        )
        if is_extension_file:
            ext_proj = str(fm.get("project", "")).strip()
            ext_comp = str(fm.get("compartment", "")).strip()
            ext_addon = str(fm.get("addon_id", "")).strip()
            has_auth_key = isinstance(fm.get("authoritative"), bool)
            if not ext_proj or ext_proj != owning_project or not str(fm.get("entity", "")).strip() or not ext_comp or not ext_addon or not has_auth_key:
                violations.append({
                    "code": "MISSING_EXTENSION_FRONTMATTER",
                    "file": str(md_file),
                    "line": 1,
                    "detail": (
                        f"Extension note `{md_file.name}` in `Projects/{owning_project}/Extensions/` must declare "
                        f"`project: \"{owning_project}\"`, `entity`, `compartment`, `addon_id`, and boolean `authoritative`."
                    ),
                })
            elif fm.get("authoritative") is True:
                ext_refs_v = str(fm.get("external_references", "")).strip()
                has_ext_refs_v = bool(ext_refs_v and ext_refs_v.lower() not in ("[]", "none", "null"))
                is_ext_marked = bool(
                    has_ext_refs_v
                    or str(fm.get("epistemic_tag", "")).strip().upper() == "EXTERNAL"
                    or fm.get("external") is True
                    or str(fm.get("external", "")).strip().lower() == "true"
                    or "[EXTERNAL SCIENCE]" in text.upper()
                    or "[EXTERNAL-REF:" in text.upper()
                )
                if is_ext_marked:
                    violations.append({
                        "code": "EXTERNAL_EXTENSION_MARKED_AUTHORITATIVE",
                        "file": str(md_file),
                        "line": 1,
                        "detail": (
                            f"Extension note `{md_file.name}` contains external references or `[EXTERNAL*]` markers "
                            "and cannot be marked `authoritative: true` (`D-2A` Promotion Firewall)."
                        ),
                    })
                vrf_r = str(fm.get("vrf_receipt", "")).strip()
                tel_s = str(fm.get("telemetry_sha256", "")).strip()
                if not (re.fullmatch(r"VRF-[0-9a-f]{12}", vrf_r) or re.fullmatch(r"[0-9a-f]{12,64}", tel_s)):
                    violations.append({
                        "code": "UNVERIFIED_AUTHORITATIVE_EXTENSION",
                        "file": str(md_file),
                        "line": 1,
                        "detail": (
                            f"Extension note `{md_file.name}` claims `authoritative: true` without a verified "
                            "`vrf_receipt: \"VRF-<12hex>\"` or deterministic `telemetry_sha256` stamp (`LL-021` truth-pool guard)."
                        ),
                    })

        is_quarantine_file = (
            owning_project is not None
            and len(rel_parts) >= 3
            and rel_parts[2] == "Quarantine"
        )
        if is_quarantine_file:
            q_proj = str(fm.get("project", "")).strip()
            q_comp = str(fm.get("compartment", "")).strip()
            q_ent = str(fm.get("entity", "")).strip()
            q_flag = fm.get("quarantine") is True
            txt_upper = text.upper()
            has_banner = ("[QUARANTINED — DO NOT CITE AS FACT]" in text) or (
                "DO NOT CITE AS" in txt_upper and "QUARANTIN" in txt_upper
            )
            if not q_proj or q_proj != owning_project or not q_ent or not q_comp or not q_flag or not has_banner:
                violations.append({
                    "code": "MISSING_QUARANTINE_FRONTMATTER",
                    "file": str(md_file),
                    "line": 1,
                    "detail": (
                        f"Quarantine note `{md_file.name}` in `Projects/{owning_project}/Quarantine/` must declare "
                        f"`project: \"{owning_project}\"`, `entity`, `compartment`, `quarantine: true`, "
                        "and `[QUARANTINED — DO NOT CITE AS FACT]` (`QUARANTINE_NOTE_V1`)."
                    ),
                })
            raw_auth_q = fm.get("authoritative")
            if raw_auth_q is True or str(raw_auth_q).strip().lower() == "true":
                violations.append({
                    "code": "QUARANTINE_MARKED_AUTHORITATIVE",
                    "file": str(md_file),
                    "line": 1,
                    "detail": (
                        f"Quarantine note `{md_file.name}` in `Projects/{owning_project}/Quarantine/` "
                        "cannot be marked `authoritative: true`."
                    ),
                })

        is_project_hub = (
            owning_project is not None
            and md_file.parent == projects_dir / owning_project
            and md_file.stem == owning_project
        )
        is_lessons_page = (
            owning_project is not None
            and (
                (md_file.parent == projects_dir / owning_project and md_file.name == f"{owning_project}_Lessons_Learned.md")
                or (md_file.parent == projects_dir / owning_project / "Pages" and md_file.name.startswith(f"{owning_project}_Lessons_Vol_"))
            )
        )
        is_lessons_file = (
            owning_project is not None
            and md_file.parent == projects_dir / owning_project
            and md_file.name == f"{owning_project}_Lessons_Learned.md"
        )
        if is_lessons_page:
            if is_lessons_file:
                inv_block = extract_marker_block(text, "SUBSYSTEM-INVARIANTS")
                has_inv_rows = any(
                    ln.strip().startswith("|") and not re.match(r"^\|\s*[-:]+\s*\|", ln.strip())
                    for ln in inv_block.splitlines()[1:]
                ) if inv_block else False
                if "<!-- SUBSYSTEM-INVARIANTS:START -->" not in text or not has_inv_rows:
                    violations.append({
                        "code": "MISSING_SUBSYSTEM_INVARIANTS",
                        "file": str(md_file),
                        "line": 1,
                        "detail": (
                            f"`{md_file.name}` must contain a populated `<!-- SUBSYSTEM-INVARIANTS:START/END -->` "
                            "Subsystem Rebuild & Invariant Matrix."
                        ),
                    })
                if "*(Record first observed failure or edge case)*" in text or "*(List invariant " in text:
                    violations.append({
                        "code": "UNPOPULATED_LESSONS_STUB",
                        "file": str(md_file),
                        "line": 1,
                        "detail": f"`{md_file.name}` contains unpopulated template stub placeholders.",
                    })
            # Check Full-Context Per-Page Ceiling (active full-context sections ONLY; never count 1-line table rows)
            _m_pref, main_secs, _m_suf = _parse_lesson_sections(text, default_tier="TIER2")
            active_section_lines = sum(1 + len(s["body_lines"]) for s in main_secs)
            max_ll_lines = int(MEMORY_SCORING_CONFIG["lessons_active_max_lines"])
            max_ll_secs = int(MEMORY_SCORING_CONFIG.get("lessons_active_max_sections", 12))
            if len(main_secs) > max_ll_secs or active_section_lines > max_ll_lines:
                violations.append({
                    "code": "HOT_MEMORY_BLOAT_CEILING",
                    "file": str(md_file),
                    "line": 1,
                    "detail": (
                        f"`{md_file.name}` has `{len(main_secs)}` full-context sections (`{active_section_lines}` active section lines), "
                        f"exceeding the per-page cap (`<= {max_ll_secs}` sections / `<= {max_ll_lines}` active lines). "
                        f"Run `sync_memory.py --project {owning_project} --compact-memory` or paginate."
                    ),
                })
            p_arch_all = _iter_project_lesson_files(projects_dir / owning_project, owning_project)["archive"]
            arch_ids_all: set[str] = set()
            for arch_comp_f in p_arch_all:
                if arch_comp_f.is_file():
                    _, a_secs_c, _ = _parse_lesson_sections(arch_comp_f.read_text(encoding="utf-8", errors="ignore"), default_tier="TIER3")
                    arch_ids_all.update(s["id"] for s in a_secs_c if s["id"])
            main_ids = {s["id"] for s in main_secs if s["id"]}
            dup_ids = sorted(main_ids & arch_ids_all)
            if dup_ids:
                violations.append({
                    "code": "DUPLICATE_LESSON_ACROSS_TIERS",
                    "file": str(md_file),
                    "line": 1,
                    "detail": (
                        f"Duplicate full-context lesson section(s) `{', '.join(dup_ids)}` found in both "
                        f"`{md_file.name}` and `Archive/` (violates Single-Source Tier Transaction)."
                    ),
                })

        in_fence = False
        for lineno, line in enumerate(text.splitlines(), start=1):
            if line.strip().startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue

            # 1. Check for illegal checkboxes inside Project Hub Dossiers or Extensions
            if (is_project_hub or is_extension_file) and CHECKBOX_LINE_RE.match(line):
                violations.append({
                    "code": "CHECKBOX_IN_PROJECT_HUB" if is_project_hub else "CHECKBOX_IN_PROJECT_EXTENSION",
                    "file": str(md_file),
                    "line": lineno,
                    "detail": (
                        f"Checkbox found in `{md_file.name}#L{lineno}`. "
                        "All active task checkboxes must live in `Tasks/<Entity>_Tasks.md`."
                    ),
                })

            # 2. Check Markdown links for existence, forbidden WikiLinks & Cross-Entity Contamination (strip inline code spans first)
            line_no_code = _INLINE_CODE_SPAN_RE.sub("", line) if "`" in line else line
            if "[[" in line_no_code:
                for wl_match in _WIKILINK_RE.finditer(line_no_code):
                    violations.append({
                        "code": "WIKILINK_SYNTAX_FORBIDDEN",
                        "file": str(md_file),
                        "line": lineno,
                        "detail": (
                            f"Obsidian-only WikiLink `[[{wl_match.group(1)}]]` found in `{md_file.name}#L{lineno}`. "
                            "Use universal relative POSIX Markdown links `[label](relative/path.md)`."
                        ),
                    })
            for match in MD_LINK_RE.finditer(line_no_code):
                raw_target = match.group(1).strip()
                if not raw_target or raw_target.startswith(("http://", "https://", "mailto:", "#", "file://")):
                    continue
                clean_target = raw_target.split("#", 1)[0].strip()
                if not clean_target or "{{" in clean_target:
                    continue

                resolved_target = (md_file.parent / clean_target).resolve()
                if not resolved_target.exists():
                    violations.append({
                        "code": "BROKEN_MEMORY_LINK",
                        "file": str(md_file),
                        "line": lineno,
                        "detail": f"Broken relative link `{raw_target}` in `{md_file.name}#L{lineno}`.",
                    })
                    continue

                # Check if resolved_target crosses into another project or task umbrella with a different entity
                if file_entity and file_entity.lower() != "shared":
                    try:
                        target_rel = resolved_target.relative_to(memory_root).parts
                    except ValueError:
                        target_rel = ()
                    if len(target_rel) >= 2 and target_rel[0] == "Projects":
                        target_proj = target_rel[1]
                        target_entity = project_entity_map.get(target_proj, "")
                        if target_entity and target_entity.lower() != "shared" and target_entity != file_entity:
                            violations.append({
                                "code": "CROSS_ENTITY_CONTAMINATION",
                                "file": str(md_file),
                                "line": lineno,
                                "detail": (
                                    f"Cross-customer/entity link blocked: `{md_file.name}` (`entity: {file_entity}`) "
                                    f"links to `{raw_target}` owned by `entity: {target_entity}`."
                                ),
                            })
                    elif len(target_rel) >= 2 and target_rel[0] == "Tasks" and resolved_target.is_file():
                        t_fm, _ = parse_stdlib_frontmatter(resolved_target.read_text(encoding="utf-8", errors="ignore"))
                        t_ent = str(t_fm.get("entity", "")).strip()
                        if t_ent and t_ent.lower() != "shared" and t_ent != file_entity:
                            violations.append({
                                "code": "CROSS_ENTITY_CONTAMINATION",
                                "file": str(md_file),
                                "line": lineno,
                                "detail": (
                                    f"Cross-customer/entity task link blocked: `{md_file.name}` (`entity: {file_entity}`) "
                                    f"links to task umbrella `{resolved_target.name}` (`entity: {t_ent}`)."
                                ),
                            })
                    elif len(target_rel) >= 2 and target_rel[0] == "Directory" and resolved_target.is_file():
                        d_fm, _ = parse_stdlib_frontmatter(resolved_target.read_text(encoding="utf-8", errors="ignore"))
                        d_ent = str(d_fm.get("entity", "")).strip()
                        if d_ent and d_ent.lower() != "shared" and d_ent != file_entity:
                            violations.append({
                                "code": "CROSS_ENTITY_CONTAMINATION",
                                "file": str(md_file),
                                "line": lineno,
                                "detail": (
                                    f"Cross-customer/entity directory link blocked: `{md_file.name}` (`entity: {file_entity}`) "
                                    f"links to directory map `{resolved_target.name}` (`entity: {d_ent}`)."
                                ),
                            })

            # 3. Also check for unlinked cross-entity project name references inside project dossiers or entity directories
            if (
                "Projects/" in line
                and (owning_project or (len(rel_parts) >= 2 and rel_parts[0] == "Directory"))
                and file_entity
                and file_entity.lower() != "shared"
            ):
                for other_proj, other_entity, other_rx in other_proj_patterns:
                    if other_proj == owning_project or other_entity == file_entity:
                        continue
                    if other_rx.search(line):
                        violations.append({
                            "code": "CROSS_ENTITY_CONTAMINATION",
                            "file": str(md_file),
                            "line": lineno,
                            "detail": (
                                f"Cross-customer/entity path reference blocked: `{md_file.name}` (`entity: {file_entity}`) "
                                f"references `Projects/{other_proj}` (`entity: {other_entity}`)."
                            ),
                        })

    # 4. Enforce Protected Memory Rule Ceilings, Governance Seal, & Active-Tier Anti-Poisoning (`Rules 1-8`)
    agents_md_path = memory_root / "AGENTS.md"
    if agents_md_path.is_file():
        ag_raw = agents_md_path.read_text(encoding="utf-8", errors="ignore")
        ag_words = len(ag_raw.split())
        ag_bytes = len(ag_raw.encode("utf-8"))
        max_ag_w = int(MEMORY_SCORING_CONFIG["agents_md_max_words"])
        max_ag_b = int(MEMORY_SCORING_CONFIG["agents_md_max_bytes"])
        if ag_words > max_ag_w or ag_bytes > max_ag_b:
            violations.append({
                "code": "MEMORY_RULE_BLOAT_CEILING",
                "file": str(agents_md_path),
                "line": 1,
                "detail": (
                    f"`memory/AGENTS.md` has `{ag_words}` words (`{ag_bytes}` B), exceeding the directory-scoped "
                    f"rule ceiling (`<= {max_ag_w}` words / `<= {max_ag_b}` B)."
                ),
            })

    dec_prof_path = memory_root / "Profile" / "Decision_Profile.md"
    if dec_prof_path.is_file():
        dp_lines = len(dec_prof_path.read_text(encoding="utf-8", errors="ignore").splitlines())
        max_dp_l = int(MEMORY_SCORING_CONFIG["decision_profile_max_lines"])
        if dp_lines > max_dp_l:
            violations.append({
                "code": "MEMORY_RULE_BLOAT_CEILING",
                "file": str(dec_prof_path),
                "line": 1,
                "detail": f"`Profile/Decision_Profile.md` has `{dp_lines}` lines, exceeding the `<= {max_dp_l}` line `TIER0` ceiling.",
            })

    obsolete_re = re.compile(
        r"(?:-\s*\*\*Homunculus Target:\*\*|\btest_phase[1-4][a-z]?_[a-z_]+\.py\b|"
        r"<legacy_builder_workspace>|Subagent_and_Memory_Architecture\.md|Homunculus_Construction_and_Migration_Manual)"
    )
    if projects_dir.is_dir():
        for hub_p in sorted(projects_dir.glob("*/*.md")):
            if hub_p.stem != hub_p.parent.name:
                continue
            p_stem = hub_p.stem
            for lf_cand, def_t in (
                (hub_p.parent / f"{p_stem}_Lessons_Learned.md", "TIER2"),
                (hub_p.parent / "Archive" / f"{p_stem}_Lessons_Archive.md", "TIER3"),
            ):
                if not lf_cand.is_file():
                    continue
                raw_lf_txt = lf_cand.read_text(encoding="utf-8", errors="ignore")
                raw_lines_lf = raw_lf_txt.splitlines()
                for sec_item in _parse_lessons_with_line_spans(
                    lf_cand,
                    memory_root,
                    default_tier=def_t,
                    location_label="audit",
                    include_vectors=False,
                    preloaded_text=raw_lf_txt,
                ):
                    if sec_item["tier"] == "TIER5":
                        continue
                    slice_lines_act = [
                        ln_a
                        for ln_a in raw_lines_lf[sec_item["start_line"] - 1 : sec_item["end_line"]]
                        if not re.match(r"^\s*-\s*\*\*Historical Context\s*\(Inert Origin\):\*\*", ln_a, re.IGNORECASE)
                    ]
                    slice_txt = "\n".join(slice_lines_act)
                    obs_m = obsolete_re.search(slice_txt)
                    if obs_m:
                        violations.append({
                            "code": "OBSOLETE_MEMORY_ANCHOR",
                            "file": str(lf_cand),
                            "line": sec_item["start_line"],
                            "detail": (
                                f"Active `{sec_item['tier']}` lesson `{sec_item['id']}` contains retired-system scaffolding "
                                f"(`{obs_m.group(0)}`); repurpose in place or retire to `TIER5` (`--user-confirmed --reason ...`)."
                            ),
                        })


    # 5. Enforce 3.1-B `STALE_DOMAIN_TELEMETRY`, 3.2-A/C1 `UNSYNCED_CHECKPOINT_PROVENANCE`, & 4C `UNLOGGED_PREFLIGHT_MUTATION`
    if projects_dir.is_dir():
        for hub_c in sorted(projects_dir.glob("*/*.md")):
            if hub_c.stem != hub_c.parent.name:
                continue
            p_name = hub_c.stem
            _hp, mounted_r, h_fm, _rst = resolve_project_repo_state(memory_root, p_name)
            if mounted_r is None or not mounted_r.is_dir():
                continue

            # 3.2-A / C1: Compare normalized worktree state (clean vs dirty) & optional strict --verify-checkpoints HEAD/tree parity
            rec_wt = _norm_worktree_cat(str(h_fm.get("checkpoint_worktree", "")))
            live_wt_raw, _dfiles = get_git_worktree_state(mounted_r)
            live_wt = _norm_worktree_cat(live_wt_raw)
            rec_head = str(h_fm.get("checkpoint_head_sha", h_fm.get("repo_head_sha", "UNTRACKED")))
            live_head = get_git_head_sha(mounted_r)
            if rec_wt == "clean" and live_wt == "dirty":
                violations.append({
                    "code": "UNSYNCED_CHECKPOINT_PROVENANCE",
                    "file": str(hub_c),
                    "line": 1,
                    "detail": (
                        f"`{hub_c.name}` records `checkpoint_worktree: clean`, but mounted repository `{mounted_r.name}` "
                        f"is `{live_wt_raw}`. Run `--save-handoff` after verifying/committing changes."
                    ),
                })
            elif verify_checkpoints and rec_head not in ("", "UNTRACKED") and live_head not in ("", "UNTRACKED") and rec_head != live_head:
                violations.append({
                    "code": "UNSYNCED_CHECKPOINT_PROVENANCE",
                    "file": str(hub_c),
                    "line": 1,
                    "detail": (
                        f"`{hub_c.name}` `checkpoint_head_sha` (`{rec_head}`) trails live `git HEAD` (`{live_head}`). "
                        f"Run `sync_memory.py --project {p_name} --save-handoff`."
                    ),
                })

            # 3.1-B: Check _Hardware.md & _Software.md inventory freshness when previously synced (or under --verify-checkpoints)
            hw_f = hub_c.parent / f"{p_name}_Hardware.md"
            if hw_f.is_file():
                hw_raw = hw_f.read_text(encoding="utf-8", errors="ignore")
                hw_fm, _ = parse_stdlib_frontmatter(hw_raw)
                rec_hw_sha = str(hw_fm.get("inventory_sha256", "")).strip()
                is_inspector_manifest = (
                    "# 📐 Hardware & CAD Telemetry Manifest:" in hw_raw
                    or "step_count" in hw_fm
                    or len(rec_hw_sha) == 16
                )
                if is_inspector_manifest and rec_hw_sha not in ("", "INIT", "UNSYNCED"):
                    # Match inspect_hardware_ecosystem.py inventory_sha256 (`rel_p:size:int(mtime)` 16-hex) OR step/stl/cfg count parity
                    cad_tracked_chk: list[Path] = []
                    for rw, dw, fw in os.walk(mounted_r):
                        dw[:] = [d for d in sorted(dw) if not d.startswith(".")]
                        for fn_c in sorted(fw):
                            if not fn_c.startswith(".") and fn_c.lower().endswith((".step", ".stp", ".stl", ".cfg")):
                                cad_tracked_chk.append(Path(rw) / fn_c)
                    inv_entries_chk = [
                        f"{p.relative_to(mounted_r).as_posix()}:{p.stat().st_size}:{int(p.stat().st_mtime)}"
                        for p in sorted(cad_tracked_chk)
                    ]
                    live_ihe_sha = hashlib.sha256("\n".join(inv_entries_chk).encode("utf-8")).hexdigest()[:16]
                    exp_total = int(hw_fm.get("step_count", 0) or 0) + int(hw_fm.get("stl_count", 0) or 0) + int(hw_fm.get("firmware_count", 0) or 0)
                    if live_ihe_sha != rec_hw_sha and len(cad_tracked_chk) != exp_total:
                        violations.append({
                            "code": "STALE_DOMAIN_TELEMETRY",
                            "file": str(hw_f),
                            "line": 1,
                            "detail": f"`{hw_f.name}` CAD/firmware file count (`{exp_total}`) drifted from repo (`{len(cad_tracked_chk)}`); run `--sync-hardware`.",
                        })
                elif not is_inspector_manifest and (rec_hw_sha not in ("", "INIT", "UNSYNCED") or verify_checkpoints):
                    hw_hash_in: list[str] = []
                    for rw, dw, fw in os.walk(mounted_r):
                        dw[:] = sorted(d for d in dw if d not in IGNORED_TREE_DIRS and d != "Quarantine")
                        for fn_c in sorted(fw):
                            fp_c = Path(rw) / fn_c
                            if fp_c.suffix.lower() in (".step", ".stp", ".stl", ".3mf", ".cfg"):
                                hw_hash_in.append(f"{fp_c.relative_to(mounted_r).as_posix()}:{hashlib.sha256(fp_c.read_bytes()).hexdigest()[:10]}")
                    live_hw_sha = hashlib.sha256("\n".join(hw_hash_in).encode("utf-8")).hexdigest()[:12]
                    if hw_hash_in and live_hw_sha != rec_hw_sha:
                        violations.append({
                            "code": "STALE_DOMAIN_TELEMETRY",
                            "file": str(hw_f),
                            "line": 1,
                            "detail": f"`{hw_f.name}` `inventory_sha256` (`{rec_hw_sha}`) drifted from live `.step`/`.stl`/`.cfg` files (`{live_hw_sha}`); run `--sync-hardware`.",
                        })

            sw_f = hub_c.parent / f"{p_name}_Software.md"
            if sw_f.is_file():
                sw_raw = sw_f.read_text(encoding="utf-8", errors="ignore")
                sw_fm, _ = parse_stdlib_frontmatter(sw_raw)
                rec_sw_sha = str(sw_fm.get("inventory_sha256", "")).strip()
                # Enforce STALE_DOMAIN_TELEMETRY strictly under --verify-checkpoints (pre-commit-gate / wrap-up),
                # or when a git-tracked clean repo drifted without syncing (preserving co-engineering-partner §3 mid-session deferred batching on dirty WIP repos)
                enforce_sw_stale = verify_checkpoints or (rec_sw_sha not in ("", "INIT", "UNSYNCED") and live_wt == "clean" and rec_wt == "clean")
                if enforce_sw_stale:
                    sw_hash_in: list[str] = []
                    sw_exts = {".py", ".sh", ".ps1", ".ts", ".js", ".rs", ".go"}
                    for rw, dw, fw in os.walk(mounted_r):
                        dw[:] = sorted(
                            d for d in dw
                            if d not in IGNORED_TREE_DIRS and d != "Quarantine" and (Path(rw) / d).resolve() != memory_root
                        )
                        for fn_c in sorted(fw):
                            fp_c = Path(rw) / fn_c
                            ext_c = fp_c.suffix.lower()
                            if ext_c in sw_exts or (ext_c == ".json" and not fn_c.startswith(".")):
                                sw_hash_in.append(f"{fp_c.relative_to(mounted_r).as_posix()}:{hashlib.sha256(fp_c.read_bytes()).hexdigest()[:10]}")
                    live_sw_sha = hashlib.sha256("\n".join(sw_hash_in).encode("utf-8")).hexdigest()[:12]
                    if sw_hash_in and live_sw_sha != rec_sw_sha:
                        violations.append({
                            "code": "STALE_DOMAIN_TELEMETRY",
                            "file": str(sw_f),
                            "line": 1,
                            "detail": f"`{sw_f.name}` `inventory_sha256` (`{rec_sw_sha}`) drifted from live code/schema files (`{live_sw_sha}`); run `--sync-software`.",
                        })

    # 4C: Check `.cache/preflight_state.json` for preflighted scripts modified on disk without lesson/handoff disposition
    pf_state_file = memory_root / ".cache" / "preflight_state.json"
    if pf_state_file.is_file():
        try:
            pf_obj = json.loads(pf_state_file.read_text(encoding="utf-8"))
        except Exception:
            pf_obj = {}
        seen_pf_abs: set[str] = set()
        for _pf_k, pf_rec in sorted((pf_obj.get("receipts") or {}).items()):
            if not isinstance(pf_rec, dict) or pf_rec.get("disposed"):
                continue
            abs_s = str(pf_rec.get("abs_path", "")).strip()
            if not abs_s or abs_s in seen_pf_abs or not Path(abs_s).is_file():
                continue
            seen_pf_abs.add(abs_s)
            live_b_sha = hashlib.sha256(Path(abs_s).read_bytes()).hexdigest()[:16]
            if live_b_sha != str(pf_rec.get("pre_edit_blob_sha256", "")):
                pf_proj = str(pf_rec.get("project", "unknown"))
                violations.append({
                    "code": "UNLOGGED_PREFLIGHT_MUTATION",
                    "file": abs_s,
                    "line": 1,
                    "detail": (
                        f"Preflighted module `{Path(abs_s).name}` (`project={pf_proj}`) was modified on disk "
                        f"(`{pf_rec.get('pre_edit_blob_sha256')}` -> `{live_b_sha}`) without recording a lesson or handoff disposition."
                    ),
                })

    # 6. `SCORING_DOC_CONFIG_DRIFT`, `STALE_CLI_FLAG_IN_ACTIVE_MEMORY`, & `DUTY_CHAR_BUDGET_EXCEEDED` (`V3`/`D-3A`)
    duty_cfg = MEMORY_SCORING_CONFIG.get("duty_char_budgets", {})
    pkt_budget = int(duty_cfg.get("packet", 7200))
    cold_budget = int(duty_cfg.get("cold_load", 12000))
    radar_budget = int(duty_cfg.get("radar", 2200))

    if projects_dir.is_dir():
        tw_cfg = MEMORY_SCORING_CONFIG["tier_weights"]
        req_scoring_toks: list[tuple[str, tuple[str, ...]]] = [
            ("TIER0 weight", (f"{float(tw_cfg['TIER0']):.1f}",)),
            ("TIER1 weight", (f"{float(tw_cfg['TIER1']):.1f}",)),
            ("TIER2 weight", (f"{float(tw_cfg['TIER2']):.2f}",)),
            ("tier2_specificity_parity_gate", (f"{float(MEMORY_SCORING_CONFIG['tier2_specificity_parity_gate']):.2f}",)),
            ("TIER4 weight", (f"{float(tw_cfg['TIER4']):.1f}",)),
            ("r_base_floor", (f"{float(MEMORY_SCORING_CONFIG['r_base_floor']):.2f}",)),
            ("sibling_project_weight", (f"{float(MEMORY_SCORING_CONFIG['sibling_project_weight']):.2f}",)),
            ("lessons_active_max_lines", (str(int(MEMORY_SCORING_CONFIG["lessons_active_max_lines"])),)),
            ("decision_profile_max_lines", (str(int(MEMORY_SCORING_CONFIG["decision_profile_max_lines"])),)),
            ("radar budget", (str(radar_budget), f"{radar_budget:,}")),
            ("packet budget", (str(pkt_budget), f"{pkt_budget:,}")),
            ("cold_load budget", (str(cold_budget), f"{cold_budget:,}")),
        ]
        for ref_p in sorted(projects_dir.glob("*/*_Memory_Weight_and_Scoring_Reference.md")):
            ref_raw = ref_p.read_text(encoding="utf-8", errors="ignore")
            drift_items = [lbl for lbl, alts in req_scoring_toks if not any(a in ref_raw for a in alts)]
            if "packet_token_ceiling" in ref_raw:
                drift_items.append("retired key `packet_token_ceiling`")
            if drift_items:
                violations.append({
                    "code": "SCORING_DOC_CONFIG_DRIFT",
                    "file": str(ref_p),
                    "line": 1,
                    "detail": f"`{ref_p.name}` drifted from `MEMORY_SCORING_CONFIG`: {'; '.join(drift_items[:6])}.",
                })

    script_flags_map: dict[str, set[str]] = {}
    for s_sub in ("scripts", "skills", "addons"):
        s_root = HOMUNCULUS_ROOT / s_sub
        if not s_root.is_dir():
            continue
        for rw_s, dw_s, fw_s in os.walk(s_root):
            dw_s[:] = sorted(d for d in dw_s if d not in IGNORED_TREE_DIRS and d != "tests")
            for fn_s in sorted(fw_s):
                if not fn_s.endswith(".py"):
                    continue
                py_s = Path(rw_s) / fn_s
                ast_m = homunculus_paths.inspect_python_ast_and_map(py_s)
                c_flags = {str(fl).strip() for fl in (ast_m.get("cli_flags") or []) if str(fl).startswith("--")}
                if c_flags:
                    script_flags_map.setdefault(fn_s.lower(), set()).update(c_flags)

    _stale_neg_re = re.compile(
        r"\b(?:retired|removed|banned|deprecated|superseded|replaced|legacy|never|instead of|do not)\b|0\s+--",
        re.IGNORECASE,
    )

    def _scan_text_for_stale_cli_flags(src_file: Path, base_line: int, lines_seq: list[str], *, skip_symptom_rc: bool) -> None:
        in_f = False
        for idx_off, raw_ln in enumerate(lines_seq):
            s_ln = raw_ln.strip()
            if s_ln.startswith("```"):
                in_f = not in_f
                continue
            if in_f:
                continue
            if skip_symptom_rc and re.match(
                r"^(?:[-*]\s+)?\*\*(?:Symptom(?:\s*/\s*Trap)?|Root Cause|Historical Context\s*\(Inert Origin\)|"
                r"Hypothesis\s*/\s*Path Tried|Why It Failed[^*]*|Decision Context\s*&\s*Options|Why Chosen Path Won[^*]*|"
                r"Bottleneck\s*/\s*Challenge|Mechanism\s*&\s*Measured Gain):\*\*",
                s_ln,
                re.IGNORECASE,
            ):
                continue
            if re.match(r"^(?:[-*]\s+)?\*\*Historical Context\s*\(Inert Origin\):\*\*", s_ln, re.IGNORECASE):
                continue
            if _stale_neg_re.search(raw_ln):
                continue
            if ".py" not in raw_ln or "--" not in raw_ln:
                continue
            for seg in re.split(r"(?=\b[A-Za-z0-9_.-]+\.py\b)", raw_ln):
                m_seg = re.match(r"^([A-Za-z0-9_.-]+\.py)\b(.*)", seg)
                if not m_seg:
                    continue
                s_key = m_seg.group(1).lower()
                valid_f = script_flags_map.get(s_key)
                if not valid_f:
                    continue
                m_cmd = re.match(r"^([^`\n|;]+)", m_seg.group(2))
                cmd_slice = m_cmd.group(1) if m_cmd else m_seg.group(2)
                for fl_m in re.finditer(r"(?<![A-Za-z0-9_-])(--[a-z][a-z0-9-]{1,})\b", cmd_slice):
                    fl_name = fl_m.group(1)
                    if fl_name not in valid_f:
                        violations.append({
                            "code": "STALE_CLI_FLAG_IN_ACTIVE_MEMORY",
                            "file": str(src_file),
                            "line": base_line + idx_off,
                            "detail": (
                                f"Active memory invokes `{m_seg.group(1)} ... {fl_name}`, which does not exist in live "
                                f"`{m_seg.group(1)}` AST `cli_flags`."
                            ),
                        })

    if script_flags_map and projects_dir.is_dir():
        for hub_f in sorted(projects_dir.glob("*/*.md")):
            if hub_f.stem != hub_f.parent.name:
                continue
            p_f_stem = hub_f.stem
            ll_act_f = hub_f.parent / f"{p_f_stem}_Lessons_Learned.md"
            if ll_act_f.is_file():
                ll_act_txt = ll_act_f.read_text(encoding="utf-8", errors="ignore")
                ll_act_lines = ll_act_txt.splitlines()
                inv_b_raw = extract_marker_block(ll_act_txt, "SUBSYSTEM-INVARIANTS")
                if inv_b_raw:
                    inv_start_ln = 1
                    for i_ln, txt_ln in enumerate(ll_act_lines, start=1):
                        if "SUBSYSTEM-INVARIANTS:START" in txt_ln:
                            inv_start_ln = i_ln + 1
                            break
                    for off_i, r_inv in enumerate(inv_b_raw.splitlines()):
                        s_inv = r_inv.strip()
                        if not s_inv.startswith("|") or re.match(r"^\|\s*[-:]+\s*\|", s_inv):
                            continue
                        inv_cells = [c.strip() for c in re.split(r"(?<!\\)\|", s_inv.strip("|"))]
                        if len(inv_cells) >= 3 and "Subsystem" not in inv_cells[0] and "Must-Keep" not in inv_cells[1]:
                            # Check Must-Keep + Governance/Anchor columns only (never Retired/Never Re-Add cells[2])
                            chk_txt = f"{inv_cells[1]} {inv_cells[3] if len(inv_cells) >= 4 else ''}"
                            _scan_text_for_stale_cli_flags(ll_act_f, inv_start_ln + off_i, [chk_txt], skip_symptom_rc=False)
                for l_sec in _parse_lessons_with_line_spans(
                    ll_act_f, memory_root, default_tier="TIER2", location_label="main", include_vectors=False, preloaded_text=ll_act_txt
                ):
                    if l_sec["tier"] in ("TIER0", "TIER1", "TIER2"):
                        sl_lines = ll_act_lines[l_sec["start_line"] - 1 : l_sec["end_line"]]
                        _scan_text_for_stale_cli_flags(ll_act_f, l_sec["start_line"], sl_lines, skip_symptom_rc=True)

            pb_act_f = hub_f.parent / f"{p_f_stem}_Playbooks.md"
            if pb_act_f.is_file():
                pb_act_txt = pb_act_f.read_text(encoding="utf-8", errors="ignore")
                pb_act_lines = pb_act_txt.splitlines()
                for pb_sec in _parse_lessons_with_line_spans(
                    pb_act_f, memory_root, default_tier="TIER2", location_label="playbooks", include_vectors=False, preloaded_text=pb_act_txt
                ):
                    if pb_sec["tier"] != "TIER5":
                        pb_sl = pb_act_lines[pb_sec["start_line"] - 1 : pb_sec["end_line"]]
                        _scan_text_for_stale_cli_flags(pb_act_f, pb_sec["start_line"], pb_sl, skip_symptom_rc=True)

    # 6b & 6c. Audit paginated `Principles/` clean-room hub & `Host_Runtime/` workstation shelf
    prin_books = _iter_principles_files(memory_root)
    if prin_books["active"] or prin_books["archive"]:
        prin_arch_ids: set[str] = set()
        for pa_c in prin_books["archive"]:
            pa_raw = pa_c.read_text(encoding="utf-8", errors="ignore")
            _, p_a_secs, _ = _parse_lesson_sections(pa_raw, default_tier="TIER3")
            prin_arch_ids.update(s["id"] for s in p_a_secs if s["id"])
        prin_t0_total = 0
        prin_t2_unscoped_total = 0
        max_prin_un = int(MEMORY_SCORING_CONFIG.get("principles_unscoped_tier2_max", 15))
        for is_p_main, pf_c in ([(True, p) for p in prin_books["active"]] + [(False, p) for p in prin_books["archive"]]):
            pf_raw = pf_c.read_text(encoding="utf-8", errors="ignore")
            pf_fm, pf_body = parse_stdlib_frontmatter(pf_raw)
            pf_ent = str(pf_fm.get("entity", "")).strip().lower()
            pf_comp = str(pf_fm.get("compartment", "")).strip().lower()
            pf_auth = pf_fm.get("authoritative")
            if pf_ent != "shared" or pf_comp != "cleanroom" or pf_auth is not False:
                violations.append({
                    "code": "INVALID_PRINCIPLES_FRONTMATTER",
                    "file": str(pf_c),
                    "line": 1,
                    "detail": (
                        f"`{pf_c.relative_to(memory_root).as_posix()}` must declare `entity: \"shared\"`, "
                        "`compartment: \"cleanroom\"`, and `authoritative: false`."
                    ),
                })
            bleed_found = _scan_principle_entity_bleed(memory_root, pf_body)
            if bleed_found:
                violations.append({
                    "code": "PRINCIPLE_ENTITY_BLEED_BLOCKED",
                    "file": str(pf_c),
                    "line": 1,
                    "detail": (
                        f"`{pf_c.relative_to(memory_root).as_posix()}` contains entity/project/path bleed token(s): "
                        f"`{', '.join(bleed_found)}`."
                    ),
                })
            if is_p_main:
                _pp, p_main_secs, _ps = _parse_lesson_sections(pf_raw, default_tier="TIER2")
                prin_t0_total += sum(1 for s in p_main_secs if s["tier"] == "TIER0")
                prin_t2_unscoped_total += sum(1 for s in p_main_secs if s["tier"] == "TIER2" and not s.get("scope"))
                p_act_lines = sum(1 + len(s["body_lines"]) for s in p_main_secs)
                max_p_secs = int(MEMORY_SCORING_CONFIG.get("lessons_active_max_sections", 12))
                max_p_lines = int(MEMORY_SCORING_CONFIG["lessons_active_max_lines"])
                if len(p_main_secs) > max_p_secs or p_act_lines > max_p_lines:
                    violations.append({
                        "code": "HOT_MEMORY_BLOAT_CEILING",
                        "file": str(pf_c),
                        "line": 1,
                        "detail": (
                            f"`{pf_c.name}` exceeds per-page cap (`sections={len(p_main_secs)}/{max_p_secs}`, `lines={p_act_lines}/{max_p_lines}`)."
                        ),
                    })
                if script_flags_map:
                    pf_lines_all = pf_raw.splitlines()
                    for p_sec in _parse_lessons_with_line_spans(
                        pf_c, memory_root, default_tier="TIER2", location_label="principles", include_vectors=False, preloaded_text=pf_raw
                    ):
                        if p_sec["tier"] in ("TIER0", "TIER1", "TIER2"):
                            psl = pf_lines_all[p_sec["start_line"] - 1 : p_sec["end_line"]]
                            _scan_text_for_stale_cli_flags(pf_c, p_sec["start_line"], psl, skip_symptom_rc=True)
                dup_pids = sorted({s["id"] for s in p_main_secs if s["id"]} & prin_arch_ids)
                if dup_pids:
                    violations.append({
                        "code": "DUPLICATE_LESSON_ACROSS_TIERS",
                        "file": str(pf_c),
                        "line": 1,
                        "detail": f"Duplicate principle ID(s) `{', '.join(dup_pids)}` in both active `Principles/` page and `Archive/`.",
                    })
        if prin_t0_total > 3 or prin_t2_unscoped_total > max_prin_un:
            violations.append({
                "code": "HOT_MEMORY_BLOAT_CEILING",
                "file": str(prin_books["active"][0] if prin_books["active"] else memory_root / "Principles" / "Engineering_Principles.md"),
                "line": 1,
                "detail": (
                    f"`Principles/` shelf exceeds active capacity (`TIER0={prin_t0_total}/3`, "
                    f"`unscoped_TIER2={prin_t2_unscoped_total}/{max_prin_un}`)."
                ),
            })

    hr_books = _iter_host_runtime_files(memory_root)
    if hr_books["active"] or hr_books["archive"]:
        hr_arch_ids: set[str] = set()
        for ha_c in hr_books["archive"]:
            ha_raw = ha_c.read_text(encoding="utf-8", errors="ignore")
            _, ha_secs, _ = _parse_lesson_sections(ha_raw, default_tier="TIER3")
            hr_arch_ids.update(s["id"] for s in ha_secs if s["id"])
        hr_t2_total = 0
        max_hr_t2 = int(MEMORY_SCORING_CONFIG.get("host_runtime_total_tier2_max", 30))
        for is_hr_main, hf_c in ([(True, p) for p in hr_books["active"]] + [(False, p) for p in hr_books["archive"]]):
            hf_raw = hf_c.read_text(encoding="utf-8", errors="ignore")
            hf_fm, hf_body = parse_stdlib_frontmatter(hf_raw)
            if (
                str(hf_fm.get("entity", "")).strip().lower() != "shared"
                or str(hf_fm.get("compartment", "")).strip().lower() != "private"
                or hf_fm.get("authoritative") is not False
            ):
                violations.append({
                    "code": "INVALID_HOST_RUNTIME_FRONTMATTER",
                    "file": str(hf_c),
                    "line": 1,
                    "detail": (
                        f"`{hf_c.relative_to(memory_root).as_posix()}` must declare `entity: \"shared\"`, "
                        "`compartment: \"private\"`, and `authoritative: false`."
                    ),
                })
            hr_bleed = _scan_host_runtime_bleed(memory_root, hf_body)
            if hr_bleed:
                violations.append({
                    "code": "HOST_RUNTIME_ENTITY_BLEED",
                    "file": str(hf_c),
                    "line": 1,
                    "detail": f"`{hf_c.relative_to(memory_root).as_posix()}` contains client/hardware/secret bleed: `{', '.join(hr_bleed)}`.",
                })
            if is_hr_main:
                _, h_main_secs, _ = _parse_lesson_sections(hf_raw, default_tier="TIER2")
                hr_t2_total += sum(1 for s in h_main_secs if s["tier"] in ("TIER0", "TIER2"))
                h_act_lines = sum(1 + len(s["body_lines"]) for s in h_main_secs)
                max_h_secs = int(MEMORY_SCORING_CONFIG.get("lessons_active_max_sections", 12))
                max_h_lines = int(MEMORY_SCORING_CONFIG["lessons_active_max_lines"])
                if len(h_main_secs) > max_h_secs or h_act_lines > max_h_lines:
                    violations.append({
                        "code": "HOT_MEMORY_BLOAT_CEILING",
                        "file": str(hf_c),
                        "line": 1,
                        "detail": f"`{hf_c.name}` exceeds per-page cap (`sections={len(h_main_secs)}/{max_h_secs}`, `lines={h_act_lines}/{max_h_lines}`).",
                    })
                dup_hids = sorted({s["id"] for s in h_main_secs if s["id"]} & hr_arch_ids)
                if dup_hids:
                    violations.append({
                        "code": "DUPLICATE_LESSON_ACROSS_TIERS",
                        "file": str(hf_c),
                        "line": 1,
                        "detail": f"Duplicate Host_Runtime ID(s) `{', '.join(dup_hids)}` across active page and `Archive/`.",
                    })
        if hr_t2_total > max_hr_t2:
            violations.append({
                "code": "HOT_MEMORY_BLOAT_CEILING",
                "file": str(hr_books["active"][0] if hr_books["active"] else memory_root / "Host_Runtime" / "Host_Runtime_Lessons.md"),
                "line": 1,
                "detail": f"`Host_Runtime/` exceeds active total cap (`{hr_t2_total}/{max_hr_t2}`).",
            })

    lin_reg_chk = memory_root / "Directory" / "lineage_registry.json"
    if lin_reg_chk.is_file() and os.name != "nt":
        if (lin_reg_chk.stat().st_mode & 0o077) != 0:
            violations.append({
                "code": "UNLOCKED_LINEAGE_REGISTRY",
                "file": str(lin_reg_chk),
                "line": 1,
                "detail": "`Directory/lineage_registry.json` must have owner-only `0600` permissions.",
            })

    packet_char_samples: list[int] = []
    cold_char_samples: list[int] = []
    if projects_dir.is_dir():
        for hub_d in sorted(projects_dir.glob("*/*.md")):
            if hub_d.stem != hub_d.parent.name:
                continue
            dp_name = hub_d.stem
            ks_res = kickstart_project(memory_root, dp_name, read_only=True)
            ks_c = int(ks_res.get("kickstart_char_count", 0))
            cold_char_samples.append(ks_c)
            if ks_c > cold_budget:
                violations.append({
                    "code": "DUTY_CHAR_BUDGET_EXCEEDED",
                    "file": str(hub_d),
                    "line": 1,
                    "detail": f"`{dp_name}` `--kickstart` cold_load measured `{ks_c}` chars (budget `<= {cold_budget}`).",
                })
            rc_res = recall_project_memory(memory_root, dp_name, query="memory guardrail invariant verification")
            if rc_res.get("status") == "PASS":
                pk_c = int(rc_res.get("packet_char_count", 0))
                packet_char_samples.append(pk_c)
                if pk_c > pkt_budget:
                    violations.append({
                        "code": "DUTY_CHAR_BUDGET_EXCEEDED",
                        "file": str(hub_d),
                        "line": 1,
                        "detail": f"`{dp_name}` `--recall` packet measured `{pk_c}` chars (budget `<= {pkt_budget}`).",
                    })

    def _pct_stats(vals: list[int], budget: int) -> dict[str, int]:
        if not vals:
            return {"count": 0, "p50": 0, "p95": 0, "max": 0, "budget": budget}
        s = sorted(vals)
        n = len(s)
        return {
            "count": n,
            "p50": s[int(0.50 * (n - 1))],
            "p95": s[int(0.95 * (n - 1))],
            "max": s[-1],
            "budget": budget,
        }

    duty_char_telemetry = {
        "packet": _pct_stats(packet_char_samples, pkt_budget),
        "cold_load": _pct_stats(cold_char_samples, cold_budget),
    }

    violations.extend(verify_governance_seal(memory_root))

    return {
        "status": "PASS" if not violations else "FAIL",
        "memory_root": str(memory_root),
        "projects_indexed": len(project_entity_map),
        "files_scanned": len(md_files),
        "violation_count": len(violations),
        "duty_char_telemetry": duty_char_telemetry,
        "violations": violations,
    }


def migrate_vault_option_d_plus(
    memory_root: Path,
    *,
    dry_run: bool = True,
    clean_subsystems: bool = True,
    migrate_host_runtime: bool = True,
    target_page_bytes: int | None = None,
) -> dict[str, Any]:
    """
    Deterministic Option D+ 2-Shelf Paginated Book Migrator (`--migrate-option-d-plus`):
      1. Initializes `Host_Runtime/` (`entity: shared`, `compartment: private`, `authoritative: false`) and extracts
         eligible host/local-model workstation lessons (`host_runtime_source: true` or non-client workstation projects
         with `script:apprentice` / `host:*` / `runtime:*` scopes) while retaining original ID prefixes and `SUBSYSTEM-INVARIANTS` rows.
      2. Eliminates 63%–83% Quick-Lookup duplicate prose & historical `TIER3`/`TIER5` row accumulation in active
         `<Project>_Lessons_Learned.md` tables (`<= 115c` capsule per active lesson + volume location).
      3. Prunes redundant `### A.–G.` essay appendices inside `SUBSYSTEM-INVARIANTS` only when the summary table
         already captures them (`clean_subsystems=True`).
      4. Paginates any active or archive file exceeding `target_page_bytes` (`22,528 B` default) into sequential
         `Pages/*_Vol_NN.md` / `Archive/*_Archive_Vol_NN.md` book volumes (`100%` preserving `TIER5` hashes & `0444`).
    """
    memory_root = memory_root.resolve()
    lim_bytes = int(target_page_bytes or MEMORY_SCORING_CONFIG.get("page_max_bytes", 22528))
    max_arch_secs = int(MEMORY_SCORING_CONFIG.get("archive_page_max_sections", 18))
    actions: list[dict[str, Any]] = []
    bytes_before = 0
    bytes_after = 0

    def _pack_book_volumes(
        v1_path: Path,
        page_dir: Path,
        stem_prefix: str,
        v1_prefix: str,
        v1_suffix: str,
        all_secs: list[dict[str, Any]],
        *,
        fm_dict: dict[str, Any],
        book_title: str,
        vol1_link: str,
        sec_heading: str,
        max_secs_per_page: int,
        is_archive: bool,
    ) -> list[tuple[Path, str]]:
        # Fit as many sections as clean under `lim_bytes` into Vol 1, then roll Vol 2..N
        out_pages: list[tuple[Path, list[dict[str, Any]], str, str]] = []
        v1_secs: list[dict[str, Any]] = []
        overflow_secs: list[dict[str, Any]] = []
        for s in all_secs:
            cand = v1_secs + [s]
            trial = _render_lesson_file(v1_prefix, cand, v1_suffix)
            if (len(v1_secs) == 0 or (len(cand) <= max_secs_per_page and len(trial.encode("utf-8")) <= lim_bytes)) and not overflow_secs:
                v1_secs.append(s)
            else:
                overflow_secs.append(s)
        out_pages.append((v1_path, v1_secs, v1_prefix, v1_suffix))

        cur_list: list[dict[str, Any]] = []
        vol_num = 2
        hdr_cur = ""
        for s in overflow_secs:
            fm_lines = ["---"]
            for fk, fv in fm_dict.items():
                fm_lines.append(f"{fk}: {'true' if fv else 'false'}" if isinstance(fv, bool) else f'{fk}: "{fv}"')
            fm_lines.extend([f"volume: {vol_num}", f'last_synced: "{today_iso()}"', "---\n"])
            hdr = (
                "\n".join(fm_lines)
                + f"# {book_title} — Volume {vol_num:02d}\n\n"
                + f"> **Paginated Continuation of [`{v1_path.name}`]({vol1_link})**\n\n---\n\n{sec_heading}\n"
            )
            trial_v = _render_lesson_file(hdr, cur_list + [s], "")
            if cur_list and (len(cur_list) + 1 > max_secs_per_page or len(trial_v.encode("utf-8")) > lim_bytes):
                out_pages.append((page_dir / f"{stem_prefix}_Vol_{vol_num:02d}.md", cur_list, hdr_cur, ""))
                vol_num += 1
                cur_list = [s]
                fm_lines2 = ["---"]
                for fk, fv in fm_dict.items():
                    fm_lines2.append(f"{fk}: {'true' if fv else 'false'}" if isinstance(fv, bool) else f'{fk}: "{fv}"')
                fm_lines2.extend([f"volume: {vol_num}", f'last_synced: "{today_iso()}"', "---\n"])
                hdr_cur = (
                    "\n".join(fm_lines2)
                    + f"# {book_title} — Volume {vol_num:02d}\n\n"
                    + f"> **Paginated Continuation of [`{v1_path.name}`]({vol1_link})**\n\n---\n\n{sec_heading}\n"
                )
            else:
                if not cur_list:
                    hdr_cur = hdr
                cur_list.append(s)
        if cur_list:
            out_pages.append((page_dir / f"{stem_prefix}_Vol_{vol_num:02d}.md", cur_list, hdr_cur, ""))

        rendered: list[tuple[Path, str]] = []
        for idx_p, (ppath, psecs, ppref, psuf) in enumerate(out_pages):
            if ppath != v1_path and ppath.parent != v1_path.parent:
                adj_psecs: list[dict[str, Any]] = []
                for ps in psecs:
                    ps_c = dict(ps)
                    ps_c["body_lines"] = _adjust_relative_links("\n".join(ps["body_lines"]), v1_path.parent, ppath.parent).splitlines()
                    adj_psecs.append(ps_c)
            else:
                adj_psecs = psecs
            txt_r = update_frontmatter_fields(_render_lesson_file(ppref, adj_psecs, psuf), {"last_synced": today_iso()})
            rendered.append((ppath, txt_r))
        return rendered

    # Step 1: Discover non-client, non-hardware host/workstation projects and migrate host-runtime lessons -> `Host_Runtime/`
    migrated_ids: list[str] = []
    migrated_by_proj: dict[str, set[str]] = {}
    projects_dir_s1 = memory_root / "Projects"
    if migrate_host_runtime and projects_dir_s1.is_dir():
        for ws_hub in sorted(projects_dir_s1.glob("*/*.md")):
            if ws_hub.stem != ws_hub.parent.name:
                continue
            src_pname = ws_hub.stem
            ws_dir = ws_hub.parent
            ws_hub_fm, _ = parse_stdlib_frontmatter(ws_hub.read_text(encoding="utf-8", errors="ignore"))
            src_comp = str(ws_hub_fm.get("compartment", "private")).strip().lower()
            src_ptype = str(ws_hub_fm.get("project_type", "")).strip().lower()
            is_host_source = (
                src_comp != "client"
                and src_ptype != "hardware"
                and (
                    bool(ws_hub_fm.get("host_runtime_source"))
                    or any(kw in src_pname.lower() for kw in ("workstation", "host_runtime"))
                )
            )
            if not is_host_source:
                continue
            src_migrated: list[str] = []
            for ws_ll in _iter_project_lesson_files(ws_dir, src_pname)["main"]:
                ws_raw = ws_ll.read_text(encoding="utf-8", errors="ignore")
                ws_pref, ws_secs, ws_suf = _parse_lesson_sections(ws_raw, default_tier="TIER2")
                host_candidates = [
                    s for s in ws_secs
                    if (
                        str(s.get("scope", "")).strip().lower() in {"script:apprentice", "host:runtime", "runtime:local_llm"}
                        or str(s.get("scope", "")).strip().lower().startswith(("host:", "runtime:"))
                    )
                    and s["tier"] in ("TIER0", "TIER2")
                    and not _scan_host_runtime_bleed(memory_root, s["title"] + "\n" + "\n".join(s["body_lines"]))
                ]
                if not host_candidates:
                    continue
                file_migrated: list[str] = []
                if not dry_run:
                    init_host_runtime(memory_root, sync_trees=False)
                    hr_v1 = memory_root / "Host_Runtime" / "Host_Runtime_Lessons.md"
                    hr_raw = hr_v1.read_text(encoding="utf-8")
                    ws_inv = extract_marker_block(ws_pref, "SUBSYSTEM-INVARIANTS")
                    hr_inv = extract_marker_block(hr_raw, "SUBSYSTEM-INVARIANTS")
                    ws_inv_keep_lines: list[str] = []
                    hr_moved_inv_rows: list[str] = []
                    moved_scopes = {str(hs.get("scope", "")).strip().lower() for hs in host_candidates}
                    for ln_i in ws_inv.splitlines():
                        if any(f"[scope: {sc}]" in ln_i.lower() for sc in moved_scopes if sc):
                            hr_moved_inv_rows.append(_adjust_relative_links(ln_i, ws_dir, hr_v1.parent))
                        else:
                            ws_inv_keep_lines.append(ln_i)
                    if hr_moved_inv_rows and hr_inv:
                        hr_inv_new = hr_inv.rstrip() + "\n" + "\n".join(hr_moved_inv_rows) + "\n"
                        hr_raw = replace_marker_block(hr_raw, "SUBSYSTEM-INVARIANTS", hr_inv_new)
                        atomic_write_text(hr_v1, hr_raw)
                    ws_pref = replace_marker_block(ws_pref, "SUBSYSTEM-INVARIANTS", "\n".join(ws_inv_keep_lines).strip() + "\n")

                    # Add each eligible host candidate into paginated `Host_Runtime/` preserving exact ID
                    # Cross-project runtime rules unlock broadly across projects (replace narrow single-script scope gate with Subsystem-Domain note)
                    hr_existing: list[dict[str, Any]] = []
                    for h_af in _iter_host_runtime_files(memory_root)["active"]:
                        hr_existing.extend(_parse_lesson_sections(h_af.read_text(encoding="utf-8", errors="ignore"), default_tier="TIER2")[1])
                    existing_hr_ids = {x["id"] for x in hr_existing}
                    for hs in host_candidates:
                        if hs["id"] in existing_hr_ids:
                            file_migrated.append(hs["id"])
                            continue
                        hs_body = [ln for ln in hs["body_lines"] if not ln.strip().startswith("- **Scope:**")]
                        origin_pref = hs["id"].rsplit("-", 1)[0] if "-" in hs["id"] else hs["id"]
                        hr_files_cur = _iter_host_runtime_files(memory_root)
                        trial_lines = [
                            f"- **Subsystem-Domain:** `{hs['scope']}` (cross-project workstation host runtime)",
                            f"- **Migrated-From:** `{src_pname}` (prefix `{origin_pref}` preserved)",
                            *hs_body,
                        ]
                        sec_b = len((_format_lesson_heading(hs["id"], hs["tier"], hs["title"], archetype=hs.get("archetype", "trap"), show_archetype_badge=True) + "\n" + "\n".join(trial_lines)).encode("utf-8"))
                        dest_hr = _resolve_writable_book_page(
                            hr_files_cur["active"],
                            memory_root / "Host_Runtime" / "Pages",
                            "Host_Runtime_Lessons",
                            sec_b,
                            default_tier="TIER2",
                            frontmatter_dict={
                                "title": "Workstation Host & Local-Model Runtime Shelf",
                                "parent_note": "Host_Runtime_Lessons",
                                "entity": "shared",
                                "compartment": "private",
                                "note_type": "host_runtime_lessons",
                                "authoritative": False,
                            },
                            book_title="Host_Runtime Shelf",
                            vol1_link="../Host_Runtime_Lessons.md",
                            section_heading="## 2. Active Host & Local-Model Runtime Entries (`TIER0` & `TIER2`)",
                            max_bytes=lim_bytes,
                            is_archive=False,
                        )
                        adj_hs_body = _adjust_relative_links("\n".join(hs_body), ws_dir, dest_hr.parent).splitlines()
                        hr_entry = {
                            "id": hs["id"],
                            "tier": hs["tier"],
                            "archetype": hs.get("archetype", "trap"),
                            "has_archetype_badge": bool(hs.get("has_archetype_badge", True)),
                            "title": hs["title"],
                            "body_lines": [
                                f"- **Subsystem-Domain:** `{hs['scope']}` (cross-project workstation host runtime)",
                                f"- **Migrated-From:** `{src_pname}` (prefix `{origin_pref}` preserved)",
                                *adj_hs_body,
                            ],
                        }
                        dp, dsecs, dsuf = _parse_lesson_sections(dest_hr.read_text(encoding="utf-8"), default_tier="TIER2")
                        dsecs.append(hr_entry)
                        atomic_write_text(dest_hr, update_frontmatter_fields(_render_lesson_file(dp, dsecs, dsuf), {"last_synced": today_iso()}))
                        file_migrated.append(hs["id"])

                    ws_secs_kept = [s for s in ws_secs if s["id"] not in set(file_migrated)]
                    atomic_write_text(ws_ll, update_frontmatter_fields(_render_lesson_file(ws_pref, ws_secs_kept, ws_suf), {"last_synced": today_iso()}))
                else:
                    file_migrated = [hs["id"] for hs in host_candidates]
                src_migrated.extend(file_migrated)
                migrated_ids.extend(file_migrated)
            if src_migrated:
                migrated_by_proj[src_pname] = set(src_migrated)
                actions.append({"action": "migrate_to_host_runtime", "source": src_pname, "lesson_ids": src_migrated})

    # Step 2: Slim bloated Quick-Lookup tables, redundant SUBSYSTEM essays, and paginate active + archive volumes
    projects_dir = memory_root / "Projects"
    if projects_dir.is_dir():
        for hub_p in sorted(projects_dir.glob("*/*.md")):
            if hub_p.stem != hub_p.parent.name:
                continue
            pname = hub_p.stem
            pdir = hub_p.parent
            p_books = _iter_project_lesson_files(pdir, pname)
            for pg_f in p_books["main"] + p_books["archive"]:
                bytes_before += pg_f.stat().st_size

            # 2a. Active Lessons Slimming & Pagination
            ll_v1 = pdir / f"{pname}_Lessons_Learned.md"
            if ll_v1.is_file():
                moved_set = migrated_by_proj.get(pname, set())
                all_active_secs: list[dict[str, Any]] = []
                for mp in p_books["main"]:
                    all_active_secs.extend(
                        s for s in _parse_lesson_sections(mp.read_text(encoding="utf-8", errors="ignore"), default_tier="TIER2")[1]
                        if s["id"] not in moved_set
                    )
                v1_raw = ll_v1.read_text(encoding="utf-8", errors="ignore")
                v1_fm, _ = parse_stdlib_frontmatter(v1_raw)
                v1_pref, _, v1_suf = _parse_lesson_sections(v1_raw, default_tier="TIER2")

                # Optionally collapse verbose `### A.–G.` essay appendices inside SUBSYSTEM-INVARIANTS when table is present
                inv_b = extract_marker_block(v1_pref, "SUBSYSTEM-INVARIANTS")
                if clean_subsystems and inv_b and "\n### A." in inv_b:
                    idx_a = inv_b.find("\n### A.")
                    trimmed_inv = inv_b[:idx_a].rstrip() + "\n"
                    v1_pref = replace_marker_block(v1_pref, "SUBSYSTEM-INVARIANTS", trimmed_inv)
                    actions.append({"action": "trim_redundant_invariant_essays", "project": pname, "saved_bytes": len(inv_b) - len(trimmed_inv)})

                # Replace any oversized Quick-Lookup table outside SUBSYSTEM-INVARIANTS with 1-line slim index of active entries
                pref_lines = v1_pref.splitlines()
                new_pref_lines: list[str] = []
                in_inv_m = False
                replaced_tbl = False
                i_ln = 0
                while i_ln < len(pref_lines):
                    ln_s = pref_lines[i_ln]
                    st_s = ln_s.strip()
                    if "<!-- SUBSYSTEM-INVARIANTS:START -->" in st_s:
                        in_inv_m = True
                    elif "<!-- SUBSYSTEM-INVARIANTS:END -->" in st_s:
                        in_inv_m = False
                    if not in_inv_m and st_s.startswith("|") and ("| ID " in st_s or "| **`" in st_s or "| `LL-" in st_s):
                        tbl_block: list[str] = []
                        j_ln = i_ln
                        while j_ln < len(pref_lines) and pref_lines[j_ln].strip().startswith("|"):
                            tbl_block.append(pref_lines[j_ln])
                            j_ln += 1
                        tbl_bytes = sum(len(x.encode("utf-8")) + 1 for x in tbl_block)
                        if tbl_bytes > 2500 or len(tbl_block) > max(12, len(all_active_secs) + 4):
                            if not replaced_tbl:
                                new_pref_lines.append("| ID & Tier | Archetype | Scope | Capsule Summary (<=115c) |")
                                new_pref_lines.append("| :--- | :---: | :--- | :--- |")
                                for asec in all_active_secs:
                                    b1 = next(
                                        (
                                            bl.split(":**", 1)[1].strip()
                                            for bl in asec["body_lines"]
                                            if ":**" in bl
                                            and not bl.strip().startswith(
                                                (
                                                    "- **Scope:**",
                                                    "- **Historical Context",
                                                    "- **Lineage:**",
                                                    "- **Subsystem-Domain:**",
                                                    "- **Migrated-From:**",
                                                )
                                            )
                                        ),
                                        asec["title"],
                                    )
                                    sc_d = f"`{asec['scope']}`" if asec.get("scope") else "`global`"
                                    new_pref_lines.append(
                                        f"| **`{asec['id']}`** (`{asec['tier']}`) | `[{asec.get('archetype', 'trap').upper()}]` | {sc_d} | {_truncate_markdown_safe(b1, 115)} |"
                                    )
                                replaced_tbl = True
                            i_ln = j_ln
                            continue
                    new_pref_lines.append(ln_s)
                    i_ln += 1

                if replaced_tbl:
                    v1_pref = "\n".join(new_pref_lines) + "\n"
                    actions.append({"action": "slim_quick_lookup_table", "project": pname})

                pg_rendered = _pack_book_volumes(
                    ll_v1,
                    pdir / "Pages",
                    f"{pname}_Lessons",
                    v1_pref,
                    v1_suf,
                    all_active_secs,
                    fm_dict={
                        "project": pname,
                        "parent_note": f"{pname}_Lessons_Learned",
                        "entity": str(v1_fm.get("entity", "Default_Entity")),
                        "compartment": str(v1_fm.get("compartment", "private")),
                        "note_type": "lessons_learned_page",
                    },
                    book_title=f"{pname} — Lessons Learned",
                    vol1_link=f"../{pname}_Lessons_Learned.md",
                    sec_heading="## 2. Active Lessons Continuation (`TIER0` & `TIER2`)",
                    max_secs_per_page=int(MEMORY_SCORING_CONFIG.get("lessons_active_max_sections", 12)),
                    is_archive=False,
                )
                if not dry_run:
                    for old_pg in p_books["main"][1:]:
                        if old_pg.is_file() and old_pg not in [x[0] for x in pg_rendered]:
                            old_pg.unlink()
                    for dest_p, txt_p in pg_rendered:
                        atomic_write_text(dest_p, txt_p)
                        bytes_after += len(txt_p.encode("utf-8"))
                else:
                    bytes_after += sum(len(t.encode("utf-8")) for _, t in pg_rendered)
                if len(pg_rendered) > 1:
                    actions.append({"action": "paginate_active_book", "project": pname, "pages": len(pg_rendered)})

            # 2b. Archive Pagination (`125 KB` Homunculus Archive -> `<= 22 KB` pages preserving `TIER5` hashes & `0444`)
            if p_books["archive"]:
                all_arch_secs: list[dict[str, Any]] = []
                for af in p_books["archive"]:
                    all_arch_secs.extend(_parse_lesson_sections(af.read_text(encoding="utf-8", errors="ignore"), default_tier="TIER3")[1])
                arch_v1 = pdir / "Archive" / f"{pname}_Lessons_Archive.md"
                ar_raw = arch_v1.read_text(encoding="utf-8", errors="ignore")
                ar_fm, _ = parse_stdlib_frontmatter(ar_raw)
                ar_pref, _, ar_suf = _parse_lesson_sections(ar_raw, default_tier="TIER3")
                arch_rendered = _pack_book_volumes(
                    arch_v1,
                    pdir / "Archive",
                    f"{pname}_Lessons_Archive",
                    ar_pref,
                    ar_suf,
                    all_arch_secs,
                    fm_dict={
                        "project": pname,
                        "parent_note": f"{pname}_Lessons_Learned",
                        "entity": str(ar_fm.get("entity", "Default_Entity")),
                        "compartment": str(ar_fm.get("compartment", "private")),
                        "note_type": "lessons_archive",
                        "authoritative": False,
                    },
                    book_title=f"{pname} — Archive",
                    vol1_link=f"{pname}_Lessons_Archive.md",
                    sec_heading="## 1. Archived Full-Context Post-Mortems (`TIER3`–`TIER5`)",
                    max_secs_per_page=max_arch_secs,
                    is_archive=True,
                )
                if not dry_run:
                    for old_apg in p_books["archive"][1:]:
                        if old_apg.is_file() and old_apg not in [x[0] for x in arch_rendered]:
                            try:
                                if os.name != "nt":
                                    old_apg.chmod(0o644)
                            except OSError:
                                pass
                            old_apg.unlink()
                    for dest_a, txt_a in arch_rendered:
                        _write_protected_archive(dest_a, txt_a)
                        bytes_after += len(txt_a.encode("utf-8"))
                else:
                    bytes_after += sum(len(t.encode("utf-8")) for _, t in arch_rendered)
                if len(arch_rendered) > 1 or len(arch_rendered) != len(p_books["archive"]):
                    actions.append({"action": "paginate_archive_book", "project": pname, "pages": len(arch_rendered)})

    if not dry_run:
        # Refresh stale v0.3.7 Principles header window note when migrating to Option D+ pagination
        prin_v1_mig = memory_root / "Principles" / "Engineering_Principles.md"
        if prin_v1_mig.is_file():
            ptxt_m = prin_v1_mig.read_text(encoding="utf-8", errors="ignore")
            ptxt_m_new = ptxt_m.replace(
                "Maintains `<= 3` `TIER0` + `<= 7` unscoped `TIER2` full-context principles (graduating stabilized `TIER3`–`TIER5` entries to `0444` `Archive/Engineering_Principles_Archive.md`).",
                "Maintains `<= 3` `TIER0` + `<= 15` unscoped (`<= 24` total) full-context principles paginated across `Engineering_Principles.md` & `Pages/Engineering_Principles_Vol_NN.md` (graduating stabilized `TIER3`–`TIER5` entries to `0444` `Archive/Engineering_Principles_Archive*.md`).",
            )
            if ptxt_m_new != ptxt_m:
                atomic_write_text(prin_v1_mig, update_frontmatter_fields(ptxt_m_new, {"last_synced": today_iso()}))
                actions.append({"action": "refresh_principles_header_caps", "file": "Principles/Engineering_Principles.md"})
        hr_bk = _iter_host_runtime_files(memory_root)
        for hf in hr_bk["active"] + hr_bk["archive"]:
            bytes_after += hf.stat().st_size
        clear_inprocess_memory_caches()
        try:
            sync_directory_trees(memory_root)
        except Exception:
            pass

    return {
        "status": "PASS",
        "dry_run": dry_run,
        "migrated_host_lessons": migrated_ids,
        "actions_count": len(actions),
        "actions": actions,
        "bytes_before": bytes_before,
        "bytes_after": bytes_after,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Homunculus Dual-Mode Engineering Memory Manager & Multi-Customer Containment Auditor"
    )
    parser.add_argument(
        "--memory-root",
        dest="memory_root",
        default=None,
        help="Path to the memory root directory (`./memory` for Headless or `./vault` for Obsidian).",
    )
    parser.add_argument("--vault", dest="memory_root", help=argparse.SUPPRESS)
    parser.add_argument(
        "--init-memory",
        dest="init_memory",
        action="store_true",
        help="Initialize the Dual-Mode memory root structure.",
    )
    parser.add_argument("--init-vault", dest="init_memory", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument(
        "--mode",
        choices=("headless", "obsidian"),
        default="headless",
        help="Memory operating mode when running `--init-memory` (default: headless).",
    )
    parser.add_argument(
        "--convert-mode",
        choices=("headless", "obsidian"),
        help="Convert an existing memory root between `headless` and `obsidian` modes.",
    )
    parser.add_argument(
        "--default-entity",
        default="Default_Entity",
        help="Default owning entity/organization name for `--init-memory`.",
    )
    parser.add_argument(
        "--eject-templates",
        action="store_true",
        help="Copy canonical `Homunculus/templates/memory/*.md` into `<memory_root>/Templates/` during `--init-memory` for local customization (default keeps `Templates/` sparse).",
    )
    parser.add_argument("--init-project", help="Onboard and scaffold a new project folder under `Projects/<Project>/`.")
    parser.add_argument(
        "--project",
        help="Target project name for read-only dossier/section queries (`--section`) or `--sync-hardware`, `--sync-software`, `--sync-tree`, `--save-handoff`, `--kickstart`.",
    )
    parser.add_argument(
        "--section",
        choices=SECTION_QUERY_CHOICES,
        default=None,
        help="Print a targeted section of `<Project>.md` (or companion `invariants`, `lessons`, `hardware`, `software` note) to stdout with inline task transclusion.",
    )
    parser.add_argument(
        "--invariants",
        nargs="?",
        const="all",
        default=None,
        help="Query the `SUBSYSTEM-INVARIANTS` matrix and matching `LL-xx` post-mortems from `<Project>_Lessons_Learned.md`, optionally filtered by a subsystem substring.",
    )
    parser.add_argument(
        "--add-lesson",
        action="store_true",
        help="Append a new root-cause post-mortem row to `<Project>_Lessons_Learned.md` (and optionally update `SUBSYSTEM-INVARIANTS`).",
    )
    parser.add_argument(
        "--reinforce-lesson",
        default="",
        help="Reinforce an existing `TIER0`–`TIER4` lesson ID (`<LL-xxx>`) with a newly caught `--retired-bloat` / `--must-keep` variant (`Option 4D`).",
    )
    parser.add_argument(
        "--add-playbook",
        action="store_true",
        help="Append a portable procedural workflow (`Trigger -> Ordered Procedure -> Verification Gate`) to `<Project>_Playbooks.md` (`Option 5B`).",
    )
    parser.add_argument(
        "--update-playbook",
        default="",
        help="Update an existing `PB-xx` procedural playbook in `<Project>_Playbooks.md` in place (`Option 5B` + `#3-Lite`).",
    )
    parser.add_argument(
        "--playbook-id",
        default="",
        help="Playbook ID (`PB-01`, `PB-ALCH-01`, etc.) for `--add-playbook` or on-demand full-context query.",
    )
    parser.add_argument(
        "--title",
        default="",
        help="Optional title for `--add-playbook` (`PB-xx`).",
    )
    parser.add_argument(
        "--trigger",
        default="",
        help="Trigger / task pattern for `--add-playbook` or `--update-playbook`.",
    )
    parser.add_argument(
        "--steps",
        default="",
        help="Ordered multi-step execution procedure for `--add-playbook` or `--update-playbook`.",
    )
    parser.add_argument(
        "--verification-gate",
        default="",
        help="Deterministic verification gate command/criteria for `--add-playbook` or `--update-playbook`.",
    )
    parser.add_argument(
        "--force-new",
        action="store_true",
        help="Bypass the `#3-Lite` near-duplicate consolidation gate (`Cosine >= 0.72`) when adding a genuinely distinct lesson or playbook.",
    )
    parser.add_argument(
        "--lesson-disposition",
        default="",
        help="Explicit commit-delta lesson disposition for `--save-handoff` (e.g. `NONE:<verified cosmetic/doc reason>`).",
    )
    parser.add_argument(
        "--verify-checkpoints",
        action="store_true",
        help="Enforce strict `checkpoint_head_sha == git HEAD` and synced domain telemetry during `--audit` at session/release wrap-up.",
    )
    parser.add_argument(
        "--lesson-id",
        default="",
        help="Optional lesson ID (e.g. `LL-037`) for `--add-lesson`; auto-increments when omitted.",
    )
    parser.add_argument(
        "--symptom",
        default="",
        help="Observed failure symptom for `--add-lesson`.",
    )
    parser.add_argument(
        "--root-cause",
        default="",
        help="Verified root cause for `--add-lesson`.",
    )
    parser.add_argument(
        "--guardrail",
        default="",
        help="Permanent guardrail or invariant enforced for `--add-lesson`.",
    )
    parser.add_argument(
        "--anchor",
        default="",
        help="Verification anchor link or receipt for `--add-lesson`.",
    )
    parser.add_argument(
        "--subsystem",
        default="",
        help="Optional subsystem/module name to update or append in `SUBSYSTEM-INVARIANTS` during `--add-lesson`.",
    )
    parser.add_argument(
        "--must-keep",
        default="",
        help="Optional `Must-Keep Invariant (Chesterton's Fence)` to record under `--subsystem` during `--add-lesson`.",
    )
    parser.add_argument(
        "--retired-bloat",
        default="",
        help="Optional `Retired Bloat / Anti-Pattern (Never Re-Add)` to record under `--subsystem` during `--add-lesson`.",
    )
    parser.add_argument("--repo-path", help="Path to the target project's source repository.")
    parser.add_argument(
        "--type",
        choices=("hardware", "software", "hybrid"),
        default="software",
        help="Project archetype for `--init-project` (`hardware`, `software`, or `hybrid`).",
    )
    parser.add_argument("--entity", default="Default_Entity", help="Owning customer/entity identifier for `--init-project`.")
    parser.add_argument(
        "--compartment",
        choices=("private", "public", "cleanroom"),
        default="private",
        help="Data boundary compartment for `--init-project`.",
    )
    parser.add_argument(
        "--sync-hardware",
        action="store_true",
        help="Run `sync_hardware_telemetry()` to update `<Project>_Hardware.md`.",
    )
    parser.add_argument(
        "--sync-software",
        action="store_true",
        help="Run `sync_software_telemetry()` to update `<Project>_Software.md`.",
    )
    parser.add_argument(
        "--sync-tree",
        dest="sync_tree",
        action="store_true",
        help="Refresh `AUTO-TREE` and `repo_head_sha` in `<Project>.md` (or across all indexed projects when `--project` is omitted).",
    )
    parser.add_argument("--sync-trees", dest="sync_tree", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--check-stale", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument(
        "--save-handoff",
        action="store_true",
        help="Overwrite the bounded `SESSION-HANDOFF` kickstart block in `<Project>.md` with live git/tree provenance.",
    )
    parser.add_argument(
        "--stopped-at",
        default="",
        help="Summary or multi-paragraph context (up to 500–800+ words) of where development stopped for `--save-handoff`.",
    )
    parser.add_argument(
        "--receipt",
        default="",
        help="Last verification receipt ID (`VRF-...`, `SBX-...`, or test run summary) for `--save-handoff`.",
    )
    parser.add_argument(
        "--blockers",
        default="None",
        help="Active Project State Ledger blockers (`[OPEN-xx]`, `[SANDBOX-PENDING]`, or `None`) for `--save-handoff`.",
    )
    parser.add_argument(
        "--next-steps",
        default="",
        help="Pipe-separated (`|`) or newline-separated list of next kickstart steps for `--save-handoff`.",
    )
    parser.add_argument(
        "--discussion",
        default="",
        help="Open discussion or alignment points to surface immediately at the next session kickstart.",
    )
    parser.add_argument(
        "--handoff-file",
        help="Optional Markdown file containing a rich multi-paragraph (500–800+ word) handoff body for `--save-handoff`.",
    )
    parser.add_argument(
        "--kickstart",
        action="store_true",
        help="Run Turn-1 cold-resume verification comparing saved `SESSION-HANDOFF` provenance against the live repo.",
    )
    parser.add_argument(
        "--create-project-template",
        help="Create a reusable project deliverable template in `Projects/<Project>/Templates/<Name>.md`.",
    )
    parser.add_argument(
        "--tasks",
        dest="tasks",
        action="store_true",
        help="List all open `- [ ]` tasks across `Tasks/*.md` domain umbrellas (or filtered via `--umbrella`).",
    )
    parser.add_argument("--recommend", dest="tasks", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument(
        "--umbrella",
        default=None,
        help="Optional domain/entity umbrella substring filter for `--tasks` or `--tbd-ledger` (e.g. `all`, `client_alpha`, `client_beta`).",
    )
    parser.add_argument(
        "--tbd-ledger",
        action="store_true",
        help="Scan all indexed `Projects/<P>/<P>.md` dossiers and print a consolidated open `[TBD]` / `[CONFLICT]` ledger.",
    )
    parser.add_argument("--sync-tasks", action="store_true", help="Refresh checkbox rollups across `Tasks/*_Tasks.md`.")
    parser.add_argument(
        "--sync-directory",
        action="store_true",
        help="Refresh `<memory_root>/Directory/` (`Directory_Index.md` + entity-isolated `<Entity>_Directory.md` box trees).",
    )
    parser.add_argument(
        "--sync-visuals",
        action="store_true",
        help="Refresh root `AUTO-PROJECT-INDEX`, `Directory/` lookup trees, task rollups, and (when `memory_mode: obsidian`) `.base` & `graph.json` views.",
    )
    parser.add_argument(
        "--export-canvas",
        action="store_true",
        help="Dynamically generate a JSON Canvas 1.0 project topology map (`Diagrams/Project_Ecosystem_Map.canvas`).",
    )
    parser.add_argument(
        "--canvas-out-dir",
        default=None,
        help="Optional output directory for `--export-canvas` (defaults to `<memory_root>/Diagrams/`).",
    )
    parser.add_argument(
        "--tier",
        default="TIER2",
        choices=list(VALID_MEMORY_TIERS),
        help="Memory gravity tier for `--add-lesson` (`TIER0`..`TIER5`; default `TIER2`).",
    )
    parser.add_argument(
        "--set-tier",
        nargs=2,
        metavar=("LESSON_ID", "TARGET_TIER"),
        help="Promote or demote `<LL-xxx>` to `<TIER0..TIER5>` transactionally between main and Archive.",
    )
    parser.add_argument(
        "--reason",
        default="",
        help="Optional reason string recorded when running `--set-tier`.",
    )
    parser.add_argument(
        "--user-confirmed",
        action="store_true",
        help="Confirm manual user approval when demoting a `TIER0` User-Pinned lesson via `--set-tier`.",
    )
    parser.add_argument(
        "--compact-memory",
        action="store_true",
        help="Graduate older `TIER2` full-context sections (beyond `--keep-tier2`) to `Archive/<Project>_Lessons_Archive.md` (`TIER3`).",
    )
    parser.add_argument(
        "--keep-tier2",
        type=int,
        default=7,
        help="Number of active `TIER2` full-context sections to retain in `<Project>_Lessons_Learned.md` during `--compact-memory` (default: 7).",
    )
    parser.add_argument(
        "--preflight",
        default=None,
        help="Run Pre-Edit Contract & Memory Preflight on `<script.py>` (`script_contracts.json` + 1-Hop Coupling + Top-3 Radar Capsules + `.cache/preflight_state.json` receipt).",
    )
    parser.add_argument(
        "--recall",
        default=None,
        help="Run Front-of-Decision multiplicative `TIER0`–`TIER5` memory recall returning `<MEMORY_DECISION_PACKET>` with 1-Line Radar Capsules.",
    )
    parser.add_argument(
        "--files",
        default="",
        help="Optional comma-separated target file/script names for `--recall` graph overlap scoring (e.g. `verify_claims.py,BOM.md`).",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=None,
        help="Optional explicit cap on Radar Capsules in `--recall` (defaults to `S3` Adaptive Top-K `3..6`).",
    )
    parser.add_argument(
        "--include-tier5",
        action="store_true",
        help="Include retired/superseded `TIER5` lessons in `--recall` (weighted at `0.25x`).",
    )
    parser.add_argument(
        "--repair-memory",
        action="store_true",
        help="Inspect manual hand-edits (`[MANUAL_MEMORY_EDIT_DETECTED]`), normalize `[TIERx]` headings/links, and rebuild `<Entity>_memory_index.json`.",
    )
    parser.add_argument(
        "--lock-memory-rules",
        action="store_true",
        help="Apply `0444` OS write-protection across Protected Memory Governance Surfaces (`AGENTS.md`, `Decision_Profile.md`, `Standards_and_Specs/*.md`, `governance_seal.json`).",
    )
    parser.add_argument(
        "--unlock-memory-rules",
        action="store_true",
        help="Unlock Protected Memory Governance Surfaces (`0644`) for an approved Governing Event.",
    )
    parser.add_argument(
        "--seal-governance",
        action="store_true",
        help="Record an approved Memory Governance Event in `Directory/governance_audit_log.jsonl`, write `Directory/governance_seal.json`, and lock rules (`0444`). Requires `--user-confirmed` and `--reason`.",
    )
    parser.add_argument(
        "--rebind-station",
        default=None,
        help="Re-anchor `local_path` across `<Project>.md`, `<Project>_Hardware.md`, and `<Project>_Software.md` under a new workstation root.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview `--rebind-station` or memory operations without writing to disk.",
    )
    parser.add_argument("--audit", dest="audit", action="store_true", help="Audit `<memory_root>` for `CROSS_ENTITY_CONTAMINATION`, broken links, and checkbox leaks.")
    parser.add_argument(
        "--scope",
        default="",
        help="Optional `D-1A` scope tag (`<kind>:<name>`, e.g. `skill:teach-me`, `subsys:audit_memory`) for lesson/playbook writes, `--preflight`, or `--recall`.",
    )
    parser.add_argument(
        "--test-receipt",
        default="",
        help="Optional verified unit-test receipt string stamped into `<Project>_Software.md` `AUTO-SOFTWARE-TESTS` during `--sync-software`.",
    )
    parser.add_argument(
        "--remote-turnkey",
        default="",
        help="Optional remote `scrypt` turnkey passphrase for `--unlock-memory-rules`, `--seal-governance`, or `TIER0`/`TIER5` `--set-tier` when no interactive `/dev/tty` is present.",
    )
    parser.add_argument(
        "--init-principles",
        action="store_true",
        help="Initialize `<memory_root>/Principles/Engineering_Principles.md` on an existing memory vault.",
    )
    parser.add_argument(
        "--init-host-runtime",
        action="store_true",
        help="Initialize `<memory_root>/Host_Runtime/Host_Runtime_Lessons.md` shared workstation/local-model shelf.",
    )
    parser.add_argument(
        "--add-host-runtime-lesson",
        action="store_true",
        help="Append a shared workstation/local-model lesson (`LL-HOST-xxx`) into `<memory_root>/Host_Runtime/` Shelf 1B.",
    )
    parser.add_argument(
        "--migrate-option-d-plus",
        action="store_true",
        help="Migrate memory vault to Option D+ paginated 2-shelf format (use with `--dry-run` first).",
    )
    parser.add_argument(
        "--archetype",
        default="trap",
        choices=list(VALID_LESSON_ARCHETYPES),
        help="Memory archetype (`trap` [default], `dead-end`, `trade-off`, or `win`) for `--add-lesson`, `--supersede-lesson`, or `--promote-principle`.",
    )
    parser.add_argument(
        "--historical-context",
        default="",
        help="Optional 1-sentence inert historical origin context (`Historical Context (Inert Origin)`) excluded from live spec/CLI-flag checks.",
    )
    parser.add_argument(
        "--supersede-lesson",
        default="",
        metavar="OLD_LESSON_ID",
        help="Atomically archive unedited `<OLD_LESSON_ID>` to `0444` `TIER5` (`Superseded-By`) and mint a matured replacement lesson (`--user-confirmed --reason ...`).",
    )
    parser.add_argument(
        "--promote-principle",
        nargs="?",
        const="NEW",
        default=None,
        metavar="SOURCE_LESSON_ID",
        help="Promote a project-agnostic principle (`PRIN-xxx`) into `<memory_root>/Principles/Engineering_Principles.md` (`--user-confirmed --reason ...`).",
    )
    parser.add_argument(
        "--principle-id",
        default="",
        help="Optional explicit `PRIN-xxx` ID when running `--promote-principle`.",
    )
    parser.add_argument(
        "--keep-source-active",
        action="store_true",
        help="Keep the source project lesson active when promoting a cross-cutting principle via `--promote-principle`.",
    )
    parser.add_argument(
        "--retire-source",
        action="store_true",
        help="Atomically retire the source project lesson to `0444` `TIER5` when promoting via `--promote-principle`.",
    )
    parser.add_argument(
        "--trace-lineage",
        default="",
        metavar="PRIN_OR_LIN_ID",
        help="Resolve authorized origin lineage for `<PRIN-xxx>` or `<LIN-12hex>` in `0600` `Directory/lineage_registry.json`.",
    )
    parser.add_argument("--check", dest="audit", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--json", action="store_true", help="Emit JSON output.")
    args = parser.parse_args(argv)
    if hasattr(homunculus_paths, "enforce_kernel_seal"):
        homunculus_paths.enforce_kernel_seal()

    if args.memory_root:
        mem_root = Path(str(args.memory_root).replace("\\", "/")).expanduser().resolve()
    else:
        env_mem = os.environ.get("HOMUNCULUS_MEMORY_ROOT", "").strip()
        if env_mem:
            mem_root = Path(env_mem.replace("\\", "/")).expanduser().resolve()
        else:
            try:
                ws_cfg = homunculus_paths.resolve_workspace_config(Path.cwd())
                mem_root = Path(ws_cfg["memory_root"]).resolve()
            except Exception:
                mem_root = (Path.cwd() / "memory").resolve()
    repo_override = Path(str(args.repo_path).replace("\\", "/")).expanduser().resolve() if args.repo_path else None
    results: dict[str, Any] = {"memory_root": str(mem_root)}

    if args.unlock_memory_rules:
        results["unlock_memory_rules"] = set_memory_rules_lock_state(mem_root, lock=False, remote_turnkey=args.remote_turnkey)

    if args.rebind_station:
        new_ws = Path(str(args.rebind_station).replace("\\", "/")).expanduser().resolve()
        results["rebind_station"] = rebind_station_paths(
            mem_root,
            new_workspace_root=new_ws,
            project_filter=args.project,
            dry_run=args.dry_run,
        )

    if args.init_memory:
        results["init_memory"] = init_memory_root(
            mem_root,
            mode=args.mode,
            default_entity=args.default_entity,
            eject_templates=args.eject_templates,
        )

    if args.init_principles:
        results["init_principles"] = init_principles_hub(mem_root, sync_trees=True)

    if args.init_host_runtime:
        results["init_host_runtime"] = init_host_runtime(mem_root, sync_trees=True)

    if args.migrate_option_d_plus:
        results["migrate_option_d_plus"] = migrate_vault_option_d_plus(mem_root, dry_run=bool(args.dry_run))

    if args.convert_mode:
        results["convert_mode"] = convert_memory_mode(mem_root, args.convert_mode)

    if args.init_project:
        results["init_project"] = init_project(
            mem_root,
            project_name=args.init_project,
            repo_path=repo_override,
            project_type=args.type,
            entity=args.entity,
            compartment=args.compartment,
        )

    target_proj = args.project or args.init_project
    if args.sync_tree:
        if target_proj:
            results["sync_tree"] = sync_project_tree(mem_root, target_proj, repo_override)
        else:
            results["sync_trees"] = sync_all_project_trees(mem_root)

    if args.sync_hardware:
        if not target_proj:
            print("[FAIL] --sync-hardware requires --project <Project>.", file=sys.stderr)
            return 2
        results["sync_hardware"] = sync_hardware_telemetry(mem_root, target_proj, repo_override)

    if args.sync_software:
        if not target_proj:
            print("[FAIL] --sync-software requires --project <Project>.", file=sys.stderr)
            return 2
        results["sync_software"] = sync_software_telemetry(mem_root, target_proj, repo_override, test_receipt=args.test_receipt)

    if args.check_stale:
        if not target_proj:
            print("[FAIL] --check-stale requires --project <Project>.", file=sys.stderr)
            return 2
        results["check_stale"] = check_project_staleness(mem_root, target_proj, repo_override)

    if args.add_lesson:
        if not target_proj:
            print("[FAIL] --add-lesson requires --project <Project>.", file=sys.stderr)
            return 2
        add_files = [f.strip() for f in args.files.split(",") if f.strip()] if args.files else []
        results["add_lesson"] = add_project_lesson(
            mem_root,
            target_proj,
            symptom=args.symptom,
            root_cause=args.root_cause,
            guardrail=args.guardrail,
            lesson_id=args.lesson_id,
            anchor=args.anchor,
            files=add_files,
            receipt=args.receipt,
            subsystem=args.subsystem,
            must_keep=args.must_keep,
            retired_bloat=args.retired_bloat,
            tier=args.tier,
            force_new=args.force_new,
            repo_override=repo_override,
            scope=args.scope,
            archetype=args.archetype,
            historical_context=args.historical_context,
        )

    if args.add_host_runtime_lesson:
        results["add_host_runtime_lesson"] = add_host_runtime_lesson(
            mem_root,
            symptom=args.symptom,
            root_cause=args.root_cause,
            guardrail=args.guardrail,
            title=args.title,
            archetype=args.archetype,
            scope=args.scope,
            historical_context=args.historical_context,
            tier=args.tier,
            lesson_id=args.lesson_id,
            anchor=args.anchor or "Host Runtime Configuration",
            force_new=args.force_new,
        )

    if args.supersede_lesson:
        if not target_proj:
            print("[FAIL] --supersede-lesson requires --project <Project>.", file=sys.stderr)
            return 2
        sup_files = [f.strip() for f in args.files.split(",") if f.strip()] if args.files else []
        results["supersede_lesson"] = supersede_project_lesson(
            mem_root,
            target_proj,
            old_lesson_id=args.supersede_lesson,
            symptom=args.symptom,
            root_cause=args.root_cause,
            guardrail=args.guardrail,
            archetype=args.archetype,
            historical_context=args.historical_context,
            new_lesson_id=args.lesson_id,
            anchor=args.anchor,
            files=sup_files,
            receipt=args.receipt,
            subsystem=args.subsystem,
            must_keep=args.must_keep,
            retired_bloat=args.retired_bloat,
            tier=args.tier,
            scope=args.scope,
            reason=args.reason,
            user_confirmed=args.user_confirmed,
            force_new=args.force_new,
            repo_override=repo_override,
            remote_turnkey=args.remote_turnkey,
        )

    if args.promote_principle is not None:
        results["promote_principle"] = promote_cross_cutting_principle(
            mem_root,
            symptom=args.symptom,
            root_cause=args.root_cause,
            guardrail=args.guardrail,
            title=args.title,
            archetype=args.archetype,
            scope=args.scope,
            historical_context=args.historical_context,
            tier=args.tier,
            source_project=target_proj or "",
            source_lesson_id="" if args.promote_principle == "NEW" else args.promote_principle,
            keep_source_active=args.keep_source_active,
            retire_source=args.retire_source,
            reason=args.reason,
            user_confirmed=args.user_confirmed,
            force_new=args.force_new,
            principle_id=args.principle_id,
            repo_override=repo_override,
            remote_turnkey=args.remote_turnkey,
        )

    if args.trace_lineage:
        results["trace_lineage"] = trace_principle_lineage(
            mem_root,
            args.trace_lineage,
            caller_project=target_proj or "",
            caller_entity=args.entity if "--entity" in (argv or sys.argv) else "",
            user_confirmed=args.user_confirmed,
            repo_override=repo_override,
        )

    if args.reinforce_lesson:
        if not target_proj:
            print("[FAIL] --reinforce-lesson requires --project <Project>.", file=sys.stderr)
            return 2
        reinf_files = [f.strip() for f in args.files.split(",") if f.strip()] if args.files else []
        results["reinforce_lesson"] = reinforce_project_lesson(
            mem_root,
            target_proj,
            lesson_id=args.reinforce_lesson,
            subsystem=args.subsystem,
            must_keep=args.must_keep,
            retired_bloat=args.retired_bloat,
            files=reinf_files,
            receipt=args.receipt,
            repo_override=repo_override,
            scope=args.scope,
        )

    if args.add_playbook:
        if not target_proj:
            print("[FAIL] --add-playbook requires --project <Project>.", file=sys.stderr)
            return 2
        pb_files = [f.strip() for f in args.files.split(",") if f.strip()] if args.files else []
        results["add_playbook"] = add_project_playbook(
            mem_root,
            target_proj,
            trigger=args.trigger,
            steps=args.steps,
            verification_gate=args.verification_gate,
            playbook_id=args.playbook_id,
            title=args.title,
            anchor=args.anchor,
            files=pb_files,
            receipt=args.receipt,
            tier=args.tier,
            force_new=args.force_new,
            repo_override=repo_override,
            scope=args.scope,
        )

    if args.update_playbook:
        if not target_proj:
            print("[FAIL] --update-playbook requires --project <Project>.", file=sys.stderr)
            return 2
        upb_files = [f.strip() for f in args.files.split(",") if f.strip()] if args.files else []
        results["update_playbook"] = update_project_playbook(
            mem_root,
            target_proj,
            playbook_id=args.update_playbook,
            trigger=args.trigger,
            steps=args.steps,
            verification_gate=args.verification_gate,
            anchor=args.anchor,
            files=upb_files,
            receipt=args.receipt,
            tier=args.tier if "--tier" in (argv or sys.argv) else "",
            repo_override=repo_override,
            scope=args.scope,
        )

    if args.save_handoff:
        if not target_proj:
            print("[FAIL] --save-handoff requires --project <Project>.", file=sys.stderr)
            return 2
        hfile = Path(args.handoff_file).expanduser().resolve() if args.handoff_file else None
        results["save_handoff"] = save_session_handoff(
            mem_root,
            target_proj,
            repo_override=repo_override,
            stopped_at=args.stopped_at,
            receipt=args.receipt,
            blockers=args.blockers,
            next_steps=args.next_steps,
            discussion=args.discussion,
            handoff_file=hfile,
            lesson_disposition=args.lesson_disposition,
            user_confirmed=args.user_confirmed,
        )

    if args.kickstart:
        if not target_proj:
            print("[FAIL] --kickstart requires --project <Project>.", file=sys.stderr)
            return 2
        results["kickstart"] = kickstart_project(mem_root, target_proj, repo_override)

    if args.invariants is not None:
        if not target_proj:
            print("[FAIL] --invariants requires --project <Project>.", file=sys.stderr)
            return 2
        results["invariants"] = query_subsystem_invariants(mem_root, target_proj, args.invariants)

    if args.set_tier:
        if not target_proj:
            print("[FAIL] --set-tier requires --project <Project>.", file=sys.stderr)
            return 2
        lid_arg, target_tier_arg = args.set_tier
        results["set_tier"] = set_lesson_tier(
            mem_root,
            target_proj,
            lesson_id=lid_arg,
            target_tier=target_tier_arg,
            reason=args.reason,
            user_confirmed=args.user_confirmed,
            repo_override=repo_override,
            remote_turnkey=args.remote_turnkey,
        )

    if args.compact_memory:
        if not target_proj:
            print("[FAIL] --compact-memory requires --project <Project>.", file=sys.stderr)
            return 2
        results["compact_memory"] = compact_project_lessons(
            mem_root,
            target_proj,
            keep_tier2=args.keep_tier2,
            dry_run=args.dry_run,
            repo_override=repo_override,
        )

    if args.repair_memory:
        if not target_proj:
            print("[FAIL] --repair-memory requires --project <Project>.", file=sys.stderr)
            return 2
        results["repair_memory"] = repair_project_memory(
            mem_root,
            target_proj,
            repo_override=repo_override,
        )

    if args.preflight:
        if not target_proj:
            print("[FAIL] --preflight requires --project <Project>.", file=sys.stderr)
            return 2
        results["preflight"] = preflight_script_edit(
            mem_root,
            target_proj,
            script_query=args.preflight,
            repo_override=repo_override,
            scope=args.scope,
        )

    if args.recall is not None:
        if not target_proj:
            print("[FAIL] --recall requires --project <Project>.", file=sys.stderr)
            return 2
        f_list = [f.strip() for f in args.files.split(",") if f.strip()] if args.files else []
        results["recall"] = recall_project_memory(
            mem_root,
            target_proj,
            query=args.recall,
            target_files=f_list,
            top_k=args.top_k,
            include_tier5=args.include_tier5,
            repo_override=repo_override,
            scope=args.scope,
        )

    q_entry_id = args.lesson_id if (args.lesson_id and not args.add_lesson and not args.add_host_runtime_lesson and not args.supersede_lesson) else (
        args.playbook_id if (args.playbook_id and not args.add_playbook and not args.update_playbook) else ""
    )
    if q_entry_id:
        is_prin_q = q_entry_id.strip().upper().startswith("PRIN-")
        if not target_proj and not is_prin_q:
            print("[FAIL] --lesson-id / --playbook-id requires --project <Project>.", file=sys.stderr)
            return 2
        results["query_lesson"] = query_lesson_by_id(
            mem_root,
            target_proj or "Principles",
            lesson_id=q_entry_id,
            repo_override=repo_override,
        )

    if args.create_project_template:
        if not target_proj:
            print("[FAIL] --create-project-template requires --project <Project>.", file=sys.stderr)
            return 2
        results["create_project_template"] = create_project_template(
            mem_root, target_proj, args.create_project_template
        )

    project_action_used = any((
        args.rebind_station,
        args.set_tier,
        args.compact_memory,
        args.repair_memory,
        bool(args.preflight),
        args.recall is not None,
        bool(q_entry_id),
        args.init_project,
        args.init_principles,
        args.init_host_runtime,
        args.migrate_option_d_plus,
        args.sync_tree,
        args.sync_hardware,
        args.sync_software,
        args.check_stale,
        args.save_handoff,
        args.kickstart,
        args.invariants is not None,
        args.add_lesson,
        args.add_host_runtime_lesson,
        bool(args.supersede_lesson),
        args.promote_principle is not None,
        bool(args.trace_lineage),
        bool(args.reinforce_lesson),
        args.add_playbook,
        bool(args.update_playbook),
        args.create_project_template,
        args.tbd_ledger,
    ))
    if args.section is not None or (args.project and not project_action_used):
        if not target_proj:
            print("[FAIL] --section requires --project <Project>.", file=sys.stderr)
            return 2
        sec_choice = args.section or "all"
        q_res = query_project_section(mem_root, target_proj, sec_choice, repo_override)
        results["query_section"] = q_res

    if args.sync_directory:
        results["sync_directory"] = sync_directory_trees(mem_root)

    if args.sync_tasks or args.sync_visuals:
        results["sync_tasks"] = sync_task_rollups(mem_root)
        sync_root_project_index(mem_root)
        if args.sync_visuals:
            results["sync_directory"] = sync_directory_trees(mem_root)
        if args.sync_visuals and _detect_memory_mode(mem_root) == "obsidian":
            c_dir = Path(str(args.canvas_out_dir).replace("\\", "/")).expanduser().resolve() if args.canvas_out_dir else None
            results["obsidian_visual_brain"] = sync_obsidian_visual_brain(
                mem_root, export_canvas=args.export_canvas, canvas_out_dir=c_dir
            )

    if (args.export_canvas or args.canvas_out_dir) and "obsidian_visual_brain" not in results:
        c_dir = Path(str(args.canvas_out_dir).replace("\\", "/")).expanduser().resolve() if args.canvas_out_dir else None
        results["obsidian_visual_brain"] = sync_obsidian_visual_brain(
            mem_root, export_canvas=True, canvas_out_dir=c_dir
        )

    if args.tasks or (args.umbrella is not None and not args.tbd_ledger):
        results["query_tasks"] = query_open_tasks(mem_root, args.umbrella or "all")

    if args.tbd_ledger:
        results["tbd_ledger"] = query_tbd_ledger(
            mem_root,
            umbrella_filter=args.umbrella or "all",
            project_filter=args.project,
        )

    if args.seal_governance:
        results["seal_governance"] = seal_memory_governance(
            mem_root,
            reason=args.reason,
            user_confirmed=args.user_confirmed,
            lock_after=not args.unlock_memory_rules,
            remote_turnkey=args.remote_turnkey,
        )
    elif args.lock_memory_rules:
        results["lock_memory_rules"] = set_memory_rules_lock_state(mem_root, lock=True, remote_turnkey=args.remote_turnkey)

    exit_code = 0
    if "unlock_memory_rules" in results and results["unlock_memory_rules"].get("status") != "PASS":
        exit_code = 1
    if "lock_memory_rules" in results and results["lock_memory_rules"].get("status") != "PASS":
        exit_code = 1
    if "seal_governance" in results and results["seal_governance"].get("status") != "PASS":
        exit_code = 1
    if "query_section" in results and results["query_section"].get("status") != "PASS":
        exit_code = 1
    if "invariants" in results and results["invariants"].get("status") != "PASS":
        exit_code = 1
    if "add_lesson" in results and results["add_lesson"].get("status") != "PASS":
        exit_code = 1
    if "add_host_runtime_lesson" in results and results["add_host_runtime_lesson"].get("status") != "PASS":
        exit_code = 1
    if "supersede_lesson" in results and results["supersede_lesson"].get("status") != "PASS":
        exit_code = 1
    if "promote_principle" in results and results["promote_principle"].get("status") != "PASS":
        exit_code = 1
    if "trace_lineage" in results and results["trace_lineage"].get("status") != "PASS":
        exit_code = 1
    if "init_principles" in results and results["init_principles"].get("status") != "PASS":
        exit_code = 1
    if "reinforce_lesson" in results and results["reinforce_lesson"].get("status") != "PASS":
        exit_code = 1
    if "add_playbook" in results and results["add_playbook"].get("status") != "PASS":
        exit_code = 1
    if "update_playbook" in results and results["update_playbook"].get("status") != "PASS":
        exit_code = 1
    if "save_handoff" in results and results["save_handoff"].get("status") != "PASS":
        exit_code = 1
    if "set_tier" in results and results["set_tier"].get("status") != "PASS":
        exit_code = 1
    if "compact_memory" in results and results["compact_memory"].get("status") != "PASS":
        exit_code = 1
    if "repair_memory" in results and results["repair_memory"].get("status") != "PASS":
        exit_code = 1
    if "preflight" in results and results["preflight"].get("status") != "PASS":
        exit_code = 1
    if "recall" in results and results["recall"].get("status") != "PASS":
        exit_code = 1
    if "query_lesson" in results and results["query_lesson"].get("status") != "PASS":
        exit_code = 1
    if "query_tasks" in results and results["query_tasks"].get("status") != "PASS":
        exit_code = 1
    if "tbd_ledger" in results and results["tbd_ledger"].get("status") != "PASS":
        exit_code = 1
    if args.audit:
        audit_res = audit_memory(mem_root, verify_checkpoints=args.verify_checkpoints)
        results["audit"] = audit_res
        if audit_res["status"] != "PASS":
            exit_code = 1

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for key, val in results.items():
            if key == "memory_root":
                continue
            if key == "audit":
                status = val["status"]
                print(
                    f"[{status}] Memory Containment & Structure Audit | "
                    f"Projects: {val['projects_indexed']} | Files: {val['files_scanned']} | "
                    f"Violations: {val['violation_count']}"
                )
                for v in val["violations"]:
                    print(f"  [!] {v['code']} @ {v['file']}#L{v['line']}: {v['detail']}")
            elif key in ("query_section", "invariants", "recall", "query_lesson", "preflight") and isinstance(val, dict):
                if "header" in val:
                    print(val["header"])
                    if val.get("content"):
                        print(val["content"])
                else:
                    print(f"[{val.get('status', 'FAIL')}] {key} ({val.get('code', 'ERROR')}): {val.get('detail', '')}")
            elif key == "add_lesson" and isinstance(val, dict):
                if val.get("status") != "PASS":
                    print(f"[{val.get('status', 'FAIL')}] add_lesson ({val.get('code', 'ERROR')}): {val.get('detail', '')}")
                else:
                    print(
                        f"[{val.get('status', 'OK')}] Added {val.get('lesson_id')} to {val.get('lessons_file')} "
                        f"(subsystem_updated={val.get('subsystem_updated')})"
                    )
                    for adv in val.get("advisories", []):
                        print(f"  [~] [{adv['code']}] {adv['detail']}")
            elif key == "add_host_runtime_lesson" and isinstance(val, dict):
                if val.get("status") != "PASS":
                    print(f"[{val.get('status', 'FAIL')}] add_host_runtime_lesson ({val.get('code', 'ERROR')}): {val.get('detail', '')}")
                else:
                    print(
                        f"[{val.get('status', 'OK')}] Added {val.get('lesson_id')} to {val.get('target_file')} "
                        f"(tier={val.get('tier')})"
                    )
            elif key in ("add_playbook", "update_playbook") and isinstance(val, dict):
                if val.get("status") != "PASS":
                    print(f"[{val.get('status', 'FAIL')}] {key} ({val.get('code', 'ERROR')}): {val.get('detail', '')}")
                else:
                    print(
                        f"[{val.get('status', 'OK')}] {key}: {val.get('playbook_id')} in {val.get('playbooks_file')} "
                        f"(tier={val.get('tier')})"
                    )
                    for adv in val.get("advisories", []):
                        print(f"  [~] [{adv['code']}] {adv['detail']}")
            elif key == "save_handoff" and isinstance(val, dict):
                if val.get("status") != "PASS":
                    print(f"[{val.get('status', 'FAIL')}] save_handoff ({val.get('code', 'ERROR')}): {val.get('detail', '')}")
                else:
                    print(
                        f"[{val.get('status', 'OK')}] save_handoff: {val.get('hub_file')} "
                        f"(head={val.get('checkpoint_head_sha')}, words={val.get('handoff_word_count')}) | "
                        f"[LESSONS_LEARNED_CHECK] last_synced={val.get('lessons_last_synced')} "
                        f"(updated_today={val.get('lessons_updated_today')})"
                    )
            elif key == "query_tasks" and isinstance(val, dict):
                print(val["header"])
                if val.get("warning"):
                    print(f"  [WARN] {val['warning']}")
                for umb in val.get("umbrellas", []):
                    for sec in umb.get("sections", []):
                        h_ln_s = f" (#L{sec['heading_line']})" if sec.get("heading_line") else ""
                        print(f"\n[{sec['heading']}{h_ln_s}]")
                        entries = sec.get("open_task_entries") or [{"line": None, "text": x} for x in sec.get("open_tasks", [])]
                        for ent_item in entries:
                            ln_p = f"(#L{ent_item['line']}) " if ent_item.get("line") else ""
                            print(f"  - [ ] {ln_p}{ent_item['text']}")
            elif key == "tbd_ledger" and isinstance(val, dict):
                print(val["header"])
                if val.get("warning"):
                    print(f"  [WARN] {val['warning']}")
                for proj_entry in val.get("projects", []):
                    print(
                        f"\n• {proj_entry['hub_file']} "
                        f"(entity={proj_entry['entity']}, head={proj_entry['repo_head_sha']}, "
                        f"open_tbd_count={proj_entry['open_tbd_count']})"
                    )
                    for item in proj_entry.get("items", []):
                        print(f"  {item}")
            elif key == "kickstart" and isinstance(val, dict):
                print(
                    f"[KICKSTART: {val['status']}] Project: {val['project']} "
                    f"(entity: {val['entity']} | compartment: {val['compartment']})"
                )
                print(
                    f"  Checkpoint HEAD: {val['checkpoint_head_sha']} (Live: {val['live_head_sha']}) | "
                    f"Checkpoint Tree: {val['checkpoint_tree_hash']} (Live: {val['live_tree_hash']}) | "
                    f"Live Worktree: {val['live_worktree']}"
                )
                if val["drift_reasons"]:
                    print(f"  [!] REPO DRIFT DETECTED SINCE CHECKPOINT: {', '.join(val['drift_reasons'])}")
                if val.get("live_repo_files"):
                    print(f"  Live Repo Files (AUTO-TREE synced): {', '.join(val['live_repo_files'])}")
                if val.get("version_log_files"):
                    print(f"  Version_Logs Notes: {', '.join(val['version_log_files'])}")
                print("--- SESSION-HANDOFF ---")
                print(val["session_handoff"])
                print("-----------------------")
                if val.get("tier0_pinned_laws") and "preflight" not in results:
                    print(f"--- TIER0 PINNED PROJECT LAWS ({len(val['tier0_pinned_laws'])} Active) ---")
                    for t0_law in val["tier0_pinned_laws"]:
                        print(f"  • [{t0_law['id']}] ({t0_law['location']}): {t0_law['capsule_1line']}")
                    print("-------------------------------------------")
                if val.get("subsystem_invariants") and "preflight" not in results:
                    print(
                        f"--- SUBSYSTEM REBUILD & INVARIANT MATRIX "
                        f"(lessons={val.get('lessons_count', 0)}, synced={val.get('lessons_last_synced', 'unknown')}) ---"
                    )
                    print(val["subsystem_invariants"])
                    print("------------------------------------------------")
                if val.get("ledger_memory_line") and "preflight" not in results and "recall" not in results:
                    print(val["ledger_memory_line"])
            elif isinstance(val, dict):
                print(f"[{val.get('status', 'OK')}] {key}: {json.dumps(val)}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
