"""Target claim auditing, safety/entity firewall enforcement, reporting, and CLI entrypoint."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from typing import Dict, List, Optional, Set, Tuple

from homunculus.claims.calc import verify_calc_marker
from homunculus.claims.constants import (
    BACKTICK_RE,
    CALC_MARKER_RE,
    COUNTED_NOUN_RE,
    COUNT_MODIFIER_STOPWORDS,
    COUNT_PREFIX_EXCLUDE_RE,
    DESIGNATOR_RE,
    ENTITY_ALIASES,
    HEADING_LEVEL_RE,
    HYPHENATED_COUNT_RE,
    INERT_META_TBD_RE,
    METRIC_FASTENER_RE,
    QUALIFIED_NUM_UNIT_RE,
    RANGE_NUM_UNIT_RE,
    REVERSE_QUALIFIED_RE,
    SHORE_RE,
    SINGLE_NUM_UNIT_RE,
    SPELLED_NUM_UNIT_RE,
    UNDERSPECIFIED_STEP_FASTENER_RE,
    UNIT_ALIASES,
    WORD_NUMBERS,
    canonicalize_entity_token,
    canonicalize_unit,
    installed_homunculus_script_basenames,
    map_qualifier_group,
    normalize_counted_noun,
    normalize_designator,
    normalize_fastener,
    parse_num,
    strip_non_claim_regions,
)
from homunculus.claims.index import (
    SourceIndex,
    detect_entities_in_text,
    load_or_build_source_index,
)
from homunculus.claims.provenance import (
    collect_source_files,
    is_allowed_provenance_fs_candidate,
)
from homunculus.claims.transcript import attest_subagent_transcript
from homunculus.fs_io import acquire_file_lock


_SAFETY_LOCTITE_RE = re.compile(r"\b(loctite(?:\s+\d+[a-z]*)?|threadlocker)\b", re.I)

_SAFETY_INCOMPAT_PLASTIC_RE = re.compile(
    r"\b(abs|asa|pc|polycarbonate|acrylic|pmma|printed\s+(?:parts?|plastic|components?|threads?))\b",
    re.I,
)

_SAFETY_RED_TL_RE = re.compile(r"\b(red\s+threadlocker|loctite\s*(?:262|271|272|277|290))\b", re.I)

_SAFETY_PLASTIC_RE = re.compile(r"\b(abs|asa|pc|polycarbonate|printed\s+plastic)\b", re.I)

_SAFETY_TORQUE_VERB_RE = re.compile(r"\b(torque|tighten)\b", re.I)

_SAFETY_METAL_TORQUE_RE = re.compile(
    r"\b(metal\s+specs?|1\.[0-5]\s*nm|1\.2\s*nm|3\.[0-9]\s*nm|4\.[0-5]\s*nm)\b",
    re.I,
)

_SAFETY_NEGATION_RE = re.compile(
    r"\b(never|do not|don't|not|avoid|incompatible|prohibit\w*|forbid\w*|disallow\w*|block\w*|prevent\w*|"
    r"reject\w*|restrict\w*|precaution\w*|safeguard\w*|ban(?:s|ned|ning)?|isolat\w*|hazard\w*|danger\w*|"
    r"caution|warning|keep\s+away|destroy\w*|fail\w*|crack\w*|attack\w*|damag\w*|craz\w*|delaminat\w*)\b",
    re.I,
)

def audit_target(
    target_text: str,
    idx: SourceIndex,
    target_dir: Optional[str] = None,
    default_entity: Optional[str] = None,
) -> Dict[str, object]:
    is_standard_doc = bool(
        re.search(
            r"^type:\s*(?:standard|command-reference|architecture-diagram|project-companion)\b",
            target_text[:500],
            re.IGNORECASE | re.MULTILINE,
        )
    )
    cleaned_lines = strip_non_claim_regions(target_text)
    supported: List[Dict[str, object]] = []
    unbacked: List[Dict[str, object]] = []
    tbd_offenders: List[Dict[str, object]] = []
    derived_num_units: Set[Tuple[float, str]] = set()
    derived_numbers: Set[float] = set()

    # 1. Parse Subagent Evidence Packets for Missing Anchors & Absent Sources
    packet_pattern = re.compile(
        r"===\s*Subagent Evidence Packet.*?===(.*?)(?=(?:===\s*Subagent Evidence Packet|\Z))",
        re.DOTALL | re.IGNORECASE,
    )
    for pm in packet_pattern.finditer(target_text):
        pkt_text = pm.group(1)
        pkt_offset = pm.start(1)
        bullet_re = re.compile(
            r"^[ \t]*-[ \t]+(\[(?:VERIFIED FACT|CAD TELEMETRY|CLI TELEMETRY|SPATIAL / DFM ADVISORY|TBD|CONFLICT)[^\]]*\].*?)(?=(?:^[ \t]*-[ \t]+\[|\Z))",
            re.MULTILINE | re.DOTALL,
        )
        for bm in bullet_re.finditer(pkt_text):
            b_chunk = bm.group(1)
            b_line = target_text[: pkt_offset + bm.start()].count("\n") + 1
            first_line = b_chunk.splitlines()[0].strip()

            is_fact_or_cad = bool(re.match(r"^\[(?:VERIFIED FACT|CAD TELEMETRY)\]", first_line, re.IGNORECASE))
            if is_fact_or_cad:
                has_source = bool(re.search(r"(?:Source:\s*|[\(\[][A-Za-z0-9_./-]+#(?:L)?\d+)", b_chunk, re.IGNORECASE))
                has_anchor = bool(re.search(r"Anchor:\s*\n\s*```", b_chunk, re.IGNORECASE))
                if not (has_source and has_anchor):
                    unbacked.append({
                        "line": b_line,
                        "type": "MISSING_EVIDENCE_ANCHOR",
                        "claim": f"{first_line} inside Evidence Packet missing Source: and Anchor: hunk",
                    })

            if re.match(r"^\[TBD", first_line, re.IGNORECASE):
                m_abs = re.search(r"Source:\s*([A-Za-z0-9_./-]+)\s*(?:\(ABSENT\)|\[ABSENT\])", b_chunk, re.IGNORECASE)
                if m_abs:
                    abs_path = m_abs.group(1)
                    info = idx.get_file_info(abs_path)
                    if not info:
                        unbacked.append({
                            "line": b_line,
                            "type": "ANCHOR_SOURCE_NOT_FOUND",
                            "claim": f"Cited absent source file `{abs_path}` not found in --sources",
                        })
                    else:
                        m_anc_abs = re.search(r"Anchor:\s*(?:`?\[ABSENT_IN_SOURCE\]`?|ABSENT_IN_SOURCE)", b_chunk, re.IGNORECASE)
                        if m_anc_abs:
                            supported.append({
                                "line": b_line,
                                "type": "VERIFIED_ABSENT_SOURCE",
                                "claim": f"`{abs_path}` (ABSENT)",
                            })
                        else:
                            unbacked.append({
                                "line": b_line,
                                "type": "MISSING_EVIDENCE_ANCHOR",
                                "claim": f"Missing Anchor: [ABSENT_IN_SOURCE] for absent source `{abs_path}`",
                            })

    # 2. Anchor Hunk Verification pass & Local Claim-to-Anchor Token Binding
    is_study_brief = bool(
        re.search(
            r"^(?:type:\s*['\"]?study-brief\b|status:\s*['\"]?(?:UNPROMOTED_STUDY_BRIEF|PROMOTED_ENGINEERING_BRIEF)\b)",
            target_text[:800],
            re.IGNORECASE | re.MULTILINE,
        )
    )
    declared_ext_refs: Set[str] = set()
    if is_study_brief and target_text.startswith("---"):
        _fm_ext_m = re.match(r"\A---\s*\n(.*?)\n---", target_text, flags=re.DOTALL)
        if _fm_ext_m:
            _fm_blk = _fm_ext_m.group(1)
            _m_inl = re.search(r"^external_references\s*:\s*\[(.*?)\]", _fm_blk, flags=re.MULTILINE | re.IGNORECASE)
            if _m_inl:
                for _rtok in _m_inl.group(1).split(","):
                    _rc = _rtok.strip().strip("'\"")
                    if _rc:
                        declared_ext_refs.add(_rc.upper())
            for _m_id in re.finditer(r"^\s*-\s*(?:id:\s*)?['\"]?([A-Za-z0-9._-]+)['\"]?", _fm_blk, flags=re.MULTILINE):
                declared_ext_refs.add(_m_id.group(1).upper())
    anchor_hunk_entities: Dict[int, Set[str]] = {}
    verified_anchor_hunk_lines: Set[int] = set()
    anchor_re = re.compile(
        r"(?:(?:Source:\s*`?|[\(\[]`?)(?P<path>[A-Za-z0-9_./-]+(?:\.[A-Za-z0-9]+)?)(?:#L|:)(?P<start>\d+)(?:[-–—](?:L)?(?P<end>\d+))?`?[\)\]]?)"
        r"[^\n]*\n\s*Anchor:\s*\n\s*```[^\n]*\n(?P<hunk>.*?\n)\s*```",
        re.DOTALL | re.IGNORECASE,
    )
    for am in anchor_re.finditer(target_text):
        anc_line_no = target_text[: am.start()].count("\n") + 1
        c_path = am.group("path")
        c_st = int(am.group("start"))
        c_en = int(am.group("end")) if am.group("end") else c_st
        c_hunk = am.group("hunk")
        info = idx.get_file_info(c_path)
        if not info:
            unbacked.append({"line": anc_line_no, "type": "ANCHOR_SOURCE_NOT_FOUND", "claim": f"Cited anchor file `{c_path}` not found in --sources"})
            continue
        if c_st > c_en:
            unbacked.append({"line": anc_line_no, "type": "INVERTED_LINE_RANGE", "claim": f"`{c_path}#L{c_st}-L{c_en}` (start {c_st} > end {c_en})"})
            continue
        if c_st < 1 or c_en > info.line_count:
            unbacked.append({"line": anc_line_no, "type": "ANCHOR_LINE_OUT_OF_BOUNDS", "claim": f"`{c_path}#L{c_st}-L{c_en}` exceeds file length ({info.line_count} lines)"})
            continue
        if info.frontmatter_range and (
            (c_st >= info.frontmatter_range[0] and c_st <= info.frontmatter_range[1])
            or (c_en >= info.frontmatter_range[0] and c_en <= info.frontmatter_range[1])
        ):
            unbacked.append({"line": anc_line_no, "type": "FRONTMATTER_CITATION_BLOCKED", "claim": f"Anchor `{c_path}#L{c_st}-L{c_en}` cites YAML frontmatter"})
            continue
        in_quarantine = False
        for q_st, q_en, q_title in info.quarantined_ranges:
            if not (c_en < q_st or c_st > q_en):
                unbacked.append({"line": anc_line_no, "type": "QUARANTINED_ZONE_CITATION", "claim": f"Anchor `{c_path}#L{c_st}-L{c_en}` cites quarantined zone '{q_title}'"})
                in_quarantine = True
                break
        if in_quarantine:
            continue
        preceding_text = target_text[: am.start()]
        pre_lines = preceding_text.splitlines()
        claim_lines = []
        for l in reversed(pre_lines):
            l_str = l.strip()
            if not l_str:
                if claim_lines:
                    break
                continue
            claim_lines.append(l_str)
            if l_str.startswith("- ") or l_str.startswith("* ") or re.match(r"^\d+\.", l_str):
                break
        claim_lines.reverse()
        claim_text = " ".join(claim_lines)
        warn_err = info.check_warning_context(c_st, c_en, claim_text + " " + c_hunk + " " + target_text[am.start():am.end()])
        if warn_err:
            unbacked.append({"line": anc_line_no, "type": "WARNING_CONTEXT_CITATION", "claim": f"Anchor `{c_path}#L{c_st}-L{c_en}`: {warn_err}"})
            continue
        disk_slice = info.lines[c_st - 1 : c_en]
        norm_disk = "\n".join(re.sub(r"\s+", " ", l).strip() for l in disk_slice if l.strip())
        norm_hunk = "\n".join(re.sub(r"\s+", " ", l).strip() for l in c_hunk.splitlines() if l.strip())
        if norm_disk != norm_hunk:
            unbacked.append({"line": anc_line_no, "type": "DOCTORED_ANCHOR_MISMATCH", "claim": f"Anchor hunk does not match actual disk slice in `{c_path}#L{c_st}-L{c_en}`"})
        else:

            claim_fasteners = [m.group(1) for m in METRIC_FASTENER_RE.finditer(claim_text)]
            claim_designators = []
            for m in DESIGNATOR_RE.finditer(claim_text):
                tok = m.group(1)
                if len(tok) >= 2 and tok.upper() not in ("OD", "ID", "PTFE", "CAD", "ABS", "ASA", "PC", "TPU"):
                    claim_designators.append(tok)
            claim_num_units = []
            for m in SINGLE_NUM_UNIT_RE.finditer(claim_text):
                v = parse_num(m.group(1))
                cu = canonicalize_unit(m.group(3), m.group(2))
                if cu:
                    claim_num_units.append((round(v, 6), cu, m.group(0).strip()))
            claim_backticks = []
            for m in BACKTICK_RE.finditer(claim_text):
                lit = m.group(1).strip()
                if (
                    not lit
                    or "#L" in lit
                    or re.search(r"\.[a-zA-Z0-9]{1,5}$", lit)
                    or lit.startswith("[TBD")
                    or re.match(
                        r"^\[(?:VERIFIED FACT|CAD TELEMETRY|CLI TELEMETRY|CONTEXT ANALOGY|SPATIAL / DFM ADVISORY|CONFLICT)\]$",
                        lit,
                        re.IGNORECASE,
                    )
                    or lit.startswith("http")
                    or not re.search(r"[A-Za-z0-9]", lit)
                ):
                    continue
                claim_backticks.append(lit)

            bound_scope_lines = info.lines if is_study_brief else disk_slice
            disk_slice_text = " ".join(bound_scope_lines) + " " + os.path.basename(c_path)
            disk_slice_low = disk_slice_text.lower()
            unbound_tokens = []

            for f in claim_fasteners:
                nf = normalize_fastener(f)
                if nf not in disk_slice_low.replace("×", "x") and f.lower() not in disk_slice_low:
                    unbound_tokens.append(f)

            for d in claim_designators:
                nd = normalize_designator(d)
                pat_d = rf"(?<![a-z0-9]){re.escape(nd)}(?![a-z0-9])"
                if not re.search(pat_d, disk_slice_low):
                    unbound_tokens.append(d)

            for v, cu, orig_str in claim_num_units:
                num_pat = rf"(?<![a-z0-9]){re.escape(f'{v:g}')}(?![a-z0-9])"
                found_unit = False
                if orig_str.lower() in disk_slice_low:
                    found_unit = True
                elif re.search(num_pat, disk_slice_text):
                    u_pats = [re.escape(cu)]
                    for u_raw, u_can in UNIT_ALIASES.items():
                        if u_can == cu:
                            u_pats.append(re.escape(u_raw))
                    unit_rx = rf"(?:^|[^a-z0-9])(?:{'|'.join(set(u_pats))})(?:$|[^a-z0-9])"
                    if re.search(unit_rx, disk_slice_low):
                        found_unit = True
                if not found_unit:
                    unbound_tokens.append(orig_str)

            for btok in claim_backticks:
                btok_low = btok.lower().strip("`'\"")
                if re.match(r"^\d+x?$", btok_low):
                    pat_b = rf"(?<![a-z0-9_]){re.escape(btok_low.rstrip('x'))}x?(?![a-z0-9_])"
                else:
                    pat_b = rf"(?<![a-z0-9_]){re.escape(btok_low)}(?![a-z0-9_])"
                if not re.search(pat_b, disk_slice_low):
                    unbound_tokens.append(f"`{btok}`")

            if unbound_tokens:
                unbacked.append({
                    "line": anc_line_no,
                    "type": "ANCHOR_CLAIM_UNBOUND",
                    "claim": f"Token(s) {', '.join(unbound_tokens)} claimed in bullet not found in disk slice `{c_path}#L{c_st}-L{c_en}`",
                })
            else:
                supported.append({"line": anc_line_no, "type": "VERIFIED_ANCHOR_HUNK", "claim": f"`{c_path}#L{c_st}-L{c_en}`"})
                hunk_start_ln = target_text[: am.start("hunk")].count("\n") + 1
                hunk_end_ln = target_text[: am.end("hunk")].count("\n") + 1
                for h_ln in range(hunk_start_ln, hunk_end_ln + 1):
                    verified_anchor_hunk_lines.add(h_ln)
                    if info.entity != "*":
                        anchor_hunk_entities[h_ln] = {info.entity}

    current_heading_entities: Optional[Set[str]] = None
    current_heading_level: int = 0
    in_evidence_packet = False
    in_theory_zone = False
    idx_known_entities: Set[str] = (
        set(idx.entity_num_units.keys())
        | set(idx.entity_fasteners.keys())
        | set(idx.entity_designators.keys())
        | set(idx.entity_raw_chunks.keys())
    ) - {"*"}
    default_active_entities: Optional[Set[str]] = None
    ambiguous_umbrella_projects: Optional[Set[str]] = None
    raw_def_ent = (default_entity or "").strip().strip("'\"")
    fm_proj_raw = ""
    fm_ent_raw = ""
    if target_text.startswith("---"):
        fm_m = re.match(r"\A---\s*\n(.*?)\n---", target_text, flags=re.DOTALL)
        if fm_m:
            fm_p = re.search(r"^(?:project|parent_note)\s*:\s*(.+)$", fm_m.group(1), flags=re.MULTILINE | re.I)
            fm_e = re.search(r"^entity\s*:\s*(.+)$", fm_m.group(1), flags=re.MULTILINE | re.I)
            if fm_p:
                fm_proj_raw = fm_p.group(1).strip().strip("'\"")
            if fm_e:
                fm_ent_raw = fm_e.group(1).strip().strip("'\"")

    def _resolve_candidate_entities(cand_raw: str) -> Optional[Set[str]]:
        if not cand_raw:
            return None
        det_c = detect_entities_in_text(cand_raw, idx_known_entities, extra_aliases=idx.dynamic_aliases)
        if det_c:
            return det_c
        norm_c = cand_raw.lower().replace("-", "_").replace(" ", "_")
        canon_c = (
            idx.dynamic_aliases.get(norm_c)
            or idx.dynamic_aliases.get(norm_c.replace("_", ""))
            or ENTITY_ALIASES.get(norm_c, canonicalize_entity_token(norm_c))
        )
        if canon_c in idx_known_entities:
            return {canon_c}
        return None

    for cand in (raw_def_ent, fm_proj_raw, fm_ent_raw):
        resolved_def = _resolve_candidate_entities(cand)
        if resolved_def:
            default_active_entities = resolved_def
            break
    if default_active_entities is None:
        for cand in (raw_def_ent, fm_ent_raw):
            if not cand:
                continue
            norm_u = cand.lower().replace("-", "_").replace(" ", "_")
            umb = idx.ambiguous_umbrellas.get(norm_u) or idx.ambiguous_umbrellas.get(norm_u.replace("_", ""))
            if umb:
                ambiguous_umbrella_projects = umb
                raw_def_ent = cand
                break

    def _is_speculative_tbd(tbd_text: str, ent_scope: Optional[Set[str]]) -> bool:
        if re.search(r"\bCONFLICT\b", tbd_text, re.IGNORECASE) or INERT_META_TBD_RE.match(tbd_text):
            return False
        if re.search(
            r"\b(?:recommend\w*|typically|usually|suggest\w*|advis\w*|standard\s+is|ideally|default\s+to|approx\w*|around\s+\d|e\.g\.\s*\d|likely|probabl\w*|assum\w*|estimat\w*|nominal\w*)\b",
            tbd_text,
            re.IGNORECASE,
        ):
            return True
        for m_s in SHORE_RE.finditer(tbd_text):
            if not idx.has_shore(m_s.group(0)):
                return True
        for m_f in METRIC_FASTENER_RE.finditer(tbd_text):
            if not idx.has_fastener(m_f.group(1), entities=ent_scope)[0]:
                return True
        for m_r in RANGE_NUM_UNIT_RE.finditer(tbd_text):
            n1, u1, n2, u2 = m_r.group(1), m_r.group(2), m_r.group(3), m_r.group(4)
            cu2 = canonicalize_unit(u2, " ")
            cu1 = canonicalize_unit(u1, " ") if u1 else cu2
            if (cu1 and not idx.has_num_unit(parse_num(n1), cu1, entities=ent_scope)[0]) or (
                cu2 and not idx.has_num_unit(parse_num(n2), cu2, entities=ent_scope)[0]
            ):
                return True
        for m_u in SINGLE_NUM_UNIT_RE.finditer(tbd_text):
            cu = canonicalize_unit(m_u.group(3), m_u.group(2))
            if cu and not idx.has_num_unit(parse_num(m_u.group(1)), cu, entities=ent_scope)[0]:
                return True
        return False

    for line_no, ln, tbds in cleaned_lines:
        line_sup_start = len(supported)
        if "=== Subagent Evidence Packet" in ln:
            in_evidence_packet = True
        elif ln.strip().startswith("==="):
            in_evidence_packet = False

        hm = HEADING_LEVEL_RE.match(ln.strip())
        if hm:
            h_lvl = len(hm.group(1))
            h_ents = detect_entities_in_text(ln, idx_known_entities, extra_aliases=idx.dynamic_aliases)
            if h_ents:
                current_heading_entities = h_ents
                current_heading_level = h_lvl
            elif h_lvl <= current_heading_level or h_lvl <= 2:
                current_heading_entities = None
                current_heading_level = 0

        line_entities = detect_entities_in_text(ln, idx_known_entities, extra_aliases=idx.dynamic_aliases)
        if is_standard_doc and not in_evidence_packet:
            active_entities = None
        else:
            if line_entities:
                active_entities = line_entities
            elif line_no in anchor_hunk_entities:
                active_entities = anchor_hunk_entities[line_no]
            elif current_heading_entities:
                active_entities = current_heading_entities
            elif default_active_entities:
                active_entities = default_active_entities
            else:
                active_entities = None
        active_ent = sorted(active_entities)[0] if active_entities else None

        if line_no not in verified_anchor_hunk_lines:
            for t in tbds:
                tbd_offenders.append({"line": line_no, "marker": t})
                if _is_speculative_tbd(t, active_entities):
                    unbacked.append(
                        {
                            "line": line_no,
                            "type": "TBD_SPECULATIVE_GUESS",
                            "claim": t,
                        }
                    )
        if not ln.strip():
            continue

        line_has_valid_ext_science = False
        if is_study_brief:
            if re.search(r"<!--\s*FIRST-PRINCIPLES-THEORY:START\s*-->", ln, re.IGNORECASE):
                in_theory_zone = True
                continue
            if re.search(r"<!--\s*FIRST-PRINCIPLES-THEORY:END\s*-->", ln, re.IGNORECASE):
                in_theory_zone = False
                continue
            ext_ref_hits = [m_er.group(1).strip() for m_er in re.finditer(r"\[EXTERNAL-REF:\s*([A-Za-z0-9._-]+)\s*\]", ln, re.IGNORECASE)]
            if ext_ref_hits and not in_theory_zone:
                undeclared = [r_id for r_id in ext_ref_hits if r_id.upper() not in declared_ext_refs]
                for bad_id in undeclared:
                    unbacked.append({
                        "line": line_no,
                        "type": "UNDECLARED_EXTERNAL_REF_ID",
                        "claim": f"[EXTERNAL-REF: {bad_id}] is not declared in YAML frontmatter `external_references`",
                    })
                if not undeclared and re.search(r"\[EXTERNAL\s+SCIENCE\]", ln, re.IGNORECASE):
                    line_has_valid_ext_science = True
            ln = re.sub(
                r"`?\[(?:EXTERNAL-REF:\s*[A-Za-z0-9._-]+|EXTERNAL\s+SCIENCE|MEMORY\s+GUARDRAIL:\s*[A-Za-z0-9._-]+)\]`?",
                " ",
                ln,
                flags=re.IGNORECASE,
            )

        # Polarity / Safety Inversion Check (fast substring pre-filter + lazy negation check)
        ln_low = ln.lower()
        has_loctite = (
            ("loctite" in ln_low or "threadlocker" in ln_low)
            and bool(_SAFETY_LOCTITE_RE.search(ln))
        )
        has_incompatible_plastic = (
            bool(_SAFETY_INCOMPAT_PLASTIC_RE.search(ln)) if has_loctite else False
        )
        has_red_threadlocker = (
            ("loctite" in ln_low or "threadlocker" in ln_low)
            and bool(_SAFETY_RED_TL_RE.search(ln))
        )
        has_metal_torque = (
            ("torque" in ln_low or "tighten" in ln_low)
            and bool(_SAFETY_TORQUE_VERB_RE.search(ln))
            and bool(_SAFETY_METAL_TORQUE_RE.search(ln))
        )
        has_plastic = (
            bool(_SAFETY_PLASTIC_RE.search(ln)) if has_metal_torque else False
        )
        if (has_loctite and has_incompatible_plastic) or has_red_threadlocker or (has_plastic and has_metal_torque):
            has_negation = bool(_SAFETY_NEGATION_RE.search(ln))
            if has_loctite and has_incompatible_plastic and not has_negation:
                unbacked.append({
                    "line": line_no,
                    "type": "SAFETY_POLARITY_INVERSION",
                    "claim": f"Prohibited application of anaerobic threadlocker onto printed polymer ({ln.strip()})",
                })
            elif has_red_threadlocker and not has_negation:
                unbacked.append({
                    "line": line_no,
                    "type": "SAFETY_POLARITY_INVERSION",
                    "claim": f"Prohibited application of high-strength / red threadlocker ({ln.strip()})",
                })
            elif has_plastic and has_metal_torque and not has_negation:
                unbacked.append({
                    "line": line_no,
                    "type": "SAFETY_POLARITY_INVERSION",
                    "claim": f"Prohibited torquing fasteners into printed polymer to metal specs ({ln.strip()})",
                })

        # 0. Deterministic Arithmetic Calculations (`[CALC: 120W / 24V = 5.0A]`)
        calc_spans: List[Tuple[int, int]] = []
        for m in CALC_MARKER_RE.finditer(ln):
            calc_spans.append(m.span())
            raw_calc = m.group(1).strip()
            if (not re.search(r"\d", raw_calc) and (raw_calc in ("...", "…") or "<" in raw_calc or "…" in raw_calc or "..." in raw_calc)) or (
                is_standard_doc and (raw_calc in ("...", "…") or "<" in raw_calc or "…" in raw_calc or "..." in raw_calc)
            ):
                continue
            ok, tag, d_pair, d_num = verify_calc_marker(
                raw_calc, idx, require_source_operands=not (in_theory_zone or line_has_valid_ext_science)
            )
            if ok and not in_theory_zone:
                if d_pair is not None:
                    derived_num_units.add(d_pair)
                if d_num is not None:
                    derived_numbers.add(d_num)
            rec = {"line": line_no, "type": tag, "claim": m.group(0)}
            (supported if ok else unbacked).append(rec)
        if calc_spans:
            chars = list(ln)
            for st, en in calc_spans:
                for i in range(st, en):
                    chars[i] = " "
            ln = "".join(chars)

        if in_theory_zone or line_has_valid_ext_science:
            continue

        # 1. Backticked Identifiers (`*.stl`, `*.cfg`, `PF7`, `D33:I34`, etc.)
        id_backtick_spans: List[Tuple[int, int]] = []
        unquoted_chars = list(ln)
        for m in BACKTICK_RE.finditer(ln):
            lit = m.group(1).strip()
            if (
                not lit
                or lit.startswith("[TBD")
                or re.match(
                    r"^\[(?:VERIFIED FACT|CAD TELEMETRY|CLI TELEMETRY|CONTEXT ANALOGY|SPATIAL / DFM ADVISORY|CONFLICT)\]$",
                    lit,
                    re.IGNORECASE,
                )
                or not re.search(r"[A-Za-z0-9]", lit)
            ):
                id_backtick_spans.append(m.span())
                continue
            if (lit.startswith('"') and lit.endswith('"')) or (lit.startswith("'") and lit.endswith("'")):
                id_backtick_spans.append(m.span())
                continue

            # Backticked bare counts (`578x`, `437`, `73,893`) or all-digit git commit SHAs (`2706629`)
            m_cnt = re.match(r"^([+-]?\d+(?:,\d{3})*(?:\.\d+)?)x?$", lit, re.IGNORECASE)
            if m_cnt:
                id_backtick_spans.append(m.span())
                cval = round(parse_num(m_cnt.group(1)), 6)
                ok_cnt = (cval == 0.0) or (cval in idx.numbers_all) or (cval in derived_numbers)
                if not ok_cnt and idx.has_git_roots and re.match(r"^\d{7,40}$", lit):
                    ok_sha, err_sha = idx.check_git_sha(lit, entities=active_entities)
                    if ok_sha:
                        supported.append({"line": line_no, "type": "GIT_COMMIT_SHA", "claim": f"`{lit}`"})
                        continue
                    elif (err_sha and err_sha.startswith("CROSS_ENTITY_BORROWING")) or re.search(
                        r"\b(?:commit|sha|git|revision|head)\b", ln, re.IGNORECASE
                    ):
                        unbacked.append({"line": line_no, "type": err_sha or "UNVERIFIED_GIT_COMMIT_SHA", "claim": f"`{lit}`"})
                        continue
                rec_cnt = {"line": line_no, "type": "NUMERIC_COUNT", "claim": f"`{lit}`"}
                (supported if ok_cnt else unbacked).append(rec_cnt)
                continue

            # Backticked bare numeric ranges (`13–26`, `3–17`, `1–2`)
            m_brng = re.match(
                r"^([+-]?\d+(?:,\d{3})*(?:\.\d+)?)\s*(?:to|-|–|—)\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?)$",
                lit,
                re.IGNORECASE,
            )
            if m_brng:
                id_backtick_spans.append(m.span())
                v1 = round(parse_num(m_brng.group(1)), 6)
                v2 = round(parse_num(m_brng.group(2)), 6)
                ok_br = ((v1 in idx.numbers_all) or (v1 in derived_numbers)) and (
                    (v2 in idx.numbers_all) or (v2 in derived_numbers)
                )
                rec_br = {"line": line_no, "type": "NUMERIC_RANGE", "claim": f"`{lit}`"}
                (supported if ok_br else unbacked).append(rec_br)
                continue

            # Backticked file/line provenance citations (`README.md:10-14`, `BOM.md#L46`, `System_Control.cfg#L11-L16`)
            m_prov = re.match(
                r"^(?:HEAD:)?([A-Za-z0-9_./-]+(?:\.[A-Za-z0-9]+|/)|(?:[A-Za-z0-9_./-]+/)?(?:LICENSE|CNAME))(?::(\d[\d,-]*)|#L(\d[\d,L-]*))?$",
                lit,
            )
            if m_prov:
                cited_rel = m_prov.group(1)
                line_spec = m_prov.group(2) or m_prov.group(3) or ""
                if cited_rel.endswith("/"):
                    ok_dir = any(
                        is_allowed_provenance_fs_candidate(
                            os.path.join(sd, cited_rel.rstrip("/")), sd, False, idx, expect_dir=True
                        )
                        or is_allowed_provenance_fs_candidate(
                            os.path.join(os.path.dirname(sd), cited_rel.rstrip("/")), sd, True, idx, expect_dir=True
                        )
                        for sd in idx.source_dirs
                    ) or idx.has_backtick_literal(lit)[0]
                    if ok_dir:
                        id_backtick_spans.append(m.span())
                        supported.append({"line": line_no, "type": "PROVENANCE_DIR", "claim": f"`{lit}`"})
                        continue
                elif ":" in lit or "#L" in lit or lit.startswith("HEAD:") or "/" in cited_rel or cited_rel in ("LICENSE", "CNAME"):
                    bname_low = os.path.basename(cited_rel).lower()
                    ok_cit = (
                        (bname_low in idx.source_basenames)
                        or any(
                            is_allowed_provenance_fs_candidate(os.path.join(sd, cited_rel), sd, False, idx)
                            or is_allowed_provenance_fs_candidate(os.path.join(os.path.dirname(sd), cited_rel), sd, True, idx)
                            for sd in idx.source_dirs
                        )
                        or idx.has_backtick_literal(lit, entities=active_entities)[0]
                    )
                    if ok_cit and line_spec:
                        spans: List[Tuple[int, int]] = []
                        inverted_err = False
                        for seg_raw in line_spec.split(","):
                            seg_s = seg_raw.strip()
                            if not seg_s:
                                continue
                            m_seg = re.match(r"^L?(\d+)(?:[-–—]L?(\d+))?$", seg_s, re.IGNORECASE)
                            if m_seg:
                                s_i = int(m_seg.group(1))
                                e_i = int(m_seg.group(2)) if m_seg.group(2) else s_i
                                if s_i > e_i:
                                    inverted_err = True
                                    ok_cit = False
                                    id_backtick_spans.append(m.span())
                                    unbacked.append({"line": line_no, "type": "INVERTED_LINE_RANGE", "claim": f"`{lit}` (start {s_i} > end {e_i})"})
                                    break
                                spans.append((s_i, e_i))
                            else:
                                nums_s = [int(n) for n in re.findall(r"\d+", seg_s)]
                                if nums_s:
                                    spans.append((min(nums_s), max(nums_s)))
                        if inverted_err:
                            continue
                        if not spans:
                            spans = [(1, 1)]

                        info = idx.get_file_info(cited_rel) or idx.get_file_info(bname_low)
                        if not info:
                            ok_cit, _ = idx.has_backtick_literal(lit, entities=active_entities)
                        else:
                            fm_blocked = False
                            q_blocked = False
                            warn_blocked = False
                            for st_ln, en_ln in spans:
                                if st_ln < 1 or en_ln > info.line_count:
                                    ok_cit = False
                                    break
                                if info.frontmatter_range and (
                                    (st_ln >= info.frontmatter_range[0] and st_ln <= info.frontmatter_range[1])
                                    or (en_ln >= info.frontmatter_range[0] and en_ln <= info.frontmatter_range[1])
                                ):
                                    ok_cit = False
                                    fm_blocked = True
                                    id_backtick_spans.append(m.span())
                                    unbacked.append({
                                        "line": line_no,
                                        "type": "FRONTMATTER_CITATION_BLOCKED",
                                        "claim": f"`{lit}` (lines {st_ln}..{en_ln} fall within YAML frontmatter {info.frontmatter_range[0]}..{info.frontmatter_range[1]})",
                                    })
                                    break
                                for q_st, q_en, q_title in info.quarantined_ranges:
                                    if not (en_ln < q_st or st_ln > q_en):
                                        ok_cit = False
                                        q_blocked = True
                                        id_backtick_spans.append(m.span())
                                        unbacked.append({
                                            "line": line_no,
                                            "type": "QUARANTINED_ZONE_CITATION",
                                            "claim": f"`{lit}` (lines {st_ln}..{en_ln} fall within quarantined ledger '{q_title}')",
                                        })
                                        break
                                if q_blocked:
                                    break
                                claim_ctx_window = " ".join(
                                    cl[1] for cl in cleaned_lines[max(0, line_no - 3) : min(len(cleaned_lines), line_no + 2)]
                                )
                                warn_err = info.check_warning_context(st_ln, en_ln, claim_ctx_window)
                                if warn_err:
                                    ok_cit = False
                                    warn_blocked = True
                                    id_backtick_spans.append(m.span())
                                    unbacked.append({
                                        "line": line_no,
                                        "type": "WARNING_CONTEXT_CITATION",
                                        "claim": f"`{lit}`: {warn_err}",
                                    })
                                    break
                            if fm_blocked or q_blocked or warn_blocked:
                                continue

                    if ok_cit:
                        id_backtick_spans.append(m.span())
                        supported.append({"line": line_no, "type": "PROVENANCE_REF", "claim": f"`{lit}`"})
                        continue
                    else:
                        id_backtick_spans.append(m.span())
                        unbacked.append({"line": line_no, "type": "UNBACKED_PROVENANCE_REF", "claim": f"`{lit}`"})
                        continue

            # Backticked companion media/diagram filenames (`Diagram.png`, `Topology.svg`) sitting alongside --target
            if (
                target_dir
                and re.match(r"^[A-Za-z0-9_.-]+\.(?:png|svg|jpg|jpeg|webp|pdf)$", lit, re.IGNORECASE)
                and os.path.isfile(os.path.join(target_dir, lit))
            ):
                id_backtick_spans.append(m.span())
                supported.append({"line": line_no, "type": "COMPANION_ASSET_REF", "claim": f"`{lit}`"})
                continue

            # Backticked local filesystem paths (`/workspace/...`)
            if lit.startswith("/") and lit.count("/") >= 2 and " " not in lit:
                id_backtick_spans.append(m.span())
                ok_fp = os.path.exists(lit.rstrip("/")) or idx.has_backtick_literal(lit)[0]
                rec_fp = {"line": line_no, "type": "FILESYSTEM_PATH", "claim": f"`{lit}`"}
                (supported if ok_fp else unbacked).append(rec_fp)
                continue

            if " " not in lit and idx.has_git_roots and re.match(r"^(?:HEAD:)?[0-9a-f]{7,40}$", lit, re.IGNORECASE):
                ok_sha_pre, err_sha_pre = idx.check_git_sha(lit, entities=active_entities)
                has_git_ctx_pre = lit.lower().startswith("head:") or bool(
                    re.search(r"\b(?:commit|sha|git|revision|head)\b", ln, re.IGNORECASE)
                )
                if ok_sha_pre:
                    id_backtick_spans.append(m.span())
                    supported.append({"line": line_no, "type": "GIT_COMMIT_SHA", "claim": f"`{lit}`"})
                    continue
                if (err_sha_pre and err_sha_pre.startswith("CROSS_ENTITY_BORROWING")) or has_git_ctx_pre:
                    id_backtick_spans.append(m.span())
                    unbacked.append({"line": line_no, "type": err_sha_pre or "UNVERIFIED_GIT_COMMIT_SHA", "claim": f"`{lit}`"})
                    continue

            if re.match(r"^[<>≤≥~≈±Øø⌀]?\s*\d", lit) and (SINGLE_NUM_UNIT_RE.search(lit) or RANGE_NUM_UNIT_RE.search(lit)):
                unquoted_chars[m.start()] = " "
                unquoted_chars[m.end() - 1] = " "
                continue

            # Exempt report/finding/section labels (`DEF-01`, `OPEN-02`, `LIN-<12hex>`, `PASS`), bare installed Homunculus oracle basenames, and unquote multi-word prose backticks
            if re.match(
                r"^(?:(?:DEF|FINDING|ISSUE|CRIT|WARN|ERR|OPEN|SOLVED|PROTOCOL|CHECK|GATE|STEP|STAGE|PHASE|ROUND|TIER|MODE|PART|ITEM|SEC|ROW|COL)[-_\s]?\d+[A-Za-z]?|LIN-[0-9a-f]{12}|PASS|FAIL|WARN|BLOCKED|SYNCED|CLEAN|OK|YES|NO|NONE|N/A|TBD|CONFLICT|DRIFT_DETECTED|CACHE_VALID|CACHE_STALE|IN_ASSEMBLY_STEP|STL_ONLY)$",
                lit,
                re.IGNORECASE,
            ) or ("/" not in lit and "\\" not in lit and lit.lower() in installed_homunculus_script_basenames()):
                id_backtick_spans.append(m.span())
                continue

            if " " in lit:
                unquoted_chars[m.start()] = " "
                unquoted_chars[m.end() - 1] = " "
                continue

            ok, err_code = idx.has_backtick_literal(lit, entities=active_entities)
            if ok:
                id_backtick_spans.append(m.span())
                supported.append({"line": line_no, "type": "LITERAL_ID", "claim": f"`{lit}`"})
                continue
            if err_code and err_code.startswith("CROSS_ENTITY_BORROWING"):
                id_backtick_spans.append(m.span())
                unbacked.append({"line": line_no, "type": err_code, "claim": f"`{lit}`"})
                continue
            if idx.has_git_roots and re.match(r"^(?:HEAD:)?[0-9a-f]{7,40}$", lit, re.IGNORECASE):
                ok_sha, err_sha = idx.check_git_sha(lit, entities=active_entities)
                has_git_ctx = lit.lower().startswith("head:") or bool(
                    re.search(r"\b(?:commit|sha|git|revision|head)\b", ln, re.IGNORECASE)
                )
                if ok_sha:
                    id_backtick_spans.append(m.span())
                    supported.append({"line": line_no, "type": "GIT_COMMIT_SHA", "claim": f"`{lit}`"})
                    continue
                elif (err_sha and err_sha.startswith("CROSS_ENTITY_BORROWING")) or has_git_ctx:
                    id_backtick_spans.append(m.span())
                    unbacked.append({"line": line_no, "type": err_sha or "UNVERIFIED_GIT_COMMIT_SHA", "claim": f"`{lit}`"})
                    continue
            if re.match(r"^!?[Pp][A-Za-z]\d+$", lit) or re.search(r"\.(?:stl|step|stp|3mf|cfg|py|sh|ps1|json|yaml|yml|toml|xlsx|csv)$", lit, re.IGNORECASE):
                id_backtick_spans.append(m.span())
                unbacked.append({"line": line_no, "type": err_code or "LITERAL_ID", "claim": f"`{lit}`"})
                continue
            unquoted_chars[m.start()] = " "
            unquoted_chars[m.end() - 1] = " "
            continue

        for st, en in id_backtick_spans:
            for i in range(st, en):
                unquoted_chars[i] = " "
        prose_ln = "".join(unquoted_chars)

        # 1b. Unbackticked Git Commit Citations (`commit 2706629`, `commit 1a2b3c4`, `SHA deadbeef0`, `revision #1a2b3c4`)
        if idx.has_git_roots and re.search(r"\b(?:commit|sha|revision|hash|rev)\s+#?[0-9a-f]{7,40}\b", prose_ln, re.IGNORECASE):
            sha_spans: List[Tuple[int, int]] = []
            for m_cs in re.finditer(r"\b(?:commit|sha|revision|hash|rev)\s+#?([0-9a-f]{7,40})\b", prose_ln, re.IGNORECASE):
                sha_tok = m_cs.group(1)
                sha_spans.append(m_cs.span(1))
                ok_cs, err_cs = idx.check_git_sha(sha_tok, entities=active_entities)
                if ok_cs:
                    supported.append({"line": line_no, "type": "GIT_COMMIT_SHA", "claim": sha_tok})
                else:
                    unbacked.append({"line": line_no, "type": err_cs or "UNVERIFIED_GIT_COMMIT_SHA", "claim": sha_tok})
            if sha_spans:
                chars_s = list(prose_ln)
                for st_s, en_s in sha_spans:
                    for i_s in range(st_s, en_s):
                        chars_s[i_s] = " "
                prose_ln = "".join(chars_s)

        # 2. Metric Fasteners (M3x5x4mm, M3x8mm, M5x12)
        fastener_spans: List[Tuple[int, int]] = []
        for m in METRIC_FASTENER_RE.finditer(prose_ln):
            f_tok = m.group(1)
            fastener_spans.append(m.span())
            ok, err_f = idx.has_fastener(f_tok, entities=active_entities)
            rec = {"line": line_no, "type": err_f or "FASTENER_SPEC", "claim": f_tok}
            (supported if ok else unbacked).append(rec)

        if fastener_spans:
            chars = list(prose_ln)
            for st, en in fastener_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        # 2b. Underspecified Fastener Callouts in Numbered Assembly Steps
        if re.match(r"^\s*\d+\.\s+", ln) and not tbds:
            for m_uf in UNDERSPECIFIED_STEP_FASTENER_RE.finditer(prose_ln):
                unbacked.append(
                    {
                        "line": line_no,
                        "type": "UNDERSPECIFIED_FASTENER_DODGE",
                        "claim": m_uf.group(0).strip(),
                    }
                )

        # 3. Shore Durometer (95A, 85A, 60D)
        shore_spans: List[Tuple[int, int]] = []
        for m in SHORE_RE.finditer(prose_ln):
            s_tok = m.group(0)
            shore_spans.append(m.span())
            ok = idx.has_shore(s_tok)
            rec = {"line": line_no, "type": "SHORE_HARDNESS", "claim": s_tok}
            (supported if ok else unbacked).append(rec)
        if shore_spans:
            chars = list(prose_ln)
            for st, en in shore_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        # 4. Technical Designators (Cat6A, OS2, Loctite 243, 1/8 NPT, TPN##, etc.)
        desig_spans: List[Tuple[int, int]] = []
        for m in DESIGNATOR_RE.finditer(prose_ln):
            d_tok = m.group(1)
            desig_spans.append(m.span())
            ok, err_d = idx.has_designator(d_tok, entities=active_entities)
            rec = {"line": line_no, "type": err_d or "DESIGNATOR", "claim": d_tok}
            (supported if ok else unbacked).append(rec)
        if desig_spans:
            chars = list(prose_ln)
            for st, en in desig_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        # 5. Numeric Ranges + Units ("50 to 70 grams", "1.0 to 1.5 Nm")
        range_spans: List[Tuple[int, int]] = []
        for m in RANGE_NUM_UNIT_RE.finditer(prose_ln):
            n1, u1, n2, u2 = m.group(1), m.group(2), m.group(3), m.group(4)
            cu2 = canonicalize_unit(u2, " ") or UNIT_ALIASES.get(re.sub(r"\s+", " ", u2.lower().strip()))
            cu1 = (
                canonicalize_unit(u1, " ") or UNIT_ALIASES.get(re.sub(r"\s+", " ", u1.lower().strip()))
            ) if u1 else cu2
            if cu1 and cu2:
                range_spans.append(m.span())
                v1, v2 = parse_num(n1), parse_num(n2)
                ok1 = idx.has_num_unit(v1, cu1, entities=active_entities)[0] or ((round(v1, 6), cu1) in derived_num_units)
                ok2 = idx.has_num_unit(v2, cu2, entities=active_entities)[0] or ((round(v2, 6), cu2) in derived_num_units)
                rec = {"line": line_no, "type": "RANGE_QUANTITY", "claim": m.group(0).strip()}
                (supported if (ok1 and ok2) else unbacked).append(rec)
        if range_spans:
            chars = list(prose_ln)
            for st, en in range_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        # 6. Spelled-Out Number + Unit ("two-meter", "sixty grams")
        for m in SPELLED_NUM_UNIT_RE.finditer(prose_ln):
            w_str, u_str = m.group(1).lower(), m.group(2)
            cu = canonicalize_unit(u_str, "")
            if cu and w_str in WORD_NUMBERS:
                v_w = WORD_NUMBERS[w_str]
                ok = idx.has_num_unit(v_w, cu, entities=active_entities)[0] or ((round(v_w, 6), cu) in derived_num_units)
                rec = {"line": line_no, "type": "SPELLED_QUANTITY", "claim": m.group(0).strip()}
                (supported if ok else unbacked).append(rec)

        # 6b. Qualified Number + Unit ("100% infill", "4mm internal diameter", "Infill: 40%")
        is_unspecified_stmt = bool(
            re.search(
                r"\b(?:is|are|was|were|remains?)\s+not\s+(?:specified|defined|known|determined|provided)\b|\bnot\s+specified\s+in\b",
                prose_ln,
                re.IGNORECASE,
            )
        )
        qual_spans: List[Tuple[int, int]] = []
        if not is_unspecified_stmt:
            for m in QUALIFIED_NUM_UNIT_RE.finditer(prose_ln):
                n_str, sep, u_str, q_str = m.group(1), m.group(2), m.group(3), m.group(4)
                cu = canonicalize_unit(u_str, sep)
                grp = map_qualifier_group(q_str)
                if cu and grp:
                    qual_spans.append(m.span())
                    ok, err_q = idx.has_qualified_num_unit(parse_num(n_str), cu, grp, entities=active_entities)
                    rec = {"line": line_no, "type": err_q or f"QUALIFIED_QUANTITY({grp.upper()})", "claim": m.group(0).strip()}
                    (supported if ok else unbacked).append(rec)

        if qual_spans:
            chars = list(prose_ln)
            for st, en in qual_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        rev_spans: List[Tuple[int, int]] = []
        if not is_unspecified_stmt:
            for m in REVERSE_QUALIFIED_RE.finditer(prose_ln):
                q_str, n_str, sep, u_str = m.group(1), m.group(2), m.group(3), m.group(4)
                cu = canonicalize_unit(u_str, sep)
                grp = map_qualifier_group(q_str)
                if cu and grp:
                    rev_spans.append(m.span())
                    ok, err_rq = idx.has_qualified_num_unit(parse_num(n_str), cu, grp, entities=active_entities)
                    rec = {"line": line_no, "type": err_rq or f"QUALIFIED_QUANTITY({grp.upper()})", "claim": m.group(0).strip()}
                    (supported if ok else unbacked).append(rec)

        if rev_spans:
            chars = list(prose_ln)
            for st, en in rev_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        # 7. Single Number + Unit ("70 kPa", "0.20mm", "250°C", "5,040 FT", "20AWG")
        single_unit_spans: List[Tuple[int, int]] = []
        for m in SINGLE_NUM_UNIT_RE.finditer(prose_ln):
            n_str, sep, u_str = m.group(1), m.group(2), m.group(3)
            cu = canonicalize_unit(u_str, sep)
            if not cu:
                continue
            single_unit_spans.append(m.span())
            val = parse_num(n_str)
            ok, err_u = idx.has_num_unit(val, cu, entities=active_entities)
            if not ok and ((round(val, 6), cu) in derived_num_units):
                ok = True
                err_u = None
            rec = {"line": line_no, "type": err_u or "QUANTITY_UNIT", "claim": m.group(0).strip()}
            (supported if ok else unbacked).append(rec)
        if single_unit_spans:
            chars = list(prose_ln)
            for st, en in single_unit_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        # 8. Unbackticked Count Phrases & Hyphenated Count Modifiers ("7 Custom Skills", "2,947-post", "11-Gate")
        hyph_spans: List[Tuple[int, int]] = []
        for m in HYPHENATED_COUNT_RE.finditer(prose_ln):
            if COUNT_PREFIX_EXCLUDE_RE.search(prose_ln[: m.start()]):
                continue
            hyph_spans.append(m.span())
            cval = round(parse_num(m.group(1)), 6)
            if cval == 0.0:
                continue
            cnoun = normalize_counted_noun(m.group(2))
            ok_hc, err_hc = idx.has_counted_entity(cval, cnoun, entities=active_entities)
            if not ok_hc and (cval in derived_numbers) and not err_hc:
                ok_hc = True
            rec_hc = {"line": line_no, "type": err_hc or f"COUNTED_MODIFIER({cnoun.upper()})", "claim": m.group(0).strip()}
            (supported if ok_hc else unbacked).append(rec_hc)
        if hyph_spans:
            chars = list(prose_ln)
            for st, en in hyph_spans:
                for i in range(st, en):
                    chars[i] = " "
            prose_ln = "".join(chars)

        for m in COUNTED_NOUN_RE.finditer(prose_ln):
            if COUNT_PREFIX_EXCLUDE_RE.search(prose_ln[: m.start()]):
                continue
            mods = [w.lower() for w in m.group(2).split() if w.strip()]
            if any(w in COUNT_MODIFIER_STOPWORDS for w in mods):
                continue
            cval = round(parse_num(m.group(1)), 6)
            if cval == 0.0:
                continue
            cnoun = normalize_counted_noun(m.group(3))
            ok_cn, err_cn = idx.has_counted_entity(cval, cnoun, entities=active_entities)
            if not ok_cn and (cval in derived_numbers) and not err_cn:
                ok_cn = True
            rec_cn = {
                "line": line_no,
                "type": err_cn or f"COUNTED_ENTITY({cnoun.upper()})",
                "claim": re.sub(r"\s+", " ", m.group(0).strip()),
            }
            (supported if ok_cn else unbacked).append(rec_cn)

        if (
            ambiguous_umbrella_projects
            and active_entities is None
            and not is_standard_doc
            and len(supported) > line_sup_start
        ):
            scoped_claims = [
                rec
                for rec in supported[line_sup_start:]
                if rec["type"] in ("LITERAL_ID", "FASTENER_SPEC", "QUANTITY_UNIT", "RANGE_UNIT")
                or str(rec["type"]).startswith(("QUALIFIED_", "COUNTED_"))
            ]
            if scoped_claims:
                unbacked.append(
                    {
                        "line": line_no,
                        "type": "CROSS_ENTITY_BORROWING",
                        "claim": (
                            f"Ambiguous umbrella entity '{raw_def_ent}' spans multiple indexed projects "
                            f"{sorted(ambiguous_umbrella_projects)}; attribute project explicitly on claim/heading "
                            f"({scoped_claims[0]['claim']})"
                        ),
                    }
                )

    if is_study_brief and tbd_offenders:
        for t_off in tbd_offenders:
            t_raw = str(t_off.get("marker", ""))
            if re.search(r"\bCONFLICT\b", t_raw, re.IGNORECASE) or INERT_META_TBD_RE.match(t_raw.strip()):
                continue
            m_inner = re.match(r"^\[(?:TBD|TODO|UNVERIFIED):\s*(.+)\]$", t_raw.strip(), re.IGNORECASE)
            if not m_inner:
                continue
            cand_idents = [tok.lower() for tok in re.findall(r"[A-Za-z][A-Za-z0-9_]{3,}", m_inner.group(1)) if "_" in tok]
            if not cand_idents:
                continue
            matched_src_spec = ""
            seen_s_abs: Set[str] = set()
            for s_info in idx.file_infos.values():
                if s_info.abs_fp in seen_s_abs:
                    continue
                seen_s_abs.add(s_info.abs_fp)
                q_ranges = s_info.quarantined_ranges
                fm_rng = s_info.frontmatter_range
                for s_lno, s_line in enumerate(s_info.lines, start=1):
                    if fm_rng and fm_rng[0] <= s_lno <= fm_rng[1]:
                        continue
                    if any(qs <= s_lno <= qe for qs, qe, _ in q_ranges):
                        continue
                    s_low = s_line.lower()
                    if "[tbd" in s_low:
                        continue
                    if any(cid in s_low for cid in cand_idents) and (
                        SINGLE_NUM_UNIT_RE.search(s_line) or METRIC_FASTENER_RE.search(s_line)
                    ):
                        matched_src_spec = f"{os.path.basename(s_info.fp)}#L{s_lno}"
                        break
                if matched_src_spec:
                    break
            if matched_src_spec:
                unbacked.append({
                    "line": int(t_off["line"]),
                    "type": "FALSE_TBD_KNOWN_IN_SOURCE",
                    "claim": f"{t_raw} falsely abstains on parameter already recorded in `{matched_src_spec}`",
                })

    seen_warn_lines: Set[int] = set()
    filtered_unbacked: List[Dict[str, object]] = []
    for ub in unbacked:
        utype = str(ub.get("type", ""))
        if utype == "WARNING_CONTEXT_CITATION":
            w_ln = int(ub.get("line", 0))
            if w_ln in seen_warn_lines:
                continue
            seen_warn_lines.add(w_ln)
        uclaim = str(ub.get("claim", "")).strip("`'\" ")
        if utype == "LITERAL_ID" and uclaim.lower() in idx.lesson_ids:
            supported.append(ub)
            continue
        if utype in ("QUANTITY_UNIT", "FASTENER_SPEC") or utype.startswith("QUALIFIED_QUANTITY"):
            mf_u = METRIC_FASTENER_RE.search(uclaim)
            mqu_u = SINGLE_NUM_UNIT_RE.search(uclaim)
            t5_src = ""
            act_src = ""
            if mf_u:
                nfu = normalize_fastener(mf_u.group(0))
                t5_src = idx.nonauth_tier5_fasteners.get(nfu, "")
                act_src = idx.nonauth_active_fasteners.get(nfu, "")
            elif mqu_u:
                uc_u = canonicalize_unit(mqu_u.group(3), mqu_u.group(2))
                if uc_u and uc_u not in ("s", "ms", "b", "kb", "mb", "gb"):
                    k_u = (round(parse_num(mqu_u.group(1)), 6), uc_u)
                    t5_src = idx.nonauth_tier5_hints.get(k_u, "")
                    act_src = idx.nonauth_active_hints.get(k_u, "")
            if t5_src:
                ub["nonauth_gate"] = "RETIRED_SPEC_RESURRECTION_BLOCKED"
                ub["nonauth_source"] = t5_src
            elif act_src:
                ub["nonauth_gate"] = "USER_VERIFICATION_QUERY_REQUIRED"
                ub["nonauth_source"] = act_src
        filtered_unbacked.append(ub)
    unbacked = filtered_unbacked

    raw_target_lines = target_text.splitlines()
    for ub in unbacked:
        lno = int(ub.get("line", 0))
        if 1 <= lno <= len(raw_target_lines) and "line_text" not in ub:
            ub["line_text"] = raw_target_lines[lno - 1].strip()

    return {
        "vrf_token": idx.vrf_token,
        "sources_checked": len(idx.file_hashes),
        "source_hashes": [{"file": fp, "sha256_10": h} for fp, h in idx.file_hashes],
        "excluded_circular_sources": idx.excluded_circular,
        "excluded_lessons_learned_sources": idx.excluded_lessons,
        "excluded_non_authoritative_sources": idx.excluded_nonauth,
        "provenance_warning_count": len(idx.provenance_warnings),
        "provenance_warnings": idx.provenance_warnings,
        "supported_count": len(supported),
        "unbacked_count": len(unbacked),
        "tbd_count": len(tbd_offenders),
        "unbacked_claims": unbacked,
        "tbd_offenders": tbd_offenders,
        "supported_claims": supported,
    }

def format_whitelist_summary(idx: SourceIndex) -> Dict[str, object]:
    file_entities = [
        {"file": os.path.basename(fp), "entity": idx.file_infos[os.path.abspath(fp).lower()].entity, "sha256_10": h}
        for fp, h in idx.file_hashes
        if os.path.abspath(fp).lower() in idx.file_infos
    ]
    return {
        "vrf_token": idx.vrf_token,
        "sources_checked": len(idx.file_hashes),
        "source_entities": file_entities,
        "excluded_lessons_learned_sources": idx.excluded_lessons,
        "excluded_non_authoritative_sources": idx.excluded_nonauth,
        "provenance_warning_count": len(idx.provenance_warnings),
        "provenance_warnings": idx.provenance_warnings,
        "fasteners": sorted(idx.fasteners),
        "designators": sorted(idx.designators)[:150],
        "dimensioned_quantities": [f"{v:g} {u}" for v, u in sorted(idx.num_units)][:150],
        "qualified_quantities": [f"{v:g} {u} [{q}]" for v, u, q in sorted(idx.qualified_num_units)][:100],
        "counted_entities": [f"{v:g} {n}" for v, n in sorted(idx.counted_entities)][:100],
    }

def verify_target_inprocess(
    target_path: str,
    sources: List[str],
    entity: str = "",
    *,
    use_cache: bool = True,
) -> Dict[str, object]:
    """In-process fast-path (`Pairing B`) for `teach_brief.py` and parent orchestrators (skips duplicate process startup)."""
    if not os.path.isfile(target_path):
        raise FileNotFoundError(f"[EXTRACTION BLOCKED — ABORTED] Target file not found: {target_path}")
    with acquire_file_lock(target_path, shared=True, direct_target=True):
        with open(target_path, "rb") as f:
            raw_bytes = f.read()
        pre_sha256 = hashlib.sha256(raw_bytes).hexdigest()
        target_text = raw_bytes.decode("utf-8", errors="replace")
        excluded_nonauth: List[str] = []
        source_files, excluded_circular, excluded_lessons = collect_source_files(
            sources,
            target_path,
            excluded_nonauth_out=excluded_nonauth,
        )
        if not source_files:
            raise ValueError("[EXTRACTION BLOCKED — ABORTED] Zero readable non-circular source files found.")
        idx = load_or_build_source_index(
            source_files,
            excluded_circular=excluded_circular,
            excluded_lessons=excluded_lessons,
            excluded_nonauth=excluded_nonauth,
            use_cache=use_cache,
        )
        t_dir = os.path.dirname(os.path.abspath(target_path))
        rep = audit_target(target_text, idx, target_dir=t_dir, default_entity=entity)
        with open(target_path, "rb") as f2:
            post_sha256 = hashlib.sha256(f2.read()).hexdigest()
        if post_sha256 != pre_sha256:
            raise ValueError(
                f"TOCTOU_MUTATION_BLOCKED: Target file '{target_path}' mutated during verification ({pre_sha256[:12]} != {post_sha256[:12]})."
            )
        rep["target_sha256"] = pre_sha256
        return rep

def verify_multiple_targets_inprocess(
    target_paths: List[str],
    sources: List[str],
    entity: str = "",
) -> Dict[str, Dict[str, object]]:
    """Shared-`SourceIndex` batch verifier (`Pairing B`) across multiple target files (~4.2x faster than per-file subprocesses)."""
    if not target_paths:
        return {}
    all_source_files, excluded_circular, excluded_lessons = collect_source_files(
        sources,
        target_paths[0],
    )
    target_reals = {os.path.realpath(tp) for tp in target_paths if os.path.exists(tp)}
    filtered_sources = [sf for sf in all_source_files if os.path.realpath(sf) not in target_reals]
    if not filtered_sources:
        raise ValueError("[EXTRACTION BLOCKED — ABORTED] Zero readable non-circular source files found.")
    shared_idx = load_or_build_source_index(
        filtered_sources,
        excluded_circular=excluded_circular,
        excluded_lessons=excluded_lessons,
    )
    results: Dict[str, Dict[str, object]] = {}
    for tp in target_paths:
        if not os.path.isfile(tp):
            continue
        with open(tp, "r", encoding="utf-8", errors="replace") as f:
            t_text = f.read()
        t_dir = os.path.dirname(os.path.abspath(tp))
        results[tp] = audit_target(t_text, shared_idx, target_dir=t_dir, default_entity=entity)
    return results

def report_exit_code(report: Dict[str, object], *, strict_provenance: bool, fail_on_tbd: bool) -> int:
    has_forged_vrf = any(
        any("forged" in str(r) or "hash mismatch" in str(r) for r in pw.get("reasons", []))  # type: ignore[union-attr]
        for pw in report.get("provenance_warnings", [])  # type: ignore[attr-defined]
    )
    if has_forged_vrf:
        return 3
    if int(report["unbacked_count"]) > 0:  # type: ignore[arg-type]
        return 1
    if strict_provenance and int(report["provenance_warning_count"]) > 0:  # type: ignore[arg-type]
        return 3
    if fail_on_tbd and int(report["tbd_count"]) > 0:  # type: ignore[arg-type]
        return 2
    return 0

def print_human_report(
    report: Dict[str, object],
    target_label: str,
    *,
    strict_provenance: bool,
    fail_on_tbd: bool,
) -> None:
    status = "PASS" if int(report["unbacked_count"]) == 0 else "FAIL — UNBACKED CLAIMS DETECTED"  # type: ignore[arg-type]
    if int(report["unbacked_count"]) == 0 and strict_provenance and int(report["provenance_warning_count"]) > 0:  # type: ignore[arg-type]
        status = "BLOCKED — UNVETTED SOURCE PROVENANCE"
    elif int(report["unbacked_count"]) == 0 and fail_on_tbd and int(report["tbd_count"]) > 0:  # type: ignore[arg-type]
        status = "BLOCKED — UNRESOLVED [TBD] OFFENDERS"
    print(f"=== Claim Verification Audit: {target_label} ===")
    print(f"Status: {status} | Receipt: {report['vrf_token']} | Sources: {report['sources_checked']}")
    print(
        f"Supported Claims: {report['supported_count']} | "
        f"Unbacked Claims: {report['unbacked_count']} | "
        f"Open [TBD] Offenders: {report['tbd_count']} | "
        f"Provenance Advisories: {report['provenance_warning_count']}"
    )
    src_hashes = report["source_hashes"]  # type: ignore[index]
    src_summary = ", ".join(
        f"{os.path.basename(s['file'])}({s['sha256_10']})" for s in src_hashes[:8]  # type: ignore[index]
    )
    if len(src_hashes) > 8:  # type: ignore[arg-type]
        src_summary += f", +{len(src_hashes) - 8} more"  # type: ignore[arg-type]
    print(f"Source Hashes: {src_summary}")

    if report["excluded_circular_sources"]:
        print(
            f"Auto-Excluded Self-Target from Directory Scan: "
            f"{', '.join(report['excluded_circular_sources'])}"  # type: ignore[arg-type]
        )
    if report.get("excluded_lessons_learned_sources"):
        print(
            f"Auto-Excluded Lessons-Learned Ledgers (Failed-Attempt Quarantine): "
            f"{', '.join(os.path.basename(fp) for fp in report['excluded_lessons_learned_sources'])}"  # type: ignore[attr-defined]
        )
    if report.get("excluded_non_authoritative_sources"):
        print(
            f"Auto-Excluded Non-Authoritative / External Sources: "
            f"{', '.join(os.path.basename(fp) for fp in report['excluded_non_authoritative_sources'])}"  # type: ignore[attr-defined]
        )

    if report["provenance_warnings"]:
        print(
            "\n[~] SOURCE PROVENANCE ADVISORIES "
            "(Alert user -> decide to SKIP source OR WORK IN PARALLEL to separate core truth):"
        )
        for pw in report["provenance_warnings"]:  # type: ignore[attr-defined]
            print(f"  - {pw['file']}: {', '.join(pw['reasons'])}")

    if report["unbacked_claims"]:
        print("\n[!] UNBACKED CLAIMS (Must bind to source, replace with [TBD: ...], or remove):")
        for item in report["unbacked_claims"]:  # type: ignore[attr-defined]
            itype = str(item["type"])
            if itype.startswith("QUALIFIED_QUANTITY"):
                hint = "Source has this number without this specific component qualifier—use neutral geometry/prose or tag [TBD: Confirm component spec]."
            elif itype.startswith(("COUNTED_ENTITY", "COUNTED_MODIFIER")):
                hint = "Count+noun pair not found in --sources; align with exact BOM/source row count or tag [TBD: <missing_count>]."
            elif itype == "WARNING_CONTEXT_CITATION":
                hint = "Cited source lines contain a hazard/warning alert; include 'warning', 'caution', 'never', or 'avoid' in the citing sentence."
            elif itype.startswith("CROSS_ENTITY_BORROWING"):
                hint = "Claim references another entity/project's source; remove cross-entity reference or attribute project explicitly."
            elif itype == "TBD_SPECULATIVE_GUESS":
                hint = "Never smuggle recommendations or pretraining guesses ('recommend', 'typically', etc.) inside [TBD: ...]; write only the missing variable name (e.g., [TBD: <missing_spec>])."
            else:
                hint = "Verify exact literal/number in --sources, or replace unverified figure with [TBD: <missing_spec>]."
            ltxt = str(item.get("line_text", ""))
            if len(ltxt) > 160:
                ltxt = ltxt[:157] + "..."
            line_ctx = f"\n    [Line Text]: {ltxt}" if ltxt else ""
            nag = item.get("nonauth_gate", "")
            nas = item.get("nonauth_source", "")
            if nag == "RETIRED_SPEC_RESURRECTION_BLOCKED":
                hint = f"[RETIRED_SPEC_RESURRECTION_BLOCKED] Matches retired TIER5/Never-Re-Add record ({nas}) — DO NOT USE; bind to active spec or remove."
            elif nag == "USER_VERIFICATION_QUERY_REQUIRED":
                hint = f"[USER_VERIFICATION_QUERY_REQUIRED] Found only in non-authoritative memory ({nas}), not primary specs — ask user to verify & promote to _Hardware.md/BOM.md, or tag [TBD: ...]."
            print(f"  - Line {item['line']} [{itype}]: {item['claim']}{line_ctx}\n    [Fix Hint]: {hint}")
        print(
            "\n[2-PASS CEILING]: Using the exact [Line Text] above (do NOT re-read the target file), resolve or replace all "
            "flagged claims with [TBD: <variable_name>] in ONE turn (batch multiple edit_file calls in parallel), then run "
            "verify_claims.py once more. Never inspect verify_claims.py source/regexes."
        )

    if report["tbd_offenders"]:
        print("\n[?] OPEN [TBD] OFFENDERS (Tracked explicitly for user resolution):")
        for item in report["tbd_offenders"]:  # type: ignore[attr-defined]
            print(f"  - Line {item['line']}: {item['marker']}")

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic domain-agnostic engineering claim & [TBD] verifier."
    )
    parser.add_argument(
        "--target",
        "--draft",
        dest="target",
        nargs="+",
        required=False,
        default=None,
        help="Draft/output file(s) to verify (or '-' for single stdin target). Optional when --dump-whitelist is set.",
    )
    parser.add_argument(
        "--sources", nargs="+", required=True, help="Authoritative source files or directories."
    )
    parser.add_argument(
        "--dump-whitelist",
        action="store_true",
        help="Index --sources and print verified pre-draft vocabulary (entities, fasteners, designators, quantities) without auditing a --target.",
    )
    parser.add_argument(
        "--fail-on-tbd",
        action="store_true",
        help="Return exit code 2 if any open [TBD: ...] markers exist.",
    )
    parser.add_argument(
        "--strict-provenance",
        "--require-anchors",
        "--require-git-clean-sources",
        dest="strict_provenance",
        action="store_true",
        help="Return exit code 3 if any --sources file has suspect provenance (dirty Git, unreceipted AI prose, or [TBD]). Also aliased as --require-anchors and --require-git-clean-sources.",
    )
    parser.add_argument(
        "--memory-root",
        default="",
        help="Optional explicit memory root directory (also settable via HOMUNCULUS_MEMORY_ROOT).",
    )
    parser.add_argument(
        "--project-dir",
        default="",
        help="Optional project memory directory (e.g., <memory_root>/Projects/<Project>) for entity-context resolution.",
    )
    parser.add_argument(
        "--entity",
        default="",
        help="Optional explicit entity or project context to enforce against --sources (e.g., Client_Alpha or Actuator_Module).",
    )
    parser.add_argument(
        "--transcript",
        help="Optional subagent transcript.jsonl to attest oracle execution and detect read truncations.",
    )
    parser.add_argument(
        "--skip-freshness-check",
        action="store_true",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Bypass the pure-JSON SourceIndex cache and rebuild index freshly from disk.",
    )
    parser.add_argument(
        "--json", action="store_true", help="Emit JSON output."
    )
    args = parser.parse_args()
    pass
    if args.memory_root:
        os.environ["HOMUNCULUS_MEMORY_ROOT"] = os.path.abspath(os.path.expanduser(args.memory_root.replace("\\", "/")))

    targets = list(args.target) if args.target else []
    if not args.dump_whitelist and not targets:
        parser.error("the following arguments are required: --target (unless --dump-whitelist is passed)")

    use_cache = not bool(args.no_cache)
    def_ent = args.entity or (os.path.basename(os.path.normpath(args.project_dir)) if args.project_dir else "")

    if not args.dump_whitelist and len(targets) > 1:
        if "-" in targets:
            print("[EXTRACTION BLOCKED — ABORTED] Stdin target '-' is unsupported in multi-target mode.", file=sys.stderr)
            return 1
        for tp in targets:
            if not os.path.isfile(tp):
                print(f"[EXTRACTION BLOCKED — ABORTED] Target file not found: {tp}", file=sys.stderr)
                return 1
        multi_results: List[Dict[str, object]] = []
        idx_memo: Dict[Tuple[Tuple[str, ...], Tuple[str, ...], Tuple[str, ...], Tuple[str, ...]], SourceIndex] = {}
        try:
            for tp in targets:
                excl_na: List[str] = []
                with acquire_file_lock(tp, shared=True, direct_target=True):
                    with open(tp, "rb") as f_t:
                        raw_tb = f_t.read()
                    t_sha = hashlib.sha256(raw_tb).hexdigest()
                    t_text = raw_tb.decode("utf-8", errors="replace")
                    s_files, excl_c, excl_l = collect_source_files(
                        args.sources,
                        tp,
                        excluded_nonauth_out=excl_na,
                    )
                    if not s_files:
                        print("[EXTRACTION BLOCKED — ABORTED] Zero readable non-circular source files found.", file=sys.stderr)
                        return 1
                    memo_k = (tuple(s_files), tuple(excl_c), tuple(excl_l), tuple(excl_na))
                    idx_t = idx_memo.get(memo_k)
                    if idx_t is None:
                        idx_t = load_or_build_source_index(
                            s_files,
                            excluded_circular=excl_c,
                            excluded_lessons=excl_l,
                            excluded_nonauth=excl_na,
                            use_cache=use_cache,
                        )
                        idx_memo[memo_k] = idx_t
                    t_dir = os.path.dirname(os.path.abspath(tp))
                    rep_t = audit_target(t_text, idx_t, target_dir=t_dir, default_entity=def_ent)
                    with open(tp, "rb") as f_post:
                        post_sha = hashlib.sha256(f_post.read()).hexdigest()
                    if post_sha != t_sha:
                        msg_toctou = (
                            f"TOCTOU_MUTATION_BLOCKED: Target `{tp}` mutated during verification "
                            f"({t_sha[:12]} != {post_sha[:12]})."
                        )
                        if args.json:
                            print(json.dumps({"status": "FAIL", "code": "TOCTOU_MUTATION_BLOCKED", "detail": msg_toctou}, indent=2))
                        else:
                            print(f"[{msg_toctou}]", file=sys.stderr)
                        return 1
                    rep_t["target"] = tp
                    rep_t["target_sha256"] = t_sha
                    if args.transcript:
                        transcript_errs = attest_subagent_transcript(args.transcript, t_text)
                        rep_t["transcript_attestation_errors"] = transcript_errs
                        for terr in transcript_errs:
                            rep_t["unbacked_claims"].append({"line": 0, "type": "TRANSCRIPT_ATTESTATION_ERROR", "claim": terr})  # type: ignore[union-attr]
                        rep_t["unbacked_count"] = int(rep_t["unbacked_count"]) + len(transcript_errs)  # type: ignore[arg-type]
                    multi_results.append(rep_t)
        except Exception as exc:
            print(f"[EXTRACTION BLOCKED — ABORTED] {exc}", file=sys.stderr)
            return 1

        codes = [
            report_exit_code(r, strict_provenance=args.strict_provenance, fail_on_tbd=args.fail_on_tbd)
            for r in multi_results
        ]
        overall_rc = 1 if 1 in codes else (3 if 3 in codes else (2 if 2 in codes else 0))
        if args.json:
            overall_status = "PASS" if overall_rc == 0 else ("FAIL" if overall_rc == 1 else "BLOCKED")
            print(
                json.dumps(
                    {
                        "status": overall_status,
                        "exit_code": overall_rc,
                        "target_count": len(multi_results),
                        "targets": {str(r["target"]): r for r in multi_results},
                        "results": multi_results,
                    },
                    indent=2,
                )
            )
        else:
            for i_r, r in enumerate(multi_results):
                if i_r > 0:
                    print()
                print_human_report(
                    r,
                    str(r["target"]),
                    strict_provenance=args.strict_provenance,
                    fail_on_tbd=args.fail_on_tbd,
                )
        return overall_rc

    single_target = targets[0] if targets else ""
    try:
        target_text = ""
        target_label = "<whitelist>"
        target_sha256 = ""
        excluded_nonauth: List[str] = []

        is_file_target = bool(not args.dump_whitelist and single_target != "-")
        if is_file_target and not os.path.isfile(single_target):
            print(f"[EXTRACTION BLOCKED — ABORTED] Target file not found: {single_target}", file=sys.stderr)
            return 1

        if is_file_target:
            with acquire_file_lock(single_target, shared=True, direct_target=True):
                with open(single_target, "rb") as f:
                    raw_target_bytes = f.read()
                target_sha256 = hashlib.sha256(raw_target_bytes).hexdigest()
                target_text = raw_target_bytes.decode("utf-8", errors="replace")
                target_label = single_target

                source_files, excluded_circular, excluded_lessons = collect_source_files(
                    args.sources,
                    single_target,
                    excluded_nonauth_out=excluded_nonauth,
                )
                if not source_files:
                    print("[EXTRACTION BLOCKED — ABORTED] Zero readable non-circular source files found.", file=sys.stderr)
                    return 1
                idx = load_or_build_source_index(
                    source_files,
                    excluded_circular=excluded_circular,
                    excluded_lessons=excluded_lessons,
                    excluded_nonauth=excluded_nonauth,
                    use_cache=use_cache,
                )
                t_dir = os.path.dirname(os.path.abspath(single_target))
                report = audit_target(target_text, idx, target_dir=t_dir, default_entity=def_ent)
                with open(single_target, "rb") as f_post:
                    post_sha256 = hashlib.sha256(f_post.read()).hexdigest()
                if post_sha256 != target_sha256:
                    msg_toctou = (
                        f"TOCTOU_MUTATION_BLOCKED: Target `{single_target}` mutated during verification "
                        f"({target_sha256[:12]} != {post_sha256[:12]})."
                    )
                    if args.json:
                        print(json.dumps({"status": "FAIL", "code": "TOCTOU_MUTATION_BLOCKED", "detail": msg_toctou}, indent=2))
                    else:
                        print(f"[{msg_toctou}]", file=sys.stderr)
                    return 1
                report["target_sha256"] = target_sha256
        else:
            if not args.dump_whitelist and single_target == "-":
                target_text = sys.stdin.read()
                target_label = "<stdin>"
                target_sha256 = hashlib.sha256(target_text.encode("utf-8", errors="replace")).hexdigest()
            source_files, excluded_circular, excluded_lessons = collect_source_files(
                args.sources,
                single_target if single_target else None,
                excluded_nonauth_out=excluded_nonauth,
            )
            if not source_files:
                print("[EXTRACTION BLOCKED — ABORTED] Zero readable non-circular source files found.", file=sys.stderr)
                return 1
            idx = load_or_build_source_index(
                source_files,
                excluded_circular=excluded_circular,
                excluded_lessons=excluded_lessons,
                excluded_nonauth=excluded_nonauth,
                use_cache=use_cache,
            )
            if not args.dump_whitelist:
                report = audit_target(target_text, idx, target_dir=None, default_entity=def_ent)
                report["target_sha256"] = target_sha256
    except Exception as exc:
        print(f"[EXTRACTION BLOCKED — ABORTED] {exc}", file=sys.stderr)
        return 1

    if args.dump_whitelist:
        wl = format_whitelist_summary(idx)
        if args.json:
            print(json.dumps(wl, indent=2))
        else:
            print(f"=== Pre-Draft Verified Whitelist (Run with --target After Drafting for VRF Receipt) | Sources: {wl['sources_checked']} ===")
            ent_str = ", ".join(f"{e['file']}[entity={e['entity']}]" for e in wl["source_entities"][:12])
            if len(wl["source_entities"]) > 12:
                ent_str += f", +{len(wl['source_entities']) - 12} more"
            print(f"Indexed Sources: {ent_str}")
            if wl["fasteners"]:
                print(f"Fasteners ({len(wl['fasteners'])}): {', '.join(wl['fasteners'])}")
            if wl["designators"]:
                print(f"Designators ({len(wl['designators'])}): {', '.join(wl['designators'])}")
            if wl["qualified_quantities"]:
                print(f"Qualified Quantities ({len(wl['qualified_quantities'])}): {', '.join(wl['qualified_quantities'])}")
            if wl["dimensioned_quantities"]:
                print(f"Dimensioned Quantities ({len(wl['dimensioned_quantities'])}): {', '.join(wl['dimensioned_quantities'])}")
            if wl["counted_entities"]:
                print(f"Counted Entities ({len(wl['counted_entities'])}): {', '.join(wl['counted_entities'])}")
            if wl["provenance_warnings"]:
                print("\n[~] SOURCE PROVENANCE ADVISORIES:")
                for pw in wl["provenance_warnings"]:
                    print(f"  - {pw['file']}: {', '.join(pw['reasons'])}")
        if args.strict_provenance and wl["provenance_warning_count"] > 0:
            return 3
        return 0

    if args.transcript:
        transcript_errs = attest_subagent_transcript(args.transcript, target_text)
        report["transcript_attestation_errors"] = transcript_errs
        for terr in transcript_errs:
            report["unbacked_claims"].append({"line": 0, "type": "TRANSCRIPT_ATTESTATION_ERROR", "claim": terr})
        report["unbacked_count"] += len(transcript_errs)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_human_report(
            report,
            target_label,
            strict_provenance=args.strict_provenance,
            fail_on_tbd=args.fail_on_tbd,
        )

    return report_exit_code(
        report,
        strict_provenance=args.strict_provenance,
        fail_on_tbd=args.fail_on_tbd,
    )

if __name__ == "__main__":
    sys.exit(main())
