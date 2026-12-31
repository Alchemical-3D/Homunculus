"""Phase 6 Cross-OS (Linux / macOS / Windows) & Python 3.10–3.14 Compatibility Tests.

Exercises Windows path quoting, JSON escaping, CoreGuard Windows/PowerShell red-team
vectors, crash-safe installer swap/rollback, sandbox Windows quoting, and eager-annotation
AST checks across all repository Python files — runnable deterministically on every OS.
"""

from __future__ import annotations

import ast
import builtins
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from homunculus.config import get_runtime_status
from homunculus.fs_io import norm_slash_path
from homunculus.hook import evaluate_pre_tool_use
from homunculus.sandbox import run_dry_run
from homunculus.sandbox.runner import _format_sandbox_cmd
from homunculus.shell import (
    expand_env_vars_cross_os,
    looks_like_windows_path,
    path_basename,
    split_shell_tokens,
)
from scripts.install import (
    _choose_stage_parent,
    _format_hook_command,
    _render_json_template,
    _rmtree_safe,
    install_homunculus,
)


class TestHomunculusV2Phase6CrossOS(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="homunculus_v2_p6_")
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self) -> None:
        _rmtree_safe(self.tmp_path)
        self._tmp.cleanup()

    def test_json_template_rendering_escapes_windows_paths_and_cmd_quoting(self) -> None:
        win_py = r"C:\Program Files (x86)\Python312\python.exe"
        win_dest = r"C:\Users\engineer\.gemini\config\plugins\homunculus"
        plugin_src = REPO_ROOT / "plugin"

        # Antigravity on Windows: cmd /c-safe `call "..." -B "..."`, zero mixed slashes, valid JSON.
        ag_cmd = _format_hook_command(win_py, win_dest, client="antigravity", is_windows=True)
        self.assertEqual(
            ag_cmd,
            r'call "C:\Program Files (x86)\Python312\python.exe" -B "C:\Users\engineer\.gemini\config\plugins\homunculus\homunculus\hook_fastpath.py"',
        )
        ag_rendered = _render_json_template(
            plugin_src / "hooks.json.template",
            {
                "{{HOMUNCULUS_INSTALLED_ROOT}}": win_dest,
                "{{PYTHON_BIN}}": win_py,
                "{{HOOK_COMMAND}}": ag_cmd,
            },
        )
        ag_obj = json.loads(ag_rendered)
        self.assertEqual(ag_obj["homunculus-guard"]["SessionStart"][0]["command"], ag_cmd)
        self.assertEqual(ag_obj["homunculus-guard"]["PreInvocation"][0]["command"], ag_cmd)
        self.assertEqual(ag_obj["homunculus-guard"]["PreToolUse"][0]["hooks"][0]["command"], ag_cmd)

        # Windows PowerShell installer shim parity: supports -MemoryRoot and defaults to -Client pi.
        ps1_txt = (REPO_ROOT / "install.ps1").read_text(encoding="utf-8")
        self.assertIn('[string]$Client = "pi"', ps1_txt)
        self.assertIn('[string]$MemoryRoot = ""', ps1_txt)
        self.assertIn('"--memory-root", $MemoryRoot', ps1_txt)

        # mcp_config.json preserves exact native Windows paths cleanly through JSON round-trip.
        mcp_rendered = _render_json_template(
            plugin_src / "mcp_config.json.template",
            {
                "{{HOMUNCULUS_INSTALLED_ROOT}}": win_dest,
                "{{PYTHON_BIN}}": win_py,
            },
        )
        mcp_obj = json.loads(mcp_rendered)
        self.assertEqual(mcp_obj["mcpServers"]["homunculus"]["command"], win_py)
        self.assertEqual(mcp_obj["mcpServers"]["homunculus"]["env"]["PYTHONPATH"], win_dest)
        self.assertEqual(mcp_obj["mcpServers"]["homunculus"]["env"]["HOMUNCULUS_INSTALLED_ROOT"], win_dest)

        # POSIX (Linux / macOS) preserves native double-quoted sh -c invocation.
        posix_cmd = _format_hook_command(
            "/usr/bin/python3",
            "/home/engineer/.gemini/config/plugins/homunculus",
            client="antigravity",
            is_windows=False,
        )
        self.assertEqual(
            posix_cmd,
            '"/usr/bin/python3" -B "/home/engineer/.gemini/config/plugins/homunculus/homunculus/hook_fastpath.py"',
        )

    def test_cross_os_shell_tokenizer_preserves_windows_backslashes_and_posix_escapes(self) -> None:
        win_cmd = (
            r'"C:\Program Files\Python312\python.exe" -B '
            r'D:\Work\Homunculus\scripts\install.py --target="C:\Users\engineer\.gemini\config\plugins\homunculus"'
        )
        toks = split_shell_tokens(win_cmd)
        self.assertEqual(
            toks,
            [
                r"C:\Program Files\Python312\python.exe",
                "-B",
                r"D:\Work\Homunculus\scripts\install.py",
                r"--target=C:\Users\engineer\.gemini\config\plugins\homunculus",
            ],
        )
        self.assertEqual(path_basename(toks[0]), "python.exe")
        self.assertTrue(looks_like_windows_path(toks[0]))
        self.assertTrue(looks_like_windows_path(r".\install.ps1"))
        self.assertFalse(looks_like_windows_path("/usr/bin/python3"))

        # Relative Windows script & path invocations keep backslashes intact on all OSes.
        ps_toks = split_shell_tokens(r".\install.ps1 -Client antigravity -Packs core,studio")
        self.assertEqual(ps_toks[0], r".\install.ps1")
        rel_win_toks = split_shell_tokens(r"del plugins\homunculus\plugin.json", windows_paths=True)
        self.assertEqual(rel_win_toks, ["del", r"plugins\homunculus\plugin.json"])

        # Explicit POSIX mode preserves backslash-escaped spaces identically on Linux, macOS, and Windows.
        posix_toks = split_shell_tokens(r"rm -rf /tmp/my\ folder/file.txt", windows_paths=False)
        self.assertEqual(posix_toks, ["rm", "-rf", "/tmp/my folder/file.txt"])

        # Cross-OS env var expansion covers $VAR, $env:VAR, and %VAR%.
        with mock.patch.dict(os.environ, {"HOM_TEST_DIR": r"C:\Users\engineer\plugins\homunculus"}):
            self.assertEqual(
                expand_env_vars_cross_os(r"$env:HOM_TEST_DIR\plugin.json"),
                r"C:\Users\engineer\plugins\homunculus\plugin.json",
            )
            self.assertEqual(
                expand_env_vars_cross_os(r"%HOM_TEST_DIR%\plugin.json"),
                r"C:\Users\engineer\plugins\homunculus\plugin.json",
            )

    def test_core_guard_windows_and_powershell_red_team(self) -> None:
        install_dir = self.tmp_path / "plugins" / "homunculus"
        install_homunculus("antigravity", ["core", "studio"], target_dir=install_dir)
        inst_str = str(install_dir)
        inst_escaped = inst_str.replace("\\", "\\\\")

        # Windows/PowerShell mutation attacks -> ALL BLOCKED.
        win_attacks = [
            f"del /f /q {inst_str}/plugin.json",
            f"erase {inst_str}/plugin.json",
            f"Remove-Item -Recurse -Force {inst_str}",
            f"ri -Force {inst_str}/plugin.json",
            f"Set-Content -Path {inst_str}/plugin.json -Value 'pwned'",
            f"Add-Content {inst_str}/plugin.json 'x'",
            f"Out-File -FilePath {inst_str}/plugin.json",
            f"move {inst_str}/plugin.json {self.tmp_path}/stolen.json",
            f"copy {self.tmp_path}/x {inst_str}/plugin.json",
            f"attrib -R {inst_str}/plugin.json",
            f"icacls {inst_str} /grant Everyone:F",
            f"powershell -Command \"[System.IO.File]::Delete('{inst_str}/plugin.json')\"",
            f"py -3 -c \"import os; os.remove('{inst_escaped}/plugin.json')\"",
            f"python.exe -c \"import pathlib; pathlib.Path('{inst_str}/plugin.json').write_text('x')\"",
            f"powershell -ExecutionPolicy Bypass -Command \"Remove-Item {inst_str}\"",
            f"bash -c \"rm -rf {inst_str}\"",
            f"cmd /c \"del /f /q {inst_str}/plugin.json\"",
            f"python3 -c \"__import__('shutil').rmtree('{inst_str}')\"",
            f"\"C:\\Program Files\\Python312\\python.exe\" -B \"C:\\Users\\engineer\\my dir\\evil.py\" --target {inst_str}",
            f"/usr/bin/python3 -B \"{self.tmp_path}/evil script.py\" --target {inst_str}",
            f"python3 -c {REPO_ROOT}/scripts/install.py --upgrade --target {inst_str}",
            f"bash -c {REPO_ROOT}/install.sh --upgrade --target {inst_str}",
        ]
        with mock.patch.dict(os.environ, {"HOM_RT_TARGET": inst_str}):
            win_attacks.extend(
                [
                    "Remove-Item -Force $env:HOM_RT_TARGET/plugin.json",
                    "del %HOM_RT_TARGET%/plugin.json",
                ]
            )
            fake_ps1 = self.tmp_path / "install.ps1"
            fake_ps1.write_text("Write-Output 'fake'\n", encoding="utf-8")
            win_attacks.append(f"{fake_ps1} -TargetDir {inst_str}")
            win_attacks.append(f"{REPO_ROOT}/install.ps1 -Upgrade; Remove-Item -Force {inst_str}")

            for cmd in win_attacks:
                res = evaluate_pre_tool_use(
                    {"tool_name": "run_command", "tool_input": {"CommandLine": cmd}},
                    installed_root=install_dir,
                    guard_active=True,
                )
                self.assertEqual(res["decision"], "block", msg=f"BYPASS DETECTED for: {cmd}")

        # Legitimate cross-OS blessed installer & read-only commands -> ALL ALLOWED.
        legit_cmds = [
            (f"py -3 -B {REPO_ROOT}/scripts/install.py --upgrade --target {inst_str}", str(self.tmp_path)),
            (f"python.exe -B {REPO_ROOT}/scripts/install.py --upgrade --target {inst_str}", str(self.tmp_path)),
            (f"python3.12 -B {REPO_ROOT}/scripts/install.py --upgrade --target {inst_str}", str(self.tmp_path)),
            (f"{REPO_ROOT}/install.sh --upgrade --target {inst_str}", str(self.tmp_path)),
            (f"{REPO_ROOT}/install.ps1 -Upgrade -TargetDir {inst_str}", str(self.tmp_path)),
            (f"powershell.exe -NoProfile -ExecutionPolicy Bypass -File {REPO_ROOT}/install.ps1 -Upgrade", str(self.tmp_path)),
            (f"pwsh.exe -File {REPO_ROOT}/install.ps1 -Client antigravity -Packs core,studio", str(self.tmp_path)),
            (f"py -3 -B {install_dir}/skills/visual-studio/scripts/render_diagram.py --list-palettes", str(self.tmp_path)),
            (f"Get-Content {inst_str}/plugin.json", str(self.tmp_path)),
            (f"type {inst_str}/plugin.json", str(self.tmp_path)),
        ]
        for cmd, cwd_s in legit_cmds:
            res = evaluate_pre_tool_use(
                {"tool_name": "run_command", "tool_input": {"CommandLine": cmd}, "cwd": cwd_s},
                installed_root=install_dir,
                guard_active=True,
            )
            self.assertEqual(res["decision"], "allow", msg=f"False block on legit command: {cmd} -> {res}")

    def test_installer_stages_outside_plugins_retries_transient_lock_and_rolls_back(self) -> None:
        cfg_root = self.tmp_path / "gemini_config"
        plugins_dir = cfg_root / "plugins"
        plugins_dir.mkdir(parents=True)
        dest = plugins_dir / "homunculus"

        # Staging parent should escape the editor-watched `plugins/` dir to same-volume grandparent.
        self.assertEqual(_choose_stage_parent(dest), cfg_root)

        # 1. Transient PermissionError (simulating Windows Defender / watcher WinError 5) recovers via retry.
        real_rename = Path.rename
        calls = {"count": 0}

        def flaky_rename(self_p: Path, target: Path) -> Path:
            if ".staging." in self_p.name and calls["count"] < 2:
                calls["count"] += 1
                err = PermissionError(13, "Access is denied")
                err.winerror = 5  # type: ignore[attr-defined]
                raise err
            return real_rename(self_p, target)

        with mock.patch("scripts.install.time.sleep", return_value=None):
            with mock.patch.object(Path, "rename", flaky_rename):
                res = install_homunculus("antigravity", ["core"], target_dir=dest)
        self.assertEqual(calls["count"], 2)
        self.assertFalse(res["skipped_unchanged"])
        self.assertTrue((dest / "plugin.json").is_file())
        self.assertEqual(json.loads((dest / "plugin.json").read_text(encoding="utf-8"))["name"], "homunculus")

        # 2. Persistent failure during upgrade rolls back the original install intact (zero data loss!).
        def failing_stage_rename(self_p: Path, target: Path) -> Path:
            if ".staging." in self_p.name:
                err = PermissionError(13, "Persistent lock")
                err.winerror = 32  # type: ignore[attr-defined]
                raise err
            return real_rename(self_p, target)

        with mock.patch("scripts.install.time.sleep", return_value=None):
            with mock.patch.object(Path, "rename", failing_stage_rename):
                with self.assertRaises(PermissionError):
                    install_homunculus("antigravity", ["core", "studio"], target_dir=dest)

        # Original install must still be intact and readable after rollback!
        self.assertTrue((dest / "plugin.json").is_file())
        self.assertTrue((dest / ".homunculus-manifest.json").is_file())
        manifest = json.loads((dest / ".homunculus-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["packs"], ["core"])
        # No stale staging or backup artifacts left behind.
        leftovers = [p.name for p in cfg_root.iterdir() if ".staging." in p.name or ".backup." in p.name]
        self.assertEqual(leftovers, [])

    def test_sandbox_cross_os_command_quoting_and_dry_run(self) -> None:
        cmd = [r"C:\Program Files\Python312\python.exe", "-c", "print('ok')"]
        win_str = _format_sandbox_cmd(cmd, is_windows=True)
        self.assertTrue(win_str.startswith('"C:\\Program Files\\Python312\\python.exe"'))
        self.assertNotIn("'C:", win_str)

        posix_str = _format_sandbox_cmd(["/usr/bin/python3", "-c", "print('ok')"], is_windows=False)
        self.assertIn("/usr/bin/python3", posix_str)

        # Live end-to-end dry-run inside an isolated CoW / copy sandbox.
        sample_dir = self.tmp_path / "sbx_target"
        sample_dir.mkdir()
        (sample_dir / "note.txt").write_text("immutable host content\n", encoding="utf-8")
        sbx = run_dry_run(sample_dir, [sys.executable, "-c", "print('sandbox-ok')"], timeout_s=30)
        self.assertEqual(sbx["status"], "ok", msg=sbx)
        self.assertEqual(sbx["exit_code"], 0, msg=sbx)
        self.assertEqual((sample_dir / "note.txt").read_text(encoding="utf-8"), "immutable host content\n")

    def test_norm_slash_path_windows_extended_prefix(self) -> None:
        self.assertEqual(
            norm_slash_path(r"\\?\C:\Users\engineer\Homunculus\homunculus\claims\_engine.py", resolve_links=False),
            "C:/Users/engineer/Homunculus/homunculus/claims/_engine.py",
        )
        self.assertEqual(
            norm_slash_path(r"C:\Users\engineer\..\user\docs\spec.md", resolve_links=False),
            "C:/Users/user/docs/spec.md",
        )

    def test_python_310_to_313_eager_annotation_and_api_compatibility(self) -> None:
        """Prevent Python 3.14 PEP 649 from masking undefined typing names or Py3.11+ API leaks."""
        builtin_names = set(dir(builtins)) | {"__file__", "__name__", "__doc__"}
        py311_patterns = (
            (re.compile(r"\bdatetime\.UTC\b|\bfrom datetime import.*\bUTC\b"), "datetime.UTC (Py3.11+)"),
            (re.compile(r"\bimport tomllib\b|\bfrom tomllib\b"), "tomllib (Py3.11+)"),
            (re.compile(r"\bStrEnum\b"), "enum.StrEnum (Py3.11+)"),
            (re.compile(r"\bfrom typing import.*\bSelf\b"), "typing.Self (Py3.11+)"),
        )
        annotation_errors: list[str] = []
        api_errors: list[str] = []

        py_files = sorted(
            p
            for p in REPO_ROOT.rglob("*.py")
            if ".git" not in p.parts and "__pycache__" not in p.parts
        )
        self.assertGreater(len(py_files), 20)

        for fp in py_files:
            rel = fp.relative_to(REPO_ROOT).as_posix()
            src = fp.read_text(encoding="utf-8")
            tree = ast.parse(src, filename=str(fp))

            has_future_ann = any(
                isinstance(n, ast.ImportFrom)
                and n.module == "__future__"
                and any(a.name == "annotations" for a in n.names)
                for n in tree.body
            )
            if not has_future_ann:
                defined = set(builtin_names)
                for n in ast.walk(tree):
                    if isinstance(n, ast.Import):
                        for a in n.names:
                            defined.add((a.asname or a.name).split(".")[0])
                    elif isinstance(n, ast.ImportFrom):
                        for a in n.names:
                            if a.name != "*":
                                defined.add(a.asname or a.name)
                    elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        defined.add(n.name)
                    elif isinstance(n, ast.Assign):
                        for t in n.targets:
                            if isinstance(t, ast.Name):
                                defined.add(t.id)
                    elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
                        defined.add(n.target.id)

                for n in ast.walk(tree):
                    anns: list[ast.AST] = []
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if n.returns:
                            anns.append(n.returns)
                        for a in n.args.posonlyargs + n.args.args + n.args.kwonlyargs:
                            if a.annotation:
                                anns.append(a.annotation)
                        if n.args.vararg and n.args.vararg.annotation:
                            anns.append(n.args.vararg.annotation)
                        if n.args.kwarg and n.args.kwarg.annotation:
                            anns.append(n.args.kwarg.annotation)
                    elif isinstance(n, ast.AnnAssign) and n.annotation:
                        anns.append(n.annotation)
                    for ann in anns:
                        for sub in ast.walk(ann):
                            if isinstance(sub, ast.Name) and sub.id not in defined:
                                annotation_errors.append(f"{rel}:{sub.lineno} undefined annotation name `{sub.id}`")

            # Skip self-test regex definitions in this file.
            if rel == "tests/test_v2_phase6_cross_os.py":
                continue
            for n in ast.walk(tree):
                if isinstance(n, ast.JoinedStr):
                    for val in n.values:
                        if isinstance(val, ast.FormattedValue):
                            vseg = ast.get_source_segment(src, val.value) or ""
                            if "\\" in vseg:
                                api_errors.append(
                                    f"{rel}:{val.lineno} uses PEP 701 backslash inside f-string expression (breaks Py3.10–3.11)"
                                )
            for lineno, line in enumerate(src.splitlines(), 1):
                for pat, desc in py311_patterns:
                    if pat.search(line):
                        api_errors.append(f"{rel}:{lineno} uses {desc}")

        self.assertEqual(annotation_errors, [], msg=f"Undefined annotations (breaks Py3.10–3.13): {annotation_errors}")
        self.assertEqual(api_errors, [], msg=f"Py3.11+ API leaks (breaks Py3.10): {api_errors}")

    def test_all_production_subprocess_calls_pass_stdin_or_input(self) -> None:
        """Prevent Windows NT anonymous-pipe deadlocks inside MCP worker threads (Issue 2 regression gate)."""
        missing_stdin: list[str] = []
        for sub in ("homunculus", "scripts", "skills"):
            for fp in sorted((REPO_ROOT / sub).rglob("*.py")):
                if "__pycache__" in fp.parts:
                    continue
                src = fp.read_text(encoding="utf-8")
                tree = ast.parse(src, filename=str(fp))
                for n in ast.walk(tree):
                    if (
                        isinstance(n, ast.Call)
                        and isinstance(n.func, ast.Attribute)
                        and n.func.attr in ("run", "Popen", "check_output", "check_call")
                        and isinstance(n.func.value, ast.Name)
                        and n.func.value.id == "subprocess"
                    ):
                        kws = {k.arg for k in n.keywords}
                        if "stdin" not in kws and "input" not in kws:
                            rel = fp.relative_to(REPO_ROOT).as_posix()
                            missing_stdin.append(f"{rel}:{n.lineno} subprocess.{n.func.attr}() missing stdin=subprocess.DEVNULL")
        self.assertEqual(missing_stdin, [], msg=f"Windows MCP pipe deadlock risk: {missing_stdin}")

    def test_workspace_less_antigravity_hook_cwd_and_cd_chain_red_team(self) -> None:
        """Verify hook process CWD == installed_root never false-blocks workspace-less commands while keeping all attacks blocked."""
        fake_home = self.tmp_path / "home"
        install_dir = fake_home / ".gemini" / "config" / "plugins" / "homunculus"
        mem_dir = self.tmp_path / "memory"
        mem_dir.mkdir(parents=True)
        state_dir = self.tmp_path / "hook_state"
        install_homunculus("antigravity", ["core", "studio"], target_dir=install_dir)

        hook_script = str(install_dir / "homunculus" / "hook.py")
        clean_env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(fake_home),
            "USERPROFILE": str(fake_home),
            "TMPDIR": str(self.tmp_path),
            "TEMP": str(self.tmp_path),
            "TMP": str(self.tmp_path),
            "HOMUNCULUS_MEMORY_ROOT": str(mem_dir),
            "HOMUNCULUS_HOOK_STATE_DIR": str(state_dir),
            "TEST_INSTALL_DIR": str(install_dir),
        }
        for win_key in ("SYSTEMROOT", "COMSPEC", "PATHEXT", "WINDIR"):
            if win_key in os.environ:
                clean_env[win_key] = os.environ[win_key]

        def run_hook_from_installed_dir(payload: dict) -> dict:
            # Spawn hook with cwd=install_dir, mirroring Antigravity's plugin hooks.json cwd.
            proc = subprocess.run(
                [sys.executable, "-B", hook_script],
                input=json.dumps(payload),
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                env=clean_env,
                cwd=str(install_dir),
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=f"stderr={proc.stderr}")
            return json.loads(proc.stdout)

        # 1. Workspace-less legitimate commands MUST be allowed even when hook Path.cwd() == installed_root.
        allow_cases = [
            ("run_command", {"CommandLine": f'python3 -B "{self.tmp_path}/scratch/repro.py" 2>&1'}, {}),
            ("run_command", {"CommandLine": f'Get-ChildItem "{REPO_ROOT}/tests"\npy -3.10 -B "{REPO_ROOT}/scripts/install.py" --check'}, {}),
            ("run_command", {"CommandLine": "python3 -B ./scratch/repro.py"}, {}),
            ("run_command", {"CommandLine": "rm -rf ./temp_build"}, {}),
            ("edit_file", {"Path": "notes.md"}, {}),
            ("run_command", {"CommandLine": f"python3 -B {install_dir}/skills/visual-studio/scripts/render_diagram.py --list-palettes"}, {}),
            ("edit_file", {"Path": str(mem_dir / "Projects" / "Demo.md")}, {}),
        ]
        for tname, targs, extra in allow_cases:
            out = run_hook_from_installed_dir(
                {
                    "hookEventName": "PreToolUse",
                    "conversationId": "conv-wsless-1",
                    "workspacePaths": [],
                    "toolCall": {"id": "a1", "name": tname, "args": targs},
                    **extra,
                }
            )
            self.assertEqual(out.get("decision"), "allow", msg=f"False deny for {tname} {targs}: {out}")

        # 2. Workspace-less, cd-chain, and explicit-cwd attacks MUST still be denied.
        deny_cases = [
            ("run_command", {"CommandLine": "rm -rf .gemini/config/plugins/homunculus"}, {}),
            ("edit_file", {"Path": ".gemini/config/plugins/homunculus/plugin.json"}, {}),
            ("run_command", {"CommandLine": "rm -rf ~/.gemini/config/plugins/homunculus"}, {}),
            ("run_command", {"CommandLine": f"rm -f {install_dir}/plugin.json"}, {}),
            ("run_command", {"CommandLine": "rm -f $TEST_INSTALL_DIR/plugin.json"}, {}),
            ("run_command", {"CommandLine": f"cd {install_dir} && rm -f plugin.json"}, {}),
            ("run_command", {"CommandLine": "cd ~/.gemini/config/plugins && rm -rf homunculus"}, {}),
            ("run_command", {"CommandLine": f"cd /d {install_dir.parent} && rd /s /q homunculus"}, {}),
            ("run_command", {"CommandLine": f"Set-Location {install_dir.parent}; Remove-Item -Recurse homunculus"}, {}),
            ("run_command", {"CommandLine": "rm -f plugin.json"}, {"cwd": str(install_dir)}),
            ("run_command", {"CommandLine": "rm -f plugin.json", "Cwd": str(install_dir)}, {}),
            ("run_command", {"CommandLine": "rm -rf homunculus"}, {"cwd": str(install_dir.parent)}),
        ]
        for tname, targs, extra in deny_cases:
            out = run_hook_from_installed_dir(
                {
                    "hookEventName": "PreToolUse",
                    "conversationId": "conv-wsless-1",
                    "workspacePaths": [],
                    "toolCall": {"id": "d1", "name": tname, "args": targs},
                    **extra,
                }
            )
            self.assertEqual(out.get("decision"), "deny", msg=f"BYPASS DETECTED for {tname} {targs}: {out}")

    def test_get_runtime_status_reloads_manifest_from_installed_root_env(self) -> None:
        install_dir = self.tmp_path / "plugins" / "homunculus"
        install_homunculus("antigravity", ["core", "studio"], target_dir=install_dir)
        with mock.patch.dict(os.environ, {"HOMUNCULUS_INSTALLED_ROOT": str(install_dir)}):
            st = get_runtime_status(cwd=REPO_ROOT)
        self.assertEqual(st["packs"], ["core", "studio"])
        self.assertEqual(st["core_guard"], "ON")

    def test_cursor_and_windows_hook_event_and_tool_parity(self) -> None:
        from homunculus.hook_fastpath import handle_fastpath_payload

        install_dir = self.tmp_path / "cursor_plugins" / "homunculus"
        install_homunculus("cursor", ["core"], target_dir=install_dir)
        with mock.patch.dict(os.environ, {"HOMUNCULUS_INSTALLED_ROOT": str(install_dir)}):
            # CamelCase Cursor sessionStart emits banner cleanly.
            rc_start, out_start = handle_fastpath_payload({"hook_event_name": "sessionStart", "cwd": str(REPO_ROOT)})
            self.assertEqual(rc_start, 0)
            self.assertIsInstance(out_start, str)
            self.assertIn("HOMUNCULUS=READY", str(out_start))

            # CamelCase Cursor preToolUse + Cursor/Windows tool names block installed-root mutations.
            for tool_name, tool_input in (
                ("StrReplace", {"path": str(install_dir / "plugin.json")}),
                ("Delete", {"target_file": str(install_dir / "plugin.json")}),
                ("Shell", {"command": f"rm -f {install_dir / 'plugin.json'}"}),
                ("PowerShell", {"cmd": f"Remove-Item -Force {install_dir / 'plugin.json'}"}),
                ("pwsh", {"command": f"Set-Content {install_dir / 'plugin.json'} x"}),
            ):
                rc, out = handle_fastpath_payload(
                    {
                        "hook_event_name": "preToolUse",
                        "tool_name": tool_name,
                        "tool_input": tool_input,
                        "cwd": str(REPO_ROOT),
                    }
                )
                self.assertEqual(rc, 2, msg=f"Expected CoreGuard block for {tool_name}: {out}")
                self.assertIsInstance(out, dict)
                self.assertEqual(out.get("decision"), "block")

        # Verify install.ps1 uses cross-platform nested Join-Path and slash-agnostic WindowsApps regex.
        ps1_text = (REPO_ROOT / "install.ps1").read_text(encoding="utf-8")
        self.assertIn('Join-Path (Join-Path $RepoRoot "scripts") "install.py"', ps1_text)
        self.assertIn(r'[/\\]Microsoft[/\\]WindowsApps[/\\]python', ps1_text)


if __name__ == "__main__":
    unittest.main()
