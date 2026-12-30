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
    _default_plugin_dir,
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

    def test_cursor_and_generic_adapter_exports(self) -> None:
        ws = self.tmp_path / "ws"
        ws.mkdir()

        cursor_dir = self.tmp_path / "cursor_hom"
        install_homunculus("cursor", ["core"], target_dir=cursor_dir, workspace_dir=ws)
        mdc = ws / ".cursor" / "rules" / "homunculus.mdc"
        self.assertTrue(mdc.is_file())
        self.assertIn("alwaysApply: true", mdc.read_text(encoding="utf-8"))
        uninstall_homunculus("cursor", target_dir=cursor_dir)

        gen_dir = self.tmp_path / "gen_hom"
        install_homunculus("generic", ["core"], target_dir=gen_dir, workspace_dir=ws)
        self.assertTrue((ws / "AGENTS.md").is_file())
        uninstall_homunculus("generic", target_dir=gen_dir)

        # Default --client is pi, and unsupported harnesses are rejected.
        from scripts.install import build_parser

        self.assertEqual(build_parser().parse_args([]).client, "pi")
        with self.assertRaises(SystemExit) as ctx:
            build_parser().parse_args(["--client", "unsupported-client"])
        self.assertEqual(ctx.exception.code, 2)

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
            REPO_ROOT / "HOMUNCULUS_UPDATE.md",
            REPO_ROOT / "README.md",
            REPO_ROOT / "plugin" / "rules" / "AGENTS.md",
        ]
        bnd = scan_paths(key_files, compartment="cleanroom")
        self.assertEqual(bnd["status"], "ok", msg=f"Boundary findings: {bnd['findings']}")

        # Immutable registry guard: GitHub pre-releases (-rc.N) must never trigger PyPI or MCP Registry publish.
        pub_wf = (REPO_ROOT / ".github" / "workflows" / "publish-pypi.yml").read_text(encoding="utf-8")
        self.assertGreaterEqual(
            pub_wf.count("github.event.release.prerelease == false"),
            2,
            msg="publish-pypi.yml must guard both publish-pypi and publish-mcp-registry against prereleases",
        )

    def test_inspect_and_sync_installed_preserve_client_packs(self) -> None:
        fake_home = self.tmp_path / "home"
        fake_home.mkdir()
        ag_dest = fake_home / ".gemini" / "config" / "plugins" / "homunculus"
        cur_dest = fake_home / ".cursor" / "homunculus"

        # Empty home reports 0 clients cleanly.
        empty_info = inspect_installs(home=fake_home)
        self.assertEqual(empty_info["installed_clients"], [])
        self.assertEqual(empty_info["repo_version"], HOMUNCULUS_VERSION)
        self.assertIn("git_tag", empty_info)
        empty_sync = sync_installed_homunculus(home=fake_home, dry_run=True)
        self.assertEqual(empty_sync["status"], "no_installed_clients")

        # Install two clients with distinct pack selections.
        install_homunculus("antigravity", parse_packs("core,studio"), target_dir=ag_dest)
        install_homunculus("cursor", parse_packs("core,hardware"), target_dir=cur_dest)

        inv = inspect_installs(home=fake_home)
        by_client = {c["client"]: c for c in inv["installed_clients"]}
        self.assertEqual(set(by_client.keys()), {"antigravity", "cursor"})
        self.assertEqual(by_client["antigravity"]["installed_packs"], ["core", "studio"])
        self.assertEqual(by_client["cursor"]["installed_packs"], ["core", "hardware"])
        self.assertTrue(by_client["antigravity"]["in_sync"])
        self.assertTrue(by_client["cursor"]["installed_read_only"])

        # Dry-run sync makes 0 mutations and preserves each client's packs.
        dry = sync_installed_homunculus(home=fake_home, dry_run=True)
        self.assertEqual(dry["status"], "dry_run")
        dry_by_client = {r["client"]: r for r in dry["results"]}
        self.assertEqual(dry_by_client["antigravity"]["packs"], ["core", "studio"])
        self.assertEqual(dry_by_client["cursor"]["packs"], ["core", "hardware"])

        # Live sync skips inode swap cleanly when already identical.
        live = sync_installed_homunculus(home=fake_home, dry_run=False)
        self.assertEqual(live["status"], "synced")
        self.assertTrue(all(r["skipped_unchanged"] for r in live["results"]))

        # Mutual-exclusion CLI guards fail closed.
        self.assertEqual(install_main(["--inspect", "--sync-installed"]), 2)
        self.assertEqual(install_main(["--inspect", "--uninstall"]), 2)
        self.assertEqual(install_main(["--uninstall", "--sync-installed"]), 2)

        uninstall_homunculus("antigravity", target_dir=ag_dest)
        uninstall_homunculus("cursor", target_dir=cur_dest)

    def test_non_pi_memory_root_upgrade_symlink_guard_and_client_next_steps(self) -> None:
        ag_dest = self.tmp_path / "ag_mem_upgrade"
        vault = self.tmp_path / "vault_dir" / "memory-v2"
        vault.mkdir(parents=True)

        # 1. Installing memory pack without --memory-root emits an explicit warning.
        res1 = install_homunculus("antigravity", ["core", "memory"], target_dir=ag_dest)
        self.assertTrue(res1.get("warnings"))
        self.assertIsNone(res1.get("memory_root"))

        # 2. Upgrading same version/SHA WITH --memory-root MUST NOT skip unchanged on non-Pi clients.
        res2 = install_homunculus("antigravity", ["core", "memory"], target_dir=ag_dest, memory_root=vault)
        self.assertFalse(res2["skipped_unchanged"])
        self.assertEqual(res2.get("memory_root"), str(vault.resolve()))
        self.assertEqual(res2.get("warnings"), [])
        manifest = json.loads((ag_dest / ".homunculus-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest.get("memory_root"), str(vault.resolve()))

        # 3. Re-running with identical memory_root skips inode swap cleanly.
        res3 = install_homunculus("antigravity", ["core", "memory"], target_dir=ag_dest, memory_root=vault)
        self.assertTrue(res3["skipped_unchanged"])
        uninstall_homunculus("antigravity", target_dir=ag_dest)

        # 4. Symlinked parent component in --memory-root is blocked fail-closed.
        sym_parent = self.tmp_path / "sym_vault_parent"
        try:
            os.symlink(vault.parent, sym_parent)
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("Windows SeCreateSymbolicLinkPrivilege not held in this environment")
            raise
        with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
            install_homunculus("antigravity", ["core", "memory"], target_dir=ag_dest, memory_root=sym_parent / "memory-v2")

        # 5. Next-step reminders when --workspace is omitted for Cursor/Generic.
        cur_dest = self.tmp_path / "cur_no_ws"
        res_cur = install_homunculus("cursor", ["core"], target_dir=cur_dest)
        self.assertTrue(any("--workspace" in s for s in res_cur["next_steps"]))
        uninstall_homunculus("cursor", target_dir=cur_dest)

        gen_dest = self.tmp_path / "gen_no_ws"
        res_gen = install_homunculus("generic", ["core"], target_dir=gen_dest)
        self.assertTrue(any("--workspace" in s for s in res_gen["next_steps"]))
        uninstall_homunculus("generic", target_dir=gen_dest)

    def test_resolve_all_optional_pack_scripts(self) -> None:
        from homunculus.packs import PACK_SCRIPTS, resolve_pack_script

        for key in PACK_SCRIPTS:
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

    def test_cursor_and_generic_full_lifecycle_dry_run_upgrade_inspect_sync_uninstall(self) -> None:
        fake_home = self.tmp_path / "cg_home"
        fake_home.mkdir()
        vault = self.tmp_path / "cg_vault"
        vault.mkdir()

        for client in ("cursor", "generic"):
            dest = _default_plugin_dir(client, home=fake_home)
            dry = install_homunculus(client, parse_packs("core,memory"), target_dir=dest, memory_root=vault, dry_run=True)
            self.assertTrue(dry["dry_run"])
            self.assertEqual(dry["memory_root"], str(vault.resolve()))
            self.assertFalse(dest.exists())

            first = install_homunculus(client, parse_packs("core,memory"), target_dir=dest, memory_root=vault)
            self.assertFalse(first["skipped_unchanged"])
            self.assertTrue((dest / "hooks.json").is_file())
            self.assertTrue((dest / "mcp_config.json").is_file())
            if client == "cursor":
                self.assertTrue((dest / "rules" / "homunculus.mdc").is_file())
            else:
                self.assertTrue((dest / "AGENTS.md").is_file())

            # Upgrade preserving memory_root must skip unchanged when files & provenance match.
            upgraded = install_homunculus(client, parse_packs("core,memory"), target_dir=dest)
            self.assertTrue(upgraded["skipped_unchanged"])
            self.assertEqual(upgraded["memory_root"], str(vault.resolve()))

        inv = inspect_installs(home=fake_home)
        by_client = {entry["client"]: entry for entry in inv["installed_clients"]}
        self.assertEqual(set(by_client.keys()), {"cursor", "generic"})
        for client in ("cursor", "generic"):
            self.assertTrue(by_client[client]["in_sync"])
            self.assertTrue(by_client[client]["installed_read_only"])
            self.assertEqual(by_client[client]["installed_memory_root"], str(vault.resolve()))

        synced = sync_installed_homunculus(home=fake_home, dry_run=False)
        self.assertEqual(synced["status"], "synced")
        self.assertEqual(len(synced["results"]), 2)
        self.assertTrue(all(r["skipped_unchanged"] for r in synced["results"]))

        for client in ("cursor", "generic"):
            dest = _default_plugin_dir(client, home=fake_home)
            res = uninstall_homunculus(client, target_dir=dest)
            self.assertTrue(res["removed"])
            self.assertFalse(dest.exists())


if __name__ == "__main__":
    unittest.main()
