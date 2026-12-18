"""Permanent AST & runtime architectural invariants for Homunculus.

Locks all post-rework structural and hard-ceiling guarantees:
- Strictly acyclic import DAG across `homunculus/` (0 cycles)
- Zero `sys.modules[...]` mutation hacks and zero `load_engine_module` indirection
- Zero cross-module private `_*` production imports across `homunculus/`
- Zero dead top-level imports and zero undefined symbol references across `homunculus/`, `scripts/`, `skills/`
- Recursive pure Python 3.10+ stdlib lock across `homunculus/`, `scripts/`, `skills/`
- Zero missing `stdin=DEVNULL` or `timeout=` on production `subprocess.run` calls
- Runtime subprocess proof that `homunculus/hook_fastpath.py` loads 0 forbidden heavy modules
  on `PreToolUse` (allow/block), Antigravity `SessionStart` defer, and warm `PreInvocation`
- Soft-advisory LOC policy: zero hard Python line-count ceiling assertions in `tests/`
- Phase 3 single-sync `kickstart(..., preflight_file=...)` invariant
"""

from __future__ import annotations

import ast
import builtins
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from tests._test_compat import REPO_ROOT, make_temp_vault, run_python_isolated

_PROD_DIRS = ("homunculus", "scripts", "skills")
_OPTIONAL_LAZY_MODS = frozenset({"PIL", "numpy", "winreg", "fcntl", "msvcrt", "pwd"})
_FORBIDDEN_HOOK_FASTPATH_MODULES: tuple[str, ...] = (
    "sqlite3",
    "ast",
    "urllib",
    "zipfile",
    "xml",
    "difflib",
    "subprocess",
    "homunculus.claims",
    "homunculus.safety",
    "homunculus.sandbox",
    "homunculus.memory",
)


def _iter_prod_py_files() -> list[Path]:
    files: list[Path] = []
    for sub in _PROD_DIRS:
        base = REPO_ROOT / sub
        if base.is_dir():
            files.extend(sorted(p for p in base.rglob("*.py") if "__pycache__" not in p.parts))
    return files


def _module_name_for(path: Path) -> str:
    rel = path.relative_to(REPO_ROOT).with_suffix("")
    parts = list(rel.parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


class TestArchitectureInvariants(unittest.TestCase):
    def test_acyclic_import_graph_zero_cycles(self) -> None:
        """Top-level imports across `homunculus/` must form a strictly acyclic DAG (0 cycles)."""
        pkg_files = sorted(
            p for p in (REPO_ROOT / "homunculus").rglob("*.py") if "__pycache__" not in p.parts
        )
        known_mods = {_module_name_for(p) for p in pkg_files}
        graph: dict[str, set[str]] = {m: set() for m in known_mods}

        for fp in pkg_files:
            mod = _module_name_for(fp)
            tree = ast.parse(fp.read_text(encoding="utf-8"), filename=str(fp))
            for node in tree.body:
                # Skip TYPE_CHECKING-only imports
                if isinstance(node, ast.If):
                    if isinstance(node.test, ast.Name) and node.test.id == "TYPE_CHECKING":
                        continue
                for sub in ast.walk(node):
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        continue
                    if isinstance(sub, ast.Import):
                        for alias in sub.names:
                            if alias.name in known_mods and alias.name != mod:
                                graph[mod].add(alias.name)
                    elif isinstance(sub, ast.ImportFrom) and sub.module and sub.level == 0:
                        if sub.module in known_mods and sub.module != mod:
                            graph[mod].add(sub.module)
                        for alias in sub.names:
                            cand = f"{sub.module}.{alias.name}"
                            if cand in known_mods and cand != mod:
                                graph[mod].add(cand)

        visited: dict[str, int] = {}
        cycles: list[list[str]] = []

        def _dfs(node: str, stack: list[str]) -> None:
            visited[node] = 1
            stack.append(node)
            for nxt in sorted(graph.get(node, ())):
                state = visited.get(nxt, 0)
                if state == 1:
                    idx = stack.index(nxt)
                    cycles.append(stack[idx:] + [nxt])
                elif state == 0:
                    _dfs(nxt, stack)
            stack.pop()
            visited[node] = 2

        for mod in sorted(known_mods):
            if visited.get(mod, 0) == 0:
                _dfs(mod, [])

        self.assertEqual(cycles, [], f"Top-level import cycles detected in homunculus/: {cycles}")

    def test_zero_sys_modules_writes_and_zero_load_engine_module(self) -> None:
        """Zero `sys.modules[...]` reverse-layer hacks in `homunculus/` and zero `load_engine_module` anywhere."""
        sys_mod_writes: list[str] = []
        load_engine_refs: list[str] = []

        for fp in _iter_prod_py_files():
            rel = fp.relative_to(REPO_ROOT).as_posix()
            text = fp.read_text(encoding="utf-8")
            tree = ast.parse(text, filename=str(fp))
            if "load_engine_module" in text:
                load_engine_refs.append(rel)
            if rel.startswith("homunculus/"):
                for node in ast.walk(tree):
                    if isinstance(node, ast.Subscript) and isinstance(node.ctx, (ast.Store, ast.Del)):
                        val = node.value
                        if (
                            isinstance(val, ast.Attribute)
                            and isinstance(val.value, ast.Name)
                            and val.value.id == "sys"
                            and val.attr == "modules"
                        ):
                            sys_mod_writes.append(f"{rel}:{node.lineno}")

        for test_fp in sorted((REPO_ROOT / "tests").rglob("*.py")):
            if test_fp.name == Path(__file__).name:
                continue
            if "load_engine_module" in test_fp.read_text(encoding="utf-8"):
                load_engine_refs.append(test_fp.relative_to(REPO_ROOT).as_posix())

        self.assertEqual(sys_mod_writes, [], f"Production sys.modules writes found: {sys_mod_writes}")
        self.assertEqual(load_engine_refs, [], f"Legacy load_engine_module references found: {load_engine_refs}")

    def test_zero_cross_module_private_prod_imports(self) -> None:
        """Production modules in `homunculus/` must never import private `_*` modules or symbols across modules."""
        violations: list[str] = []
        for fp in sorted((REPO_ROOT / "homunculus").rglob("*.py")):
            if "__pycache__" in fp.parts:
                continue
            rel = fp.relative_to(REPO_ROOT).as_posix()
            tree = ast.parse(fp.read_text(encoding="utf-8"), filename=str(fp))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("homunculus"):
                    mod_parts = node.module.split(".")
                    if any(p.startswith("_") and p != "__main__" for p in mod_parts):
                        violations.append(f"{rel}:{node.lineno}: from {node.module}")
                    for alias in node.names:
                        if alias.name.startswith("_") and not alias.name.startswith("__"):
                            violations.append(f"{rel}:{node.lineno}: from {node.module} import {alias.name}")
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.startswith("homunculus"):
                            parts = alias.name.split(".")
                            if any(p.startswith("_") and p != "__main__" for p in parts):
                                violations.append(f"{rel}:{node.lineno}: import {alias.name}")

        self.assertEqual(violations, [], f"Cross-module private prod imports found: {violations}")

    def test_zero_dead_imports_and_zero_undefined_names_prod(self) -> None:
        """All production modules (`homunculus/`, `scripts/`, `skills/`) must have 0 dead imports and 0 undefined names."""
        bnames = set(dir(builtins))
        dead_imports: list[str] = []
        undefined_refs: list[str] = []

        for fp in _iter_prod_py_files():
            rel = fp.relative_to(REPO_ROOT).as_posix()
            src = fp.read_text(encoding="utf-8")
            tree = ast.parse(src, filename=str(fp))

            # Collect __all__ names and referenced Load names
            exported: set[str] = set()
            for node in tree.body:
                if isinstance(node, ast.Assign):
                    for t in node.targets:
                        if isinstance(t, ast.Name) and t.id == "__all__" and isinstance(node.value, (ast.List, ast.Tuple)):
                            for elt in node.value.elts:
                                if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                    exported.add(elt.value)

            used_names: set[str] = set(exported)
            for node in ast.walk(tree):
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                    used_names.add(node.id)

            # Check top-level imports (excluding __future__ and TYPE_CHECKING blocks)
            for node in tree.body:
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        bound = alias.asname or alias.name.split(".")[0]
                        if bound not in used_names:
                            dead_imports.append(f"{rel}:{node.lineno}:{bound}")
                elif isinstance(node, ast.ImportFrom):
                    if node.module == "__future__":
                        continue
                    for alias in node.names:
                        if alias.name == "*":
                            continue
                        bound = alias.asname or alias.name
                        if bound not in used_names:
                            dead_imports.append(f"{rel}:{node.lineno}:{bound}")

            # Check undefined names inside top-level functions/classes
            mod_defs = set(bnames) | {"__file__", "__name__", "__package__", "__spec__", "__doc__"}
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    mod_defs.add(node.name)
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        mod_defs.add(alias.asname or alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        mod_defs.add(alias.asname or alias.name)
                elif isinstance(node, ast.Assign):
                    for t in node.targets:
                        for sub in ast.walk(t):
                            if isinstance(sub, ast.Name):
                                mod_defs.add(sub.id)
                elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                    mod_defs.add(node.target.id)
                elif isinstance(node, (ast.If, ast.Try, ast.For)):
                    for sub in ast.walk(node):
                        if isinstance(sub, ast.Import):
                            for alias in sub.names:
                                mod_defs.add(alias.asname or alias.name.split(".")[0])
                        elif isinstance(sub, ast.ImportFrom):
                            for alias in sub.names:
                                mod_defs.add(alias.asname or alias.name)
                        elif isinstance(sub, ast.Assign):
                            for t in sub.targets:
                                for s2 in ast.walk(t):
                                    if isinstance(s2, ast.Name):
                                        mod_defs.add(s2.id)

            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    assigned: set[str] = set()
                    for sub in ast.walk(node):
                        if isinstance(sub, ast.Name) and isinstance(sub.ctx, (ast.Store, ast.Del)):
                            assigned.add(sub.id)
                        elif isinstance(sub, ast.arg):
                            assigned.add(sub.arg)
                        elif isinstance(sub, ast.ExceptHandler) and sub.name:
                            assigned.add(sub.name)
                        elif isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and sub is not node:
                            assigned.add(sub.name)
                        elif isinstance(sub, ast.Import):
                            for alias in sub.names:
                                assigned.add(alias.asname or alias.name.split(".")[0])
                        elif isinstance(sub, ast.ImportFrom):
                            for alias in sub.names:
                                assigned.add(alias.asname or alias.name)
                        elif isinstance(sub, ast.comprehension):
                            for t in ast.walk(sub.target):
                                if isinstance(t, ast.Name):
                                    assigned.add(t.id)
                    scope = mod_defs | assigned
                    for sub in ast.walk(node):
                        if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load) and sub.id not in scope:
                            undefined_refs.append(f"{rel}:{sub.lineno}:{sub.id}")

        self.assertEqual(dead_imports, [], f"Dead top-level imports found: {dead_imports}")
        self.assertEqual(undefined_refs, [], f"Undefined symbol references found: {undefined_refs}")

    def test_recursive_pure_stdlib_and_subprocess_hardening(self) -> None:
        """All production Python files must be pure stdlib (no pip deps) and harden every subprocess.run."""
        stdlib = set(sys.stdlib_module_names) | _OPTIONAL_LAZY_MODS | {"homunculus", "scripts"}
        third_party: list[str] = []
        missing_stdin: list[str] = []
        missing_timeout: list[str] = []

        for fp in _iter_prod_py_files():
            rel = fp.relative_to(REPO_ROOT).as_posix()
            # Sibling .py modules in the same skill scripts/ dir are local repo modules, not pip deps
            siblings = {p.stem for p in fp.parent.glob("*.py")}
            allowed = stdlib | siblings
            tree = ast.parse(fp.read_text(encoding="utf-8"), filename=str(fp))

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0]
                        if top not in allowed:
                            third_party.append(f"{rel}:{node.lineno}:{alias.name}")
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    top = node.module.split(".")[0]
                    if top not in allowed:
                        third_party.append(f"{rel}:{node.lineno}:{node.module}")
                elif isinstance(node, ast.Call):
                    fn = node.func
                    if (
                        isinstance(fn, ast.Attribute)
                        and isinstance(fn.value, ast.Name)
                        and fn.value.id == "subprocess"
                        and fn.attr == "run"
                    ):
                        kw_names = {kw.arg for kw in node.keywords if kw.arg}
                        if "stdin" not in kw_names and "input" not in kw_names:
                            missing_stdin.append(f"{rel}:{node.lineno}")
                        if "timeout" not in kw_names:
                            missing_timeout.append(f"{rel}:{node.lineno}")

        self.assertEqual(third_party, [], f"Non-stdlib production imports found: {third_party}")
        self.assertEqual(missing_stdin, [], f"subprocess.run missing stdin=DEVNULL/input=: {missing_stdin}")
        self.assertEqual(missing_timeout, [], f"subprocess.run missing timeout=: {missing_timeout}")

    def test_hook_fastpath_zero_forbidden_heavy_imports_runtime(self) -> None:
        """Runtime subprocess lock: hook_fastpath must load 0 forbidden heavy modules on hot events."""
        with tempfile.TemporaryDirectory(prefix="hom_arch_hook_") as td:
            state_dir = Path(td)
            (state_dir / "hook_state").mkdir(parents=True, exist_ok=True)
            from homunculus.hook_state import format_session_start_banner

            banner = format_session_start_banner(REPO_ROOT)
            (state_dir / "hook_state" / "warm-arch-1.json").write_text(
                json.dumps(
                    {
                        "notified": True,
                        "pending_notice": False,
                        "pending_compact": False,
                        "banner": banner,
                        "transcript_offset": 0,
                        "ts": time.time(),
                    }
                ),
                encoding="utf-8",
            )

            cases = [
                (
                    "pretooluse_agy_allow",
                    {"hookEventName": "PreToolUse", "tool_name": "run_command", "tool_input": {"CommandLine": "git status"}},
                    0,
                    {"HOMUNCULUS_HOOK_STATE_DIR": str(state_dir)},
                ),
                (
                    "pretooluse_claude_block",
                    {
                        "hook_event_name": "PreToolUse",
                        "tool_name": "Edit",
                        "tool_input": {"file_path": str(REPO_ROOT / "homunculus" / "config.py")},
                    },
                    2,
                    {"HOMUNCULUS_HOOK_STATE_DIR": str(state_dir), "HOMUNCULUS_INSTALLED_ROOT": str(REPO_ROOT)},
                ),
                (
                    "sessionstart_agy_defer",
                    {"hookEventName": "SessionStart", "conversationId": "defer-arch-1", "cwd": str(REPO_ROOT)},
                    0,
                    {"HOMUNCULUS_HOOK_STATE_DIR": str(state_dir)},
                ),
                (
                    "preinvocation_warm",
                    {"hookEventName": "PreInvocation", "conversationId": "warm-arch-1", "cwd": str(REPO_ROOT)},
                    0,
                    {"HOMUNCULUS_HOOK_STATE_DIR": str(state_dir)},
                ),
            ]

            for label, payload, expected_rc, env_extra in cases:
                code = (
                    "import json, sys; "
                    "from homunculus.hook_fastpath import handle_fastpath_payload; "
                    f"rc, _ = handle_fastpath_payload({payload!r}); "
                    f"forbidden = {list(_FORBIDDEN_HOOK_FASTPATH_MODULES)!r}; "
                    "loaded = [x for x in forbidden if any(m == x or m.startswith(x + '.') for m in sys.modules)]; "
                    "print(json.dumps({'rc': rc, 'loaded': loaded, 'mods': len(sys.modules)}))"
                )
                proc = run_python_isolated(code, extra_env=env_extra)
                self.assertEqual(proc.returncode, 0, f"{label} probe crashed: {proc.stderr}")
                res = json.loads(proc.stdout.strip())
                self.assertEqual(res["rc"], expected_rc, f"{label}: expected rc={expected_rc}, got {res}")
                self.assertEqual(
                    res["loaded"],
                    [],
                    f"{label} loaded forbidden heavy modules on hook fast-path: {res['loaded']}",
                )

    def test_phase3_kickstart_with_preflight_runs_single_index_sync(self) -> None:
        """kickstart(..., preflight_file=...) must share one MemoryIndex and run sync() exactly once."""
        from homunculus.memory import MemoryIndex, add_lesson, kickstart, save_handoff

        with tempfile.TemporaryDirectory(prefix="hom_p3_sync_") as td:
            vault = make_temp_vault(Path(td), project="SyncProj", entity="EntSync")
            add_lesson(
                vault,
                "SyncProj",
                title="Guard config",
                symptom="Bad config",
                root_cause="Drift",
                guardrail="Check `homunculus/config.py`",
                status="pinned",
            )
            save_handoff(vault, "SyncProj", summary="Initial checkpoint", next_steps=["Next"])

            sync_calls = 0
            orig_sync = MemoryIndex.sync

            def _counting_sync(self_idx: MemoryIndex) -> dict[str, int]:
                nonlocal sync_calls
                sync_calls += 1
                return orig_sync(self_idx)

            with mock.patch.object(MemoryIndex, "sync", _counting_sync):
                res = kickstart(vault, "SyncProj", preflight_file="homunculus/config.py")
            self.assertEqual(res["status"], "ok")
            self.assertEqual(sync_calls, 1, f"Expected 1 MemoryIndex.sync() call in kickstart+preflight, got {sync_calls}")

    def test_soft_advisory_loc_policy_zero_hard_loc_assertions(self) -> None:
        """Hard-vs-Soft Limit Law: Python LOC is soft advisory telemetry only (never hard-asserted in tests)."""
        import re

        hard_loc_re = re.compile(r"assertLess(?:Equal)?\([^)]*(?:splitlines|line_count|total_loc|loc\b)")
        offenders: list[str] = []
        for test_fp in sorted((REPO_ROOT / "tests").rglob("*.py")):
            if test_fp.name == Path(__file__).name:
                continue
            for idx, ln in enumerate(test_fp.read_text(encoding="utf-8").splitlines(), 1):
                if hard_loc_re.search(ln):
                    offenders.append(f"{test_fp.name}:{idx}: {ln.strip()}")
        self.assertEqual(offenders, [], f"Hard Python LOC ceiling assertions found in tests/: {offenders}")


if __name__ == "__main__":
    unittest.main()
