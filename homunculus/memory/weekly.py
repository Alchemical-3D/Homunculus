"""Zero-daemon weekly cleanup gate (zero SQLite, zero subprocess)."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

from homunculus.fs_io import atomic_write_json
from homunculus.memory.hygiene import scan_vault_files


def _weekly_state_dir(
    state_dir: Path | None = None,
    *,
    allow_tmp_fallback: bool = True,
) -> Path:
    if state_dir is not None:
        target = state_dir.expanduser() / "weekly"
    else:
        # Intentionally ignore client-specific PLUGIN_DATA so hooks, MCP, and CLI
        # always share one canonical per-vault state file across all runners.
        env_base = os.environ.get("HOMUNCULUS_HOOK_STATE_DIR")
        if env_base:
            target = Path(env_base).expanduser() / "hook_state" / "weekly"
        else:
            target = Path.home() / ".cache" / "homunculus" / "weekly"
    try:
        target.mkdir(parents=True, exist_ok=True)
        return target
    except OSError:
        if not allow_tmp_fallback:
            raise
        fallback = Path(tempfile.gettempdir()) / "homunculus_hook_state" / "weekly"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


def _weekly_state_file(
    memory_root: Path,
    state_dir: Path | None = None,
    *,
    allow_tmp_fallback: bool = True,
) -> Path:
    key = hashlib.sha256(str(memory_root.expanduser().resolve()).encode("utf-8")).hexdigest()[:12]
    return _weekly_state_dir(state_dir, allow_tmp_fallback=allow_tmp_fallback) / f"cleanup_{key}.json"


def _iso_week_label(now: dt.datetime) -> str:
    iso = now.isocalendar()
    return f"{iso.year}-W{iso.week:02d}"


def _snapshot_vault_md(memory_root: Path) -> dict[str, str]:
    """Read-only CRLF-normalized SHA-256 snapshot of active memory Markdown files (excluding dot-dirs & Handoffs/)."""
    root = memory_root.expanduser().resolve()
    snap: dict[str, str] = {}
    if not root.is_dir():
        return snap
    root_str = str(root)
    for dirpath, dirnames, filenames in os.walk(root_str, followlinks=False):
        is_root = dirpath == root_str
        dirnames[:] = sorted(
            d
            for d in dirnames
            if not d.startswith(".") and not (is_root and d == "Handoffs")
        )
        for fn in sorted(filenames):
            if fn.startswith(".") or not fn.lower().endswith(".md"):
                continue
            md = Path(dirpath) / fn
            rel = md.relative_to(root).as_posix()
            try:
                raw = md.read_bytes().replace(b"\r\n", b"\n")
                snap[rel] = hashlib.sha256(raw).hexdigest()
            except OSError:
                continue
    return snap


def _diff_snapshots(baseline: dict[str, str], current: dict[str, str]) -> list[str]:
    changed: list[str] = []
    for rel, sig in current.items():
        if baseline.get(rel) != sig:
            changed.append(rel)
    for rel in baseline:
        if rel not in current:
            changed.append(f"{rel} (deleted)")
    changed.sort()
    return changed


def _format_weekly_notice(state: dict[str, Any]) -> str:
    since = state.get("pending_since") or "this week"
    changed_n = int(state.get("changed_total") or len(state.get("changed_files") or []))
    err_n = int(state.get("structural_error_count") or 0)
    warn_n = int(state.get("structural_warning_count") or 0)
    parts: list[str] = []
    if changed_n:
        parts.append(f"{changed_n} file{'s' if changed_n != 1 else ''} changed")
    if err_n or warn_n:
        issue_n = err_n + warn_n
        parts.append(f"{issue_n} structural issue{'s' if issue_n != 1 else ''}")
    summary = ", ".join(parts) if parts else "review due"
    return (
        f"[HOMUNCULUS WEEKLY CLEANUP] Ready since {since} ({summary}) — "
        'discuss cleanup when ready, or say "skip weekly cleanup" to clear until next Monday.'
    )


def _save_weekly_state(path: Path, state: dict[str, Any]) -> None:
    atomic_write_json(path, state, indent=2)


def _load_weekly_state(path: Path) -> dict[str, Any]:
    if path.is_file():
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(obj, dict):
                return obj
        except (OSError, json.JSONDecodeError):
            pass
    return {}


def check_weekly_cleanup(
    memory_root: Path,
    *,
    state_dir: Path | None = None,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Zero-daemon lazy 7-day (Sunday->Monday ISO week) read-only weekly cleanup gate.

    Never writes into <memory_root>/ or opens SQLite. State is keyed per vault outside the vault.
    """
    root = memory_root.expanduser().resolve()
    cur_dt = now or dt.datetime.now()
    cur_week = _iso_week_label(cur_dt)
    state_path = _weekly_state_file(root, state_dir=state_dir)
    state = _load_weekly_state(state_path)

    # First-ever run for this vault: record clean baseline without nagging on Day 1.
    if not state:
        snap = _snapshot_vault_md(root)
        init_state: dict[str, Any] = {
            "memory_root": str(root),
            "last_addressed_week": cur_week,
            "last_addressed_ts": cur_dt.timestamp(),
            "baseline_files": snap,
            "pending": False,
            "pending_since": "",
            "pending_week": "",
            "changed_files": [],
            "changed_total": 0,
            "structural_error_count": 0,
            "structural_warning_count": 0,
            "findings": [],
            "last_checked_ts": cur_dt.timestamp(),
        }
        try:
            _save_weekly_state(state_path, init_state)
        except OSError:
            pass
        return {
            "status": "ok",
            "memory_root": str(root),
            "current_week": cur_week,
            "pending": False,
            "initialized": True,
            "changed_total": 0,
            "changed_files": [],
            "structural_error_count": 0,
            "structural_warning_count": 0,
            "findings": [],
            "notice": None,
        }

    # Fast path 1: already pending in the current ISO week -> zero re-scan.
    if state.get("pending") and state.get("pending_week") == cur_week:
        return {
            "status": "pending",
            "memory_root": str(root),
            "current_week": cur_week,
            "pending": True,
            "pending_since": state.get("pending_since", ""),
            "pending_week": cur_week,
            "changed_total": int(state.get("changed_total") or 0),
            "changed_files": list(state.get("changed_files") or []),
            "structural_error_count": int(state.get("structural_error_count") or 0),
            "structural_warning_count": int(state.get("structural_warning_count") or 0),
            "findings": list(state.get("findings") or []),
            "notice": _format_weekly_notice(state),
        }

    # Fast path 2: clean and still inside the already-addressed Mon-Sun week -> zero scan.
    if not state.get("pending") and state.get("last_addressed_week") == cur_week:
        return {
            "status": "ok",
            "memory_root": str(root),
            "current_week": cur_week,
            "pending": False,
            "last_addressed_week": cur_week,
            "changed_total": 0,
            "changed_files": [],
            "structural_error_count": 0,
            "structural_warning_count": 0,
            "findings": [],
            "notice": None,
        }

    # New Monday ISO week rolled over: run read-only snapshot diff + zero-SQLite structural scan.
    baseline = state.get("baseline_files") if isinstance(state.get("baseline_files"), dict) else {}
    current_snap = _snapshot_vault_md(root)
    changed = _diff_snapshots(baseline, current_snap)
    findings = scan_vault_files(root)
    err_cnt = sum(1 for f in findings if f.get("severity") == "error")
    warn_cnt = sum(1 for f in findings if f.get("severity") == "warn")

    if not changed and not findings:
        new_state = {
            **state,
            "last_addressed_week": cur_week,
            "last_checked_ts": cur_dt.timestamp(),
            "pending": False,
            "pending_since": "",
            "pending_week": "",
            "changed_files": [],
            "changed_total": 0,
            "structural_error_count": 0,
            "structural_warning_count": 0,
            "findings": [],
        }
        try:
            _save_weekly_state(state_path, new_state)
        except OSError:
            pass
        return {
            "status": "ok",
            "memory_root": str(root),
            "current_week": cur_week,
            "pending": False,
            "last_addressed_week": cur_week,
            "changed_total": 0,
            "changed_files": [],
            "structural_error_count": 0,
            "structural_warning_count": 0,
            "findings": [],
            "notice": None,
        }

    pending_since = str(state.get("pending_since") or "").strip() or cur_dt.date().isoformat()
    new_state = {
        **state,
        "memory_root": str(root),
        "pending": True,
        "pending_since": pending_since,
        "pending_week": cur_week,
        "changed_files": changed[:40],
        "changed_total": len(changed),
        "structural_error_count": err_cnt,
        "structural_warning_count": warn_cnt,
        "findings": findings[:15],
        "last_checked_ts": cur_dt.timestamp(),
    }
    try:
        _save_weekly_state(state_path, new_state)
    except OSError:
        pass
    return {
        "status": "pending",
        "memory_root": str(root),
        "current_week": cur_week,
        "pending": True,
        "pending_since": pending_since,
        "pending_week": cur_week,
        "changed_total": len(changed),
        "changed_files": changed[:40],
        "structural_error_count": err_cnt,
        "structural_warning_count": warn_cnt,
        "findings": findings[:15],
        "notice": _format_weekly_notice(new_state),
    }


def ack_weekly_cleanup(
    memory_root: Path,
    *,
    state_dir: Path | None = None,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Mark the current week's cleanup addressed/dismissed and stamp a fresh read-only baseline."""
    root = memory_root.expanduser().resolve()
    cur_dt = now or dt.datetime.now()
    cur_week = _iso_week_label(cur_dt)
    try:
        state_path = _weekly_state_file(root, state_dir=state_dir, allow_tmp_fallback=False)
        snap = _snapshot_vault_md(root)
        new_state: dict[str, Any] = {
            "memory_root": str(root),
            "last_addressed_week": cur_week,
            "last_addressed_ts": cur_dt.timestamp(),
            "baseline_files": snap,
            "pending": False,
            "pending_since": "",
            "pending_week": "",
            "changed_files": [],
            "changed_total": 0,
            "structural_error_count": 0,
            "structural_warning_count": 0,
            "findings": [],
            "last_checked_ts": cur_dt.timestamp(),
        }
        _save_weekly_state(state_path, new_state)
    except OSError as exc:
        raise OSError(
            f"Cannot persist weekly cleanup acknowledgment to canonical state dir ({exc}). "
            "Re-run outside a read-only sandbox or call homunculus_memory(action='weekly_cleanup', ack=True)."
        ) from exc
    return {
        "status": "ok",
        "memory_root": str(root),
        "pending": False,
        "last_addressed_week": cur_week,
        "files_baselined": len(snap),
    }
