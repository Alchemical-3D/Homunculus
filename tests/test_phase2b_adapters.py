#!/usr/bin/env python3
"""Unit tests for Phase 2B — Harness-Agnostic Client Adapters & Context-Ignore Bindings."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "skills" / "skill-architect" / "scripts"))

import audit_data_boundary  # noqa: E402
import audit_portability  # noqa: E402
import audit_skill_hygiene  # noqa: E402
import build_adapters  # noqa: E402


class TestPhase2BAdapters(unittest.TestCase):
    def test_reference_repo_adapters_exist_and_contain_governing_priority_law(self) -> None:
        generated = build_adapters.build_reference_adapters_in_repo(REPO_ROOT)
        total_files = sum(len(v) for v in generated.values())
        self.assertGreaterEqual(total_files, 10)

        agents_md = REPO_ROOT / "adapters" / "agents_md" / "AGENTS.md"
        claude_md = REPO_ROOT / "adapters" / "claude_code" / "CLAUDE.md"
        claude_settings = REPO_ROOT / "adapters" / "claude_code" / "settings.json"
        agy_hooks = REPO_ROOT / "adapters" / "antigravity" / "hooks.json"
        cowork_readme = REPO_ROOT / "adapters" / "claude_cowork" / "README.md"
        cursor_rules_dir = REPO_ROOT / "adapters" / "cursor" / "rules"

        for p in (agents_md, claude_md, claude_settings, agy_hooks, cowork_readme):
            self.assertTrue(p.exists(), f"Missing generated adapter file: {p}")

        agents_text = agents_md.read_text(encoding="utf-8")
        self.assertIn("1. Accuracy & Truth", agents_text)
        self.assertIn("2. Efficiency", agents_text)
        self.assertNotIn("2. Portability", agents_text)
        self.assertIn("addons/", agents_text)

        # Verify pre-commit.sh uses valid sync_memory.py flags (--memory-root ... --audit) and voice addon uses --workspace
        pre_commit_sh = (REPO_ROOT / "templates" / "hooks" / "pre-commit.sh").read_text(encoding="utf-8")
        self.assertIn("--memory-root", pre_commit_sh)
        self.assertIn("--audit", pre_commit_sh)
        self.assertNotIn("--vault", pre_commit_sh)

        voice_skill_path = REPO_ROOT / "addons" / "author-voice-cadence" / "SKILL.md"
        if voice_skill_path.is_file():
            voice_skill = voice_skill_path.read_text(encoding="utf-8")
            self.assertIn("build_adapters.py --workspace", voice_skill)
            self.assertNotIn("build_adapters.py --target", voice_skill)

        settings_payload = json.loads(claude_settings.read_text(encoding="utf-8"))
        self.assertEqual(settings_payload.get("hooks"), {})

        mdc_files = sorted(cursor_rules_dir.glob("homunculus-*.mdc"))
        self.assertEqual(len(mdc_files), 3)
        for mdc in mdc_files:
            content = mdc.read_text(encoding="utf-8")
            self.assertTrue(content.startswith("---\n"))
            self.assertIn("alwaysApply: true", content)

    def test_workspace_adapter_wiring_and_git_hooks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "workspace"
            (ws / ".git" / "hooks").mkdir(parents=True, exist_ok=True)

            result = build_adapters.apply_workspace_adapters(
                workspace_dir=ws,
                fw_root=REPO_ROOT,
                clients=list(build_adapters.SUPPORTED_CLIENTS),
                prefer_copy=True,
                install_git_hooks=True,
                package_cowork_zips=True,
            )
            self.assertGreaterEqual(result["installed_count"], 10)
            self.assertTrue((ws / "AGENTS.md").exists())
            self.assertTrue((ws / "CLAUDE.md").exists())
            self.assertTrue((ws / ".claude" / "settings.json").exists())
            self.assertTrue((ws / ".cursor" / "rules" / "homunculus-co-engineering-partner.mdc").exists())
            self.assertTrue((ws / ".cursorignore").exists())
            self.assertTrue((ws / ".claudeignore").exists())
            self.assertTrue((ws / ".geminiignore").exists())
            self.assertTrue((ws / ".homunculus_cowork_bundles" / "skill-architect.zip").exists())
            self.assertTrue((ws / ".git" / "hooks" / "pre-commit").exists())
            self.assertTrue((ws / ".git" / "hooks" / "pre-push").exists())

    def test_install_sh_client_and_hooks_integration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws_cli"
            (ws / ".git" / "hooks").mkdir(parents=True, exist_ok=True)
            proc = subprocess.run(
                [
                    "bash",
                    str(REPO_ROOT / "install.sh"),
                    "--workspace",
                    str(ws),
                    "--client",
                    "cursor",
                    "--prefer-copy",
                    "--install-git-hooks",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)
            self.assertTrue((ws / ".homunculus.json").exists())
            self.assertTrue((ws / ".cursor" / "rules" / "homunculus-verifiable-accuracy.mdc").exists())
            self.assertTrue((ws / ".git" / "hooks" / "pre-commit").exists())

    def test_repo_portability_data_boundary_and_skill_hygiene_remain_clean(self) -> None:
        port_report = audit_portability.audit_repository(REPO_ROOT)
        self.assertEqual(port_report["status"], "PASS", msg=str(port_report.get("violations")))

        boundary_violations = audit_data_boundary.audit_worktree(REPO_ROOT, "cleanroom")
        self.assertEqual(boundary_violations, [], msg=str(boundary_violations))

        hygiene_report = audit_skill_hygiene.run_audit(
            REPO_ROOT, REPO_ROOT / "rules", REPO_ROOT / "skills"
        )
        self.assertEqual(hygiene_report["load_bearing_defects"], [], msg=str(hygiene_report["load_bearing_defects"]))
        self.assertEqual(hygiene_report["turn_waste_hazards"], [], msg=str(hygiene_report["turn_waste_hazards"]))
        self.assertEqual(hygiene_report["orphan_candidates"], [], msg=str(hygiene_report["orphan_candidates"]))

    def test_optional_addon_removal_resilience_and_cli_normalization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            import shutil
            fw_copy = Path(tmp) / "HomunculusCopy"
            ws_copy = Path(tmp) / "ConsumerWS"
            ws_copy.mkdir(parents=True, exist_ok=True)
            shutil.copytree(REPO_ROOT / "rules", fw_copy / "rules")
            shutil.copytree(REPO_ROOT / "skills", fw_copy / "skills")
            shutil.copytree(REPO_ROOT / "scripts", fw_copy / "scripts")
            shutil.copytree(REPO_ROOT / "templates", fw_copy / "templates")
            # Intentionally omit addons/ entirely to simulate complete deletion of optional modules
            proc = subprocess.run(
                [
                    sys.executable,
                    str(fw_copy / "scripts" / "build_adapters.py"),
                    "--homunculus-root",
                    str(fw_copy),
                    "--workspace",
                    str(ws_copy),
                    "--harness",
                    "claude-code",
                    "--prefer-copy",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)
            claude_md = (ws_copy / "CLAUDE.md").read_text(encoding="utf-8")
            self.assertIn("No dormant add-ons currently installed", claude_md)
            self.assertNotIn("addons/author-voice-cadence/SKILL.md", claude_md)

            hygiene_report = audit_skill_hygiene.run_audit(
                fw_copy, fw_copy / "rules", fw_copy / "skills"
            )
            self.assertEqual(hygiene_report["load_bearing_defects"], [])

            # Also test CRACK-05 (PF-31): promoting an addon to skills/ then demoting back to addons/ prunes .agents/skills/
            sample_addon = fw_copy / "addons" / "sample-addon"
            sample_addon.mkdir(parents=True, exist_ok=True)
            (sample_addon / "SKILL.md").write_text("---\nname: sample-addon\ndescription: sample\n---\n# Sample\n", encoding="utf-8")
            shutil.copytree(sample_addon, fw_copy / "skills" / "sample-addon")
            build_adapters.apply_workspace_adapters(
                workspace_dir=ws_copy,
                fw_root=fw_copy,
                clients=["antigravity"],
                prefer_copy=True,
            )
            self.assertTrue((ws_copy / ".agents" / "skills" / "sample-addon").is_dir())
            # Demote by removing from skills/ while keeping in addons/
            shutil.rmtree(fw_copy / "skills" / "sample-addon")
            build_adapters.apply_workspace_adapters(
                workspace_dir=ws_copy,
                fw_root=fw_copy,
                clients=["antigravity"],
                prefer_copy=True,
            )
            self.assertFalse((ws_copy / ".agents" / "skills" / "sample-addon").exists())


if __name__ == "__main__":
    unittest.main()
