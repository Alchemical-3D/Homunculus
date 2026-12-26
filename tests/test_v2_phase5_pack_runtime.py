"""Phase 5 functional integration tests: run all optional pack scripts end-to-end from a 0444 installed plugin."""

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

from scripts.install import _rmtree_safe, install_homunculus


class TestHomunculusV2Phase5PackRuntime(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="homunculus_v2_p5_")
        self.tmp_path = Path(self._tmp.name)
        self.install_dir = self.tmp_path / "plugins" / "homunculus"
        self.ws_dir = self.tmp_path / "workspace"
        self.vault = self.ws_dir / "memory"
        self.briefs_dir = self.ws_dir / "study_briefs"
        self.sample_repo = self.ws_dir / "Alpha_Drive"
        self.sample_repo.mkdir(parents=True)

        # Authoritative source doc for claim verification & repo_docs audit.
        (self.sample_repo / "README.md").write_text(
            "# Alpha Drive\n\n"
            "Alpha Drive uses a `24V` brushless motor controller with a `500 Hz` PWM loop and `3 mm` aluminum mounting plate.\n",
            encoding="utf-8",
        )
        (self.ws_dir / ".homunculus.json").write_text(
            json.dumps({"entity": "Entity_Alpha"}, indent=2),
            encoding="utf-8",
        )
        self.vault.mkdir(parents=True, exist_ok=True)
        install_homunculus(
            "antigravity",
            ["core", "studio", "hardware"],
            target_dir=self.install_dir,
        )

    def tearDown(self) -> None:
        _rmtree_safe(self.install_dir)
        self._tmp.cleanup()

    def _clean_env(self) -> dict[str, str]:
        env = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(self.tmp_path),
            "USERPROFILE": str(self.tmp_path),
            "TMPDIR": str(self.tmp_path),
            "TEMP": str(self.tmp_path),
            "TMP": str(self.tmp_path),
        }
        for win_key in ("SYSTEMROOT", "COMSPEC", "PATHEXT", "WINDIR"):
            if win_key in os.environ:
                env[win_key] = os.environ[win_key]
        return env

    def test_studio_and_hardware_scripts_from_readonly_installed_plugin(self) -> None:
        # 1. visual-studio render_diagram.py finds shipped templates/diagrams/ palettes & blueprints.
        rd = self.install_dir / "skills" / "visual-studio" / "scripts" / "render_diagram.py"
        self.assertTrue((self.install_dir / "templates" / "diagrams" / "Diagram_Palettes.json").is_file())
        p_pal = subprocess.run(
            [sys.executable, "-B", str(rd), "--list-palettes"],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_pal.returncode, 0, msg=p_pal.stderr)
        self.assertIn("default_dark", p_pal.stdout)

        p_bp = subprocess.run(
            [sys.executable, "-B", str(rd), "--list-blueprints"],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_bp.returncode, 0, msg=p_bp.stderr)
        self.assertIn("layered_architecture", p_bp.stdout)

        # 2. visual-studio audit_repo_docs.py runs cleanly on sample repo.
        ard = self.install_dir / "skills" / "visual-studio" / "scripts" / "audit_repo_docs.py"
        p_ard = subprocess.run(
            [sys.executable, "-B", str(ard), str(self.sample_repo)],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_ard.returncode, 0, msg=f"stderr={p_ard.stderr}\nstdout={p_ard.stdout}")

        # 3. hardware-cad-inspector runs cleanly on sample repo and synthetic STEP+STL+CFG repo
        #    (verifying outer envelope arc sampling, STEP<->STL parity, Doc Ref, .cfg pinouts,
        #     omission of retired 360-deg circular histogram column, and removal of --json-out).
        cad = self.install_dir / "skills" / "hardware-cad-inspector" / "scripts" / "inspect_hardware_ecosystem.py"
        p_cad = subprocess.run(
            [sys.executable, "-B", str(cad), "--repo", str(self.sample_repo), "--memory-root", str(self.vault)],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_cad.returncode, 0, msg=f"stderr={p_cad.stderr}\nstdout={p_cad.stdout}")

        cad_repo = self.ws_dir / "Sample_CAD_Parity"
        cad_repo.mkdir(parents=True)
        (cad_repo / "README.md").write_text("# Sample CAD\nUses `Bracket.stl`.\n", encoding="utf-8")
        # 10x10x5 mm cylinder via CIRCLE + EDGE_CURVE arc sampling + CYLINDRICAL_SURFACE (radius 5.0 mm)
        (cad_repo / "Bracket.step").write_text(
            "ISO-10303-21;\nHEADER;\n"
            "FILE_NAME('Bracket.step','2026-06-01T00:00:00',(''),(''),'','','');\n"
            "ENDSEC;\nDATA;\n"
            "#1 = (LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.));\n"
            "#10 = CARTESIAN_POINT('',(0.0,0.0,0.0));\n"
            "#11 = CARTESIAN_POINT('',(0.0,0.0,5.0));\n"
            "#12 = CARTESIAN_POINT('',(5.0,0.0,0.0));\n"
            "#13 = CARTESIAN_POINT('',(5.0,0.0,5.0));\n"
            "#20 = DIRECTION('',(0.0,0.0,1.0));\n"
            "#21 = DIRECTION('',(1.0,0.0,0.0));\n"
            "#30 = AXIS2_PLACEMENT_3D('',#10,#20,#21);\n"
            "#31 = AXIS2_PLACEMENT_3D('',#11,#20,#21);\n"
            "#40 = VERTEX_POINT('',#12);\n"
            "#41 = VERTEX_POINT('',#13);\n"
            "#50 = CIRCLE('',#30,5.0);\n"
            "#51 = CIRCLE('',#31,5.0);\n"
            "#60 = EDGE_CURVE('',#40,#40,#50,.T.);\n"
            "#61 = EDGE_CURVE('',#41,#41,#51,.T.);\n"
            "#70 = CYLINDRICAL_SURFACE('',#30,5.0);\n"
            "ENDSEC;\nEND-ISO-10303-21;\n",
            encoding="utf-8",
        )
        # Matching 10x10x5 mm ASCII STL bounding box
        (cad_repo / "Bracket.stl").write_text(
            "solid bracket\n"
            "  facet normal 0 0 1\n"
            "    outer loop\n"
            "      vertex -5 -5 0\n"
            "      vertex 5 -5 0\n"
            "      vertex 5 5 5\n"
            "    endloop\n"
            "  endfacet\n"
            "  facet normal 0 0 1\n"
            "    outer loop\n"
            "      vertex -5 -5 0\n"
            "      vertex 5 5 5\n"
            "      vertex -5 5 5\n"
            "    endloop\n"
            "  endfacet\n"
            "endsolid bracket\n",
            encoding="utf-8",
        )
        (cad_repo / "fan.cfg").write_text(
            "[fan_generic aux_fan]\npin: PA8\nshutdown_speed: 0\n",
            encoding="utf-8",
        )
        p_cad_hw = subprocess.run(
            [sys.executable, "-B", str(cad), "--repo", str(cad_repo), "--memory-root", str(self.vault)],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_cad_hw.returncode, 0, msg=f"stderr={p_cad_hw.stderr}\nstdout={p_cad_hw.stdout}")
        self.assertIn("### STEP Outer Envelope Telemetry", p_cad_hw.stdout)
        self.assertIn("`5.00 × 10.00 × 10.00`", p_cad_hw.stdout)
        self.assertIn("`MATCH (<=0.2mm)`", p_cad_hw.stdout)
        self.assertIn("`PA8`", p_cad_hw.stdout)
        self.assertNotIn("Closed Circular Surfaces", p_cad_hw.stdout)
        self.assertNotIn("Ø", p_cad_hw.stdout)

        p_cad_legacy = subprocess.run(
            [sys.executable, "-B", str(cad), "--repo", str(cad_repo), "--json-out", str(self.ws_dir / "out.json")],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_cad_legacy.returncode, 2, msg=f"expected rc=2 for removed --json-out: {p_cad_legacy.stderr}")

        # 4. Core-only install omits templates/diagrams/ to keep core installs lean.
        core_only_dir = self.tmp_path / "plugins" / "homunculus_core_only"
        try:
            install_homunculus("antigravity", ["core"], target_dir=core_only_dir)
            self.assertFalse((core_only_dir / "templates").exists())
        finally:
            _rmtree_safe(core_only_dir)

    def test_audit_repo_docs_gfm_alert_and_bold_header_spacing(self) -> None:
        ard = self.install_dir / "skills" / "visual-studio" / "scripts" / "audit_repo_docs.py"
        bad_repo = self.ws_dir / "Bad_GFM_Docs"
        bad_repo.mkdir(parents=True)
        (bad_repo / "README.md").write_text(
            "# Bad GFM Docs\n\n"
            "> [!NOTE]\n"
            "> **Alert Title**\n"
            "> Missing blank blockquote line.\n\n"
            "**Standalone Header:**\n"
            "Missing blank line before paragraph.\n",
            encoding="utf-8",
        )
        p_bad = subprocess.run(
            [sys.executable, "-B", str(ard), str(bad_repo), "--skip-image-check"],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertNotEqual(p_bad.returncode, 0, msg=f"stdout={p_bad.stdout}\nstderr={p_bad.stderr}")
        self.assertIn("Bold title inside GitHub alert blends into following line", p_bad.stdout)
        self.assertIn("Standalone bold header blends into following paragraph", p_bad.stdout)

        (bad_repo / "README.md").write_text(
            "# Good GFM Docs\n\n"
            "> [!NOTE]\n"
            "> **Alert Title**\n"
            ">\n"
            "> Properly spaced body line.\n\n"
            "**Standalone Header:**\n\n"
            "Properly spaced paragraph.\n",
            encoding="utf-8",
        )
        p_good = subprocess.run(
            [sys.executable, "-B", str(ard), str(bad_repo), "--skip-image-check"],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_good.returncode, 0, msg=f"stdout={p_good.stdout}\nstderr={p_good.stderr}")

    def test_v2_vault_hardware_cad_inspector_and_diagram_palettes(self) -> None:
        from homunculus.memory.recall import audit_vault
        from homunculus.memory.store import init_project, init_vault

        v2_vault = self.tmp_path / "memory-v2"
        hw_repo = self.ws_dir / "V2_HW_Repo"
        (hw_repo / "Firmware").mkdir(parents=True)
        (hw_repo / "Firmware" / "Pneuma_Control.cfg").write_text(
            "[fan_generic pump_cool]\npin: PA8\nshutdown_speed: 1\n",
            encoding="utf-8",
        )
        init_vault(v2_vault)
        init_project(v2_vault, "V2_HW_Repo", entity="Alchemical3D", compartment="public", repo_path=str(hw_repo))

        cad = self.install_dir / "skills" / "hardware-cad-inspector" / "scripts" / "inspect_hardware_ecosystem.py"
        # 1. Resolve project strictly from v2 `_project.md` (`repo_path:`) and sync `_hardware.md`
        p_sync = subprocess.run(
            [sys.executable, "-B", str(cad), "--memory-root", str(v2_vault), "--project", "V2_HW_Repo", "--sync-manifest"],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_sync.returncode, 0, msg=f"stderr={p_sync.stderr}\nstdout={p_sync.stdout}")
        hw_manifest = v2_vault / "projects" / "V2_HW_Repo" / "_hardware.md"
        self.assertTrue(hw_manifest.is_file(), msg=p_sync.stdout)
        self.assertNotIn("Projects", [p.name for p in v2_vault.iterdir()])
        hw_txt = hw_manifest.read_text(encoding="utf-8")
        self.assertIn('type: "hardware-manifest"', hw_txt)
        self.assertIn("repo_path:", hw_txt)
        self.assertIn("`PA8`", hw_txt)

        # 2. v2 vault audit stays 100% clean with `_hardware.md` present
        aud = audit_vault(v2_vault)
        self.assertEqual(aud["problem_count"], 0, msg=aud)
        self.assertEqual(aud["unlisted_files"], [], msg=aud)

        # 3. `--check-cache` confirms CACHE_VALID on v2 `_hardware.md`
        p_chk = subprocess.run(
            [sys.executable, "-B", str(cad), "--memory-root", str(v2_vault), "--project", "V2_HW_Repo", "--check-cache"],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_chk.returncode, 0, msg=f"stderr={p_chk.stderr}\nstdout={p_chk.stdout}")
        self.assertIn("CACHE_VALID", p_chk.stdout)

        # 4. `diagram_palettes.resolve_active_memory_root()` honors `.homunculus.json` `memory.root` & `HOMUNCULUS_MEMORY_ROOT`
        pal_dir = self.install_dir / "skills" / "visual-studio" / "scripts"
        (v2_vault / "templates" / "color_palettes").mkdir(parents=True)
        (v2_vault / "templates" / "color_palettes" / "custom_v2.md").write_text(
            "# Custom V2 Palette\n\n```json palette_tokens\n"
            "{\"palette_id\": \"custom_v2\", \"canvas_bg\": \"#111111\"}\n```\n",
            encoding="utf-8",
        )
        probe_env = self._clean_env()
        probe_env["HOMUNCULUS_MEMORY_ROOT"] = str(v2_vault)
        p_pal = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                (
                    f"import sys; sys.path.insert(0, {str(pal_dir)!r}); sys.path.insert(0, {str(self.install_dir)!r}); "
                    "import diagram_palettes as dp; "
                    "print(dp.resolve_active_memory_root()); "
                    "print('custom_v2' in dp.discover_palettes())"
                ),
            ],
            cwd=str(self.ws_dir),
            env=probe_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_pal.returncode, 0, msg=f"stderr={p_pal.stderr}\nstdout={p_pal.stdout}")
        out_lines = [ln.strip() for ln in p_pal.stdout.splitlines() if ln.strip()]
        self.assertEqual(Path(out_lines[0]).resolve(), v2_vault.resolve())
        self.assertEqual(out_lines[1], "True")

        # 5. Case-exact `detect_vault_layout()` and non-dereferencing `resolve_configured_memory_root()` (M2/m1/LOCK-07)
        from homunculus.config import detect_vault_layout, resolve_configured_memory_root

        self.assertEqual(detect_vault_layout(v2_vault), "v2")
        self.assertEqual(detect_vault_layout(v2_vault, project="V2_HW_Repo"), "v2")
        self.assertEqual(detect_vault_layout(self.vault), "none")
        v1_vault = self.tmp_path / "legacy_v1_vault"
        (v1_vault / "Projects" / "DemoV1").mkdir(parents=True)
        (v1_vault / "Projects" / "DemoV1" / "DemoV1.md").write_text("---\nproject: DemoV1\n---\n", encoding="utf-8")
        self.assertEqual(detect_vault_layout(v1_vault), "v1")
        self.assertEqual(detect_vault_layout(v1_vault, project="DemoV1"), "v1")
        # Even if OS reports both `projects` and `Projects` as existing dirs (Windows/macOS case-insensitive FS),
        # `detect_vault_layout` uses case-exact `os.listdir` and stays `'v2'`.
        empty_v2 = self.tmp_path / "empty_v2_vault"
        (empty_v2 / "projects").mkdir(parents=True)
        (empty_v2 / "global").mkdir(parents=True)
        self.assertEqual(detect_vault_layout(empty_v2), "v2")

        sym_vault = self.tmp_path / "sym_vault_link"
        os.symlink(v2_vault, sym_vault)
        try:
            resolved_cfg = resolve_configured_memory_root(sym_vault)
            self.assertIsNotNone(resolved_cfg)
            self.assertTrue(resolved_cfg.is_symlink())
        finally:
            sym_vault.unlink()


if __name__ == "__main__":
    unittest.main()
