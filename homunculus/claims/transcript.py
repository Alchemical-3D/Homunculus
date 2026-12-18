"""Subagent transcript resolution and anti-fabrication attestation for claim verification."""

from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional, Tuple

from homunculus.fs_io import candidate_agy_brain_roots


_UUID_TX_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)

def resolve_subagent_transcript_path(raw_path_or_id: str) -> Optional[str]:
    if not raw_path_or_id:
        return None
    cleaned = raw_path_or_id.strip()
    if cleaned.startswith("file://"):
        cleaned = cleaned[7:]
    candidate = os.path.realpath(os.path.expanduser(cleaned))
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
    if _UUID_TX_RE.match(cleaned):
        brain_roots = candidate_agy_brain_roots()
        for fname in ("transcript_full.jsonl", "transcript.jsonl"):
            for b_root in brain_roots:
                cand_f = os.path.join(b_root, cleaned, ".system_generated", "logs", fname)
                if os.path.isfile(cand_f) and os.path.getsize(cand_f) > 0:
                    return os.path.realpath(cand_f)
        claude_root = os.path.expanduser("~/.claude/projects")
        if os.path.isdir(claude_root):
            for dirpath, _, filenames in os.walk(claude_root):
                for fn in filenames:
                    if fn in (f"{cleaned}.jsonl", f"{cleaned}.json"):
                        return os.path.realpath(os.path.join(dirpath, fn))
    return None

def attest_subagent_transcript(transcript_path: str, target_text: str) -> List[str]:
    errors: List[str] = []
    resolved_tx = resolve_subagent_transcript_path(transcript_path)
    if not resolved_tx or not os.path.isfile(resolved_tx):
        return [f"Transcript file not found: {transcript_path}"]
    transcript_path = resolved_tx

    executed_commands: List[Tuple[str, int]] = []
    file_reads: Dict[str, List[Dict[str, object]]] = {}
    pending_tool_calls: List[Tuple[str, Dict[str, object]]] = []
    all_generic_tool_outputs: List[str] = []
    truncated_step_notices: List[str] = []

    with open(transcript_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue

            trunc_fields = rec.get("truncated_fields")
            if isinstance(trunc_fields, list):
                clean_tf = [str(tf).strip() for tf in trunc_fields if str(tf).strip()]
                if clean_tf:
                    step_idx = rec.get("step_index", "?")
                    truncated_step_notices.append(f"step {step_idx} ({','.join(clean_tf)})")

            rtype = rec.get("type")
            if rtype == "PLANNER_RESPONSE":
                for tc in rec.get("tool_calls", []) or []:
                    raw_tname = str(
                        tc.get("name") or (tc.get("function") or {}).get("name") or ""
                    )
                    tname = raw_tname.replace("default_api:", "")
                    targs = (
                        tc.get("args")
                        or tc.get("arguments")
                        or (tc.get("function") or {}).get("arguments")
                        or {}
                    )
                    if isinstance(targs, str):
                        try:
                            targs = json.loads(targs)
                        except Exception:
                            targs = {}
                    pending_tool_calls.append((tname, targs))
            elif rtype == "assistant" and isinstance(rec.get("message"), dict):
                # Client-agnostic support for Claude Code JSONL transcripts
                for blk in rec["message"].get("content", []) or []:
                    if isinstance(blk, dict) and blk.get("type") == "tool_use":
                        raw_tname = str(blk.get("name") or "")
                        tname = "run_command" if raw_tname.lower() == "bash" else ("read_file" if raw_tname.lower() == "read" else raw_tname)
                        targs = blk.get("input") if isinstance(blk.get("input"), dict) else {}
                        pending_tool_calls.append((tname, targs))
            elif rtype in ("GENERIC", "user"):
                if rtype == "user" and isinstance(rec.get("message"), dict):
                    cnt_blocks = rec["message"].get("content") or []
                    if isinstance(cnt_blocks, list):
                        content = "\n".join(
                            str(b.get("content") or "")
                            for b in cnt_blocks
                            if isinstance(b, dict) and b.get("type") == "tool_result"
                        )
                    else:
                        content = str(cnt_blocks or "")
                else:
                    content = str(rec.get("content") or "")
                stripped_cnt = content.lstrip()
                is_system_injection = (
                    stripped_cnt.startswith("The following is a <SYSTEM_MESSAGE>")
                    or stripped_cnt.startswith("<SYSTEM_MESSAGE>")
                )
                if not is_system_injection:
                    all_generic_tool_outputs.append(content)
                if pending_tool_calls and not is_system_injection:
                    tname, targs = pending_tool_calls.pop(0)
                    if tname == "run_command":
                        cmd = str(targs.get("CommandLine") or targs.get("command") or "").strip('"\' ')
                        rc = -1
                        m_rc = re.search(r"(?:Command exited with code|Exit [Cc]ode:?)\s*(-?\d+)", content)
                        if m_rc:
                            rc = int(m_rc.group(1))
                        elif "Completed At:" in content and not re.search(
                            r"(?:^Error:|timed out|still running in the background)",
                            content,
                            re.IGNORECASE | re.MULTILINE,
                        ):
                            rc = 0
                        executed_commands.append((cmd, rc))
                    elif tname in ("view_file", "read_file"):
                        raw_p = str(
                            targs.get("AbsolutePath")
                            or targs.get("Path")
                            or targs.get("FilePath")
                            or targs.get("file_path")
                            or ""
                        ).strip('"\' ')
                        if raw_p:
                            if raw_p.lower().endswith(("_lessons_archive.md", "engineering_principles_archive.md")):
                                st_a = targs.get("StartLine")
                                en_a = targs.get("EndLine")
                                try:
                                    ok_win = (st_a is not None and en_a is not None and 0 <= (int(en_a) - int(st_a)) <= 30)
                                except (TypeError, ValueError):
                                    ok_win = False
                                if not ok_win:
                                    errors.append(
                                        f"ARCHIVE_RAW_DUMP_DETECTED: Unwindowed or >30-line read_file on '{os.path.basename(raw_p)}' "
                                        "is prohibited; use `sync_memory.py --lesson-id <ID>`."
                                    )
                            p = os.path.realpath(os.path.expanduser(raw_p))
                            total_lines = None
                            shown_start = 1
                            shown_end = None

                            m_tot = re.search(r"Total Lines:\s*(\d+)", content)
                            if m_tot:
                                total_lines = int(m_tot.group(1))
                            m_show1 = re.search(r"Showing lines\s*(\d+)\s*to\s*(\d+)", content, re.I)
                            if m_show1:
                                shown_start = int(m_show1.group(1))
                                shown_end = int(m_show1.group(2))

                            m_show2 = re.search(r"Showing lines\s*(\d+)-(\d+)\s*of\s*(\d+)", content, re.I)
                            if m_show2:
                                shown_start = int(m_show2.group(1))
                                shown_end = int(m_show2.group(2))
                                total_lines = int(m_show2.group(3))

                            explicit_end = targs.get("EndLine") is not None
                            explicit_start = targs.get("StartLine") is not None
                            has_offset = bool(targs.get("ContentOffset") or targs.get("ByteOffset"))

                            is_truncated = False
                            if ("Content truncated:" in content) or ("Partial read" in content) or ("46080-byte limit" in content):
                                is_truncated = True
                            elif not explicit_end and total_lines is not None and shown_end is not None and shown_end < total_lines:
                                is_truncated = True

                            if p not in file_reads:
                                file_reads[p] = []
                            file_reads[p].append({
                                "is_truncated": is_truncated,
                                "has_offset": has_offset,
                                "shown_end": shown_end,
                                "total_lines": total_lines,
                                "start_line": int(targs["StartLine"]) if explicit_start else 1,
                            })

    if truncated_step_notices:
        preview_steps = ", ".join(truncated_step_notices[:5])
        if len(truncated_step_notices) > 5:
            preview_steps += f", ... (+{len(truncated_step_notices) - 5} more)"
        errors.append(
            f"[TRUNCATED_TRANSCRIPT_FIELD] Compact transcript '{os.path.basename(transcript_path)}' contains truncated step field(s) "
            f"without complete transcript_full.jsonl ({preview_steps}); cannot safely attest oracle execution or read completeness."
        )

    unpaged_truncated = []
    for p, reads in file_reads.items():
        for i, r in enumerate(reads):
            if r["is_truncated"]:
                resolved = False
                cur_end = r.get("shown_end")
                for j in range(i + 1, len(reads)):
                    sub = reads[j]
                    if sub.get("has_offset"):
                        resolved = True
                        break
                    if cur_end is not None:
                        if sub.get("start_line", 1) >= cur_end or (sub.get("shown_end") and sub["shown_end"] > cur_end):
                            resolved = True
                            break
                    elif sub.get("start_line", 1) > 1:
                        resolved = True
                        break
                if not resolved:
                    unpaged_truncated.append(p)
                    break

    if unpaged_truncated:
        errors.append(
            f"UNATTESTED_TRUNCATED_READ: Transcript contains unpaged truncated file reads on: {', '.join(sorted(unpaged_truncated))}"
        )

    for m_oracles in re.finditer(r"Oracles:\s*([^\n|]+)", target_text):
        raw_oracles = m_oracles.group(1).strip()
        if raw_oracles.lower().strip("` ") not in ("n/a", "none", "nil", "-", ""):
            for chunk in raw_oracles.split(","):
                chunk = chunk.strip()
                if "->" in chunk:
                    claimed_cmd = chunk.split("->")[0].strip().strip('"\' ')
                    matching = [rc for c, rc in executed_commands if claimed_cmd in c or c in claimed_cmd]
                    if not matching:
                        errors.append(f"UNATTESTED_ORACLE_COMMAND: '{claimed_cmd}' not found in transcript")
                    elif all(rc != 0 for rc in matching):
                        errors.append(f"FAILED_ORACLE_COMMAND: Claimed oracle command '{claimed_cmd}' exited with non-zero exit code")

    for m_cli in re.finditer(r"\[CLI TELEMETRY\][^\n]*?\(([^)\n]+->[^)\n]+)\)", target_text):
        chunk = m_cli.group(1).strip()
        claimed_cmd = chunk.split("->")[0].strip().strip('"\' ')
        matching = [rc for c, rc in executed_commands if claimed_cmd in c or c in claimed_cmd]
        if not matching:
            errors.append(f"UNATTESTED_ORACLE_COMMAND: '{claimed_cmd}' not found in transcript")
        elif all(rc != 0 for rc in matching):
            errors.append(f"FAILED_ORACLE_COMMAND: Claimed oracle command '{claimed_cmd}' exited with non-zero exit code")

    all_tool_content_blob = "\n".join(all_generic_tool_outputs)
    packet_re = re.compile(r"===\s*Subagent Evidence Packet.*?===(.*?)(?=(?:===\s*Subagent Evidence Packet|\Z))", re.DOTALL | re.IGNORECASE)
    for pm in packet_re.finditer(target_text):
        pkt_text = pm.group(1)
        for vrf_m in re.finditer(r"\bVRF-[0-9a-f]{12}\b", pkt_text, re.IGNORECASE):
            vrf_tok = vrf_m.group(0).upper()
            if vrf_tok not in all_tool_content_blob.upper():
                errors.append(f"UNATTESTED_RECEIPT_TOKEN: Claimed receipt '{vrf_tok}' was not found in any transcript tool output")
        for sha_m in re.finditer(r"(?:inventory_sha256|inventory_sha|receipt):\s*([0-9a-f]{64})\b", pkt_text, re.IGNORECASE):
            sha_tok = sha_m.group(1).lower()
            if sha_tok not in all_tool_content_blob.lower():
                errors.append(f"UNATTESTED_RECEIPT_TOKEN: Claimed inventory receipt '{sha_tok}' was not found in any transcript tool output")

    return errors
