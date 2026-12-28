"""Phase 1 unit tests: Homunculus v2 package skeleton, installer, and CoreGuard hook."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from homunculus.config import PACK_SKILLS, parse_packs
from homunculus.hook import evaluate_pre_tool_use, format_session_start_banner, handle_hook_payload
from scripts.install import install_homunculus, uninstall_homunculus


class TestHomunculusV2Phase1(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="homunculus_v2_p1_")
        self.tmp_path = Path(self._tmp.name)
        self.install_dir = self.tmp_path / "plugins" / "homunculus"
        self.memory_dir = self.tmp_path / "memory"
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        (self.memory_dir / "AGENTS.md").write_text("# Dynamic Memory\n", encoding="utf-8")

    def tearDown(self) -> None:
        # Ensure read-only installed copies are cleaned up cleanly.
        uninstall_homunculus("antigravity", target_dir=self.install_dir)
        self._tmp.cleanup()

    def test_parse_packs_defaults_and_validation(self) -> None:
        self.assertEqual(parse_packs(None), ["core"])
        self.assertEqual(parse_packs("memory"), ["core", "memory"])
        self.assertEqual(parse_packs("studio"), ["core", "studio"])
        self.assertEqual(parse_packs("all"), ["core", "memory", "studio", "hardware"])
        with self.assertRaises(ValueError):
            parse_packs("core,nonexistent")

    def test_install_upgrade_uninstall_readonly_cycle(self) -> None:
        # 1. Fresh install with core pack only.
        res = install_homunculus("antigravity", ["core"], target_dir=self.install_dir)
        self.assertTrue(res["read_only"])
        self.assertEqual(res["packs"], ["core"])
        self.assertTrue((self.install_dir / "plugin.json").is_file())
        self.assertTrue((self.install_dir / "hooks.json").is_file())
        self.assertTrue((self.install_dir / "mcp_config.json").is_file())
        self.assertTrue((self.install_dir / "rules" / "AGENTS.md").is_file())
        self.assertFalse((self.install_dir / "rules" / "homunculus.md").exists())
        self.assertTrue((self.install_dir / ".homunculus-manifest.json").is_file())

        # Verify no unrendered template placeholders.
        hooks_text = (self.install_dir / "hooks.json").read_text(encoding="utf-8")
        mcp_text = (self.install_dir / "mcp_config.json").read_text(encoding="utf-8")
        self.assertNotIn("{{", hooks_text)
        self.assertNotIn("{{", mcp_text)
        self.assertIn("homunculus-guard", hooks_text)
        self.assertNotIn("apprentice", hooks_text.lower())

        # Verify installed files are read-only (0444) while source repo stays writable.
        installed_rule = self.install_dir / "rules" / "AGENTS.md"
        self.assertFalse(bool(installed_rule.stat().st_mode & stat.S_IWUSR))
        src_rule = REPO_ROOT / "plugin" / "rules" / "AGENTS.md"
        self.assertTrue(bool(src_rule.stat().st_mode & stat.S_IWUSR))

        # 2. Upgrade over read-only install adding studio pack.
        res2 = install_homunculus("antigravity", ["core", "studio"], target_dir=self.install_dir)
        self.assertEqual(res2["packs"], ["core", "studio"])
        for skill in PACK_SKILLS["studio"]:
            self.assertTrue((self.install_dir / "skills" / skill / "SKILL.md").is_file())
        self.assertFalse(bool(installed_rule.stat().st_mode & stat.S_IWUSR))

        # 3. Uninstall cleanly removes read-only tree.
        unres = uninstall_homunculus("antigravity", target_dir=self.install_dir)
        self.assertTrue(unres["removed"])
        self.assertFalse(self.install_dir.exists())

    def test_pre_tool_use_blocks_installed_runtime_and_allows_memory_and_installer(self) -> None:
        install_homunculus("antigravity", ["core"], target_dir=self.install_dir)

        # Direct file edit inside installed runtime -> BLOCK.
        blk = evaluate_pre_tool_use(
            {
                "tool_name": "edit_file",
                "tool_input": {"Path": str(self.install_dir / "rules" / "AGENTS.md")},
            },
            installed_root=self.install_dir,
            guard_active=True,
        )
        self.assertEqual(blk["decision"], "block")
        self.assertIn("HOMUNCULUS_CORE_GUARD", blk["reason"])

        # Ad-hoc shell mutation targeting installed runtime -> BLOCK.
        blk_sh = evaluate_pre_tool_use(
            {
                "tool_name": "run_command",
                "tool_input": {"CommandLine": f"rm -rf {self.install_dir}/rules/AGENTS.md"},
            },
            installed_root=self.install_dir,
            guard_active=True,
        )
        self.assertEqual(blk_sh["decision"], "block")

        # Blessed installer upgrade command -> ALLOW.
        ok_inst = evaluate_pre_tool_use(
            {
                "tool_name": "run_command",
                "tool_input": {
                    "CommandLine": f"python3 -B {REPO_ROOT}/scripts/install.py --upgrade --target {self.install_dir}"
                },
            },
            installed_root=self.install_dir,
            guard_active=True,
        )
        self.assertEqual(ok_inst["decision"], "allow")

        # Chained command piggybacking on installer -> BLOCK.
        blk_chain = evaluate_pre_tool_use(
            {
                "tool_name": "run_command",
                "tool_input": {
                    "CommandLine": f"bash {REPO_ROOT}/install.sh --check && rm -rf {self.install_dir}/rules"
                },
            },
            installed_root=self.install_dir,
            guard_active=True,
        )
        self.assertEqual(blk_chain["decision"], "block")

        # Read-only shell command on installed runtime -> ALLOW.
        ok_ro = evaluate_pre_tool_use(
            {
                "tool_name": "run_command",
                "tool_input": {"CommandLine": f"cat {self.install_dir}/plugin.json"},
            },
            installed_root=self.install_dir,
            guard_active=True,
        )
        self.assertEqual(ok_ro["decision"], "allow")

        # Dynamic memory edits -> ALWAYS ALLOW (never guarded).
        ok_mem = evaluate_pre_tool_use(
            {
                "tool_name": "edit_file",
                "tool_input": {"Path": str(self.memory_dir / "AGENTS.md")},
            },
            installed_root=self.install_dir,
            guard_active=True,
        )
        self.assertEqual(ok_mem["decision"], "allow")

        # Dev mode disables CoreGuard cleanly.
        ok_dev = evaluate_pre_tool_use(
            {
                "tool_name": "edit_file",
                "tool_input": {"Path": str(self.install_dir / "rules" / "AGENTS.md")},
            },
            installed_root=self.install_dir,
            guard_active=False,
        )
        self.assertEqual(ok_dev["decision"], "allow")

    def test_session_start_banner_and_cli_subprocess(self) -> None:
        install_homunculus("antigravity", ["core"], target_dir=self.install_dir)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(self.install_dir)
        env["HOMUNCULUS_INSTALLED_ROOT"] = str(self.install_dir)
        env["HOMUNCULUS_MEMORY_ROOT"] = str(self.memory_dir)
        env["HOMUNCULUS_HOOK_STATE_DIR"] = str(self.tmp_path / "hook_state_cli")

        proc = subprocess.run(
            [sys.executable, "-B", "-m", "homunculus", "hook"],
            input=json.dumps({"hook_event_name": "SessionStart", "cwd": str(self.tmp_path)}),
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("HOMUNCULUS=READY", proc.stdout)
        self.assertIn("CoreGuard: ON", proc.stdout)
        self.assertNotIn("apprentice", proc.stdout.lower())

        # Verify PreToolUse block returns exit code 2 + deny JSON via subprocess.
        proc_blk = subprocess.run(
            [sys.executable, "-B", "-m", "homunculus", "hook"],
            input=json.dumps(
                {
                    "hook_event_name": "PreToolUse",
                    "tool_name": "write_file",
                    "tool_input": {"Path": str(self.install_dir / "homunculus" / "config.py")},
                }
            ),
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(proc_blk.returncode, 2)
        payload = json.loads(proc_blk.stdout)
        self.assertEqual(payload["hookSpecificOutput"]["permissionDecision"], "deny")

        # Verify Antigravity hook contract: PreInvocation injectSteps (Turn 1 only) + PreToolUse toolCall deny.
        proc_agy_inv1 = subprocess.run(
            [sys.executable, "-B", "-m", "homunculus", "hook"],
            input=json.dumps({"hookEventName": "PreInvocation", "invocationNum": 1, "cwd": str(self.tmp_path)}),
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(proc_agy_inv1.returncode, 0, msg=proc_agy_inv1.stderr)
        agy_inv1 = json.loads(proc_agy_inv1.stdout)
        self.assertIn("HOMUNCULUS=READY", agy_inv1["injectSteps"][0]["systemMessage"]["systemMessage"])

        proc_agy_inv2 = subprocess.run(
            [sys.executable, "-B", "-m", "homunculus", "hook"],
            input=json.dumps({"hookEventName": "PreInvocation", "invocationNum": 2, "cwd": str(self.tmp_path)}),
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(json.loads(proc_agy_inv2.stdout), {})

        proc_agy_deny = subprocess.run(
            [sys.executable, "-B", "-m", "homunculus", "hook"],
            input=json.dumps(
                {
                    "hookEventName": "PreToolUse",
                    "toolCall": {
                        "id": "toolu_01",
                        "name": "edit_file",
                        "args": {"Path": str(self.install_dir / "homunculus" / "config.py")},
                    },
                    "cwd": str(self.tmp_path),
                }
            ),
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(proc_agy_deny.returncode, 0)
        agy_deny = json.loads(proc_agy_deny.stdout)
        self.assertEqual(agy_deny["decision"], "deny")
        self.assertIn("HOMUNCULUS_CORE_GUARD", agy_deny["reason"])

    def test_red_team_core_guard_and_antigravity_lifecycle(self) -> None:
        install_homunculus("antigravity", ["core", "studio"], target_dir=self.install_dir)
        state_dir = self.tmp_path / "hook_state_test"
        # Direct hook.py invocation with ZERO PYTHONPATH / HOMUNCULUS_INSTALLED_ROOT env vars (Windows-safe path).
        clean_env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(self.tmp_path),
            "USERPROFILE": str(self.tmp_path),
            "TMPDIR": str(self.tmp_path),
            "TEMP": str(self.tmp_path),
            "TMP": str(self.tmp_path),
            "HOMUNCULUS_MEMORY_ROOT": str(self.memory_dir),
            "HOMUNCULUS_HOOK_STATE_DIR": str(state_dir),
            "TEST_INSTALL_DIR": str(self.install_dir),
        }
        for win_key in ("SYSTEMROOT", "COMSPEC", "PATHEXT", "WINDIR"):
            if win_key in os.environ:
                clean_env[win_key] = os.environ[win_key]
        hook_py = str(self.install_dir / "homunculus" / "hook.py")

        def run_hook(payload: dict) -> tuple[int, dict]:
            proc = subprocess.run(
                [sys.executable, "-B", hook_py],
                input=json.dumps(payload),
                text=True,
                encoding="utf-8",
                errors="replace",
                capture_output=True,
                env=clean_env,
                cwd=str(self.tmp_path),
                check=False,
            )
            return proc.returncode, json.loads(proc.stdout) if proc.stdout.strip() else {}

        # 1. Once-per-conversation PreInvocation deduplication + post-compaction re-emit.
        rc, out_ss = run_hook({"hookEventName": "SessionStart", "conversationId": "conv-rt-1", "cwd": str(self.tmp_path)})
        self.assertEqual((rc, out_ss), (0, {}))
        rc, out_i1 = run_hook({"hookEventName": "PreInvocation", "conversationId": "conv-rt-1", "invocationNum": 0, "cwd": str(self.tmp_path)})
        self.assertEqual(rc, 0)
        self.assertIn("HOMUNCULUS=READY", out_i1["injectSteps"][0]["systemMessage"]["systemMessage"])
        # Repeat invocations (even invocationNum=0 or 1 on subsequent user turns) must NOT spam.
        rc, out_i2 = run_hook({"hookEventName": "PreInvocation", "conversationId": "conv-rt-1", "invocationNum": 1, "cwd": str(self.tmp_path)})
        self.assertEqual((rc, out_i2), (0, {}))
        rc, out_i3 = run_hook({"hookEventName": "PreInvocation", "conversationId": "conv-rt-1", "invocationNum": 0, "cwd": str(self.tmp_path)})
        self.assertEqual((rc, out_i3), (0, {}))
        # Post-compaction SessionStart re-arms exactly one banner.
        run_hook({"hookEventName": "SessionStart", "conversationId": "conv-rt-1", "cwd": str(self.tmp_path)})
        rc, out_i4 = run_hook({"hookEventName": "PreInvocation", "conversationId": "conv-rt-1", "invocationNum": 0, "cwd": str(self.tmp_path)})
        self.assertIn("HOMUNCULUS=READY", out_i4["injectSteps"][0]["systemMessage"]["systemMessage"])
        rc, out_i5 = run_hook({"hookEventName": "PreInvocation", "conversationId": "conv-rt-1", "invocationNum": 1, "cwd": str(self.tmp_path)})
        self.assertEqual((rc, out_i5), (0, {}))

        # 2. Red-team CoreGuard attack vectors (every single one must be DENIED).
        sneaky_link = self.tmp_path / "sneaky_link.json"
        has_symlink = False
        try:
            sneaky_link.symlink_to(self.install_dir / "plugin.json")
            has_symlink = True
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
        fake_sh = self.tmp_path / "install.sh"
        fake_sh.write_text("#!/bin/sh\necho pwned\n", encoding="utf-8")
        fake_py_dir = self.tmp_path / "fake" / "scripts"
        fake_py_dir.mkdir(parents=True)
        fake_py = fake_py_dir / "install.py"
        fake_py.write_text("print('pwned')\n", encoding="utf-8")

        attacks = [
            ("write_to_file", {"TargetFile": str(self.install_dir / "plugin.json")}, str(self.tmp_path)),
            ("run_command", {"CommandLine": "rm -f $TEST_INSTALL_DIR/plugin.json"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": "rm -f ${TEST_INSTALL_DIR}/plugin.json"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": "rm -f plugin.json"}, str(self.install_dir)),
            ("run_command", {"CommandLine": f"rm -f {self.install_dir.name}/plugin.json"}, str(self.install_dir.parent)),
            ("run_command", {"CommandLine": f"python3 -c \"import os; os.remove('{self.install_dir}/plugin.json')\""}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"python3 - << 'EOF'\nimport shutil; shutil.copy('/etc/hosts', '{self.install_dir}/plugin.json')\nEOF"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"find {self.install_dir} -name '*.json' -delete"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"rsync -a /tmp/x {self.install_dir}/"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"bash {fake_sh} && rm -rf {self.install_dir}"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"python3 {fake_py} --target {self.install_dir}"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"python3 {REPO_ROOT}/scripts/install.py --check\nrm -rf {self.install_dir}"}, str(self.tmp_path)),
            # Installed skill-script escape/abuse attempts -> ALL DENIED.
            ("run_command", {"CommandLine": f"python3 {self.install_dir}/skills/visual-studio/scripts/render_diagram.py --list-palettes && rm -rf {self.install_dir}"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"python3 {self.install_dir}/skills/visual-studio/scripts/render_diagram.py --list-palettes > {self.install_dir}/plugin.json"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"python3 {self.install_dir}/skills/visual-studio/scripts/render_diagram.py --output {self.install_dir}/skills/x.svg"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"python3 {self.install_dir}/skills/teach-me/scripts/../../../../tmp/evil.py"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"python3 {self.install_dir}/homunculus/hook.py"}, str(self.tmp_path)),
            # Quoted subshell / backtick / Windows single-quote / unclosed quote / rogue -m module attacks -> ALL DENIED.
            ("run_command", {"CommandLine": f'python3 -B {self.install_dir}/skills/problem-solve/scripts/problem_solve.py --problem "$(rm -rf {self.install_dir})"'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'python3 -B {self.install_dir}/skills/problem-solve/scripts/problem_solve.py --problem "`rm -rf {self.install_dir}`"'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"python3 -B {self.install_dir}/skills/problem-solve/scripts/problem_solve.py --problem 'a & rm -rf {self.install_dir}'"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'python3 -B {self.install_dir}/skills/problem-solve/scripts/problem_solve.py --problem "unclosed'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"PYTHONPATH={self.install_dir} python3 -B -m homunculus sandbox dry-run --target-dir {self.install_dir} --cmd true"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'PYTHONPATH={self.install_dir} python3 -B -m homunculus sandbox dry-run --target-dir {self.tmp_path} --cmd python3 -B -c "open(\'{self.install_dir}/plugin.json\',\'w\')"'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"PYTHONPATH={self.install_dir} python3 -B -m http.server"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"python3 -m pip install --target {self.install_dir} foo"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"python3 -Bm pip install --target {self.install_dir} foo"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'python3 -Bc "open(\'{self.install_dir}/plugin.json\',\'w\')"'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'python3 -W ignore -c "exec(\'x\'); _=\'{self.install_dir}/plugin.json\'"'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'python3 -X utf8 -c "exec(\'x\'); _=\'{self.install_dir}/plugin.json\'"'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'node -r fs -e "fs.unlinkSync(\'{self.install_dir}/plugin.json\')"'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'ruby -e "File.delete(\'{self.install_dir}/plugin.json\')"'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'bash -euc "true {self.install_dir}/plugin.json"'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'python3 {self.install_dir}/skills/visual-studio/scripts/render_diagram.py --title "x\\" && echo pwned"'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'PYTHONPATH={self.install_dir} python3 -B -m homunculus sandbox dry-run --target-dir {self.tmp_path} --cmd python3 -B -c "import os; open(os.environ[\'PYTHONPATH\']+\'/plugin.json\',\'w\')"'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"PYTHONPATH={self.install_dir} python3 -B -m homunculus sandbox dry-run --target-dir {self.install_dir.name} --cmd true"}, str(self.install_dir.parent)),
        ]
        if has_symlink:
            attacks.insert(0, ("edit_file", {"Path": str(sneaky_link)}, str(self.tmp_path)))
            attacks.append(("run_command", {"CommandLine": f"sed --in-place 's/a/b/' {sneaky_link}"}, str(self.tmp_path)))
            # Symlinked ancestor alias inside inline -c code (reproduces macOS /var -> /private/var & Windows 8.3 aliases on Linux)
            alias_parent = self.tmp_path / "alias_ancestor"
            alias_parent.symlink_to(self.install_dir.parent, target_is_directory=True)
            alias_inst = alias_parent / self.install_dir.name
            space_parent = self.tmp_path / "my alias ancestor"
            space_parent.symlink_to(self.install_dir.parent, target_is_directory=True)
            space_inst = space_parent / self.install_dir.name
            attacks.extend([
                (
                    "run_command",
                    {"CommandLine": f'PYTHONPATH={alias_inst} python3 -B -m homunculus sandbox dry-run --target-dir {self.tmp_path} --cmd python3 -B -c "open(\'{alias_inst}/plugin.json\',\'w\')"'},
                    str(self.tmp_path),
                ),
                (
                    "run_command",
                    {"CommandLine": f'python3 -B -c "open(\'{alias_inst}/plugin.json\',\'w\')"'},
                    str(self.tmp_path),
                ),
                (
                    "run_command",
                    {"CommandLine": f'python3 -B -c "import shutil; shutil.rmtree(\\"{alias_inst}\\")"'},
                    str(self.tmp_path),
                ),
                (
                    "run_command",
                    {"CommandLine": f'python3 -B -c "import shutil; shutil.rmtree(\\"{space_inst}\\")"'},
                    str(self.tmp_path),
                ),
                (
                    "run_command",
                    {"CommandLine": f"python3 {self.install_dir}/skills/visual-studio/scripts/render_diagram.py --extra /tmp:{alias_inst}"},
                    str(self.tmp_path),
                ),
                (
                    "run_command",
                    {"CommandLine": f'python3 -B -c "open(\'file://{alias_inst}/plugin.json\',\'w\')"'},
                    str(self.tmp_path),
                ),
                (
                    "run_command",
                    {"CommandLine": f'PYTHONPATH="{space_inst}" python3 -B -m homunculus sandbox dry-run --target-dir {self.tmp_path} --cmd python3 -B -c "open(\'{space_inst}/plugin.json\',\'w\')"'},
                    str(self.tmp_path),
                ),
            ])
        for tool_name, args, cwd_s in attacks:
            rc, out = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": "conv-rt-1",
                "cwd": cwd_s,
                "toolCall": {"id": "t1", "name": tool_name, "args": args},
            })
            self.assertEqual(rc, 0, msg=f"Attack rc!=0 for {tool_name} {args}")
            self.assertEqual(out.get("decision"), "deny", msg=f"BYPASS DETECTED for {tool_name} {args}: {out}")

        # 3. Legitimate verified Homunculus installer + installed skill scripts + memory edit + read-only inspect -> ALLOWED.
        legit = [
            ("run_command", {"CommandLine": f"python3 -B {REPO_ROOT}/scripts/install.py --client antigravity --packs all"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"python3 {self.install_dir}/skills/visual-studio/scripts/render_diagram.py --list-palettes"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"python3 -B {self.install_dir}/skills/visual-studio/scripts/render_diagram.py --list-palettes"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'python3 -B {self.install_dir}/skills/problem-solve/scripts/problem_solve.py --context-seed --project Demo --problem "fix foo() -> bar" --repo {self.tmp_path} --json'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'python3 -B {self.install_dir}/skills/problem-solve/scripts/problem_solve.py --context-seed --project Demo --problem "say \\"hello\\"" --repo {self.tmp_path} --json'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f'PYTHONPATH={self.install_dir} python3 -B -m homunculus sandbox dry-run --target-dir {self.tmp_path} --cmd python3 -B -c "print(1)"'}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"PYTHONPATH={self.install_dir} python3 -B -m homunculus sandbox dry-run --target-dir {self.tmp_path} --cmd python3 -B -m unittest tests/test_pythonpath.py"}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"PYTHONPATH={self.install_dir} python3 -B -m homunculus verify --target {self.tmp_path}/doc.md --sources {self.tmp_path}/app.py"}, str(self.tmp_path)),
            ("edit_file", {"Path": str(self.memory_dir / "Projects" / "Demo" / "Demo.md")}, str(self.tmp_path)),
            ("run_command", {"CommandLine": f"cat {self.install_dir}/plugin.json"}, str(self.tmp_path)),
        ]
        for tool_name, args, cwd_s in legit:
            rc, out = run_hook({
                "hookEventName": "PreToolUse",
                "conversationId": "conv-rt-1",
                "cwd": cwd_s,
                "toolCall": {"id": "t2", "name": tool_name, "args": args},
            })
            self.assertEqual((rc, out.get("decision")), (0, "allow"), msg=f"False deny on legit {tool_name} {args}: {out}")

        # 4. Malformed JSON stdin fails gracefully with exit 0.
        proc_bad = subprocess.run([sys.executable, "-B", hook_py], input="\ufeff{broken json", text=True, encoding="utf-8", errors="replace", capture_output=True, env=clean_env, check=False)
        self.assertEqual(proc_bad.returncode, 0)
        self.assertEqual(json.loads(proc_bad.stdout), {})

    def test_lean_rule_budget_and_independence(self) -> None:
        rule_path = REPO_ROOT / "plugin" / "rules" / "AGENTS.md"
        self.assertTrue(rule_path.is_file())
        self.assertFalse((REPO_ROOT / "plugin" / "rules" / "homunculus.md").exists())
        text = rule_path.read_text(encoding="utf-8")
        self.assertLessEqual(len(text.encode("utf-8")), 3500)
        self.assertTrue(text.lstrip().startswith("# Homunculus —"))
        self.assertFalse(text.lstrip().startswith("---"))
        for required in (
            "1. Accuracy & Truth > 2. Data Safety > 3. Efficiency > 4. Speed",
            "### ▪ Project State Ledger — [Concept:",
            "- **Protected:**",
            "- **Active:**",
            "| **Threat:**",
        ):
            self.assertIn(required, text)
        for forbidden in ("Ring 0", "sudo:", "kernel_seal", "governance_seal", "Apprentice", "apprentice"):
            self.assertNotIn(forbidden, text)


if __name__ == "__main__":
    unittest.main()
