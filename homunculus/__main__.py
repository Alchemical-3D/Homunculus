"""Unified CLI entrypoint for Homunculus v2 (python3 -m homunculus ...)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from homunculus import __version__
from homunculus.config import get_runtime_status, resolve_memory_root
from homunculus.shell import ensure_utf8_stdio

_DEFAULT_CHAR_BUDGET = 8000


def _require_memory_root(explicit: Path | None) -> Path:
    root = explicit.expanduser().resolve() if explicit else resolve_memory_root()
    if root is None:
        raise SystemExit("[FAIL] Could not locate <memory_root>. Pass --memory-root or configure .homunculus.json.")
    return root


def _print_result(data: dict[str, Any]) -> None:
    print(json.dumps(data, indent=2))


def _add_memory_subparser(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    p_mem = sub.add_parser("memory", help="Markdown-first FTS5 dynamic memory engine")
    p_mem.add_argument("--memory-root", type=Path, default=None, help="Explicit <memory_root> directory")
    p_mem.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    msub = p_mem.add_subparsers(dest="mem_action", required=True)

    p_init = msub.add_parser("init", help="Initialize a dynamic memory vault")
    p_init.add_argument("--mode", choices=("headless", "obsidian"), default="headless")

    p_ip = msub.add_parser("init-project", help="Initialize a project dossier and task umbrella")
    p_ip.add_argument("--project", required=True)
    p_ip.add_argument("--entity", required=True)
    p_ip.add_argument("--compartment", default="private")
    p_ip.add_argument("--repo-path", default="")

    p_ks = msub.add_parser("kickstart", help="Turn-1 project kickoff packet (dated handoff + drift + pinned manifest)")
    p_ks.add_argument("--project", required=True)
    p_ks.add_argument("--query", default=None)
    p_ks.add_argument("--preflight", dest="preflight_file", default=None)
    p_ks.add_argument("--handoff-file", default=None, help="Optional earlier dated handoff file or substring to fork/rewind from")
    p_ks.add_argument("--budget", type=int, default=_DEFAULT_CHAR_BUDGET)

    p_pf = msub.add_parser("preflight", help="Pre-edit radar for a target file")
    p_pf.add_argument("--project", required=True)
    p_pf.add_argument("--file", dest="target_file", required=True)
    p_pf.add_argument("--budget", type=int, default=_DEFAULT_CHAR_BUDGET)

    p_rec = msub.add_parser("recall", help="Entity-isolated FTS5 (+ optional embeddings) recall")
    p_rec.add_argument("query")
    p_rec.add_argument("--project", default=None)
    p_rec.add_argument("--entity", default=None)
    p_rec.add_argument("--include-archived", action="store_true")
    p_rec.add_argument("--compact", action="store_true")
    p_rec.add_argument("--top-k", type=int, default=None)
    p_rec.add_argument("--budget", type=int, default=_DEFAULT_CHAR_BUDGET)

    p_add = msub.add_parser("add", help="Append a new lesson entry")
    p_add.add_argument("--project", required=True)
    p_add.add_argument("--title", required=True)
    p_add.add_argument("--symptom", required=True)
    p_add.add_argument("--root-cause", required=True)
    p_add.add_argument("--guardrail", required=True)
    p_add.add_argument("--status", choices=("pinned", "active", "archived"), default="active")
    p_add.add_argument("--archetype", choices=("TRAP", "DEAD-END", "TRADE-OFF", "WIN", "NOTE"), default="TRAP")
    p_add.add_argument("--scope", default="global")
    p_add.add_argument("--files", nargs="*", default=None)

    p_st = msub.add_parser("set-status", help="Set a lesson's gravity status (pinned|active|archived)")
    p_st.add_argument("--project", required=True)
    p_st.add_argument("--lesson-id", required=True)
    p_st.add_argument("--status", choices=("pinned", "active", "archived"), required=True)
    p_st.add_argument("--reason", default="")

    p_ho = msub.add_parser("handoff", help="Write a dated Markdown handoff under Handoffs/<Project>/ and update hub pointer")
    p_ho.add_argument("--project", required=True)
    p_ho.add_argument("--summary", default="")
    p_ho.add_argument("--body-file", type=Path, default=None, help="Path to rich Markdown handoff body file")
    p_ho.add_argument("--title", default=None)
    p_ho.add_argument("--next", dest="next_steps", nargs="*", default=None)
    p_ho.add_argument("--head-sha", default=None)
    p_ho.add_argument("--vrf-receipt", default=None)
    p_ho.add_argument("--anchors", nargs="*", default=None, help="Explicit embedded memory anchors (LL-*, PRIN-*, INV:*)")
    p_ho.add_argument("--ref-files", nargs="*", default=None, help="Explicit referenced workspace files")

    p_lh = msub.add_parser("list-handoffs", help="List dated handoffs under Handoffs/<Project>/ (newest first)")
    p_lh.add_argument("--project", required=True)
    p_lh.add_argument("--limit", type=int, default=20, help="Max handoffs to return (0 for all)")

    p_tr = msub.add_parser("sync-tree", help="Sync AUTO-TREE and Directory indexes")
    p_tr.add_argument("--project", default=None)
    p_tr.add_argument("--repo-path", type=Path, default=None)

    msub.add_parser("audit", help="Run non-blocking memory hygiene checks")

    p_wk = msub.add_parser("weekly-cleanup", help="Inspect or acknowledge the zero-daemon weekly cleanup digest")
    p_wk.add_argument("--ack", action="store_true", help="Mark the current week's cleanup addressed/dismissed and stamp a fresh baseline")

    p_pp = msub.add_parser("promote-principle", help="Promote a decontaminated principle into Principles/")
    p_pp.add_argument("--title", required=True)
    p_pp.add_argument("--context", required=True)
    p_pp.add_argument("--rule", required=True)
    p_pp.add_argument("--archetype", choices=("TRAP", "DEAD-END", "TRADE-OFF", "WIN", "NOTE"), default="TRAP")
    p_pp.add_argument("--scope", default="global")

    p_mig = msub.add_parser("migrate", help="Migrate a v0.3.8 vault to v2 dynamic memory")
    p_mig.add_argument("--dry-run", action="store_true", help="Inspect vault without mutating any files")
    p_mig.add_argument("--no-agents-update", action="store_true", help="Do not overwrite memory/AGENTS.md")


def _dispatch_memory(args: argparse.Namespace) -> int:
    from homunculus.memory import (
        ack_weekly_cleanup,
        add_lesson,
        audit_vault,
        check_weekly_cleanup,
        init_memory,
        init_project,
        kickstart,
        list_handoffs,
        migrate_vault,
        preflight,
        promote_principle,
        recall,
        save_handoff,
        set_lesson_status,
        sync_directory_indexes,
        sync_project_tree,
    )
    from homunculus.text_utils import read_handoff_body_file

    act = args.mem_action
    root = _require_memory_root(args.memory_root)
    if act == "init":
        res = init_memory(root, mode=args.mode)
    elif act == "init-project":
        res = init_project(root, args.project, args.entity, compartment=args.compartment, repo_path=args.repo_path)
    elif act == "kickstart":
        res = kickstart(
            root,
            args.project,
            query=args.query,
            preflight_file=args.preflight_file,
            handoff_file=args.handoff_file,
            char_budget=args.budget,
        )
    elif act == "preflight":
        res = preflight(root, args.project, args.target_file, char_budget=args.budget)
    elif act == "recall":
        res = recall(
            root,
            args.query,
            project=args.project,
            entity=args.entity,
            include_archived=args.include_archived,
            top_k=args.top_k,
            compact=args.compact,
            char_budget=args.budget,
        )
    elif act == "add":
        res = add_lesson(
            root,
            args.project,
            args.title,
            args.symptom,
            args.root_cause,
            args.guardrail,
            status=args.status,
            archetype=args.archetype,
            scope=args.scope,
            files=args.files,
        )
    elif act == "set-status":
        res = set_lesson_status(root, args.project, args.lesson_id, args.status, reason=args.reason)
    elif act == "handoff":
        body_text = read_handoff_body_file(args.body_file, context="homunculus memory handoff") if args.body_file else None
        res = save_handoff(
            root,
            args.project,
            summary=args.summary,
            next_steps=args.next_steps,
            repo_head_sha=args.head_sha,
            body=body_text,
            title=args.title,
            memory_anchors=args.anchors,
            referenced_files=args.ref_files,
            vrf_receipt=args.vrf_receipt,
        )
    elif act == "list-handoffs":
        all_items = list_handoffs(root, args.project)
        shown = all_items if args.limit <= 0 else all_items[: args.limit]
        res = {
            "status": "ok",
            "project": args.project,
            "count": len(shown),
            "total_handoffs": len(all_items),
            "truncated": len(shown) < len(all_items),
            "handoffs": shown,
        }
    elif act == "sync-tree":
        res = sync_project_tree(root, args.project, repo_path=args.repo_path) if args.project else sync_directory_indexes(root)
    elif act == "audit":
        res = audit_vault(root)
    elif act == "weekly-cleanup":
        res = ack_weekly_cleanup(root) if args.ack else check_weekly_cleanup(root)
    elif act == "promote-principle":
        res = promote_principle(root, args.title, args.context, args.rule, archetype=args.archetype, scope=args.scope)
    elif act == "migrate":
        res = migrate_vault(root, dry_run=args.dry_run, update_agents_md=not args.no_agents_update)
    else:
        return 2

    _print_result(res)
    return 0 if res.get("status") != "issues_found" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="homunculus",
        description="Homunculus v2 — Portable AI Co-Engineering & Verification Framework",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("version", help="Print Homunculus version")

    p_status = sub.add_parser("status", help="Show runtime, memory, pack, and CoreGuard status")
    p_status.add_argument("--cwd", type=Path, default=None, help="Workspace directory to inspect")
    p_status.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    sub.add_parser("hook", help="Handle Antigravity/Claude Code hook event from stdin")
    sub.add_parser("mcp", help="Run warm JSON-RPC 2.0 stdio MCP server")
    _add_memory_subparser(sub)

    p_ver = sub.add_parser("verify", help="Deterministic claim & math verifier (VRF- receipt)")
    p_ver.add_argument("--target", required=True, type=Path)
    p_ver.add_argument("--sources", required=True, nargs="+", type=Path)
    p_ver.add_argument("--repo-root", type=Path, default=None)
    p_ver.add_argument("--no-cache", action="store_true")
    p_ver.add_argument("--fail-on-tbd", action="store_true")
    p_ver.add_argument("--strict-provenance", action="store_true")
    p_ver.add_argument("--write-repo-manifest", action="store_true")

    p_aud = sub.add_parser("audit", help="Data boundary, portability, memory hygiene, or repo docs audit")
    p_aud.add_argument(
        "mode",
        choices=("boundary-worktree", "boundary-staged", "boundary-paths", "portability", "memory-hygiene", "repo-docs", "vrf-staleness"),
    )
    p_aud.add_argument("--repo", type=Path, default=Path("."))
    p_aud.add_argument("--paths", nargs="*", type=Path, default=None)
    p_aud.add_argument("--safety-config", type=Path, default=None)
    p_aud.add_argument("--memory-root", type=Path, default=None)

    p_sbx = sub.add_parser("sandbox", help="Cross-OS CoW sandbox status and dry-run")
    p_sbx.add_argument("mode", choices=("status", "dry-run"))
    p_sbx.add_argument("--target-dir", type=Path, default=None)
    p_sbx.add_argument("--cmd", nargs="+", default=None)
    p_sbx.add_argument("--timeout", type=int, default=120)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command != "mcp":
        ensure_utf8_stdio()

    if args.command == "version":
        print(f"homunculus {__version__}")
        return 0

    if args.command == "status":
        st = get_runtime_status(args.cwd)
        if args.as_json:
            print(json.dumps(st, indent=2))
        else:
            print(f"Homunculus v{st['version']}")
            print(f"  Runtime Root : {st['runtime_root']}")
            print(f"  Installed    : {st['installed_root'] or 'uninstalled (source checkout)'}")
            print(f"  CoreGuard    : {st['core_guard']} (dev_mode={st['dev_mode']})")
            print(f"  Packs        : {', '.join(st['packs'])}")
            print(f"  Memory Root  : {st['memory_root'] or 'uninitialized'} (exists={st['memory_exists']})")
            print(f"  Embeddings   : {'enabled' if st['embeddings_enabled'] else 'disabled (FTS5 only)'}")
        return 0

    if args.command == "hook":
        from homunculus.hook_fastpath import main as hook_main

        return hook_main()

    if args.command == "mcp":
        from homunculus.mcp_stdio import serve_stdio

        return serve_stdio()

    if args.command == "memory":
        return _dispatch_memory(args)

    if args.command == "verify":
        from homunculus.claims import verify_target

        res = verify_target(args.target, args.sources, repo_root=args.repo_root, no_cache=args.no_cache, fail_on_tbd=args.fail_on_tbd, strict_provenance=args.strict_provenance, write_repo_manifest=args.write_repo_manifest)
        _print_result(res)
        return int(res["exit_code"])

    if args.command == "audit":
        if args.mode == "boundary-worktree":
            from homunculus.safety import scan_worktree

            res = scan_worktree(args.repo, safety_config=args.safety_config)
        elif args.mode == "boundary-staged":
            from homunculus.safety import scan_staged

            res = scan_staged(args.repo, safety_config=args.safety_config)
        elif args.mode == "boundary-paths":
            from homunculus.safety import scan_paths

            res = scan_paths(args.paths or [], safety_config=args.safety_config)
        elif args.mode == "portability":
            from homunculus.safety import audit_repository

            res = audit_repository(args.repo)
        elif args.mode == "memory-hygiene":
            from homunculus.memory import audit_vault

            res = audit_vault(_require_memory_root(args.memory_root))
        elif args.mode == "repo-docs":
            from homunculus.packs import run_repo_docs_audit

            res = run_repo_docs_audit(args.repo)
        elif args.mode == "vrf-staleness":
            from homunculus.claims.registry import audit_receipt_staleness

            res = audit_receipt_staleness(args.repo)
        else:
            return 2
        _print_result(res)
        if "exit_code" in res:
            return int(res["exit_code"])
        if "passed" in res:
            return 0 if bool(res["passed"]) else 1
        return 0 if res.get("status") in ("ok", "PASS") else 1

    if args.command == "sandbox":
        from homunculus.sandbox import run_dry_run, sandbox_status

        if args.mode == "status":
            _print_result(sandbox_status())
            return 0
        if not args.target_dir or not args.cmd:
            print("[FAIL] sandbox dry-run requires --target-dir and --cmd", file=sys.stderr)
            return 2
        res = run_dry_run(args.target_dir, args.cmd, timeout_s=args.timeout)
        _print_result(res)
        return int(res["exit_code"])

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
