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
