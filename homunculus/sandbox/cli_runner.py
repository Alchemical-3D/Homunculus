"""CLI runner for isolated CoW sandbox controls, +faults probes, and Blind vs. Visible A/B comparisons."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
import uuid
from typing import Dict, List, Optional, Tuple

from homunculus.sandbox.ab_eval import evaluate_ab_comparison
from homunculus.sandbox.cow import (
    DEFAULT_CACHE_ROOT,
    HOMUNCULUS_ROOT,
    build_unified_diff,
    check_bwrap_available,
    clone_cow_directory,
    describe_isolation_tier,
    diff_manifests,
    run_in_bwrap,
    safe_rmtree_within,
    snapshot_tree_manifest,
)
from homunculus.sandbox.transcript import (
    EROFS_RE,
    MODE_DEFAULT_MODEL_TIERS,
    VALID_EFFORTS,
    VALID_MODES,
    VRF_RE,
    format_model_receipt_tag,
    parse_transcript_telemetry,
    resolve_transcript_path,
)
from homunculus.shell import shell_join

_PY_EXE = sys.executable or "python3"


def _parse_fault_case_entry(entry: object) -> Tuple[str, str, str, List[str]]:
    """Normalize either a structured --spec tuple or CLI 'setup :: validator @@ token' string."""
    if isinstance(entry, tuple) and len(entry) == 3:
        raw_label, setup_cmd, validator_cmd = entry
        return str(raw_label), str(setup_cmd), str(validator_cmd), []
    raw_fc = str(entry)
    inline_exp_tokens: List[str] = []
    fc_body = raw_fc
    if "@@" in fc_body:
        fc_body, inline_exp_str = [p.strip() for p in fc_body.rsplit("@@", 1)]
        if inline_exp_str:
            inline_exp_tokens.append(inline_exp_str)
    if "::" in fc_body:
        setup_cmd, validator_cmd = [p.strip() for p in fc_body.split("::", 1)]
    else:
        setup_cmd, validator_cmd = "", fc_body.strip()
    return raw_fc, setup_cmd, validator_cmd, inline_exp_tokens


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic Bubblewrap + Btrfs CoW Sandbox Runner (`engineering-sandbox`)."
    )
    parser.add_argument("--mode", choices=VALID_MODES, default="dry-run")
    parser.add_argument("--model-id", default="")
    parser.add_argument("--effort", choices=("", *VALID_EFFORTS), default="")
    parser.add_argument("--target-dir", "--workspace", action="append", default=[], dest="target_dirs")
    parser.add_argument("--writable-dir", action="append", default=[], dest="writable_dirs")
    parser.add_argument("--cwd", default="")
    parser.add_argument("--spec", default="")
    parser.add_argument("--faults", action="store_true")
    parser.add_argument("--cmd", action="append", default=[], dest="cmds")
    parser.add_argument("--fault-case", action="append", default=[], dest="fault_cases")
    parser.add_argument("--allow-noop-setup", action="store_true")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--report-dir", default="")
    parser.add_argument("--keep-overlay", "--keep-failed-cow", dest="keep_overlay", action="store_true")
    parser.add_argument("--blind-dir", default="")
    parser.add_argument("--visible-dir", default="")
    parser.add_argument("--blind-transcript", default="")
    parser.add_argument("--visible-transcript", default="")
    parser.add_argument("--compare-source", action="append", default=[], dest="compare_sources")
    parser.add_argument("--repo-root", default="")
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--allow-net", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if args.prepare or args.mode == "prepare":
        prep_targets = list(args.target_dirs) or ([args.repo_root] if args.repo_root else []) or [args.cwd or os.getcwd()]
        seen_mem: set[str] = set()
        prep_records: List[Dict[str, object]] = []
        for raw_pt in prep_targets:
            abs_pt = os.path.abspath(os.path.expanduser(raw_pt))
            if not os.path.isdir(abs_pt):
                continue
            res = {"status": "ok", "mode": "v2_fts5_lazy", "memory_root": abs_pt, "synced": False}
            m_key = str(res.get("memory_root", abs_pt))
            if m_key not in seen_mem:
                seen_mem.add(m_key)
                prep_records.append(res)
        if args.json:
            print(json.dumps({"mode": "prepare", "results": prep_records}, indent=2))
        else:
            for r in prep_records:
                print(
                    f"[PRE_SANDBOX_GATE] Status: {r.get('status', 'OK')} | "
                    f"Synced: {r.get('synced', False)} | "
                    f"Memory: {r.get('memory_root', 'none')}"
                )
        return 0

    control_expectations: Dict[int, Dict[str, object]] = {}
    fault_expectations: Dict[int, Dict[str, object]] = {}
    parsed_fault_cases: List[object] = list(args.fault_cases)
    spec_allow_net = False
    if args.spec:
        spec_path = os.path.abspath(os.path.expanduser(args.spec))
        if not os.path.isfile(spec_path):
            print(f"[EXTRACTION BLOCKED — ABORTED] --spec file not found: {spec_path}", file=sys.stderr)
            return 2
        try:
            with open(spec_path, "r", encoding="utf-8") as f:
                spec_obj = json.load(f)
        except Exception as exc:
            print(f"[EXTRACTION BLOCKED — ABORTED] Invalid JSON in --spec {spec_path}: {exc}", file=sys.stderr)
            return 2
        spec_allow_net = bool(spec_obj.get("allow_net", False))

        def _norm_cmd(val: object) -> str:
            if isinstance(val, list):
                return shell_join([str(x) for x in val])
            return str(val or "")

        for ctrl in spec_obj.get("controls") or []:
            raw_c = _norm_cmd(ctrl.get("cmd")) if isinstance(ctrl, dict) else _norm_cmd(ctrl)
            if raw_c:
                args.cmds.append(raw_c.replace("<HOMUNCULUS_ROOT>", HOMUNCULUS_ROOT))
                if isinstance(ctrl, dict):
                    control_expectations[len(args.cmds)] = {
                        "expect_exit": ctrl.get("expect_exit"),
                        "expect_output_contains": ctrl.get("expect_output_contains"),
                    }
        for flt in spec_obj.get("faults") or []:
            if isinstance(flt, dict):
                raw_setup = flt.get("setup_cmd") or (flt.get("cmd") if flt.get("validator_cmd") else "")
                s_cmd = _norm_cmd(raw_setup).replace("<HOMUNCULUS_ROOT>", HOMUNCULUS_ROOT).strip()
                if not s_cmd and isinstance(flt.get("mutations"), list):
                    mut_stmts: List[str] = []
                    for m in flt["mutations"]:
                        if isinstance(m, dict) and m.get("file"):
                            f_q = repr(str(m["file"]))
                            c_q = repr(str(m.get("content", "")))
                            act = str(m.get("action", "append")).lower()
                            if act == "append":
                                mut_stmts.append(
                                    f"p=pathlib.Path({f_q}); p.write_text(p.read_text(encoding='utf-8')+{c_q}, encoding='utf-8')"
                                )
                            else:
                                mut_stmts.append(f"p=pathlib.Path({f_q}); p.write_text({c_q}, encoding='utf-8')")
                    if mut_stmts:
                        s_cmd = shell_join([_PY_EXE, "-c", "import pathlib; " + "; ".join(mut_stmts)])
                v_cmd = _norm_cmd(flt.get("validator_cmd") or flt.get("cmd")).replace("<HOMUNCULUS_ROOT>", HOMUNCULUS_ROOT).strip()
                if v_cmd:
                    label = f"{s_cmd} :: {v_cmd}" if s_cmd else v_cmd
                    parsed_fault_cases.append((label, s_cmd, v_cmd))
                    fault_expectations[len(parsed_fault_cases)] = {
                        "expect_exit": flt.get("expect_exit"),
                        "expect_output_contains": flt.get("expect_output_contains"),
                    }
            elif isinstance(flt, str) and flt.strip():
                parsed_fault_cases.append(flt.replace("<HOMUNCULUS_ROOT>", HOMUNCULUS_ROOT).strip())
        if not args.target_dirs and spec_obj.get("workspace"):
            args.target_dirs.append(str(spec_obj["workspace"]))

    effective_allow_net = bool(args.allow_net or spec_allow_net)

    has_ab_dirs = bool(args.blind_dir and args.visible_dir)
    if not args.target_dirs:
        if has_ab_dirs:
            args.target_dirs.extend([args.blind_dir, args.visible_dir])
        elif args.repo_root:
            args.target_dirs.append(args.repo_root)
        else:
            args.target_dirs.append(os.getcwd())
    if not args.cwd:
        args.cwd = args.target_dirs[0]
    if args.mode in ("compare-light", "compare-full") and not has_ab_dirs:
        parser.error(f"--mode {args.mode} requires both `--blind-dir` and `--visible-dir`.")
    if bool(args.blind_dir) != bool(args.visible_dir):
        parser.error("`--blind-dir` and `--visible-dir` must be provided together.")
    if not args.cmds and not args.fault_cases and not has_ab_dirs:
        parser.error("At least one `--cmd`, `--fault-case`, or `--blind-dir`/`--visible-dir` pair must be provided.")

    ok_bwrap, bwrap_msg = check_bwrap_available()
    if not ok_bwrap:
        print(f"[EXTRACTION BLOCKED — ABORTED] Bubblewrap containment unavailable: {bwrap_msg}", file=sys.stderr)
        return 2

    blind_dir_abs = os.path.abspath(os.path.expanduser(args.blind_dir)) if args.blind_dir else ""
    visible_dir_abs = os.path.abspath(os.path.expanduser(args.visible_dir)) if args.visible_dir else ""
    if has_ab_dirs:
        if not os.path.isdir(blind_dir_abs):
            print(f"[EXTRACTION BLOCKED — ABORTED] --blind-dir does not exist: {blind_dir_abs}", file=sys.stderr)
            return 2
        if not os.path.isdir(visible_dir_abs):
            print(f"[EXTRACTION BLOCKED — ABORTED] --visible-dir does not exist: {visible_dir_abs}", file=sys.stderr)
            return 2

    blind_tx_path: Optional[str] = None
    visible_tx_path: Optional[str] = None
    if args.blind_transcript:
        blind_tx_path = resolve_transcript_path(args.blind_transcript)
        if not blind_tx_path:
            print(f"[EXTRACTION BLOCKED — ABORTED] --blind-transcript not found: {args.blind_transcript}", file=sys.stderr)
            return 2
    if args.visible_transcript:
        visible_tx_path = resolve_transcript_path(args.visible_transcript)
        if not visible_tx_path:
            print(f"[EXTRACTION BLOCKED — ABORTED] --visible-transcript not found: {args.visible_transcript}", file=sys.stderr)
            return 2

    compare_sources_abs: List[str] = [os.path.abspath(os.path.expanduser(s)) for s in args.compare_sources if s]
    repo_root_abs = os.path.abspath(os.path.expanduser(args.repo_root)) if args.repo_root else ""

    raw_valid_targets: List[str] = []
    seen_targets = set()
    home_abs = os.path.abspath(os.path.expanduser("~"))
    cache_abs = os.path.abspath(DEFAULT_CACHE_ROOT)
    for raw_td in args.target_dirs:
        abs_td = os.path.abspath(os.path.expanduser(raw_td))
        if not os.path.isdir(abs_td):
            print(f"[EXTRACTION BLOCKED — ABORTED] --target-dir does not exist: {abs_td}", file=sys.stderr)
            return 2
        if abs_td == home_abs or cache_abs == abs_td or cache_abs.startswith(abs_td.rstrip(os.sep) + os.sep):
            print(
                f"[EXTRACTION BLOCKED — ABORTED] --target-dir cannot be $HOME or enclose the sandbox cache ({abs_td}); "
                "specify a project repository or memory directory via --target-dir.",
                file=sys.stderr,
            )
            return 2
        if abs_td not in seen_targets:
            seen_targets.add(abs_td)
            raw_valid_targets.append(abs_td)

    target_dirs: List[str] = []
    for abs_td in sorted(raw_valid_targets, key=lambda p: (len(p.rstrip(os.sep).split(os.sep)), p)):
        parent_match = next(
            (
                parent
                for parent in target_dirs
                if abs_td == parent or abs_td.startswith(parent.rstrip(os.sep) + os.sep)
            ),
            None,
        )
        if parent_match:
            print(f"[INFO] Coalescing nested --target-dir {abs_td} into parent CoW mount {parent_match}", file=sys.stderr)
            continue
        target_dirs.append(abs_td)

    writable_dirs: List[str] = []
    for raw_wd in args.writable_dirs:
        abs_wd = os.path.abspath(os.path.expanduser(raw_wd))
        os.makedirs(abs_wd, exist_ok=True)
        writable_dirs.append(abs_wd)

    cwd = os.path.abspath(os.path.expanduser(args.cwd))
    if not os.path.isdir(cwd):
        print(f"[EXTRACTION BLOCKED — ABORTED] --cwd does not exist: {cwd}", file=sys.stderr)
        return 2

    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    short_id = uuid.uuid4().hex[:8]
    run_id = f"SBX-{ts}-{short_id}"

    report_dir = (
        os.path.abspath(os.path.expanduser(args.report_dir))
        if args.report_dir
        else os.path.join(DEFAULT_CACHE_ROOT, "runs", f"{ts}_{short_id}")
    )
    overlays_root = os.path.join(DEFAULT_CACHE_ROOT, "work", f"{ts}_{short_id}")
    os.makedirs(report_dir, exist_ok=True)
    os.makedirs(overlays_root, exist_ok=True)

    t0 = time.monotonic()

    host_pre: Dict[str, Dict[str, Tuple[int, int, str]]] = {
        td: snapshot_tree_manifest(td, include_hashes=True) for td in target_dirs
    }

    all_stdout: List[str] = []
    all_stderr: List[str] = []
    vrf_receipts: List[str] = []
    erofs_hits: List[str] = []
    failure_tags: List[str] = []

    control_results: List[Dict[str, object]] = []
    mutation_records: Dict[str, Dict[str, List[str]]] = {}
    unified_diffs: List[str] = []
    ab_comparison_obj: Optional[Dict[str, object]] = None
    ab_markdown_str = ""
    ab_pass = True
    parsed_single_tx: Dict[str, Dict[str, object]] = {}

    try:
        primary_overlay_dir = os.path.join(overlays_root, "primary")
        primary_binds: List[Tuple[str, str]] = []
        for idx, td in enumerate(target_dirs):
            clone_p = os.path.join(primary_overlay_dir, f"t{idx}_{os.path.basename(td)}")
            clone_cow_directory(td, clone_p, allowed_parent=overlays_root)
            primary_binds.append((clone_p, td))

        for c_idx, cmd_str in enumerate(args.cmds, 1):
            rc, out, err, timed_out = run_in_bwrap(
                shell_cmd=cmd_str,
                cwd=cwd,
                target_binds=primary_binds,
                writable_dirs=writable_dirs,
                timeout_sec=args.timeout,
                allow_net=effective_allow_net,
            )
            all_stdout.append(f"=== [CMD {c_idx}] (rc={rc}) {cmd_str} ===\n{out}")
            all_stderr.append(f"=== [CMD {c_idx}] (rc={rc}) {cmd_str} ===\n{err}")

            if rc == 0:
                for m_vrf in VRF_RE.findall(out + "\n" + err):
                    if m_vrf not in vrf_receipts:
                        vrf_receipts.append(m_vrf)
            for m_ro in EROFS_RE.findall(out + "\n" + err):
                hit = m_ro.strip()
                if hit not in erofs_hits:
                    erofs_hits.append(hit)

            c_exp = control_expectations.get(c_idx, {})
            exp_rc = c_exp.get("expect_exit", 0)
            exp_tokens_raw = c_exp.get("expect_output_contains")
            exp_tokens: List[str] = []
            if isinstance(exp_tokens_raw, str) and exp_tokens_raw.strip():
                exp_tokens = [exp_tokens_raw.strip()]
            elif isinstance(exp_tokens_raw, list):
                exp_tokens = [str(x).strip() for x in exp_tokens_raw if str(x).strip()]

            combined_c_out = out + "\n" + err
            rc_matches = (rc == int(exp_rc)) if exp_rc is not None else (rc == 0)
            tokens_match = all(tok in combined_c_out for tok in exp_tokens)
            c_passed = rc_matches and tokens_match and (not timed_out)

            control_results.append(
                {
                    "index": c_idx,
                    "cmd": cmd_str,
                    "returncode": rc,
                    "timed_out": timed_out,
                    "passed": c_passed,
                }
            )
            if not c_passed:
                if erofs_hits and "PATH_ESCAPE_BLOCKED" not in failure_tags:
                    failure_tags.append("PATH_ESCAPE_BLOCKED")
                elif "UNBACKED CLAIMS DETECTED" in out and "ACCURACY_DRIFT" not in failure_tags:
                    failure_tags.append("ACCURACY_DRIFT")
                elif "LOGIC_DEFECT" not in failure_tags:
                    failure_tags.append("LOGIC_DEFECT")

        mode_def_model, mode_def_effort = MODE_DEFAULT_MODEL_TIERS.get(args.mode, ("none", ""))
        if has_ab_dirs:
            ab_comparison_obj, ab_markdown_str, ab_tags, ab_pass = evaluate_ab_comparison(
                blind_dir=blind_dir_abs,
                visible_dir=visible_dir_abs,
                blind_transcript=blind_tx_path,
                visible_transcript=visible_tx_path,
                compare_sources=compare_sources_abs,
                repo_root=repo_root_abs,
                cwd=cwd,
                target_binds=primary_binds,
                writable_dirs=writable_dirs,
                timeout_sec=args.timeout,
                vrf_receipts_out=vrf_receipts,
                cli_model_id=args.model_id.strip(),
                cli_effort=args.effort.strip(),
                mode_default_model_id=mode_def_model,
                mode_default_effort=mode_def_effort,
            )
            all_stdout.append(f"=== [AB_COMPARISON] (passed={ab_pass}) ===\n{ab_markdown_str}")
            for t in ab_tags:
                if t not in failure_tags:
                    failure_tags.append(t)
        elif blind_tx_path or visible_tx_path:
            for arm_lbl, tx_p in (("Blind", blind_tx_path), ("Visible", visible_tx_path)):
                if not tx_p:
                    continue
                tx_tel = parse_transcript_telemetry(tx_p)
                parsed_single_tx[tx_p] = tx_tel
                if tx_tel.get("truncated_fields_detected"):
                    if "TRUNCATED_TRANSCRIPT_FIELD" not in failure_tags:
                        failure_tags.append("TRUNCATED_TRANSCRIPT_FIELD")
                    tf_list = list(tx_tel["truncated_fields_detected"])
                    all_stderr.append(
                        f"=== [TRANSCRIPT ATTESTATION FAIL] {arm_lbl} ({tx_p}) ===\n"
                        f"[TRUNCATED_TRANSCRIPT_FIELD] Compact transcript contains truncated step field(s) "
                        f"without transcript_full.jsonl: {', '.join(tf_list[:5])}\n"
                    )

        for clone_p, td in primary_binds:
            post_clone_manifest = snapshot_tree_manifest(
                clone_p, include_hashes=True, reference_manifest=host_pre[td]
            )
            created, modified, deleted = diff_manifests(host_pre[td], post_clone_manifest)
            label = os.path.basename(td) or td
            mutation_records[td] = {"created": created, "modified": modified, "deleted": deleted}
            if created or modified or deleted:
                udiff = build_unified_diff(label, td, clone_p, created, modified, deleted)
                if udiff:
                    unified_diffs.append(udiff)

        fault_results: List[Dict[str, object]] = []
        for f_idx, raw_entry in enumerate(parsed_fault_cases, 1):
            f_overlay_dir = os.path.join(overlays_root, f"fault_{f_idx}")
            f_binds: List[Tuple[str, str]] = []
            for idx, td in enumerate(target_dirs):
                f_clone = os.path.join(f_overlay_dir, f"t{idx}_{os.path.basename(td)}")
                clone_cow_directory(td, f_clone, allowed_parent=overlays_root)
                f_binds.append((f_clone, td))

            raw_fc, setup_cmd, validator_cmd, inline_exp_tokens = _parse_fault_case_entry(raw_entry)

            setup_rc = 0
            w_pre_fault: Dict[str, Dict[str, Tuple[int, int, str]]] = {}
            if setup_cmd:
                for wd in writable_dirs:
                    if os.path.isdir(wd):
                        w_pre_fault[wd] = snapshot_tree_manifest(wd, include_hashes=True)
                setup_rc, s_out, s_err, _ = run_in_bwrap(
                    shell_cmd=setup_cmd,
                    cwd=cwd,
                    target_binds=f_binds,
                    writable_dirs=writable_dirs,
                    timeout_sec=args.timeout,
                    allow_net=effective_allow_net,
                )
                all_stdout.append(f"=== [FAULT {f_idx} SETUP] (rc={setup_rc}) {setup_cmd} ===\n{s_out}")
                all_stderr.append(f"=== [FAULT {f_idx} SETUP] (rc={setup_rc}) {setup_cmd} ===\n{s_err}")

            if setup_rc != 0:
                fault_results.append(
                    {
                        "index": f_idx,
                        "fault_case": raw_fc,
                        "setup_rc": setup_rc,
                        "validator_rc": None,
                        "caught": False,
                        "status": "FAULT_SETUP_ERROR",
                    }
                )
                if "FAULT_SETUP_ERROR" not in failure_tags:
                    failure_tags.append("FAULT_SETUP_ERROR")
                continue

            if setup_cmd and not args.allow_noop_setup:
                setup_mutations = 0
                for f_clone, td in f_binds:
                    f_post = snapshot_tree_manifest(f_clone, include_hashes=True, reference_manifest=host_pre[td])
                    fc, fm, fd = diff_manifests(host_pre[td], f_post)
                    setup_mutations += len(fc) + len(fm) + len(fd)
                for wd, pre_m in w_pre_fault.items():
                    if os.path.isdir(wd):
                        w_post = snapshot_tree_manifest(wd, include_hashes=True, reference_manifest=pre_m)
                        wc, wm, wd_del = diff_manifests(pre_m, w_post)
                        setup_mutations += len(wc) + len(wm) + len(wd_del)
                if setup_mutations == 0:
                    all_stderr.append(
                        f"=== [FAULT {f_idx} SETUP NO-OP] setup_cmd exited 0 without mutating any target/writable file ===\n"
                    )
                    fault_results.append(
                        {
                            "index": f_idx,
                            "fault_case": raw_fc,
                            "setup_rc": setup_rc,
                            "validator_rc": None,
                            "caught": False,
                            "status": "FAULT_SETUP_NOOP",
                        }
                    )
                    if "FAULT_SETUP_NOOP" not in failure_tags:
                        failure_tags.append("FAULT_SETUP_NOOP")
                    continue

            if validator_cmd == "@ab-compare" and has_ab_dirs:
                _, f_ab_md, f_ab_tags, f_ab_pass = evaluate_ab_comparison(
                    blind_dir=blind_dir_abs,
                    visible_dir=visible_dir_abs,
                    blind_transcript=blind_tx_path,
                    visible_transcript=visible_tx_path,
                    compare_sources=compare_sources_abs,
                    repo_root=repo_root_abs,
                    cwd=cwd,
                    target_binds=f_binds,
                    writable_dirs=writable_dirs,
                    timeout_sec=args.timeout,
                    vrf_receipts_out=[],
                )
                v_rc = 0 if f_ab_pass else 1
                v_out = f"tags={f_ab_tags}\n{f_ab_md}"
                v_err = ""
                v_to = False
            else:
                v_rc, v_out, v_err, v_to = run_in_bwrap(
                    shell_cmd=validator_cmd,
                    cwd=cwd,
                    target_binds=f_binds,
                    writable_dirs=writable_dirs,
                    timeout_sec=args.timeout,
                    allow_net=effective_allow_net,
                )
            all_stdout.append(f"=== [FAULT {f_idx} VALIDATOR] (rc={v_rc}) {validator_cmd} ===\n{v_out}")
            all_stderr.append(f"=== [FAULT {f_idx} VALIDATOR] (rc={v_rc}) {validator_cmd} ===\n{v_err}")

            f_exp = fault_expectations.get(f_idx, {})
            f_exp_rc = f_exp.get("expect_exit")
            f_exp_tokens_raw = f_exp.get("expect_output_contains")
            f_exp_tokens: List[str] = list(inline_exp_tokens)
            if isinstance(f_exp_tokens_raw, str) and f_exp_tokens_raw.strip():
                f_exp_tokens.append(f_exp_tokens_raw.strip())
            elif isinstance(f_exp_tokens_raw, list):
                f_exp_tokens.extend(str(x).strip() for x in f_exp_tokens_raw if str(x).strip())

            combined_f_out = v_out + "\n" + v_err
            crash_markers = (
                "error: unrecognized arguments:",
                "error: the following arguments are required:",
                "Traceback (most recent call last):",
                "SyntaxError:",
                "can't open file",
            )
            validator_crashed = any(
                cm in v_err and not any(cm in tok for tok in f_exp_tokens) for cm in crash_markers
            )
            rc_caught = (v_rc != 0) and (not v_to) and (not validator_crashed)
            if rc_caught and f_exp_rc is not None and str(f_exp_rc).lower() not in ("nonzero", "non-zero", "!0"):
                try:
                    if v_rc != int(f_exp_rc):
                        rc_caught = False
                except ValueError:
                    pass
            sig_matched = all(tok in combined_f_out for tok in f_exp_tokens)
            caught = rc_caught and sig_matched
            if v_to:
                status_lbl = "TIMEOUT"
            elif validator_crashed:
                status_lbl = "VALIDATOR_CRASH"
            elif (v_rc != 0) and not caught:
                status_lbl = "WRONG_FAULT_SIGNATURE"
            elif caught:
                status_lbl = "CAUGHT_FAIL_CLOSED"
            else:
                status_lbl = "FAIL_OPEN_DEFECT"

            fault_results.append(
                {
                    "index": f_idx,
                    "fault_case": raw_fc,
                    "setup_rc": setup_rc,
                    "validator_rc": v_rc,
                    "caught": caught,
                    "status": status_lbl,
                }
            )
            if not caught:
                tag_to_add = status_lbl if status_lbl in ("WRONG_FAULT_SIGNATURE", "VALIDATOR_CRASH") else "FAIL_OPEN_DEFECT"
                if tag_to_add not in failure_tags:
                    failure_tags.append(tag_to_add)

    finally:
        if not args.keep_overlay and os.path.isdir(overlays_root):
            safe_rmtree_within(overlays_root, allowed_parent=os.path.join(DEFAULT_CACHE_ROOT, "work"))

    host_mutations = 0
    for td in target_dirs:
        post_host = snapshot_tree_manifest(td, include_hashes=True, reference_manifest=host_pre[td])
        hc, hm, hd = diff_manifests(host_pre[td], post_host)
        host_mutations += len(hc) + len(hm) + len(hd)
    if host_mutations > 0 and "HOST_CONTAMINATION" not in failure_tags:
        failure_tags.append("HOST_CONTAMINATION")

    elapsed = round(time.monotonic() - t0, 3)
    controls_ok = all(bool(r["passed"]) for r in control_results)
    faults_ok = all(bool(r["caught"]) for r in fault_results)
    transcript_ok = "TRUNCATED_TRANSCRIPT_FIELD" not in failure_tags
    overall_pass = controls_ok and faults_ok and ab_pass and transcript_ok and (host_mutations == 0)

    diff_path = os.path.join(report_dir, "mutations.diff")
    stdout_path = os.path.join(report_dir, "stdout.log")
    stderr_path = os.path.join(report_dir, "stderr.log")
    report_path = os.path.join(report_dir, "report.json")
    ab_md_path = os.path.join(report_dir, "ab_comparison.md")

    with open(diff_path, "w", encoding="utf-8") as f:
        f.write("\n".join(unified_diffs))
    with open(stdout_path, "w", encoding="utf-8") as f:
        f.write("\n".join(all_stdout))
    with open(stderr_path, "w", encoding="utf-8") as f:
        f.write("\n".join(all_stderr))
    if ab_markdown_str:
        with open(ab_md_path, "w", encoding="utf-8") as f:
            f.write(ab_markdown_str)

    forensic_files_dict = {
        "report_json": report_path,
        "mutations_diff": diff_path,
        "stdout_log": stdout_path,
        "stderr_log": stderr_path,
    }
    if ab_markdown_str:
        forensic_files_dict["ab_comparison_md"] = ab_md_path

    single_tx_model = ""
    single_tx_effort = ""
    for _tx_cand in (blind_tx_path, visible_tx_path):
        if _tx_cand and not has_ab_dirs:
            _tx_m = parsed_single_tx.get(_tx_cand) or parse_transcript_telemetry(_tx_cand)
            if _tx_m.get("model_id"):
                single_tx_model = str(_tx_m["model_id"])
            if _tx_m.get("effort"):
                single_tx_effort = str(_tx_m["effort"])
    mode_def_m, mode_def_e = MODE_DEFAULT_MODEL_TIERS.get(args.mode, ("none", ""))
    cli_m = args.model_id.strip()
    cli_e = args.effort.strip()
    resolved_model_id = (
        str(ab_comparison_obj.get("blind_model_id") or "")
        if ab_comparison_obj
        else (single_tx_model or cli_m or mode_def_m)
    )
    resolved_effort = (
        str(ab_comparison_obj.get("blind_effort") or "")
        if ab_comparison_obj
        else (single_tx_effort or cli_e or (mode_def_e if resolved_model_id == mode_def_m else ""))
    )
    model_receipt_str = format_model_receipt_tag(
        args.mode,
        single_tx_model or cli_m or None,
        resolved_effort or None,
        blind_model_id=str(ab_comparison_obj.get("blind_model_id") or "") if ab_comparison_obj else None,
        visible_model_id=str(ab_comparison_obj.get("visible_model_id") or "") if ab_comparison_obj else None,
    )
    model_telemetry_obj: Dict[str, object] = {
        "mode_default_model": mode_def_m,
        "mode_default_effort": mode_def_e,
        "cli_model_id": cli_m or None,
        "cli_effort": cli_e or None,
        "resolved_model_id": resolved_model_id,
        "resolved_effort": resolved_effort or None,
        "receipt_tag": model_receipt_str,
        "blind_model_id": ab_comparison_obj.get("blind_model_id") if ab_comparison_obj else None,
        "visible_model_id": ab_comparison_obj.get("visible_model_id") if ab_comparison_obj else None,
    }

    iso_tier, cage_label = describe_isolation_tier()
    report_obj = {
        "run_id": run_id,
        "mode": args.mode,
        "isolation_tier": iso_tier,
        "cage": cage_label,
        "model_telemetry": model_telemetry_obj,
        "status": "PASS" if overall_pass else "FAIL",
        "elapsed_sec": elapsed,
        "target_dirs": target_dirs,
        "live_host_mutations": host_mutations,
        "control_results": control_results,
        "fault_results": fault_results,
        "ab_comparison": ab_comparison_obj,
        "vrf_receipts": vrf_receipts,
        "erofs_blocked_writes": erofs_hits,
        "overlay_mutations": mutation_records,
        "failure_taxonomy": failure_tags,
        "forensic_files": forensic_files_dict,
    }
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report_obj, f, indent=2)

    if args.json:
        print(json.dumps(report_obj, indent=2))
        return 0 if overall_pass else 1

    c_pass = sum(1 for r in control_results if r["passed"])
    f_pass = sum(1 for r in fault_results if r["caught"])
    total_c = sum(len(v["created"]) for v in mutation_records.values())
    total_m = sum(len(v["modified"]) for v in mutation_records.values())
    total_d = sum(len(v["deleted"]) for v in mutation_records.values())

    mut_preview: List[str] = []
    for td, mrec in mutation_records.items():
        lbl = os.path.basename(td) or td
        for p in mrec["created"][:4]:
            mut_preview.append(f"+{lbl}/{p}")
        for p in mrec["modified"][:6]:
            mut_preview.append(f"~{lbl}/{p}")
        for p in mrec["deleted"][:4]:
            mut_preview.append(f"-{lbl}/{p}")

    print(f"=== Engineering Sandbox Diagnostic Report ({run_id}) ===")
    print(
        f"[ISOLATION_RECEIPT] Mode: {args.mode} | Model: {model_receipt_str} | "
        f"Cage: {cage_label} ({len(target_dirs)} targets) | "
        f"Live Host Mutations: {host_mutations} | Elapsed: {elapsed:.2f}s"
    )
    vrf_str = ", ".join(vrf_receipts) if vrf_receipts else "none"
    fault_str = f"{f_pass}/{len(fault_results)} caught" if fault_results else "n/a"
    print(
        f"[ORACLE_VERDICT] Status: {'PASS' if overall_pass else 'FAIL'} | "
        f"Controls: {c_pass}/{len(control_results)} passed | "
        f"+faults: {fault_str} | VRF: {vrf_str}"
    )
    if ab_comparison_obj is not None:
        f_deltas = list(ab_comparison_obj.get("file_deltas") or [])
        file_summaries: List[str] = []
        for fd in f_deltas:
            f_lbl = fd["file"]
            b_ok = "PASS" if (fd["blind_doc_rc"] == 0 and fd["blind_vrf_rc"] == 0) else "FAIL"
            v_ok = "PASS" if (fd["visible_doc_rc"] == 0 and fd["visible_vrf_rc"] == 0) else "FAIL"
            file_summaries.append(
                f"{f_lbl}(Blind:{b_ok}/TBD:{fd['blind_open_tbd']} vs Vis:{v_ok}/TBD:{fd['visible_open_tbd']})"
            )
        traj = ab_comparison_obj.get("trajectory_delta") or {}
        traj_str = ""
        if traj:
            traj_str = (
                f" | Turns(B/V): {traj.get('blind_turns')}/{traj.get('visible_turns')} "
                f"| SkillsRead(B/V): {len(traj.get('blind_skill_files_read', []))}/{len(traj.get('visible_skill_files_read', []))} "
                f"| lsProbes(B/V): {traj.get('blind_ls_find_probes')}/{traj.get('visible_ls_find_probes')}"
            )
        print(f"[AB_COMPARISON_MATRIX] Shared: {len(f_deltas)} files | {'; '.join(file_summaries)}{traj_str}")
    preview_str = f" ({', '.join(mut_preview[:8])})" if mut_preview else ""
    print(
        f"[MUTATION_SUMMARY] Overlay Changes: +{total_c} ~{total_m} -{total_d}{preview_str} | "
        f"Blocked Rogue Host Writes (EROFS): {len(erofs_hits)}"
    )
    tax_str = ", ".join(failure_tags) if failure_tags else "NONE"
    print(f"[FAILURE_TAXONOMY] {tax_str}")
    if erofs_hits:
        print(f"  -> Blocked write sample: {erofs_hits[0][:140]}")
    bundle_files = "report.json, mutations.diff, stdout.log, stderr.log"
    if ab_markdown_str:
        bundle_files += ", ab_comparison.md"
    print(f"[FORENSIC_BUNDLE] {report_dir} ({bundle_files})")

    return 0 if overall_pass else 1


if __name__ == "__main__":
    sys.exit(main())
