"""Pure-stdlib JSON-RPC 2.0 MCP stdio server for Homunculus v2.

Zero third-party dependencies (no `pip install mcp`).
Supports both newline-delimited JSON-RPC and `Content-Length` framed streams.
Exposes 4 focused engineering tools:
  - homunculus_memory  (Markdown-first FTS5 + opt-in local embeddings)
  - homunculus_verify  (deterministic claim/math verification with VRF- receipts)
  - homunculus_audit   (data boundary, portability, memory hygiene, optional repo docs)
  - homunculus_sandbox (Cross-OS CoW dry-run sandbox)
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from homunculus import __version__
from homunculus.claims import verify_target
from homunculus.claims.registry import audit_receipt_staleness
from homunculus.config import resolve_memory_root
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
from homunculus.memory.recall import DEFAULT_CHAR_BUDGET
from homunculus.packs import run_repo_docs_audit
from homunculus.safety import audit_repository, scan_paths, scan_staged, scan_worktree
from homunculus.sandbox import run_dry_run, sandbox_status

_MAX_FRAME_BYTES = 16 * 1024 * 1024
_MAX_HEADER_LINE_BYTES = 16 * 1024
_MAX_HEADER_COUNT = 64
_MAX_HANDOFF_BODY_BYTES = 512 * 1024
_ALLOWED_ENV_TEMPLATES = frozenset({".env.example", ".env.template", ".env.sample"})
_BLOCKED_BODY_FILENAMES = frozenset(
    {"id_rsa", "id_ed25519", "id_ecdsa", "id_dsa", "credentials.json", "token.json", ".netrc"}
)
_BLOCKED_BODY_EXTS = (".env", ".pem", ".key", ".p12", ".pfx", ".keystore")


def _is_blocked_credential_name(name: str) -> bool:
    low = name.lower()
    if low in _ALLOWED_ENV_TEMPLATES:
        return False
    if low == ".env" or low.startswith(".env.") or low.endswith(_BLOCKED_BODY_EXTS):
        return True
    if low in _BLOCKED_BODY_FILENAMES:
        return True
    if low.startswith(("client_secret", "token_")) and low.endswith(".json"):
        return True
    if low.startswith(("id_rsa.", "id_ed25519.", "id_ecdsa.", "id_dsa.")):
        return True
    return False


def read_handoff_body_file(raw_path: str | Path, *, context: str = "homunculus_memory") -> str:
    """Safely read a UTF-8 handoff body file (<= 512 KB), blocking credential paths including symlink targets."""
    bf_raw = Path(raw_path).expanduser()
    try:
        bf_resolved = bf_raw.resolve()
    except OSError as exc:
        raise ValueError(f"{context} body_file cannot be resolved: {bf_raw} ({exc})") from exc
    for candidate_name in (bf_raw.name, bf_resolved.name):
        if _is_blocked_credential_name(candidate_name):
            raise ValueError(f"{context} body_file blocked credential filename: {candidate_name}")
    if not bf_resolved.is_file():
        raise ValueError(f"{context} body_file does not exist or is not a file: {bf_raw}")
    size = bf_resolved.stat().st_size
    if size > _MAX_HANDOFF_BODY_BYTES:
        raise ValueError(f"{context} body_file exceeds 512 KB limit ({size} B)")
    return bf_resolved.read_text(encoding="utf-8").strip()


def get_tool_definitions() -> list[dict[str, Any]]:
    return [
        {
            "name": "homunculus_memory",
            "description": (
                "Dynamic Markdown-first FTS5 (+ opt-in local embeddings) engineering memory. "
                "Actions: kickstart, preflight, recall, add, set_status, handoff, list_handoffs, sync_tree, "
                "audit, weekly_cleanup, promote_principle, migrate, init, init_project."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": [
                            "kickstart",
                            "preflight",
                            "recall",
                            "add",
                            "set_status",
                            "handoff",
                            "list_handoffs",
                            "sync_tree",
                            "audit",
                            "weekly_cleanup",
                            "promote_principle",
                            "migrate",
                            "init",
                            "init_project",
                        ],
                    },
                    "memory_root": {"type": "string", "description": "Optional explicit <memory_root> path"},
                    "project": {"type": "string"},
                    "entity": {"type": "string"},
                    "compartment": {"type": "string"},
                    "repo_path": {"type": "string"},
                    "query": {"type": "string"},
                    "target_file": {"type": "string"},
                    "handoff_file": {"type": "string", "description": "Optional dated handoff filename or substring for forking/rewinding on kickstart"},
                    "lesson_id": {"type": "string"},
                    "title": {"type": "string"},
                    "symptom": {"type": "string"},
                    "root_cause": {"type": "string"},
                    "guardrail": {"type": "string"},
                    "context": {"type": "string"},
                    "rule": {"type": "string"},
                    "summary": {"type": "string"},
                    "body": {"type": "string", "description": "Full rich Markdown handoff body written verbatim to Handoffs/<Project>/"},
                    "body_file": {"type": "string", "description": "Optional path to a UTF-8 Markdown file (<= 512 KB) to ingest as the handoff body without re-emitting inline"},
                    "next_steps": {"type": "array", "items": {"type": "string"}},
                    "head_sha": {"type": "string"},
                    "vrf_receipt": {"type": "string"},
                    "memory_anchors": {"type": "array", "items": {"type": "string"}},
                    "referenced_files": {"type": "array", "items": {"type": "string"}},
                    "status": {"type": "string", "enum": ["pinned", "active", "archived"]},
                    "archetype": {"type": "string", "enum": ["TRAP", "DEAD-END", "TRADE-OFF", "WIN", "NOTE"]},
                    "scope": {"type": "string"},
                    "files": {"type": "array", "items": {"type": "string"}},
                    "reason": {"type": "string"},
                    "include_archived": {"type": "boolean"},
                    "compact": {"type": "boolean", "description": "Return lean 1-line handles instead of full bodies (best for N=0 probes or parallel reads)"},
                    "dry_run": {"type": "boolean"},
                    "ack": {"type": "boolean", "description": "For weekly_cleanup: mark the current week's cleanup addressed/dismissed and stamp a fresh baseline"},
                    "top_k": {"type": "integer"},
                    "limit": {"type": "integer", "description": "Max items returned by list_handoffs (default 20; 0 for all)"},
                    "char_budget": {"type": "integer"},
                    "mode": {"type": "string", "enum": ["headless", "obsidian"]},
                },
                "required": ["action"],
            },
        },
        {
            "name": "homunculus_verify",
            "description": (
                "Deterministic claim, dimensional math, and citation verification producing a VRF-<12hex> receipt."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "target": {"type": "string", "description": "Path to target Markdown document to verify"},
                    "sources": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Authoritative source files or directories",
                    },
                    "repo_root": {"type": "string", "description": "Optional repository root for relative anchors"},
                    "no_cache": {"type": "boolean"},
                    "fail_on_tbd": {"type": "boolean"},
                    "strict_provenance": {"type": "boolean"},
                    "write_repo_manifest": {"type": "boolean"},
                },
                "required": ["target", "sources"],
            },
        },
        {
            "name": "homunculus_audit",
            "description": (
                "Run data-boundary/secret scan, portability check, memory hygiene lint, or optional repo docs audit."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "mode": {
                        "type": "string",
                        "enum": [
                            "boundary_worktree",
                            "boundary_staged",
                            "boundary_paths",
                            "portability",
                            "memory_hygiene",
                            "repo_docs",
                            "vrf_staleness",
                        ],
                    },
                    "repo": {"type": "string"},
                    "paths": {"type": "array", "items": {"type": "string"}},
                    "safety_config": {"type": "string"},
                    "memory_root": {"type": "string"},
                },
                "required": ["mode"],
            },
        },
        {
            "name": "homunculus_sandbox",
            "description": "Cross-OS Copy-on-Write sandbox status and isolated dry-run execution.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "mode": {"type": "string", "enum": ["status", "dry_run"]},
                    "target_dir": {"type": "string"},
                    "command": {"type": "array", "items": {"type": "string"}},
                    "timeout_s": {"type": "integer"},
                },
                "required": ["mode"],
            },
        },
    ]


_AUDIT_SEV_RANK = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "WARN": 3, "LOW": 4, "INFO": 5}


def _maybe_spill_audit_bundle(mode: str, result: dict[str, Any]) -> dict[str, Any]:
    """Keep huge (>4 KB, >20 item) homunculus_audit payloads bounded inline while preserving full JSON on disk."""
    if not isinstance(result, dict):
        return result
    list_key = next((k for k in ("findings", "violations") if isinstance(result.get(k), list) and len(result[k]) > 20), None)
    if list_key is None:
        return result
    raw_json = json.dumps(result, ensure_ascii=False, indent=2)
    if len(raw_json.encode("utf-8", errors="ignore")) <= 4096:
        return result
    base_dir = Path(os.environ.get("HOMUNCULUS_AUDIT_CACHE_DIR") or (Path.home() / ".cache" / "homunculus_audit" / "runs"))
    bundle_path = ""
    try:
        base_dir.mkdir(parents=True, exist_ok=True)
        bp = base_dir / f"{time.strftime('%Y%m%d_%H%M%S')}_{mode}.json"
        bp.write_text(raw_json, encoding="utf-8")
        bundle_path = str(bp)
    except OSError:
        bundle_path = ""
    items = list(result[list_key])
    if any(isinstance(it, dict) and "severity" in it for it in items):
        items.sort(key=lambda it: _AUDIT_SEV_RANK.get(str(it.get("severity", "")).upper(), 9) if isinstance(it, dict) else 9)
    out = dict(result)
    out[list_key] = items[:20]
    out["truncated_inline"] = True
    out["inline_count"] = 20
    out["total_count"] = len(items)
    if bundle_path:
        out["bundle_path"] = bundle_path
    return out


def _req(args: dict[str, Any], key: str, tool: str) -> str:
    val = args.get(key)
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f"{tool} missing required argument '{key}'")
    return val.strip()


def _resolve_mem(args: dict[str, Any]) -> Path:
    explicit = args.get("memory_root")
    if isinstance(explicit, str) and explicit.strip():
        return Path(explicit.strip()).expanduser().resolve()
    for hint_key in ("repo_path", "repo", "target_file"):
        raw_hint = args.get(hint_key)
        if isinstance(raw_hint, str) and raw_hint.strip():
            try:
                hint_path = Path(raw_hint.strip()).expanduser().resolve()
                found = resolve_memory_root(hint_path)
                if found is not None:
                    return found
            except OSError:
                continue
    found = resolve_memory_root()
    if found is None:
        # Last-resort fallback for workspace-less MCP servers spawned outside $HOME (e.g. cwd=/):
        # strictly after explicit memory_root, repo hints, env vars, and CWD discovery.
        try:
            found = resolve_memory_root(Path.home())
        except OSError:
            found = None
    if found is None:
        raise ValueError("Could not locate <memory_root>. Provide memory_root or configure .homunculus.json.")
    return found


def dispatch_tool_call(name: str, arguments: dict[str, Any] | None) -> dict[str, Any]:
    args = dict(arguments or {})

    if name == "homunculus_memory":
        action = _req(args, "action", name)
        root = _resolve_mem(args)
        if action == "init":
            return init_memory(root, mode=str(args.get("mode") or "headless"))
        if action == "init_project":
            return init_project(
                root,
                _req(args, "project", name),
                _req(args, "entity", name),
                compartment=str(args.get("compartment") or "private"),
                repo_path=str(args.get("repo_path") or ""),
            )
        if action == "kickstart":
            return kickstart(
                root,
                _req(args, "project", name),
                query=args.get("query"),
                preflight_file=args.get("target_file"),
                handoff_file=args.get("handoff_file"),
                char_budget=int(args.get("char_budget") or DEFAULT_CHAR_BUDGET),
            )
        if action == "preflight":
            return preflight(
                root,
                _req(args, "project", name),
                _req(args, "target_file", name),
                char_budget=int(args.get("char_budget") or DEFAULT_CHAR_BUDGET),
            )
        if action == "recall":
            raw_top_k = args.get("top_k")
            return recall(
                root,
                _req(args, "query", name),
                project=args.get("project"),
                entity=args.get("entity"),
                include_archived=bool(args.get("include_archived", False)),
                top_k=int(raw_top_k) if raw_top_k is not None else None,
                compact=bool(args.get("compact", False)),
                char_budget=int(args.get("char_budget") or DEFAULT_CHAR_BUDGET),
            )
        if action == "add":
            return add_lesson(
                root,
                _req(args, "project", name),
                _req(args, "title", name),
                _req(args, "symptom", name),
                _req(args, "root_cause", name),
                _req(args, "guardrail", name),
                status=str(args.get("status") or "active"),
                archetype=str(args.get("archetype") or "TRAP"),
                scope=str(args.get("scope") or "global"),
                files=args.get("files"),
                lesson_id=args.get("lesson_id"),
            )
        if action == "set_status":
            return set_lesson_status(
                root,
                _req(args, "project", name),
                _req(args, "lesson_id", name),
                _req(args, "status", name),
                reason=str(args.get("reason") or ""),
            )
        if action == "handoff":
            summary_raw = str(args.get("summary") or "").strip()
            body_raw = str(args.get("body") or "").strip()
            body_file_raw = str(args.get("body_file") or "").strip()
            if body_file_raw and not body_raw:
                body_raw = read_handoff_body_file(body_file_raw, context=name)
            if not summary_raw and not body_raw:
                raise ValueError(f"{name} missing required argument 'summary' (or 'body'/'body_file')")
            return save_handoff(
                root,
                _req(args, "project", name),
                summary=summary_raw,
                next_steps=args.get("next_steps"),
                repo_head_sha=args.get("head_sha"),
                body=body_raw or None,
                title=args.get("title"),
                memory_anchors=args.get("memory_anchors"),
                referenced_files=args.get("referenced_files"),
                vrf_receipt=args.get("vrf_receipt"),
            )
        if action == "list_handoffs":
            proj = _req(args, "project", name)
            all_items = list_handoffs(root, proj)
            raw_lim = args.get("limit")
            lim = int(raw_lim) if raw_lim is not None else 20
            shown = all_items if lim <= 0 else all_items[:lim]
            return {
                "status": "ok",
                "project": proj,
                "count": len(shown),
                "total_handoffs": len(all_items),
                "truncated": len(shown) < len(all_items),
                "handoffs": shown,
            }
        if action == "sync_tree":
            proj = args.get("project")
            if isinstance(proj, str) and proj.strip():
                rp = Path(args["repo_path"]) if args.get("repo_path") else None
                return sync_project_tree(root, proj.strip(), repo_path=rp)
            return sync_directory_indexes(root)
        if action == "audit":
            return audit_vault(root)
        if action == "weekly_cleanup":
            if bool(args.get("ack", False)):
                return ack_weekly_cleanup(root)
            return check_weekly_cleanup(root)
        if action == "promote_principle":
            return promote_principle(
                root,
                _req(args, "title", name),
                _req(args, "context", name),
                _req(args, "rule", name),
                archetype=str(args.get("archetype") or "TRAP"),
                scope=str(args.get("scope") or "global"),
            )
        if action == "migrate":
            return migrate_vault(root, dry_run=bool(args.get("dry_run", True)))
        raise ValueError(f"Unknown homunculus_memory action: {action}")

    if name == "homunculus_verify":
        target = _req(args, "target", name)
        sources = args.get("sources")
        if not isinstance(sources, list) or not sources:
            raise ValueError("homunculus_verify requires a non-empty 'sources' list")
        return verify_target(
            target,
            sources,
            repo_root=args.get("repo_root"),
            no_cache=bool(args.get("no_cache", False)),
            fail_on_tbd=bool(args.get("fail_on_tbd", False)),
            strict_provenance=bool(args.get("strict_provenance", False)),
            write_repo_manifest=bool(args.get("write_repo_manifest", False)),
        )

    if name == "homunculus_audit":
        mode = _req(args, "mode", name)
        if mode == "boundary_worktree":
            return _maybe_spill_audit_bundle(mode, scan_worktree(_req(args, "repo", name), safety_config=args.get("safety_config")))
        if mode == "boundary_staged":
            return _maybe_spill_audit_bundle(mode, scan_staged(_req(args, "repo", name), safety_config=args.get("safety_config")))
        if mode == "boundary_paths":
            paths = args.get("paths")
            if not isinstance(paths, list) or not paths:
                raise ValueError("boundary_paths requires non-empty 'paths'")
            return _maybe_spill_audit_bundle(mode, scan_paths(paths, safety_config=args.get("safety_config")))
        if mode == "portability":
            return _maybe_spill_audit_bundle(mode, audit_repository(_req(args, "repo", name)))
        if mode == "memory_hygiene":
            return _maybe_spill_audit_bundle(mode, audit_vault(_resolve_mem(args)))
        if mode == "repo_docs":
            return _maybe_spill_audit_bundle(mode, run_repo_docs_audit(_req(args, "repo", name)))
        if mode == "vrf_staleness":
            return _maybe_spill_audit_bundle(mode, audit_receipt_staleness(_req(args, "repo", name)))
        raise ValueError(f"Unknown homunculus_audit mode: {mode}")

    if name == "homunculus_sandbox":
        mode = _req(args, "mode", name)
        if mode == "status":
            return sandbox_status()
        if mode == "dry_run":
            cmd = args.get("command")
            if not isinstance(cmd, list) or not cmd:
                raise ValueError("homunculus_sandbox dry_run requires non-empty 'command' array")
            return run_dry_run(
                _req(args, "target_dir", name),
                [str(c) for c in cmd],
                timeout_s=int(args.get("timeout_s") or 120),
            )
        raise ValueError(f"Unknown homunculus_sandbox mode: {mode}")

    raise ValueError(f"Unknown MCP tool: {name}")


def handle_jsonrpc_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = str(msg.get("method") or "")
    has_id = "id" in msg
    req_id = msg.get("id")
    params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
    # JSON-RPC 2.0: any message omitting "id" is a notification and MUST NOT produce a reply.
    if not has_id:
        return None

    def _ok(result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    def _err(code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}

    if method == "initialize":
        return _ok(
            {
                "protocolVersion": str(params.get("protocolVersion") or "2024-11-05"),
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "homunculus", "version": __version__},
                "instructions": (
                    "Homunculus engineering rigor server (Priority: 1. Accuracy & Truth > 2. Efficiency > "
                    "3. Data Safety > 4. Speed). Tools: homunculus_memory (kickstart/preflight/recall/add/handoff), "
                    "homunculus_verify (VRF-<12hex> claim proofs), homunculus_audit (secret/entity/portability), "
                    "homunculus_sandbox (CoW validation). Never invent specs (use [TBD: ...]) or expose secrets. "
                    "At the end of every substantial engineering response, emit the compact `### ▪ Project State Ledger — [Concept: ...]` "
                    "(Memory [verbatim `ledger_memory_line` or `None`], Protected, Active | Threat)."
                ),
            }
        )
    if method == "ping":
        return _ok({})
    if method == "tools/list":
        return _ok({"tools": get_tool_definitions()})
    if method == "tools/call":
        tool_name = str(params.get("name") or "")
        tool_args = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        try:
            payload = dispatch_tool_call(tool_name, tool_args)
            return _ok(
                {
                    "content": [{"type": "text", "text": json.dumps(payload, separators=(",", ":"), ensure_ascii=False)}],
                    "isError": False,
                }
            )
        except (Exception, SystemExit) as exc:
            return _ok(
                {
                    "content": [{"type": "text", "text": json.dumps({"status": "error", "error": str(exc)}, separators=(",", ":"))}],
                    "isError": True,
                }
            )
    return _err(-32601, f"Method not found: {method}")


def _write_reply(stdout: Any, reply: dict[str, Any], use_content_length: bool, lock: threading.Lock) -> bool:
    encoded = json.dumps(reply, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    frame = f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii") + encoded if use_content_length else encoded + b"\n"
    try:
        with lock:
            stdout.write(frame)
            stdout.flush()
        return True
    except (BrokenPipeError, OSError):
        return False


def _read_exact(stream: Any, length: int) -> bytes | None:
    chunks: list[bytes] = []
    remaining = length
    while remaining > 0:
        chunk = stream.read(remaining)
        if not chunk:
            return None
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _read_frame(stdin: Any, default_content_length: bool) -> tuple[bytes | None, bool, bool]:
    """Read one JSON-RPC frame (NDJSON or Content-Length framed) bounded by _MAX_FRAME_BYTES.

    Returns (raw_body_or_None, used_content_length, eof_or_fatal).
    """
    first_line = stdin.readline(_MAX_FRAME_BYTES + 1)
    if not first_line:
        return None, default_content_length, True
    if len(first_line) > _MAX_FRAME_BYTES:
        return None, default_content_length, True
    stripped = first_line.strip()
    if not stripped:
        return None, default_content_length, False

    # NDJSON frame (starts with JSON object/array delimiter)
    if stripped[:1] in (b"{", b"["):
        return stripped, False, False

    # Header-framed stream (e.g. Content-Type + Content-Length in any order)
    if b":" in stripped:
        if len(first_line) > _MAX_HEADER_LINE_BYTES:
            return None, True, True
        headers: dict[str, bytes] = {}
        k, _, v = stripped.partition(b":")
        headers[k.strip().lower()] = v.strip()
        hdr_count = 1
        while True:
            hdr = stdin.readline(_MAX_HEADER_LINE_BYTES + 1)
            if not hdr:
                return None, True, True
            if len(hdr) > _MAX_HEADER_LINE_BYTES:
                return None, True, True
            if hdr in (b"\r\n", b"\n"):
                break
            hdr_count += 1
            if hdr_count > _MAX_HEADER_COUNT:
                return None, True, True
            if b":" in hdr:
                hk, _, hv = hdr.strip().partition(b":")
                headers[hk.strip().lower()] = hv.strip()
        raw_len = headers.get(b"content-length")
        if raw_len is None:
            return None, True, False
        try:
            length = int(raw_len)
        except ValueError:
            return None, True, False
        if length <= 0 or length > _MAX_FRAME_BYTES:
            return None, True, True
        raw_body = _read_exact(stdin, length)
        if raw_body is None or len(raw_body) != length:
            return None, True, True
        return raw_body, True, False

    return stripped, default_content_length, False


def serve_stdio(stdin: Any = None, stdout: Any = None) -> int:
    stdin = sys.stdin.buffer if stdin is None else stdin
    stdout = sys.stdout.buffer if stdout is None else stdout
    use_content_length = False
    write_lock = threading.Lock()
    pipe_closed = threading.Event()

    def _run_tool(request: dict[str, Any], framed: bool) -> None:
        if pipe_closed.is_set():
            return
        res = handle_jsonrpc_message(request)
        if res is not None and not _write_reply(stdout, res, framed, write_lock):
            pipe_closed.set()

    pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="homunculus-mcp")
    try:
        while not pipe_closed.is_set():
            raw_body, framed_req, fatal_eof = _read_frame(stdin, use_content_length)
            if fatal_eof:
                break
            if raw_body is None:
                continue
            use_content_length = framed_req
            try:
                msg = json.loads(raw_body.decode("utf-8"))
            except Exception:
                continue
            if not isinstance(msg, dict):
                continue
            if str(msg.get("method") or "") == "tools/call":
                pool.submit(_run_tool, msg, framed_req)
                continue
            reply = handle_jsonrpc_message(msg)
            if reply is not None and not _write_reply(stdout, reply, framed_req, write_lock):
                pipe_closed.set()
                break
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return 0
