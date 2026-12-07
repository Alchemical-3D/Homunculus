"""Phase 4 verification tests: multi-client packaging, packs, co-existence, portability, and boundary."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from homunculus.config import PACK_SKILLS, parse_packs
from homunculus.safety import audit_repository, scan_paths
from scripts.install import (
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
        self.assertTrue((hom_dir / "rules" / "homunculus.md").is_file())
        self.assertFalse((hom_dir / "rules" / "AGENTS.md").exists())
        uninstall_homunculus("antigravity", target_dir=hom_dir)

    def test_v2_portability_and_boundary_cleanroom_gates(self) -> None:
        # Audit all shipped v2 package, plugin, core/pack skill, docs, and template surfaces.
        for sub in ("homunculus", "plugin", "skills/core", "skills/packs", "docs", "templates"):
            res = audit_repository(REPO_ROOT / sub)
            self.assertEqual(res["violations"], [], msg=f"Portability violations in {sub}: {res['violations']}")

        key_files = [
            REPO_ROOT / "scripts" / "install.py",
            REPO_ROOT / "install.sh",
            REPO_ROOT / "install.ps1",
            REPO_ROOT / "HOMUNCULUS_START_HERE.md",
            REPO_ROOT / "HOMUNCULUS_UPDATE.md",
            REPO_ROOT / "README.md",
            REPO_ROOT / "plugin" / "rules" / "homunculus.md",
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
        self.assertEqual(empty_info["repo_version"], "1.1.0")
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

    def test_resolve_all_optional_pack_scripts(self) -> None:
        from homunculus.packs import _PACK_SCRIPTS, resolve_pack_script

        for key in _PACK_SCRIPTS:
            found = resolve_pack_script(key)
            self.assertIsNotNone(found, msg=f"Pack script not resolved for key={key!r}")
            assert found is not None
            self.assertTrue(found.is_file(), msg=f"Pack script missing on disk: {found}")


if __name__ == "__main__":
    unittest.main()
