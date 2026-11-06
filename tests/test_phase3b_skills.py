#!/usr/bin/env python3
"""
Phase 3B Unit & Integration Test Suite (`test_phase3b_skills.py`).
Tests all 6 Phase 3B core skills and 1 side-loaded Drop-In add-on:
  1. claim-verification (verify_claims.py + Quarantine zone isolation + VRF receipt)
  2. subagent-orchestrator (inspect_hardware_ecosystem.py STL/CFG telemetry)
  3. engineering-sandbox (sandbox_runner.py dry-run + fault injection + PF-12 Cross-OS CoW)
  4. visual-studio (render_diagram.py SVG rendering)
  5. doc-and-card-studio (format_image.py + audit_repo_docs.py PF-02 lazy PIL/numpy + stdlib PNG fallback)
  6. pre-commit-gate (SKILL.md structure & X -> Y -> Z sequence)
  7. addons/author-voice-cadence (extract_voice_cadence.py PF-04 clean-room stylometric extraction)
"""

from pathlib import Path
import ast
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

REPO_ROOT = Path(__file__).resolve().parent.parent
VERIFY_CLAIMS = REPO_ROOT / "skills/claim-verification/scripts/verify_claims.py"
INSPECT_HW = REPO_ROOT / "skills/subagent-orchestrator/scripts/inspect_hardware_ecosystem.py"
SANDBOX_RUNNER = REPO_ROOT / "skills/engineering-sandbox/scripts/sandbox_runner.py"
RENDER_DIAGRAM = REPO_ROOT / "skills/visual-studio/scripts/render_diagram.py"
FORMAT_IMAGE = REPO_ROOT / "skills/doc-and-card-studio/scripts/format_image.py"
AUDIT_DOCS = REPO_ROOT / "skills/doc-and-card-studio/scripts/audit_repo_docs.py"
EXTRACT_VOICE = REPO_ROOT / "addons/author-voice-cadence/scripts/extract_voice_cadence.py"


def _make_minimal_rgba_png(width: int = 80, height: int = 80) -> bytes:
    """Creates a valid minimal RGBA PNG byte payload using pure Python stdlib."""
    def _chunk(ctype: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    raw_rows = b"".join(b"\x00" + (b"\xff\xff\xff\xff" * width) for _ in range(height))
    idat = zlib.compress(raw_rows)
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


class TestPhase3BSkills(unittest.TestCase):
    def test_01_all_skill_and_addon_files_exist(self) -> None:
        expected = [
            REPO_ROOT / "skills/claim-verification/SKILL.md",
            VERIFY_CLAIMS,
            REPO_ROOT / "skills/subagent-orchestrator/SKILL.md",
            REPO_ROOT / "skills/subagent-orchestrator/references/oracle_cli_cheatsheet.md",
            REPO_ROOT / "skills/subagent-orchestrator/references/orchestration_playbooks.md",
            INSPECT_HW,
            REPO_ROOT / "skills/engineering-sandbox/SKILL.md",
            REPO_ROOT / "skills/engineering-sandbox/references/frame_playbooks.md",
            SANDBOX_RUNNER,
            REPO_ROOT / "skills/visual-studio/SKILL.md",
            RENDER_DIAGRAM,
            REPO_ROOT / "templates/diagrams/Diagram_Palettes.json",
            REPO_ROOT / "skills/doc-and-card-studio/SKILL.md",
            FORMAT_IMAGE,
            AUDIT_DOCS,
            REPO_ROOT / "skills/pre-commit-gate/SKILL.md",
        ]
        if (REPO_ROOT / "addons" / "author-voice-cadence").is_dir():
            expected.extend([
                REPO_ROOT / "addons/author-voice-cadence/SKILL.md",
                REPO_ROOT / "addons/author-voice-cadence/templates/Voice_Profile_Template.md",
                REPO_ROOT / "addons/author-voice-cadence/templates/Cadence_Report_Template.md",
                EXTRACT_VOICE,
            ])
        for p in expected:
            self.assertTrue(p.is_file(), f"Missing expected Phase 3B file: {p}")

    def test_02_pf02_zero_toplevel_third_party_imports(self) -> None:
        """Verifies PF-02 fix: format_image.py and audit_repo_docs.py have zero top-level PIL/numpy imports."""
        for script_path in (FORMAT_IMAGE, AUDIT_DOCS):
            tree = ast.parse(script_path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        root_mod = alias.name.split(".")[0]
                        self.assertNotIn(root_mod, ("PIL", "numpy", "yaml"), f"Forbidden import {root_mod} in {script_path.name}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    root_mod = node.module.split(".")[0]
                    self.assertNotIn(root_mod, ("PIL", "numpy", "yaml"), f"Forbidden from-import {root_mod} in {script_path.name}")

    def test_03_verify_claims_pass_unbacked_and_quarantine(self) -> None:
        """Tests verify_claims.py positive VRF pass, unbacked claim detection, and Quarantine Zone exclusion."""
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            src_md = tdir / "Project_Alpha_Hardware.md"
            src_md.write_text(
                "---\nentity: Client_Alpha\nproject: Project_Alpha\n---\n"
                "# Alpha Hardware Specs\n"
                "- Fasteners: 4x M3x16 SHCS\n"
                "- Supply Voltage: 24 V\n"
                "- Bore Diameter: 12.5 mm\n"
                "<!-- QUARANTINE-ZONE:START -->\n"
                "- Unverified Rumor: 999 kPa pressure\n"
                "<!-- QUARANTINE-ZONE:END -->\n",
                encoding="utf-8",
            )

            # 1. Valid target backed by source -> exit 0 + VRF receipt
            good_target = tdir / "README_good.md"
            good_target.write_text(
                "# Alpha Assembly\nMount the bracket using 4x M3x16 SHCS and connect the 24 V supply to the 12.5 mm bore housing.\n",
                encoding="utf-8",
            )
            proc_ok = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(good_target), "--sources", str(src_md)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout + proc_ok.stderr)
            self.assertRegex(proc_ok.stdout, r"VRF-[0-9a-fA-F]{12}")

            # 2. Target citing quarantined 999 kPa -> must FAIL (exit 1) because Quarantine HTML zone is stripped
            bad_quarantine_target = tdir / "README_quarantined_num.md"
            bad_quarantine_target.write_text(
                "# Alpha Assembly\nOperating at 999 kPa pressure.\n",
                encoding="utf-8",
            )
            proc_q = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(bad_quarantine_target), "--sources", str(src_md)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_q.returncode, 1, "Quarantined number 999 kPa should not whitelist target claim!")
            self.assertIn("999 kPa", proc_q.stdout)

            # 3. Source file inside Quarantine/ folder -> rejected with QUARANTINE_SOURCE_REJECTED
            q_folder = tdir / "Quarantine"
            q_folder.mkdir()
            q_file = q_folder / "unverified_notes.md"
            q_file.write_text("Spec: 500 mm travel\n", encoding="utf-8")
            proc_qdir = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(good_target), "--sources", str(q_file)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_qdir.returncode, 0)
            self.assertIn("QUARANTINE_SOURCE_REJECTED", proc_qdir.stdout + proc_qdir.stderr)

            # 4. Backward-compatible aliases (--require-anchors, --require-git-clean-sources, --project-dir)
            proc_alias = subprocess.run(
                [
                    sys.executable,
                    str(VERIFY_CLAIMS),
                    "--target",
                    str(good_target),
                    "--sources",
                    str(src_md),
                    "--project-dir",
                    str(tdir),
                    "--require-anchors",
                    "--require-git-clean-sources",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_alias.returncode, 0, proc_alias.stdout + proc_alias.stderr)

    def test_04_inspect_hardware_ecosystem_stl_and_cfg(self) -> None:
        """Tests inspect_hardware_ecosystem.py on a synthetic ASCII STL, firmware .cfg, --json-out, and --sync-manifest entity preservation."""
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            repo = tdir / "Sample_Hardware_Repo"
            (repo / "STL_Files").mkdir(parents=True)
            stl_file = repo / "STL_Files" / "Bracket_Mount.stl"
            stl_file.write_text(
                "solid bracket\n"
                "  facet normal 0 0 1\n"
                "    outer loop\n"
                "      vertex 0.0 0.0 0.0\n"
                "      vertex 40.0 0.0 0.0\n"
                "      vertex 40.0 25.0 10.0\n"
                "    endloop\n"
                "  endfacet\n"
                "endsolid bracket\n",
                encoding="utf-8",
            )
            cfg_file = repo / "control.cfg"
            cfg_file.write_text(
                "[stepper_x]\nstep_pin: PA1\ndir_pin: !PA2\nrotation_distance: 40\n",
                encoding="utf-8",
            )
            mem_root = tdir / "memory"
            proj_dir = mem_root / "Projects" / "Sample_Hardware_Repo"
            proj_dir.mkdir(parents=True)
            (proj_dir / "Sample_Hardware_Repo.md").write_text(
                "---\nproject: Sample_Hardware_Repo\nentity: Client_Beta\ncompartment: private\nmode: headless\nlocal_path: "
                + str(repo)
                + "\n---\n# Sample_Hardware_Repo\n",
                encoding="utf-8",
            )
            json_out = tdir / "hw_telemetry.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(INSPECT_HW),
                    "--repo",
                    str(repo),
                    "--memory-root",
                    str(mem_root),
                    "--project",
                    "Sample_Hardware_Repo",
                    "--sync-manifest",
                    "--json-out",
                    str(json_out),
                    "--force-rescan",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(json_out.is_file())
            hw_md = (proj_dir / "Sample_Hardware_Repo_Hardware.md").read_text(encoding="utf-8")
            self.assertIn("entity: Client_Beta", hw_md)
            self.assertIn("<!-- AUTO-HARDWARE-CAD:START -->", hw_md)
            self.assertIn("<!-- AUTO-HARDWARE-CFG:START -->", hw_md)
            self.assertIn("Bracket_Mount.stl", hw_md)
            self.assertIn("control.cfg", hw_md)

    def test_05_render_diagram_svg(self) -> None:
        """Tests render_diagram.py SVG generation across a sample column_dataflow spec."""
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            spec_path = tdir / "spec.json"
            svg_path = tdir / "out.svg"
            spec = {
                "archetype": "column_dataflow",
                "title": "TEST PIPELINE",
                "subtitle": "Unit Test Spec",
                "columns": [
                    {
                        "header": "STAGE 1",
                        "nodes": [{"id": "n1", "title": "Input Node", "lines": ["24 V DC Input"]}],
                    },
                    {
                        "header": "STAGE 2",
                        "nodes": [{"id": "n2", "title": "Output Node", "lines": ["5 V Regulated"]}],
                    },
                ],
                "connectors": [{"from_node": "n1", "to_node": "n2", "label": "Buck Bus"}],
            }
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            proc = subprocess.run(
                [
                    sys.executable,
                    str(RENDER_DIAGRAM),
                    "--spec",
                    str(spec_path),
                    "--palette",
                    "default_dark",
                    "--output",
                    str(svg_path),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue(svg_path.is_file())
            svg_txt = svg_path.read_text(encoding="utf-8")
            self.assertIn("<svg", svg_txt)
            self.assertIn("TEST PIPELINE", svg_txt)
            self.assertIn("#38BDF8", svg_txt, "Expected clean-room cyan accent from Diagram_Palettes.json")

            proc_list = subprocess.run(
                [sys.executable, str(RENDER_DIAGRAM), "--list-palettes"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_list.returncode, 0, proc_list.stderr)
            self.assertIn("Engineering Dark Slate", proc_list.stdout)

    def test_06_audit_repo_docs_and_stdlib_png_helper(self) -> None:
        """Tests audit_repo_docs.py (--skip-image-check) and format_image._inspect_png_stdlib."""
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            png_path = tdir / "sample.png"
            png_path.write_bytes(_make_minimal_rgba_png(80, 80))

            # Verify stdlib PNG inspector directly
            sys.path.insert(0, str(FORMAT_IMAGE.parent))
            import format_image  # type: ignore
            ok, reason = format_image._inspect_png_stdlib(str(png_path))
            self.assertTrue(ok, reason)
            self.assertIn("80x80", reason)

            # Verify audit_repo_docs.py on a clean software Markdown file with --skip-image-check
            readme = tdir / "README.md"
            readme.write_text(
                "# Clean Module\n\n> [!NOTE]\n> Verified module documentation.\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    str(AUDIT_DOCS),
                    str(readme),
                    "--repo-type",
                    "software",
                    "--skip-image-check",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    @unittest.skipUnless(
        (REPO_ROOT / "addons" / "author-voice-cadence").is_dir(),
        "Optional author-voice-cadence add-on is not installed",
    )
    def test_07_extract_voice_cadence_cleanroom_pf04(self) -> None:
        """Tests addons/author-voice-cadence/scripts/extract_voice_cadence.py (PF-04 fix)."""
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            inbox = tdir / "inbox"
            inbox.mkdir()
            sample_post = (
                "Today was spent testing the new manifold geometry because the previous revision showed "
                "excessive pressure drop across the rear plenum. That was a real bottleneck. "
                "When you route a tight bend right after the impeller outlet, boundary-layer separation "
                "chokes the effective cross-section, which means the blower works twice as hard for half the airflow. "
                "We widened the transition radius and re-tested on the bench, and static pressure recovery improved immediately.\n\n---\n\n"
                "Just a quick update on the firmware state machine. Originally I tried polling the sensor over I2C "
                "inside the main loop, though bus contention caused jitter during high-speed stepping. "
                "Make sure you bind the interrupt pin directly before enabling the heater loop so thermal faults trip deterministically."
            )
            (inbox / "devlog_samples.md").write_text(sample_post, encoding="utf-8")
            out_report = tdir / "Cadence_Report.md"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(EXTRACT_VOICE),
                    "--inbox",
                    str(inbox),
                    "--scope",
                    "all",
                    "--min-words",
                    "40",
                    "--output",
                    str(out_report),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertTrue(out_report.is_file())
            rep_txt = out_report.read_text(encoding="utf-8")
            self.assertIn("Multi-Scale Sentence Cadence", rep_txt)

    def test_08_sandbox_runner_spec_workspace_and_faults(self) -> None:
        """Tests sandbox_runner.py live execution via --workspace, --spec, and --faults."""
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            ws = tdir / "ws"
            ws.mkdir()
            (ws / "sample.txt").write_text("clean baseline\n", encoding="utf-8")
            spec_file = tdir / "sandbox_spec.json"
            spec_file.write_text(
                json.dumps(
                    {
                        "name": "unit_test_spec",
                        "controls": [
                            {"id": "c1", "cmd": "test -f sample.txt"}
                        ],
                        "faults": [
                            {
                                "id": "f1",
                                "setup_cmd": "printf 'corrupted\\n' > sample.txt",
                                "validator_cmd": "grep -q 'clean baseline' sample.txt",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SANDBOX_RUNNER),
                    "--mode",
                    "dry-run",
                    "--workspace",
                    str(ws),
                    "--cwd",
                    str(ws),
                    "--spec",
                    str(spec_file),
                    "--faults",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("Status: PASS", proc.stdout)
            self.assertIn("Controls: 1/1 passed", proc.stdout)
            self.assertIn("+faults: 1/1 caught", proc.stdout)
            self.assertIn("Live Host Mutations: 0", proc.stdout)
            self.assertEqual((ws / "sample.txt").read_text(encoding="utf-8"), "clean baseline\n")

    def test_09_cross_script_memory_verify_claims_and_hardware_sync(self) -> None:
        """Tests PF-19..PF-23 cross-script interactions between sync_memory, inspect_hardware_ecosystem, and verify_claims."""
        sync_memory = REPO_ROOT / "skills/project-memory/scripts/sync_memory.py"
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            mem_root = tdir / "memory"
            alpha_repo = tdir / "repos" / "Actuator_Module"
            beta_repo = tdir / "repos" / "Telemetry_Router"
            alpha_repo.mkdir(parents=True)
            beta_repo.mkdir(parents=True)

            # Create STEP (no LENGTH_UNIT, mm coordinates 85x60x32.5 + CIRCLE bores) and CFG (step_pin/dir_pin)
            (alpha_repo / "actuator_housing.step").write_text(
                "ISO-10303-21;\nHEADER;\n"
                "FILE_NAME('actuator_housing.step','2026-11-05T08:00:00',(''),(''),'Onshape','','');\n"
                "ENDSEC;\nDATA;\n"
                "#1=PRODUCT('actuator_housing','actuator_housing','',(#2));\n"
                "#10=CARTESIAN_POINT('',(0.0,0.0,0.0));\n"
                "#11=CARTESIAN_POINT('',(85.0,60.0,32.5));\n"
                "#20=CIRCLE('',#21,1.6);\n"
                "#22=CIRCLE('',#23,2.5);\n"
                "ENDSEC;\nEND-ISO-10303-21;\n",
                encoding="utf-8",
            )
            (alpha_repo / "actuator.cfg").write_text(
                "[stepper_x]\nstep_pin: PB4\ndir_pin: PB5\n[fan_generic cooling_blower]\npin: PA8\n",
                encoding="utf-8",
            )
            (beta_repo / "router.py").write_text("WORKERS = 4\nPORTS = 8\n", encoding="utf-8")

            # Initialize memory and onboard both projects under distinct entities
            subprocess.run(
                [sys.executable, str(sync_memory), "--init-memory", "--memory-root", str(mem_root), "--mode", "headless"],
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                [
                    sys.executable,
                    str(sync_memory),
                    "--memory-root",
                    str(mem_root),
                    "--init-project",
                    "Actuator_Module",
                    "--repo-path",
                    str(alpha_repo),
                    "--entity",
                    "Client_Alpha",
                    "--type",
                    "hardware",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                [
                    sys.executable,
                    str(sync_memory),
                    "--memory-root",
                    str(mem_root),
                    "--init-project",
                    "Telemetry_Router",
                    "--repo-path",
                    str(beta_repo),
                    "--entity",
                    "Client_Beta",
                    "--type",
                    "software",
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            # Populate Section 3 Verified Fasteners in Actuator_Module_Hardware.md
            hw_md = mem_root / "Projects/Actuator_Module/Actuator_Module_Hardware.md"
            hw_txt = hw_md.read_text(encoding="utf-8")
            hw_txt = hw_txt.replace(
                "| `[TBD: sub_assembly]` | `[TBD: fastener_spec]` | `[TBD: qty]` | `[TBD: source_anchor]` | Populate from verified CAD/BOM sources only. |",
                "| Housing | 6x M3x12 SHCS | 6 | `actuator.cfg#L1-L5` | Verified housing fastener schedule. |",
            )
            hw_md.write_text(hw_txt, encoding="utf-8")

            # PF-20 & PF-22: Run inspect_hardware_ecosystem.py --sync-manifest using relative local_path from a different cwd
            proc_hw = subprocess.run(
                [
                    sys.executable,
                    str(INSPECT_HW),
                    "--memory-root",
                    str(mem_root),
                    "--project",
                    "Actuator_Module",
                    "--sync-manifest",
                ],
                cwd=str(tdir),
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_hw.returncode, 0, proc_hw.stdout + proc_hw.stderr)
            synced_hw = hw_md.read_text(encoding="utf-8")
            # PF-20: Section 3 Fasteners preserved, 32.50 x 60.00 x 85.00 mm scale, CIRCLE bores, PB4/PB5 pins, zero WikiLinks
            self.assertIn("6x M3x12 SHCS", synced_hw)
            self.assertIn("32.50 × 60.00 × 85.00", synced_hw)
            self.assertIn("Ø3.20mm", synced_hw)
            self.assertIn("`PB4`", synced_hw)
            self.assertIn("`PB5`", synced_hw)
            self.assertNotIn("[[", synced_hw)

            # Save a SESSION-HANDOFF note containing an unverified preliminary discussion spec (4x M3x8 BHCS)
            subprocess.run(
                [
                    sys.executable,
                    str(sync_memory),
                    "--memory-root",
                    str(mem_root),
                    "--project",
                    "Actuator_Module",
                    "--save-handoff",
                    "--stopped-at",
                    "Discussed preliminary 4x M3x8 BHCS and 95 kPa test pressure.",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            # Populate Telemetry_Router.md with Client_Beta specs (4 workers, 8 ports)
            beta_md = mem_root / "Projects/Telemetry_Router/Telemetry_Router.md"
            beta_md.write_text(
                beta_md.read_text(encoding="utf-8") + "\n## Verified Router Specs\n- Concurrency: 4 workers across 8 ports.\n",
                encoding="utf-8",
            )

            alpha_hub = mem_root / "Projects/Actuator_Module/Actuator_Module.md"

            # PF-19: Draft claiming 95 kPa or 4x M3x8 BHCS from SESSION-HANDOFF must FAIL verify_claims.py
            bad_handoff_draft = tdir / "draft_handoff_leak.md"
            bad_handoff_draft.write_text(
                "# Actuator Spec\n- Pressure: 95 kPa\n- Fasteners: 4x M3x8 BHCS\n",
                encoding="utf-8",
            )
            proc_pf19 = subprocess.run(
                [
                    sys.executable,
                    str(VERIFY_CLAIMS),
                    "--target",
                    str(bad_handoff_draft),
                    "--sources",
                    str(alpha_hub),
                    str(hw_md),
                    "--entity",
                    "Client_Alpha",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_pf19.returncode, 0, "PF-19: SESSION-HANDOFF specs must not enter verified whitelist")

            # PF-21: Draft for Client_Alpha borrowing Client_Beta's '4 workers' / '8 ports' must FAIL with CROSS_ENTITY_BORROWING
            bad_cross_draft = tdir / "draft_cross_entity.md"
            bad_cross_draft.write_text(
                "# Actuator Spec\n- Housing Fasteners: 6x M3x12 SHCS\n- Controller: 4 workers across 8 ports\n",
                encoding="utf-8",
            )
            proc_pf21 = subprocess.run(
                [
                    sys.executable,
                    str(VERIFY_CLAIMS),
                    "--target",
                    str(bad_cross_draft),
                    "--sources",
                    str(alpha_hub),
                    str(hw_md),
                    str(beta_md),
                    "--entity",
                    "Client_Alpha",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_pf21.returncode, 0, "PF-21: Cross-entity counted nouns must be blocked")
            self.assertIn("CROSS_ENTITY_BORROWING", proc_pf21.stdout)

            # PF-23: Clean Client_Alpha draft quoting `actuator.cfg#L1-L5` from _Hardware.md must PASS
            clean_alpha_draft = tdir / "draft_clean_alpha.md"
            clean_alpha_draft.write_text(
                "# Actuator Spec\n"
                "- Housing Envelope: 32.50 × 60.00 × 85.00 mm\n"
                "- Housing Fasteners: 6x M3x12 SHCS\n"
                "- Stepper Pins: `PB4`, `PB5` (`actuator.cfg#L1-L5`)\n",
                encoding="utf-8",
            )
            proc_pf23 = subprocess.run(
                [
                    sys.executable,
                    str(VERIFY_CLAIMS),
                    "--target",
                    str(clean_alpha_draft),
                    "--sources",
                    str(alpha_hub),
                    str(hw_md),
                    str(beta_md),
                    "--entity",
                    "Client_Alpha",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_pf23.returncode, 0, proc_pf23.stdout + proc_pf23.stderr)
            self.assertIn("VRF-", proc_pf23.stdout)


if __name__ == "__main__":
    unittest.main()
