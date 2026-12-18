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

from homunculus.memory import add_lesson, init_memory, init_project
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
            json.dumps(
                {
                    "memory_mode": "obsidian",
                    "memory_dir": "memory",
                    "study_briefs_dir": "study_briefs",
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        init_memory(self.vault)
        init_project(
            self.vault,
            "Alpha_Drive",
            entity="Entity_Alpha",
            compartment="cleanroom",
            repo_path=str(self.sample_repo),
        )
        add_lesson(
            self.vault,
            "Alpha_Drive",
            "PWM frequency harmonic resonance on aluminum mount",
            symptom="Audible whine at 500 Hz PWM duty transitions",
            root_cause="Unisolated 3 mm aluminum plate resonance",
            guardrail="Dampen motor mounts when driving 24V controllers at 500 Hz",
            status="pinned",
            archetype="TRAP",
        )
        install_homunculus(
            "antigravity",
            ["core", "studio", "hardware", "learning", "voice"],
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

    def test_teach_brief_end_to_end_from_readonly_installed_plugin(self) -> None:
        tb = self.install_dir / "skills" / "teach-me" / "scripts" / "teach_brief.py"
        self.assertTrue(tb.is_file())

        # 1. Pre-dispatch --context-seed --routing-only resolves workspace, guardrails, sources, and study_briefs_root.
        p_seed = subprocess.run(
            [
                sys.executable,
                "-B",
                str(tb),
                "--workspace",
                str(self.ws_dir),
                "--context-seed",
                "--routing-only",
                "--project",
                "Alpha_Drive",
                "--subject",
                "PWM frequency",
                "--impact-on",
                "aluminum mount resonance",
                "--query",
                "how PWM frequency impacts Alpha_Drive aluminum mount resonance",
                "--json",
            ],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_seed.returncode, 0, msg=f"stderr={p_seed.stderr}\nstdout={p_seed.stdout}")
        seed_out = json.loads(p_seed.stdout)
        self.assertEqual(seed_out["project"], "Alpha_Drive")
        self.assertEqual(seed_out["entity"], "Entity_Alpha")
        self.assertTrue(seed_out.get("authoritative_sources"), msg=seed_out)
        seed_pack = Path(seed_out["seed_pack_path"])
        self.assertTrue(seed_pack.is_file())
        seed_data = json.loads(seed_pack.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(seed_data.get("recalled_guardrails", [])), 1, msg=seed_data)

        # 2. --init-brief writes into <study_briefs_root>/Alpha_Drive/.
        p_init = subprocess.run(
            [
                sys.executable,
                "-B",
                str(tb),
                "--workspace",
                str(self.ws_dir),
                "--init-brief",
                "--project",
                "Alpha_Drive",
                "--entity",
                "Entity_Alpha",
                "--domain",
                "electrical",
                "--subject",
                "PWM Frequency",
                "--impact-on",
                "Aluminum Mount Resonance",
                "--json",
            ],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_init.returncode, 0, msg=f"stderr={p_init.stderr}\nstdout={p_init.stdout}")
        brief_path = Path(json.loads(p_init.stdout)["brief_path"])
        self.assertTrue(brief_path.is_file())
        self.assertTrue(str(brief_path).startswith(str(self.briefs_dir.resolve())))

        # Author a grounded Brief+ referencing only facts in Alpha_Drive/README.md.
        src_readme = str(self.sample_repo / "README.md")
        brief_text = brief_path.read_text(encoding="utf-8")
        fm_end = brief_text.find("\n---", 3)
        fm_header = brief_text[: fm_end + 4]
        authored = (
            fm_header
            + "\n\n"
            "> **Study Brief Quarantine** — Unpromoted brief.\n\n"
            "<!-- FIRST-PRINCIPLES-THEORY:START -->\n"
            "## 1. Core Mental Model\n"
            "- **First-Principles Mechanism:** Pulse-width modulation switches motor phase voltage at a constant carrier rate so average winding current tracks commanded duty cycle while periodic electromagnetic torque ripple acts as a harmonic forcing function.\n"
            "- **Governing Scaling:** Mechanical bending stiffness scales with plate thickness cubed, whereas modal excitation rises sharply whenever the switching carrier approaches a natural structural bending frequency.\n"
            "- **Key Boundary Condition:** Rigid metal-to-metal mounting transfers switching vibration directly into frame panels unless elastomeric isolation decouples the interface.\n\n"
            "## 2. Relational Impact Vector\n"
            "- **Causal Coupling Chain:** Carrier switching ripples motor stator torque -> rigid fasteners transmit periodic force into the mounting plate -> low structural damping amplifies audible acoustic emission.\n\n"
            "| Regime | Dominant Effect | Failure Mode |\n"
            "| :--- | :--- | :--- |\n"
            "| Rigid mount near structural resonance | Acoustic amplification | Audible whine and fastener fatigue |\n"
            "| Isolated mount above structural mode | Attenuated vibration | Thermal rise from higher switching loss |\n"
            "<!-- FIRST-PRINCIPLES-THEORY:END -->\n\n"
            "## 3. Active Engineering Context Overlaps\n"
            f"### Overlap Example 1 — `Alpha_Drive` Controller Loop\n"
            f"- **[VERIFIED FACT]** [`README.md`]({src_readme}) specifies a `24V` brushless motor controller running a `500 Hz` PWM loop on a `3 mm` aluminum mounting plate.\n\n"
            "## 4. Actionable Engineering Guardrails\n"
            "- **Symptom / Trap:** Audible whine during PWM transitions on rigid aluminum mounts.\n"
            "- **Root Cause:** Unisolated structural coupling to the switching carrier.\n"
            "- **Guardrail:** Keep mounts damped when running `24V` controllers at `500 Hz`.\n"
            "- **Trigger:** Tuning motor carrier frequencies on `Alpha_Drive`.\n"
            "- **Steps:** Verify `24V` supply stability, confirm `500 Hz` PWM setting, inspect `3 mm` aluminum plate fasteners.\n"
            "- **Verification Gate:** Confirm `VRF` receipt passes against authoritative repo sources.\n"
        )
        brief_path.write_text(authored, encoding="utf-8")

        # 3. --verify executes in-process homunculus.claims.verify (zero verify_claims.py dependency) and stamps VRF receipt.
        p_ver = subprocess.run(
            [
                sys.executable,
                "-B",
                str(tb),
                "--workspace",
                str(self.ws_dir),
                "--verify",
                str(brief_path),
                "--sources",
                src_readme,
                "--entity",
                "Entity_Alpha",
                "--model-tier",
                "gemini-4-hydrogen-high",
                "--require-depth",
                "--json",
            ],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_ver.returncode, 0, msg=f"stderr={p_ver.stderr}\nstdout={p_ver.stdout}")
        ver_out = json.loads(p_ver.stdout)
        self.assertEqual(ver_out["status"], "PASS", msg=ver_out)
        self.assertTrue(str(ver_out.get("vrf_token", "")).startswith("VRF-"), msg=ver_out)

        # 4. --promote to playbook returns non-empty promoted_to and writes Projects/Alpha_Drive/Alpha_Drive_Playbooks.md.
        p_prom = subprocess.run(
            [
                sys.executable,
                "-B",
                str(tb),
                "--workspace",
                str(self.ws_dir),
                "--promote",
                str(brief_path),
                "--target",
                "playbook",
                "--project",
                "Alpha_Drive",
                "--sources",
                src_readme,
                "--entity",
                "Entity_Alpha",
                "--json",
            ],
            cwd=str(self.ws_dir),
            env=self._clean_env(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        self.assertEqual(p_prom.returncode, 0, msg=f"stderr={p_prom.stderr}\nstdout={p_prom.stdout}")
        prom_out = json.loads(p_prom.stdout)
        self.assertEqual(prom_out["status"], "PROMOTED", msg=prom_out)
        self.assertTrue(prom_out["promoted_to"].endswith("Alpha_Drive_Playbooks.md"), msg=prom_out)
        self.assertTrue(Path(prom_out["promoted_to"]).is_file())

        # 5. Subagent attestation accepts benign -B flag on teach_brief.py while blocking -c.
        sys.path.insert(0, str(tb.parent))
        try:
            import importlib

            tb_mod = importlib.import_module("teach_brief")
            ok_b, _ = tb_mod._is_sanctioned_subagent_shell_cmd(f"python3 -B {tb} --verify {brief_path}")
            ok_win, _ = tb_mod._is_sanctioned_subagent_shell_cmd(
                r'py -3 -B "C:\Users\engineer\.gemini\config\plugins\homunculus\skills\teach-me\scripts\teach_brief.py" '
                r'--verify "C:\Users\engineer\study_briefs\brief.md"'
            )
            bad_c, _ = tb_mod._is_sanctioned_subagent_shell_cmd("python3 -B -c 'print(1)'")
            self.assertTrue(ok_b)
            self.assertTrue(ok_win)
            self.assertFalse(bad_c)
        finally:
            sys.path.remove(str(tb.parent))

    def test_studio_hardware_and_voice_scripts_from_readonly_installed_plugin(self) -> None:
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

        # 2. doc-and-card-studio audit_repo_docs.py runs cleanly on sample repo.
        ard = self.install_dir / "skills" / "doc-and-card-studio" / "scripts" / "audit_repo_docs.py"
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
        ard = self.install_dir / "skills" / "doc-and-card-studio" / "scripts" / "audit_repo_docs.py"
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


if __name__ == "__main__":
    unittest.main()
