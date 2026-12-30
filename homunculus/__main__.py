"""Unified CLI entrypoint for Homunculus v2 (python3 -m homunculus ...)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from homunculus import __version__
from homunculus.config import get_runtime_status
from homunculus.shell import ensure_utf8_stdio


def _print_result(data: dict[str, Any]) -> None:
    print(json.dumps(data, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="homunculus",
        description="Homunculus v2 — Portable AI Engineer & Maker Verification & Safety Framework",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("version", help="Print Homunculus version")

    p_status = sub.add_parser("status", help="Show runtime, pack, and CoreGuard status")
    p_status.add_argument("--cwd", type=Path, default=None, help="Workspace directory to inspect")
    p_status.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    sub.add_parser("hook", help="Handle host hook event from stdin")
    sub.add_parser("mcp", help="Run warm JSON-RPC 2.0 stdio MCP server")

    p_ver = sub.add_parser("verify", help="Deterministic claim & math verifier (VRF- receipt)")
    p_ver.add_argument("--target", required=True, type=Path)
    p_ver.add_argument("--sources", required=True, nargs="+", type=Path)
    p_ver.add_argument("--repo-root", type=Path, default=None)
    p_ver.add_argument("--no-cache", action="store_true")
    p_ver.add_argument("--fail-on-tbd", action="store_true")
    p_ver.add_argument("--strict-provenance", action="store_true")
    p_ver.add_argument("--write-repo-manifest", action="store_true")

    p_aud = sub.add_parser("audit", help="Data boundary, portability, VRF staleness, or repo docs audit")
    p_aud.add_argument(
        "mode",
        choices=("boundary-worktree", "boundary-staged", "boundary-paths", "portability", "repo-docs", "vrf-staleness"),
    )
    p_aud.add_argument("--repo", type=Path, default=Path("."))
    p_aud.add_argument("--paths", nargs="*", type=Path, default=None)
    p_aud.add_argument("--safety-config", type=Path, default=None)

    p_sbx = sub.add_parser("sandbox", help="Cross-OS CoW sandbox status and dry-run")
    p_sbx.add_argument("mode", choices=("status", "dry-run"))
    p_sbx.add_argument("--target-dir", type=Path, default=None)
    p_sbx.add_argument("--timeout", type=int, default=120)
    p_sbx.add_argument(
        "--cmd",
        nargs=argparse.REMAINDER,
        default=None,
        help="Command argv to execute inside sandbox (must be last)",
    )

    p_mem = sub.add_parser(
        "memory",
        help="Optional Memory Pack admin CLI (init, init-project, audit, rebuild-index, status, extract, staged)",
    )
    mem_sub = p_mem.add_subparsers(dest="memory_command")

    pm_init = mem_sub.add_parser("init", help="Initialize a clean-slate Obsidian memory vault")
    pm_init.add_argument("vault_root", type=Path, help="Vault root directory to create/initialize")

    pm_proj = mem_sub.add_parser("init-project", help="Initialize a project hub (_project.md) inside the vault")
    pm_proj.add_argument("project", help="Project key (alphanumeric, dots, dashes, underscores)")
    pm_proj.add_argument("--entity", required=True, help="Entity boundary label (e.g., personal, acme, shared)")
    pm_proj.add_argument("--compartment", choices=("private", "public", "cleanroom"), default="private")
    pm_proj.add_argument("--repo-path", default="", help="Optional associated git repository path")
    pm_proj.add_argument("--memory-root", type=Path, default=None, help="Explicit vault root override")

    pm_aud = mem_sub.add_parser("audit", help="Audit vault entity isolation, symlinks, unlisted notes, secrets, and links")
    pm_aud.add_argument("--memory-root", type=Path, default=None, help="Explicit vault root override")

    pm_reb = mem_sub.add_parser("rebuild-index", help="Delete and rebuild disposable .cache/index.db from Markdown")
    pm_reb.add_argument("--memory-root", type=Path, default=None, help="Explicit vault root override")

    pm_st = mem_sub.add_parser("status", help="Show memory vault, index, and Nomic/FTS5 status")
    pm_st.add_argument("--memory-root", type=Path, default=None, help="Explicit vault root override")
    pm_st.add_argument("--cwd", type=Path, default=None, help="Workspace hint for .homunculus.json discovery")
    pm_st.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    pm_ext = mem_sub.add_parser("extract", help="Extract anchored text + SHA-256 from a document for distillation")
    pm_ext.add_argument("source_path", type=Path, help="Source file (.pdf, .docx, .pptx, .xlsx, .md, etc.)")
    pm_ext.add_argument("--pages", default=None, help="Optional 1-based page/slide range (e.g. '1-12,40-45')")
    pm_ext.add_argument("--max-chars", type=int, default=120000, help="Maximum extracted characters (default 120000)")
    pm_ext.add_argument("--root", type=Path, default=None, help="Optional workspace containment root")

    pm_stg = mem_sub.add_parser("staged", help="List or clear quarantined staging candidates for a project")
    pm_stg.add_argument("--project", required=True, help="Initialized project key")
    pm_stg.add_argument("--limit", type=int, default=3, help="Maximum staged candidates to return (1-20, default 3)")
    pm_stg.add_argument("--clear", action="store_true", help="Clear staged candidates for this project")
    pm_stg.add_argument("--ids", nargs="*", default=None, help="Optional specific STG-<8hex> IDs to clear with --clear")
    pm_stg.add_argument("--memory-root", type=Path, default=None, help="Explicit vault root override")

    return parser


def main(argv: list[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if raw_argv and raw_argv[0] == "sandbox" and "--cmd" in raw_argv:
        ci = raw_argv.index("--cmd")
        if ci + 1 < len(raw_argv) and raw_argv[ci + 1] == "--":
            raw_argv = raw_argv[: ci + 1] + raw_argv[ci + 2 :]
    parser = build_parser()
    args = parser.parse_args(raw_argv)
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
        return 0

    if args.command == "hook":
        from homunculus.hook_fastpath import main as hook_main

        return hook_main()

    if args.command == "mcp":
        from homunculus.mcp_stdio import serve_stdio

        return serve_stdio()

    if args.command == "verify":
        from homunculus.claims import verify_target

        res = verify_target(
            args.target,
            args.sources,
            repo_root=args.repo_root,
            no_cache=args.no_cache,
            fail_on_tbd=args.fail_on_tbd,
            strict_provenance=args.strict_provenance,
            write_repo_manifest=args.write_repo_manifest,
        )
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
        cmd = list(args.cmd or [])
        if cmd and cmd[0] == "--":
            cmd = cmd[1:]
        if not args.target_dir or not cmd:
            print("[FAIL] sandbox dry-run requires --target-dir and --cmd", file=sys.stderr)
            return 2
        res = run_dry_run(args.target_dir, cmd, timeout_s=args.timeout)
        _print_result(res)
        return int(res["exit_code"])

    if args.command == "memory":
        import sqlite3

        try:
            from homunculus.memory import (
                audit_vault,
                clear_staged_candidates,
                extract_source_text,
                init_project,
                init_vault,
                list_staged_candidates,
                memory_status,
                rebuild_index,
                resolve_memory_root,
            )
        except ModuleNotFoundError:
            print(
                "[FAIL] Optional 'memory' pack is not installed in this runtime. Reinstall with --packs core,memory.",
                file=sys.stderr,
            )
            return 2

        mcmd = getattr(args, "memory_command", None)
        try:
            if mcmd == "init":
                _print_result(init_vault(args.vault_root))
                return 0
            if mcmd == "init-project":
                vault = resolve_memory_root(args.memory_root)
                _print_result(
                    init_project(
                        vault,
                        args.project,
                        entity=args.entity,
                        compartment=args.compartment,
                        repo_path=args.repo_path,
                    )
                )
                return 0
            if mcmd == "audit":
                vault = resolve_memory_root(args.memory_root)
                res = audit_vault(vault)
                _print_result(res)
                return int(res.get("exit_code", 0))
            if mcmd == "rebuild-index":
                vault = resolve_memory_root(args.memory_root)
                _print_result(rebuild_index(vault))
                return 0
            if mcmd == "extract":
                _print_result(
                    extract_source_text(
                        args.source_path,
                        page_range=args.pages,
                        max_chars=args.max_chars,
                        allowed_root=args.root,
                    )
                )
                return 0
            if mcmd == "staged":
                vault = resolve_memory_root(args.memory_root)
                if args.clear:
                    _print_result(clear_staged_candidates(vault, project=args.project, ids=args.ids))
                else:
                    items = list_staged_candidates(vault, project=args.project, limit=args.limit)
                    _print_result({"status": "ok", "project": args.project, "count": len(items), "candidates": items})
                return 0
            if mcmd == "status":
                st = memory_status(args.memory_root, start_dir=args.cwd)
                if args.as_json:
                    _print_result(st)
                else:
                    emb = st.get("embeddings") or {}
                    print(f"Homunculus Memory: {st['status']} ({emb.get('mode', 'fts5')})")
                    print(f"  Vault Root : {st.get('vault_root') or 'unconfigured'}")
                    if st.get("configured"):
                        print(f"  Projects   : {', '.join(st.get('projects') or []) or '(none)'}")
                        print(f"  Notes      : {st.get('note_count', 0)}")
                        print(f"  References : {st.get('reference_count', 0)}")
                return 0
        except (ValueError, OSError, sqlite3.Error) as exc:
            print(f"[FAIL] {exc}", file=sys.stderr)
            return 1
        print(
            "[FAIL] memory requires a subcommand: init, init-project, audit, rebuild-index, status, extract, staged",
            file=sys.stderr,
        )
        return 2

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
