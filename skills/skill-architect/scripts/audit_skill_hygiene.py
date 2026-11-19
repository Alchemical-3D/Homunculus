#!/usr/bin/env python3
"""
audit_skill_hygiene.py — Deterministic Skill, Rule & Add-On Hygiene, Synergy, and Homunculus Compliance Inspector
Part of `skill-architect` in Homunculus.

Governed by: 1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed
Requires ONLY Python 3.10+ standard library (zero third-party pip packages).

Modes:
  --audit                Non-destructive cleanup, hygiene & Homunculus compliance audit across rules/, skills/, and addons/ (default)
  --check-new "<query>"  Pre-creation overlap & backbone synergy check for a proposed skill or side-loaded add-on
  --telemetry-pulse      Stateless zero-write ceiling headroom, memory governance & CLI latency pulse check
  --memory-root <dir>    Optional <memory_root> override for --telemetry-pulse memory ceiling checks
  --target-skill <name>  Filter --audit to a specific skill or add-on name
  --strict-structure     Fail closed (exit 1) on structural defects, broken links/scripts, portability leaks, or accuracy-inverting rules
  --json                 Output machine-readable JSON

=== DEVELOPER & AI NAVIGATION MAP ===
  Owning Module : `skill-architect` (`skills/skill-architect/SKILL.md`)
  Callers       : `pre-commit-gate` (Stage Z4), `sandbox_runner.py` (transcript telemetry), `test_adapters.py`
  Callees       : `homunculus_paths.py` (`parse_frontmatter_full`), `build_adapters.py` (dynamic `ADAPTER_STALE_DRIFT` probe)
  Contract      : `scripts/script_contracts.json` [`audit_skill_hygiene.py`]
  CLI Flags     : --audit, --check-new, --telemetry-pulse, --memory-root, --target-skill, --root, --repo, --repo-root, --strict-structure, --json
  Symbol Index  (jump directly via read_file StartLine/EndLine):
    - def resolve_default_root (#L106-L112)          | def parse_frontmatter (#L115-L118)
    - def strip_markdown_formatting (#L121-L124)     | def stem_token (#L127-L136)
    - def tokenize_words (#L139-L154)                | def word_shingles (#L157-L162)
    - def extract_blocks (#L165-L223)                | def _resolve_root_placeholder (#L226-L233)
    - def check_local_links_and_scripts (#L236-L335) | def audit_script_stdlib_compliance (#L338-L417)
    - def _ast_call_name (#L420-L425)                | def _ast_full_call_path (#L428-L434)
    - def _extract_ast_strings (#L454-L475)          | def _classify_mem_expr (#L478-L531)
    - def _is_open_write_mode (#L534-L548)           | def audit_ring12_gateway_compliance (#L551-L712)
    - def scan_turn_waste_and_accuracy_hazards (#L715-L861) | def load_rules (#L864-L893)
    - def load_skills (#L896-L944)                   | def run_audit (#L947-L1587)
    - def run_check_new (#L1590-L1701)               | def _resolve_readonly_memory_root (#L1704-L1731)
    - def _pulse_band (#L1734-L1745)                 | def run_telemetry_pulse (#L1748-L1967)
    - def print_telemetry_pulse (#L1970-L1989)       | def print_human_audit (#L1992-L2085)
    - def main (#L2088-L2170)
=== END NAVIGATION MAP ===
"""

from __future__ import annotations

import argparse
import ast
import concurrent.futures
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
_HOM_ROOT = _SCRIPT_DIR.parents[2]
for _p in (str(_SCRIPT_DIR), str(_HOM_ROOT / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import homunculus_paths  # noqa: E402

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "when", "whenever",
    "use", "skill", "rule", "file", "files", "must", "never", "always", "only",
    "any", "all", "are", "is", "be", "to", "of", "in", "on", "or", "by", "as",
    "an", "a", "at", "it", "its", "via", "before", "after", "without", "than",
    "can", "will", "should", "may", "not", "do", "does", "run", "running", "each",
    "every", "both", "other", "such", "where", "which", "while", "also", "more",
}

ALLOWED_PLACEHOLDER_USERS: frozenset[str] = homunculus_paths.ALLOWED_PLACEHOLDER_USERS
RE_POSIX_HOME = homunculus_paths.RE_POSIX_HOME
RE_WIN_USERS = homunculus_paths.RE_WIN_USERS

MAX_RULE_FILE_BYTES = 24_000
TARGET_AGENTS_MD_BYTES = 22_500
MISNAMED_RULE_FILENAMES: frozenset[str] = frozenset(
    {"Agent.md", "Agents.md", "agents.md", "Gemini.md", "gemini.md"}
)
LEGACY_PRE_V030_GATEWAY_EXEMPT: dict[str, str] = {}
_UNAMBIGUOUS_MEM_SURFACE_TOKENS: tuple[str, ...] = (
    "_Lessons_Learned.md",
    "_Lessons_Archive.md",
    "_Playbooks.md",
    "_Tasks.md",
    "_Hardware.md",
    "_Software.md",
    "_Directory.md",
    "_Decision_Router.md",
    "Directory_Index.md",
    "Standards_Index.md",
    "Decision_Profile.md",
    "governance_seal.json",
    "governance_audit_log.jsonl",
    "_memory_index.json",
    "_context_fabric.json",
    "Standards_and_Specs",
    "Hardware_Manifests",
)


def resolve_default_root() -> Path:
    """Resolve Homunculus root dynamically relative to this script."""
    script_path = Path(__file__).resolve()
    for candidate in script_path.parents:
        if (candidate / "skills").is_dir() and (candidate / "rules").is_dir():
            return candidate
    return Path.cwd()


def parse_frontmatter(text: str) -> tuple[dict[str, str], int]:
    """Parse YAML frontmatter and return (fields_dict, body_start_line_1based)."""
    fields, _body, start_line = homunculus_paths.parse_frontmatter_full(text)
    return {k: str(v) for k, v in fields.items()}, start_line


def strip_markdown_formatting(text: str) -> str:
    """Strip inline markdown formatting markers while keeping words intact."""
    cleaned = re.sub(r"[*_`~>\[\]()]", " ", text)
    return cleaned


def stem_token(token: str) -> str:
    """Lightweight deterministic stemmer for skill overlap matching."""
    if token.startswith("verif"):
        return "verif"
    for suffix in ("ings", "ing", "ions", "ion", "ments", "ment", "iers", "ier", "ers", "er", "ies", "es", "s"):
        if len(token) > len(suffix) + 2 and token.endswith(suffix):
            if suffix == "ies":
                return token[:-3] + "y"
            return token[: -len(suffix)]
    return token


def tokenize_words(text: str, expand_compounds: bool = False) -> list[str]:
    """Extract lowercase alphanumeric/identifier tokens excluding stopwords."""
    cleaned = strip_markdown_formatting(text.lower())
    raw = re.findall(r"[a-z0-9_/-]{2,}", cleaned)
    tokens: list[str] = []
    for w in raw:
        t = w.strip("/_-")
        if not t or t in STOPWORDS or t.isdigit():
            continue
        if len(t) >= 3 or re.match(r"^m\d+$", t):
            tokens.append(t)
        if expand_compounds and ("-" in t or "_" in t or "/" in t):
            for part in re.split(r"[-_/]+", t):
                if (len(part) >= 3 or re.match(r"^m\d+$", part)) and part not in STOPWORDS and not part.isdigit():
                    tokens.append(part)
    return tokens


def word_shingles(text: str, k: int = 3) -> set[tuple[str, ...]]:
    """Generate k-word content shingles for similarity detection (default 3-grams)."""
    tokens = tokenize_words(text)
    if len(tokens) < k:
        return set()
    return {tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def extract_blocks(text: str, start_line: int) -> list[dict[str, Any]]:
    """
    Extract logical top-level bullet or paragraph blocks with 1-based line ranges.
    Consecutive nested sub-bullets (`  - ...`) stay grouped with their parent bullet
    so multi-clause vs. sub-bulleted equivalents compare cleanly.
    """
    lines = text.splitlines()
    blocks: list[dict[str, Any]] = []
    cur_lines: list[str] = []
    cur_start = start_line
    in_fence = False

    def flush(end_line_no: int) -> None:
        nonlocal cur_lines
        if not cur_lines:
            return
        block_text = "\n".join(cur_lines).strip()
        toks = tokenize_words(block_text)
        if len(toks) >= 14:
            blocks.append({
                "start_line": cur_start,
                "end_line": end_line_no,
                "text": block_text,
                "words": len(block_text.split()),
                "tokens": set(toks),
                "shingles": word_shingles(block_text, 3),
            })
        cur_lines = []

    for idx in range(start_line - 1, len(lines)):
        line_no = idx + 1
        line = lines[idx]
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            flush(line_no - 1)
            cur_start = line_no + 1
            continue
        if in_fence:
            continue

        is_top_bullet = bool(re.match(r"^\s{0,3}(?:[-*+]|\d+\.)\s+", line))
        is_heading = stripped.startswith("#")
        is_blank = not stripped

        if is_heading or is_blank or is_top_bullet:
            flush(line_no - 1)
            if is_top_bullet:
                cur_start = line_no
                cur_lines = [line]
            else:
                cur_start = line_no + 1
        else:
            if not cur_lines:
                cur_start = line_no
            cur_lines.append(line)

    flush(len(lines))
    return blocks


def _resolve_root_placeholder(raw_path: str, root: Path) -> str:
    """Expand <HOMUNCULUS_ROOT> or Homunculus/ prefix to the active framework root."""
    s = raw_path.strip()
    if s.startswith("<HOMUNCULUS_ROOT>/"):
        return str(root / s[len("<HOMUNCULUS_ROOT>/") :])
    if s.startswith("Homunculus/"):
        return str(root / s[len("Homunculus/") :])
    return s


def check_local_links_and_scripts(
    root: Path, skill_dir: Path, doc_path: Path, text: str
) -> tuple[list[str], set[Path]]:
    """
    Verify relative markdown links and script paths while skipping inert inline-code
    or fenced-code syntax examples (`![Alt](path.png)`). Supports `<HOMUNCULUS_ROOT>/...`.
    """
    broken: list[str] = []
    referenced_scripts: set[Path] = set()
    lines = text.splitlines()
    in_fence = False
    rel_doc = (
        doc_path.relative_to(root).as_posix()
        if doc_path.is_relative_to(root)
        else (
            f"{skill_dir.name}/{doc_path.name}"
            if doc_path.parent == skill_dir
            else f"{skill_dir.name}/references/{doc_path.name}"
        )
    )

    for line_no, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue

        # 1. Check Markdown links `[label](target)` OUTSIDE code fences and OUTSIDE inline backticks
        if not in_fence:
            line_no_code = re.sub(r"`[^`]*`", "", line)
            for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", line_no_code):
                target = m.group(1).strip()
                if target.startswith(("http://", "https://", "mailto:", "conversation://", "#")):
                    continue
                if target.startswith("file://"):
                    clean = target[len("file://") :].split("#")[0]
                    target_path = Path(clean)
                else:
                    clean = target.split("#")[0]
                    expanded = _resolve_root_placeholder(clean, root)
                    if not expanded or "<" in expanded or ">" in expanded or "..." in expanded:
                        continue
                    target_path = (doc_path.parent / expanded).resolve() if not expanded.startswith("/") else Path(expanded)
                    if not target_path.exists() and not expanded.startswith("/"):
                        root_cand_link = (root / expanded).resolve()
                        if root_cand_link.exists():
                            target_path = root_cand_link
                if not target_path.exists():
                    broken.append(f"{doc_path}#L{line_no}-L{line_no}: Broken link in {rel_doc} -> {target}")
                elif target_path.suffix == ".py":
                    referenced_scripts.add(target_path.resolve())

        # 1b. Check explicit `addons/<slug>/SKILL.md` path references
        for m_add in re.finditer(
            r"(?<![A-Za-z0-9_./-])((?:<HOMUNCULUS_ROOT>/|Homunculus/)?addons/([A-Za-z0-9_-]+)/SKILL\.md)\b",
            line,
        ):
            raw_addon_ref, addon_slug = m_add.group(1), m_add.group(2)
            if addon_slug.lower().startswith(("my-", "example", "sample", "custom", "your-")):
                continue
            addon_skill_p = (root / "addons" / addon_slug / "SKILL.md").resolve()
            if not addon_skill_p.is_file():
                broken.append(f"{doc_path}#L{line_no}-L{line_no}: Missing add-on SKILL.md in {rel_doc} -> {raw_addon_ref}")

        # 2. Check script path mentions (including <HOMUNCULUS_ROOT>/.../scripts/*.py) and bare script basenames
        for m in re.finditer(
            r"(?<![A-Za-z0-9_./-])((?:<HOMUNCULUS_ROOT>/|Homunculus/|/|\.\.?/|[A-Za-z0-9_.-]+/)?[A-Za-z0-9_./-]*scripts/[A-Za-z0-9_.-]+\.py)",
            line,
        ):
            raw_p = m.group(1)
            expanded_p = _resolve_root_placeholder(raw_p, root)
            if "<" in expanded_p or ">" in expanded_p or "..." in expanded_p:
                continue
            if expanded_p.startswith("/"):
                p = Path(expanded_p)
            else:
                p = (doc_path.parent / expanded_p).resolve()
                if not p.exists():
                    skill_p = (skill_dir / expanded_p).resolve()
                    if skill_p.exists():
                        p = skill_p
                if not p.exists():
                    root_p = (root / expanded_p).resolve()
                    if root_p.exists():
                        p = root_p
            if not p.exists():
                broken.append(f"{doc_path}#L{line_no}-L{line_no}: Missing script path in {rel_doc} -> {raw_p}")
            else:
                referenced_scripts.add(p.resolve())

        for m in re.finditer(r"`([A-Za-z0-9_]+\.py)`", line):
            script_basename = m.group(1)
            local_cand = skill_dir / "scripts" / script_basename
            root_cand = root / "scripts" / script_basename
            if local_cand.exists():
                referenced_scripts.add(local_cand.resolve())
            elif root_cand.exists():
                referenced_scripts.add(root_cand.resolve())

    return broken, referenced_scripts


def audit_script_stdlib_compliance(py_script: Path, local_modules: set[str]) -> list[dict[str, Any]]:
    """Verify a skill or root .py script uses functional naming, zero internal ticket bleed, stdlib imports, and an up-to-date navigation map."""
    defects: list[dict[str, Any]] = []
    if re.search(r"(?:^|[_-])(?:phase|stage|wave|sprint|milestone)[_-]?\d+[a-z]?(?:$|[_.-])", py_script.stem, re.IGNORECASE):
        defects.append({
            "category": "[LOAD-BEARING DEFECT]",
            "code": "NON_FUNCTIONAL_MODULE_NAME",
            "location": f"{py_script}#L1-L1",
            "summary": (
                f"Module `{py_script.name}` uses a build-milestone name instead of a functional capability name."
            ),
        })
    try:
        text = py_script.read_text(encoding="utf-8")
    except OSError as exc:
        defects.append({
            "category": "[LOAD-BEARING DEFECT]",
            "code": "SCRIPT_READ_ERROR",
            "location": f"{py_script}#L1-L1",
            "summary": f"OSError reading `{py_script.name}`: {exc}",
        })
        return defects

    ast_info = homunculus_paths.inspect_python_ast_and_map(
        py_script, local_modules=local_modules, source_text=text
    )
    if ast_info["syntax_error"] is not None:
        err = ast_info["syntax_error"]
        defects.append({
            "category": "[LOAD-BEARING DEFECT]",
            "code": "SCRIPT_SYNTAX_ERROR",
            "location": f"{py_script}#L{err['line']}-L{err['line']}",
            "summary": f"SyntaxError in `{py_script.name}`: {err['msg']}",
        })
        return defects

    for idx, line in enumerate(text.splitlines(), start=1):
        m_bleed = re.search(r"\b(?:PF|INH|CRACK|FEATURE)-\d{1,3}\b|Parent\s+Flaw", line)
        if m_bleed and py_script.name != "audit_skill_hygiene.py":
            defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "DEV_JOURNAL_CROSS_BLEED",
                "location": f"{py_script}#L{idx}-L{idx}",
                "summary": (
                    f"`{py_script.name}` references internal build/migration tag `{m_bleed.group(0)}` "
                    "(use self-contained functional descriptions in shipped source code)."
                ),
            })

    for imp in ast_info["non_stdlib_imports"]:
        lineno = imp["line"]
        defects.append({
            "category": "[LOAD-BEARING DEFECT]",
            "code": "NON_STDLIB_SKILL_SCRIPT",
            "location": f"{py_script}#L{lineno}-L{lineno}",
            "summary": (
                f"`{py_script.name}` imports non-stdlib package `{imp['stmt']}` at top level "
                "(violates Homunculus Zero-Pip Portability Invariant)."
            ),
        })

    if ast_info["map_present"] and ast_info["map_mismatches"]:
        can_auto_heal = os.access(py_script, os.W_OK) and not any(
            "Removed symbol" in m or "#L999" in m for m in ast_info["map_mismatches"]
        )
        if can_auto_heal:
            heal_res = homunculus_paths.sync_script_navigation_map(py_script, write=True)
            ast_info["map_mismatches"] = heal_res.get("mismatches", [])
        if ast_info["map_mismatches"]:
            first_mismatch = ast_info["map_mismatches"][0]
            defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "STALE_SCRIPT_NAVIGATION_MAP",
                "location": f"{py_script}#L1-L50",
                "summary": (
                    f"`{py_script.name}` navigation map `#Lstart-Lend` coordinates drifted from AST "
                    f"({first_mismatch}; run `python3 scripts/homunculus_paths.py --sync-maps` to heal)."
                ),
            })
    return defects


def _ast_call_name(func_node: ast.AST) -> str:
    if isinstance(func_node, ast.Name):
        return func_node.id
    if isinstance(func_node, ast.Attribute):
        return func_node.attr
    return ""


def _ast_full_call_path(func_node: ast.AST) -> str:
    if isinstance(func_node, ast.Name):
        return func_node.id
    if isinstance(func_node, ast.Attribute):
        prefix = _ast_full_call_path(func_node.value)
        return f"{prefix}.{func_node.attr}" if prefix else func_node.attr
    return ""


_MEM_SURFACE_PATH_RE = re.compile(
    r"(?:^|/)(?:memory/)?(?:Projects|Tasks|Directory|Standards_and_Specs|Hardware_Manifests|Quarantine)/"
)
_AST_SCOPE_LEAF_TYPES = (
    ast.FunctionDef,
    ast.AsyncFunctionDef,
    ast.Name,
    ast.Constant,
    ast.expr_context,
    ast.operator,
    ast.unaryop,
    ast.cmpop,
    ast.boolop,
    ast.alias,
)


def _extract_ast_strings(node: ast.AST) -> list[str]:
    if isinstance(node, ast.Constant):
        return [node.value] if isinstance(node.value, str) else []
    out: list[str] = []
    if isinstance(node, ast.JoinedStr):
        joined = "".join(
            v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else "*"
            for v in node.values
        )
        out.append(joined)
        for v in node.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                out.append(v.value)
            else:
                for sub in ast.walk(v):
                    if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                        out.append(sub.value)
        return out
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            out.append(sub.value)
    return out


def _classify_mem_expr(
    node: ast.AST, mem_root_vars: set[str], surface_vars: set[str]
) -> str:
    if isinstance(node, ast.Name):
        if node.id in surface_vars:
            return "PROTECTED_SURFACE"
        if node.id in mem_root_vars:
            return "MEM_ROOT"
        return "NONE"
    if isinstance(node, ast.Attribute):
        base_cls = _classify_mem_expr(node.value, mem_root_vars, surface_vars)
        if node.attr == "parent" and base_cls == "MEM_ROOT":
            return "EXTERNAL_PARENT"
        return base_cls
    if isinstance(node, (ast.Constant, ast.JoinedStr)):
        for s in _extract_ast_strings(node):
            if "addon_staging" in s or "study_briefs" in s or "corpus_inbox" in s:
                continue
            if any(tok in s for tok in _UNAMBIGUOUS_MEM_SURFACE_TOKENS):
                return "PROTECTED_SURFACE"
            norm_s = s.replace("\\", "/") if "\\" in s else s
            if _MEM_SURFACE_PATH_RE.search(norm_s):
                return "PROTECTED_SURFACE"
        return "NONE"
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        l_cls = _classify_mem_expr(node.left, mem_root_vars, surface_vars)
        r_cls = _classify_mem_expr(node.right, mem_root_vars, surface_vars)
        if l_cls == "EXTERNAL_PARENT":
            r_strs = _extract_ast_strings(node.right)
            if any(rs.strip("/\\") == "memory" for rs in r_strs):
                return "MEM_ROOT"
            return "EXTERNAL_PARENT"
        if "PROTECTED_SURFACE" in (l_cls, r_cls) or l_cls == "MEM_ROOT":
            return "PROTECTED_SURFACE"
        return "NONE"
    if isinstance(node, ast.Call):
        fname = _ast_call_name(node.func)
        fpath = _ast_full_call_path(node.func)
        if fname in ("resolve_memory_root", "_resolve_memory_root_fast", "_resolve_active_memory_root"):
            return "MEM_ROOT"
        if fname in ("Path", "PurePath", "PosixPath", "WindowsPath", "abspath", "expanduser", "realpath", "resolve", "str"):
            for arg in node.args:
                acls = _classify_mem_expr(arg, mem_root_vars, surface_vars)
                if acls != "NONE":
                    return acls
        if fname == "join" or fpath in ("os.path.join", "posixpath.join"):
            arg_classes = [_classify_mem_expr(a, mem_root_vars, surface_vars) for a in node.args]
            if arg_classes and arg_classes[0] == "EXTERNAL_PARENT":
                if len(node.args) >= 2 and any(rs.strip("/\\") == "memory" for rs in _extract_ast_strings(node.args[1])):
                    return "PROTECTED_SURFACE" if len(node.args) > 2 else "MEM_ROOT"
                return "EXTERNAL_PARENT"
            if "PROTECTED_SURFACE" in arg_classes or (arg_classes and arg_classes[0] == "MEM_ROOT"):
                return "PROTECTED_SURFACE"
    return "NONE"


def _is_open_write_mode(call_node: ast.Call, is_method: bool) -> bool:
    mode_arg: ast.AST | None = None
    pos_idx = 0 if is_method else 1
    if len(call_node.args) > pos_idx:
        mode_arg = call_node.args[pos_idx]
    for kw in call_node.keywords:
        if kw.arg == "mode":
            mode_arg = kw.value
            break
    if mode_arg is None:
        return False
    for s in _extract_ast_strings(mode_arg):
        if any(ch in s for ch in ("w", "a", "x", "+")):
            return True
    return False


def audit_ring12_gateway_compliance(
    root: Path, py_script: Path, source_text: str | None = None
) -> list[dict[str, Any]]:
    """
    Enforce the Homunculus v0.3.0 Memory Gateway boundary on Ring-1 consumer skills and Ring-2 add-ons:
      1. Block direct `sync_memory` imports, dynamic loaders, or subprocess calls (`BYPASSED_MEMORY_GATEWAY`).
      2. Block direct file writes/copies/renames/appends targeting `<memory_root>` protected surfaces (`BYPASSED_MEMORY_GATEWAY`).
    """
    try:
        rel_posix = py_script.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        rel_posix = ""

    if rel_posix in LEGACY_PRE_V030_GATEWAY_EXEMPT:
        try:
            live_sha = hashlib.sha256(py_script.read_bytes()).hexdigest()
            if live_sha == LEGACY_PRE_V030_GATEWAY_EXEMPT[rel_posix]:
                return []
        except OSError:
            pass

    if source_text is None:
        try:
            source_text = py_script.read_text(encoding="utf-8")
        except OSError:
            return []

    try:
        tree = ast.parse(source_text, filename=str(py_script))
    except SyntaxError:
        return []

    defects: list[dict[str, Any]] = []
    seen_lines: set[int] = set()

    def _record_bypass(lineno: int, detail: str) -> None:
        if lineno in seen_lines:
            return
        seen_lines.add(lineno)
        defects.append({
            "category": "[LOAD-BEARING DEFECT]",
            "code": "BYPASSED_MEMORY_GATEWAY",
            "location": f"{py_script}#L{lineno}-L{lineno}",
            "summary": (
                f"`{py_script.name}` {detail} "
                "(Ring-1/2 skills and add-ons must route all `<memory_root>` interactions through `scripts/memory_gateway.py`)."
            ),
        })

    # Pass 1 (Merged): Direct sync_memory imports, dynamic loaders, subprocess calls, and scope collection
    scopes: list[tuple[list[ast.stmt], set[str]]] = [
        (tree.body, {"mem_root", "memory_root", "memory_dir"})
    ]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "sync_memory" or alias.name.endswith(".sync_memory"):
                    _record_bypass(node.lineno, f"imports Ring-0 kernel `{alias.name}` directly")
        elif isinstance(node, ast.ImportFrom):
            mod_name = node.module or ""
            if (
                mod_name == "sync_memory"
                or mod_name.endswith(".sync_memory")
                or any(a.name == "sync_memory" for a in node.names)
            ):
                _record_bypass(node.lineno, f"imports from Ring-0 kernel `{mod_name or 'sync_memory'}` directly")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            seed_mem_vars = {"mem_root", "memory_root", "memory_dir"}
            for arg in node.args.args + node.args.kwonlyargs:
                if arg.arg in ("mem_root", "memory_root", "memory_dir", "vault_root"):
                    seed_mem_vars.add(arg.arg)
            scopes.append((node.body, seed_mem_vars))
        elif isinstance(node, ast.Call):
            fname = _ast_call_name(node.func)
            fpath = _ast_full_call_path(node.func)
            if fname in ("import_module", "spec_from_file_location", "__import__"):
                call_strs = [s for arg in node.args for s in _extract_ast_strings(arg)] + [
                    s for kw in node.keywords if kw.value is not None for s in _extract_ast_strings(kw.value)
                ]
                if any("sync_memory" in s for s in call_strs):
                    _record_bypass(node.lineno, f"dynamically loads Ring-0 kernel `sync_memory` via `{fpath or fname}`")
            elif fpath in (
                "subprocess.run",
                "subprocess.Popen",
                "subprocess.call",
                "subprocess.check_output",
                "subprocess.check_call",
                "os.system",
                "os.popen",
            ) or fname in ("Popen", "check_output", "check_call"):
                call_strs = [s for arg in node.args for s in _extract_ast_strings(arg)] + [
                    s for kw in node.keywords if kw.value is not None for s in _extract_ast_strings(kw.value)
                ]
                if any("sync_memory.py" in s for s in call_strs):
                    _record_bypass(node.lineno, f"invokes Ring-0 `sync_memory.py` directly via `{fpath or fname}`")

    for stmts, seed_vars in scopes:
        mem_root_vars = set(seed_vars)
        surface_vars: set[str] = set()

        def _visit_scope_node(cur: ast.AST) -> None:
            if isinstance(cur, _AST_SCOPE_LEAF_TYPES):
                return
            if isinstance(cur, ast.Assign) and cur.value is not None:
                val_cls = _classify_mem_expr(cur.value, mem_root_vars, surface_vars)
                for tgt in cur.targets:
                    if isinstance(tgt, ast.Name):
                        if val_cls == "MEM_ROOT":
                            mem_root_vars.add(tgt.id)
                            surface_vars.discard(tgt.id)
                        elif val_cls == "PROTECTED_SURFACE":
                            surface_vars.add(tgt.id)
                        elif val_cls == "EXTERNAL_PARENT":
                            mem_root_vars.discard(tgt.id)
                            surface_vars.discard(tgt.id)
            elif isinstance(cur, ast.AnnAssign) and cur.value is not None and isinstance(cur.target, ast.Name):
                val_cls = _classify_mem_expr(cur.value, mem_root_vars, surface_vars)
                if val_cls == "MEM_ROOT":
                    mem_root_vars.add(cur.target.id)
                    surface_vars.discard(cur.target.id)
                elif val_cls == "PROTECTED_SURFACE":
                    surface_vars.add(cur.target.id)
                elif val_cls == "EXTERNAL_PARENT":
                    mem_root_vars.discard(cur.target.id)
                    surface_vars.discard(cur.target.id)

            if isinstance(cur, ast.Call):
                fname = _ast_call_name(cur.func)
                fpath = _ast_full_call_path(cur.func)
                if fpath in ("open", "io.open", "builtins.open") and cur.args:
                    if _is_open_write_mode(cur, is_method=False):
                        if _classify_mem_expr(cur.args[0], mem_root_vars, surface_vars) == "PROTECTED_SURFACE":
                            _record_bypass(cur.lineno, "opens a `<memory_root>` file directly in write/append mode")
                elif isinstance(cur.func, ast.Attribute) and fname == "open":
                    if _is_open_write_mode(cur, is_method=True):
                        if _classify_mem_expr(cur.func.value, mem_root_vars, surface_vars) == "PROTECTED_SURFACE":
                            _record_bypass(cur.lineno, "calls `.open()` in write/append mode on a `<memory_root>` path")
                elif isinstance(cur.func, ast.Attribute) and fname in ("write_text", "write_bytes"):
                    if _classify_mem_expr(cur.func.value, mem_root_vars, surface_vars) == "PROTECTED_SURFACE":
                        _record_bypass(cur.lineno, f"calls `.{fname}()` directly on a `<memory_root>` path")
                elif fpath in (
                    "shutil.copy",
                    "shutil.copy2",
                    "shutil.copyfile",
                    "shutil.move",
                    "os.replace",
                    "os.rename",
                ) and len(cur.args) >= 2:
                    if _classify_mem_expr(cur.args[1], mem_root_vars, surface_vars) == "PROTECTED_SURFACE":
                        _record_bypass(cur.lineno, f"mutates `<memory_root>` directly via `{fpath}()`")
                elif isinstance(cur.func, ast.Attribute) and fname in ("replace", "rename") and len(cur.args) == 1 and not cur.keywords:
                    if _classify_mem_expr(cur.args[0], mem_root_vars, surface_vars) == "PROTECTED_SURFACE":
                        _record_bypass(cur.lineno, f"mutates `<memory_root>` directly via `Path.{fname}()`")

            for sub in ast.iter_child_nodes(cur):
                if not isinstance(sub, _AST_SCOPE_LEAF_TYPES):
                    _visit_scope_node(sub)

        for top_stmt in stmts:
            _visit_scope_node(top_stmt)

    return defects


def scan_turn_waste_and_accuracy_hazards(
    doc_path: Path, skill_name: str, text: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Scan a SKILL.md, reference, or rule for accuracy-inverting bans, portability leaks, dev-journal cross-bleed, and mid-task churn."""
    defects: list[dict[str, Any]] = []
    turn_hazards: list[dict[str, Any]] = []
    lines = text.splitlines()

    for idx, line in enumerate(lines):
        line_no = idx + 1
        low = line.lower()

        # 0. Check for development journal / lesson ticket cross-bleed in operational rules & skills
        # Allow generic `<Project>_Lessons_Learned.md` or `*_Lessons_Learned.md` template references,
        # but block concrete project journal names (e.g. Homunculus_Lessons_Learned) and LL-xxx ticket IDs.
        for m_ll in re.finditer(r"\b([A-Za-z0-9_]+)_Lessons_Learned\b", line):
            prefix = m_ll.group(1)
            if prefix.lower() not in ("project", "project_name", "companion", "companion_project", "name"):
                defects.append({
                    "category": "[LOAD-BEARING DEFECT]",
                    "code": "DEV_JOURNAL_CROSS_BLEED",
                    "location": f"{doc_path}#L{line_no}-L{line_no}",
                    "summary": (
                        f"Operational rule or skill references concrete `{m_ll.group(0)}` ledger "
                        "(violates One-Way Journal -> Core boundary and clean-room portability)."
                    ),
                })
        m_ticket = re.search(r"\b(?:LL-\d{3}|(?:PF|INH|CRACK|FEATURE)-\d{1,3})\b|Parent\s+Flaw", line)
        if m_ticket:
            defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "DEV_JOURNAL_CROSS_BLEED",
                "location": f"{doc_path}#L{line_no}-L{line_no}",
                "summary": (
                    f"Operational rule or skill references internal build/ticket tag `{m_ticket.group(0)}` "
                    "(violates One-Way Journal -> Core boundary and clean-room portability)."
                ),
            })

        # 0b. Check for hardcoded OS user paths inside rules/skills
        for m_posix in RE_POSIX_HOME.finditer(line):
            if m_posix.group(1).lower() not in ALLOWED_PLACEHOLDER_USERS:
                defects.append({
                    "category": "[LOAD-BEARING DEFECT]",
                    "code": "HARDCODED_USER_PATH_IN_SKILL",
                    "location": f"{doc_path}#L{line_no}-L{line_no}",
                    "summary": (
                        f"Hardcoded POSIX user path `{m_posix.group(0)}` in `{doc_path.name}` "
                        "(use `<HOMUNCULUS_ROOT>` or `<memory_root>` for Cross-OS Portability)."
                    ),
                })
        for m_win in RE_WIN_USERS.finditer(line):
            if m_win.group(1).lower() not in ALLOWED_PLACEHOLDER_USERS:
                defects.append({
                    "category": "[LOAD-BEARING DEFECT]",
                    "code": "HARDCODED_USER_PATH_IN_SKILL",
                    "location": f"{doc_path}#L{line_no}-L{line_no}",
                    "summary": (
                        f"Hardcoded Windows user path `{m_win.group(0)}` in `{doc_path.name}` "
                        "(use `<HOMUNCULUS_ROOT>` or `<memory_root>` for Cross-OS Portability)."
                    ),
                })

        # 1. Check: Blanket ban on reading .py files without porting/diagnostic override
        if (
            re.search(r"never\s+read\b.*\.py\b|do\s+not\s+read\b.*\.py\b", low)
            and "porting" not in low
            and "diagnos" not in low
            and "traceback" not in low
            and "routine" not in low
        ):
            defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "BLANKET_PY_SOURCE_BAN",
                "location": f"{doc_path}#L{line_no}-L{line_no}",
                "summary": (
                    "Blanket ban on reading `.py` source files without Two-Mode Accuracy Override "
                    "(porting/auditing/diagnosing requires reading `.py` source truth)."
                ),
            })

        # 2. Check: Blanket ban on ls/find across repos without live-disk mutation override
        if (
            re.search(r"never\s+run\s+`?ls`?\s+or\s+`?find`?\s+across\s+repos", low)
            and "live" not in low
        ):
            defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "UNSCOPED_LS_FIND_BAN",
                "location": f"{doc_path}#L{line_no}-L{line_no}",
                "summary": (
                    "Unscoped ban on `ls`/`find` across repos without Live-Disk Accuracy Override "
                    "when `AUTO-TREE` is deferred until `pre-commit-gate`."
                ),
            })

        # 3. Check: Mid-procedure `--sync-visuals` outside pre-commit-gate
        if "--sync-visuals" in line and skill_name not in ("pre-commit-gate", "skill-architect"):
            window = "\n".join(lines[max(0, idx - 4) : min(len(lines), idx + 5)]).lower()
            if (
                "pre-commit-gate" not in window
                and "prior to `git commit`" not in window
                and "prior to commit" not in window
                and "deferred" not in window
                and "table" not in window
                and "cheat-sheet" not in window
                and "reference" not in window
            ):
                turn_hazards.append({
                    "category": "[TURN-WASTE HAZARD]",
                    "code": "MID_TASK_VISUAL_SYNC",
                    "location": f"{doc_path}#L{line_no}-L{line_no}",
                    "summary": (
                        f"`{skill_name}` ({doc_path.name}) instructs running `--sync-visuals` "
                        "inside a procedure without deferring to `pre-commit-gate` (causes mid-session index/visual churn)."
                    ),
                })

        # 4. Check: Relative `./scripts/*.py` CLI invocations inside SKILL.md that fail when cwd != skill_dir
        if doc_path.name == "SKILL.md" and skill_name != "skill-architect":
            for m_rel in re.finditer(r"(?<![A-Za-z0-9_./-])(\./scripts/[A-Za-z0-9_.-]+\.py)", line):
                rel_script = m_rel.group(1)
                turn_hazards.append({
                    "category": "[TURN-WASTE HAZARD]",
                    "code": "RELATIVE_SCRIPT_PATH_HAZARD",
                    "location": f"{doc_path}#L{line_no}-L{line_no}",
                    "summary": (
                        f"`{skill_name}` invokes relative `{rel_script}` instead of `<HOMUNCULUS_ROOT>/...` canonical path "
                        "(fails when agent `cwd` is a target repo, burning extra recovery turns)."
                    ),
                })

        # 5. Check: Deprecated `--unlock-core` blanket unlock exposed inside always-on User-Space rules
        if "--unlock-core" in line and (
            doc_path.parent.name == "rules" or doc_path.parent.parent.name == "rules"
        ):
            defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "DEPRECATED_UNLOCK_CORE_IN_RULE",
                "location": f"{doc_path}#L{line_no}-L{line_no}",
                "summary": (
                    f"Always-on rule `{doc_path.name}` exposes deprecated `--unlock-core` in User Space "
                    "(Ring-0 unlock mechanics must reside exclusively in `ring0_sudo_protocol.md` behind `sudo:`)."
                ),
            })

    return defects, turn_hazards


def load_rules(root: Path, rules_dir: Path) -> list[dict[str, Any]]:
    """
    Load all global rules (supporting both flat `rules/*.md` in Homunculus
    and nested `rules/*/*.md`) and their content blocks.
    """
    rules: list[dict[str, Any]] = []
    if not rules_dir.is_dir():
        return rules
    md_paths = sorted(set(rules_dir.glob("*.md")) | set(rules_dir.glob("*/*.md")))
    for md_path in md_paths:
        text = md_path.read_text(encoding="utf-8")
        fm, body_start = parse_frontmatter(text)
        blocks = extract_blocks(text, body_start)
        broken_links, ref_scripts = check_local_links_and_scripts(root, md_path.parent, md_path, text)
        words = len(text.split())
        rules.append({
            "name": md_path.stem,
            "path": md_path,
            "frontmatter": fm,
            "body_start": body_start,
            "text": text,
            "lines": len(text.splitlines()),
            "words": words,
            "est_tokens": int(round(words * 1.35)),
            "blocks": blocks,
            "broken_links": broken_links,
            "referenced_scripts": ref_scripts,
            "all_shingles": word_shingles(text, 3),
        })
    return rules


def load_skills(root: Path, skills_dir: Path, tier_label: str = "skill") -> list[dict[str, Any]]:
    """Load all SKILL.md files, reference files, metadata, scripts, and content blocks from skills_dir or addons_dir."""
    skills: list[dict[str, Any]] = []
    if not skills_dir.is_dir():
        return skills
    for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
        skill_dir = skill_md.parent
        text = skill_md.read_text(encoding="utf-8")
        fm, body_start = parse_frontmatter(text)
        blocks = extract_blocks(text, body_start)
        broken_links, ref_scripts = check_local_links_and_scripts(root, skill_dir, skill_md, text)

        ref_files: list[dict[str, Any]] = []
        ref_dir = skill_dir / "references"
        if ref_dir.is_dir():
            for ref_md in sorted(ref_dir.glob("*.md")):
                ref_text = ref_md.read_text(encoding="utf-8")
                ref_broken, sub_scripts = check_local_links_and_scripts(root, skill_dir, ref_md, ref_text)
                broken_links.extend(ref_broken)
                ref_scripts.update(sub_scripts)
                ref_files.append({
                    "name": ref_md.name,
                    "path": ref_md,
                    "text": ref_text,
                    "words": len(ref_text.split()),
                })

        disk_scripts = sorted((skill_dir / "scripts").glob("*.py")) if (skill_dir / "scripts").is_dir() else []
        ref_words = sum(r["words"] for r in ref_files)
        skills.append({
            "name": fm.get("name", skill_dir.name),
            "tier": tier_label,
            "dir": skill_dir,
            "path": skill_md,
            "frontmatter": fm,
            "body_start": body_start,
            "text": text,
            "lines": len(text.splitlines()),
            "words": len(text.split()),
            "est_tokens": int(round(len(text.split()) * 1.35)),
            "ref_files_count": len(ref_files),
            "ref_words": ref_words,
            "ref_files": ref_files,
            "blocks": blocks,
            "broken_links": broken_links,
            "disk_scripts": disk_scripts,
            "referenced_scripts": ref_scripts,
        })
    return skills


def run_audit(
    root: Path,
    rules_dir: Path,
    skills_dir: Path,
    target_skill: str | None = None,
) -> dict[str, Any]:
    """Execute Mode 2 non-destructive hygiene, redundancy, synergy, and Homunculus compliance audit."""
    rules = load_rules(root, rules_dir)
    addons_dir = root / "addons"
    all_skills = load_skills(root, skills_dir, tier_label="skill") + load_skills(root, addons_dir, tier_label="addon")
    skills = [s for s in all_skills if not target_skill or s["name"] == target_skill or s["dir"].name == target_skill]

    load_bearing_defects: list[dict[str, Any]] = []
    turn_waste_hazards: list[dict[str, Any]] = []
    rule_to_rule_overlaps: list[dict[str, Any]] = []
    core_rule_overlaps: list[dict[str, Any]] = []
    cross_skill_overlaps: list[dict[str, Any]] = []
    orphan_candidates: list[dict[str, Any]] = []
    rule_summaries: list[dict[str, Any]] = []
    skill_summaries: list[dict[str, Any]] = []

    if not rules:
        load_bearing_defects.append({
            "category": "[LOAD-BEARING DEFECT]",
            "code": "EMPTY_RULES_ROOT",
            "location": f"{rules_dir}#L1-L1",
            "summary": f"Zero rule files discovered in `{rules_dir}`.",
        })
    if not skills:
        load_bearing_defects.append({
            "category": "[LOAD-BEARING DEFECT]",
            "code": "EMPTY_SKILLS_ROOT",
            "location": f"{skills_dir}#L1-L1",
            "summary": f"Zero matching skill files discovered in `{skills_dir}`.",
        })

    # Collect local Python module stems for zero-pip stdlib checks
    local_py_modules: set[str] = {"scripts", "skills", "addons", "adapters", "tests"}
    for py_file in root.rglob("*.py"):
        local_py_modules.add(py_file.stem)

    # Check root/hooks/plugin hooks.json files for per-edit PostToolUse hooks (Claude + Antigravity Carbon formats)
    hook_candidates = [
        root / "hooks" / "hooks.json",
        root / "hooks.json",
        root / "adapters" / "antigravity" / "hooks.json",
    ]
    if (root / "plugins").is_dir():
        hook_candidates.extend(sorted((root / "plugins").glob("*/hooks.json")))
    seen_hook_files: set[Path] = set()
    for hooks_json in hook_candidates:
        if not hooks_json.is_file():
            continue
        r_hj = hooks_json.resolve()
        if r_hj in seen_hook_files:
            continue
        seen_hook_files.add(r_hj)
        try:
            hooks_data = json.loads(hooks_json.read_text(encoding="utf-8"))
            has_post_tool = False
            if isinstance(hooks_data, dict):
                if hooks_data.get("hooks", {}).get("PostToolUse") or hooks_data.get("PostToolUse"):
                    has_post_tool = True
                for _hk_name, hk_cfg in hooks_data.items():
                    if (
                        isinstance(hk_cfg, dict)
                        and hk_cfg.get("enabled", True) is not False
                        and hk_cfg.get("PostToolUse")
                    ):
                        has_post_tool = True
                        break
            if has_post_tool:
                turn_waste_hazards.append({
                    "category": "[TURN-WASTE HAZARD]",
                    "code": "ACTIVE_POST_TOOL_HOOK",
                    "location": f"{hooks_json}#L1-L10",
                    "summary": "Active `PostToolUse` hook registered in `hooks.json` (causes per-edit latency/churn).",
                })
        except Exception as exc:
            load_bearing_defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "INVALID_HOOKS_JSON",
                "location": f"{hooks_json}#L1-L1",
                "summary": f"Failed to parse `hooks.json`: {exc}",
            })

    # Audit rules for broken links, accuracy-inverting defects, footprint & Rule-to-Rule overlaps
    all_known_scripts = sorted(
        set(skills_dir.glob("*/scripts/*.py"))
        | (set(addons_dir.glob("*/scripts/*.py")) if addons_dir.is_dir() else set())
        | (set((root / "scripts").glob("*.py")) if (root / "scripts").is_dir() else set())
    )
    all_referenced_scripts: set[Path] = set()
    for r in rules:
        r_bytes = len(r["text"].encode("utf-8"))
        if r_bytes > MAX_RULE_FILE_BYTES:
            load_bearing_defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "RULE_BYTE_CAP_EXCEEDED",
                "location": f"{r['path']}#L1-L5",
                "summary": (
                    f"Global rule `{r['name']}` is {r_bytes} UTF-8 bytes, exceeding the "
                    f"{MAX_RULE_FILE_BYTES}-byte platform truncation cap."
                ),
            })
        if not r["frontmatter"].get("trigger"):
            load_bearing_defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "MISSING_RULE_TRIGGER_FRONTMATTER",
                "location": f"{r['path']}#L1-L5",
                "summary": (
                    f"Global rule `{r['name']}` is missing YAML frontmatter `trigger: always_on` "
                    "(required for Antigravity `.agents/rules/` and `~/.gemini/config/rules/` auto-injection)."
                ),
            })
        r_defects, r_hazards = scan_turn_waste_and_accuracy_hazards(r["path"], r["name"], r["text"])
        load_bearing_defects.extend(r_defects)
        turn_waste_hazards.extend(r_hazards)
        for broken in r["broken_links"]:
            load_bearing_defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "BROKEN_RULE_LINK_OR_SCRIPT",
                "location": broken.split(": ")[0],
                "summary": broken.split(": ", 1)[1],
            })
        for ks in all_known_scripts:
            if ks.name in r["text"]:
                r["referenced_scripts"].add(ks.resolve())
        all_referenced_scripts.update(r["referenced_scripts"])
        rule_summaries.append({
            "rule": r["name"],
            "path": str(r["path"]),
            "trigger": r["frontmatter"].get("trigger", "always_on"),
            "bytes": r_bytes,
            "lines": r["lines"],
            "words": r["words"],
            "est_tokens": r["est_tokens"],
            "scripts_referenced": len(r["referenced_scripts"]),
        })

    # Audit case-exact filenames, byte caps, frontmatter polarity, and adapter sync drift
    adapters_dir = root / "adapters"
    case_scan_dirs: list[Path] = [root]
    if adapters_dir.is_dir():
        for dirpath, _dirnames, _filenames in os.walk(adapters_dir):
            case_scan_dirs.append(Path(dirpath))
    for c_dir in case_scan_dirs:
        try:
            dir_entries = sorted(os.listdir(c_dir))
        except OSError:
            continue
        for fname in dir_entries:
            if fname in MISNAMED_RULE_FILENAMES:
                bad_case_path = c_dir / fname
                load_bearing_defects.append({
                    "category": "[LOAD-BEARING DEFECT]",
                    "code": "MISNAMED_AGENTS_MD_CASE",
                    "location": f"{bad_case_path}#L1-L1",
                    "summary": (
                        f"Case-variant rule file `{fname}` fails case-sensitive loader discovery "
                        "(must be uppercase `AGENTS.md` or `GEMINI.md`)."
                    ),
                })

    for root_rule_name in ("AGENTS.md", "GEMINI.md"):
        root_rule_path = root / root_rule_name
        if root_rule_path.is_file():
            rr_bytes = len(root_rule_path.read_bytes())
            if rr_bytes > MAX_RULE_FILE_BYTES:
                load_bearing_defects.append({
                    "category": "[LOAD-BEARING DEFECT]",
                    "code": "RULE_BYTE_CAP_EXCEEDED",
                    "location": f"{root_rule_path}#L1-L5",
                    "summary": (
                        f"Workspace `{root_rule_name}` is {rr_bytes} UTF-8 bytes, exceeding the "
                        f"{MAX_RULE_FILE_BYTES}-byte platform truncation cap."
                    ),
                })

    if not target_skill:
        repo_doc_files: list[Path] = sorted(root.glob("*.md"))
        docs_dir = root / "docs"
        if docs_dir.is_dir():
            repo_doc_files.extend(sorted(docs_dir.rglob("*.md")))
        for doc_md in repo_doc_files:
            try:
                doc_text = doc_md.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            doc_broken, doc_scripts = check_local_links_and_scripts(root, doc_md.parent, doc_md, doc_text)
            all_referenced_scripts.update(doc_scripts)
            for broken in doc_broken:
                load_bearing_defects.append({
                    "category": "[LOAD-BEARING DEFECT]",
                    "code": "BROKEN_DOC_LINK_OR_SCRIPT",
                    "location": broken.split(": ")[0],
                    "summary": broken.split(": ", 1)[1],
                })

    if adapters_dir.is_dir():
        adapter_agents_md = adapters_dir / "agents_md" / "AGENTS.md"
        adapter_claude_md = adapters_dir / "claude_code" / "CLAUDE.md"
        adapter_cursor_dir = adapters_dir / "cursor" / "rules"

        if adapter_agents_md.is_file():
            ag_bytes = len(adapter_agents_md.read_bytes())
            if ag_bytes > TARGET_AGENTS_MD_BYTES:
                load_bearing_defects.append({
                    "category": "[LOAD-BEARING DEFECT]",
                    "code": "RULE_BYTE_CAP_EXCEEDED",
                    "location": f"{adapter_agents_md}#L1-L5",
                    "summary": (
                        f"Generated `adapters/agents_md/AGENTS.md` is {ag_bytes} UTF-8 bytes, exceeding the "
                        f"{TARGET_AGENTS_MD_BYTES}-byte safety ceiling ({MAX_RULE_FILE_BYTES}-byte hard cap)."
                    ),
                })

        for plain_adapter in (adapter_agents_md, adapter_claude_md):
            if plain_adapter.is_file():
                p_text = plain_adapter.read_text(encoding="utf-8", errors="replace")
                if p_text.lstrip().startswith("---"):
                    load_bearing_defects.append({
                        "category": "[LOAD-BEARING DEFECT]",
                        "code": "INVALID_ADAPTER_FRONTMATTER_POLARITY",
                        "location": f"{plain_adapter}#L1-L5",
                        "summary": (
                            f"`{plain_adapter.relative_to(root).as_posix()}` starts with YAML frontmatter `---` "
                            "(plain Markdown body required for AGENTS.md / CLAUDE.md)."
                        ),
                    })

        if adapter_cursor_dir.is_dir():
            for mdc_file in sorted(adapter_cursor_dir.glob("*.mdc")):
                mdc_text = mdc_file.read_text(encoding="utf-8", errors="replace")
                mdc_fm, _ = parse_frontmatter(mdc_text)
                if not mdc_text.startswith("---") or str(mdc_fm.get("alwaysApply", "")).lower() != "true":
                    load_bearing_defects.append({
                        "category": "[LOAD-BEARING DEFECT]",
                        "code": "INVALID_ADAPTER_FRONTMATTER_POLARITY",
                        "location": f"{mdc_file}#L1-L6",
                        "summary": (
                            f"Cursor rule `{mdc_file.name}` is missing leading YAML frontmatter with `alwaysApply: true`."
                        ),
                    })

        build_adapters_py = root / "scripts" / "build_adapters.py"
        if build_adapters_py.is_file() and not target_skill:
            try:
                spec = importlib.util.spec_from_file_location("_homunculus_adapter_drift_probe", build_adapters_py)
                if spec is not None and spec.loader is not None:
                    ba_mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(ba_mod)
                    expected_pairs: list[tuple[Path, str]] = []
                    try:
                        expected_pairs.append((adapter_agents_md, ba_mod.render_agents_md(root, rel_prefix="Homunculus")))
                        if hasattr(ba_mod, "check_out_of_tree_agents_md_budget"):
                            ba_mod.check_out_of_tree_agents_md_budget(root, prefix_len=48, max_bytes=22_500)
                    except ValueError as exc:
                        load_bearing_defects.append({
                            "category": "[LOAD-BEARING DEFECT]",
                            "code": "RULE_BYTE_CAP_EXCEEDED",
                            "location": f"{adapter_agents_md}#L1-L5",
                            "summary": f"`render_agents_md()` failed byte-cap check: {exc}",
                        })
                    expected_pairs.append((adapter_claude_md, ba_mod.render_claude_md(root, rel_prefix="Homunculus")))
                    for mdc_name, mdc_expected in ba_mod.render_cursor_mdc_files(root, rel_prefix="Homunculus").items():
                        expected_pairs.append((adapter_cursor_dir / mdc_name, mdc_expected))

                    for disk_path, expected_content in expected_pairs:
                        if not disk_path.is_file() or disk_path.read_text(encoding="utf-8", errors="replace") != expected_content:
                            load_bearing_defects.append({
                                "category": "[LOAD-BEARING DEFECT]",
                                "code": "ADAPTER_STALE_DRIFT",
                                "location": f"{disk_path}#L1-L1",
                                "summary": (
                                    f"Adapter `{disk_path.relative_to(root).as_posix()}` is missing or out of sync with `rules/` "
                                    "(re-run `python3 scripts/build_adapters.py --build-repo-adapters`)."
                                ),
                            })
            except Exception as exc:
                load_bearing_defects.append({
                    "category": "[LOAD-BEARING DEFECT]",
                    "code": "ADAPTER_STALE_DRIFT",
                    "location": f"{build_adapters_py}#L1-L1",
                    "summary": f"Failed to verify adapter parity via `build_adapters.py`: {exc}",
                })

    # Rule-to-Rule overlap check (highest priority since always_on rules burn tokens on every turn)
    for i in range(len(rules)):
        for j in range(i + 1, len(rules)):
            ra = rules[i]
            rb = rules[j]
            for ba in ra["blocks"]:
                if ba["words"] < 30 or not ba["shingles"]:
                    continue
                for bb in rb["blocks"]:
                    if bb["words"] < 30 or not bb["shingles"]:
                        continue
                    shared = ba["shingles"] & bb["shingles"]
                    token_jaccard = len(ba["tokens"] & bb["tokens"]) / max(1, len(ba["tokens"] | bb["tokens"]))
                    if len(shared) >= 6 or (len(shared) >= 4 and token_jaccard >= 0.25):
                        rule_to_rule_overlaps.append({
                            "category": "[ALWAYS-ON RULE DUPLICATION — HIGHEST TOKEN TAX]",
                            "rule_a": ra["name"],
                            "location_a": f"{ra['path']}#L{ba['start_line']}-L{ba['end_line']}",
                            "rule_b": rb["name"],
                            "location_b": f"{rb['path']}#L{bb['start_line']}-L{bb['end_line']}",
                            "shared_3grams": len(shared),
                            "token_jaccard_pct": round(token_jaccard * 100, 1),
                            "rationale": (
                                f"Always-on rules `{ra['name']}` ({ba['words']}w) and `{rb['name']}` ({bb['words']}w) "
                                f"share {len(shared)} 3-gram phrases ({round(token_jaccard * 100, 1)}% vocab overlap). "
                                "Because `always_on` rules load on 100% of turns, deduplicating overlap here yields permanent every-turn token savings."
                            ),
                        })

    # Audit each skill & side-loaded add-on
    for s in skills:
        s_path = s["path"]
        s_name = s["name"]
        s_text = s["text"]

        if re.search(r"(?:^|[_-])(?:phase|stage|wave|sprint|milestone)[_-]?\d+[a-z]?(?:$|[_.-])", s_name, re.IGNORECASE):
            load_bearing_defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "NON_FUNCTIONAL_MODULE_NAME",
                "location": f"{s_path}#L1-L1",
                "summary": f"Skill `{s_name}` uses a build-milestone directory/skill name instead of a functional capability name.",
            })

        # 1. Frontmatter & required Foundation-First sections
        if not s["frontmatter"].get("name") or not s["frontmatter"].get("description"):
            load_bearing_defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "MISSING_FRONTMATTER",
                "location": f"{s_path}#L1-L10",
                "summary": f"`{s_name}` is missing YAML frontmatter `name` or `description`.",
            })

        low_text = s_text.lower()
        for req_label, req_pattern in (
            ("Pre-Flight Foundation Checks", r"pre-flight|foundation\s+check"),
            ("Step-Level Verification Gates", r"verification\s+gate|verification\s+criterion|success\s+criterion|step-level|end-of-pass.*gate"),
            ("Stop & Escalation Conditions", r"stop\s*[/&]\s*escalation|stop\s+(?:and|or)\s+escalation|stop\s+condition"),
        ):
            if not re.search(req_pattern, low_text):
                load_bearing_defects.append({
                    "category": "[LOAD-BEARING DEFECT]",
                    "code": "MISSING_FOUNDATION_SECTION",
                    "location": f"{s_path}#L{s['body_start']}-L{s['lines']}",
                    "summary": f"`{s_name}` is missing required Foundation-First section: `{req_label}`.",
                })

        # 2. Broken links & script AST + zero-pip stdlib checks
        for broken in s["broken_links"]:
            load_bearing_defects.append({
                "category": "[LOAD-BEARING DEFECT]",
                "code": "BROKEN_SKILL_LINK_OR_SCRIPT",
                "location": broken.split(": ")[0],
                "summary": broken.split(": ", 1)[1],
            })

        is_ring12_extension = (
            s["tier"] == "addon" or s["dir"].name not in homunculus_paths.RING0_SKILLS
        )
        for py_script in s["disk_scripts"]:
            load_bearing_defects.extend(audit_script_stdlib_compliance(py_script, local_py_modules))
            if is_ring12_extension or homunculus_paths.classify_ring_path(root, py_script) in ("RING1", "RING2"):
                load_bearing_defects.extend(audit_ring12_gateway_compliance(root, py_script))
            if py_script.resolve() not in s["referenced_scripts"]:
                orphan_candidates.append({
                    "category": "[ORPHAN CANDIDATE — CONFIRM EXTERNAL USAGE]",
                    "location": str(py_script),
                    "summary": f"Script `{py_script.name}` in `{s_name}/scripts/` is not referenced in `{s_name}/SKILL.md` or `references/*.md`.",
                })
        all_referenced_scripts.update(s["referenced_scripts"])

        # 3. Turn-waste & accuracy hazards across SKILL.md and references/*.md
        s_defects, s_hazards = scan_turn_waste_and_accuracy_hazards(s_path, s_name, s_text)
        load_bearing_defects.extend(s_defects)
        turn_waste_hazards.extend(s_hazards)
        for rf in s["ref_files"]:
            rf_defects, rf_hazards = scan_turn_waste_and_accuracy_hazards(rf["path"], s_name, rf["text"])
            load_bearing_defects.extend(rf_defects)
            turn_waste_hazards.extend(rf_hazards)

        # 4. Compare skill blocks against Always-On Global Rules (Bidirectional Directionality Check)
        if s_name != "skill-architect":
            for blk in s["blocks"]:
                if blk["words"] < 40 or not blk["shingles"]:
                    continue
                for r in rules:
                    shared = blk["shingles"] & r["all_shingles"]
                    overlap_ratio = len(shared) / max(1, len(blk["shingles"]))
                    if len(shared) >= 10 or overlap_ratio >= 0.25:
                        rule_delegates_to_skill = s_name in r["text"]
                        blk_cli_flags = set(re.findall(r"--[a-z0-9-]+", blk["text"]))
                        rule_cli_flags = set(re.findall(r"--[a-z0-9-]+", r["text"]))
                        unique_cli_flags = sorted(blk_cli_flags - rule_cli_flags)

                        blk_diag_codes = set(re.findall(r"\b[A-Z][A-Z0-9_]{5,}\b", blk["text"])) - {"README", "SKILL", "COMMIT", "PYTHON"}
                        rule_diag_codes = set(re.findall(r"\b[A-Z][A-Z0-9_]{5,}\b", r["text"]))
                        unique_diag_codes = sorted(blk_diag_codes - rule_diag_codes)

                        has_domain_binding = bool(
                            re.search(
                                r"Mode\s+[AB][12]?|Hardware\.md|Fasteners_and_Inserts|audit_repo_docs|format_image|render_diagram|"
                                r"Anchored Evidence|Tier [123]|4\+1|narrative flow|slicer values",
                                blk["text"],
                            )
                        )
                        if rule_delegates_to_skill:
                            advisory_tag = "[KEEP IN SKILL / CHECK ALWAYS-ON RULE FOOTPRINT]"
                            rationale_suffix = (
                                f"Always-on rule `{r['name']}` explicitly references `{s_name}` (`{s_name}` is the canonical runbook). "
                                f"Keep full detail in `{s_name}` and ensure `{r['name']}` only carries the Turn-1 trigger + load-bearing safety overrides."
                            )
                        elif unique_cli_flags or unique_diag_codes:
                            advisory_tag = "[KEEP — OPERATIONAL CLI / FLAG ANCHOR]"
                            preserved_items = ", ".join(unique_cli_flags + unique_diag_codes[:4])
                            rationale_suffix = (
                                f"Contains operational CLI flags/diagnostic tokens (`{preserved_items}`) absent from `{r['name']}`. "
                                "Trimming to a rule pointer destroys CLI invocation flags and causes `Blind` subagent regressions."
                            )
                        elif has_domain_binding:
                            advisory_tag = "[KEEP — ACTION-SITE DOMAIN INSTANTIATION]"
                            rationale_suffix = (
                                "Translates abstract rule into concrete domain/negative constraints at the point of action "
                                "(prevents `Blind-Light` qualitative dodging on fastener counts/modifiers)."
                            )
                        else:
                            advisory_tag = "[SUGGESTED TRIM — ALREADY IN CORE RULES]"
                            rationale_suffix = "Purely generic rule repetition with zero unique CLI flags or domain instantiations; safe to condense into a 1-line rule pointer."

                        core_rule_overlaps.append({
                            "category": advisory_tag,
                            "skill": s_name,
                            "location": f"{s_path}#L{blk['start_line']}-L{blk['end_line']}",
                            "overlaps_rule": r["name"],
                            "shared_3grams": len(shared),
                            "block_words": blk["words"],
                            "rationale": f"Shares {len(shared)} 3-gram phrases ({blk['words']} words) with always-on rule `{r['name']}`. {rationale_suffix}",
                        })

        # 5. Backbone Synergy Wiring Summary
        synergy = {
            "memory_dossier_or_tree": bool(re.search(r"Projects/<Project>|AUTO-TREE|sync_memory|project-memory|memory_root", s_text)),
            "claim_verification": bool(re.search(r"verify_claims\.py|claim-verification", s_text)),
            "sandbox_gate": bool(re.search(r"sandbox_runner\.py|engineering-sandbox|SANDBOX-PENDING", s_text)),
            "pre_commit_gate": bool(re.search(r"pre-commit-gate", s_text)),
        }
        skill_summaries.append({
            "skill": s_name,
            "tier": s["tier"],
            "path": str(s_path),
            "lines": s["lines"],
            "words": s["words"],
            "est_tokens": s["est_tokens"],
            "ref_files_count": s["ref_files_count"],
            "ref_words": ref_words if (ref_words := s["ref_words"]) else 0,
            "scripts_count": len(s["disk_scripts"]),
            "synergy_hooks": synergy,
        })

    # 6. Check top-level root/scripts/*.py and tests/*.py for functional naming, AST syntax, zero-pip stdlib, and references
    extra_root_texts: list[str] = []
    for root_doc in sorted(set(root.glob("*.md")) | set(root.glob("docs/*.md")) | set(root.glob("tests/*.py"))):
        if root_doc.is_file():
            try:
                extra_root_texts.append(root_doc.read_text(encoding="utf-8"))
            except Exception:
                pass
    tests_dir = root / "tests"
    if tests_dir.is_dir():
        for test_py in sorted(tests_dir.glob("*.py")):
            load_bearing_defects.extend(audit_script_stdlib_compliance(test_py, local_py_modules))
    all_corpus_text = "\n".join([r["text"] for r in rules] + [s["text"] for s in all_skills] + extra_root_texts)
    root_scripts_dir = root / "scripts"
    if root_scripts_dir.is_dir():
        for py_script in sorted(root_scripts_dir.glob("*.py")):
            load_bearing_defects.extend(audit_script_stdlib_compliance(py_script, local_py_modules))
            if py_script.resolve() not in all_referenced_scripts and py_script.name not in all_corpus_text:
                orphan_candidates.append({
                    "category": "[ORPHAN CANDIDATE — CONFIRM EXTERNAL USAGE]",
                    "location": str(py_script),
                    "summary": f"Top-level script `{py_script.name}` in `scripts/` is not referenced in any rule or skill.",
                })

    # 7. Cross-Skill Block & Trigger Overlap (coalesced per source block to prevent 1-to-N noise)
    raw_cross_pairs: list[dict[str, Any]] = []
    for i in range(len(all_skills)):
        for j in range(i + 1, len(all_skills)):
            sa = all_skills[i]
            sb = all_skills[j]
            if "skill-architect" in (sa["name"], sb["name"]):
                continue
            if target_skill and sa["name"] != target_skill and sb["name"] != target_skill:
                continue

            for ba in sa["blocks"]:
                if ba["words"] < 40 or not ba["shingles"]:
                    continue
                best_match: dict[str, Any] | None = None
                for bb in sb["blocks"]:
                    if bb["words"] < 40 or not bb["shingles"]:
                        continue
                    shared_shingles = ba["shingles"] & bb["shingles"]
                    shared_tokens = ba["tokens"] & bb["tokens"]
                    token_jaccard = len(shared_tokens) / max(1, len(ba["tokens"] | bb["tokens"]))
                    if len(shared_shingles) >= 8 or (len(shared_shingles) >= 5 and token_jaccard >= 0.28):
                        smaller_words = min(ba["words"], bb["words"])
                        inline_est_tokens = int(round(smaller_words * 1.35))
                        companion_skill = sb if ba["words"] <= bb["words"] else sa
                        companion_full_tokens = companion_skill["est_tokens"]
                        net_pointer_hop_delta = companion_full_tokens - inline_est_tokens

                        if smaller_words <= 140 and companion_full_tokens >= 3 * inline_est_tokens:
                            cross_category = "[KEEP INLINE — PREVENTS POINTER-HOP TOKEN INVERSION]"
                            cross_rationale = (
                                f"`{sa['name']}` ({ba['words']}w) and `{sb['name']}` ({bb['words']}w) share "
                                f"{len(shared_shingles)} 3-gram phrases ({round(token_jaccard * 100, 1)}% vocab overlap). "
                                f"However, the inline excerpt is only ~{inline_est_tokens} tokens while `{companion_skill['name']}/SKILL.md` "
                                f"is ~{companion_full_tokens} tokens: replacing the inline excerpt with a `#Heading` pointer forces "
                                f"an extra `read_file` tool call (+1 turn) and loads +{net_pointer_hop_delta} net tokens into the KV-cache."
                            )
                        else:
                            cross_category = "[CANDIDATE MERGE / POINTER]"
                            cross_rationale = (
                                f"`{sa['name']}` ({ba['words']}w) and `{sb['name']}` ({bb['words']}w) share "
                                f"{len(shared_shingles)} 3-gram phrases ({round(token_jaccard * 100, 1)}% vocabulary overlap). "
                                "Keep full block in the canonical owner skill and replace the duplicate in the companion skill "
                                "with a `#Heading` pointer (after verifying cold-start subagent impact)."
                            )

                        candidate = {
                            "category": cross_category,
                            "skill_a": sa["name"],
                            "location_a": f"{sa['path']}#L{ba['start_line']}-L{ba['end_line']}",
                            "skill_b": sb["name"],
                            "location_b": f"{sb['path']}#L{bb['start_line']}-L{bb['end_line']}",
                            "shared_3grams": len(shared_shingles),
                            "token_jaccard_pct": round(token_jaccard * 100, 1),
                            "words_a": ba["words"],
                            "words_b": bb["words"],
                            "rationale": cross_rationale,
                        }
                        if best_match is None or candidate["shared_3grams"] > best_match["shared_3grams"]:
                            best_match = candidate
                if best_match is not None:
                    raw_cross_pairs.append(best_match)
    cross_skill_overlaps.extend(raw_cross_pairs)

    core_engine_modified_files: list[str] = []
    unpreflighted_core_scripts: list[str] = []
    try:
        git_proc = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain", "--", "rules", "skills", "addons", "scripts"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if git_proc.returncode == 0 and git_proc.stdout.strip():
            for ln in git_proc.stdout.splitlines():
                if len(ln) > 3:
                    core_engine_modified_files.append(ln[3:].strip())
    except Exception:
        pass

    if core_engine_modified_files:
        import datetime as _dt
        import hashlib as _hl

        today_s = _dt.date.today().isoformat()
        pf_receipts: dict[str, Any] = {}
        cand_pf_files = [
            root / ".cache" / "preflight_state.json",
            homunculus_paths._resolve_tree_stamp_cache_dir() / "preflight_state.json",
            Path.home() / ".cache" / "homunculus_tree_stamp" / "preflight_state.json",
        ]
        auto_mem = homunculus_paths._resolve_memory_root_fast()
        if auto_mem is not None:
            cand_pf_files.append(auto_mem / ".cache" / "preflight_state.json")
        for pf_file in cand_pf_files:
            if pf_file.is_file():
                try:
                    pf_data = json.loads(pf_file.read_text(encoding="utf-8"))
                    pf_receipts.update(pf_data.get("receipts", {}))
                except Exception:
                    pass

        for mod_rel in core_engine_modified_files:
            if not mod_rel.endswith(".py"):
                continue
            mod_rel_clean = mod_rel.removeprefix("Homunculus/")
            mod_abs = root / mod_rel_clean if (root / mod_rel_clean).is_file() else root / mod_rel
            if not mod_abs.is_file():
                continue
            bname = os.path.basename(mod_rel_clean)
            rec = pf_receipts.get(mod_rel_clean) or pf_receipts.get(mod_rel) or pf_receipts.get(bname)
            if not rec or rec.get("session_date") != today_s:
                unpreflighted_core_scripts.append(mod_rel)
                continue
            # Verify blob SHA matches either current file or git HEAD pre-edit blob
            live_sha = _hl.sha256(mod_abs.read_bytes()).hexdigest()[:16]
            head_sha = live_sha
            try:
                h_proc = subprocess.run(
                    ["git", "-C", str(root), "show", f"HEAD:{mod_rel}"],
                    capture_output=True,
                    timeout=2.0,
                    check=False,
                )
                if h_proc.returncode == 0 and h_proc.stdout:
                    head_sha = _hl.sha256(h_proc.stdout).hexdigest()[:16]
            except Exception:
                pass
            rec_pre = rec.get("pre_edit_blob_sha256", "")
            rec_head = rec.get("git_head_blob_sha256", "")
            if rec_pre not in (live_sha, head_sha) and rec_head != head_sha:
                unpreflighted_core_scripts.append(mod_rel)

    return {
        "root": str(root),
        "rules_scanned": len(rules),
        "total_rule_words": sum(r["words"] for r in rules),
        "total_rule_est_tokens": sum(r["est_tokens"] for r in rules),
        "skills_scanned": len(skills),
        "total_skill_words": sum(s["words"] for s in skills),
        "total_est_tokens": sum(s["est_tokens"] for s in skills),
        "total_ref_words": sum(s["ref_words"] for s in skills),
        "load_bearing_defects": load_bearing_defects,
        "turn_waste_hazards": turn_waste_hazards,
        "rule_to_rule_overlaps": rule_to_rule_overlaps,
        "core_rule_overlaps": core_rule_overlaps,
        "cross_skill_overlaps": cross_skill_overlaps,
        "orphan_candidates": orphan_candidates,
        "core_engine_modified_files": core_engine_modified_files,
        "unpreflighted_core_scripts": unpreflighted_core_scripts,
        "rule_summaries": rule_summaries,
        "skill_summaries": skill_summaries,
    }


def run_check_new(root: Path, rules_dir: Path, skills_dir: Path, query: str) -> dict[str, Any]:
    """
    Execute Mode 1 pre-creation overlap and backbone synergy check for a proposed skill/rule.
    Evaluates overlap against always-on `rules/`, on-demand `skills/`, and dormant `addons/`.
    """
    rules = load_rules(root, rules_dir)
    addons_dir = root / "addons"
    skills = load_skills(root, skills_dir, tier_label="skill") + load_skills(root, addons_dir, tier_label="addon")
    intent_text = query.split(":", 1)[1].strip() if ":" in query else query
    q_stems = {stem_token(t) for t in tokenize_words(intent_text, expand_compounds=True)}

    rule_matches: list[dict[str, Any]] = []
    for r in rules:
        desc_stems = {
            stem_token(t)
            for t in tokenize_words(r["frontmatter"].get("description", "") + " " + r["name"], expand_compounds=True)
        }
        body_stems = {stem_token(t) for t in tokenize_words(r["text"], expand_compounds=True)}
        shared_desc = sorted(q_stems & desc_stems)
        shared_body = sorted(q_stems & body_stems)
        desc_score = len(shared_desc) / max(1, len(q_stems))
        body_score = len(shared_body) / max(1, len(q_stems))
        combined = round((0.35 * desc_score + 0.65 * body_score) * 100, 1)
        if combined >= 20.0 or body_score >= 0.40:
            rule_matches.append({
                "rule": r["name"],
                "path": str(r["path"]),
                "overlap_score_pct": combined,
                "body_coverage_pct": round(body_score * 100, 1),
                "shared_body_stems": shared_body[:12],
            })
    rule_matches.sort(key=lambda x: x["body_coverage_pct"], reverse=True)

    matches: list[dict[str, Any]] = []
    for s in skills:
        desc_stems = {
            stem_token(t)
            for t in tokenize_words(s["frontmatter"].get("description", "") + " " + s["name"], expand_compounds=True)
        }
        full_text = s["text"] + "\n" + "\n".join(rf["text"] for rf in s["ref_files"])
        body_stems = {stem_token(t) for t in tokenize_words(full_text, expand_compounds=True)}
        shared_desc = sorted(q_stems & desc_stems)
        shared_body = sorted(q_stems & body_stems)
        desc_score = len(shared_desc) / max(1, len(q_stems))
        body_score = len(shared_body) / max(1, len(q_stems))
        combined = round((0.45 * desc_score + 0.55 * body_score) * 100, 1)
        if combined >= 20.0 or len(shared_desc) >= 2:
            matches.append({
                "skill": s["name"],
                "tier": s["tier"],
                "path": str(s["path"]),
                "overlap_score_pct": combined,
                "body_coverage_pct": round(body_score * 100, 1),
                "shared_trigger_stems": shared_desc,
                "shared_body_stems": shared_body[:12],
            })

    matches.sort(key=lambda x: x["overlap_score_pct"], reverse=True)
    top_rule_cov = rule_matches[0]["body_coverage_pct"] if rule_matches else 0.0
    top_score = matches[0]["overlap_score_pct"] if matches else 0.0
    top_body = matches[0]["body_coverage_pct"] if matches else 0.0

    # Check multi-module composite coverage across top 2 skills + top rule
    union_stems: set[str] = set()
    composite_owners: list[str] = []
    for m in matches[:2]:
        if m["overlap_score_pct"] >= 30.0 or len(m["shared_trigger_stems"]) >= 2:
            union_stems.update(m["shared_body_stems"])
            union_stems.update(m["shared_trigger_stems"])
            composite_owners.append(m["skill"])
    for rm in rule_matches[:1]:
        if rm["body_coverage_pct"] >= 45.0:
            union_stems.update(rm["shared_body_stems"])
            composite_owners.append(f"rule:{rm['rule']}")
    composite_coverage_pct = round((len(q_stems & union_stems) / max(1, len(q_stems))) * 100, 1)

    if top_rule_cov >= 65.0 and top_score < 55.0:
        recommendation = (
            f"ALREADY_IN_CORE_RULE ({rule_matches[0]['rule']}) — "
            "Covered by an always-on global rule; extend the rule or script rather than spawning a redundant skill"
        )
    elif top_score >= 45.0 or top_body >= 65.0:
        recommendation = f"EXTEND_EXISTING ({matches[0]['skill']} [{matches[0]['tier']}])"
        if top_rule_cov >= 60.0:
            recommendation += f" + coordinates with always-on rule ({rule_matches[0]['rule']})"
    elif len(composite_owners) >= 2 and composite_coverage_pct >= 75.0:
        recommendation = (
            f"COMPOSITE_ALREADY_COVERED ({' + '.join(composite_owners)}: {composite_coverage_pct}% union coverage) — "
            "Orchestrate existing skills/rules rather than creating a wrapper skill"
        )
    else:
        recommendation = "CREATE_DELTA_SKILL (with Backbone Synergy & Homunculus Compliance Wiring)"

    return {
        "proposed_query": query,
        "recommendation": recommendation,
        "top_rule_coverage_pct": top_rule_cov,
        "overlapping_rules": rule_matches[:3],
        "top_overlap_score_pct": top_score,
        "composite_coverage_pct": composite_coverage_pct,
        "overlapping_skills": matches[:4],
        "always_on_rules_already_active": [r["name"] for r in rules],
        "mandatory_synergy_checklist": [
            "1. Governing Priority Law: Enforce `1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed`.",
            "2. Portability & Cross-OS Config: Use 100% Python 3.10+ stdlib, resolve `<memory_root>` via `HOMUNCULUS_MEMORY_ROOT` -> `.homunculus.json` -> `./memory`, normalize `\\` to `/`, and catch `(OSError, ValueError)` on Windows cross-drive `relpath`.",
            "3. Optional Add-On Isolation (`skills/` vs `addons/`): Never hardcode dependencies on `addons/<name>/` in core scripts, adapters, or unguarded tests (`unittest.skipUnless`); re-run `build_adapters.py --workspace <ws> --client all` after moving/adding modules.",
            "4. Memory Synergy: Route via `<memory_root>/Projects/<Project>/<Project>.md` (`AUTO-TREE` + live disk check when mutating) and write tasks only to `Tasks/*.md` umbrellas.",
            "5. Verification Synergy: Wire `verify_claims.py` (`VRF-<12hex>`) for any spec/doc/diagram outputs instead of custom prompt warnings.",
            "6. Deferred Side-Effects: Defer `--sync-visuals` and diagram re-renders to `pre-commit-gate` (`X -> Y -> Z`).",
            "7. Delta-Only Authoring: Do NOT repeat generic rules already enforced by `co-engineering-partner.md`, `verifiable-accuracy.md`, or `data-and-credential-safety.md`.",
        ],
    }


def _resolve_readonly_memory_root(root: Path, memory_root_arg: str | None) -> Path | None:
    """Resolve optional `<memory_root>` purely read-only (zero directory creation or freshness writes)."""
    if memory_root_arg and str(memory_root_arg).strip():
        cand = Path(str(memory_root_arg).replace("\\", "/")).expanduser().resolve()
        return cand if cand.is_dir() else None
    env_mem = os.environ.get("HOMUNCULUS_MEMORY_ROOT", "").strip()
    if env_mem:
        cand = Path(env_mem.replace("\\", "/")).expanduser().resolve()
        if cand.is_dir():
            return cand
    search_bases = [root, *root.parents, Path.cwd().resolve(), *Path.cwd().resolve().parents]
    seen: set[Path] = set()
    for d in search_bases:
        if d in seen:
            continue
        seen.add(d)
        cfg = d / ".homunculus.json"
        if cfg.is_file():
            try:
                data = json.loads(cfg.read_text(encoding="utf-8"))
                rel_mem = str(data.get("memory_dir", "")).strip()
                if rel_mem:
                    cand = (d / rel_mem.replace("\\", "/")).resolve()
                    if cand.is_dir():
                        return cand
            except (OSError, json.JSONDecodeError):
                pass
    return None


def _pulse_band(value: float, ceiling: float) -> tuple[float, float, str]:
    util = round((value / max(1.0, ceiling)) * 100.0, 1)
    headroom = round(ceiling - value, 1)
    if value > ceiling:
        band = "BREACH"
    elif util > 95.0:
        band = "CRITICAL"
    elif util >= 85.0:
        band = "WATCH"
    else:
        band = "OK"
    return util, headroom, band


def run_telemetry_pulse(
    root: Path,
    rules_dir: Path,
    skills_dir: Path,
    memory_root: Path | None = None,
) -> dict[str, Any]:
    """Run stateless, zero-write framework ceiling headroom, memory governance & CLI micro-latency pulse."""
    rule_files = sorted(p for p in rules_dir.glob("*.md") if p.is_file()) if rules_dir.is_dir() else []
    combined_3rules_bytes = sum(len(p.read_bytes()) for p in rule_files)
    max_rule_bytes = 0
    max_rule_name = "none"
    for p in rule_files:
        sz = len(p.read_bytes())
        if sz >= max_rule_bytes:
            max_rule_bytes = sz
            max_rule_name = p.name

    adapter_agents = root / "adapters" / "agents_md" / "AGENTS.md"
    inrepo_agents_bytes = len(adapter_agents.read_bytes()) if adapter_agents.is_file() else 0

    oot_agents_bytes = 0
    build_adapters_py = root / "scripts" / "build_adapters.py"
    if build_adapters_py.is_file():
        try:
            spec = importlib.util.spec_from_file_location("_homunculus_pulse_ba", build_adapters_py)
            if spec is not None and spec.loader is not None:
                ba_mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(ba_mod)
                prefix = getattr(ba_mod, "OUT_OF_TREE_PREFIX_48", "../" * 12 + "Homunculus")
                oot_agents_bytes = len(ba_mod.render_agents_md(root, rel_prefix=prefix).encode("utf-8"))
        except ValueError:
            oot_agents_bytes = MAX_RULE_FILE_BYTES + 1
        except Exception:
            oot_agents_bytes = 0

    skill_files = sorted(p for p in skills_dir.glob("*/SKILL.md") if p.is_file()) if skills_dir.is_dir() else []
    active_core_skills_words = sum(
        len(p.read_text(encoding="utf-8", errors="replace").split()) for p in skill_files
    )

    metrics: list[dict[str, Any]] = []

    def _add_metric(
        mid: str,
        label: str,
        val: float,
        ceiling: float,
        unit: str,
        detail: str = "",
    ) -> None:
        util, headroom, band = _pulse_band(val, ceiling)
        metrics.append(
            {
                "id": mid,
                "label": label,
                "value": int(val) if float(val).is_integer() else val,
                "ceiling": int(ceiling) if float(ceiling).is_integer() else ceiling,
                "unit": unit,
                "utilization_pct": util,
                "headroom": int(headroom) if float(headroom).is_integer() else headroom,
                "band": band,
                "detail": detail,
            }
        )

    _add_metric("combined_3rules_bytes", "Combined Always-On Rules Bytes", combined_3rules_bytes, 21_500, "B", f"{len(rule_files)} rules/*.md")
    _add_metric("max_modular_rule_bytes", "Max Single Modular Rule Bytes", max_rule_bytes, 12_000, "B", max_rule_name)
    _add_metric("inrepo_agents_md_bytes", "In-Repo AGENTS.md Bytes", inrepo_agents_bytes, 22_500, "B", "adapters/agents_md/AGENTS.md")
    _add_metric("oot_48char_agents_md_bytes", "48ch OOT AGENTS.md Bytes", oot_agents_bytes, 24_000, "B", "hard platform cap")
    _add_metric("active_core_skills_words", "Active Core Skills Words", active_core_skills_words, 10_500, "w", f"{len(skill_files)} skills/*/SKILL.md")

    resolved_mem = memory_root.expanduser().resolve() if memory_root and memory_root.is_dir() else None
    if resolved_mem is not None:
        mem_agents = resolved_mem / "AGENTS.md"
        mem_agents_bytes = len(mem_agents.read_bytes()) if mem_agents.is_file() else 0
        mem_agents_words = len(mem_agents.read_text(encoding="utf-8", errors="replace").split()) if mem_agents.is_file() else 0
        _add_metric("memory_agents_md_bytes", "Memory AGENTS.md Bytes", mem_agents_bytes, 2_200, "B", f"{mem_agents_words} w (cap 180 w)")
        _add_metric("memory_agents_md_words", "Memory AGENTS.md Words", mem_agents_words, 180, "w")

        dp_cand = next(
            (p for p in (resolved_mem / "Profile" / "Decision_Profile.md", resolved_mem / "Standards_and_Specs" / "Decision_Profile.md") if p.is_file()),
            None,
        )
        dp_lines = len(dp_cand.read_text(encoding="utf-8", errors="replace").splitlines()) if dp_cand else 0
        _add_metric("decision_profile_lines", "Decision_Profile.md Lines", dp_lines, 60, "L", dp_cand.name if dp_cand else "missing")

        max_ll_lines = 0
        max_ll_proj = "none"
        max_page_bytes = 0
        max_t0 = 0
        max_t2 = 0
        max_t2_total = 0
        projects_dir = resolved_mem / "Projects"
        if projects_dir.is_dir():
            for p_dir in sorted(p for p in projects_dir.iterdir() if p.is_dir()):
                p_name = p_dir.name
                book_pages: list[Path] = []
                ll_v1 = p_dir / f"{p_name}_Lessons_Learned.md"
                if ll_v1.is_file():
                    book_pages.append(ll_v1)
                pages_dir = p_dir / "Pages"
                if pages_dir.is_dir():
                    book_pages.extend(sorted(pages_dir.glob(f"{p_name}_Lessons_Vol_*.md")))
                if not book_pages:
                    continue
                t0_c = 0
                t2_unscoped_c = 0
                t2_total_c = 0
                for page_f in book_pages:
                    raw_p = page_f.read_text(encoding="utf-8", errors="replace")
                    max_page_bytes = max(max_page_bytes, len(raw_p.encode("utf-8")))
                    lines = raw_p.splitlines()
                    if len(lines) >= max_ll_lines:
                        max_ll_lines = len(lines)
                        max_ll_proj = page_f.name
                    cur_tier: str | None = None
                    cur_scoped = False
                    for ln in [*lines, "### `LL-SENTINEL` [END]"]:
                        m_ll = re.match(r"^###\s+`?(?:LL|HOST)-[A-Z0-9-]+`?(?:\s*\[[^\]]+\])?\s*\[(TIER\d+)\]", ln) or re.match(r"^###\s+`?(?:LL|HOST)-[A-Z0-9-]+`?\s+\[(TIER\d+)\]", ln)
                        if m_ll:
                            if cur_tier == "TIER0":
                                t0_c += 1
                            elif cur_tier == "TIER2":
                                t2_total_c += 1
                                if not cur_scoped:
                                    t2_unscoped_c += 1
                            cur_tier = m_ll.group(1)
                            cur_scoped = False
                            continue
                        if cur_tier is not None and re.match(r"^#{1,3}\s+", ln):
                            if cur_tier == "TIER0":
                                t0_c += 1
                            elif cur_tier == "TIER2":
                                t2_total_c += 1
                                if not cur_scoped:
                                    t2_unscoped_c += 1
                            cur_tier = None
                            cur_scoped = False
                            continue
                        if cur_tier is not None:
                            m_scope = re.match(r"^\s*-\s*\*\*Scope:\*\*\s*(.+?)\s*$", ln)
                            if m_scope:
                                sval = m_scope.group(1).strip().strip("`").strip().lower()
                                if sval not in {"", "none", "unscoped", "global"}:
                                    cur_scoped = True
                max_t0 = max(max_t0, t0_c)
                max_t2 = max(max_t2, t2_unscoped_c)
                max_t2_total = max(max_t2_total, t2_total_c)
        _add_metric("max_lessons_learned_lines", "Max Active Book Page Lines", max_ll_lines, 420, "L", max_ll_proj)
        _add_metric("max_tier0_count", "Max Active TIER0 Lessons", max_t0, 3, "count")
        _add_metric("max_tier2_count", "Max Unscoped TIER2 Lessons", max_t2, 12, "count", f"total={max_t2_total}/30")
        _add_metric("max_tier2_total_count", "Max Total TIER2 Lessons", max_t2_total, 30, "count")

        prin_files: list[Path] = []
        prin_v1 = resolved_mem / "Principles" / "Engineering_Principles.md"
        if prin_v1.is_file():
            prin_files.append(prin_v1)
        prin_pages = resolved_mem / "Principles" / "Pages"
        if prin_pages.is_dir():
            prin_files.extend(sorted(prin_pages.glob("Engineering_Principles_Vol_*.md")))
        prin_active_c = 0
        for pf in prin_files:
            for pln in pf.read_text(encoding="utf-8", errors="replace").splitlines():
                if re.match(r"^###\s+`?PRIN-[A-Z0-9-]+`?\s+\[TIER[02]\]", pln):
                    prin_active_c += 1
        _add_metric("principles_active_count", "Active Principles (PRIN-*)", prin_active_c, 24, "count", f"{len(prin_files)} page(s)" if prin_files else "uninitialized")

    latency_probes_ms: dict[str, Any] = {}
    probe_cmds: list[tuple[str, list[str]]] = [
        ("verify_seal_ms", [sys.executable, str(root / "scripts" / "homunculus_paths.py"), "--homunculus-root", str(root), "--verify-seal", "--quiet"]),
        ("boundary_staged_ms", [sys.executable, str(root / "scripts" / "audit_data_boundary.py"), "--repo", str(root), "--staged"]),
    ]
    if resolved_mem is not None:
        sync_py = root / "skills" / "project-memory" / "scripts" / "sync_memory.py"
        if sync_py.is_file():
            probe_cmds.append(
                ("memory_audit_ms", [sys.executable, str(sync_py), "--memory-root", str(resolved_mem), "--audit"])
            )
        hyg_py = root / "skills" / "memory-hygiene" / "scripts" / "audit_memory_hygiene.py"
        if hyg_py.is_file():
            probe_cmds.append(
                ("memory_hygiene_ms", [sys.executable, str(hyg_py), "--memory-root", str(resolved_mem), "--check-commit"])
            )
    def _run_probe(item: tuple[str, list[str]]) -> tuple[str, float, int]:
        key, cmd = item
        t0 = time.perf_counter()
        proc = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True)
        return key, round((time.perf_counter() - t0) * 1000.0, 2), proc.returncode

    if len(probe_cmds) > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(probe_cmds)) as pool:
            probe_results = list(pool.map(_run_probe, probe_cmds))
    else:
        probe_results = [_run_probe(item) for item in probe_cmds]
    for key, dur_ms, rc in probe_results:
        latency_probes_ms[key] = dur_ms
        if rc != 0:
            latency_probes_ms[f"{key}_exit"] = rc

    warnings = [
        f"[{m['band']}] {m['id']}: {m['value']} {m['unit']} / {m['ceiling']} {m['unit']} ({m['utilization_pct']}%, headroom={m['headroom']})"
        for m in metrics
        if m["band"] in ("WATCH", "CRITICAL", "BREACH")
    ]
    if any(m["band"] == "BREACH" for m in metrics):
        status = "BREACH"
    elif warnings:
        status = "ADVISORY"
    else:
        status = "OK"

    return {
        "status": status,
        "homunculus_root": str(root),
        "memory_root": str(resolved_mem) if resolved_mem is not None else None,
        "zero_host_writes": True,
        "metrics": metrics,
        "latency_probes_ms": latency_probes_ms,
        "warnings": warnings,
    }


def print_telemetry_pulse(pulse: dict[str, Any]) -> None:
    """Format stateless telemetry pulse output as a scannable ceiling & latency table."""
    print(f"=== Homunculus Stateless Telemetry Pulse ({pulse['homunculus_root']}) | Status: {pulse['status']} ===")
    if pulse.get("memory_root"):
        print(f"Memory Root: {pulse['memory_root']} (read-only zero-write check)")
    print("Metric                           | Value      | Ceiling    | Util   | Headroom  | Band")
    print("---------------------------------+------------+------------+--------+-----------+---------")
    for m in pulse["metrics"]:
        val_s = f"{m['value']:,} {m['unit']}"
        ceil_s = f"{m['ceiling']:,} {m['unit']}"
        hr_s = f"{m['headroom']:+,} {m['unit']}"
        print(f"{m['label'][:32]:<32} | {val_s:>10} | {ceil_s:>10} | {m['utilization_pct']:>5.1f}% | {hr_s:>9} | {m['band']}")
    probes = pulse.get("latency_probes_ms", {})
    if probes:
        p_str = " | ".join(f"{k}={v}" for k, v in probes.items())
        print(f"\nCLI Micro-Latency Probes: {p_str}")
    if pulse.get("warnings"):
        print("\nEarly-Warning Flags (WATCH >=85% / CRITICAL >95% / BREACH >100%):")
        for w in pulse["warnings"]:
            print(f"  {w}")


def print_human_audit(report: dict[str, Any]) -> None:
    """Format Mode 2 audit report as scannable engineering telemetry."""
    print(f"=== Skill Architect Hygiene & Synergy Audit ({report['root']}) ===")
    print(
        f"Always-On Rules ({report['rules_scanned']}): {report['total_rule_words']}w (~{report['total_rule_est_tokens']} tok/turn) | "
        f"Skills & Add-Ons ({report['skills_scanned']}): {report['total_skill_words']}w (~{report['total_est_tokens']} tok) | "
        f"References: {report['total_ref_words']}w"
    )
    print(
        f"Load-Bearing Defects: {len(report['load_bearing_defects'])} | "
        f"Turn-Waste Hazards: {len(report['turn_waste_hazards'])} | "
        f"Rule-to-Rule Overlaps: {len(report['rule_to_rule_overlaps'])} | "
        f"Core-Rule Overlaps: {len(report['core_rule_overlaps'])} | "
        f"Cross-Skill Overlaps: {len(report['cross_skill_overlaps'])} | "
        f"Orphan Script Candidates: {len(report['orphan_candidates'])}"
    )

    print("\n--- 0. Always-On Global Rules Footprint (Loaded Every Turn — 100% Turn Tax) ---")
    for r in report["rule_summaries"]:
        print(
            f"  - {r['rule']:<26} | {r['lines']:>3}L / {r['words']:>4}w (~{r['est_tokens']:>4} tok/turn) | "
            f"trigger: {r['trigger']} | scripts_ref: {r['scripts_referenced']}"
        )

    print("\n--- 1. On-Demand Skill & Side-Loaded Add-On Footprint & Backbone Synergy Matrix ---")
    for s in report["skill_summaries"]:
        hooks = [k for k, v in s["synergy_hooks"].items() if v]
        hooks_str = ", ".join(hooks) if hooks else "standalone"
        print(
            f"  - {s['skill']:<26} [{s['tier']:<5}] | {s['lines']:>3}L / {s['words']:>4}w (~{s['est_tokens']:>4} tok) | "
            f"refs: {s['ref_files_count']} ({s['ref_words']:>4}w) | scripts: {s['scripts_count']} | synergy: [{hooks_str}]"
        )

    if report["load_bearing_defects"]:
        print("\n--- 2. [LOAD-BEARING DEFECTS] (Fix Required — Accuracy / Portability / Structural Integrity) ---")
        for item in report["load_bearing_defects"]:
            print(f"  [!] {item['code']} @ {item['location']}")
            print(f"      {item['summary']}")

    if report["turn_waste_hazards"]:
        print("\n--- 3. [TURN-WASTE HAZARDS] (High-Value Fix — Deferred Side-Effects / Anti-Bloat) ---")
        for item in report["turn_waste_hazards"]:
            print(f"  [~] {item['code']} @ {item['location']}")
            print(f"      {item['summary']}")

    if report["rule_to_rule_overlaps"]:
        print("\n--- 3B. Rule-to-Rule Overlap Triage (Highest Priority — 100% Turn Tax) ---")
        for item in report["rule_to_rule_overlaps"]:
            print(
                f"  * {item['category']} | {item['rule_a']} <-> {item['rule_b']} "
                f"({item['shared_3grams']} shared 3-grams, {item['token_jaccard_pct']}% vocab)"
            )
            print(f"    Rule A: {item['location_a']}")
            print(f"    Rule B: {item['location_b']}")
            print(f"    Note: {item['rationale']}")

    if report["core_rule_overlaps"]:
        print("\n--- 4. Core-Rule Overlap Triage (Advisory — Permission First) ---")
        for item in report["core_rule_overlaps"]:
            print(f"  * {item['category']} | {item['skill']} <-> {item['overlaps_rule']} ({item['shared_3grams']} shared 3-grams)")
            print(f"    Location: {item['location']}")
            print(f"    Note: {item['rationale']}")

    if report["cross_skill_overlaps"]:
        print("\n--- 5. Cross-Skill Duplication Triage (Advisory — Permission First) ---")
        for item in report["cross_skill_overlaps"]:
            print(
                f"  * {item['category']} | {item['skill_a']} <-> {item['skill_b']} "
                f"({item['shared_3grams']} shared 3-grams, {item['token_jaccard_pct']}% vocab overlap)"
            )
            print(f"    Skill A: {item['location_a']}")
            print(f"    Skill B: {item['location_b']}")
            print(f"    Note: {item['rationale']}")

    if report.get("core_engine_modified_files"):
        mod_list = ", ".join(report["core_engine_modified_files"][:6])
        more_cnt = max(0, len(report["core_engine_modified_files"]) - 6)
        suffix = f" (+{more_cnt} more)" if more_cnt else ""
        print(
            f"\n[CORE_ENGINE_MODIFIED_WARNING] {len(report['core_engine_modified_files'])} core file(s) modified "
            f"({mod_list}{suffix}) — verify Pre-Mutation Change Advisory Gate (Chesterton's Fence + Options/Repercussions) "
            "and <Project>_Lessons_Learned.md (Subsystem Rebuild & Invariant Matrix + LL entry) were reviewed/updated."
        )
    if report.get("unpreflighted_core_scripts"):
        for up_script in report["unpreflighted_core_scripts"]:
            print(
                f"  [!] [UNPREFLIGHTED_CORE_SCRIPT_EDIT] `{up_script}` modified without a preflight receipt in `.cache/preflight_state.json`. "
                f"Run `python3 scripts/homunculus_paths.py --map {os.path.basename(up_script)}` or `sync_memory.py --preflight {os.path.basename(up_script)}`."
            )

    if report["orphan_candidates"]:
        print("\n--- 6. Orphan Script Candidates (Confirm External Usage Before Touching) ---")
        for item in report["orphan_candidates"]:
            print(f"  [?] {item['location']}: {item['summary']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Deterministic Skill, Rule & Add-On Hygiene and Synergy Auditor")
    parser.add_argument("--audit", action="store_true", help="Run Mode 2 non-destructive hygiene audit (default)")
    parser.add_argument("--check-new", type=str, default=None, help="Run Mode 1 pre-creation overlap check for a proposed skill")
    parser.add_argument(
        "--telemetry-pulse",
        action="store_true",
        help="Run stateless zero-write ceiling headroom, memory governance & CLI latency pulse check",
    )
    parser.add_argument(
        "--memory-root",
        type=str,
        default=None,
        help="Optional <memory_root> override for --telemetry-pulse memory governance checks",
    )
    parser.add_argument("--target-skill", type=str, default=None, help="Filter audit to a single skill or add-on name")
    parser.add_argument(
        "--root",
        "--repo",
        "--repo-root",
        dest="root",
        type=str,
        default=None,
        help="Override Homunculus framework root directory",
    )
    parser.add_argument("--strict-structure", action="store_true", help="Exit 1 if any load-bearing structural/link/portability/accuracy defect is found")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve() if args.root else resolve_default_root()
    if hasattr(homunculus_paths, "enforce_kernel_seal"):
        homunculus_paths.enforce_kernel_seal(root)
    rules_dir = root / "rules"
    skills_dir = root / "skills"

    if args.telemetry_pulse:
        mem_root = _resolve_readonly_memory_root(root, args.memory_root)
        pulse = run_telemetry_pulse(root, rules_dir, skills_dir, memory_root=mem_root)
        if args.json:
            print(json.dumps(pulse, indent=2))
        else:
            print_telemetry_pulse(pulse)
        return 1 if pulse["status"] == "BREACH" else 0

    if args.check_new:
        res = run_check_new(root, rules_dir, skills_dir, args.check_new)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print("=== Skill Architect Pre-Creation Check ===")
            print(f"Query: {res['proposed_query']}")
            print(
                f"Recommendation: {res['recommendation']} "
                f"(Top Rule Coverage: {res['top_rule_coverage_pct']}% | Top Skill Score: {res['top_overlap_score_pct']}%)"
            )
            if res["overlapping_rules"]:
                print("\nOverlapping Always-On Global Rules (100% Turn Tax — Check First):")
                for rm in res["overlapping_rules"]:
                    print(
                        f"  - {rm['rule']} (body_coverage={rm['body_coverage_pct']}%, combined={rm['overlap_score_pct']}%): "
                        f"shared_stems={rm['shared_body_stems']}"
                    )
            if res["overlapping_skills"]:
                print("\nOverlapping On-Demand Skills / Side-Loaded Add-Ons:")
                for m in res["overlapping_skills"]:
                    print(
                        f"  - {m['skill']} [{m['tier']}] (combined={m['overlap_score_pct']}%, body_coverage={m['body_coverage_pct']}%): "
                        f"shared_triggers={m['shared_trigger_stems']}"
                    )
            print("\nMandatory Backbone Synergy Checklist:")
            for line in res["mandatory_synergy_checklist"]:
                print(f"  {line}")
        return 0

    report = run_audit(root, rules_dir, skills_dir, target_skill=args.target_skill)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_human_audit(report)

    if args.strict_structure and (report["load_bearing_defects"] or report["turn_waste_hazards"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
