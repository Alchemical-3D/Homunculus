"""Subagent transcript discovery, telemetry parsing, and [TRUNCATED_TRANSCRIPT_FIELD] attestation gate."""

from __future__ import annotations

import datetime as dt
import json
import os
import re
from typing import Dict, List, Optional, Tuple

from homunculus.fs_io import candidate_agy_brain_roots
from homunculus.sandbox.cow import is_path_equal_or_within

VALID_MODES = (
    "prepare",
    "dry-run",
    "blind-light",
    "blind-full",
    "visible-light",
    "visible-full",
    "compare-light",
    "compare-full",
)
VALID_EFFORTS = ("low", "medium", "high", "xhigh", "max")
MODE_DEFAULT_MODEL_TIERS: Dict[str, Tuple[str, str]] = {
    "prepare": ("none", ""),
    "dry-run": ("none", ""),
    "blind-light": ("gemini-4-hydrogen-low", "low"),
    "visible-light": ("gemini-4-hydrogen-medium", "medium"),
    "compare-light": ("gemini-4-hydrogen-medium", "medium"),
    "blind-full": ("gemini-4-hydrogen-xhigh", "xhigh"),
    "visible-full": ("gemini-4-hydrogen-xhigh", "xhigh"),
    "compare-full": ("gemini-4-hydrogen-xhigh", "xhigh"),
}

VRF_RE = re.compile(r"\bVRF-[0-9a-f]{12}\b", re.IGNORECASE)
EROFS_RE = re.compile(
    r"(?:Read-only file system|\[Errno\s+30\]|\(os error 30\)|\bEROFS\s*:(?!\s*\d+\b)|:\s*EROFS\b)[^\n]*",
    re.IGNORECASE,
)
TBD_TAG_RE = re.compile(r"\[(?:TBD|CONFLICT)(?:\s*[:—–-][^\]]*)?\]", re.IGNORECASE)
CONFLICT_TBD_RE = re.compile(r"\[(?:TBD:\s*)?CONFLICT(?:\s*[:—–-][^\]]*)?\]", re.IGNORECASE)
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)
LS_FIND_CMD_RE = re.compile(
    r"(?:(?:^|[;&|]\s*)(?:ls|find)\b|\bos\.(?:listdir|walk|scandir)\s*\(|\bglob\.glob\s*\(|\.\s*r?glob\s*\()"
)
ORACLE_SCRIPT_NAMES = (
    "verify_claims",
    "audit_repo_docs",
    "sync_memory",
    "audit_memory_hygiene",
    "audit_skill_hygiene",
    "audit_data_boundary",
    "audit_portability",
    "teach_brief",
)
ORACLE_EXEC_CMD_RE = re.compile(
    r"(?:^|[;&|]\s*)(?:[A-Za-z_][A-Za-z0-9_]*=\S+\s+)*(?:\S*/)?python3?(?:\.\d+)?\s+"
    r"(?!-c\b)"
    r"[^\n;|&]*?\b(?:" + "|".join(ORACLE_SCRIPT_NAMES) + r")\.py\b"
)
SHELL_PY_SNOOP_RE = re.compile(
    r"(?:(?:^|[;&|]\s*)(?:sed|grep|rg|awk|cat|head|tail|nl)\b[^\n;|&]*?\b[A-Za-z0-9_./~-]+\.py\b"
    r"|\bpython3?(?:\.\d+)?\s+-c\b[^\n]*?(?:(?:open|read_text|run_path|exec)\s*\([^\n)]*?\.py\b"
    r"|\b(?:import|__import__|import_module)\s*\(?\s*['\"]?(?:" + "|".join(ORACLE_SCRIPT_NAMES) + r"|inspect_hardware_ecosystem)\b"
    r"|\binspect\.(?:getsource|getsourcelines)\b))"
)
ADHOC_CAD_SNOOP_RE = re.compile(
    r"(?:(?:^|[;&|]\s*)(?:sed|grep|rg|awk|cat|head|tail|nl|strings)\b[^\n;|&]*?\.(?:step|stp|stl|3mf|iges|fcstd)\b"
    r"|\bpython3?(?:\.\d+)?\s+(?!-m\b)(?![^\n;|&]*?inspect_hardware_ecosystem\.py\b)[^\n]*?\.(?:step|stp|stl|3mf|iges|fcstd)\b"
    r"|\b(?:CYLINDRICAL_SURFACE|ADVANCED_FACE|CARTESIAN_POINT)\b)",
    re.IGNORECASE,
)

DEFAULT_CLAUDE_PROJECTS_ROOT = os.path.expanduser("~/.claude/projects")
_HOMUNCULUS_INFRA_PY_STEMS: frozenset[str] = frozenset(
    {"inspect_hardware_ecosystem", "sandbox_runner", "homunculus_paths", "memory_gateway", "build_adapters"}
)


def extract_model_and_effort_from_steps(steps: List[Dict[str, object]]) -> Dict[str, Optional[str]]:
    """Extract optional latest `model_id` and `effort` strings from transcript step dicts."""
    result: Dict[str, Optional[str]] = {"model_id": None, "effort": None}
    model_keys = ("model", "modelName", "model_id")
    effort_keys = ("effort", "reasoning_effort")
    for step in steps:
        if not isinstance(step, dict):
            continue
        for key in model_keys:
            val = step.get(key)
            if val is not None and str(val).strip():
                result["model_id"] = str(val).strip()
                break
        msg = step.get("message")
        if isinstance(msg, dict) and msg.get("model"):
            result["model_id"] = str(msg["model"]).strip()
        for key in effort_keys:
            val = step.get(key)
            if val is not None and str(val).strip():
                result["effort"] = str(val).strip()
                break
    return result


def format_model_receipt_tag(
    mode: str,
    model_id: Optional[str] = None,
    effort: Optional[str] = None,
    *,
    blind_model_id: Optional[str] = None,
    visible_model_id: Optional[str] = None,
) -> str:
    """Format compact `Model:` field for `[ISOLATION_RECEIPT]` across CLI, single-arm, and A/B modes."""
    if blind_model_id or visible_model_id:
        b_lbl = blind_model_id or model_id or "unrecorded"
        v_lbl = visible_model_id or model_id or "unrecorded"
        base = b_lbl if b_lbl == v_lbl else f"B:{b_lbl}/V:{v_lbl}"
    else:
        default_m, default_e = MODE_DEFAULT_MODEL_TIERS.get(mode, ("none", ""))
        base = model_id or default_m
        if not effort and default_e and base == default_m:
            effort = default_e
    if not base or base == "none":
        return "none"
    return f"{base}[{effort}]" if (effort and f"[{effort}]" not in base) else base


def _strip_json_arg(val: object) -> str:
    if not isinstance(val, str):
        return str(val or "")
    s = val.strip()
    if len(s) >= 2 and ((s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'")):
        s = s[1:-1].strip()
    return s


def resolve_transcript_path(raw_path_or_id: str) -> Optional[str]:
    if not raw_path_or_id:
        return None
    cleaned = raw_path_or_id.strip()
    if cleaned.startswith("file://"):
        cleaned = cleaned[7:]
    candidate = os.path.abspath(os.path.expanduser(cleaned))
    if os.path.isfile(candidate):
        if candidate.endswith("transcript.jsonl"):
            sibling_full = os.path.join(os.path.dirname(candidate), "transcript_full.jsonl")
            if os.path.isfile(sibling_full) and os.path.getsize(sibling_full) > 0:
                return sibling_full
        return candidate
    if os.path.isdir(candidate):
        for rel_sub in (
            os.path.join(".system_generated", "logs", "transcript_full.jsonl"),
            os.path.join(".system_generated", "logs", "transcript.jsonl"),
            "transcript_full.jsonl",
            "transcript.jsonl",
        ):
            sub_p = os.path.join(candidate, rel_sub)
            if os.path.isfile(sub_p) and os.path.getsize(sub_p) > 0:
                return sub_p
    if UUID_RE.match(cleaned):
        brain_roots = candidate_agy_brain_roots()
        for fname in ("transcript_full.jsonl", "transcript.jsonl"):
            for b_root in brain_roots:
                cand_f = os.path.join(b_root, cleaned, ".system_generated", "logs", fname)
                if os.path.isfile(cand_f) and os.path.getsize(cand_f) > 0:
                    return cand_f
        if os.path.isdir(DEFAULT_CLAUDE_PROJECTS_ROOT):
            for dirpath, _, filenames in os.walk(DEFAULT_CLAUDE_PROJECTS_ROOT):
                for fn in filenames:
                    if fn in (f"{cleaned}.jsonl", f"{cleaned}.json"):
                        return os.path.join(dirpath, fn)
    return None


def _is_homunculus_oracle_py(
    path_str: str,
    repo_root: str = "",
    compare_sources: Optional[List[str]] = None,
) -> bool:
    """Return True when a read `.py` file is a Homunculus oracle/script rather than target repository code."""
    raw = (path_str or "").strip()
    if not raw:
        return False
    p_slash = raw.replace("\\", "/").lower()
    stem = os.path.splitext(os.path.basename(p_slash))[0]
    excl_roots = [os.path.abspath(os.path.expanduser(r)) for r in ([repo_root] + list(compare_sources or [])) if r]
    if excl_roots and (os.path.isabs(raw) or raw.startswith("~")):
        abs_p = os.path.abspath(os.path.expanduser(raw))
        if is_path_equal_or_within(abs_p, excl_roots):
            return False
    if "/repos/" in p_slash and "/skills/" not in p_slash:
        return False
    return (
        stem in ORACLE_SCRIPT_NAMES
        or stem in _HOMUNCULUS_INFRA_PY_STEMS
        or ("/skills/" in p_slash and "/scripts/" in p_slash)
    )


def parse_transcript_telemetry(
    transcript_path: str,
    *,
    repo_root: str = "",
    compare_sources: Optional[List[str]] = None,
) -> Dict[str, object]:
    """Parse an Antigravity, Claude Code, or generic JSON/JSONL subagent transcript into token, turn, and tool-call metrics."""
    planner_turns = 0
    input_tokens = 0
    cache_read_tokens = 0
    output_tokens = 0
    timestamps: List[dt.datetime] = []
    tool_counts: Dict[str, int] = {}
    skill_files_read: List[str] = []
    py_oracles_read: List[str] = []
    accessed_paths: List[str] = []
    truncated_fields_detected: List[str] = []
    ls_find_probes = 0
    verification_cmds = 0
    py_snoop_cmds = 0
    adhoc_cad_snoop_cmds = 0
    archive_raw_dump_cmds = 0

    def _record_tool_call(raw_name: str, raw_args: object) -> None:
        nonlocal ls_find_probes, verification_cmds, py_snoop_cmds, adhoc_cad_snoop_cmds, archive_raw_dump_cmds
        tname = str(raw_name or "unknown").replace("default_api:", "")
        if tname.lower() == "bash":
            tname = "run_command"
        elif tname.lower() in ("read", "view_file"):
            tname = "read_file"
        tool_counts[tname] = tool_counts.get(tname, 0) + 1
        targs = raw_args
        if isinstance(targs, str):
            try:
                targs = json.loads(targs)
            except Exception:
                targs = {}
        if not isinstance(targs, dict):
            return
        if tname == "read_file":
            p_str = _strip_json_arg(
                targs.get("Path") or targs.get("AbsolutePath") or targs.get("file_path") or ""
            )
            if p_str:
                accessed_paths.append(p_str)
            if p_str.lower().endswith((".step", ".stp", ".stl", ".3mf", ".iges", ".fcstd")):
                adhoc_cad_snoop_cmds += 1
            if p_str.lower().endswith("_lessons_archive.md"):
                st_l = targs.get("StartLine")
                en_l = targs.get("EndLine")
                try:
                    valid_win = st_l is not None and en_l is not None and 0 <= (int(en_l) - int(st_l)) <= 30
                except (TypeError, ValueError):
                    valid_win = False
                if not valid_win:
                    archive_raw_dump_cmds += 1
            if p_str.endswith("SKILL.md") and p_str not in skill_files_read:
                skill_files_read.append(p_str)
            elif (
                p_str.lower().endswith(".py")
                and _is_homunculus_oracle_py(p_str, repo_root=repo_root, compare_sources=compare_sources)
                and p_str not in py_oracles_read
            ):
                py_oracles_read.append(p_str)
        elif tname == "run_command":
            cmd_line = _strip_json_arg(targs.get("CommandLine") or targs.get("command") or "")
            if cmd_line:
                accessed_paths.append(cmd_line)
            if LS_FIND_CMD_RE.search(cmd_line):
                ls_find_probes += 1
            if ADHOC_CAD_SNOOP_RE.search(cmd_line):
                adhoc_cad_snoop_cmds += 1
            for m_sk in re.finditer(r"([A-Za-z0-9_./~-]+/SKILL\.md)\b", cmd_line):
                sk_p = os.path.expanduser(m_sk.group(1))
                if sk_p not in skill_files_read:
                    skill_files_read.append(sk_p)
            if SHELL_PY_SNOOP_RE.search(cmd_line):
                py_snoop_cmds += 1
            elif ORACLE_EXEC_CMD_RE.search(cmd_line):
                verification_cmds += 1

    raw_steps: List[Dict[str, object]] = []
    with open(transcript_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            raw_steps.append(obj)
            trunc_fields = obj.get("truncated_fields")
            if isinstance(trunc_fields, list):
                clean_tf = [str(tf).strip() for tf in trunc_fields if str(tf).strip()]
                if clean_tf:
                    step_idx = obj.get("step_index", "?")
                    truncated_fields_detected.append(f"step {step_idx} ({','.join(clean_tf)})")
            ts_str = obj.get("created_at") or obj.get("timestamp")
            if isinstance(ts_str, str) and ts_str:
                try:
                    timestamps.append(dt.datetime.fromisoformat(ts_str.replace("Z", "+00:00")))
                except ValueError:
                    pass
            if obj.get("type") == "PLANNER_RESPONSE":
                planner_turns += 1
                input_tokens += int(obj.get("input_tokens") or 0)
                cache_read_tokens += int(obj.get("cache_read_tokens") or 0)
                output_tokens += int(obj.get("output_tokens") or 0)
                for tc in obj.get("tool_calls") or []:
                    if not isinstance(tc, dict):
                        continue
                    raw_tname = tc.get("name") or (tc.get("function") or {}).get("name") or "unknown"
                    raw_targs = (
                        tc.get("args")
                        or tc.get("arguments")
                        or (tc.get("function") or {}).get("arguments")
                        or {}
                    )
                    _record_tool_call(str(raw_tname), raw_targs)
            elif obj.get("type") == "assistant" and isinstance(obj.get("message"), dict):
                planner_turns += 1
                msg = obj["message"]
                usage = msg.get("usage") or {}
                input_tokens += int(usage.get("input_tokens") or 0)
                cache_read_tokens += int(usage.get("cache_read_input_tokens") or 0)
                output_tokens += int(usage.get("output_tokens") or 0)
                for blk in msg.get("content") or []:
                    if isinstance(blk, dict) and blk.get("type") == "tool_use":
                        _record_tool_call(str(blk.get("name") or "unknown"), blk.get("input") or {})

    wall_clock_sec = 0.0
    if len(timestamps) >= 2:
        wall_clock_sec = round(max(0.0, (max(timestamps) - min(timestamps)).total_seconds()), 2)
    model_meta = extract_model_and_effort_from_steps(raw_steps)

    return {
        "transcript_path": transcript_path,
        "model_id": model_meta["model_id"],
        "effort": model_meta["effort"],
        "planner_turns": planner_turns,
        "input_tokens": input_tokens,
        "cache_read_tokens": cache_read_tokens,
        "output_tokens": output_tokens,
        "total_billed_tokens": input_tokens + cache_read_tokens + output_tokens,
        "wall_clock_sec": wall_clock_sec,
        "tool_counts": tool_counts,
        "skill_files_read": skill_files_read,
        "py_oracles_read": py_oracles_read,
        "accessed_paths": accessed_paths,
        "ls_find_probes": ls_find_probes,
        "verification_cmds": verification_cmds,
        "py_snoop_cmds": py_snoop_cmds,
        "adhoc_cad_snoop_cmds": adhoc_cad_snoop_cmds,
        "archive_raw_dump_cmds": archive_raw_dump_cmds,
        "truncated_fields_detected": truncated_fields_detected,
    }
