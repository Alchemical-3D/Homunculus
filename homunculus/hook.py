"""Cold lifecycle hook handler and backward-compatible facade for Homunculus v2.

Hot-path PreToolUse CoreGuard and warm PreInvocation run directly in `homunculus/hook_fastpath.py`
and `homunculus/hook_state.py` with zero heavy imports; this module owns cold SessionStart,
compaction transcript scanning, working_ledger recovery, and Turn-1 session banners.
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


def _safe_working_ledger_path(artifact_dir_raw: str) -> Path | None:
    """Return scratch/working_ledger.md only if non-empty and free of symlink escapes."""
    if not artifact_dir_raw:
        return None
    try:
        from homunculus.fs_io import is_symlink_or_junction, is_within

        art_base = Path(artifact_dir_raw).expanduser()
        scratch_dir = art_base / "scratch"
        ledger = scratch_dir / "working_ledger.md"
        if (
            is_symlink_or_junction(art_base)
            or is_symlink_or_junction(scratch_dir)
            or is_symlink_or_junction(ledger)
            or not is_within(ledger, art_base)
            or not ledger.is_file()
            or ledger.stat().st_size <= 0
        ):
            return None
        return ledger
    except OSError:
        return None


def _working_ledger_notice(artifact_dir_raw: str, *, min_mtime: float = 0.0) -> tuple[str | None, float]:
    """Return a 1-line post-compaction recovery notice only if scratch/working_ledger.md is fresh and non-empty."""
    ledger = _safe_working_ledger_path(artifact_dir_raw)
    if ledger is None:
        return None, 0.0
    try:
        st = ledger.stat()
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


def _harvest_compaction_ledger_if_enabled(cwd: Path | None, artifact_dir_raw: str) -> None:
    """Lazy fail-open cold-compaction harvest into quarantined staging (NOOP on core-only or unmatched cwd)."""
    ledger = _safe_working_ledger_path(artifact_dir_raw)
    if ledger is None:
        return
    try:
        from homunculus.config import is_memory_pack_enabled, resolve_configured_memory_root, safe_cwd

        if not is_memory_pack_enabled():
            return
        eff_cwd = cwd if cwd is not None else safe_cwd()
        if eff_cwd is None:
            return
        vault_root = resolve_configured_memory_root(start_dir=eff_cwd)
        if vault_root is None or vault_root.is_symlink() or not vault_root.is_dir():
            return
        from homunculus.memory.staging import (
            COLD_HOOK_SQLITE_BUSY_MS,
            harvest_working_ledger,
            resolve_project_by_repo_path,
        )

        project = resolve_project_by_repo_path(vault_root, eff_cwd)
        if not project:
            return
        harvest_working_ledger(
            vault_root,
            project=project,
            ledger_path=ledger,
            busy_timeout_ms=COLD_HOOK_SQLITE_BUSY_MS,
        )
    except Exception:
        # Cold compaction harvesting is strictly fail-open and must never disrupt user turns.
        return


def handle_cold_hook_payload(payload: dict[str, Any]) -> tuple[int, dict[str, Any] | str | None]:
    """Handle cold SessionStart and full PreInvocation lifecycle events."""
    event = str(
        payload.get("hook_event_name")
        or payload.get("hookEventName")
        or payload.get("event")
        or ""
    ).strip()
    event_low = event.lower()
    cwd = _extract_cwd(payload)
    is_agy = _is_antigravity_payload(payload)
    conv_id = str(payload.get("conversationId") or payload.get("session_id") or "").strip()

    if event_low == "sessionstart":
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
        return 0, format_session_start_banner(cwd)

    if event_low == "preinvocation":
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
                if compacted:
                    rec_note, ledger_mtime = _working_ledger_notice(art_dir, min_mtime=prev_compact_ts)
                    if rec_note:
                        messages.append(rec_note)
                    _harvest_compaction_ledger_if_enabled(cwd, art_dir)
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
            return 0, {
                "injectSteps": [
                    {
                        "systemMessage": {
                            "systemMessage": banner,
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
    if event.lower() == "pretooluse":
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
