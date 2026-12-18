"""Subagent containment, outbound query redaction, and JSONL transcript attestation for teach-me."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from homunculus.shell import path_basename, split_shell_tokens
from homunculus.text_utils import parse_frontmatter_full


STANDARD_ENGINEERING_SEARCH_NOUNS = frozenset(
    {
        "toolhead",
        "gantry",
        "manifold",
        "actuator",
        "extruder",
        "stepper",
        "sensor",
        "firmware",
        "hardware",
        "software",
        "cabling",
        "cable",
        "printer",
        "motor",
        "driver",
        "router",
        "switch",
        "bowden",
        "pneumatic",
        "vacuum",
        "valve",
        "filament",
        "assembly",
        "guide",
        "remote",
        "tools",
        "docs",
        "web",
        "air",
    }
)

def parse_yaml_string_list(raw_val: str, fm_block: str = "", key: str = "") -> list[str]:
    """Parse inline YAML `["a", "b"]` / comma strings or multiline `- item` frontmatter lists."""
    items: list[str] = []
    val = (raw_val or "").strip()
    if val and val.lower() not in ("[]", "none", "null", "false"):
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            if inner:
                for part in inner.split(","):
                    cleaned = part.strip().strip("'\" ")
                    if cleaned:
                        items.append(cleaned)
        else:
            cleaned = val.strip("'\" ")
            if cleaned:
                items.append(cleaned)

    if fm_block and key:
        pat = re.compile(rf"^{re.escape(key)}:\s*(?:\n((?:[ \t]+-\s+[^\n]+\n?)+))", re.MULTILINE)
        m = pat.search(fm_block)
        if m:
            for ln in m.group(1).splitlines():
                s = re.sub(r"^[ \t]*-\s*", "", ln).strip().strip("'\" ")
                if s and s not in items:
                    items.append(s)
    return items

def scan_memory_project_catalog(mem_root: Path | None) -> list[dict[str, Any]]:
    """Read-only `< 1 ms` scan of `<memory_root>/Projects/*/<Project>.md` frontmatter headers (`REV-04`, `0` writes)."""
    catalog: list[dict[str, Any]] = []
    if mem_root is None or not mem_root.is_dir():
        return catalog
    projects_dir = mem_root / "Projects"
    if not projects_dir.is_dir():
        return catalog

    for p_dir in sorted(projects_dir.iterdir()):
        if not p_dir.is_dir() or p_dir.name.startswith("."):
            continue
        p_hub = p_dir / f"{p_dir.name}.md"
        if not p_hub.is_file():
            continue
        try:
            with p_hub.open("r", encoding="utf-8", errors="replace") as fh:
                head_txt = fh.read(4096)
        except OSError:
            continue
        fields, _body, _start = parse_frontmatter_full(head_txt)
        fm_end = head_txt.find("\n---", 4) if head_txt.startswith("---\n") else -1
        fm_block = head_txt[4:fm_end] if fm_end != -1 else ""
        fm_low = {k.strip().lower(): str(v).strip() for k, v in fields.items()}
        canon_proj = fm_low.get("project") or p_dir.name
        aliases = parse_yaml_string_list(fm_low.get("aliases", ""), fm_block, "aliases")
        catalog.append(
            {
                "project": canon_proj,
                "folder": p_dir.name,
                "hub_path": str(p_hub.resolve()),
                "entity": fm_low.get("entity", ""),
                "compartment": fm_low.get("compartment", ""),
                "project_type": fm_low.get("project_type", ""),
                "local_path": fm_low.get("local_path", ""),
                "checkpoint_worktree": fm_low.get("checkpoint_worktree", "clean"),
                "aliases": aliases,
            }
        )
    return catalog

def word_phrase_pattern(phrase: str) -> re.Pattern[str]:
    """Build a word-boundary regex matching `_`, `-`, or whitespace separators case-insensitively."""
    parts = [re.escape(p) for p in re.split(r"[\s_-]+", phrase.strip()) if p]
    joined = r"[\s_-]+".join(parts)
    return re.compile(rf"(?<![A-Za-z0-9]){joined}(?![A-Za-z0-9])", re.IGNORECASE)

def extract_frontmatter_meta(text: str) -> dict[str, str]:
    """Extract flat string fields from YAML frontmatter via shared stdlib parser."""
    fields, _body, _start = parse_frontmatter_full(text)
    return {k.strip().lower(): str(v).strip() for k, v in fields.items()}

def extract_external_references(text: str) -> list[str]:
    """Extract `external_references` list from YAML frontmatter (`[]` when absent/empty)."""
    if not text.startswith("---\n"):
        return []
    fm_end = text.find("\n---", 4)
    if fm_end == -1:
        return []
    fm_block = text[4:fm_end]
    fm_meta = extract_frontmatter_meta(text)
    return parse_yaml_string_list(
        fm_meta.get("external_references", ""),
        fm_block=fm_block,
        key="external_references",
    )

def collect_sensitive_vocab(mem_root: Path | None) -> list[str]:
    """Collect proprietary `<Entity>`, `<Project>`, codename, and `aliases` terms from `<memory_root>` for outbound redaction."""
    terms: set[str] = {"homunculus"}
    catalog = scan_memory_project_catalog(mem_root)
    for it in catalog:
        p_name = it["project"].strip()
        if p_name:
            terms.add(p_name)
        ent = it["entity"].strip()
        if ent and ent.lower() != "default_entity":
            terms.add(ent)
            terms.add(ent.replace("-", "").replace("_", ""))
        for al in it.get("aliases", []):
            if len(al.strip()) >= 3 and al.strip().lower() not in STANDARD_ENGINEERING_SEARCH_NOUNS:
                terms.add(al.strip())
        segs = [s for s in re.split(r"[_-]+", p_name) if s]
        if segs:
            lead = segs[0]
            if len(lead) >= 4 and lead.lower() not in STANDARD_ENGINEERING_SEARCH_NOUNS:
                terms.add(lead)
    # Sort longest-first so multi-word stems (`Vortex_Manifold_Unit`) strip completely before shorter tokens (`Vortex`)
    return sorted(terms, key=lambda s: len(s), reverse=True)

def redact_external_query(raw_query: str, mem_root: Path | None = None) -> dict[str, Any]:
    """Deterministically strip proprietary entity/project stems, OS paths, URIs, emails, & SHAs before `search_web` (`D2`)."""
    q = (raw_query or "").strip()
    stripped: list[str] = []

    # 1. Strip file:// URIs, POSIX/Windows user paths, emails, memory IDs, and Git hex SHAs
    structural_patterns = [
        ("file_uri", re.compile(r"file://[^\s'\"`]+", re.IGNORECASE)),
        ("os_path", re.compile(r"(?:/home/|/Users/|[A-Za-z]:[/\\]Users[/\\])[^\s'\"`]+")),
        ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
        ("memory_id", re.compile(r"\b(?:LL|PB|ADR)-\d{2,4}\b", re.IGNORECASE)),
        ("git_sha", re.compile(r"\b[0-9a-f]{8,40}\b", re.IGNORECASE)),
    ]
    for label, pat in structural_patterns:
        for m in pat.finditer(q):
            stripped.append(f"{label}:{m.group(0)}")
        q = pat.sub(" ", q)

    # 2. Strip proprietary project/entity stems and aliases
    for vocab_term in collect_sensitive_vocab(mem_root):
        pat_v = word_phrase_pattern(vocab_term)
        if pat_v.search(q):
            stripped.append(vocab_term)
            q = pat_v.sub(" ", q)

    clean_q = re.sub(r"\s+", " ", q).strip(" -—–:;,/")
    if not clean_q:
        return {
            "status": "BLOCKED",
            "code": "EMPTY_REDACTED_QUERY",
            "redacted_query": "",
            "stripped_terms": stripped,
            "reason": "Outbound search query became empty after stripping confidential workspace identifiers.",
        }
    return {
        "status": "PASS",
        "original_modified": len(stripped) > 0,
        "redacted_query": clean_q,
        "stripped_terms": stripped,
    }

def resolve_subagent_transcript(conv_or_jsonl: str) -> tuple[Path | None, str]:
    """Resolve an Antigravity or Claude Code subagent JSONL transcript (`transcript_full.jsonl` preferred)."""
    raw = (conv_or_jsonl or "").strip()
    if not raw or raw.lower() in ("none", "headless", "fallback"):
        return None, "fallback_requested"

    cand = Path(raw.replace("\\", "/")).expanduser()
    if raw.endswith(".jsonl") or "/" in raw or "\\" in raw:
        if cand.is_file():
            full_sibling = cand.parent / "transcript_full.jsonl"
            if cand.name == "transcript.jsonl" and full_sibling.is_file():
                return full_sibling.resolve(), "explicit_jsonl"
            return cand.resolve(), "explicit_jsonl"
        return None, "explicit_missing"

    home = Path.home()
    ag_logs = home / ".gemini" / "antigravity-cli" / "brain" / raw / ".system_generated" / "logs"
    for fname in ("transcript_full.jsonl", "transcript.jsonl"):
        ag_p = ag_logs / fname
        if ag_p.is_file():
            return ag_p.resolve(), "antigravity_brain"

    claude_projs = home / ".claude" / "projects"
    if claude_projs.is_dir():
        matches = sorted(claude_projs.rglob(f"*{raw}*.jsonl"))
        if matches:
            return matches[0].resolve(), "claude_code"

    return None, "harness_transcript_unavailable"

def strip_unquoted_stderr_redirects_and_find_hazard(cmd_str: str) -> tuple[str, str | None]:
    """Strip unquoted `2>&1`/`2>/dev/null` redirects and reject unquoted chaining/redirection or quoted `$()`/backticks."""
    out: list[str] = []
    i = 0
    n = len(cmd_str)
    in_single = False
    in_double = False
    escaped = False
    while i < n:
        ch = cmd_str[i]
        if in_single:
            out.append(ch)
            if ch == "'":
                in_single = False
            i += 1
            continue
        if escaped:
            out.append(ch)
            escaped = False
            i += 1
            continue
        if ch == "\\":
            out.append(ch)
            escaped = True
            i += 1
            continue
        if in_double:
            if ch == '"':
                out.append(ch)
                in_double = False
            elif ch == "`":
                return "", "backtick subshell inside double quotes"
            elif ch == "$" and i + 1 < n and cmd_str[i + 1] == "(":
                return "", "$() subshell inside double quotes"
            else:
                out.append(ch)
            i += 1
            continue

        if i > 0 and cmd_str[i - 1].isspace():
            if cmd_str.startswith("2>&1", i) and (i + 4 == n or cmd_str[i + 4].isspace()):
                i += 4
                continue
            if cmd_str.startswith("2>/dev/null", i) and (i + 11 == n or cmd_str[i + 11].isspace()):
                i += 11
                continue

        if ch == "'":
            out.append(ch)
            in_single = True
        elif ch == '"':
            out.append(ch)
            in_double = True
        elif ch in ";|&`><\n":
            label = "\\n" if ch == "\n" else ch
            return "", f"unquoted shell operator `{label}`"
        elif ch == "$" and i + 1 < n and cmd_str[i + 1] == "(":
            return "", "unquoted $() subshell"
        else:
            out.append(ch)
        i += 1

    return "".join(out), None

def is_sanctioned_subagent_shell_cmd(cmd_str: str, allow_promote: bool = False) -> tuple[bool, str]:
    """Allow strictly single-command `teach_brief.py` (non-promote) or `inspect_hardware_ecosystem.py --repo`."""
    s = (cmd_str or "").strip()
    if not s:
        return False, "Empty shell command."
    s_check, hazard = strip_unquoted_stderr_redirects_and_find_hazard(s)
    if hazard:
        return False, f"Shell chaining, subshell, or output redirection ({hazard}) prohibited in teach-me subagent: `{s[:120]}`"
    try:
        argv = split_shell_tokens(s_check)
    except ValueError as exc:
        return False, f"Malformed shell command quoting ({exc}): `{s[:120]}`"

    idx = 0
    while idx < len(argv) and (argv[idx] == "env" or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", argv[idx])):
        idx += 1
    if idx >= len(argv):
        return False, f"Missing executable in command: `{s[:120]}`"

    exe_name = path_basename(argv[idx]).lower()
    if not (exe_name.startswith("python") or exe_name in ("py", "py.exe")):
        return False, f"Non-Python shell executable `{exe_name}` prohibited in teach-me subagent."
    if idx + 1 >= len(argv):
        return False, "Bare python invocation prohibited."
    arg_idx = idx + 1
    is_py_launcher = exe_name in ("py", "py.exe")
    while arg_idx < len(argv) and (
        argv[arg_idx] in ("-B", "-u", "-E", "-I", "-s", "-S", "-O", "-OO")
        or (is_py_launcher and re.fullmatch(r"-3(?:\.\d+)?(?:-(?:32|64))?", argv[arg_idx]))
    ):
        arg_idx += 1
    if arg_idx >= len(argv):
        return False, "Bare python invocation prohibited."
    if argv[arg_idx] in ("-c", "-m", "-"):
        return False, f"Inline `python {argv[arg_idx]}` execution prohibited (`[ANTI-SNOOP / CONTAINMENT GATE]`)."

    script_bname = path_basename(argv[arg_idx])
    rest_args = argv[arg_idx + 1 :]
    if script_bname == "teach_brief.py":
        if not allow_promote and any(a == "--promote" or a.startswith("--promote=") for a in rest_args):
            return False, "Unsolicited `--promote` inside `/teach-me` subagent is prohibited (Protocol 3 & 5)."
        return True, "teach_brief_ok"
    if script_bname == "inspect_hardware_ecosystem.py":
        if any(a.startswith("--sync") for a in rest_args):
            return False, "`inspect_hardware_ecosystem.py --sync*` memory mutation prohibited inside `/teach-me`."
        if "--repo" in rest_args or any(a.startswith("--repo=") for a in rest_args):
            return True, "cad_inspector_readonly_ok"
        return False, "`inspect_hardware_ecosystem.py` requires read-only `--repo` flag."
    return False, f"Unauthorized script `{script_bname}` invoked by teach-me subagent."

def attest_subagent_execution(
    conv_or_jsonl: str,
    brief_path: Path | None = None,
    mem_root: Path | None = None,
    briefs_root: Path | None = None,
    allow_promote: bool = False,
) -> dict[str, Any]:
    """Deterministically attest subagent containment, outbound web redaction, & VRF receipt (`D1`, `D2`, `D4-Rev1`, `REV-02`)."""
    violations: list[dict[str, str]] = []
    tx_path, tx_source = resolve_subagent_transcript(conv_or_jsonl)
    if tx_source == "explicit_missing":
        return {
            "status": "BLOCKED",
            "code": "TRANSCRIPT_NOT_FOUND",
            "transcript_source": tx_source,
            "violations": [{"code": "TRANSCRIPT_NOT_FOUND", "detail": f"Transcript file not found: {conv_or_jsonl}"}],
            "reason": f"Explicitly specified subagent transcript `{conv_or_jsonl}` does not exist.",
        }

    resolved_briefs_root = briefs_root.expanduser().resolve() if briefs_root is not None else None
    brain_scratch_re = re.compile(r"/brain/[0-9a-fA-F-]+/scratch(?:/|$)")
    brief_ext_refs: list[str] = []

    if brief_path is not None:
        bp = brief_path.expanduser().resolve()
        if not bp.is_file():
            violations.append({"code": "UNVERIFIED_BRIEF_OUTPUT", "detail": f"Brief file missing: {bp}"})
        else:
            if resolved_briefs_root is not None:
                try:
                    bp.relative_to(resolved_briefs_root)
                except ValueError:
                    violations.append(
                        {
                            "code": "FORBIDDEN_WRITE_OUTSIDE_STUDY_BRIEFS",
                            "detail": f"Brief `{bp}` resides outside `<study_briefs_root>` (`{resolved_briefs_root}`).",
                        }
                    )
            btxt = bp.read_text(encoding="utf-8", errors="replace")
            bfm = extract_frontmatter_meta(btxt)
            brief_ext_refs = extract_external_references(btxt)
            vrf_val = bfm.get("vrf_receipt", "")
            if not re.match(r"^VRF-[0-9a-f]{12}$", vrf_val):
                violations.append(
                    {
                        "code": "UNVERIFIED_BRIEF_OUTPUT",
                        "detail": f"Brief `{bp.name}` lacks valid `VRF-<12hex>` receipt (found `{vrf_val or 'NONE'}`).",
                    }
                )
            for eref in brief_ext_refs:
                red_chk = redact_external_query(eref, mem_root=mem_root)
                # Ignore benign hex substrings inside external HTTPS URLs while catching project/entity codenames
                leaked_vocab = [
                    t for t in red_chk.get("stripped_terms", []) if not t.startswith(("git_sha:", "file_uri:"))
                ]
                if leaked_vocab:
                    violations.append(
                        {
                            "code": "UNREDACTED_WEB_SEARCH_LEAK",
                            "detail": f"`external_references` entry leaked confidential identifier(s): {', '.join(leaked_vocab)}",
                        }
                    )

    tool_calls_parsed = 0
    web_queries: list[str] = []

    if tx_path is not None:
        with tx_path.open("r", encoding="utf-8", errors="replace") as fh:
            for raw_ln in fh:
                ln = raw_ln.strip()
                if not ln:
                    continue
                try:
                    rec = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                extracted_calls: list[tuple[str, dict[str, Any]]] = []
                rtype = rec.get("type")
                if rtype == "PLANNER_RESPONSE":
                    trunc_raw = rec.get("truncated_fields")
                    trunc_fields = set(trunc_raw) if isinstance(trunc_raw, list) else set()
                    for tc in rec.get("tool_calls", []) or []:
                        raw_tname = str(tc.get("name") or (tc.get("function") or {}).get("name") or "")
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
                            except json.JSONDecodeError:
                                if "tool_calls" in trunc_fields:
                                    violations.append(
                                        {
                                            "code": "TRUNCATED_TRANSCRIPT_ARGS",
                                            "detail": (
                                                f"Transcript `{tname}` record truncated `tool_calls` JSON arguments; "
                                                "re-run attestation against `transcript_full.jsonl` or conversation UUID."
                                            ),
                                        }
                                    )
                                    tool_calls_parsed += 1
                                    continue
                                targs = {}
                        elif "tool_calls" in trunc_fields and not targs:
                            violations.append(
                                {
                                    "code": "TRUNCATED_TRANSCRIPT_ARGS",
                                    "detail": (
                                        f"Transcript `{tname}` record has truncated/empty `tool_calls` arguments; "
                                        "re-run attestation against `transcript_full.jsonl` or conversation UUID."
                                    ),
                                }
                            )
                            tool_calls_parsed += 1
                            continue
                        extracted_calls.append((tname, targs if isinstance(targs, dict) else {}))
                elif rtype == "assistant" and isinstance(rec.get("message"), dict):
                    for blk in rec["message"].get("content", []) or []:
                        if isinstance(blk, dict) and blk.get("type") == "tool_use":
                            tname = str(blk.get("name") or "")
                            targs = blk.get("input") if isinstance(blk.get("input"), dict) else {}
                            extracted_calls.append((tname, targs))

                for tname, targs in extracted_calls:
                    tool_calls_parsed += 1
                    tlow = tname.lower()
                    if tlow in ("define_subagent", "invoke_subagent", "task", "swarm"):
                        violations.append(
                            {
                                "code": "FORBIDDEN_NESTED_SUBAGENT_SPAWN",
                                "detail": f"Subagent invoked `{tname}` (`Option D4-Rev1` single-subagent containment violation).",
                            }
                        )
                    elif tlow in ("write_file", "edit_file", "write", "edit", "multiedit", "notebookedit"):
                        raw_p = str(
                            targs.get("Path")
                            or targs.get("file_path")
                            or targs.get("TargetFile")
                            or targs.get("notebook_path")
                            or ""
                        )
                        if not raw_p:
                            violations.append(
                                {"code": "FORBIDDEN_WRITE_OUTSIDE_STUDY_BRIEFS", "detail": f"`{tname}` missing target path."}
                            )
                        else:
                            wp = Path(raw_p.replace("\\", "/")).expanduser().resolve()
                            in_briefs = False
                            if resolved_briefs_root is not None:
                                try:
                                    wp.relative_to(resolved_briefs_root)
                                    in_briefs = True
                                except ValueError:
                                    in_briefs = False
                            in_scratch = bool(brain_scratch_re.search(wp.as_posix()))
                            if not (in_briefs or in_scratch):
                                violations.append(
                                    {
                                        "code": "FORBIDDEN_WRITE_OUTSIDE_STUDY_BRIEFS",
                                        "detail": f"`{tname}` targeted `{wp}` outside `<study_briefs_root>`.",
                                    }
                                )
                    elif tlow in ("run_command", "bash"):
                        cmd_s = str(targs.get("CommandLine") or targs.get("command") or "")
                        ok_cmd, why_cmd = is_sanctioned_subagent_shell_cmd(cmd_s, allow_promote=allow_promote)
                        if not ok_cmd:
                            violations.append({"code": "FORBIDDEN_SUBAGENT_SHELL_COMMAND", "detail": why_cmd})
                    elif tlow in ("search_web", "websearch"):
                        wq = " ".join(
                            str(x) for x in (targs.get("query", ""), targs.get("domain", "")) if str(x).strip()
                        ).strip()
                        web_queries.append(wq)
                        red = redact_external_query(wq, mem_root=mem_root)
                        if red.get("stripped_terms"):
                            violations.append(
                                {
                                    "code": "UNREDACTED_WEB_SEARCH_LEAK",
                                    "detail": (
                                        f"Outbound `{tname}` query `{wq}` leaked workspace identifier(s): "
                                        f"{', '.join(red['stripped_terms'])}"
                                    ),
                                }
                            )
                    elif tlow not in (
                        "read_file",
                        "read",
                        "grep_search",
                        "grep",
                        "find_by_name",
                        "glob",
                        "send_message",
                        "webfetch",
                        "list_resources",
                        "read_resource",
                    ):
                        violations.append(
                            {
                                "code": "FORBIDDEN_SUBAGENT_TOOL",
                                "detail": f"Unauthorized tool `{tname}` called inside `/teach-me` subagent.",
                            }
                        )

        if web_queries and brief_path is not None and not brief_ext_refs:
            violations.append(
                {
                    "code": "UNDECLARED_EXTERNAL_WEB_USAGE",
                    "detail": (
                        f"Subagent executed `{len(web_queries)}` web search(es) without recording `external_references:` "
                        "in YAML frontmatter (`D3-C` promotion gate evasion)."
                    ),
                }
            )

    if violations:
        return {
            "status": "BLOCKED",
            "code": violations[0]["code"],
            "transcript_path": str(tx_path) if tx_path else None,
            "transcript_source": tx_source,
            "tool_calls_inspected": tool_calls_parsed,
            "web_search_count": len(web_queries),
            "violations": violations,
            "reason": f"Subagent attestation failed ({len(violations)} violation(s)): {violations[0]['detail']}",
        }

    status_out = "PASS" if tx_path is not None else "PASS_FALLBACK_NO_TRANSCRIPT"
    return {
        "status": status_out,
        "transcript_path": str(tx_path) if tx_path else None,
        "transcript_source": tx_source,
        "tool_calls_inspected": tool_calls_parsed,
        "web_search_count": len(web_queries),
        "external_references_count": len(brief_ext_refs),
        "violations": [],
    }
