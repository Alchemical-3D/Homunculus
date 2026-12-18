"""Phase 4 verification tests: multi-client packaging, packs, co-existence, portability, and boundary."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from homunculus import __version__ as HOMUNCULUS_VERSION
from homunculus.config import PACK_SKILLS, parse_packs
from homunculus.safety import audit_repository, scan_paths
from scripts.install import (
    _probe_repo_git,
    clean_legacy_antigravity_symlinks,
    inspect_installs,
    install_homunculus,
    main as install_main,
    sync_installed_homunculus,
    uninstall_homunculus,
)


class TestHomunculusV2Phase4Packaging(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="homunculus_v2_p4_")
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_all_packs_install_and_diff_aware_upgrade_skips_unchanged(self) -> None:
        dest = self.tmp_path / "plugins" / "homunculus"
        packs = parse_packs("all")
        res1 = install_homunculus("antigravity", packs, target_dir=dest)
        self.assertEqual(res1["missing_skills"], [])
        expected_skills = [s for p in packs for s in PACK_SKILLS[p]]
        self.assertEqual(res1["skills"], expected_skills)
        self.assertFalse(res1["skipped_unchanged"])

        # Second identical install skips inode swap cleanly (LL-HOST-01).
        inode_before = dest.stat().st_ino
        res2 = install_homunculus("antigravity", packs, target_dir=dest)
        self.assertTrue(res2["skipped_unchanged"])
        self.assertEqual(dest.stat().st_ino, inode_before)
        uninstall_homunculus("antigravity", target_dir=dest)

    def test_cursor_claude_and_generic_adapter_exports(self) -> None:
        ws = self.tmp_path / "ws"
        ws.mkdir()

        cursor_dir = self.tmp_path / "cursor_hom"
        install_homunculus("cursor", ["core"], target_dir=cursor_dir, workspace_dir=ws)
        mdc = ws / ".cursor" / "rules" / "homunculus.mdc"
        self.assertTrue(mdc.is_file())
        self.assertIn("alwaysApply: true", mdc.read_text(encoding="utf-8"))
        uninstall_homunculus("cursor", target_dir=cursor_dir)

        claude_dir = self.tmp_path / "claude_hom"
        install_homunculus("claude", ["core"], target_dir=claude_dir)
        claude_hooks = json.loads((claude_dir / "hooks.json").read_text(encoding="utf-8"))
        self.assertIn("hooks", claude_hooks)
        self.assertIn("PreToolUse", claude_hooks["hooks"])
        uninstall_homunculus("claude", target_dir=claude_dir)

        gen_dir = self.tmp_path / "gen_hom"
        install_homunculus("generic", ["core"], target_dir=gen_dir, workspace_dir=ws)
        self.assertTrue((ws / "AGENTS.md").is_file())
        uninstall_homunculus("generic", target_dir=gen_dir)

    def test_clean_legacy_symlinks_preserves_unrelated_skills_and_plugins(self) -> None:
        cfg = self.tmp_path / "gemini_config"
        (cfg / "rules").mkdir(parents=True)
        (cfg / "skills").mkdir(parents=True)
        (cfg / "plugins" / "apprentice").mkdir(parents=True)

        fake_old = self.tmp_path / "OldHomunculus" / "rules"
        fake_old.mkdir(parents=True)
        (fake_old / "co-engineering-partner.md").write_text("old", encoding="utf-8")

        fake_other = self.tmp_path / "OtherTool" / "gmail-skill"
        fake_other.mkdir(parents=True)

        try:
            os.symlink(fake_old / "co-engineering-partner.md", cfg / "rules" / "co-engineering-partner.md")
            os.symlink(fake_other, cfg / "skills" / "gmail-workspace-assistant")
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("Windows SeCreateSymbolicLinkPrivilege not held in this environment")
            raise

        removed = clean_legacy_antigravity_symlinks(config_root=cfg, dry_run=False)
        self.assertEqual(len(removed), 1)
        self.assertFalse((cfg / "rules" / "co-engineering-partner.md").exists())
        self.assertTrue((cfg / "skills" / "gmail-workspace-assistant").is_symlink())
        self.assertTrue((cfg / "plugins" / "apprentice").is_dir())

    def test_side_by_side_plugin_namespace_isolation(self) -> None:
        plugins_dir = self.tmp_path / "plugins"
        hom_dir = plugins_dir / "homunculus"
        install_homunculus("antigravity", ["core"], target_dir=hom_dir)

        hom_hooks = json.loads((hom_dir / "hooks.json").read_text(encoding="utf-8"))
        hom_mcp = json.loads((hom_dir / "mcp_config.json").read_text(encoding="utf-8"))
        self.assertEqual(list(hom_hooks.keys()), ["homunculus-guard"])
        self.assertEqual(list(hom_mcp["mcpServers"].keys()), ["homunculus"])
        # Antigravity auto-injects plugin/rules/AGENTS.md (distinct resolved path from sibling plugins)
        # while custom-named rules/homunculus.md without frontmatter would silently drop to manual.
        self.assertTrue((hom_dir / "rules" / "AGENTS.md").is_file())
        self.assertFalse((hom_dir / "rules" / "homunculus.md").exists())
        uninstall_homunculus("antigravity", target_dir=hom_dir)

    def test_v2_portability_and_boundary_cleanroom_gates(self) -> None:
        # Audit all shipped v2 package, plugin, core/pack skill, docs, and template surfaces.
        for sub in ("homunculus", "scripts", "plugin", "skills/core", "skills/packs", "docs", "templates"):
            res = audit_repository(REPO_ROOT / sub)
            self.assertEqual(res["violations"], [], msg=f"Portability violations in {sub}: {res['violations']}")

        key_files = [
            REPO_ROOT / "scripts" / "install.py",
            REPO_ROOT / "install.sh",
            REPO_ROOT / "install.ps1",
            REPO_ROOT / "HOMUNCULUS_START_HERE.md",
            REPO_ROOT / "HOMUNCULUS_UPDATE.md",
            REPO_ROOT / "README.md",
            REPO_ROOT / "plugin" / "rules" / "AGENTS.md",
        ]
        bnd = scan_paths(key_files, compartment="cleanroom")
        self.assertEqual(bnd["status"], "ok", msg=f"Boundary findings: {bnd['findings']}")

    def test_inspect_and_sync_installed_preserve_client_packs(self) -> None:
        fake_home = self.tmp_path / "home"
        fake_home.mkdir()
        ag_dest = fake_home / ".gemini" / "config" / "plugins" / "homunculus"
        cl_dest = fake_home / ".claude" / "plugins" / "homunculus"

        # Empty home reports 0 clients cleanly.
        empty_info = inspect_installs(home=fake_home)
        self.assertEqual(empty_info["installed_clients"], [])
        self.assertEqual(empty_info["repo_version"], HOMUNCULUS_VERSION)
        self.assertIn("git_tag", empty_info)
        empty_sync = sync_installed_homunculus(home=fake_home, dry_run=True)
        self.assertEqual(empty_sync["status"], "no_installed_clients")

        # Install two clients with distinct pack selections.
        install_homunculus("antigravity", parse_packs("core,studio"), target_dir=ag_dest)
        install_homunculus("claude", parse_packs("core,hardware"), target_dir=cl_dest)

        inv = inspect_installs(home=fake_home)
        by_client = {c["client"]: c for c in inv["installed_clients"]}
        self.assertEqual(set(by_client.keys()), {"antigravity", "claude"})
        self.assertEqual(by_client["antigravity"]["installed_packs"], ["core", "studio"])
        self.assertEqual(by_client["claude"]["installed_packs"], ["core", "hardware"])
        self.assertTrue(by_client["antigravity"]["in_sync"])
        self.assertTrue(by_client["claude"]["installed_read_only"])

        # Dry-run sync makes 0 mutations and preserves each client's packs.
        dry = sync_installed_homunculus(home=fake_home, dry_run=True)
        self.assertEqual(dry["status"], "dry_run")
        dry_by_client = {r["client"]: r for r in dry["results"]}
        self.assertEqual(dry_by_client["antigravity"]["packs"], ["core", "studio"])
        self.assertEqual(dry_by_client["claude"]["packs"], ["core", "hardware"])

        # Live sync skips inode swap cleanly when already identical.
        live = sync_installed_homunculus(home=fake_home, dry_run=False)
        self.assertEqual(live["status"], "synced")
        self.assertTrue(all(r["skipped_unchanged"] for r in live["results"]))

        # Mutual-exclusion CLI guards fail closed.
        self.assertEqual(install_main(["--inspect", "--sync-installed"]), 2)
        self.assertEqual(install_main(["--inspect", "--uninstall"]), 2)
        self.assertEqual(install_main(["--uninstall", "--sync-installed"]), 2)

        uninstall_homunculus("antigravity", target_dir=ag_dest)
        uninstall_homunculus("claude", target_dir=cl_dest)

    def test_claude_global_rules_export_uninstall_and_client_next_steps(self) -> None:
        fake_home = self.tmp_path / "claude_home"
        cl_dest = fake_home / ".claude" / "plugins" / "homunculus"
        cl_global_rule = fake_home / ".claude" / "rules" / "homunculus.md"

        # 1. Standard ~/.claude/plugins/homunculus auto-exports ~/.claude/rules/homunculus.md.
        res = install_homunculus("claude", ["core"], target_dir=cl_dest)
        self.assertTrue(cl_global_rule.is_file())
        self.assertIn("### ▪ Project State Ledger", cl_global_rule.read_text(encoding="utf-8"))
        self.assertIn(str(cl_global_rule), res["exported_adapters"])
        self.assertEqual(res["next_steps"], [])

        # 2. If global rule is removed externally, re-install does NOT skip as unchanged and restores it.
        cl_global_rule.unlink()
        res_restore = install_homunculus("claude", ["core"], target_dir=cl_dest)
        self.assertFalse(res_restore["skipped_unchanged"])
        self.assertTrue(cl_global_rule.is_file())

        # 3. Clean uninstall removes managed ~/.claude/rules/homunculus.md even if --client defaulted to antigravity.
        unres = uninstall_homunculus("antigravity", target_dir=cl_dest)
        self.assertTrue(unres["removed"])
        self.assertIn(str(cl_global_rule), unres["removed_adapters"])
        self.assertFalse(cl_global_rule.exists())

        # 4. Non-destructive preservation: user-authored ~/.claude/rules/homunculus.md is never clobbered.
        cl_global_rule.parent.mkdir(parents=True, exist_ok=True)
        cl_global_rule.write_text("# My Custom Claude Rule\nKeep intact.\n", encoding="utf-8")
        res_custom = install_homunculus("claude", ["core"], target_dir=cl_dest)
        self.assertEqual(cl_global_rule.read_text(encoding="utf-8"), "# My Custom Claude Rule\nKeep intact.\n")
        alt_rule = fake_home / ".claude" / "rules" / "homunculus_v2.md"
        self.assertTrue(alt_rule.is_file())
        self.assertIn(str(cl_global_rule), res_custom.get("preserved_existing_files", []))

        # Even if user later replaces the managed alt_rule with custom content, re-install/upgrade & uninstall preserve both.
        alt_rule.write_text("# User Customized Notes\nDo not delete.\n", encoding="utf-8")
        res_both_custom = install_homunculus("claude", ["core", "studio"], target_dir=cl_dest)
        self.assertEqual(cl_global_rule.read_text(encoding="utf-8"), "# My Custom Claude Rule\nKeep intact.\n")
        self.assertEqual(alt_rule.read_text(encoding="utf-8"), "# User Customized Notes\nDo not delete.\n")
        self.assertIn(str(alt_rule), res_both_custom.get("preserved_existing_files", []))
        unres2 = uninstall_homunculus("claude", target_dir=cl_dest)
        self.assertEqual(unres2["removed_adapters"], [])
        self.assertTrue(alt_rule.is_file())
        self.assertTrue(cl_global_rule.is_file())

        # 5. Workspace export for Claude + next_steps reminders when --workspace is omitted for Cursor/Generic.
        ws = self.tmp_path / "ws_rules"
        ws.mkdir()
        cl_custom_dest = self.tmp_path / "custom_claude_hom"
        res_cl_ws = install_homunculus("claude", ["core"], target_dir=cl_custom_dest, workspace_dir=ws)
        self.assertTrue((ws / ".claude" / "rules" / "homunculus.md").is_file())
        self.assertEqual(res_cl_ws["next_steps"], [])
        uninstall_homunculus("claude", target_dir=cl_custom_dest)

        cur_dest = self.tmp_path / "cur_no_ws"
        res_cur = install_homunculus("cursor", ["core"], target_dir=cur_dest)
        self.assertTrue(any("--workspace" in s for s in res_cur["next_steps"]))
        uninstall_homunculus("cursor", target_dir=cur_dest)

        gen_dest = self.tmp_path / "gen_no_ws"
        res_gen = install_homunculus("generic", ["core"], target_dir=gen_dest)
        self.assertTrue(any("--workspace" in s for s in res_gen["next_steps"]))
        uninstall_homunculus("generic", target_dir=gen_dest)

    def test_resolve_all_optional_pack_scripts(self) -> None:
        from homunculus.packs import _PACK_SCRIPTS, resolve_pack_script

        for key in _PACK_SCRIPTS:
            found = resolve_pack_script(key)
            self.assertIsNotNone(found, msg=f"Pack script not resolved for key={key!r}")
            assert found is not None
            self.assertTrue(found.is_file(), msg=f"Pack script missing on disk: {found}")


    def test_probe_repo_git_reports_exact_git_tag(self) -> None:
        # Archive directory without .git reports install_method=archive and git_tag=None.
        arch_dir = self.tmp_path / "archive_copy"
        arch_dir.mkdir()
        arch_info = _probe_repo_git(arch_dir)
        self.assertEqual(arch_info["install_method"], "archive")
        self.assertIsNone(arch_info["git_tag"])

        # Tagged git checkout reports git_tag cleanly even in detached HEAD state.
        repo = self.tmp_path / "tagged_repo"
        repo.mkdir()
        env = {
            **os.environ,
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.com",
        }
        subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True, env=env)
        (repo / "README.md").write_text("hello\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True, env=env)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "init"], check=True, env=env)
        untagged = _probe_repo_git(repo)
        self.assertEqual(untagged["install_method"], "git")
        self.assertIsNone(untagged["git_tag"])

        subprocess.run(["git", "-C", str(repo), "tag", "r9.9.9"], check=True, env=env)
        subprocess.run(["git", "-C", str(repo), "checkout", "-q", "r9.9.9"], check=True, env=env)
        tagged = _probe_repo_git(repo)
        self.assertEqual(tagged["install_method"], "git")
        self.assertEqual(tagged["git_branch"], "HEAD")
        self.assertEqual(tagged["git_tag"], "r9.9.9")

    def test_sync_installed_refreshes_stale_manifest_git_sha_when_files_match(self) -> None:
        fake_home = self.tmp_path / "sha_home"
        fake_home.mkdir()
        ag_dest = fake_home / ".gemini" / "config" / "plugins" / "homunculus"
        install_homunculus("antigravity", parse_packs("core"), target_dir=ag_dest)

        manifest_path = ag_dest / ".homunculus-manifest.json"
        live_sha = json.loads(manifest_path.read_text(encoding="utf-8"))["git_sha"]
        if not live_sha:
            uninstall_homunculus("antigravity", target_dir=ag_dest)
            return

        # Simulate dirty-worktree sync race or docs-only commit: runtime files match byte-for-byte,
        # but .homunculus-manifest.json still carries an older git_sha.
        os.chmod(ag_dest, 0o755)
        os.chmod(manifest_path, 0o644)
        tampered = json.loads(manifest_path.read_text(encoding="utf-8"))
        tampered["git_sha"] = "deadbeef0000"
        manifest_path.write_text(json.dumps(tampered, indent=2) + "\n", encoding="utf-8")
        os.chmod(manifest_path, 0o444)

        before = inspect_installs(home=fake_home)
        self.assertFalse(before["installed_clients"][0]["in_sync"])
        self.assertEqual(before["installed_clients"][0]["installed_git_sha"], "deadbeef0000")

        # --sync-installed must NOT skip as unchanged when git_sha differs; it must refresh provenance.
        synced = sync_installed_homunculus(home=fake_home, dry_run=False)
        self.assertEqual(synced["status"], "synced")
        self.assertFalse(synced["results"][0]["skipped_unchanged"])

        after = inspect_installs(home=fake_home)
        self.assertTrue(after["installed_clients"][0]["in_sync"])
        self.assertEqual(after["installed_clients"][0]["installed_git_sha"], live_sha)
        self.assertTrue(after["installed_clients"][0]["installed_read_only"])

        # Subsequent sync with matching SHA still preserves the no-inode-swap fast-path.
        synced_again = sync_installed_homunculus(home=fake_home, dry_run=False)
        self.assertTrue(synced_again["results"][0]["skipped_unchanged"])
        uninstall_homunculus("antigravity", target_dir=ag_dest)


if __name__ == "__main__":
    unittest.main()
