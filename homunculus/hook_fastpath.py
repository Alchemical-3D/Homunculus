"""Zero-heavy-import hook fast-path entrypoint for Antigravity & generic MCP harnesses.

Invoked directly by installed `hooks.json`:
- `PreToolUse` (CoreGuard allow/block): handled directly via `homunculus.hook_state`
  without importing `homunculus.hook`, `memory`, `claims`, `safety`, `sandbox`, `sqlite3`,
  `ast`, `urllib`, `subprocess`, or `tempfile`.
- `SessionStart` (Antigravity defer) & warm `PreInvocation` (turn 2+ with no transcript growth
  or banner change): handled directly without importing `homunculus.hook`.
- Cold `SessionStart` / Turn-1 `PreInvocation` / compaction scan: lazily imports
  `homunculus.hook.handle_cold_hook_payload`.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

_RUNTIME_ROOT_STR = str(Path(__file__).resolve().parent.parent)
if _RUNTIME_ROOT_STR not in sys.path:
    sys.path.insert(0, _RUNTIME_ROOT_STR)

from homunculus.hook_state import (
    extract_cwd,
    format_pre_tool_use_response,
    format_session_start_banner,
    is_antigravity_payload,
    load_hook_state,
    read_bounded_stdin,
    safe_pos_int,
    save_hook_state,
)
from homunculus.shell import ensure_utf8_stdio


def handle_fastpath_payload(payload: dict[str, Any]) -> tuple[int, dict[str, Any] | str | None]:
    """Dispatch hook payload via zero-heavy-import fast path, falling back lazily to cold hook only when needed."""
    event = str(
        payload.get("hook_event_name")
        or payload.get("hookEventName")
        or payload.get("event")
        or ""
    ).strip()
    event_low = event.lower()
    is_agy = is_antigravity_payload(payload)

    # 1. Hottest path: PreToolUse CoreGuard (zero cold-hook imports).
    if event_low == "pretooluse":
        return format_pre_tool_use_response(payload, is_agy=is_agy)

    # 2. Fast path: Antigravity SessionStart defers notice to PreInvocation (LL-HOST-01).
    if event_low == "sessionstart" and is_agy:
        conv_id = str(payload.get("conversationId") or payload.get("session_id") or "").strip()
        if conv_id:
            prev = load_hook_state(conv_id)
            save_hook_state(
                conv_id,
                {
                    **prev,
                    "pending_notice": True,
                    "pending_compact": bool(prev.get("notified")) or bool(prev.get("pending_compact")),
                    "updated_at": time.time(),
                },
            )
        return 0, {}

    # 3. Fast path: Warm Antigravity PreInvocation (already notified, no pending notices/growth).
    if event_low == "preinvocation" and is_agy:
        conv_id = str(payload.get("conversationId") or payload.get("session_id") or "").strip()
        if not conv_id:
            inv_num = payload.get("invocationNum")
            try:
                inv_int = int(inv_num) if inv_num is not None else 0
            except (TypeError, ValueError):
                inv_int = 0
            if inv_int > 1:
                return 0, {}
        else:
            prev = load_hook_state(conv_id)
            if (
                prev.get("notified")
                and not prev.get("pending_notice")
                and not prev.get("pending_compact")
            ):
                tr_path = str(payload.get("transcriptPath") or payload.get("transcript_path") or "").strip()
                tr_unchanged = True
                if tr_path:
                    try:
                        p = Path(tr_path).expanduser()
                        tr_unchanged = (not p.is_file()) or (p.stat().st_size == safe_pos_int(prev.get("transcript_offset")))
                    except OSError:
                        tr_unchanged = True
                if tr_unchanged:
                    cwd = extract_cwd(payload)
                    banner = format_session_start_banner(cwd)
                    if prev.get("banner") == banner:
                        return 0, {}

    # 4. Cold path (generic SessionStart, fresh Turn-1 PreInvocation, or transcript growth/compaction).
    from homunculus.hook import handle_cold_hook_payload

    return handle_cold_hook_payload(payload)


def main() -> int:
    """Read hook JSON payload from stdin and emit response via fast-path dispatcher."""
    ensure_utf8_stdio()
    raw = read_bounded_stdin() if not sys.stdin.isatty() else ""
    if not raw:
        try:
            sys.stdout.write(format_session_start_banner() + "\n")
            sys.stdout.flush()
        except OSError:
            pass
        return 0
    try:
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            return 0
    except (json.JSONDecodeError, RecursionError, ValueError):
        try:
            sys.stdout.write("{}\n")
            sys.stdout.flush()
        except OSError:
            pass
        return 0

    rc, out = handle_fastpath_payload(payload)
    try:
        if isinstance(out, str) and out:
            sys.stdout.write(out + "\n")
            sys.stdout.flush()
        elif isinstance(out, dict):
            sys.stdout.write(json.dumps(out) + "\n")
            sys.stdout.flush()
    except OSError:
        return 0
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
