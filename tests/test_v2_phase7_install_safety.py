"""Phase 7 User Installation Safety & Blast-Radius Red-Team Suite.

Verifies fail-closed target ownership gates, symlink non-traversal, symlink-safe
chmod/rmtree floors, non-destructive workspace AGENTS.md & vault migration backups,
strict legacy-symlink cleanup, and sandbox rmtree containment across all OSes.
"""

from __future__ import annotations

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

from homunculus._compat_paths import load_engine_module
from homunculus.memory import init_memory, migrate_vault
from scripts.install import (
    _make_writable_recursive,
    _rmtree_safe,
    clean_legacy_antigravity_symlinks,
    install_homunculus,
    uninstall_homunculus,
)


class TestHomunculusV2Phase7InstallSafety(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="homunculus_v2_p7_")
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self) -> None:
        _rmtree_safe(self.tmp_path)
        self._tmp.cleanup()

    def test_uninstall_refuses_non_homunculus_root_home_repo_container_git_and_vault(self) -> None:
        # 1. Non-Homunculus user directory.
        user_dir = self.tmp_path / "user_project"
        user_dir.mkdir()
        precious = user_dir / "important.txt"
        precious.write_text("keep me\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
            uninstall_homunculus("antigravity", target_dir=user_dir)
        self.assertTrue(precious.is_file())

        # 2. Filesystem root, home dir, Homunculus source repo, and client plugins container.
        home_dir = Path.home().expanduser().resolve()
        for dangerous in (
            Path(self.tmp_path.anchor),
            home_dir,
            REPO_ROOT,
            REPO_ROOT / "homunculus",
            home_dir / ".gemini" / "config" / "plugins",
            home_dir / ".claude" / "plugins",
        ):
            with self.assertRaisesRegex(ValueError, "SAFETY BLOCK", msg=f"Should block uninstall on {dangerous}"):
                uninstall_homunculus("antigravity", target_dir=dangerous, dry_run=True)

        # 3. Regular file.
        reg_file = self.tmp_path / "notes.txt"
        reg_file.write_text("do not delete\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
            uninstall_homunculus("antigravity", target_dir=reg_file)
        self.assertTrue(reg_file.is_file())

        # 4. Git repository directory.
        git_repo = self.tmp_path / "my_repo"
        (git_repo / ".git").mkdir(parents=True)
        (git_repo / "README.md").write_text("repo\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
            uninstall_homunculus("antigravity", target_dir=git_repo)
        self.assertTrue((git_repo / "README.md").is_file())

        # 5. Memory vault directory.
        vault = self.tmp_path / "memory"
        init_memory(vault)
        with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
            uninstall_homunculus("antigravity", target_dir=vault)
        self.assertTrue((vault / "AGENTS.md").is_file())

        # 6. CLI returns exit code 2 with clean SAFETY BLOCK error and leaves target untouched.
        proc = subprocess.run(
            [sys.executable, "-B", str(REPO_ROOT / "scripts" / "install.py"), "--uninstall", "--target", str(user_dir)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("SAFETY BLOCK", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertTrue(precious.is_file())

    def test_install_refuses_overwriting_non_homunculus_dir_file_git_vault_and_repo(self) -> None:
        # 1. Non-empty foreign directory -> BLOCKED & preserved.
        foreign = self.tmp_path / "foreign_dir"
        foreign.mkdir()
        keep = foreign / "precious.md"
        keep.write_text("user work\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
            install_homunculus("antigravity", ["core"], target_dir=foreign)
        self.assertEqual(keep.read_text(encoding="utf-8"), "user work\n")

        # 2. Regular file, Git repo, memory vault, source repo, and plugins container -> ALL BLOCKED.
        reg_file = self.tmp_path / "file.txt"
        reg_file.write_text("data\n", encoding="utf-8")
        git_repo = self.tmp_path / "git_dir"
        (git_repo / ".git").mkdir(parents=True)
        vault = self.tmp_path / "mem_vault"
        init_memory(vault)
        home_dir = Path.home().expanduser().resolve()

        for dangerous in (
            reg_file,
            git_repo,
            vault,
            REPO_ROOT,
            home_dir,
            home_dir / ".gemini" / "config" / "plugins",
        ):
            with self.assertRaisesRegex(ValueError, "SAFETY BLOCK", msg=f"Should block install on {dangerous}"):
                install_homunculus("antigravity", ["core"], target_dir=dangerous, dry_run=True)

        # 3. Empty directory -> ALLOWED, and subsequent upgrade into Homunculus-owned dir -> ALLOWED.
        empty_target = self.tmp_path / "empty_slot"
        empty_target.mkdir()
        res1 = install_homunculus("antigravity", ["core"], target_dir=empty_target)
        self.assertTrue((empty_target / "plugin.json").is_file())
        self.assertEqual(res1["packs"], ["core"])
        res2 = install_homunculus("antigravity", ["core", "voice"], target_dir=empty_target)
        self.assertEqual(res2["packs"], ["core", "voice"])
        uninstall_homunculus("antigravity", target_dir=empty_target)
        self.assertFalse(empty_target.exists())

    def test_symlink_target_never_deletes_or_chmods_external_target(self) -> None:
        # Defense-in-depth floor inside _rmtree_safe itself.
        for floor in (Path(self.tmp_path.anchor), Path.home().expanduser().resolve(), REPO_ROOT):
            with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
                _rmtree_safe(floor)

        # Symlink tests (skip cleanly on Windows without SeCreateSymbolicLinkPrivilege).
        ext_dir = self.tmp_path / "external_user_dir"
        ext_dir.mkdir()
        ext_keep = ext_dir / "keep.txt"
        ext_keep.write_text("external data\n", encoding="utf-8")
        foreign_link = self.tmp_path / "foreign_link"
        try:
            foreign_link.symlink_to(ext_dir)
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("Windows SeCreateSymbolicLinkPrivilege not held in this environment")
            raise

        # Scenario A: Non-Homunculus symlink blocked for BOTH install and uninstall; target untouched.
        with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
            install_homunculus("antigravity", ["core"], target_dir=foreign_link)
        with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
            uninstall_homunculus("antigravity", target_dir=foreign_link)
        self.assertTrue(foreign_link.is_symlink())
        self.assertTrue(ext_keep.is_file())

        # Scenario B: Symlink pointing to a Homunculus checkout unlinks ONLY the symlink; checkout stays 100% intact!
        fake_repo = self.tmp_path / "fake_homunculus_checkout"
        (fake_repo / "homunculus").mkdir(parents=True)
        (fake_repo / "plugin").mkdir(parents=True)
        (fake_repo / "homunculus" / "__init__.py").write_text('__version__ = "1.0.1"\n', encoding="utf-8")
        (fake_repo / "plugin" / "plugin.json").write_text('{"name": "homunculus"}\n', encoding="utf-8")
        repo_readme = fake_repo / "README.md"
        repo_readme.write_text("source repo intact\n", encoding="utf-8")

        hom_link = self.tmp_path / "homunculus"
        hom_link.symlink_to(fake_repo)
        unres = uninstall_homunculus("antigravity", target_dir=hom_link)
        self.assertTrue(unres["removed"])
        self.assertFalse(hom_link.is_symlink())
        self.assertEqual(repo_readme.read_text(encoding="utf-8"), "source repo intact\n")

        # Re-link and install over the Homunculus symlink: replaces symlink with real copy, source repo untouched!
        hom_link.symlink_to(fake_repo)
        install_homunculus("antigravity", ["core"], target_dir=hom_link)
        self.assertFalse(hom_link.is_symlink())
        self.assertTrue((hom_link / ".homunculus-manifest.json").is_file())
        self.assertEqual(repo_readme.read_text(encoding="utf-8"), "source repo intact\n")
        uninstall_homunculus("antigravity", target_dir=hom_link)

        # Scenario C: _make_writable_recursive & _rmtree_safe never chmod external symlink targets.
        ext_ro = self.tmp_path / "external_ro.txt"
        ext_ro.write_text("locked\n", encoding="utf-8")
        os.chmod(ext_ro, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
        try:
            box = self.tmp_path / "link_box"
            box.mkdir()
            (box / "ext_link.txt").symlink_to(ext_ro)
            _make_writable_recursive(box)
            if os.name == "posix":
                self.assertFalse(bool(ext_ro.stat().st_mode & stat.S_IWUSR))
            _rmtree_safe(box)
            self.assertFalse(box.exists())
            self.assertTrue(ext_ro.is_file())
            if os.name == "posix":
                self.assertFalse(bool(ext_ro.stat().st_mode & stat.S_IWUSR))
        finally:
            os.chmod(ext_ro, stat.S_IWUSR | stat.S_IRUSR)

    def test_workspace_agents_md_and_vault_migrate_are_non_destructive(self) -> None:
        ws = self.tmp_path / "ws"
        ws.mkdir()
        custom_agents = ws / "AGENTS.md"
        custom_agents.write_text("# My Custom Project Rules\nDo not clobber!\n", encoding="utf-8")

        gen_dir = self.tmp_path / "gen_hom"
        res = install_homunculus("generic", ["core"], target_dir=gen_dir, workspace_dir=ws)
        self.assertEqual(custom_agents.read_text(encoding="utf-8"), "# My Custom Project Rules\nDo not clobber!\n")
        self.assertTrue((ws / "HOMUNCULUS_AGENTS.md").is_file())
        self.assertIn(str(custom_agents.resolve()), res.get("preserved_existing_files", []))
        uninstall_homunculus("generic", target_dir=gen_dir)

        # Cursor custom homunculus.mdc is also preserved non-destructively.
        custom_mdc = ws / ".cursor" / "rules" / "homunculus.mdc"
        custom_mdc.parent.mkdir(parents=True, exist_ok=True)
        custom_mdc.write_text("---\ndescription: Custom user rule\n---\nKeep me.\n", encoding="utf-8")
        cur_dir = self.tmp_path / "cur_hom"
        res_c = install_homunculus("cursor", ["core"], target_dir=cur_dir, workspace_dir=ws)
        self.assertIn("Keep me.", custom_mdc.read_text(encoding="utf-8"))
        self.assertTrue((ws / ".cursor" / "rules" / "homunculus_v2.mdc").is_file())
        self.assertIn(str(custom_mdc.resolve()), res_c.get("preserved_existing_files", []))
        uninstall_homunculus("cursor", target_dir=cur_dir)

        # Vault migration backs up pre-existing AGENTS.md before updating it.
        vault = self.tmp_path / "vault_mig"
        init_memory(vault)
        vault_agents = vault / "AGENTS.md"
        vault_agents.write_text("# Legacy Custom Vault Rules\nOriginal line.\n", encoding="utf-8")
        mig = migrate_vault(vault, dry_run=False, update_agents_md=True)
        self.assertTrue(mig["agents_md_updated"])
        self.assertTrue(mig["agents_md_backup"])
        bak = Path(mig["agents_md_backup"])
        self.assertTrue(bak.is_file())
        self.assertIn("Original line.", bak.read_text(encoding="utf-8"))

    def test_clean_legacy_symlinks_ignores_unrelated_homunculus_named_folders(self) -> None:
        cfg = self.tmp_path / "gemini_cfg"
        (cfg / "rules").mkdir(parents=True)
        (cfg / "skills").mkdir(parents=True)

        # Lowercase legacy Homunculus checkout (known legacy rule + known skill).
        old_lower = self.tmp_path / "old_homunculus"
        (old_lower / "rules").mkdir(parents=True)
        (old_lower / "skills" / "project-memory").mkdir(parents=True)
        (old_lower / "rules" / "co-engineering-partner.md").write_text("legacy\n", encoding="utf-8")

        # Unrelated user folder whose name happens to contain "Homunculus".
        unrelated = self.tmp_path / "Homunculus_Notes" / "my-custom-skill"
        unrelated.mkdir(parents=True)

        try:
            os.symlink(old_lower / "rules" / "co-engineering-partner.md", cfg / "rules" / "co-engineering-partner.md")
            os.symlink(old_lower / "skills" / "project-memory", cfg / "skills" / "project-memory")
            os.symlink(unrelated, cfg / "skills" / "my-custom-skill")
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("Windows SeCreateSymbolicLinkPrivilege not held in this environment")
            raise

        removed = clean_legacy_antigravity_symlinks(config_root=cfg, dry_run=False)
        self.assertEqual(len(removed), 2)
        self.assertFalse((cfg / "rules" / "co-engineering-partner.md").is_symlink())
        self.assertFalse((cfg / "skills" / "project-memory").is_symlink())
        # Unrelated symlink under Homunculus_Notes MUST survive untouched!
        self.assertTrue((cfg / "skills" / "my-custom-skill").is_symlink())

    def test_sandbox_safe_rmtree_within_blocks_escapes_and_symlinks(self) -> None:
        eng = load_engine_module(
            "homunculus._test_sandbox_safety",
            REPO_ROOT / "homunculus" / "sandbox" / "_runner_engine.py",
        )
        allowed = self.tmp_path / "sandbox_work"
        allowed.mkdir()
        outside = self.tmp_path / "outside_host"
        outside.mkdir()
        (outside / "live.txt").write_text("host live data\n", encoding="utf-8")
        child = allowed / "run_001"
        child.mkdir()
        (child / "temp.txt").write_text("disposable\n", encoding="utf-8")

        # Escape outside allowed_parent, allowed_parent itself, src_guard, root, and home -> ALL BLOCKED.
        for bad_target in (
            str(outside),
            str(allowed),
            str(allowed / ".." / "outside_host"),
            str(Path(self.tmp_path.anchor)),
            str(Path.home().expanduser().resolve()),
        ):
            with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
                eng._safe_rmtree_within(bad_target, allowed_parent=str(allowed))
        with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
            eng._safe_rmtree_within(str(child), allowed_parent=str(allowed), src_guard=str(child))
        self.assertTrue((outside / "live.txt").is_file())

        # Symlink inside allowed_parent pointing outside -> BLOCKED; external target stays intact.
        sym = allowed / "sneaky_link"
        try:
            sym.symlink_to(outside)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
        else:
            with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
                eng._safe_rmtree_within(str(sym), allowed_parent=str(allowed))
            self.assertTrue((outside / "live.txt").is_file())

        # Valid disposable child strictly inside allowed_parent -> cleaned cleanly.
        eng._safe_rmtree_within(str(child), allowed_parent=str(allowed))
        self.assertFalse(child.exists())
        self.assertTrue((outside / "live.txt").is_file())


if __name__ == "__main__":
    unittest.main()
