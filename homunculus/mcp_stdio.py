"""Pure-stdlib JSON-RPC 2.0 MCP stdio server for Homunculus v2.

Zero third-party dependencies (no `pip install mcp`).
Supports both newline-delimited JSON-RPC and `Content-Length` framed streams.
Heavy domain engines are imported lazily on first tool call to minimize server startup latency.
"""

from __future__ import annotations

import importlib
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from homunculus import __version__
from homunculus.config import is_memory_pack_enabled
from homunculus.mcp_schemas import MCP_SERVER_INSTRUCTIONS, get_server_instructions, get_tool_definitions

_MAX_FRAME_BYTES = 16 * 1024 * 1024
_MAX_HEADER_LINE_BYTES = 16 * 1024
_MAX_HEADER_COUNT = 64
_AUDIT_SEV_RANK = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "WARN": 3, "LOW": 4, "INFO": 5}


def _maybe_spill_audit_bundle(mode: str, result: dict[str, Any]) -> dict[str, Any]:
    """Keep huge (>4 KB, >20 item) homunculus_audit payloads bounded inline while preserving full JSON on disk."""
    if not isinstance(result, dict):
        return result
    list_key = next(
        (k for k in ("findings", "violations") if isinstance(result.get(k), list) and len(result[k]) > 20),
        None,
    )
    if list_key is None:
        return result
    raw_json = json.dumps(result, ensure_ascii=False, indent=2)
    if len(raw_json.encode("utf-8", errors="ignore")) <= 4096:
        return result
    base_dir = Path(
        os.environ.get("HOMUNCULUS_AUDIT_CACHE_DIR") or (Path.home() / ".cache" / "homunculus_audit" / "runs")
    )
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
        items.sort(
            key=lambda it: _AUDIT_SEV_RANK.get(str(it.get("severity", "")).upper(), 9)
            if isinstance(it, dict)
            else 9
        )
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


def dispatch_tool_call(name: str, arguments: dict[str, Any] | None) -> dict[str, Any]:
    args = dict(arguments or {})

    if name == "homunculus_verify":
        from homunculus.claims import verify_target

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
            from homunculus.safety import scan_worktree

            return _maybe_spill_audit_bundle(
                mode, scan_worktree(_req(args, "repo", name), safety_config=args.get("safety_config"))
            )
        if mode == "boundary_staged":
            from homunculus.safety import scan_staged

            return _maybe_spill_audit_bundle(
                mode, scan_staged(_req(args, "repo", name), safety_config=args.get("safety_config"))
            )
        if mode == "boundary_paths":
            from homunculus.safety import scan_paths

            paths = args.get("paths")
            if not isinstance(paths, list) or not paths:
                raise ValueError("boundary_paths requires non-empty 'paths'")
            return _maybe_spill_audit_bundle(mode, scan_paths(paths, safety_config=args.get("safety_config")))
        if mode == "portability":
            from homunculus.safety import audit_repository

            return _maybe_spill_audit_bundle(mode, audit_repository(_req(args, "repo", name)))
        if mode == "repo_docs":
            from homunculus.packs import run_repo_docs_audit

            return _maybe_spill_audit_bundle(mode, run_repo_docs_audit(_req(args, "repo", name)))
        if mode == "vrf_staleness":
            from homunculus.claims.registry import audit_receipt_staleness

            return _maybe_spill_audit_bundle(mode, audit_receipt_staleness(_req(args, "repo", name)))
        raise ValueError(f"Unknown homunculus_audit mode: {mode}")

    if name == "homunculus_sandbox":
        from homunculus.sandbox import run_dry_run, sandbox_status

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

    if name == "homunculus_memory":
        if not is_memory_pack_enabled():
            raise ValueError(
                "homunculus_memory is unavailable because the optional 'memory' pack is not enabled (--packs core,memory)."
            )
        from homunculus.memory import dispatch_memory_action

        return dispatch_memory_action(args)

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
                "instructions": get_server_instructions(),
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

    if stripped[:1] in (b"{", b"["):
        return stripped, False, False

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


def _prewarm_engines() -> None:
    """Pre-import hot deterministic engines in background after initialize reply."""
    mods = ["homunculus.claims", "homunculus.safety"]
    if is_memory_pack_enabled():
        mods.append("homunculus.memory")
    for mod in mods:
        try:
            importlib.import_module(mod)
        except Exception:
            pass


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
            if str(msg.get("method") or "") == "initialize" and not pipe_closed.is_set():
                pool.submit(_prewarm_engines)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return 0


__all__ = [
    "MCP_SERVER_INSTRUCTIONS",
    "dispatch_tool_call",
    "get_tool_definitions",
    "handle_jsonrpc_message",
    "serve_stdio",
]
