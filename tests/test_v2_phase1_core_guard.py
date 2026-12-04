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
        self.assertEqual(parse_packs("studio"), ["core", "studio"])
        self.assertEqual(parse_packs("all"), ["core", "studio", "hardware", "learning", "voice"])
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
        self.assertTrue((self.install_dir / "rules" / "homunculus.md").is_file())
        self.assertTrue((self.install_dir / ".homunculus-manifest.json").is_file())

        # Verify no unrendered template placeholders.
        hooks_text = (self.install_dir / "hooks.json").read_text(encoding="utf-8")
        mcp_text = (self.install_dir / "mcp_config.json").read_text(encoding="utf-8")
        self.assertNotIn("{{", hooks_text)
        self.assertNotIn("{{", mcp_text)
        self.assertIn("homunculus-guard", hooks_text)
        self.assertNotIn("apprentice", hooks_text.lower())

        # Verify installed files are read-only (0444) while source repo stays writable.
        installed_rule = self.install_dir / "rules" / "homunculus.md"
        self.assertFalse(bool(installed_rule.stat().st_mode & stat.S_IWUSR))
        src_rule = REPO_ROOT / "plugin" / "rules" / "homunculus.md"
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
                "tool_input": {"Path": str(self.install_dir / "rules" / "homunculus.md")},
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
                "tool_input": {"CommandLine": f"rm -rf {self.install_dir}/rules/homunculus.md"},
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
                "tool_input": {"Path": str(self.install_dir / "rules" / "homunculus.md")},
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

        proc = subprocess.run(
            [sys.executable, "-B", "-m", "homunculus", "hook"],
            input=json.dumps({"hook_event_name": "SessionStart", "cwd": str(self.tmp_path)}),
            text=True,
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
            capture_output=True,
            env=env,
            check=False,
        )
        self.assertEqual(proc_blk.returncode, 2)
        payload = json.loads(proc_blk.stdout)
        self.assertEqual(payload["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_lean_rule_budget_and_independence(self) -> None:
        rule_path = REPO_ROOT / "plugin" / "rules" / "homunculus.md"
        text = rule_path.read_text(encoding="utf-8")
        self.assertLessEqual(len(text.encode("utf-8")), 3500)
        for forbidden in ("Ring 0", "sudo:", "kernel_seal", "governance_seal", "Apprentice", "apprentice"):
            self.assertNotIn(forbidden, text)


if __name__ == "__main__":
    unittest.main()
