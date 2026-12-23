"""Authoritative source indexing, entity detection, PNG IHDR reading, and pure-JSON cache."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import struct
import subprocess
import tempfile
from typing import Dict, List, Optional, Set, Tuple, Union

from homunculus.claims.constants import (
    ALL_COUNTED_NOUN_STEM_RE,
    BULK_EXCLUDE_DIRS,
    CODE_SOURCE_EXTENSIONS,
    COMPILED_QUALIFIER_GROUPS,
    DATE_SHA_MASK_RE,
    DESIGNATOR_RE,
    DIGIT_RE,
    ENTITY_ALIASES,
    GENERIC_ENTITY_PREFIXES,
    GENERIC_NON_ENTITY_SEGMENTS,
    HEADING_LEVEL_RE,
    METRIC_FASTENER_RE,
    QUALIFIER_QUICK_RE,
    RANGE_NUM_UNIT_RE,
    SHORE_RE,
    SINGLE_NUM_UNIT_RE,
    SPELLED_NUM_UNIT_RE,
    SPELLED_QUICK_RE,
    UNIT_ALIASES,
    WARNING_ACK_RE,
    WARNING_CONTEXT_RE,
    WORD_NUMBERS,
    canonicalize_entity_token,
    canonicalize_unit,
    is_markdown_path,
    json_key_to_canonical_unit,
    normalize_counted_noun,
    normalize_designator,
    normalize_fastener,
    parse_num,
)
from homunculus.claims.provenance import (
    GitWorktreeCache,
    compute_line_zones,
    inspect_source_provenance,
    normalize_source_relpath,
    quarantine_unverified_source_zones,
)


_COMMA_THOUSANDS_RE = re.compile(r"(?<=\d),(?=\d{3}(?:,\d{3})*(?!\d))")


def _is_ascii_lower_alnum(ch: str) -> bool:
    return ("a" <= ch <= "z") or ("0" <= ch <= "9")


def _has_bounded_alnum_token(blob: str, needle: str) -> bool:
    """Exact C-speed equivalent of `bool(re.search(rf'(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])', blob))`."""
    if not needle or not blob:
        return False
    nlen = len(needle)
    blen = len(blob)
    pos = blob.find(needle)
    while pos != -1:
        left_ok = pos == 0 or not _is_ascii_lower_alnum(blob[pos - 1])
        end = pos + nlen
        right_ok = end == blen or not _is_ascii_lower_alnum(blob[end])
        if left_ok and right_ok:
            return True
        pos = blob.find(needle, pos + 1)
    return False


class SourceFileInfo:
    def __init__(self, fp: str, text: str, h10: str) -> None:
        self.fp = fp
        self.abs_fp = os.path.abspath(fp)
        self.is_markdown = is_markdown_path(fp)
        self.h10 = h10
        self.lines = text.splitlines()
        self.line_count = max(1, len(self.lines))
        self.frontmatter_range, self.quarantined_ranges = compute_line_zones(
            self.lines, is_markdown=self.is_markdown
        )

        self.customer_entity = ""
        self.raw_customer_token = ""
        m_cust = re.search(
            r"^\s*['\"]?entity['\"]?\s*:\s*['\"\[]?([A-Za-z0-9_-]+)['\"\]]?",
            text[:500],
            re.IGNORECASE | re.MULTILINE,
        )
        if m_cust:
            raw_c = m_cust.group(1).lower().replace("-", "_")
            if raw_c not in ("default_entity", "my_organization", "shared", "none", "unset"):
                self.raw_customer_token = raw_c
                self.customer_entity = canonicalize_entity_token(raw_c)

        self.entity = self._detect_entity(text)

    def check_warning_context(self, start_line: int, end_line: int, claiming_text: str) -> Optional[str]:
        ext = os.path.splitext(self.abs_fp)[1].lower()
        is_code = ext in CODE_SOURCE_EXTENSIONS
        c_st = max(1, start_line - 5)
        c_en = min(self.line_count, end_line + 5)
        # Clamp upward expansion at Markdown section headings or distinct GitHub alert block boundaries
        for up_idx in range(start_line - 1, c_st - 2, -1):
            if 0 <= up_idx < self.line_count:
                s_up = self.lines[up_idx].strip()
                if up_idx < start_line - 1 and HEADING_LEVEL_RE.match(s_up):
                    c_st = up_idx + 2
                    break
                if re.match(r"^>\s*\[!(?:NOTE|TIP|IMPORTANT)\]", s_up, re.IGNORECASE):
                    c_st = up_idx + 1
                    break
                if (
                    up_idx < start_line - 1
                    and not s_up
                    and 0 <= start_line - 1 < self.line_count
                    and self.lines[start_line - 1].lstrip().startswith(">")
                ):
                    c_st = up_idx + 2
                    break
        # Clamp downward expansion at the next Markdown section heading or distinct GitHub alert block
        for dn_idx in range(end_line, c_en):
            if 0 <= dn_idx < self.line_count:
                s_dn = self.lines[dn_idx].strip()
                if HEADING_LEVEL_RE.match(s_dn) or re.match(
                    r"^>\s*\[!(?:NOTE|TIP|IMPORTANT|WARNING|CAUTION|DANGER)\]", s_dn, re.IGNORECASE
                ):
                    c_en = dn_idx
                    break
                if (
                    not s_dn
                    and 0 <= end_line - 1 < self.line_count
                    and self.lines[end_line - 1].lstrip().startswith(">")
                ):
                    c_en = dn_idx
                    break
        cited_in_blockquote = any(
            0 <= i < self.line_count and self.lines[i].lstrip().startswith(">")
            for i in range(start_line - 1, min(self.line_count, end_line))
        )
        for idx in range(c_st - 1, c_en):
            ln = self.lines[idx]
            if not cited_in_blockquote and not (start_line - 1 <= idx < end_line) and ln.lstrip().startswith(">"):
                continue
            if is_code:
                # In executable source code, inspect only comment annotations so regex/identifier literals don't false-trigger
                m_cmt = re.search(r"(?:#|//|/\*)(.*)$", ln)
                if not m_cmt:
                    continue
                ln = m_cmt.group(1)
            wm = WARNING_CONTEXT_RE.search(ln)
            if wm:
                if not WARNING_ACK_RE.search(claiming_text):
                    return f"Source line {idx + 1} contains warning/prohibition context ('{wm.group(0).strip()}') without citation acknowledging hazard/negation"
        return None

    def _detect_entity(self, text: str) -> str:
        bname = os.path.basename(self.abs_fp).lower()
        path_parts = [seg for seg in self.abs_fp.lower().split(os.sep) if seg]
        if (
            "fastener" in bname
            or "style" in bname
            or "standard" in bname
            or "standards_and_specs" in path_parts
            or "templates" in path_parts
            or "engineering_logs" in path_parts
            or "visuals" in path_parts
            or "tasks" in path_parts
            or "directory" in path_parts
        ):
            return "*"
        if re.search(
            r"^type:\s*['\"]?(?:standard|moc-hub|task-umbrella|task-landing-pad|engineering-log|architecture-diagram|command-reference|entity-directory|decision-router)\b",
            text[:500],
            re.IGNORECASE | re.MULTILINE,
        ):
            return "*"
        m_proj = re.search(
            r"^\s*['\"]?(?:project|parent_note)['\"]?\s*:\s*['\"\[]?([A-Za-z0-9_-]+)['\"\]]?",
            text[:500],
            re.IGNORECASE | re.MULTILINE,
        )
        if m_proj:
            raw_p = m_proj.group(1).lower().replace("-", "_")
            return canonicalize_entity_token(raw_p)
        m_ent = re.search(
            r"^\s*['\"]?entity['\"]?\s*:\s*['\"\[]?([A-Za-z0-9_-]+)['\"\]]?",
            text[:500],
            re.IGNORECASE | re.MULTILINE,
        )
        if m_ent:
            raw_e = m_ent.group(1).lower().replace("-", "_")
            if raw_e not in ("default_entity", "my_organization", "shared", "none", "unset"):
                return canonicalize_entity_token(raw_e)
        for prefix in ("project_alpha", "project_beta", "client_a", "client_b"):
            if prefix in bname:
                return prefix
        # Inspect parent repository directory names from innermost folder outward
        for seg in reversed(path_parts[:-1]):
            if seg in ENTITY_ALIASES:
                return ENTITY_ALIASES[seg]
            for prefix in ("project_alpha", "project_beta", "client_a", "client_b"):
                if re.search(rf"(?:^|[_-]){prefix}(?:$|[_-])", seg):
                    return prefix
        # Walk from innermost parent directory outward so enclosing git repos
        # (e.g., /Projects/<Org>/<Repo>/.git) and leaf project folders win over outer org grouping folders.
        cur_d = os.path.dirname(self.abs_fp)
        prev_non_generic: Optional[str] = None
        while cur_d and cur_d != os.sep:
            d_base = os.path.basename(cur_d).lower().replace("-", "_")
            parent_d = os.path.dirname(cur_d)
            parent_base = os.path.basename(parent_d).lower().replace("-", "_") if parent_d and parent_d != cur_d else ""
            grandparent_d = os.path.dirname(parent_d) if parent_d and parent_d != cur_d else ""
            grandparent_base = (
                os.path.basename(grandparent_d).lower().replace("-", "_")
                if grandparent_d and grandparent_d != parent_d
                else ""
            )
            if d_base and not d_base.startswith(".") and d_base not in GENERIC_NON_ENTITY_SEGMENTS:
                if os.path.exists(os.path.join(cur_d, ".git")):
                    return canonicalize_entity_token(d_base)
                if re.match(
                    r"^(?:project_[a-z0-9_]+|proj_[a-z0-9_]+|repo_[a-z0-9_]+|[a-z0-9]+_(?:remote_air|toolhead|gantry|bowden|air|extruder|heater|sensor|controller|board|assembly|drybox|rig|module|router))$",
                    d_base,
                ):
                    return canonicalize_entity_token(d_base)
                if parent_base in ("projects", "repositories", "workspaces"):
                    if grandparent_base in ("memory", "homunculus_memory", "vault") or not prev_non_generic:
                        return canonicalize_entity_token(d_base)
                    has_repo_root_markers = any(
                        os.path.exists(os.path.join(cur_d, marker))
                        for marker in (
                            "README.md",
                            "pyproject.toml",
                            "package.json",
                            "Cargo.toml",
                            "Makefile",
                            "CMakeLists.txt",
                            ".homunculus.json",
                            "BOM.md",
                            "Assembly_Guide.md",
                        )
                    )
                    chosen = d_base if has_repo_root_markers else prev_non_generic
                    return canonicalize_entity_token(chosen)
                prev_non_generic = d_base
            if not parent_d or parent_d == cur_d:
                break
            cur_d = parent_d
        m_fn_ent = re.match(r"^([a-z0-9]+(?:_[a-z0-9]+)?)_(?:hardware|bom|spec|manifest|control)\.", bname)
        if m_fn_ent:
            cand_fn = m_fn_ent.group(1)
            if cand_fn not in GENERIC_NON_ENTITY_SEGMENTS:
                return canonicalize_entity_token(cand_fn)
        return "*"

def detect_entities_in_text(
    text: str,
    known_entities: Optional[Set[str]] = None,
    extra_aliases: Optional[Dict[str, str]] = None,
) -> Set[str]:
    t_low = text.lower()
    found: Set[str] = set()
    combined_aliases = dict(ENTITY_ALIASES)
    if extra_aliases:
        combined_aliases.update(extra_aliases)
    for alias, canonical in combined_aliases.items():
        alias_pat = re.escape(alias).replace(r"\_", r"[\s_-]+")
        if re.search(rf"(?<![a-z0-9]){alias_pat}(?![a-z0-9])", t_low):
            if known_entities and canonical not in known_entities and "*" not in known_entities:
                continue
            found.add(canonical)
    if known_entities:
        for ke in known_entities:
            if ke != "*":
                ke_pat = re.escape(ke).replace(r"\_", r"[\s_-]+")
                if re.search(rf"(?<![a-z0-9]){ke_pat}(?![a-z0-9])", t_low):
                    found.add(ke)
    return found

def _normalize_file_ref(ref: str) -> str:
    norm = (ref or "").strip().replace("\\", "/")
    if norm.lower().startswith("head:"):
        norm = norm[5:].strip()
    while norm.startswith("./"):
        norm = norm[2:]
    return norm.lower()

def _register_source_file_info(
    file_infos: Dict[str, "SourceFileInfo"],
    fp: str,
    info: "SourceFileInfo",
) -> None:
    bname_low = os.path.basename(fp).lower()
    abs_fp = os.path.abspath(fp)
    abs_fp_low = abs_fp.lower()
    abs_posix_low = abs_fp.replace("\\", "/").lower()
    file_infos[bname_low] = info
    file_infos[abs_fp_low] = info
    file_infos[abs_posix_low] = info
    parts = [p for p in abs_posix_low.split("/") if p and not (len(p) == 2 and p[1] == ":" and p[0].isalpha())]
    for k in range(2, min(len(parts), 12) + 1):
        file_infos["/".join(parts[-k:])] = info

class SourceIndex:
    def __init__(
        self,
        source_files: List[str],
        excluded_circular: Optional[List[str]] = None,
        excluded_lessons: Optional[List[str]] = None,
        excluded_nonauth: Optional[List[str]] = None,
        *,
        _skip_build: bool = False,
        _raw_bytes_by_fp: Optional[Dict[str, bytes]] = None,
    ) -> None:
        self.file_hashes: List[Tuple[str, str]] = []
        self.provenance_warnings: List[Dict[str, object]] = []
        self.excluded_circular: List[str] = excluded_circular or []
        self.excluded_lessons: List[str] = excluded_lessons or []
        self.excluded_nonauth: List[str] = excluded_nonauth or []
        self.file_infos: Dict[str, SourceFileInfo] = {}
        self.num_units: Set[Tuple[float, str]] = set()
        self.entity_num_units: Dict[str, Set[Tuple[float, str]]] = {}
        self.qualified_num_units: Set[Tuple[float, str, str]] = set()
        self.entity_qualified_num_units: Dict[str, Set[Tuple[float, str, str]]] = {}
        self.counted_entities: Set[Tuple[float, str]] = set()
        self.entity_counted_entities: Dict[str, Set[Tuple[float, str]]] = {}
        self.numbers_all: Set[float] = set()
        self.entity_numbers_all: Dict[str, Set[float]] = {}
        self.fasteners: Set[str] = set()
        self.entity_fasteners: Dict[str, Set[str]] = {}
        self.designators: Set[str] = set()
        self.entity_designators: Dict[str, Set[str]] = {}
        self.git_root_entities: Dict[str, Set[str]] = {}
        self.has_git_roots: bool = False
        self._git_sha_cache: Dict[str, List[Tuple[str, Set[str]]]] = {}
        self.source_basenames: Set[str] = set()
        self.source_max_lines: Dict[str, int] = {}
        self.source_dirs: Set[str] = set()
        self.raw_lower_chunks: List[str] = []
        self.entity_raw_chunks: Dict[str, List[str]] = {}
        self.raw_blob: str = ""
        self.raw_blob_nocomma: str = ""
        self.entity_raw_blobs: Dict[str, str] = {}
        self.entity_raw_blobs_nocomma: Dict[str, str] = {}
        self.dynamic_aliases: Dict[str, str] = {}
        self.ambiguous_umbrellas: Dict[str, Set[str]] = {}
        self.lesson_ids: Set[str] = set()
        self.nonauth_active_hints: Dict[Tuple[float, str], str] = {}
        self.nonauth_active_fasteners: Dict[str, str] = {}
        self.nonauth_tier5_hints: Dict[Tuple[float, str], str] = {}
        self.nonauth_tier5_fasteners: Dict[str, str] = {}
        self.vrf_token: str = ""

        if _skip_build:
            return

        git_cache = GitWorktreeCache()
        cust_to_projects: Dict[str, Set[str]] = {}
        prefix_to_projects: Dict[str, Set[str]] = {}

        for fp in source_files:
            raw_bytes = _raw_bytes_by_fp.get(fp) if _raw_bytes_by_fp is not None else None
            if raw_bytes is None:
                with open(fp, "rb") as f_src:
                    raw_bytes = f_src.read()
            h10 = hashlib.sha256(raw_bytes).hexdigest()[:10]
            self.file_hashes.append((fp, h10))
            bname_low = os.path.basename(fp).lower()
            self.source_basenames.add(bname_low)
            self.source_dirs.add(os.path.dirname(os.path.abspath(fp)))
            self.raw_lower_chunks.append(bname_low)
            text = raw_bytes.decode("utf-8", errors="replace")
            info = SourceFileInfo(fp, text, h10)
            _register_source_file_info(self.file_infos, fp, info)
            self.source_max_lines[bname_low] = max(self.source_max_lines.get(bname_low, 0), info.line_count)
            prov_reasons = inspect_source_provenance(fp, text, git_cache=git_cache)
            if prov_reasons:
                self.provenance_warnings.append({"file": fp, "reasons": prov_reasons})
            if info.entity != "*":
                for cust_tok in (info.customer_entity, info.raw_customer_token):
                    if cust_tok and cust_tok != info.entity:
                        cust_to_projects.setdefault(cust_tok, set()).add(info.entity)
                        compact_cust = cust_tok.replace("_", "")
                        if compact_cust and compact_cust != info.entity:
                            cust_to_projects.setdefault(compact_cust, set()).add(info.entity)
                if "_" in info.entity:
                    p_first = info.entity.split("_")[0]
                    if p_first not in GENERIC_ENTITY_PREFIXES and p_first not in GENERIC_NON_ENTITY_SEGMENTS:
                        prefix_to_projects.setdefault(p_first, set()).add(info.entity)
            self._index_text(text, info.entity, is_markdown=info.is_markdown)
            if fp.lower().endswith(".json"):
                self._index_json_key_units(text, info.entity)

        # Index LL-* / ADR-* / PB-* / PRIN-* / MEM-* IDs ONLY + Non-Authoritative Hint Index across excluded lesson/memory files (plus sibling project lessons/memories/quarantine)
        cand_lesson_files: Set[str] = set(self.excluded_lessons)
        scan_parent_dirs: Set[str] = set(self.source_dirs)
        for sf_p in list(source_files) + list(self.excluded_lessons):
            scan_parent_dirs.add(os.path.dirname(os.path.abspath(sf_p)))
        for sd in sorted(scan_parent_dirs):
            if not os.path.isdir(sd):
                continue
            for fn_cand in os.listdir(sd):
                if fn_cand.lower().endswith(("_lessons_learned.md", "_lessons_archive.md", "_playbooks.md", "engineering_principles.md", "engineering_principles_archive.md")):
                    cand_lesson_files.add(os.path.join(sd, fn_cand))
            for sub_nm in ("Archive", "Quarantine"):
                sub_d = os.path.join(sd, sub_nm)
                if os.path.isdir(sub_d):
                    for fn_cand in os.listdir(sub_d):
                        if fn_cand.lower().endswith(".md"):
                            cand_lesson_files.add(os.path.join(sub_d, fn_cand))
            # Check v2 vault `projects/<Project>/memories/*.md` and sibling `<memory_root>/global/*.md`
            if os.path.isfile(os.path.join(sd, "_project.md")):
                v2_mem_d = os.path.join(sd, "memories")
                if os.path.isdir(v2_mem_d):
                    for fn_cand in os.listdir(v2_mem_d):
                        if fn_cand.lower().endswith(".md"):
                            cand_lesson_files.add(os.path.join(v2_mem_d, fn_cand))
                v2_global_d = os.path.join(os.path.dirname(os.path.dirname(sd)), "global")
                if os.path.basename(os.path.dirname(sd)).lower() == "projects" and os.path.isdir(v2_global_d):
                    for fn_cand in os.listdir(v2_global_d):
                        if fn_cand.lower().endswith(".md"):
                            cand_lesson_files.add(os.path.join(v2_global_d, fn_cand))
            # Check sibling `<memory_root>/Principles/` when `sd` is `Projects/<Project>`
            mem_cand_p = os.path.dirname(os.path.dirname(sd))
            prin_d = os.path.join(mem_cand_p, "Principles")
            if os.path.basename(os.path.dirname(sd)).lower() == "projects" and os.path.isdir(prin_d):
                for p_rel in ("Engineering_Principles.md", os.path.join("Archive", "Engineering_Principles_Archive.md")):
                    pfp = os.path.join(prin_d, p_rel)
                    if os.path.isfile(pfp):
                        cand_lesson_files.add(pfp)
        for lfp in sorted(cand_lesson_files):
            if not os.path.isfile(lfp):
                continue
            try:
                with open(lfp, "r", encoding="utf-8", errors="ignore") as f_ll:
                    ltxt = f_ll.read()
            except OSError:
                continue
            lbname = os.path.basename(lfp)
            for mid in re.finditer(r"\b((?:LL|ADR|PB|PRIN)-(?:[A-Z0-9]+-)?\d+|MEM-[0-9A-Fa-f]{6,})\b", ltxt):
                id_low = mid.group(1).lower()
                self.lesson_ids.add(id_low)
                self.designators.add(normalize_designator(mid.group(1)))
            cur_lid = "Quarantine" if "quarantine" in lfp.lower() else "header"
            m_fm_mem = re.search(r"^id:\s*['\"]?(MEM-[0-9A-Fa-f]{6,})['\"]?\b", ltxt[:512], re.MULTILINE)
            if m_fm_mem:
                cur_lid = m_fm_mem.group(1)
            cur_t5 = False
            for l_ln in ltxt.splitlines():
                s_ll = l_ln.strip()
                mh_ll = re.match(r"^###\s+`?((?:LL|ADR|PB|PRIN)-(?:[A-Z0-9]+-)?\d+)`?(.*)$", s_ll)
                if mh_ll:
                    cur_lid = mh_ll.group(1)
                    cur_t5 = "[TIER5]" in mh_ll.group(2)
                    continue
                is_never_row = s_ll.startswith("|") and ("Never Re-Add" not in s_ll) and ("Subsystem" not in s_ll) and len(s_ll.split("|")) >= 4
                if is_never_row and "SUBSYSTEM-INVARIANTS" in ltxt:
                    cells_ll = [c.strip() for c in s_ll.strip("|").split("|")]
                    if len(cells_ll) >= 3 and not cells_ll[0].startswith(("`LL-", "**`LL-")):
                        for m_qu in SINGLE_NUM_UNIT_RE.finditer(cells_ll[2]):
                            u_c = canonicalize_unit(m_qu.group(3), m_qu.group(2))
                            if u_c and u_c not in ("s", "ms", "b", "kb", "mb", "gb"):
                                self.nonauth_tier5_hints[(round(parse_num(m_qu.group(1)), 6), u_c)] = f"{lbname}::SUBSYSTEM-INVARIANTS(Never-Re-Add)"
                        for m_f in METRIC_FASTENER_RE.finditer(cells_ll[2]):
                            self.nonauth_tier5_fasteners[normalize_fastener(m_f.group(0))] = f"{lbname}::SUBSYSTEM-INVARIANTS(Never-Re-Add)"
                for m_f in METRIC_FASTENER_RE.finditer(s_ll):
                    nf = normalize_fastener(m_f.group(0))
                    if cur_t5:
                        self.nonauth_tier5_fasteners[nf] = f"{lbname}::{cur_lid}[TIER5]"
                    else:
                        self.nonauth_active_fasteners.setdefault(nf, f"{lbname}::{cur_lid}")
                for m_qu in SINGLE_NUM_UNIT_RE.finditer(s_ll):
                    u_c = canonicalize_unit(m_qu.group(3), m_qu.group(2))
                    if u_c and u_c not in ("s", "ms", "b", "kb", "mb", "gb"):
                        key_qu = (round(parse_num(m_qu.group(1)), 6), u_c)
                        if cur_t5:
                            self.nonauth_tier5_hints[key_qu] = f"{lbname}::{cur_lid}[TIER5]"
                        else:
                            self.nonauth_active_hints.setdefault(key_qu, f"{lbname}::{cur_lid}")

        # Register customer_entity -> project_entity ONLY when unambiguous (1-to-1 across indexed sources).
        # Never alias an umbrella owner (e.g. Umbrella-Org) across multiple distinct projects (e.g. project_alpha vs project_beta).
        for cust_tok, proj_set in cust_to_projects.items():
            if len(proj_set) == 1:
                self.dynamic_aliases[cust_tok] = next(iter(proj_set))
            elif len(proj_set) > 1:
                self.ambiguous_umbrellas[cust_tok] = set(proj_set)
        for p_first, proj_set in prefix_to_projects.items():
            if len(proj_set) == 1 and p_first not in self.dynamic_aliases and p_first not in self.ambiguous_umbrellas:
                self.dynamic_aliases[p_first] = next(iter(proj_set))

        # Discover git repository roots for on-demand O(1) commit verification (`C1`) and index PNG IHDR pixel dimensions (`C2`)
        checked_git_roots: Dict[str, bool] = {}
        seen_img_dirs: Set[str] = set()
        for sd in sorted(self.source_dirs):
            # Determine entity associated with this directory
            sd_ent = "*"
            for finfo in self.file_infos.values():
                if os.path.dirname(finfo.abs_fp) == sd and finfo.entity != "*":
                    sd_ent = finfo.entity
                    break
            cur_g = sd
            while cur_g and cur_g != os.sep:
                if os.path.exists(os.path.join(cur_g, ".git")):
                    if cur_g not in checked_git_roots:
                        has_head = False
                        try:
                            proc_h = subprocess.run(
                                ["git", "--no-optional-locks", "-C", cur_g, "rev-parse", "--verify", "--quiet", "HEAD"],
                                stdin=subprocess.DEVNULL,
                                capture_output=True,
                                text=True,
                                encoding="utf-8",
                                errors="replace",
                                timeout=2.0,
                                check=False,
                            )
                            has_head = proc_h.returncode == 0
                        except Exception:
                            has_head = False
                        checked_git_roots[cur_g] = has_head
                    if checked_git_roots[cur_g]:
                        self.git_root_entities.setdefault(cur_g, set()).add(sd_ent)
                        self.has_git_roots = True
                    for img_sub in ("Images", "images", "assets", "."):
                        cand_img_dir = os.path.join(cur_g, img_sub) if img_sub != "." else cur_g
                        if os.path.isdir(cand_img_dir) and cand_img_dir not in seen_img_dirs:
                            seen_img_dirs.add(cand_img_dir)
                            for root_i, dirs_i, files_i in os.walk(cand_img_dir):
                                dirs_i[:] = [
                                    d for d in dirs_i
                                    if not d.startswith(".") and d != "__pycache__" and d not in BULK_EXCLUDE_DIRS
                                ]
                                for fn_i in files_i:
                                    if fn_i.lower().endswith(".png"):
                                        fp_i = os.path.join(root_i, fn_i)
                                        if os.path.islink(fp_i):
                                            continue
                                        try:
                                            with open(fp_i, "rb") as f_png:
                                                hdr = f_png.read(24)
                                            if len(hdr) >= 24 and hdr[:8] == b"\x89PNG\r\n\x1a\n" and hdr[12:16] == b"IHDR":
                                                w_px, h_px = struct.unpack(">II", hdr[16:24])
                                                if 1 <= w_px <= 32768 and 1 <= h_px <= 32768:
                                                    for px_v in (float(w_px), float(h_px)):
                                                        self.num_units.add((px_v, "px"))
                                                        self.entity_num_units.setdefault(sd_ent, set()).add((px_v, "px"))
                                                    dim_tok = f"{w_px}x{h_px} px {w_px}×{h_px} px {w_px}x{h_px} {w_px}×{h_px}"
                                                    self.raw_lower_chunks.append(dim_tok)
                                                    self.entity_raw_chunks.setdefault(sd_ent, []).append(dim_tok)
                                        except Exception:
                                            pass
                    break
                parent_g = os.path.dirname(cur_g)
                if parent_g == cur_g:
                    break
                cur_g = parent_g

        self.raw_blob = "\n".join(self.raw_lower_chunks)
        self.raw_blob_nocomma = re.sub(r"(?<=\d),(?=\d{3}(?:,\d{3})*(?!\d))", "", self.raw_blob)

        for ent, chunks in self.entity_raw_chunks.items():
            blob = "\n".join(chunks)
            self.entity_raw_blobs[ent] = blob
            self.entity_raw_blobs_nocomma[ent] = re.sub(r"(?<=\d),(?=\d{3}(?:,\d{3})*(?!\d))", "", blob)

        # Compute deterministic 12-hex Proof-of-Verification Receipt with normalized relative paths
        receipt_seed = "|".join(
            f"{normalize_source_relpath(fp)}:{h}" for fp, h in sorted(self.file_hashes)
        )
        self.vrf_token = "VRF-" + hashlib.sha256(receipt_seed.encode("utf-8")).hexdigest()[:12]

    def get_file_info(self, ref: str) -> Optional[SourceFileInfo]:
        ref_low = _normalize_file_ref(ref)
        if ref_low in self.file_infos:
            return self.file_infos[ref_low]
        bname = os.path.basename(ref_low)
        return self.file_infos.get(bname)

    def check_git_sha(self, token: str, entities: Optional[Set[str]] = None) -> Tuple[bool, Optional[str]]:
        tok_low = re.sub(r"^head:", "", token.strip(), flags=re.IGNORECASE).lower()
        if not (7 <= len(tok_low) <= 40 and all(c in "0123456789abcdef" for c in tok_low)):
            return False, None
        if not self.has_git_roots:
            return False, None
        if tok_low not in self._git_sha_cache:
            hits: List[Tuple[str, Set[str]]] = []
            for g_root, g_ents in sorted(self.git_root_entities.items()):
                try:
                    proc_c = subprocess.run(
                        ["git", "--no-optional-locks", "-C", g_root, "rev-parse", "--verify", "--quiet", f"{tok_low}^{{commit}}"],
                        stdin=subprocess.DEVNULL,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=2.0,
                        check=False,
                    )
                    if proc_c.returncode == 0:
                        full_sha = proc_c.stdout.strip().lower()
                        if len(full_sha) == 40 and full_sha.startswith(tok_low):
                            hits.append((full_sha, set(g_ents)))
                except Exception:
                    continue
            self._git_sha_cache[tok_low] = hits
        matched_hits = self._git_sha_cache[tok_low]
        if not matched_hits:
            return False, "UNVERIFIED_GIT_COMMIT_SHA"
        if entities:
            matched_ents: Set[str] = set()
            for _fsha, ents_s in matched_hits:
                matched_ents |= ents_s
            if "*" in matched_ents or (matched_ents & entities):
                return True, None
            other_ents = sorted(e for e in matched_ents if e not in entities and e != "*")
            if other_ents:
                return False, f"CROSS_ENTITY_BORROWING(from={other_ents[0]}, active={sorted(entities)[0]})"
        return True, None

    def _index_text(self, text: str, entity: str, *, is_markdown: bool = True) -> None:
        q_text = quarantine_unverified_source_zones(text, is_markdown=is_markdown)
        q_text_no_urls = re.sub(r"https?://[^\s)\]>\"'`]+", " ", q_text, flags=re.IGNORECASE)
        low = q_text.lower()
        self.raw_lower_chunks.append(low)
        if entity not in self.entity_raw_chunks:
            self.entity_raw_chunks[entity] = []
        self.entity_raw_chunks[entity].append(low)

        if entity not in self.entity_num_units:
            self.entity_num_units[entity] = set()
            self.entity_qualified_num_units[entity] = set()
            self.entity_counted_entities[entity] = set()
            self.entity_fasteners[entity] = set()
            self.entity_designators[entity] = set()
            self.entity_numbers_all[entity] = set()

        dia_totals: Dict[float, float] = {}
        for raw_ln in q_text_no_urls.splitlines():
            if not DIGIT_RE.search(raw_ln):
                continue
            qual_scan_ln = re.sub(
                r"\([^()\n]*\b(?:not\s+specified|unspecified|unknown|undetermined|absent|not\s+defined)\b[^()\n]*\)",
                " ",
                raw_ln,
                flags=re.IGNORECASE,
            )
            if not re.search(
                r"\b(?:is|are|was|were|remains?)\s+not\s+(?:specified|defined|known|determined|provided)\b|\bnot\s+specified\s+in\b",
                qual_scan_ln,
                re.IGNORECASE,
            ):
                if QUALIFIER_QUICK_RE.search(qual_scan_ln) and SINGLE_NUM_UNIT_RE.search(qual_scan_ln):
                    ln_low = re.sub(r"\s+", " ", qual_scan_ln.lower())
                    active_grps = [
                        grp for grp, rx in COMPILED_QUALIFIER_GROUPS
                        if rx.search(ln_low)
                    ]
                    if active_grps:
                        for m in SINGLE_NUM_UNIT_RE.finditer(qual_scan_ln):
                            cu = canonicalize_unit(m.group(3), m.group(2))
                            if cu:
                                v = round(parse_num(m.group(1)), 6)
                                for g in active_grps:
                                    pair_q = (v, cu, g)
                                    self.qualified_num_units.add(pair_q)
                                    self.entity_qualified_num_units[entity].add(pair_q)

            for m_dia in re.finditer(
                r"`?[Øø⌀]\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?)\s*(mm|cm|in|m)`?(?:\s*[×x]\s*`?(\d+)`?)?",
                raw_ln,
                re.IGNORECASE,
            ):
                cu_d = canonicalize_unit(m_dia.group(2), "")
                v_d = round(parse_num(m_dia.group(1)), 6)
                if cu_d:
                    for g_d in ("id", "od"):
                        pair_qd = (v_d, cu_d, g_d)
                        self.qualified_num_units.add(pair_qd)
                        self.entity_qualified_num_units[entity].add(pair_qd)
                if m_dia.group(3):
                    c_d = round(parse_num(m_dia.group(3)), 6)
                    dia_totals[v_d] = round(dia_totals.get(v_d, 0.0) + c_d, 6)
                    for cnt_cand in (c_d, round(2.0 * c_d, 6), dia_totals[v_d]):
                        for cn_d in ("bore", "port", "channel", "part", "insert", "screw", "fastener", "bolt"):
                            pair_cd = (cnt_cand, cn_d)
                            self.counted_entities.add(pair_cd)
                            self.entity_counted_entities[entity].add(pair_cd)

            has_fastener_row = bool(re.search(r"\b(?:shcs|bhcs|fhcs)\b", raw_ln, re.IGNORECASE))
            if ALL_COUNTED_NOUN_STEM_RE.search(raw_ln) or has_fastener_row:
                ln_unquoted = re.sub(r"`([+-]?\d[\d,.–—-]*)`", r"\1", raw_ln)
                ln_nouns = {normalize_counted_noun(nm.group(0)) for nm in ALL_COUNTED_NOUN_STEM_RE.finditer(ln_unquoted)}
                if has_fastener_row:
                    ln_nouns.update(("screw", "bolt", "fastener"))
                if ln_nouns:
                    for nm_num in re.finditer(
                        r"(?<![A-Za-z0-9_.#])(\d{1,3}(?:,\d{3})+|\d+)(?:[x×]\b|(?![A-Za-z0-9_.%]))",
                        ln_unquoted,
                        re.IGNORECASE,
                    ):
                        v_cnt = round(parse_num(nm_num.group(1)), 6)
                        for cn in ln_nouns:
                            pair_c = (v_cnt, cn)
                            self.counted_entities.add(pair_c)
                            self.entity_counted_entities[entity].add(pair_c)

        for m in METRIC_FASTENER_RE.finditer(q_text_no_urls):
            fastener = normalize_fastener(m.group(1))
            self.fasteners.add(fastener)
            self.entity_fasteners[entity].add(fastener)

        for m in DESIGNATOR_RE.finditer(q_text_no_urls):
            desig = normalize_designator(m.group(1))
            self.designators.add(desig)
            self.entity_designators[entity].add(desig)

        for m in SHORE_RE.finditer(q_text_no_urls):
            shore_tok = re.sub(r"^shore\s*", "", m.group(0).lower()).strip()
            self.designators.add(f"shore:{shore_tok}")
            self.entity_designators[entity].add(f"shore:{shore_tok}")

        num_scan_text = re.sub(r"`([+-]?\d[\d,.–—-]*)`", r"\1", q_text_no_urls)

        for m in RANGE_NUM_UNIT_RE.finditer(num_scan_text):
            n1, u1, n2, u2 = m.group(1), m.group(2), m.group(3), m.group(4)
            cu2 = canonicalize_unit(u2, " ") or ("words" if u2 == "w" else UNIT_ALIASES.get(u2.lower()))
            cu1 = (
                (canonicalize_unit(u1, " ") or ("words" if u1 == "w" else UNIT_ALIASES.get(u1.lower())))
                if u1
                else cu2
            )
            if cu1:
                p1 = (round(parse_num(n1), 6), cu1)
                self.num_units.add(p1)
                self.entity_num_units[entity].add(p1)
            if cu2:
                p2 = (round(parse_num(n2), 6), cu2)
                self.num_units.add(p2)
                self.entity_num_units[entity].add(p2)

        for m in SINGLE_NUM_UNIT_RE.finditer(num_scan_text):
            n_str, sep, u_str = m.group(1), m.group(2), m.group(3)
            cu = canonicalize_unit(u_str, sep)
            if cu:
                val = round(parse_num(n_str), 6)
                p = (val, cu)
                self.num_units.add(p)
                self.entity_num_units[entity].add(p)
                if val < 0:
                    self.num_units.add((abs(val), cu))
                    self.entity_num_units[entity].add((abs(val), cu))

        if SPELLED_QUICK_RE.search(low):
            for m in SPELLED_NUM_UNIT_RE.finditer(q_text):
                w_str, u_str = m.group(1).lower(), m.group(2)
                cu = canonicalize_unit(u_str, "")
                if cu and w_str in WORD_NUMBERS:
                    p = (round(WORD_NUMBERS[w_str], 6), cu)
                    self.num_units.add(p)
                    self.entity_num_units[entity].add(p)

        if "x × y × z (mm)" in low:
            for m_env in re.finditer(r"(\d+\.\d+)\s*×\s*(\d+\.\d+)\s*×\s*(\d+\.\d+)", q_text):
                for grp_i in (1, 2, 3):
                    p = (round(parse_num(m_env.group(grp_i)), 6), "mm")
                    self.num_units.add(p)
                    self.entity_num_units[entity].add(p)
            for m_vol in re.finditer(r"`\d+\.\d+\s*×\s*\d+\.\d+\s*×\s*\d+\.\d+`\s*\|\s*`(\d+\.\d+)`", q_text):
                p = (round(parse_num(m_vol.group(1)), 6), "cm3")
                self.num_units.add(p)
                self.entity_num_units[entity].add(p)

        # Standalone numbers: mask dates, URLs, and git commit SHAs to prevent date/URL bleed into numbers_all
        num_clean = DATE_SHA_MASK_RE.sub(" ", q_text_no_urls)
        for m in re.finditer(r"(?<![A-Za-z0-9_.])([+-]?\d+(?:[,_]\d{3})*(?:\.\d+)?)(?:[x×]\b|(?![A-Za-z0-9_.]))", num_clean, re.IGNORECASE):
            try:
                num_v = round(parse_num(m.group(1).replace("_", "")), 6)
                self.numbers_all.add(num_v)
                self.entity_numbers_all[entity].add(num_v)
            except ValueError:
                pass

    def _index_json_key_units(self, text: str, entity: str) -> None:
        """Index unit-bearing numeric JSON keys (e.g. `net_savings_pct`, `median_standard_s`, `elapsed_ms`) into `num_units`."""
        try:
            payload = json.loads(text)
        except (json.JSONDecodeError, RecursionError, ValueError):
            return
        ent_units = self.entity_num_units.setdefault(entity, set())
        stack: List[object] = [payload]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                for k, v in node.items():
                    if isinstance(v, dict):
                        stack.append(v)
                        continue
                    cu = json_key_to_canonical_unit(k) if isinstance(k, str) else None
                    if isinstance(v, list):
                        if cu:
                            for item in v:
                                if isinstance(item, (int, float)) and not isinstance(item, bool):
                                    fval = float(item)
                                    if math.isfinite(fval):
                                        rval = round(fval, 6)
                                        self.num_units.add((rval, cu))
                                        ent_units.add((rval, cu))
                                        if rval < 0:
                                            self.num_units.add((abs(rval), cu))
                                            ent_units.add((abs(rval), cu))
                        for item in v:
                            if isinstance(item, (dict, list)):
                                stack.append(item)
                        continue
                    if cu and isinstance(v, (int, float)) and not isinstance(v, bool):
                        fval = float(v)
                        if math.isfinite(fval):
                            rval = round(fval, 6)
                            self.num_units.add((rval, cu))
                            ent_units.add((rval, cu))
                            if rval < 0:
                                self.num_units.add((abs(rval), cu))
                                ent_units.add((abs(rval), cu))
            elif isinstance(node, list):
                for item in node:
                    if isinstance(item, (dict, list)):
                        stack.append(item)

    def has_num_unit(self, val: float, cu: str, entities: Optional[Union[str, Set[str]]] = None, entity: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        rval = round(val, 6)
        pair = (rval, cu)
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = {entities} if isinstance(entities, str) else set(entities)
        elif entity is not None:
            ent_set = {entity}

        active = {e for e in ent_set if e != "*"}
        if active:
            allowed = set()
            for e in active:
                allowed |= self.entity_num_units.get(e, set())
            allowed |= self.entity_num_units.get("*", set())
            if pair in allowed:
                return True, None
            for other_ent, s in self.entity_num_units.items():
                if other_ent not in active and other_ent != "*" and pair in s:
                    return False, f"CROSS_ENTITY_BORROWING({other_ent} -> {', '.join(sorted(active))})"
            return pair in self.num_units, None
        return pair in self.num_units, None

    def has_counted_entity(self, val: float, noun: str, entities: Optional[Union[str, Set[str]]] = None, entity: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        rval = round(val, 6)
        pair = (rval, noun)
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = {entities} if isinstance(entities, str) else set(entities)
        elif entity is not None:
            ent_set = {entity}

        active = {e for e in ent_set if e != "*"}
        if active:
            allowed = set()
            for e in active:
                allowed |= self.entity_counted_entities.get(e, set())
            allowed |= self.entity_counted_entities.get("*", set())
            if pair in allowed:
                return True, None
            for other_ent, s in self.entity_counted_entities.items():
                if other_ent not in active and other_ent != "*" and pair in s:
                    return False, f"CROSS_ENTITY_BORROWING({other_ent} -> {', '.join(sorted(active))})"
            return pair in self.counted_entities, None
        return pair in self.counted_entities, None

    def has_qualified_num_unit(self, val: float, cu: str, grp: str, entities: Optional[Union[str, Set[str]]] = None, entity: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        rval = round(val, 6)
        trip = (rval, cu, grp)
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = {entities} if isinstance(entities, str) else set(entities)
        elif entity is not None:
            ent_set = {entity}

        active = {e for e in ent_set if e != "*"}
        if active:
            allowed = set()
            for e in active:
                allowed |= self.entity_qualified_num_units.get(e, set())
            allowed |= self.entity_qualified_num_units.get("*", set())
            if trip in allowed:
                return True, None
            for other_ent, s in self.entity_qualified_num_units.items():
                if other_ent not in active and other_ent != "*" and trip in s:
                    return False, f"CROSS_ENTITY_BORROWING({other_ent} -> {', '.join(sorted(active))})"
            return trip in self.qualified_num_units, None
        return trip in self.qualified_num_units, None

    def has_fastener(self, raw_f: str, entities: Optional[Union[str, Set[str]]] = None, entity: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        nf = normalize_fastener(raw_f)
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = {entities} if isinstance(entities, str) else set(entities)
        elif entity is not None:
            ent_set = {entity}

        active = {e for e in ent_set if e != "*"}
        if active:
            allowed = set()
            for e in active:
                allowed |= self.entity_fasteners.get(e, set())
            allowed |= self.entity_fasteners.get("*", set())
            if nf in allowed or self._fastener_in_blob(nf, entities=active):
                return True, None
            for other_ent, s in self.entity_fasteners.items():
                if other_ent not in active and other_ent != "*" and (nf in s or self._fastener_in_blob(nf, entities={other_ent})):
                    return False, f"CROSS_ENTITY_BORROWING({other_ent} -> {', '.join(sorted(active))})"
            return nf in self.fasteners or self._fastener_in_blob(nf), None
        return nf in self.fasteners or self._fastener_in_blob(nf), None

    def _fastener_in_blob(self, nf: str, entities: Optional[Set[str]] = None, entity: Optional[str] = None) -> bool:
        pat = rf"(?<![a-z0-9]){re.escape(nf)}(?![a-z0-9])"
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = set(entities)
        elif entity is not None:
            ent_set = {entity}
        active = {e for e in ent_set if e != "*"}
        if active:
            blobs = [self.entity_raw_blobs.get(e, "") for e in active]
            blobs.append(self.entity_raw_blobs.get("*", ""))
            joined = "\n".join(blobs)
            return (nf in joined) and bool(re.search(pat, joined))
        return (nf in self.raw_blob) and bool(re.search(pat, self.raw_blob))

    def has_designator(self, raw_d: str, entities: Optional[Union[str, Set[str]]] = None, entity: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        nd = normalize_designator(raw_d)
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = {entities} if isinstance(entities, str) else set(entities)
        elif entity is not None:
            ent_set = {entity}

        active = {e for e in ent_set if e != "*"}
        if active:
            allowed = set()
            for e in active:
                allowed |= self.entity_designators.get(e, set())
            allowed |= self.entity_designators.get("*", set())
            if nd in allowed or self._designator_in_blob(nd, entities=active):
                return True, None
            for other_ent, s in self.entity_designators.items():
                if other_ent not in active and other_ent != "*" and (nd in s or self._designator_in_blob(nd, entities={other_ent})):
                    return False, f"CROSS_ENTITY_BORROWING({other_ent} -> {', '.join(sorted(active))})"
            return nd in self.designators or self._designator_in_blob(nd), None
        return nd in self.designators or self._designator_in_blob(nd), None

    def _designator_in_blob(self, nd: str, entities: Optional[Set[str]] = None, entity: Optional[str] = None) -> bool:
        alt_space = nd.replace("-", r"[\s-]+")
        pat = rf"(?<![a-z0-9]){alt_space}(?![a-z0-9])"
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = set(entities)
        elif entity is not None:
            ent_set = {entity}
        active = {e for e in ent_set if e != "*"}
        if active:
            blobs = [self.entity_raw_blobs.get(e, "") for e in active]
            blobs.append(self.entity_raw_blobs.get("*", ""))
            joined = "\n".join(blobs)
            return bool(re.search(pat, joined))
        return bool(re.search(pat, self.raw_blob))

    def has_shore(self, raw_s: str) -> bool:
        shore_tok = re.sub(r"^shore\s*", "", raw_s.lower()).strip()
        return (f"shore:{shore_tok}" in self.designators) or (shore_tok in self.raw_blob)

    def has_backtick_literal(self, tok: str, entities: Optional[Union[str, Set[str]]] = None, entity: Optional[str] = None) -> Tuple[bool, Optional[str]]:
        t = tok.strip()
        t_low = t.lower()
        ent_set: Set[str] = set()
        if entities is not None:
            ent_set = {entities} if isinstance(entities, str) else set(entities)
        elif entity is not None:
            ent_set = {entity}

        if " " in t and not re.search(r"\.(?:stl|step|stp|xlsx|cfg|py|md|json|csv)\b|![A-Z]+\d+", t_low):
            parts = [p.strip("(),") for p in t.split() if p.strip("(),")]
            for p in parts:
                ok, err = self._single_token_in_source(p, entities=ent_set)
                if not ok:
                    return False, err
            return True, None
        return self._single_token_in_source(t, entities=ent_set)

    def _single_token_in_source(self, tok: str, entities: Optional[Set[str]] = None) -> Tuple[bool, Optional[str]]:
        tl = tok.strip("`'\"()[]{}").lower().strip()
        if not tl:
            return True, None
        if "=" in tl and not tl.startswith("="):
            ok1, err1 = self._exact_token_match(tl, entities=entities)
            if ok1:
                return True, None
            lhs, rhs = tl.split("=", 1)
            ok_lhs, err_lhs = self._exact_token_match(lhs, entities=entities)
            ok_rhs, err_rhs = self._exact_token_match(rhs, entities=entities)
            if not ok_lhs:
                return False, err_lhs
            if not ok_rhs:
                return False, err_rhs
            return True, None
        return self._exact_token_match(tl, entities=entities)

    def _exact_token_match(self, tl: str, entities: Optional[Set[str]] = None) -> Tuple[bool, Optional[str]]:
        tl_nocomma = _COMMA_THOUSANDS_RE.sub("", tl) if "," in tl else tl
        check_nocomma = tl_nocomma != tl
        active = {e for e in (entities or set()) if e != "*"}
        if active:
            has_nl = "\n" in tl or (check_nocomma and "\n" in tl_nocomma)
            if has_nl:
                b1 = "\n".join([self.entity_raw_blobs.get(e, "") for e in active] + [self.entity_raw_blobs.get("*", "")])
                if _has_bounded_alnum_token(b1, tl):
                    return True, None
                if check_nocomma:
                    b2 = "\n".join(
                        [self.entity_raw_blobs_nocomma.get(e, "") for e in active]
                        + [self.entity_raw_blobs_nocomma.get("*", "")]
                    )
                    if _has_bounded_alnum_token(b2, tl_nocomma):
                        return True, None
            else:
                for ent_k in (*active, "*"):
                    if _has_bounded_alnum_token(self.entity_raw_blobs.get(ent_k, ""), tl):
                        return True, None
                    if check_nocomma and _has_bounded_alnum_token(
                        self.entity_raw_blobs_nocomma.get(ent_k, ""), tl_nocomma
                    ):
                        return True, None
            for other_ent, ob1 in self.entity_raw_blobs.items():
                if other_ent not in active and other_ent != "*":
                    if _has_bounded_alnum_token(ob1, tl) or (
                        check_nocomma
                        and _has_bounded_alnum_token(self.entity_raw_blobs_nocomma.get(other_ent, ""), tl_nocomma)
                    ):
                        return False, f"CROSS_ENTITY_BORROWING({other_ent} -> {', '.join(sorted(active))})"
            in_global = _has_bounded_alnum_token(self.raw_blob, tl) or (
                check_nocomma and _has_bounded_alnum_token(self.raw_blob_nocomma, tl_nocomma)
            )
            return in_global, None
        in_global = _has_bounded_alnum_token(self.raw_blob, tl) or (
            check_nocomma and _has_bounded_alnum_token(self.raw_blob_nocomma, tl_nocomma)
        )
        return in_global, None

_SELF_SCRIPT_SHA256_CACHE: Optional[str] = None

def _self_script_sha256() -> str:
    global _SELF_SCRIPT_SHA256_CACHE
    if _SELF_SCRIPT_SHA256_CACHE is None:
        try:
            pkg_dir = os.path.dirname(os.path.abspath(__file__))
            h = hashlib.sha256()
            for fn in sorted(os.listdir(pkg_dir)):
                if fn.endswith(".py"):
                    fp = os.path.join(pkg_dir, fn)
                    if os.path.isfile(fp):
                        h.update(fn.encode("utf-8"))
                        with open(fp, "rb") as f_mod:
                            h.update(f_mod.read())
            _SELF_SCRIPT_SHA256_CACHE = h.hexdigest()
        except OSError:
            _SELF_SCRIPT_SHA256_CACHE = "unknown"
    return _SELF_SCRIPT_SHA256_CACHE

def _collect_git_root_fingerprint(git_root: str) -> List[object]:
    dot_git = os.path.join(git_root, ".git")
    git_dir = dot_git
    if os.path.isfile(dot_git):
        try:
            with open(dot_git, "r", encoding="utf-8", errors="ignore") as fg:
                first = fg.readline().strip()
            if first.lower().startswith("gitdir:"):
                raw_gd = first.split(":", 1)[1].strip()
                git_dir = raw_gd if os.path.isabs(raw_gd) else os.path.abspath(os.path.join(git_root, raw_gd))
        except OSError:
            pass
    meta: List[object] = [os.path.abspath(git_root), os.path.abspath(git_dir)]
    head_ref_rel = ""
    for rel_m in ("HEAD", "index", os.path.join("logs", "HEAD")):
        mp = os.path.join(git_dir, rel_m)
        try:
            st = os.stat(mp)
            extra = ""
            if rel_m == "HEAD" and st.st_size <= 512:
                with open(mp, "r", encoding="utf-8", errors="ignore") as fh:
                    extra = fh.read().strip()
                if extra.lower().startswith("ref:"):
                    head_ref_rel = extra.split(":", 1)[1].strip()
            meta.append([rel_m, st.st_mtime_ns, st.st_size, extra])
        except OSError:
            meta.append([rel_m, None, None, ""])
    if head_ref_rel:
        ref_p = os.path.join(git_dir, head_ref_rel)
        try:
            st_r = os.stat(ref_p)
            meta.append(["head_ref", head_ref_rel, st_r.st_mtime_ns, st_r.st_size])
        except OSError:
            meta.append(["head_ref", head_ref_rel, None, None])
    return meta

def _compute_source_index_cache_inputs(
    source_files: List[str],
    excluded_circular: List[str],
    excluded_lessons: List[str],
    excluded_nonauth: List[str],
) -> Tuple[str, Dict[str, bytes]]:
    raw_bytes_by_fp: Dict[str, bytes] = {}
    src_records: List[List[str]] = []
    source_dirs: Set[str] = set()
    scan_parent_dirs: Set[str] = set()

    for fp in source_files:
        with open(fp, "rb") as f_in:
            raw_b = f_in.read()
        raw_bytes_by_fp[fp] = raw_b
        abs_fp = os.path.abspath(fp)
        src_records.append([abs_fp, hashlib.sha256(raw_b).hexdigest()])
        pdir = os.path.dirname(abs_fp)
        source_dirs.add(pdir)
        scan_parent_dirs.add(pdir)

    for lf in excluded_lessons:
        scan_parent_dirs.add(os.path.dirname(os.path.abspath(lf)))

    cand_lesson_files: Set[str] = set(os.path.abspath(x) for x in excluded_lessons)
    for sd in sorted(scan_parent_dirs):
        if not os.path.isdir(sd):
            continue
        try:
            for fn_cand in os.listdir(sd):
                if fn_cand.lower().endswith(("_lessons_learned.md", "_lessons_archive.md", "_playbooks.md", "engineering_principles.md", "engineering_principles_archive.md")):
                    cand_lesson_files.add(os.path.abspath(os.path.join(sd, fn_cand)))
            for sub_nm in ("Archive", "Quarantine"):
                sub_d = os.path.join(sd, sub_nm)
                if os.path.isdir(sub_d):
                    for fn_cand in os.listdir(sub_d):
                        if fn_cand.lower().endswith(".md"):
                            cand_lesson_files.add(os.path.abspath(os.path.join(sub_d, fn_cand)))
            if os.path.isfile(os.path.join(sd, "_project.md")):
                v2_mem_d = os.path.join(sd, "memories")
                if os.path.isdir(v2_mem_d):
                    for fn_cand in os.listdir(v2_mem_d):
                        if fn_cand.lower().endswith(".md"):
                            cand_lesson_files.add(os.path.abspath(os.path.join(v2_mem_d, fn_cand)))
                v2_global_d = os.path.join(os.path.dirname(os.path.dirname(sd)), "global")
                if os.path.basename(os.path.dirname(sd)).lower() == "projects" and os.path.isdir(v2_global_d):
                    for fn_cand in os.listdir(v2_global_d):
                        if fn_cand.lower().endswith(".md"):
                            cand_lesson_files.add(os.path.abspath(os.path.join(v2_global_d, fn_cand)))
            mem_cand_p = os.path.dirname(os.path.dirname(sd))
            prin_d = os.path.join(mem_cand_p, "Principles")
            if os.path.basename(os.path.dirname(sd)).lower() == "projects" and os.path.isdir(prin_d):
                for p_rel in ("Engineering_Principles.md", os.path.join("Archive", "Engineering_Principles_Archive.md")):
                    pfp = os.path.join(prin_d, p_rel)
                    if os.path.isfile(pfp):
                        cand_lesson_files.add(os.path.abspath(pfp))
        except OSError:
            continue

    lesson_stats: List[List[object]] = []
    for lfp in sorted(cand_lesson_files):
        try:
            st = os.stat(lfp)
            lesson_stats.append([lfp, st.st_mtime_ns, st.st_size])
        except OSError:
            lesson_stats.append([lfp, None, None])

    git_roots_seen: Set[str] = set()
    git_meta: List[object] = []
    seen_img_dirs: Set[str] = set()
    png_stats: List[List[object]] = []
    for sd in sorted(source_dirs):
        cur_g = sd
        while cur_g and cur_g != os.sep:
            if os.path.exists(os.path.join(cur_g, ".git")):
                if cur_g not in git_roots_seen:
                    git_roots_seen.add(cur_g)
                    git_meta.append(_collect_git_root_fingerprint(cur_g))
                for img_sub in ("Images", "images", "assets", "."):
                    cand_img_dir = os.path.join(cur_g, img_sub) if img_sub != "." else cur_g
                    if os.path.isdir(cand_img_dir) and cand_img_dir not in seen_img_dirs:
                        seen_img_dirs.add(cand_img_dir)
                        for root_i, dirs_i, files_i in os.walk(cand_img_dir):
                            dirs_i[:] = sorted(
                                d for d in dirs_i
                                if not d.startswith(".") and d != "__pycache__" and d not in BULK_EXCLUDE_DIRS
                            )
                            for fn_i in sorted(files_i):
                                if fn_i.lower().endswith(".png"):
                                    fp_i = os.path.join(root_i, fn_i)
                                    if os.path.islink(fp_i):
                                        continue
                                    try:
                                        st_p = os.stat(fp_i)
                                        png_stats.append([os.path.abspath(fp_i), st_p.st_mtime_ns, st_p.st_size])
                                    except OSError:
                                        pass
                break
            parent_g = os.path.dirname(cur_g)
            if parent_g == cur_g:
                break
            cur_g = parent_g

    key_payload = {
        "schema": "verify_claims_source_index_v1",
        "self_sha256": _self_script_sha256(),
        "sources": src_records,
        "excluded_circular": sorted(os.path.abspath(x) for x in excluded_circular),
        "excluded_lessons": sorted(os.path.abspath(x) for x in excluded_lessons),
        "excluded_nonauth": sorted(os.path.abspath(x) for x in excluded_nonauth),
        "adjacent_lessons": lesson_stats,
        "git_meta": sorted(git_meta, key=lambda x: str(x[0])),
        "png_stats": sorted(png_stats, key=lambda x: str(x[0])),
    }
    encoded = json.dumps(key_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest(), raw_bytes_by_fp

def _serialize_source_index(idx: SourceIndex, cache_key: str) -> Dict[str, object]:
    return {
        "schema": "verify_claims_source_index_v1",
        "cache_key": cache_key,
        "file_hashes": [[fp, h10] for fp, h10 in idx.file_hashes],
        "provenance_warnings": idx.provenance_warnings,
        "excluded_circular": idx.excluded_circular,
        "excluded_lessons": idx.excluded_lessons,
        "excluded_nonauth": idx.excluded_nonauth,
        "num_units": [[v, u] for v, u in sorted(idx.num_units)],
        "entity_num_units": {k: [[v, u] for v, u in sorted(s)] for k, s in sorted(idx.entity_num_units.items())},
        "qualified_num_units": [[v, u, g] for v, u, g in sorted(idx.qualified_num_units)],
        "entity_qualified_num_units": {
            k: [[v, u, g] for v, u, g in sorted(s)] for k, s in sorted(idx.entity_qualified_num_units.items())
        },
        "counted_entities": [[v, n] for v, n in sorted(idx.counted_entities)],
        "entity_counted_entities": {
            k: [[v, n] for v, n in sorted(s)] for k, s in sorted(idx.entity_counted_entities.items())
        },
        "numbers_all": sorted(idx.numbers_all),
        "entity_numbers_all": {k: sorted(s) for k, s in sorted(idx.entity_numbers_all.items())},
        "fasteners": sorted(idx.fasteners),
        "entity_fasteners": {k: sorted(s) for k, s in sorted(idx.entity_fasteners.items())},
        "designators": sorted(idx.designators),
        "entity_designators": {k: sorted(s) for k, s in sorted(idx.entity_designators.items())},
        "git_root_entities": {k: sorted(s) for k, s in sorted(idx.git_root_entities.items())},
        "has_git_roots": bool(idx.has_git_roots),
        "source_basenames": sorted(idx.source_basenames),
        "source_max_lines": idx.source_max_lines,
        "source_dirs": sorted(idx.source_dirs),
        "raw_blob": idx.raw_blob,
        "raw_blob_nocomma": idx.raw_blob_nocomma,
        "entity_raw_blobs": idx.entity_raw_blobs,
        "entity_raw_blobs_nocomma": idx.entity_raw_blobs_nocomma,
        "dynamic_aliases": idx.dynamic_aliases,
        "ambiguous_umbrellas": {k: sorted(s) for k, s in sorted(idx.ambiguous_umbrellas.items())},
        "lesson_ids": sorted(idx.lesson_ids),
        "nonauth_active_hints": [[v, u, h] for (v, u), h in sorted(idx.nonauth_active_hints.items())],
        "nonauth_active_fasteners": idx.nonauth_active_fasteners,
        "nonauth_tier5_hints": [[v, u, h] for (v, u), h in sorted(idx.nonauth_tier5_hints.items())],
        "nonauth_tier5_fasteners": idx.nonauth_tier5_fasteners,
        "vrf_token": idx.vrf_token,
    }

def _deserialize_source_index(
    data: Dict[str, object],
    source_files: List[str],
    raw_bytes_by_fp: Dict[str, bytes],
) -> SourceIndex:
    idx = SourceIndex(source_files, _skip_build=True)
    idx.file_hashes = [(str(fp), str(h10)) for fp, h10 in data["file_hashes"]]  # type: ignore[index]
    idx.provenance_warnings = list(data["provenance_warnings"])  # type: ignore[arg-type]
    idx.excluded_circular = [str(x) for x in data["excluded_circular"]]  # type: ignore[attr-defined]
    idx.excluded_lessons = [str(x) for x in data["excluded_lessons"]]  # type: ignore[attr-defined]
    idx.excluded_nonauth = [str(x) for x in data["excluded_nonauth"]]  # type: ignore[attr-defined]
    idx.num_units = {(float(v), str(u)) for v, u in data["num_units"]}  # type: ignore[attr-defined]
    idx.entity_num_units = {
        str(k): {(float(v), str(u)) for v, u in s} for k, s in data["entity_num_units"].items()  # type: ignore[attr-defined]
    }
    idx.qualified_num_units = {(float(v), str(u), str(g)) for v, u, g in data["qualified_num_units"]}  # type: ignore[attr-defined]
    idx.entity_qualified_num_units = {
        str(k): {(float(v), str(u), str(g)) for v, u, g in s}
        for k, s in data["entity_qualified_num_units"].items()  # type: ignore[attr-defined]
    }
    idx.counted_entities = {(float(v), str(n)) for v, n in data["counted_entities"]}  # type: ignore[attr-defined]
    idx.entity_counted_entities = {
        str(k): {(float(v), str(n)) for v, n in s} for k, s in data["entity_counted_entities"].items()  # type: ignore[attr-defined]
    }
    idx.numbers_all = {float(v) for v in data["numbers_all"]}  # type: ignore[attr-defined]
    idx.entity_numbers_all = {str(k): {float(v) for v in s} for k, s in data["entity_numbers_all"].items()}  # type: ignore[attr-defined]
    idx.fasteners = {str(x) for x in data["fasteners"]}  # type: ignore[attr-defined]
    idx.entity_fasteners = {str(k): {str(x) for x in s} for k, s in data["entity_fasteners"].items()}  # type: ignore[attr-defined]
    idx.designators = {str(x) for x in data["designators"]}  # type: ignore[attr-defined]
    idx.entity_designators = {str(k): {str(x) for x in s} for k, s in data["entity_designators"].items()}  # type: ignore[attr-defined]
    idx.git_root_entities = {str(k): {str(x) for x in s} for k, s in data["git_root_entities"].items()}  # type: ignore[attr-defined]
    idx.has_git_roots = bool(data["has_git_roots"])
    idx._git_sha_cache = {}
    idx.source_basenames = {str(x) for x in data["source_basenames"]}  # type: ignore[attr-defined]
    idx.source_max_lines = {str(k): int(v) for k, v in data["source_max_lines"].items()}  # type: ignore[attr-defined]
    idx.source_dirs = {str(x) for x in data["source_dirs"]}  # type: ignore[attr-defined]
    idx.raw_blob = str(data["raw_blob"])
    idx.raw_blob_nocomma = str(data["raw_blob_nocomma"])
    idx.entity_raw_blobs = {str(k): str(v) for k, v in data["entity_raw_blobs"].items()}  # type: ignore[attr-defined]
    idx.entity_raw_blobs_nocomma = {str(k): str(v) for k, v in data["entity_raw_blobs_nocomma"].items()}  # type: ignore[attr-defined]
    idx.raw_lower_chunks = [idx.raw_blob]
    idx.entity_raw_chunks = {k: [v] for k, v in idx.entity_raw_blobs.items()}
    idx.dynamic_aliases = {str(k): str(v) for k, v in data["dynamic_aliases"].items()}  # type: ignore[attr-defined]
    idx.ambiguous_umbrellas = {str(k): {str(x) for x in s} for k, s in data["ambiguous_umbrellas"].items()}  # type: ignore[attr-defined]
    idx.lesson_ids = {str(x) for x in data["lesson_ids"]}  # type: ignore[attr-defined]
    idx.nonauth_active_hints = {(float(v), str(u)): str(h) for v, u, h in data["nonauth_active_hints"]}  # type: ignore[attr-defined]
    idx.nonauth_active_fasteners = {str(k): str(v) for k, v in data["nonauth_active_fasteners"].items()}  # type: ignore[attr-defined]
    idx.nonauth_tier5_hints = {(float(v), str(u)): str(h) for v, u, h in data["nonauth_tier5_hints"]}  # type: ignore[attr-defined]
    idx.nonauth_tier5_fasteners = {str(k): str(v) for k, v in data["nonauth_tier5_fasteners"].items()}  # type: ignore[attr-defined]
    idx.vrf_token = str(data["vrf_token"])

    h10_map = dict(idx.file_hashes)
    for fp in source_files:
        raw_b = raw_bytes_by_fp[fp]
        text = raw_b.decode("utf-8", errors="replace")
        h10 = h10_map.get(fp) or hashlib.sha256(raw_b).hexdigest()[:10]
        info = SourceFileInfo(fp, text, h10)
        _register_source_file_info(idx.file_infos, fp, info)
    return idx

def _source_index_cache_dir() -> str:
    base = os.environ.get("HOMUNCULUS_FASTPATH_CACHE_DIR", "").strip() or tempfile.gettempdir()
    uid = os.getuid() if hasattr(os, "getuid") else 0
    return os.path.join(base, f"homunculus_vrf_idx_v1_{uid}")

def load_or_build_source_index(
    source_files: List[str],
    excluded_circular: Optional[List[str]] = None,
    excluded_lessons: Optional[List[str]] = None,
    excluded_nonauth: Optional[List[str]] = None,
    *,
    use_cache: bool = True,
) -> SourceIndex:
    """Load a fail-closed pure-JSON `SourceIndex` cache entry or build and persist one cleanly (`0` `pickle`)."""
    excl_c = excluded_circular or []
    excl_l = excluded_lessons or []
    excl_n = excluded_nonauth or []
    if not use_cache or os.environ.get("HOMUNCULUS_DISABLE_FASTPATH", "").strip() == "1":
        return SourceIndex(source_files, excluded_circular=excl_c, excluded_lessons=excl_l, excluded_nonauth=excl_n)

    cache_key, raw_bytes_by_fp = _compute_source_index_cache_inputs(source_files, excl_c, excl_l, excl_n)
    cache_dir = _source_index_cache_dir()
    cache_file = os.path.join(cache_dir, f"idx_{cache_key[:24]}.json")

    try:
        if os.path.isfile(cache_file):
            with open(cache_file, "r", encoding="utf-8") as cf:
                cached_obj = json.load(cf)
            if (
                isinstance(cached_obj, dict)
                and cached_obj.get("schema") == "verify_claims_source_index_v1"
                and cached_obj.get("cache_key") == cache_key
            ):
                return _deserialize_source_index(cached_obj, source_files, raw_bytes_by_fp)
    except Exception:
        pass

    idx = SourceIndex(
        source_files,
        excluded_circular=excl_c,
        excluded_lessons=excl_l,
        excluded_nonauth=excl_n,
        _raw_bytes_by_fp=raw_bytes_by_fp,
    )
    if not idx.provenance_warnings:
        try:
            os.makedirs(cache_dir, mode=0o700, exist_ok=True)
            fd, tmp_p = tempfile.mkstemp(prefix=".vrf_idx_", suffix=".tmp", dir=cache_dir)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as tf:
                    json.dump(_serialize_source_index(idx, cache_key), tf, separators=(",", ":"))
                try:
                    os.chmod(tmp_p, 0o600)
                except OSError:
                    pass
                os.replace(tmp_p, cache_file)
            finally:
                if os.path.exists(tmp_p):
                    try:
                        os.unlink(tmp_p)
                    except OSError:
                        pass
        except OSError:
            pass
    return idx
