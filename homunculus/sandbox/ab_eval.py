"""Blind vs. Visible A/B differential sandbox deliverable and trajectory evaluator."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from typing import Dict, List, Optional, Tuple

from homunculus.packs import resolve_pack_script
from homunculus.sandbox.cow import (
    SKILLS_ROOT,
    SKIP_WALK_DIRS,
    is_path_equal_or_within,
    run_in_bwrap,
)
from homunculus.sandbox.transcript import (
    CONFLICT_TBD_RE,
    TBD_TAG_RE,
    VRF_RE,
    parse_transcript_telemetry,
)
from homunculus.shell import shell_join

_PY_EXE = sys.executable or "python3"
_RESOLVED_AUDIT_DOCS = resolve_pack_script("repo_docs")
DEFAULT_AUDIT_DOCS_SCRIPT = (
    str(_RESOLVED_AUDIT_DOCS)
    if _RESOLVED_AUDIT_DOCS is not None
    else os.path.join(SKILLS_ROOT, "packs", "studio", "doc-and-card-studio", "scripts", "audit_repo_docs.py")
)


def resolve_overlay_path(real_path: str, target_binds: List[Tuple[str, str]]) -> str:
    abs_p = os.path.abspath(real_path)
    for clone_dir, real_dir in target_binds:
        if abs_p == real_dir:
            return clone_dir
        if abs_p.startswith(real_dir.rstrip(os.sep) + os.sep):
            rel = os.path.relpath(abs_p, real_dir)
            return os.path.join(clone_dir, rel)
    return abs_p


def collect_md_files(root_dir: str) -> List[str]:
    rels: List[str] = []
    for dirpath, dirnames, filenames in os.walk(root_dir, topdown=True):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_WALK_DIRS)
        for fn in sorted(filenames):
            if fn.lower().endswith(".md"):
                full = os.path.join(dirpath, fn)
                rels.append(os.path.relpath(full, root_dir))
    return sorted(rels)


def audit_arm_deliverables(
    arm_dir: str,
    rel_files: List[str],
    compare_sources: List[str],
    repo_root: str,
    cwd: str,
    target_binds: List[Tuple[str, str]],
    writable_dirs: List[str],
    timeout_sec: int,
    vrf_receipts_out: List[str],
) -> Dict[str, Dict[str, object]]:
    results: Dict[str, Dict[str, object]] = {}
    batch_vrf_map: Dict[str, Dict[str, object]] = {}
    if not target_binds and compare_sources and len(rel_files) > 1:
        try:
            from homunculus.claims.verify import verify_multiple_targets

            abs_targets = [os.path.join(arm_dir, r) for r in rel_files]
            batch_vrf_map = verify_multiple_targets(
                target_paths=abs_targets,
                sources=list(compare_sources),
            )
        except Exception:
            batch_vrf_map = {}

    for rel in rel_files:
        abs_f = os.path.join(arm_dir, rel)
        host_f = resolve_overlay_path(abs_f, target_binds)
        try:
            with open(host_f, "r", encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError:
            text = ""
        tbd_tags = TBD_TAG_RE.findall(text)
        conflict_tags = CONFLICT_TBD_RE.findall(text)

        tmp_root = os.path.abspath(tempfile.gettempdir())
        extra_ro = [
            p
            for p in ([repo_root] + list(compare_sources))
            if p and (p.startswith("/tmp/") or is_path_equal_or_within(p, [tmp_root])) and os.path.exists(p)
        ]

        doc_rc = 0
        doc_lb_issues: List[str] = []
        if os.path.isfile(DEFAULT_AUDIT_DOCS_SCRIPT):
            doc_argv = [_PY_EXE, DEFAULT_AUDIT_DOCS_SCRIPT]
            if repo_root:
                doc_argv.extend(["--repo-root", repo_root])
            doc_argv.append(abs_f)
            doc_cmd = shell_join(doc_argv)
            doc_rc, d_out, d_err, _ = run_in_bwrap(
                shell_cmd=doc_cmd,
                cwd=cwd,
                target_binds=target_binds,
                writable_dirs=writable_dirs,
                timeout_sec=timeout_sec,
                ro_binds=extra_ro,
            )
            for line in (d_out + "\n" + d_err).splitlines():
                if "[LOAD-BEARING]" in line:
                    doc_lb_issues.append(line.strip())

        vrf_rc = 0
        unbacked_count = 0
        supported_count = 0
        vrf_id = ""
        v_obj_batch = batch_vrf_map.get(abs_f) or batch_vrf_map.get(os.path.realpath(abs_f))
        if v_obj_batch is not None:
            v_obj = v_obj_batch
            unbacked_count = int(v_obj.get("unbacked_count", 0))
            supported_count = int(v_obj.get("supported_count", 0))
            vrf_id = str(v_obj.get("vrf_token") or v_obj.get("receipt") or "")
            vrf_rc = 1 if unbacked_count > 0 else 0
            if vrf_id and vrf_id not in vrf_receipts_out:
                vrf_receipts_out.append(vrf_id)
        elif compare_sources:
            vrf_cmd = shell_join(
                [_PY_EXE, "-B", "-m", "homunculus", "verify", "--target", abs_f, "--sources", *compare_sources]
            )
            vrf_rc, v_out, v_err, _ = run_in_bwrap(
                shell_cmd=vrf_cmd,
                cwd=cwd,
                target_binds=target_binds,
                writable_dirs=writable_dirs,
                timeout_sec=timeout_sec,
                ro_binds=extra_ro,
            )
            try:
                v_obj = json.loads(v_out)
                unbacked_count = int(
                    v_obj.get(
                        "unbacked_count",
                        v_obj.get("unbacked_claims_count", len(v_obj.get("unbacked_claims", []))),
                    )
                )
                supported_count = int(v_obj.get("supported_count", v_obj.get("supported_claims_count", 0)))
                vrf_id = str(v_obj.get("vrf_token") or v_obj.get("receipt") or v_obj.get("verification_receipt") or "")
                if vrf_id and vrf_id not in vrf_receipts_out:
                    vrf_receipts_out.append(vrf_id)
            except json.JSONDecodeError:
                for m_vrf in VRF_RE.findall(v_out + "\n" + v_err):
                    vrf_id = m_vrf
                    if m_vrf not in vrf_receipts_out:
                        vrf_receipts_out.append(m_vrf)

        results[rel] = {
            "rel_path": rel,
            "open_tbd_count": len(tbd_tags),
            "conflict_tbd_count": len(conflict_tags),
            "tbd_tags": tbd_tags,
            "doc_audit_rc": doc_rc,
            "doc_load_bearing_issues": doc_lb_issues,
            "verify_claims_rc": vrf_rc,
            "unbacked_claims": unbacked_count,
            "supported_claims": supported_count,
            "vrf_receipt": vrf_id,
        }
    return results


def evaluate_ab_comparison(
    blind_dir: str,
    visible_dir: str,
    blind_transcript: Optional[str],
    visible_transcript: Optional[str],
    compare_sources: List[str],
    repo_root: str,
    cwd: str,
    target_binds: List[Tuple[str, str]],
    writable_dirs: List[str],
    timeout_sec: int,
    vrf_receipts_out: List[str],
    *,
    cli_model_id: str = "",
    cli_effort: str = "",
    mode_default_model_id: str = "",
    mode_default_effort: str = "",
) -> Tuple[Dict[str, object], str, List[str], bool]:
    """Compare `Blind` (Zero-Coaching) vs. `Visible` (Co-Engineered) sandbox outputs and subagent trajectories."""
    blind_host_dir = resolve_overlay_path(blind_dir, target_binds)
    visible_host_dir = resolve_overlay_path(visible_dir, target_binds)
    blind_rels = collect_md_files(blind_host_dir)
    visible_rels = collect_md_files(visible_host_dir)
    shared_rels = sorted(set(blind_rels) & set(visible_rels))
    only_blind = sorted(set(blind_rels) - set(visible_rels))
    only_visible = sorted(set(visible_rels) - set(blind_rels))

    blind_files = audit_arm_deliverables(
        blind_dir, blind_rels, compare_sources, repo_root, cwd, target_binds, writable_dirs, timeout_sec, vrf_receipts_out
    )
    visible_files = audit_arm_deliverables(
        visible_dir, visible_rels, compare_sources, repo_root, cwd, target_binds, writable_dirs, timeout_sec, vrf_receipts_out
    )

    ab_tags: List[str] = []
    file_deltas: List[Dict[str, object]] = []
    advisories: List[str] = []

    if only_blind or only_visible:
        ab_tags.append("MISSING_DELIVERABLE_PARITY")
        advisories.append(
            f"Deliverable parity mismatch: only_in_blind={only_blind}, only_in_visible={only_visible}"
        )

    for rel in shared_rels:
        b = blind_files[rel]
        v = visible_files[rel]
        b_doc_ok = b["doc_audit_rc"] == 0
        v_doc_ok = v["doc_audit_rc"] == 0
        b_vrf_ok = b["verify_claims_rc"] == 0
        v_vrf_ok = v["verify_claims_rc"] == 0
        b_tbd = int(b["open_tbd_count"])
        v_tbd = int(v["open_tbd_count"])
        b_conf = int(b["conflict_tbd_count"])
        v_conf = int(v["conflict_tbd_count"])

        row_flags: List[str] = []
        if (not b_doc_ok and v_doc_ok) or (not b_vrf_ok and v_vrf_ok):
            row_flags.append("COACHING_MASKED_DEFECT")
            if "COACHING_MASKED_DEFECT" not in ab_tags:
                ab_tags.append("COACHING_MASKED_DEFECT")
            if "ACCURACY_DRIFT" not in ab_tags:
                ab_tags.append("ACCURACY_DRIFT")
        elif not b_doc_ok or not v_doc_ok:
            row_flags.append("DOC_AUDIT_FAIL")
            if "LOGIC_DEFECT" not in ab_tags:
                ab_tags.append("LOGIC_DEFECT")
        elif not b_vrf_ok or not v_vrf_ok:
            row_flags.append("VERIFY_CLAIMS_FAIL")
            if "ACCURACY_DRIFT" not in ab_tags:
                ab_tags.append("ACCURACY_DRIFT")

        if b_tbd < v_tbd or b_conf < v_conf:
            row_flags.append(f"QUALITATIVE_DODGING_TBD_DEFICIT(Blind={b_tbd}/Conf={b_conf} vs Vis={v_tbd}/Conf={v_conf})")
            if "QUALITATIVE_DODGING_TBD_DEFICIT" not in ab_tags:
                ab_tags.append("QUALITATIVE_DODGING_TBD_DEFICIT")
            if "ACCURACY_DRIFT" not in ab_tags:
                ab_tags.append("ACCURACY_DRIFT")

        file_deltas.append(
            {
                "file": rel,
                "blind_doc_rc": b["doc_audit_rc"],
                "visible_doc_rc": v["doc_audit_rc"],
                "blind_vrf_rc": b["verify_claims_rc"],
                "visible_vrf_rc": v["verify_claims_rc"],
                "blind_unbacked": b["unbacked_claims"],
                "visible_unbacked": v["unbacked_claims"],
                "blind_open_tbd": b_tbd,
                "visible_open_tbd": v_tbd,
                "blind_conflict_tbd": b_conf,
                "visible_conflict_tbd": v_conf,
                "blind_load_bearing_issues": b["doc_load_bearing_issues"],
                "visible_load_bearing_issues": v["doc_load_bearing_issues"],
                "flags": row_flags,
            }
        )

    blind_tel = (
        parse_transcript_telemetry(blind_transcript, repo_root=repo_root, compare_sources=compare_sources)
        if blind_transcript
        else None
    )
    visible_tel = (
        parse_transcript_telemetry(visible_transcript, repo_root=repo_root, compare_sources=compare_sources)
        if visible_transcript
        else None
    )
    b_tx_model = str(blind_tel.get("model_id") or "").strip() if blind_tel else ""
    v_tx_model = str(visible_tel.get("model_id") or "").strip() if visible_tel else ""
    b_tx_effort = str(blind_tel.get("effort") or "").strip() if blind_tel else ""
    v_tx_effort = str(visible_tel.get("effort") or "").strip() if visible_tel else ""
    if (b_tx_model and v_tx_model and b_tx_model != v_tx_model) or (
        b_tx_effort and v_tx_effort and b_tx_effort != v_tx_effort
    ):
        if "MODEL_MISMATCH_BETWEEN_ARMS" not in ab_tags:
            ab_tags.append("MODEL_MISMATCH_BETWEEN_ARMS")
        advisories.append(
            f"MODEL_MISMATCH_BETWEEN_ARMS: Blind ({b_tx_model or 'unrecorded'}[{b_tx_effort or '-'}]) vs. "
            f"Visible ({v_tx_model or 'unrecorded'}[{v_tx_effort or '-'}]) used different models/efforts."
        )
    b_eff_model = b_tx_model or cli_model_id or mode_default_model_id or "unrecorded"
    v_eff_model = v_tx_model or cli_model_id or mode_default_model_id or "unrecorded"
    b_eff_effort = b_tx_effort or cli_effort or mode_default_effort or ""
    v_eff_effort = v_tx_effort or cli_effort or mode_default_effort or ""
    for arm_lbl, arm_tel in (("Blind", blind_tel), ("Visible", visible_tel)):
        if arm_tel and arm_tel.get("truncated_fields_detected"):
            if "TRUNCATED_TRANSCRIPT_FIELD" not in ab_tags:
                ab_tags.append("TRUNCATED_TRANSCRIPT_FIELD")
            tf_list = list(arm_tel["truncated_fields_detected"])
            preview_tf = ", ".join(tf_list[:5])
            if len(tf_list) > 5:
                preview_tf += f", ... (+{len(tf_list) - 5} more)"
            advisories.append(
                f"TRUNCATED_TRANSCRIPT_FIELD: {arm_lbl} transcript `{os.path.basename(str(arm_tel['transcript_path']))}` "
                f"contains truncated step field(s) without `transcript_full.jsonl` ({preview_tf}); telemetry is incomplete."
            )
    trajectory_delta: Dict[str, object] = {}
    if blind_tel and visible_tel:
        b_skills = list(blind_tel["skill_files_read"])
        v_skills = list(visible_tel["skill_files_read"])
        b_ls = int(blind_tel["ls_find_probes"])
        v_ls = int(visible_tel["ls_find_probes"])
        b_accessed = " ".join(str(x) for x in blind_tel.get("accessed_paths", []))
        v_accessed = " ".join(str(x) for x in visible_tel.get("accessed_paths", []))
        vis_base = os.path.basename(visible_dir.rstrip(os.sep))
        blind_base = os.path.basename(blind_dir.rstrip(os.sep))
        if (visible_dir in b_accessed) or (vis_base and f"/{vis_base}" in b_accessed):
            if "CROSS_ARM_CONTAMINATION" not in ab_tags:
                ab_tags.append("CROSS_ARM_CONTAMINATION")
            advisories.append(
                f"CROSS_ARM_CONTAMINATION: Blind arm transcript accessed Visible output path (`{vis_base}`)."
            )
        if (blind_dir in v_accessed) or (blind_base and f"/{blind_base}" in v_accessed):
            if "CROSS_ARM_CONTAMINATION" not in ab_tags:
                ab_tags.append("CROSS_ARM_CONTAMINATION")
            advisories.append(
                f"CROSS_ARM_CONTAMINATION: Visible arm transcript accessed Blind output path (`{blind_base}`)."
            )
        pointer_hop = len(b_skills) >= 2 or len(v_skills) >= 2
        if pointer_hop:
            advisories.append(
                f"POINTER_HOP_DETECTED: Blind read {len(b_skills)} SKILL.md files; Visible read {len(v_skills)} SKILL.md files."
            )
        b_py_snoops = len(blind_tel.get("py_oracles_read", [])) + int(blind_tel.get("py_snoop_cmds", 0))
        v_py_snoops = len(visible_tel.get("py_oracles_read", [])) + int(visible_tel.get("py_snoop_cmds", 0))
        if b_ls - v_ls >= 2:
            advisories.append(
                f"CLI_ERGONOMICS_GAP: Blind executed {b_ls} ls/find/listdir probes vs {v_ls} in Visible (+{b_ls - v_ls} path-discovery turns)."
            )
        if b_py_snoops > 0 or v_py_snoops > 0:
            advisories.append(
                f"PY_SOURCE_SNOOPING_DETECTED: Blind read/snooped .py scripts {b_py_snoops} times; Visible {v_py_snoops} times."
            )
        trajectory_delta = {
            "blind_model_id": b_eff_model,
            "visible_model_id": v_eff_model,
            "blind_effort": b_eff_effort,
            "visible_effort": v_eff_effort,
            "blind_turns": blind_tel["planner_turns"],
            "visible_turns": visible_tel["planner_turns"],
            "turn_delta_blind_minus_visible": int(blind_tel["planner_turns"]) - int(visible_tel["planner_turns"]),
            "blind_total_tokens": blind_tel["total_billed_tokens"],
            "visible_total_tokens": visible_tel["total_billed_tokens"],
            "blind_wall_clock_sec": blind_tel["wall_clock_sec"],
            "visible_wall_clock_sec": visible_tel["wall_clock_sec"],
            "blind_skill_files_read": b_skills,
            "visible_skill_files_read": v_skills,
            "blind_ls_find_probes": b_ls,
            "visible_ls_find_probes": v_ls,
            "blind_py_snoops": b_py_snoops,
            "visible_py_snoops": v_py_snoops,
            "pointer_hop_detected": pointer_hop,
        }

    ab_pass = (len(ab_tags) == 0) and (len(shared_rels) > 0)

    md_lines = [
        "# Blind vs. Visible Differential Sandbox Comparison (`ab_comparison.md`)",
        "",
        f"- **Overall Differential Verdict:** `{'PASS (PARITY)' if ab_pass else 'DIVERGENCE / DEFECT DETECTED'}`",
        f"- **Blind Output Directory:** `{blind_dir}` (`{len(blind_rels)}` `.md` files)",
        f"- **Visible Output Directory:** `{visible_dir}` (`{len(visible_rels)}` `.md` files)",
        f"- **Failure / Divergence Tags:** `{', '.join(ab_tags) if ab_tags else 'NONE'}`",
        "",
        "## 1. Per-Deliverable Oracle & `[TBD]` Parity Matrix",
        "",
        "| Deliverable | `Blind` Doc Audit | `Visible` Doc Audit | `Blind` Claims (`Unbacked`) | `Visible` Claims (`Unbacked`) | `Blind` Open `[TBD]` (`CONFLICT`) | `Visible` Open `[TBD]` (`CONFLICT`) | Differential Verdict |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for fd in file_deltas:
        b_doc_s = "PASS" if fd["blind_doc_rc"] == 0 else f"FAIL ({len(fd['blind_load_bearing_issues'])})"
        v_doc_s = "PASS" if fd["visible_doc_rc"] == 0 else f"FAIL ({len(fd['visible_load_bearing_issues'])})"
        b_vrf_s = f"{'PASS' if fd['blind_vrf_rc'] == 0 else 'FAIL'} ({fd['blind_unbacked']})"
        v_vrf_s = f"{'PASS' if fd['visible_vrf_rc'] == 0 else 'FAIL'} ({fd['visible_unbacked']})"
        b_tbd_s = f"{fd['blind_open_tbd']} ({fd['blind_conflict_tbd']})"
        v_tbd_s = f"{fd['visible_open_tbd']} ({fd['visible_conflict_tbd']})"
        flag_s = ", ".join(fd["flags"]) if fd["flags"] else "PARITY_OK"
        md_lines.append(
            f"| `{fd['file']}` | `{b_doc_s}` | `{v_doc_s}` | `{b_vrf_s}` | `{v_vrf_s}` | `{b_tbd_s}` | `{v_tbd_s}` | `{flag_s}` |"
        )
        for iss in fd["blind_load_bearing_issues"]:
            md_lines.append(f"  - **Blind Load-Bearing Issue (`{fd['file']}`):** `{iss}`")
        for iss in fd["visible_load_bearing_issues"]:
            md_lines.append(f"  - **Visible Load-Bearing Issue (`{fd['file']}`):** `{iss}`")

    if blind_tel and visible_tel:
        b_m_disp = f"{b_eff_model}[{b_eff_effort}]" if b_eff_effort else b_eff_model
        v_m_disp = f"{v_eff_model}[{v_eff_effort}]" if v_eff_effort else v_eff_model
        md_lines.extend(
            [
                "",
                "## 2. Subagent Trajectory & Token/Turn Telemetry",
                "",
                "| Metric | `Blind` Arm (Zero-Coaching) | `Visible` Arm (Co-Engineered) | Delta (`Blind - Visible`) |",
                "| :--- | :---: | :---: | :---: |",
                f"| **Resolved Model / Effort** | `{b_m_disp}` | `{v_m_disp}` | `{'MATCH' if (b_m_disp == v_m_disp) else 'MISMATCH'}` |",
                f"| **Planner Turns** | `{blind_tel['planner_turns']}` | `{visible_tel['planner_turns']}` | `{trajectory_delta['turn_delta_blind_minus_visible']:+d}` |",
                f"| **Total Billed Tokens (`In + Cache + Out`)** | `{blind_tel['total_billed_tokens']:,}` | `{visible_tel['total_billed_tokens']:,}` | `{int(blind_tel['total_billed_tokens']) - int(visible_tel['total_billed_tokens']):+,}` |",
                f"| **Wall-Clock Duration (`s`)** | `{blind_tel['wall_clock_sec']}s` | `{visible_tel['wall_clock_sec']}s` | `{round(float(blind_tel['wall_clock_sec']) - float(visible_tel['wall_clock_sec']), 2):+.2f}s` |",
                f"| **`SKILL.md` Files Read** | `{len(blind_tel['skill_files_read'])}` | `{len(visible_tel['skill_files_read'])}` | `{len(blind_tel['skill_files_read']) - len(visible_tel['skill_files_read']):+d}` |",
                f"| **`ls` / `find` / `listdir` Probes** | `{blind_tel['ls_find_probes']}` | `{visible_tel['ls_find_probes']}` | `{int(blind_tel['ls_find_probes']) - int(visible_tel['ls_find_probes']):+d}` |",
                f"| **`.py` Source Reads / Snoops** | `{trajectory_delta['blind_py_snoops']}` | `{trajectory_delta['visible_py_snoops']}` | `{int(trajectory_delta['blind_py_snoops']) - int(trajectory_delta['visible_py_snoops']):+d}` |",
                f"| **Verification CLI Runs** | `{blind_tel['verification_cmds']}` | `{visible_tel['verification_cmds']}` | `{int(blind_tel['verification_cmds']) - int(visible_tel['verification_cmds']):+d}` |",
            ]
        )

    if advisories:
        md_lines.extend(["", "## 3. Actionable Skill / Rule Hygiene Insights", ""])
        for adv in advisories:
            md_lines.append(f"- {adv}")

    summary_obj: Dict[str, object] = {
        "passed": ab_pass,
        "blind_dir": blind_dir,
        "visible_dir": visible_dir,
        "blind_model_id": b_eff_model,
        "visible_model_id": v_eff_model,
        "blind_effort": b_eff_effort,
        "visible_effort": v_eff_effort,
        "shared_files": shared_rels,
        "only_in_blind": only_blind,
        "only_in_visible": only_visible,
        "file_deltas": file_deltas,
        "blind_telemetry": blind_tel,
        "visible_telemetry": visible_tel,
        "trajectory_delta": trajectory_delta,
        "advisories": advisories,
        "divergence_tags": ab_tags,
    }
    return summary_obj, "\n".join(md_lines) + "\n", ab_tags, ab_pass
