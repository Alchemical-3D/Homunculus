"""Cold lifecycle hook handler and backward-compatible facade for Homunculus v2.

Hot-path PreToolUse CoreGuard and warm PreInvocation run directly in `homunculus/hook_fastpath.py`
and `homunculus/hook_state.py` with zero heavy imports; this module owns cold SessionStart,
compaction transcript scanning, working_ledger recovery, and Turn-1 weekly/handoff notices.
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
    FILE_MUTATING_TOOLS,
    SHELL_TOOLS,
    evaluate_pre_tool_use,
    extract_cwd as _extract_cwd,
    format_pre_tool_use_response,
    format_session_start_banner,
    is_antigravity_payload as _is_antigravity_payload,
    load_hook_state as _load_hook_state,
    read_bounded_stdin as _read_bounded_stdin,
    safe_pos_float as _safe_pos_float,
    safe_pos_int as _safe_pos_int,
    save_hook_state as _save_hook_state,
)
from homunculus.shell import ensure_utf8_stdio

__all__ = [
    "FILE_MUTATING_TOOLS",
    "SHELL_TOOLS",
    "evaluate_pre_tool_use",
    "format_pre_tool_use_response",
    "format_session_start_banner",
    "handle_cold_hook_payload",
    "handle_hook_payload",
    "main",
]

_TRANSCRIPT_TAIL_WINDOWS: tuple[int, ...] = (262_144, 1_048_576, 4_194_304)
_TRANSCRIPT_INITIAL_SKIP_BYTES = 2 * 1024 * 1024
_COMPACTION_TYPES: frozenset[str] = frozenset({"CHECKPOINT", "compact_boundary"})


def _scan_transcript_compaction(transcript_path: str, prev_offset: int) -> tuple[int, bool]:
    """Incrementally scan newly appended JSONL lines (<0.1ms, zero JSON parses on normal turns) for compaction."""
    if not transcript_path:
        return prev_offset, False
    try:
        p = Path(transcript_path).expanduser()
        if not p.is_file():
            return prev_offset, False
        size = p.stat().st_size
    except OSError:
        return prev_offset, False

    if size == prev_offset:
        return prev_offset, False

    def _scan_range(
        start_pos: int,
        end_pos: int,
        skip_first_partial: bool,
        *,
        track_planner: bool,
    ) -> tuple[int, bool, bool]:
        comp = False
        saw_planner = False
        pos = start_pos
        with p.open("rb") as fh:
            fh.seek(start_pos)
            if skip_first_partial and start_pos > 0:
                skipped = fh.readline()
                if not skipped.endswith(b"\n"):
                    return start_pos, False, False
                pos = fh.tell()
            while pos < end_pos:
                raw = fh.readline()
                if not raw or not raw.endswith(b"\n"):
                    break
                pos = fh.tell()
                is_comp_cand = b"CHECKPOINT" in raw or b"compact_boundary" in raw
                is_turn_cand = (track_planner or comp) and (
                    b"PLANNER_RESPONSE" in raw or b'"assistant"' in raw
                )
                if not is_comp_cand and not is_turn_cand:
                    continue
                try:
                    obj = json.loads(raw.decode("utf-8", errors="replace"))
                except (json.JSONDecodeError, ValueError):
                    continue
                if not isinstance(obj, dict):
                    continue
                tp = str(obj.get("type") or "")
                if tp in _COMPACTION_TYPES or obj.get("subtype") == "compact_boundary":
                    comp = True
                    continue
                if tp in ("PLANNER_RESPONSE", "assistant"):
                    saw_planner = True
                    comp = False
        return pos, comp, saw_planner

    try:
        if 0 < prev_offset < size:
            end_pos, compacted, _ = _scan_range(prev_offset, size, False, track_planner=False)
            return end_pos, compacted
        if size <= _TRANSCRIPT_INITIAL_SKIP_BYTES:
            end_pos, compacted, _ = _scan_range(0, size, False, track_planner=True)
            return end_pos, compacted
        final_offset = size
        prev_win_start = size
        for idx, win_bytes in enumerate(_TRANSCRIPT_TAIL_WINDOWS):
            win_start = max(0, size - win_bytes)
            end_pos, compacted, saw_planner = _scan_range(
                win_start,
                prev_win_start,
                win_start > 0,
                track_planner=True,
            )
            if idx == 0:
                final_offset = end_pos
            if compacted or saw_planner or win_start == 0:
                return final_offset, compacted
            prev_win_start = win_start
        return final_offset, False
    except OSError:
        return prev_offset, False


def _working_ledger_notice(artifact_dir_raw: str, *, min_mtime: float = 0.0) -> tuple[str | None, float]:
    """Return a 1-line post-compaction recovery notice only if scratch/working_ledger.md is fresh and non-empty."""
    if not artifact_dir_raw:
        return None, 0.0
    try:
        ledger = Path(artifact_dir_raw).expanduser() / "scratch" / "working_ledger.md"
        if not ledger.is_file():
            return None, 0.0
        st = ledger.stat()
        if st.st_size <= 0:
            return None, 0.0
        if min_mtime > 0.0 and st.st_mtime <= min_mtime:
            return None, st.st_mtime
        kb = max(0.1, round(st.st_size / 1024.0, 1))
        return (
            f"[HOMUNCULUS POST-COMPACT] {ledger} ({kb} KB) detected — "
            "read once to restore exact file anchors, dead-ends, and verification receipts.",
            st.st_mtime,
        )
    except OSError:
        return None, 0.0


def _handoff_staleness_notice(cwd: Path | None = None) -> str | None:
    """Return a 1-line Turn-1 handoff-staleness reminder when active repo drifted (0 SQLite, fail-open)."""
    try:
        from homunculus.config import load_config, resolve_memory_root
        from homunculus.memory.handoffs import check_handoff_staleness

        mem_root = resolve_memory_root(cwd)
        if mem_root is None or not mem_root.is_dir():
            return None
        cfg, _ = load_config(cwd)
        wd_cfg = cfg.get("handoff_watchdog") if isinstance(cfg.get("handoff_watchdog"), dict) else {}
        if wd_cfg.get("enabled") is False:
            return None
        min_c = int(wd_cfg.get("min_commits", 1))
        dirty_d = int(wd_cfg.get("dirty_age_days", 3))
        res = check_handoff_staleness(mem_root, cwd, min_commits=max(1, min_c), dirty_age_days=max(1, dirty_d))
        notice = res.get("notice")
        return str(notice) if isinstance(notice, str) and notice.strip() else None
    except (OSError, ValueError, TypeError, RuntimeError):
        return None


def _weekly_cleanup_notice(cwd: Path | None = None) -> str | None:
    """Return a 1-line Turn-1 weekly cleanup reminder strictly when pending (0 SQLite, fail-open)."""
    try:
        from homunculus.config import resolve_memory_root

        mem_root = resolve_memory_root(cwd)
        if mem_root is None or not mem_root.is_dir():
            return None
        from homunculus.memory.weekly import check_weekly_cleanup

        res = check_weekly_cleanup(mem_root)
        notice = res.get("notice")
        return str(notice) if isinstance(notice, str) and notice.strip() else None
    except Exception:
        return None


def handle_cold_hook_payload(payload: dict[str, Any]) -> tuple[int, dict[str, Any] | str | None]:
    """Handle cold SessionStart and full PreInvocation lifecycle events (including compaction & notices)."""
    event = str(
        payload.get("hook_event_name")
        or payload.get("hookEventName")
        or payload.get("event")
        or ""
    ).strip()
    cwd = _extract_cwd(payload)
    is_agy = _is_antigravity_payload(payload)
    conv_id = str(payload.get("conversationId") or payload.get("session_id") or "").strip()

    if event == "SessionStart":
        if is_agy:
            if conv_id:
                prev = _load_hook_state(conv_id)
                _save_hook_state(
                    conv_id,
                    {
                        **prev,
                        "pending_notice": True,
                        "pending_compact": bool(prev.get("notified")) or bool(prev.get("pending_compact")),
                        "updated_at": time.time(),
                    },
                )
            return 0, {}
        banner = format_session_start_banner(cwd)
        if str(payload.get("source") or "").strip().lower() == "compact":
            return 0, banner
        extra = [n for n in (_weekly_cleanup_notice(cwd), _handoff_staleness_notice(cwd)) if n]
        return 0, ("\n".join([banner, *extra]) if extra else banner)

    if event == "PreInvocation":
        banner = format_session_start_banner(cwd)
        tr_path = str(payload.get("transcriptPath") or payload.get("transcript_path") or "").strip()
        art_dir = str(payload.get("artifactDirectoryPath") or payload.get("artifact_directory_path") or "").strip()

        if is_agy:
            if conv_id:
                prev = _load_hook_state(conv_id)
                prev_offset = _safe_pos_int(prev.get("transcript_offset"))
                prev_compact_ts = _safe_pos_float(prev.get("last_compact_ts"))
                new_offset, tr_compacted = _scan_transcript_compaction(tr_path, prev_offset)
                compacted = tr_compacted or (not tr_path and bool(prev.get("pending_compact")))
                last_compact_ts = prev_compact_ts

                is_fresh_turn1 = not prev.get("notified")
                should_emit_banner = (
                    is_fresh_turn1
                    or compacted
                    or bool(prev.get("pending_notice"))
                    or prev.get("banner") != banner
                )
                messages: list[str] = []
                if should_emit_banner:
                    messages.append(banner)
                if is_fresh_turn1 and not compacted:
                    wk_note = _weekly_cleanup_notice(cwd)
                    if wk_note:
                        messages.append(wk_note)
                    hs_note = _handoff_staleness_notice(cwd)
                    if hs_note:
                        messages.append(hs_note)
                if compacted:
                    rec_note, ledger_mtime = _working_ledger_notice(art_dir, min_mtime=prev_compact_ts)
                    if rec_note:
                        messages.append(rec_note)
                    last_compact_ts = max(time.time(), prev_compact_ts, ledger_mtime)

                state_changed = (
                    should_emit_banner
                    or compacted
                    or new_offset != prev_offset
                    or last_compact_ts != prev_compact_ts
                )
                if state_changed:
                    _save_hook_state(
                        conv_id,
                        {
                            "notified": True,
                            "pending_notice": False,
                            "pending_compact": False,
                            "banner": banner,
                            "transcript_offset": new_offset,
                            "last_compact_ts": last_compact_ts,
                            "updated_at": time.time(),
                        },
                    )
                if not messages:
                    return 0, {}
                return 0, {
                    "injectSteps": [
                        {
                            "systemMessage": {
                                "systemMessage": "\n".join(messages),
                            }
                        }
                    ]
                }
            inv_num = payload.get("invocationNum")
            try:
                inv_int = int(inv_num) if inv_num is not None else 0
            except (TypeError, ValueError):
                inv_int = 0
            if inv_int > 1:
                return 0, {}
            extra = [n for n in (_weekly_cleanup_notice(cwd), _handoff_staleness_notice(cwd)) if n]
            msg_text = "\n".join([banner, *extra]) if extra else banner
            return 0, {
                "injectSteps": [
                    {
                        "systemMessage": {
                            "systemMessage": msg_text,
                        }
                    }
                ]
            }
        return 0, {"systemMessage": banner}

    return 0, ({} if is_agy else None)


def handle_hook_payload(payload: dict[str, Any]) -> tuple[int, dict[str, Any] | str | None]:
    """Dispatch any hook payload (PreToolUse fast-path + SessionStart/PreInvocation cold-path)."""
    event = str(
        payload.get("hook_event_name")
        or payload.get("hookEventName")
        or payload.get("event")
        or ""
    ).strip()
    if event == "PreToolUse":
        return format_pre_tool_use_response(payload, is_agy=_is_antigravity_payload(payload))
    return handle_cold_hook_payload(payload)


def main() -> int:
    """Read hook JSON payload from stdin and emit response."""
    ensure_utf8_stdio()
    raw = _read_bounded_stdin() if not sys.stdin.isatty() else ""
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

    rc, out = handle_hook_payload(payload)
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


__all__ = [
    "FILE_MUTATING_TOOLS",
    "SHELL_TOOLS",
    "evaluate_pre_tool_use",
    "format_session_start_banner",
    "handle_cold_hook_payload",
    "handle_hook_payload",
    "main",
]

if __name__ == "__main__":
    raise SystemExit(main())
