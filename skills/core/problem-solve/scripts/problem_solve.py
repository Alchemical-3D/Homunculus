#!/usr/bin/env python3
"""Deterministic CLI companion for Homunculus `/problem-solve` (pure Python 3.10+ stdlib).

Provides:
- --context-seed: Load SUBSYSTEM-INVARIANTS, pinned TRAP/DEAD-END memories, and initialize
  a quarantined non-consumed workspace under <memory_root.parent>/problem_solve/<Project>/.
- --audit-diff: Fail-closed deterministic masking-pattern scanner with declared SHIM(...) support.
- --sandbox-eval: Parallel-by-default isolated CoW sandbox evaluation (0 live host mutations)
  via homunculus.sandbox.runner.run_dry_run.
- --verify: Stamp VRF-<12hex> receipt on a Decision Record via homunculus.claims.verify.
- --status / --set-phase: Compaction-safe run state inspection and updates for resume.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _bootstrap_homunculus_path() -> Path:
    """Resolve canonical Homunculus root across symlinks and installed plugin layouts."""
    script_path = Path(__file__).resolve()
    for parent in script_path.parents:
        if (parent / "homunculus" / "__init__.py").is_file():
            if str(parent) not in sys.path:
                sys.path.insert(0, str(parent))
            return parent
    return script_path.parent


HOMUNCULUS_ROOT = _bootstrap_homunculus_path()

from homunculus.claims.verify import verify_target  # noqa: E402
from homunculus.config import detect_vault_layout, resolve_configured_memory_root  # noqa: E402
from homunculus.fs_io import is_symlink_or_junction  # noqa: E402
from homunculus.proc_utils import run_git  # noqa: E402
from homunculus.sandbox.runner import run_dry_run, sandbox_status  # noqa: E402
from homunculus.text_utils import decode_file_text, parse_frontmatter_full, yaml_quote  # noqa: E402


_V2_ENTITY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def _parse_simple_frontmatter(text: str) -> dict[str, str]:
    """Flat lowercase YAML-frontmatter key:value extractor backed by `homunculus.text_utils`."""
    fields, _body, _line = parse_frontmatter_full(text)
    return {k.lower(): str(v) for k, v in fields.items()}


def _parse_yaml_files_field(raw_val: Any) -> list[str]:
    """Extract file paths from a flat-folded or inline-bracket YAML `files:` field."""
    s = str(raw_val or "").strip()
    if not s:
        return []
    if s.startswith("[") and s.endswith("]"):
        return [p.strip().strip("\"'") for p in s[1:-1].split(",") if p.strip()]
    items = re.findall(r'(?:^|\s)-\s+(?:"([^"]+)"|\'([^\']+)\'|([^\s]+))', s)
    return [a or b or c for a, b, c in items if (a or b or c)]


def _sanitize_v2_entity(raw_entity: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._-]+", "_", (raw_entity or "").strip()).strip("._-")
    if clean and _V2_ENTITY_RE.match(clean):
        return clean
    return "default"


VALID_PHASES: tuple[str, ...] = (
    "seed",
    "prove",
    "options",
    "sandbox",
    "crosscut",
    "harden",
    "apply",
    "harvest",
    "complete",
)

SHIM_MARKER_RE = re.compile(r"\bSHIM\([A-Za-z0-9._-]+\)\s*:\s*\S+")

# Test erosion is NEVER excusable by SHIM(...) — checked prior to SHIM bypass.
TEST_EROSION_RULE: tuple[str, str, re.Pattern[str]] = (
    "test_erosion",
    "Skipped, xfail-ed, or tautological test eroding verification coverage",
    re.compile(
        r"(?:@unittest\.skip\b|@pytest\.mark\.(?:skip|xfail)\b"
        r"|\bself\.skipTest\s*\(|\bpytest\.(?:skip|xfail)\s*\("
        r"|\b(?:it|test|describe)\.skip\s*\(|\bt\.Skip\s*\("
        r"|\bassert\s+True\b|\bself\.assertTrue\s*\(\s*True\s*\)"
        r"|\bself\.assertFalse\s*\(\s*False\s*\)"
        r"|\bexpect\s*\(\s*true\s*\)\.toBe\s*\(\s*true\s*\))"
    ),
)

# Secret leaks in candidate patches are NEVER excusable by SHIM(...) (Data Safety Pillar #2).
SECRET_LEAK_RULE: tuple[str, str, re.Pattern[str]] = (
    "secret_leak",
    "Potential hardcoded credential or private key embedded in diff",
    re.compile(
        r"(?:\bghp_[A-Za-z0-9]{30,}\b"
        r"|\bgithub_pat_[A-Za-z0-9_]{20,}\b"
        r"|\bsk-[A-Za-z0-9_-]{20,}\b"
        r"|\bAKIA[0-9A-Z]{16}\b"
        r"|\bAIza[0-9A-Za-z_-]{35}\b"
        r"|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)"
    ),
)

MASKING_RULES: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    (
        "suppression",
        "Linter/type/compiler suppression directive",
        re.compile(
            r"(?:#\s*(?:noqa|type:\s*ignore|pylint:\s*disable)\b"
            r"|//\s*(?:@ts-ignore|@ts-expect-error|eslint-disable|nolint)\b"
            r"|#\[allow\(|@SuppressWarnings\b|#pragma\s+warning\s+disable\b)",
            re.IGNORECASE,
        ),
    ),
    (
        "swallowing",
        "Broad exception swallowing or shell error suppression",
        re.compile(
            r"(?:\bexcept(?:\s+Exception(?:\s+as\s+\w+)?)?\s*:\s*(?:pass|\.\.\.)\b"
            r"|\bcatch\s*\([^)]*\)\s*\{\s*\}"
            r"|\|\|\s*(?:true|:(?:\s|$))"
            r"|2>/dev/null\s*\|\|"
            r"|\bset\s+\+e\b)",
        ),
    ),
    (
        "timing_hack",
        "Arbitrary sleep added to mask race or ordering defect",
        re.compile(r"\b(?:time\.sleep|asyncio\.sleep|Thread\.sleep)\s*\("),
    ),
)

_EXCEPT_HEADER_RE = re.compile(r"^(\s*)except(?:\s+(?:Exception|BaseException)(?:\s+as\s+\w+)?)?\s*:\s*(?:#.*)?$")
_SWALLOW_BODY_RE = re.compile(r"^(\s*)(?:pass|\.\.\.|return\s+None)\s*(?:#.*)?$")
_TEST_FILE_RE = re.compile(r"(?:^|/)(?:test_[^/]+\.py|[^/]+_test\.py|[^/]+\.(?:test|spec)\.[jt]sx?)$", re.IGNORECASE)
_ASSERT_LINE_RE = re.compile(r"(?:\bself\.assert[A-Z]\w*\s*\(|\bassert\s+\S|\bexpect\s*\()")
_SAFE_PROJECT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")

_IGNORED_HASH_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".cache", "node_modules"}


def _validate_project_name(project: str) -> str:
    """Reject path traversal or unsafe path characters in project names."""
    proj = (project or "").strip() or "General"
    if ".." in proj or "/" in proj or "\\" in proj or "\x00" in proj or not _SAFE_PROJECT_RE.match(proj):
        raise ValueError(
            f"INVALID_PROJECT_NAME: '{project}' contains disallowed path characters or traversal segments."
        )
    return proj


def _ensure_within(root: Path, target: Path) -> Path:
    r = root.expanduser().resolve()
    t = target.expanduser().resolve()
    try:
        t.relative_to(r)
    except ValueError as exc:
        raise ValueError(f"PATH_ESCAPE_BLOCKED: '{t}' escapes containment root '{r}'.") from exc
    return t


def _allocate_unique_file(dest_dir: Path, stem: str, suffix: str = ".md", *, content: str = "") -> Path:
    """Return a non-clobbering file path (reusing exact-content file, else suffixing _2, _3...)."""
    cand = dest_dir / f"{stem}{suffix}"
    if not cand.exists():
        return cand
    if content:
        try:
            if cand.read_text(encoding="utf-8", errors="replace") == content:
                return cand
        except OSError:
            pass
    idx = 2
    while True:
        alt = dest_dir / f"{stem}_{idx}{suffix}"
        if not alt.exists():
            return alt
        idx += 1


def _allocate_run_dir(parent_dir: Path, base_name: str) -> Path:
    """Allocate a run directory without clobbering an already-completed same-day run."""
    cand = parent_dir / base_name
    state_file = cand / "run_state.json"
    if not state_file.is_file():
        return cand
    try:
        st = json.loads(state_file.read_text(encoding="utf-8"))
        if st.get("phase") != "complete":
            return cand
    except (OSError, json.JSONDecodeError):
        return cand
    idx = 2
    while True:
        alt = parent_dir / f"{base_name}_{idx}"
        if not (alt / "run_state.json").is_file():
            return alt
        idx += 1


def _slugify(text: str, max_len: int = 48) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", text.strip()).strip("_").lower()
    if not cleaned:
        return "investigation"
    if len(cleaned) <= max_len:
        return cleaned
    clipped = cleaned[:max_len].rsplit("_", 1)[0]
    return clipped or cleaned[:max_len]


def _resolve_problem_solve_root(memory_root: Path | None, override: str | None = None) -> Path:
    if override:
        return Path(override).expanduser().resolve()
    if memory_root is not None:
        return (memory_root.expanduser().resolve().parent / "problem_solve").resolve()
    return (Path.cwd().resolve() / ".problem_solve_quarantine").resolve()


def _locate_project_hub(memory_root: Path | None, project: str) -> tuple[Path | None, str]:
    """Locate project hub metadata across v2 (`projects/<p>/_project.md`) and v1 (`Projects/<p>/<p>.md`)."""
    if memory_root is None or not project or project.lower() == "general":
        return None, "none"
    layout = detect_vault_layout(memory_root, project=project)
    if layout == "v2":
        v2_hub = memory_root / "projects" / project / "_project.md"
        if v2_hub.is_file() and not is_symlink_or_junction(v2_hub):
            return v2_hub, "v2"
    if layout == "v1":
        v1_hub = memory_root / "Projects" / project / f"{project}.md"
        if v1_hub.is_file() and not is_symlink_or_junction(v1_hub):
            return v1_hub, "v1"
    return None, layout


def _extract_subsystem_invariants(memory_root: Path | None, project: str) -> list[dict[str, str]]:
    if memory_root is None or not project or project.lower() == "general":
        return []

    rows: list[dict[str, str]] = []
    layout = detect_vault_layout(memory_root, project=project)

    # 1. Homunculus v2 vault: pinned notes under `projects/<project>/memories/*.md` (symlink-safe)
    v2_mem_dir = memory_root / "projects" / project / "memories"
    if layout == "v2" and v2_mem_dir.is_dir() and not is_symlink_or_junction(v2_mem_dir):
        v2_entries: list[tuple[int, dict[str, str]]] = []
        for md_path in sorted(v2_mem_dir.glob("*.md")):
            if is_symlink_or_junction(md_path):
                continue
            try:
                raw_text = decode_file_text(md_path.read_bytes())
            except OSError:
                continue
            fields, body, _line = parse_frontmatter_full(raw_text)
            if not fields:
                continue
            meta = {k.lower(): str(v) for k, v in fields.items()}
            if meta.get("status", "").lower() != "pinned":
                continue
            ntype = meta.get("type", "").lower()
            nid = meta.get("id", md_path.stem)
            title = meta.get("title", md_path.stem)
            files = _parse_yaml_files_field(fields.get("files"))
            summary = " ".join(ln.strip() for ln in body.splitlines() if ln.strip())[:240]
            subsystem = ", ".join(f"`{f}`" for f in files[:3]) if files else title
            must_keep = f"{title}: {summary}" if summary else title
            prio = 0 if ntype == "invariant" else 1
            v2_entries.append(
                (
                    prio,
                    {
                        "id": nid,
                        "type": ntype or "invariant",
                        "subsystem": subsystem,
                        "must_keep": must_keep,
                        "never_readd": "",
                    },
                )
            )
        v2_entries.sort(key=lambda item: (item[0], item[1]["id"]))
        rows.extend(item[1] for item in v2_entries)

    # 2. Legacy v1 vault: `<!-- SUBSYSTEM-INVARIANTS:START -->` table in `<Project>_Lessons_Learned.md`
    ll_path = memory_root / "Projects" / project / f"{project}_Lessons_Learned.md"
    if layout != "v2" and ll_path.is_file() and not is_symlink_or_junction(ll_path):
        text = ll_path.read_text(encoding="utf-8", errors="replace")
        start_tag = "<!-- SUBSYSTEM-INVARIANTS:START -->"
        end_tag = "<!-- SUBSYSTEM-INVARIANTS:END -->"
        if start_tag in text and end_tag in text:
            block = text.split(start_tag, 1)[1].split(end_tag, 1)[0]
            for raw_line in block.splitlines():
                line = raw_line.strip()
                if not line.startswith("|") or line.startswith("| :---") or line.startswith("|---"):
                    continue
                cells = [c.strip() for c in line.strip("|").split("|")]
                if len(cells) >= 3 and not cells[0].lower().startswith("subsystem"):
                    rows.append(
                        {
                            "subsystem": cells[0],
                            "must_keep": cells[1],
                            "never_readd": cells[2],
                        }
                    )
    return rows


def _git_status_summary(repo_dir: Path | None) -> dict[str, Any]:
    if repo_dir is None or not repo_dir.is_dir():
        return {"available": False, "dirty": False, "head_sha": "", "entries": []}
    rc_st, st_out = run_git(repo_dir, ["status", "--short"], timeout_s=10.0)
    if rc_st != 0:
        return {"available": False, "dirty": False, "head_sha": "", "entries": []}
    rc_h, head_out = run_git(repo_dir, ["rev-parse", "--short=12", "HEAD"], timeout_s=10.0)
    entries = [ln for ln in st_out.splitlines() if ln.strip()]
    return {
        "available": True,
        "dirty": bool(entries),
        "head_sha": head_out if rc_h == 0 else "",
        "entries": entries[:30],
    }


def _ensure_quarantine_readme(ps_root: Path) -> None:
    ps_root.mkdir(parents=True, exist_ok=True)
    readme = ps_root / "README.md"
    if not readme.exists():
        readme.write_text(
            "# Problem-Solve Quarantine Workspace (Non-Consumed)\n\n"
            "Exploratory root-cause investigations, candidate patches, sandbox receipts, and\n"
            "decision records live here outside `<memory_root>/` so unverified hypotheses and\n"
            "dead ends never pollute FTS5 memory recall. Harvest verified lessons explicitly\n"
            "via `homunculus_memory(action=\"remember\")`.\n",
            encoding="utf-8",
        )


def _write_json_private(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if os.name == "posix":
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass


def context_seed(
    *,
    project: str,
    problem: str,
    repo_dir: Path | None = None,
    memory_root: Path | None = None,
    ps_root_override: str | None = None,
    serial: bool = False,
) -> dict[str, Any]:
    mem_root = memory_root
    proj_name = _validate_project_name(project)
    entity = "default"
    compartment = "private"
    hub_meta: dict[str, Any] = {}
    hub_file, _vault_layout = _locate_project_hub(mem_root, proj_name)
    if hub_file is not None:
        try:
            hub_meta = _parse_simple_frontmatter(hub_file.read_text(encoding="utf-8"))
            entity = str(hub_meta.get("entity") or "default")
            compartment = str(hub_meta.get("compartment") or "private")
            if repo_dir is None:
                raw_rp = str(hub_meta.get("repo_path") or hub_meta.get("local_path") or "").strip()
                if raw_rp:
                    cand_rp = Path(raw_rp).expanduser()
                    if not cand_rp.is_absolute() and mem_root is not None:
                        cand_rp = (mem_root / cand_rp).resolve()
                    if cand_rp.is_dir():
                        repo_dir = cand_rp
        except OSError:
            hub_meta = {}
    recalled_traps: list[dict[str, Any]] = []

    invariants = _extract_subsystem_invariants(mem_root, proj_name)
    git_info = _git_status_summary(repo_dir)
    ps_root = _resolve_problem_solve_root(mem_root, ps_root_override)
    _ensure_quarantine_readme(ps_root)

    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    slug = _slugify(problem)
    proj_runs_dir = _ensure_within(ps_root, ps_root / proj_name)
    run_dir = _ensure_within(ps_root, _allocate_run_dir(proj_runs_dir, f"{date_str}_{slug}"))
    run_dir.mkdir(parents=True, exist_ok=True)

    ledger_path = run_dir / "ledger.md"
    if not ledger_path.exists():
        ledger_path.write_text(
            f"# Discovery Ledger — {proj_name} ({date_str}_{slug})\n\n"
            f"- **Problem:** {problem}\n"
            f"- **Entity / Compartment:** `{entity}` / `{compartment}`\n"
            f"- **Execution Mode:** `{'serial' if serial else 'parallel'}`\n\n"
            "## Entries\n",
            encoding="utf-8",
        )

    state_path = run_dir / "run_state.json"
    state = {
        "schema_version": "1.0",
        "project": proj_name,
        "entity": entity,
        "compartment": compartment,
        "problem": problem,
        "slug": f"{date_str}_{slug}",
        "phase": "prove",
        "execution_mode": "serial" if serial else "parallel",
        "repo_dir": str(repo_dir.resolve()) if repo_dir else "",
        "head_sha": git_info.get("head_sha", ""),
        "sandbox_backend": sandbox_status().get("backend", "isolated_copy"),
        "vrf_receipt": "",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    _write_json_private(state_path, state)

    return {
        "status": "ok",
        "project": proj_name,
        "entity": entity,
        "compartment": compartment,
        "execution_mode": state["execution_mode"],
        "run_dir": str(run_dir),
        "state_path": str(state_path),
        "ledger_path": str(ledger_path),
        "sandbox_backend": state["sandbox_backend"],
        "git": git_info,
        "invariants_count": len(invariants),
        "invariants": invariants,
        "recalled_count": len(recalled_traps),
        "recalled_memories": recalled_traps,
    }


def audit_diff_text(diff_text: str) -> dict[str, Any]:
    """Deterministically scan unified diff added/removed/context lines for masking & secret leaks."""
    current_file = "<unknown>"
    touched_files: list[str] = []
    hits: list[dict[str, Any]] = []
    declared_shims: list[dict[str, Any]] = []
    added_lines_scanned = 0
    pending_except: tuple[int, int] | None = None  # (indent_len, diff_line)
    test_assert_delta: dict[str, list[int]] = {}  # file -> [removed_asserts, added_asserts]

    for line_no, raw in enumerate(diff_text.splitlines(), start=1):
        if raw.startswith("+++ "):
            target = raw[4:].strip()
            if target.startswith("b/"):
                target = target[2:]
            current_file = target
            if target and target != "/dev/null" and target not in touched_files:
                touched_files.append(target)
            pending_except = None
            continue
        if raw.startswith("@@ "):
            pending_except = None
            continue
        if raw.startswith("-") and not raw.startswith("---"):
            removed = raw[1:]
            if _TEST_FILE_RE.search(current_file) and _ASSERT_LINE_RE.search(removed):
                counts = test_assert_delta.setdefault(current_file, [0, 0])
                counts[0] += 1
            # Keep pending_except alive across deleted lines inside an existing except block
            continue
        if raw.startswith(" "):
            ctx = raw[1:]
            m_ctx_exc = _EXCEPT_HEADER_RE.match(ctx)
            if m_ctx_exc:
                pending_except = (len(m_ctx_exc.group(1)), line_no)
            elif ctx.strip() and not ctx.strip().startswith("#"):
                pending_except = None
            continue
        if not raw.startswith("+") or raw.startswith("+++"):
            pending_except = None
            continue

        added = raw[1:]
        added_lines_scanned += 1
        if _TEST_FILE_RE.search(current_file) and _ASSERT_LINE_RE.search(added):
            counts = test_assert_delta.setdefault(current_file, [0, 0])
            counts[1] += 1

        # 0. Secret leaks are NEVER excusable by SHIM(...)
        sec_cat, sec_desc, sec_pat = SECRET_LEAK_RULE
        if sec_pat.search(added):
            hits.append(
                {
                    "category": sec_cat,
                    "description": sec_desc,
                    "file": current_file,
                    "diff_line": line_no,
                    "text": "<REDACTED_SECRET_MATCH>",
                }
            )
            pending_except = None
            continue

        # 1. Test erosion is NEVER excusable by SHIM(...)
        te_cat, te_desc, te_pat = TEST_EROSION_RULE
        if te_pat.search(added):
            hits.append(
                {
                    "category": te_cat,
                    "description": te_desc,
                    "file": current_file,
                    "diff_line": line_no,
                    "text": added.strip()[:160],
                }
            )
            pending_except = None
            continue

        # 2. Declared SHIM(...) bypass for external workarounds only
        if SHIM_MARKER_RE.search(added):
            declared_shims.append(
                {"file": current_file, "diff_line": line_no, "text": added.strip()[:160]}
            )
            pending_except = None
            continue

        # 3. Multi-line except: / pass|...|return None swallowing detection (including context except:)
        if pending_except is not None:
            exc_indent, exc_line = pending_except
            stripped = added.strip()
            if not stripped or stripped.startswith("#"):
                continue
            m_body = _SWALLOW_BODY_RE.match(added)
            if m_body and len(m_body.group(1)) > exc_indent:
                hits.append(
                    {
                        "category": "swallowing",
                        "description": "Multi-line broad exception swallowing (pass/.../return None)",
                        "file": current_file,
                        "diff_line": line_no,
                        "text": f"L{exc_line} -> {stripped[:140]}",
                    }
                )
                pending_except = None
                continue
            pending_except = None

        m_exc = _EXCEPT_HEADER_RE.match(added)
        if m_exc:
            pending_except = (len(m_exc.group(1)), line_no)
            continue

        # 4. Single-line masking rules
        for category, desc, pattern in MASKING_RULES:
            if pattern.search(added):
                hits.append(
                    {
                        "category": category,
                        "description": desc,
                        "file": current_file,
                        "diff_line": line_no,
                        "text": added.strip()[:160],
                    }
                )
                break

    # 5. Net assertion deletion in test files (test erosion by deletion)
    for tfile, (rem_cnt, add_cnt) in test_assert_delta.items():
        if rem_cnt > add_cnt:
            hits.append(
                {
                    "category": "test_erosion_deletion",
                    "description": f"Net assertion deletion in test file ({rem_cnt} removed vs {add_cnt} added)",
                    "file": tfile,
                    "diff_line": 0,
                    "text": f"-{rem_cnt}/+{add_cnt} assertions",
                }
            )

    test_files = [f for f in touched_files if _TEST_FILE_RE.search(f)]
    prod_files = [f for f in touched_files if f not in test_files]
    test_only = bool(touched_files) and len(prod_files) == 0 and len(test_files) > 0
    clean = len(hits) == 0
    return {
        "status": "clean" if clean else "MASKING_DETECTED",
        "exit_code": 0 if clean else 1,
        "added_lines_scanned": added_lines_scanned,
        "touched_files": touched_files,
        "prod_files_count": len(prod_files),
        "test_files_count": len(test_files),
        "test_only_patch_warning": test_only,
        "masking_hits_count": len(hits),
        "masking_hits": hits,
        "declared_shims_count": len(declared_shims),
        "declared_shims": declared_shims,
    }


def _hash_tree(root: Path) -> str:
    h = hashlib.sha256()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in _IGNORED_HASH_DIRS)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if fpath.is_symlink():
                continue
            rel = fpath.relative_to(root).as_posix()
            try:
                data = fpath.read_bytes()
            except OSError:
                continue
            h.update(rel.encode("utf-8"))
            h.update(b"\0")
            h.update(hashlib.sha256(data).digest())
            h.update(b"\n")
    return h.hexdigest()


def _host_state_digest(root: Path) -> str:
    """Fast cryptographic host-mutation digest (git-aware when available, full tree fallback)."""
    if (root / ".git").exists():
        try:
            st = subprocess.run(
                ["git", "-C", str(root), "status", "--porcelain=v1", "-uall"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=15,
                check=False,
            )
            diff_wt = subprocess.run(
                ["git", "-C", str(root), "diff"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=15,
                check=False,
            )
            diff_idx = subprocess.run(
                ["git", "-C", str(root), "diff", "--cached"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=15,
                check=False,
            )
            untracked = subprocess.run(
                ["git", "-C", str(root), "ls-files", "--others", "--exclude-standard", "-z"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=15,
                check=False,
            )
            if st.returncode == 0 and diff_wt.returncode == 0 and diff_idx.returncode == 0 and untracked.returncode == 0:
                h = hashlib.sha256()
                h.update(st.stdout)
                h.update(b"\0WT\0")
                h.update(diff_wt.stdout)
                h.update(b"\0IDX\0")
                h.update(diff_idx.stdout)
                h.update(b"\0UNTRACKED\0")
                for raw_rel in sorted(p for p in untracked.stdout.split(b"\0") if p):
                    rel_str = raw_rel.decode("utf-8", errors="replace")
                    fpath = root / rel_str
                    if fpath.is_file() and not fpath.is_symlink():
                        try:
                            data = fpath.read_bytes()
                        except OSError:
                            continue
                        h.update(raw_rel)
                        h.update(b"\0")
                        h.update(hashlib.sha256(data).digest())
                return h.hexdigest()
        except (OSError, subprocess.SubprocessError):
            pass
    return _hash_tree(root)


def _copy_repo_for_candidate(src_repo: Path, dst_dir: Path) -> None:
    """Stage candidate repo using OS-native CoW reflinks when supported, else copytree."""
    dst_dir.parent.mkdir(parents=True, exist_ok=True)
    if sys.platform.startswith("linux") and shutil.which("cp"):
        try:
            proc = subprocess.run(
                ["cp", "-a", "--reflink=auto", "--", str(src_repo), str(dst_dir)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=60,
                check=False,
            )
            if proc.returncode == 0 and dst_dir.is_dir():
                return
            if dst_dir.exists():
                shutil.rmtree(dst_dir, ignore_errors=True)
        except (OSError, subprocess.SubprocessError):
            if dst_dir.exists():
                shutil.rmtree(dst_dir, ignore_errors=True)
    elif sys.platform == "darwin" and shutil.which("cp"):
        try:
            proc = subprocess.run(
                ["cp", "-cR", "--", str(src_repo), str(dst_dir)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=60,
                check=False,
            )
            if proc.returncode == 0 and dst_dir.is_dir():
                return
            if dst_dir.exists():
                shutil.rmtree(dst_dir, ignore_errors=True)
        except (OSError, subprocess.SubprocessError):
            if dst_dir.exists():
                shutil.rmtree(dst_dir, ignore_errors=True)

    _ephemeral = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox"}

    def _ignore(directory: str, entries: list[str]) -> set[str]:
        return {e for e in entries if e in _ephemeral}

    shutil.copytree(src_repo, dst_dir, symlinks=True, ignore=_ignore)


def _eval_single_candidate(
    label: str,
    patch_spec: str,
    repo_dir: Path,
    command: list[str],
    timeout_s: int,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    masking_report: dict[str, Any] = {
        "status": "clean",
        "exit_code": 0,
        "added_lines_scanned": 0,
        "masking_hits_count": 0,
        "masking_hits": [],
        "declared_shims_count": 0,
        "declared_shims": [],
    }
    # Zero-copy fastpath for BASE: homunculus_sandbox already isolates repo_dir with 0 host mutations.
    if patch_spec.upper() == "BASE":
        sbx = run_dry_run(repo_dir, command, timeout_s=timeout_s)
        elapsed_s = round(time.perf_counter() - t0, 3)
        sbx_ok = sbx.get("exit_code") == 0
        return {
            "label": label,
            "status": "pass" if sbx_ok else "failed",
            "exit_code": 0 if sbx_ok else (sbx.get("exit_code") or 1),
            "regression_alert": not sbx_ok,
            "test_only_patch_warning": False,
            "touched_files": [],
            "receipt": sbx.get("receipt", ""),
            "masking": masking_report,
            "elapsed_s": elapsed_s,
            "output_tail": str(sbx.get("output") or "")[-1200:],
            "stderr_tail": str(sbx.get("stderr") or "")[-1200:],
        }

    with tempfile.TemporaryDirectory(prefix=f"homunculus_ps_{_slugify(label, 16)}_") as tmp:
        stage_repo = Path(tmp) / "repo"
        _copy_repo_for_candidate(repo_dir, stage_repo)

        patch_path = Path(patch_spec).expanduser().resolve()
        if not patch_path.is_file():
            return {
                "label": label,
                "status": "patch_missing",
                "exit_code": 2,
                "patch": str(patch_path),
                "elapsed_s": round(time.perf_counter() - t0, 3),
            }
        patch_text = patch_path.read_text(encoding="utf-8", errors="replace")
        masking_report = audit_diff_text(patch_text)
        apply_proc = subprocess.run(
            ["git", "-C", str(stage_repo), "apply", "--whitespace=nowarn", "--", str(patch_path)],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if apply_proc.returncode != 0:
            return {
                "label": label,
                "status": "patch_apply_failed",
                "exit_code": apply_proc.returncode,
                "patch": str(patch_path),
                "test_only_patch_warning": bool(masking_report.get("test_only_patch_warning")),
                "touched_files": masking_report.get("touched_files", []),
                "masking": masking_report,
                "stderr": apply_proc.stderr.strip()[-1000:],
                "elapsed_s": round(time.perf_counter() - t0, 3),
            }

        sbx = run_dry_run(stage_repo, command, timeout_s=timeout_s)
        elapsed_s = round(time.perf_counter() - t0, 3)
        sbx_ok = sbx.get("exit_code") == 0
        masking_ok = masking_report.get("exit_code") == 0
        overall = "pass" if (sbx_ok and masking_ok) else ("masking_blocked" if not masking_ok else "failed")
        return {
            "label": label,
            "status": overall,
            "exit_code": 0 if overall == "pass" else (sbx.get("exit_code") or 1),
            "regression_alert": not sbx_ok,
            "test_only_patch_warning": bool(masking_report.get("test_only_patch_warning")),
            "touched_files": masking_report.get("touched_files", []),
            "receipt": sbx.get("receipt", ""),
            "masking": masking_report,
            "elapsed_s": elapsed_s,
            "output_tail": str(sbx.get("output") or "")[-1200:],
            "stderr_tail": str(sbx.get("stderr") or "")[-1200:],
        }


def sandbox_eval(
    *,
    repo_dir: Path,
    candidates: list[tuple[str, str]],
    command: list[str],
    run_dir: Path | None = None,
    serial: bool = False,
    timeout_s: int = 120,
) -> dict[str, Any]:
    repo = repo_dir.expanduser().resolve()
    if not repo.is_dir():
        return {"status": "error", "exit_code": 2, "error": f"Repo directory not found: {repo}"}
    if not candidates:
        candidates = [("BASE", "BASE")]

    # Fail closed on duplicate candidate labels (case-insensitive)
    seen_labels: set[str] = set()
    dup_labels: list[str] = []
    for lbl, _ in candidates:
        low = lbl.lower()
        if low in seen_labels:
            dup_labels.append(lbl)
        seen_labels.add(low)
    if dup_labels:
        return {
            "status": "error",
            "exit_code": 2,
            "error": f"Duplicate --candidate label(s): {', '.join(dup_labels)}",
        }

    pre_hash = _host_state_digest(repo)
    results: list[dict[str, Any]] = []
    mode = "serial" if (serial or len(candidates) <= 1) else "parallel"

    if mode == "serial":
        for label, patch_spec in candidates:
            results.append(_eval_single_candidate(label, patch_spec, repo, command, timeout_s))
    else:
        max_workers = min(4, len(candidates))
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            futs = [
                (label, pool.submit(_eval_single_candidate, label, patch_spec, repo, command, timeout_s))
                for label, patch_spec in candidates
            ]
            for label, fut in futs:
                try:
                    results.append(fut.result())
                except Exception as exc:
                    results.append(
                        {
                            "label": label,
                            "status": "worker_error",
                            "exit_code": 1,
                            "regression_alert": True,
                            "error": f"{type(exc).__name__}: {exc}",
                        }
                    )

    post_hash = _host_state_digest(repo)
    host_mutations = 0 if pre_hash == post_hash else 1
    git_st = _git_status_summary(repo)
    base_res = next((r for r in results if str(r.get("label", "")).upper() == "BASE"), None)
    non_base = [r for r in results if str(r.get("label", "")).upper() != "BASE"]
    base_already_passed_warning = bool(base_res is not None and base_res.get("status") == "pass" and non_base)
    repro_verified = bool(base_res is not None and base_res.get("status") == "failed")
    winning_candidates = [
        r["label"]
        for r in non_base
        if r.get("status") == "pass" and not r.get("test_only_patch_warning")
    ]
    any_regression = any(
        bool(r.get("regression_alert")) for r in (non_base if non_base else results)
    )
    if host_mutations:
        overall_status, exit_code = "HOST_MUTATION_BREACH", 1
    elif base_res is not None and non_base:
        # When BASE is included alongside candidate patches, BASE failing proves the repro!
        all_non_base_pass = all(r.get("status") == "pass" for r in non_base)
        if repro_verified and all_non_base_pass and winning_candidates:
            overall_status, exit_code = "ok", 0
        elif repro_verified and winning_candidates:
            overall_status, exit_code = "winners_found", 0
        else:
            overall_status, exit_code = "partial_or_failed", 1
    else:
        all_pass = all(r.get("status") == "pass" for r in results)
        overall_status, exit_code = ("ok", 0) if all_pass else ("partial_or_failed", 1)

    payload = {
        "status": overall_status,
        "exit_code": exit_code,
        "execution_mode": mode,
        "live_host_mutations": host_mutations,
        "dirty_repo_warning": bool(git_st.get("dirty")),
        "base_already_passed_warning": base_already_passed_warning,
        "repro_verified": repro_verified,
        "winning_candidates": winning_candidates,
        "any_regression_alert": any_regression,
        "repo_dir": str(repo),
        "command": command,
        "candidates": results,
    }
    if run_dir is not None:
        _write_json_private(run_dir.expanduser().resolve() / "sandbox_matrix.json", payload)
    return payload


def verify_decision_record(
    target_path: Path,
    sources: list[str],
    *,
    repo_root: Path | None = None,
    entity: str = "",
    run_dir: Path | None = None,
    publish_memory_root: Path | None = None,
    project: str = "",
    slug: str = "",
) -> dict[str, Any]:
    tgt = target_path.expanduser().resolve()
    rep = verify_target(tgt, sources, repo_root=repo_root, entity=entity)
    if rep.get("status") == "ok" and rep.get("receipt"):
        receipt = str(rep["receipt"])
        text = tgt.read_text(encoding="utf-8", errors="replace")
        if re.search(r"^vrf_receipt:\s*.*$", text, flags=re.MULTILINE):
            new_text = re.sub(
                r"^vrf_receipt:\s*.*$",
                f'vrf_receipt: "{receipt}"',
                text,
                count=1,
                flags=re.MULTILINE,
            )
            if new_text != text:
                tgt.write_text(new_text, encoding="utf-8")
                text = new_text
                # Refresh target_sha256 in the VRF receipt registry so post-stamp
                # staleness audits verify the exact stamped file bytes (0 STALE_TARGET).
                rep_stamped = verify_target(tgt, sources, repo_root=repo_root, entity=entity)
                if rep_stamped.get("status") != "ok" or str(rep_stamped.get("receipt") or "") != receipt:
                    return rep_stamped
                rep = rep_stamped

        published_path = ""
        if publish_memory_root is not None:
            mem_root = publish_memory_root.expanduser().resolve()
            proj_name = _validate_project_name(project)
            meta = _parse_simple_frontmatter(text)
            rec_entity = (meta.get("entity") or entity or "").strip()

            # Cross-entity containment check against optional project hub frontmatter (v2 `_project.md` or v1 `<Project>.md`)
            hub_file, hub_layout = _locate_project_hub(mem_root, proj_name)
            hub_meta: dict[str, str] = {}
            hub_entity = ""
            if hub_file is not None:
                try:
                    hub_meta = _parse_simple_frontmatter(hub_file.read_text(encoding="utf-8"))
                    hub_entity = hub_meta.get("entity", "")
                except OSError:
                    hub_entity = ""
            if proj_name.lower() != "general":
                if hub_entity and rec_entity and rec_entity != hub_entity:
                    return {
                        **rep,
                        "status": "CROSS_ENTITY_GRADUATION_BLOCKED",
                        "exit_code": 1,
                        "error": (
                            f"CROSS_ENTITY_GRADUATION_BLOCKED: Decision entity '{rec_entity}' does not match "
                            f"project '{proj_name}' owning entity '{hub_entity}'."
                        ),
                    }
                if hub_entity and entity and entity.strip() != hub_entity:
                    return {
                        **rep,
                        "status": "CROSS_ENTITY_GRADUATION_BLOCKED",
                        "exit_code": 1,
                        "error": (
                            f"CROSS_ENTITY_GRADUATION_BLOCKED: Requested entity '{entity}' does not match "
                            f"project '{proj_name}' owning entity '{hub_entity}'."
                        ),
                    }

            vault_layout = detect_vault_layout(mem_root, project=proj_name if proj_name.lower() != "general" else None)
            is_v2_vault = hub_layout == "v2" or vault_layout == "v2"

            date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            file_slug = _slugify(slug or tgt.stem)
            if not re.match(r"^\d{4}-\d{2}-\d{2}_", file_slug):
                file_slug = f"{date_str}_{file_slug}"

            publish_text = text
            if is_v2_vault:
                if proj_name.lower() == "general":
                    dest_dir = _ensure_within(mem_root, mem_root / "global")
                    v2_entity = "shared"
                    v2_compartment = "private"
                else:
                    dest_dir = _ensure_within(mem_root, mem_root / "projects" / proj_name / "memories")
                    v2_entity = _sanitize_v2_entity(hub_entity or rec_entity or "default")
                    v2_compartment = (
                        hub_meta.get("compartment")
                        or meta.get("compartment")
                        or "private"
                    ).strip().lower()
                    if v2_compartment not in ("private", "public", "cleanroom"):
                        v2_compartment = "private"

                # Strip source frontmatter and wrap in schema-valid v2 atomic memory note frontmatter
                _parsed_fm, raw_body, _body_line = parse_frontmatter_full(text)
                body_text = raw_body.strip() if _parsed_fm else text.strip()
                title_val = meta.get("title", "").strip()
                if not title_val:
                    for bln in body_text.splitlines():
                        s_bln = bln.strip()
                        if s_bln.startswith("#"):
                            title_val = re.sub(r"^#+\s*", "", s_bln).replace("`", "").strip()
                            break
                if not title_val:
                    title_val = f"Problem-Solve Decision: {slug or tgt.stem}"
                if receipt and receipt not in body_text:
                    body_text = f"{body_text}\n\nVerification Receipt: `{receipt}`"
                now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                id_seed = f"{proj_name}|{title_val}|{receipt}|{body_text}"
                note_id = f"MEM-{hashlib.sha256(id_seed.encode('utf-8')).hexdigest()[:8]}"
                safe_title = yaml_quote(title_val)
                publish_text = (
                    "---\n"
                    f"id: {note_id}\n"
                    f'title: "{safe_title}"\n'
                    "type: decision\n"
                    "status: active\n"
                    f"entity: {v2_entity}\n"
                    f"compartment: {v2_compartment}\n"
                    "files: []\n"
                    "tags:\n"
                    '  - "problem-solve"\n'
                    '  - "decision"\n'
                    "supersedes: null\n"
                    "superseded_by: null\n"
                    f'created: "{now_iso}"\n'
                    f'updated: "{now_iso}"\n'
                    "---\n\n"
                    f"{body_text}\n"
                )
            elif proj_name.lower() == "general":
                dest_dir = _ensure_within(mem_root, mem_root / "Decisions" / "General")
            else:
                dest_dir = _ensure_within(mem_root, mem_root / "Projects" / proj_name / "Decisions")
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest_file = _ensure_within(dest_dir, _allocate_unique_file(dest_dir, file_slug, ".md", content=publish_text))
            dest_file.write_text(publish_text, encoding="utf-8")

            published_path = str(dest_file)
            rep["published_path"] = published_path

        if run_dir is not None:
            state_path = run_dir.expanduser().resolve() / "run_state.json"
            if state_path.is_file():
                try:
                    state = json.loads(state_path.read_text(encoding="utf-8"))
                    state["vrf_receipt"] = receipt
                    state["phase"] = "complete" if published_path else "harvest"
                    if published_path:
                        state["published_decision_path"] = published_path
                    state["updated_at"] = datetime.now(timezone.utc).isoformat()
                    _write_json_private(state_path, state)
                except (OSError, json.JSONDecodeError):
                    pass
    return rep


def _parse_candidate_arg(raw: str) -> tuple[str, str]:
    if "=" not in raw:
        raise ValueError(f"Invalid --candidate '{raw}'; expected LABEL=PATCH_PATH or LABEL=BASE")
    label, spec = raw.split("=", 1)
    label = label.strip()
    spec = spec.strip()
    if not label or not spec:
        raise ValueError(f"Invalid --candidate '{raw}'; empty label or patch spec")
    return label, spec


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="problem_solve.py",
        description="Deterministic CLI companion for Homunculus /problem-solve.",
    )
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--context-seed", action="store_true", help="Seed invariants, traps, and quarantined run dir")
    mode.add_argument("--audit-diff", action="store_true", help="Run deterministic masking-pattern audit on a diff")
    mode.add_argument("--sandbox-eval", action="store_true", help="Evaluate candidate patches in isolated CoW sandboxes")
    mode.add_argument("--verify", metavar="DECISION_MD", help="Verify Decision Record via homunculus_verify and stamp VRF")
    mode.add_argument("--status", action="store_true", help="Read run_state.json from --run-dir")
    mode.add_argument("--set-phase", choices=VALID_PHASES, help="Update phase in run_state.json inside --run-dir")

    p.add_argument("--project", default="General", help="Project name for memory lookup and run folder")
    p.add_argument("--problem", default="", help="Short problem description")
    p.add_argument("--repo", default="", help="Target repository directory")
    p.add_argument("--memory-root", default="", help="Explicit <memory_root> override")
    p.add_argument("--ps-root", default="", help="Explicit problem_solve quarantine root override")
    p.add_argument("--run-dir", default="", help="Quarantined problem_solve run directory")
    p.add_argument("--diff-file", default="", help="Unified diff file path for --audit-diff")
    p.add_argument("--candidate", action="append", default=[], help="Candidate spec LABEL=PATCH_PATH or LABEL=BASE")
    p.add_argument("--serial", action="store_true", help="Run candidate sandboxes sequentially instead of parallel")
    p.add_argument("--timeout", type=int, default=120, help="Per-sandbox command timeout in seconds")
    p.add_argument("--sources", nargs="*", default=[], help="Authoritative source files for --verify")
    p.add_argument("--entity", default="", help="Entity scope for --verify")
    p.add_argument(
        "--publish-to-memory",
        action="store_true",
        help="On verified --verify pass, graduate Decision Record into v2 projects/<Project>/memories/ (or v1 Projects/<Project>/Decisions/)",
    )
    p.add_argument("--slug", default="", help="Optional clean filename slug for --publish-to-memory")
    p.add_argument("--json", action="store_true", help="Emit JSON output (always JSON for machine parsing)")
    p.add_argument("--cmd", nargs=argparse.REMAINDER, help="Command to execute inside each sandbox (after --cmd)")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.context_seed:
        repo_arg = Path(args.repo) if args.repo else None
        mem_arg: Path | None = None
        if args.memory_root:
            mem_arg = Path(args.memory_root)
        else:
            cand_mem = resolve_configured_memory_root(
                runtime_root=HOMUNCULUS_ROOT,
                start_dir=repo_arg,
            )
            if cand_mem is not None and not is_symlink_or_junction(cand_mem) and cand_mem.is_dir():
                mem_arg = cand_mem
        try:
            res = context_seed(
                project=args.project,
                problem=args.problem,
                repo_dir=repo_arg,
                memory_root=mem_arg,
                ps_root_override=args.ps_root or None,
                serial=args.serial,
            )
        except ValueError as exc:
            print(json.dumps({"status": "error", "error": str(exc)}))
            return 2
        print(json.dumps(res, indent=2))
        return 0

    if args.audit_diff:
        if args.diff_file:
            diff_path = Path(args.diff_file).expanduser().resolve()
            if not diff_path.is_file():
                print(json.dumps({"status": "error", "error": f"Diff file not found: {diff_path}"}))
                return 2
            diff_text = diff_path.read_text(encoding="utf-8", errors="replace")
        elif args.repo:
            proc = subprocess.run(
                ["git", "-C", str(Path(args.repo).expanduser().resolve()), "diff"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
            diff_text = proc.stdout
        else:
            diff_text = sys.stdin.read()
        res = audit_diff_text(diff_text)
        print(json.dumps(res, indent=2))
        return int(res["exit_code"])

    if args.sandbox_eval:
        if not args.repo:
            print(json.dumps({"status": "error", "error": "--repo is required for --sandbox-eval"}))
            return 2
        cmd = list(args.cmd or [])
        if cmd and cmd[0] == "--":
            cmd = cmd[1:]
        if not cmd:
            print(json.dumps({"status": "error", "error": "--cmd <command...> is required for --sandbox-eval"}))
            return 2
        try:
            cands = [_parse_candidate_arg(c) for c in args.candidate]
        except ValueError as exc:
            print(json.dumps({"status": "error", "error": str(exc)}))
            return 2
        res = sandbox_eval(
            repo_dir=Path(args.repo),
            candidates=cands,
            command=cmd,
            run_dir=Path(args.run_dir) if args.run_dir else None,
            serial=args.serial,
            timeout_s=args.timeout,
        )
        print(json.dumps(res, indent=2))
        return int(res["exit_code"])

    if args.verify:
        pub_root = None
        if args.publish_to_memory:
            pub_root = Path(args.memory_root) if args.memory_root else None
            if pub_root is None:
                print(json.dumps({"status": "error", "error": "--publish-to-memory requires an explicit --memory-root"}))
                return 2
        try:
            res = verify_decision_record(
                Path(args.verify),
                list(args.sources or []),
                repo_root=Path(args.repo) if args.repo else None,
                entity=args.entity,
                run_dir=Path(args.run_dir) if args.run_dir else None,
                publish_memory_root=pub_root,
                project=args.project,
                slug=args.slug,
            )
        except ValueError as exc:
            print(json.dumps({"status": "error", "error": str(exc)}))
            return 2
        print(json.dumps(res, indent=2))
        return int(res.get("exit_code", 1))

    if args.status or args.set_phase:
        if not args.run_dir:
            print(json.dumps({"status": "error", "error": "--run-dir is required"}))
            return 2
        state_path = Path(args.run_dir).expanduser().resolve() / "run_state.json"
        if not state_path.is_file():
            print(json.dumps({"status": "error", "error": f"run_state.json not found in {args.run_dir}"}))
            return 2
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if args.set_phase:
            state["phase"] = args.set_phase
            state["updated_at"] = datetime.now(timezone.utc).isoformat()
            _write_json_private(state_path, state)
        print(json.dumps(state, indent=2))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
