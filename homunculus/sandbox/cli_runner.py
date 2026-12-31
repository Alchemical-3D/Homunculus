"""CLI runner for isolated CoW sandbox controls and adversarial +faults probes."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import uuid
from typing import Dict, List, Optional, Tuple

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
from homunculus.shell import shell_join

_PY_EXE = sys.executable or "python3"
VRF_RE = re.compile(r"\bVRF-[0-9a-f]{12}\b", re.IGNORECASE)
EROFS_RE = re.compile(
    r"(?:Read-only file system|\[Errno\s+30\]|\(os error 30\)|\bEROFS\s*:(?!\s*\d+\b)|:\s*EROFS\b)[^\n]*",
    re.IGNORECASE,
)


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
    parser.add_argument("--mode", choices=("dry-run",), default="dry-run")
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
    parser.add_argument("--repo-root", default="")
    parser.add_argument("--allow-net", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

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

    if not args.target_dirs:
        args.target_dirs.append(args.repo_root if args.repo_root else os.getcwd())
    if not args.cwd:
        args.cwd = args.target_dirs[0]
    if not args.cmds and not args.fault_cases:
        parser.error("At least one `--cmd` or `--fault-case` must be provided.")

    ok_bwrap, bwrap_msg = check_bwrap_available()
    if not ok_bwrap:
        print(f"[EXTRACTION BLOCKED — ABORTED] Bubblewrap containment unavailable: {bwrap_msg}", file=sys.stderr)
        return 2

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
    overall_pass = controls_ok and faults_ok and (host_mutations == 0)

    diff_path = os.path.join(report_dir, "mutations.diff")
    stdout_path = os.path.join(report_dir, "stdout.log")
    stderr_path = os.path.join(report_dir, "stderr.log")
    report_path = os.path.join(report_dir, "report.json")

    with open(diff_path, "w", encoding="utf-8") as f:
        f.write("\n".join(unified_diffs))
    with open(stdout_path, "w", encoding="utf-8") as f:
        f.write("\n".join(all_stdout))
    with open(stderr_path, "w", encoding="utf-8") as f:
        f.write("\n".join(all_stderr))

    forensic_files_dict = {
        "report_json": report_path,
        "mutations_diff": diff_path,
        "stdout_log": stdout_path,
        "stderr_log": stderr_path,
    }

    iso_tier, cage_label = describe_isolation_tier()
    report_obj = {
        "run_id": run_id,
        "mode": args.mode,
        "isolation_tier": iso_tier,
        "cage": cage_label,
        "status": "PASS" if overall_pass else "FAIL",
        "elapsed_sec": elapsed,
        "target_dirs": target_dirs,
        "live_host_mutations": host_mutations,
        "control_results": control_results,
        "fault_results": fault_results,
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
        f"[ISOLATION_RECEIPT] Mode: {args.mode} | Model: none | "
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
    preview_str = f" ({', '.join(mut_preview[:8])})" if mut_preview else ""
    print(
        f"[MUTATION_SUMMARY] Overlay Changes: +{total_c} ~{total_m} -{total_d}{preview_str} | "
        f"Blocked Rogue Host Writes (EROFS): {len(erofs_hits)}"
    )
    tax_str = ", ".join(failure_tags) if failure_tags else "NONE"
    print(f"[FAILURE_TAXONOMY] {tax_str}")
    if erofs_hits:
        print(f"  -> Blocked write sample: {erofs_hits[0][:140]}")
    print(f"[FORENSIC_BUNDLE] {report_dir} (report.json, mutations.diff, stdout.log, stderr.log)")

    return 0 if overall_pass else 1


if __name__ == "__main__":
    sys.exit(main())
