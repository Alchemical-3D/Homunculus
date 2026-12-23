"""Source provenance inspection, quarantine zone stripping, git dirty checks, and file collection."""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
from typing import Dict, List, Optional, Set, Tuple

from homunculus.claims.constants import (
    AI_PROVENANCE_RE,
    AUTO_TREE_ROLLUP_COUNT_RE,
    AUTO_TREE_ZONE_RE,
    BACKTICKED_OR_RAW_TBD_RE,
    BULK_EXCLUDE_DIRS,
    DERIVATIVE_RENDER_EXTENSIONS,
    EXEMPT_PROVENANCE_FRONTMATTER_RE,
    FIRST_PRINCIPLES_THEORY_BLOCK_RE,
    HEADING_LEVEL_RE,
    HOM_ROOT,
    INERT_META_TBD_RE,
    PLACEHOLDER_STUB_RE,
    QUARANTINE_HEADING_RE,
    QUARANTINE_HTML_BLOCK_RE,
    SESSION_HANDOFF_BLOCK_RE,
    TBD_MARKER_RE,
    TEXT_EXTENSIONS,
    VRF_RECEIPT_RE,
    is_markdown_path,
)
from homunculus.text_utils import parse_frontmatter_full


def compute_line_zones(
    lines: List[str], *, is_markdown: bool
) -> Tuple[Optional[Tuple[int, int]], List[Tuple[int, int, str]]]:
    """Compute `(frontmatter_range, quarantined_ranges)` for a split source document."""
    frontmatter_range: Optional[Tuple[int, int]] = None
    if lines and lines[0].strip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                frontmatter_range = (1, idx + 1)
                break

    quarantined_ranges: List[Tuple[int, int, str]] = []
    q_start: Optional[int] = None
    q_lvl: Optional[int] = None
    q_title: str = ""
    marker_start: Optional[int] = None
    marker_title: str = ""
    for idx, ln in enumerate(lines):
        line_no = idx + 1
        s_ln = ln.strip()
        if re.search(
            r"<!--\s*(?:QUARANTINE-ZONE|SESSION-HANDOFF|FIRST-PRINCIPLES-THEORY):START\s*-->",
            s_ln,
            re.IGNORECASE,
        ):
            marker_start = line_no
            if "SESSION-HANDOFF" in s_ln.upper():
                marker_title = "SESSION-HANDOFF"
            elif "FIRST-PRINCIPLES-THEORY" in s_ln.upper():
                marker_title = "FIRST-PRINCIPLES-THEORY"
            else:
                marker_title = "QUARANTINE-ZONE"
        if marker_start is not None and re.search(
            r"<!--\s*(?:QUARANTINE-ZONE|SESSION-HANDOFF|FIRST-PRINCIPLES-THEORY):END\s*-->",
            s_ln,
            re.IGNORECASE,
        ):
            quarantined_ranges.append((marker_start, line_no, marker_title))
            marker_start = None
            marker_title = ""
        if is_markdown:
            hm = HEADING_LEVEL_RE.match(s_ln)
            if hm:
                lvl = len(hm.group(1))
                if q_lvl is not None and lvl <= q_lvl and q_start is not None:
                    quarantined_ranges.append((q_start, line_no - 1, q_title))
                    q_start = None
                    q_lvl = None
                    q_title = ""
                if QUARANTINE_HEADING_RE.match(s_ln):
                    q_start = line_no
                    q_lvl = lvl
                    q_title = s_ln
    if q_start is not None:
        quarantined_ranges.append((q_start, len(lines), q_title))
    return frontmatter_range, quarantined_ranges


def _safe_getcwd() -> str:
    try:
        return os.getcwd()
    except OSError:
        return ""

def normalize_source_relpath(fp: str) -> str:
    cwd_str = _safe_getcwd()
    if os.path.isabs(fp):
        abs_fp = os.path.abspath(fp)
    elif cwd_str:
        abs_fp = os.path.normpath(os.path.join(cwd_str, fp))
    else:
        abs_fp = os.path.normpath(fp)
    for base in (
        HOM_ROOT,
        os.path.dirname(HOM_ROOT),
        cwd_str,
        os.path.expanduser("~"),
    ):
        if base and abs_fp == base:
            return os.path.basename(abs_fp)
        if base and abs_fp.startswith(base + os.sep):
            return os.path.relpath(abs_fp, base)
    return os.path.basename(abs_fp)

def _blank_preserving_newlines(match: re.Match) -> str:
    return "".join("\n" if ch == "\n" else " " for ch in match.group(0))

def quarantine_unverified_source_zones(text: str, *, is_markdown: bool = True) -> str:
    """
    Strip inline `[TBD: ...]` / `[UNVERIFIED ...]` spans, strip synthetic asset-count
    rollup badges inside `<!-- BEGIN AUTO-TREE -->` blocks (while preserving real file
    and folder names), and quarantine Markdown sections explicitly dedicated to
    Open [TBD] / [CONFLICT] / Unverified ledgers so unverified figures or directory
    file counts never whitelist engineering spec numbers during `--sources` indexing.

    Markdown `#` heading quarantine is restricted to Markdown files (`is_markdown=True`)
    so `# ... legacy` / `# ... deprecated` comments in Python, shell, YAML, or config
    sources never quarantine the remainder of a code file.
    """
    text = QUARANTINE_HTML_BLOCK_RE.sub(_blank_preserving_newlines, text)
    text = SESSION_HANDOFF_BLOCK_RE.sub(_blank_preserving_newlines, text)
    text = FIRST_PRINCIPLES_THEORY_BLOCK_RE.sub(_blank_preserving_newlines, text)
    norm_text = text.replace("\r\n", "\n")
    norm_text = AUTO_TREE_ZONE_RE.sub(
        lambda m: m.group(1) + AUTO_TREE_ROLLUP_COUNT_RE.sub(" ", m.group(2)) + m.group(3),
        norm_text,
    )
    kept_lines: List[str] = []
    quarantine_level: Optional[int] = None
    for raw_ln in norm_text.split("\n"):
        if is_markdown:
            hm = HEADING_LEVEL_RE.match(raw_ln.strip())
            if hm:
                lvl = len(hm.group(1))
                if quarantine_level is not None and lvl <= quarantine_level:
                    quarantine_level = None
                if QUARANTINE_HEADING_RE.match(raw_ln.strip()):
                    quarantine_level = lvl
                    continue
            if quarantine_level is not None:
                continue
        if re.match(r"^\s*[-*]\s*\*\*Historical Context \(Inert Origin\):\*\*", raw_ln, re.IGNORECASE):
            kept_lines.append("")
            continue
        kept_lines.append(BACKTICKED_OR_RAW_TBD_RE.sub(" ", raw_ln))
    return "\n".join(kept_lines)

class GitWorktreeCache:
    """Caches git rev-parse and git status --porcelain once per repository root."""
    def __init__(self) -> None:
        self.dir_to_repo: Dict[str, Optional[str]] = {}
        self.repo_statuses: Dict[str, Dict[str, str]] = {}
        self.repo_errors: Dict[str, str] = {}

    def _find_repo_root(self, pdir: str) -> Optional[str]:
        cur = os.path.realpath(pdir)
        traversed: List[str] = []
        repo_root: Optional[str] = None
        while cur and cur != os.path.dirname(cur):
            if cur in self.dir_to_repo:
                repo_root = self.dir_to_repo[cur]
                break
            if os.path.exists(os.path.join(cur, ".git")):
                repo_root = cur
                break
            traversed.append(cur)
            cur = os.path.dirname(cur)

        if repo_root is None and cur not in self.dir_to_repo:
            try:
                proc = subprocess.run(
                    ["git", "-C", pdir, "rev-parse", "--show-toplevel"],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                    timeout=2.0,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    repo_root = os.path.realpath(proc.stdout.strip())
            except Exception:
                repo_root = None

        self.dir_to_repo[pdir] = repo_root
        for d in traversed:
            self.dir_to_repo[d] = repo_root
        return repo_root

    def get_status_code(self, abs_fp: str) -> Optional[str]:
        real_fp = os.path.realpath(abs_fp)
        pdir = os.path.dirname(real_fp) or "."
        repo_root = self._find_repo_root(pdir)
        if not repo_root:
            return None

        if repo_root not in self.repo_statuses:
            status_map: Dict[str, str] = {}
            try:
                proc = subprocess.run(
                    ["git", "--no-optional-locks", "-C", repo_root, "status", "--porcelain", "-uall"],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                    timeout=5.0,
                )
                if proc.returncode == 0:
                    for line in proc.stdout.splitlines():
                        if len(line) >= 4:
                            code = line[:2].strip()
                            rel = line[3:].strip()
                            if rel.startswith('"') and rel.endswith('"'):
                                rel = rel[1:-1]
                            if " -> " in rel:
                                rel = rel.split(" -> ")[1].strip()
                                if rel.startswith('"') and rel.endswith('"'):
                                    rel = rel[1:-1]
                            full_path = os.path.realpath(os.path.join(repo_root, rel))
                            status_map[full_path] = code
                else:
                    self.repo_errors[repo_root] = "GIT_STATUS_ERROR"
            except Exception:
                self.repo_errors[repo_root] = "GIT_STATUS_ERROR"
            self.repo_statuses[repo_root] = status_map

        if repo_root in self.repo_errors:
            return self.repo_errors[repo_root]
        return self.repo_statuses[repo_root].get(real_fp)

def inspect_source_provenance(fp: str, text: str, git_cache: Optional[GitWorktreeCache] = None) -> List[str]:
    """
    Detect suspect or mixed-provenance signals on a candidate `--sources` file:
      - DIRTY_GIT_WORKTREE: uncommitted or untracked changes inside a Git repo
      - AI_AUTHORED_UNRECEIPTED: AI-authored/assisted marker without a valid, verifiable VRF receipt
      - CONTAINS_OPEN_TBD: source file itself contains unresolved [TBD]/[UNVERIFIED]
      - PLACEHOLDER_STUB_SOURCE: source explicitly marks itself as a placeholder stub
    Governing standards (`type: standard`) and deterministic manifests (`type: hardware-manifest`)
    are exempt from AI/TBD prose triggers.
    """
    reasons: List[str] = []
    abs_fp = os.path.abspath(fp)
    parent_dir = os.path.dirname(abs_fp) or "."

    code = git_cache.get_status_code(abs_fp) if git_cache else None
    if code is None and git_cache is None:
        try:
            proc = subprocess.run(
                ["git", "-C", parent_dir, "status", "--porcelain", "--", abs_fp],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=2.0,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                code = proc.stdout.strip().split()[0]
            elif proc.returncode != 0 and os.path.exists(os.path.join(parent_dir, ".git")):
                code = "GIT_STATUS_ERROR"
        except Exception:
            code = "GIT_STATUS_ERROR"
    if code:
        reasons.append(f"DIRTY_GIT_WORKTREE({code})")

    if os.path.splitext(abs_fp)[1].lower() == ".md" and text.lstrip("\ufeff").startswith("---"):
        fm_prov, _, _ = parse_frontmatter_full(text[:4096].lstrip("\ufeff"), coerce_bools=True)
        if _has_non_authoritative_frontmatter_fields(fm_prov):
            reasons.append("NON_AUTHORITATIVE_EXTERNAL_SOURCE")

    is_exempt_spec = bool(EXEMPT_PROVENANCE_FRONTMATTER_RE.search(text[:500])) or (
        os.path.basename(abs_fp) == "SKILL.md"
    )
    if not is_exempt_spec:
        if PLACEHOLDER_STUB_RE.search(text):
            reasons.append("PLACEHOLDER_STUB_SOURCE")
        has_ai_prov = bool(AI_PROVENANCE_RE.search(text))
        vrf_m = VRF_RECEIPT_RE.search(text)
        m_src_hashes = re.search(r"Source Hashes:\s*([^\n]+)", text) if vrf_m else None
        if has_ai_prov or (vrf_m and m_src_hashes):
            if not vrf_m or not m_src_hashes:
                reasons.append("AI_AUTHORED_UNRECEIPTED")
            else:
                claimed_token = vrf_m.group(0).upper()
                hash_entries = re.findall(r"([A-Za-z0-9_./-]+)\(([0-9a-f]{10})\)", m_src_hashes.group(1))
                if not hash_entries:
                    if has_ai_prov:
                        reasons.append("AI_AUTHORED_UNRECEIPTED")
                else:
                    seed = "|".join(f"{normalize_source_relpath(fn)}:{h}" for fn, h in sorted(hash_entries))
                    computed = "VRF-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:12].upper()
                    seed_legacy = "|".join(f"{os.path.basename(fn)}:{h}" for fn, h in sorted(hash_entries))
                    computed_legacy = "VRF-" + hashlib.sha256(seed_legacy.encode("utf-8")).hexdigest()[:12].upper()
                    if claimed_token != computed and claimed_token != computed_legacy:
                        reasons.append("FORGED_VRF_RECEIPT (forged or mismatched VRF receipt)")
                    else:
                        for fn, h in hash_entries:
                            mem_root = os.environ.get(
                                "HOMUNCULUS_MEMORY_ROOT",
                                os.path.join(HOM_ROOT, "memory"),
                            )
                            cwd_dir = _safe_getcwd()
                            cand_paths = [
                                os.path.join(parent_dir, fn),
                                os.path.join(mem_root, fn),
                                os.path.join(HOM_ROOT, fn),
                                os.path.join(cwd_dir, fn) if cwd_dir else "",
                                fn if os.path.isabs(fn) else "",
                            ]
                            resolved = next((cp for cp in cand_paths if cp and os.path.isfile(cp)), None)
                            if resolved:
                                with open(resolved, "rb") as f_res:
                                    actual_h = hashlib.sha256(f_res.read()).hexdigest()[:10]
                                if actual_h != h:
                                    reasons.append(f"FORGED_VRF_RECEIPT (hash mismatch for {fn}: claimed {h} != actual {actual_h})")
                                    break
                            elif os.path.isabs(fn) or "/" in fn:
                                reasons.append(f"AI_AUTHORED_UNRECEIPTED (referenced source file '{fn}' not found)")
                                break
        if TBD_MARKER_RE.search(text):
            prov_lines = text.splitlines()
            fm_r, q_rs = compute_line_zones(prov_lines, is_markdown=is_markdown_path(abs_fp))
            has_active_tbd = False
            for p_idx, p_ln in enumerate(prov_lines, start=1):
                if fm_r and fm_r[0] <= p_idx <= fm_r[1]:
                    continue
                if any(qs <= p_idx <= qe for qs, qe, _ in q_rs):
                    continue
                for m_ptbd in TBD_MARKER_RE.finditer(p_ln):
                    if not INERT_META_TBD_RE.match(m_ptbd.group(0).strip()):
                        has_active_tbd = True
                        break
                if has_active_tbd:
                    break
            if has_active_tbd:
                reasons.append("CONTAINS_OPEN_TBD")

    return reasons

def _is_sibling_derivative_of_target(
    candidate_rp: str,
    target_rp: Optional[str],
    target_dir_stem: Optional[Tuple[str, str]],
) -> bool:
    if not target_rp or not target_dir_stem:
        return False
    cand_dir = os.path.dirname(candidate_rp)
    cand_stem, cand_ext = os.path.splitext(os.path.basename(candidate_rp))
    if cand_ext.lower() not in DERIVATIVE_RENDER_EXTENSIONS:
        return False
    t_dir, t_stem = target_dir_stem
    c_low = cand_stem.lower()
    return cand_dir == t_dir and (c_low == t_stem or c_low == f"{t_stem}_card")

def _has_non_authoritative_frontmatter_fields(fm: Dict[str, object]) -> bool:
    if not fm:
        return False
    auth_val = fm.get("authoritative")
    if auth_val is False or str(auth_val or "").strip().lower() == "false":
        return True
    if str(fm.get("status", "")).strip().upper() == "NON_AUTHORITATIVE_REFERENCE":
        return True
    if str(fm.get("epistemic_tag", "")).strip().upper() == "EXTERNAL":
        return True
    ext_flag = fm.get("external")
    if ext_flag is True or str(ext_flag or "").strip().lower() == "true":
        return True
    ext_ref = str(fm.get("external_references", "")).strip()
    if ext_ref and ext_ref.lower() not in ("[]", "none", "null", "false", "0"):
        return True
    return False

def _is_non_authoritative_md_source(fp: str) -> bool:
    """Return True if a Markdown file's frontmatter declares `authoritative: false`, `epistemic_tag: EXTERNAL`, or non-empty `external_references`."""
    if os.path.splitext(fp)[1].lower() != ".md" or not os.path.isfile(fp):
        return False
    try:
        with open(fp, "rb") as fh:
            head = fh.read(4096).decode("utf-8", errors="ignore")
        if not head.lstrip("\ufeff").startswith("---"):
            return False
        fm, _, _ = parse_frontmatter_full(head.lstrip("\ufeff"), coerce_bools=True)
        return _has_non_authoritative_frontmatter_fields(fm)
    except OSError:
        return False

def _is_v2_vault_memory_note(fp: str) -> bool:
    """Return True if `fp` is a non-authoritative v2 vault memory or handoff note."""
    if os.path.splitext(fp)[1].lower() != ".md":
        return False
    abs_fp = os.path.abspath(fp)
    parent = os.path.dirname(abs_fp)
    parent_low = os.path.basename(parent).lower()
    if parent_low in ("memories", "handoffs"):
        proj_dir = os.path.dirname(parent)
        if os.path.isfile(os.path.join(proj_dir, "_project.md")):
            return True
    elif parent_low == "global":
        vault_root = os.path.dirname(parent)
        if os.path.isdir(os.path.join(vault_root, "projects")) and os.path.isfile(abs_fp):
            try:
                with open(abs_fp, "rb") as fh:
                    head = fh.read(512).decode("utf-8", errors="ignore")
                if re.search(r"^id:\s*['\"]?MEM-[0-9a-fA-F]{6,}['\"]?\b", head, re.MULTILINE):
                    return True
            except OSError:
                return False
    return False


def _is_lessons_learned_source(fp: str) -> bool:
    """Return True if the file is a Lessons Learned ledger (`*_Lessons_*.md`), v2 vault memory/handoff note, `Host_Runtime/`, `Pages/`, `Quarantine/`, or `study_briefs/`."""
    bname_low = os.path.basename(fp).lower()
    parts_low = [seg.lower() for seg in os.path.abspath(fp).split(os.sep)]
    if (
        "quarantine" in parts_low
        or "study_briefs" in parts_low
        or "problem_solve" in parts_low
        or "addon_staging" in parts_low
        or "host_runtime" in parts_low
        or "pages" in parts_low
    ):
        return True
    if _is_v2_vault_memory_note(fp):
        return True
    if (
        bname_low.endswith("_lessons_learned.md")
        or bname_low.endswith("_lessons_archive.md")
        or "_lessons_vol_" in bname_low
        or "_lessons_archive_vol_" in bname_low
        or "engineering_principles_vol_" in bname_low
        or "engineering_principles_archive_vol_" in bname_low
        or bname_low.startswith("host_runtime")
        or bname_low.endswith("_playbooks.md")
        or bname_low in (
            "lessons_learned_template.md",
            "project_playbooks.md",
            "engineering_principles.md",
            "engineering_principles_archive.md",
        )
    ):
        return True
    return False

_BLOCKED_PROVENANCE_SEGMENTS: frozenset[str] = frozenset(
    {"quarantine", "study_briefs", "addon_staging", "version_logs", "principles", "host_runtime", "pages"}
)

def _is_memory_projects_dir(sd: str) -> bool:
    """Return True when `sd` is `<memory_root>/Projects/<Project>` or v2 `<memory_root>/projects/<Project>` rather than a user repo under `~/Projects`."""
    abs_sd = os.path.abspath(sd)
    parent = os.path.dirname(abs_sd)
    if os.path.basename(parent).lower() != "projects":
        return False
    mem_root = os.path.dirname(parent)
    return (
        os.path.isfile(os.path.join(abs_sd, "_project.md"))
        or (
            os.path.isdir(os.path.join(mem_root, "Directory"))
            and os.path.isdir(os.path.join(mem_root, "Tasks"))
        )
        or os.path.isfile(os.path.join(abs_sd, f"{os.path.basename(abs_sd)}_Lessons_Learned.md"))
    )

def is_allowed_provenance_fs_candidate(
    cand_path: str,
    sd: str,
    use_parent_dir: bool,
    idx: "SourceIndex",
    *,
    expect_dir: bool = False,
) -> bool:
    """Allow fallback filesystem provenance only for indexed or primary-repo paths, blocking unindexed memory files."""
    exists_ok = os.path.isdir(cand_path) if expect_dir else os.path.exists(cand_path)
    if not exists_ok:
        return False
    abs_cand = os.path.abspath(cand_path)
    abs_cand_low = abs_cand.lower()
    if not expect_dir and abs_cand_low in idx.file_infos:
        return True
    rp_parts_low = [seg.lower() for seg in os.path.realpath(abs_cand).split(os.sep) if seg]
    if any(seg in _BLOCKED_PROVENANCE_SEGMENTS for seg in rp_parts_low):
        return False
    if os.path.isfile(abs_cand) and (
        _is_lessons_learned_source(abs_cand) or _is_non_authoritative_md_source(abs_cand)
    ):
        return False
    sd_parent_low = os.path.basename(os.path.dirname(os.path.abspath(sd))).lower()
    if use_parent_dir and sd_parent_low == "projects":
        return False
    if _is_memory_projects_dir(sd):
        return False
    return True

def collect_source_files(
    paths: List[str],
    target_path: Optional[str] = None,
    excluded_nonauth_out: Optional[List[str]] = None,
) -> Tuple[List[str], List[str], List[str]]:
    collected: List[str] = []
    excluded_circular: List[str] = []
    excluded_lessons: List[str] = []
    seen: Set[str] = set()
    target_rp: Optional[str] = None
    target_dir_stem: Optional[Tuple[str, str]] = None
    if target_path and target_path != "-" and os.path.exists(target_path):
        target_rp = os.path.realpath(target_path)
        target_dir_stem = (
            os.path.dirname(target_rp),
            os.path.splitext(os.path.basename(target_rp))[0].lower(),
        )

    explicit_dirs = {os.path.realpath(p) for p in paths if os.path.isdir(p)}

    for p in paths:
        if not os.path.exists(p):
            raise FileNotFoundError(f"Authoritative source path does not exist: {p}")
        if os.path.isfile(p):
            rp = os.path.realpath(p)
            rp_parts_low = [seg.lower() for seg in rp.split(os.sep)]
            if "quarantine" in rp_parts_low:
                raise ValueError(
                    f"QUARANTINE_SOURCE_REJECTED: Source file '{p}' resides inside a Quarantine/ "
                    f"directory and cannot be used as authoritative ground truth."
                )
            if "study_briefs" in rp_parts_low:
                raise ValueError(
                    f"STUDY_BRIEF_SOURCE_REJECTED: Source file '{p}' resides inside an unpromoted study_briefs/ "
                    f"directory and cannot be used as authoritative ground truth until promoted to memory/."
                )
            if "problem_solve" in rp_parts_low:
                raise ValueError(
                    f"PROBLEM_SOLVE_SOURCE_REJECTED: Source file '{p}' resides inside a quarantined problem_solve/ "
                    f"workspace and cannot be used as authoritative ground truth until harvested into memory/."
                )
            if "addon_staging" in rp_parts_low:
                raise ValueError(
                    f"ADDON_STAGING_SOURCE_REJECTED: Source file '{p}' resides inside an unpromoted addon_staging/ "
                    f"directory and cannot be used as authoritative ground truth until promoted into the vault."
                )
            if target_rp and (
                rp == target_rp
                or _is_sibling_derivative_of_target(rp, target_rp, target_dir_stem)
            ):
                raise ValueError(
                    f"Self-referential circular validation blocked: --target '{target_path}' cannot validate against '{p}'."
                )
            if _is_lessons_learned_source(p):
                excluded_lessons.append(p)
                continue
            if _is_non_authoritative_md_source(p):
                if excluded_nonauth_out is not None:
                    excluded_nonauth_out.append(p)
                continue
            if rp not in seen:
                seen.add(rp)
                collected.append(p)
        elif os.path.isdir(p):
            rp_dir = os.path.realpath(p)
            rp_dir_parts_low = [seg.lower() for seg in rp_dir.split(os.sep)]
            if "quarantine" in rp_dir_parts_low:
                raise ValueError(
                    f"QUARANTINE_SOURCE_REJECTED: Source directory '{p}' resides inside a Quarantine/ "
                    f"directory and cannot be used as authoritative ground truth."
                )
            if "study_briefs" in rp_dir_parts_low:
                raise ValueError(
                    f"STUDY_BRIEF_SOURCE_REJECTED: Source directory '{p}' resides inside an unpromoted study_briefs/ "
                    f"directory and cannot be used as authoritative ground truth until promoted to memory/."
                )
            if "addon_staging" in rp_dir_parts_low:
                raise ValueError(
                    f"ADDON_STAGING_SOURCE_REJECTED: Source directory '{p}' resides inside an unpromoted addon_staging/ "
                    f"directory and cannot be used as authoritative ground truth until promoted into the vault."
                )
            for root, dirs, files in os.walk(p):
                kept_dirs = []
                for d in dirs:
                    if d.startswith(".") or d == "__pycache__":
                        continue
                    if d in BULK_EXCLUDE_DIRS:
                        subpath = os.path.realpath(os.path.join(root, d))
                        if subpath not in explicit_dirs and not any(exp.startswith(subpath + os.sep) for exp in explicit_dirs):
                            continue
                    kept_dirs.append(d)
                dirs[:] = sorted(kept_dirs)
                for fn in sorted(files):
                    ext = os.path.splitext(fn)[1].lower()
                    if ext in TEXT_EXTENSIONS or fn in ("LICENSE", "CNAME"):
                        fp = os.path.join(root, fn)
                        rp = os.path.realpath(fp)
                        if target_rp and (
                            rp == target_rp
                            or _is_sibling_derivative_of_target(rp, target_rp, target_dir_stem)
                        ):
                            excluded_circular.append(fp)
                            continue
                        if _is_lessons_learned_source(fp):
                            excluded_lessons.append(fp)
                            continue
                        if _is_non_authoritative_md_source(fp):
                            if excluded_nonauth_out is not None:
                                excluded_nonauth_out.append(fp)
                            continue
                        if rp not in seen:
                            seen.add(rp)
                            collected.append(fp)
    return collected, excluded_circular, excluded_lessons
