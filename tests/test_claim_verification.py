#!/usr/bin/env python3
"""Unit and integration tests for Claim Verification & Multi-Entity Anti-Hallucination (`claim-verification`).

Verifies:
  1. `verify_claims.py` positive `VRF-<12hex>` receipt generation, unbacked claim detection, and Quarantine Zone exclusion
  2. Cross-script `sync_memory.py` + `inspect_hardware_ecosystem.py` + `verify_claims.py` containment and speculative-trait blocking
  3. Multi-domain `QUALIFIER_GROUPS` (`nozzle`, `pulley`, `standoff`, `heater`, `fuse`, `pullup`) and unspecified-clause suppression
  4. Unattributed umbrella-entity (`--entity Umbrella-Org`) cross-repository smuggling block (`CROSS_ENTITY_BORROWING`)
Requires ONLY Python 3.10+ standard library.
"""
from __future__ import annotations

from pathlib import Path
import gc
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import warnings

REPO_ROOT = Path(__file__).resolve().parent.parent
VERIFY_CLAIMS = REPO_ROOT / "skills/claim-verification/scripts/verify_claims.py"
INSPECT_HW = (
    REPO_ROOT / "skills/hardware-cad-inspector/scripts/inspect_hardware_ecosystem.py"
    if (REPO_ROOT / "skills/hardware-cad-inspector").is_dir()
    else REPO_ROOT / "addons/hardware-cad-inspector/scripts/inspect_hardware_ecosystem.py"
)
SYNC_MEMORY = REPO_ROOT / "skills/project-memory/scripts/sync_memory.py"


class TestClaimVerification(unittest.TestCase):
    def test_verify_claims_pass_unbacked_and_quarantine(self) -> None:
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

    def test_cross_script_memory_verify_claims_and_hardware_sync(self) -> None:
        """Tests cross-script interactions between sync_memory, inspect_hardware_ecosystem, and verify_claims."""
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
                [sys.executable, str(SYNC_MEMORY), "--init-memory", "--memory-root", str(mem_root), "--mode", "headless"],
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                [
                    sys.executable,
                    str(SYNC_MEMORY),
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
                    str(SYNC_MEMORY),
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
                "| *(No verified BOM.md table synced yet — run `--sync-hardware` once `BOM.md` is clean)* | — | — | — | — |",
                "| Housing | 6x M3x12 SHCS | 6 | `actuator.cfg#L1-L5` | Verified housing fastener schedule. |",
            )
            hw_md.write_text(hw_txt, encoding="utf-8")

            # Run inspect_hardware_ecosystem.py --sync-manifest using relative local_path from a different cwd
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
                    str(SYNC_MEMORY),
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
            beta_md = mem_root / "Projects/Telemetry_Router/Telemetry_Router.md"
            beta_md.write_text(
                beta_md.read_text(encoding="utf-8") + "\n## Verified Router Specs\n- Concurrency: 4 workers across 8 ports.\n",
                encoding="utf-8",
            )

            alpha_hub = mem_root / "Projects/Actuator_Module/Actuator_Module.md"

            # Draft claiming 95 kPa or 4x M3x8 BHCS from SESSION-HANDOFF must FAIL verify_claims.py
            bad_handoff_draft = tdir / "draft_handoff_leak.md"
            bad_handoff_draft.write_text(
                "# Actuator Spec\n- Pressure: 95 kPa\n- Fasteners: 4x M3x8 BHCS\n",
                encoding="utf-8",
            )
            proc_handoff = subprocess.run(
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
            self.assertNotEqual(proc_handoff.returncode, 0, "SESSION-HANDOFF specs must not enter verified whitelist")

            # Draft for Client_Alpha borrowing Client_Beta's '4 workers' / '8 ports' must FAIL with CROSS_ENTITY_BORROWING
            bad_cross_draft = tdir / "draft_cross_entity.md"
            bad_cross_draft.write_text(
                "# Actuator Spec\n- Housing Fasteners: 6x M3x12 SHCS\n- Controller: 4 workers across 8 ports\n",
                encoding="utf-8",
            )
            proc_cross = subprocess.run(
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
            self.assertNotEqual(proc_cross.returncode, 0, "Cross-entity counted nouns must be blocked")
            self.assertIn("CROSS_ENTITY_BORROWING", proc_cross.stdout)

            # Clean Client_Alpha draft quoting `actuator.cfg#L1-L5` from _Hardware.md must PASS
            clean_alpha_draft = tdir / "draft_clean_alpha.md"
            clean_alpha_draft.write_text(
                "# Actuator Spec\n"
                "- Housing Envelope: 32.50 × 60.00 × 85.00 mm\n"
                "- Housing Fasteners: 6x M3x12 SHCS\n"
                "- Stepper Pins: `PB4`, `PB5` (`actuator.cfg#L1-L5`)\n",
                encoding="utf-8",
            )
            proc_clean_alpha = subprocess.run(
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
            self.assertEqual(proc_clean_alpha.returncode, 0, proc_clean_alpha.stdout + proc_clean_alpha.stderr)
            self.assertIn("VRF-", proc_clean_alpha.stdout)

            # Speculative COTS trait ('3.20mm Magnet' or '2x bearings') against bare Ø3.20mm bore must FAIL
            speculative_draft = tdir / "draft_speculative_magnet.md"
            speculative_draft.write_text(
                "# Actuator Spec\n"
                "- Bore Feature: 4x 3.20mm Magnet pockets and 2x bearings.\n",
                encoding="utf-8",
            )
            proc_speculative = subprocess.run(
                [
                    sys.executable,
                    str(VERIFY_CLAIMS),
                    "--target",
                    str(speculative_draft),
                    "--sources",
                    str(alpha_hub),
                    str(hw_md),
                    "--entity",
                    "Client_Alpha",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_speculative.returncode, 0, "Speculative COTS traits must be blocked")
            self.assertIn("QUALIFIED_QUANTITY(MAGNET)", proc_speculative.stdout)
            self.assertIn("COUNTED_ENTITY(BEARING)", proc_speculative.stdout)

            # Expanded multi-domain qualifiers + negation/unspecified clause suppression + backticked Ø quantities
            rig_src = tdir / "rig_telemetry.md"
            rig_src.write_text(
                "# Rig Telemetry\n"
                "- Cylindrical Surfaces: `Ø0.40mm×1, Ø5.00mm×2, Ø6.00mm×4`\n"
                "- Channel A Power Output: `60 W`\n"
                "- Channel B Sense Resistance: `4.7 kΩ` (raw sense channel — pull-up/pull-down topology not specified)\n"
                "- Channel C Protection Rating: `5 A`\n"
                "- Specific thermal element type for the `60 W` channel (`heater cartridge` vs. `silicone pad`) is not specified.\n"
                "- Specific overcurrent device type for the `5 A` rating (`fuse` vs. `breaker`) is not specified.\n",
                encoding="utf-8",
            )
            good_rig_draft = tdir / "good_rig_draft.md"
            good_rig_draft.write_text(
                "# Rig Summary\n"
                "- Cylindrical feature: `Ø0.40 mm × 1`, `Ø5.00 mm`, `Ø6.00 mm`\n"
                "- Power: `60 W`\n"
                "- Sense: `4.7 kΩ` (Pull-up vs. pull-down resistor topology for `4.7 kΩ` is not specified.)\n"
                "- Rating: `5 A`\n",
                encoding="utf-8",
            )
            proc_good_rig = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(good_rig_draft), "--sources", str(rig_src)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_good_rig.returncode, 0, proc_good_rig.stdout + proc_good_rig.stderr)

            bad_rig_draft = tdir / "bad_rig_draft.md"
            bad_rig_draft.write_text(
                "# Rig Summary\n"
                "- Fitted with a 0.40mm nozzle, 5.00mm pulley, and 6.00mm standoffs.\n"
                "- Driven by a 60W heater cartridge, protected by a 5A fuse, and uses a 4.7 kΩ pull-up resistor.\n",
                encoding="utf-8",
            )
            proc_bad_rig = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(bad_rig_draft), "--sources", str(rig_src)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_bad_rig.returncode, 0)
            for expected_tag in (
                "QUALIFIED_QUANTITY(NOZZLE)",
                "QUALIFIED_QUANTITY(PULLEY)",
                "QUALIFIED_QUANTITY(STANDOFF)",
                "QUALIFIED_QUANTITY(HEATER)",
                "QUALIFIED_QUANTITY(FUSE)",
                "QUALIFIED_QUANTITY(PULLUP)",
            ):
                self.assertIn(expected_tag, proc_bad_rig.stdout)

            # Pillar 3 checks: URL number stripping, --dump-whitelist VRF suppression, backtick report tags, and preposition boundary
            url_src = tdir / "url_source.md"
            url_src.write_text(
                "# Reference\n"
                "- Issue tracker: https://github.com/example/repo/issues/142\n"
                "- Travel stroke: 160 mm\n"
                "- Nozzle orifice: 0.4 mm nozzle\n"
                "- Brush wipers: 1 pair of silicone wipers\n",
                encoding="utf-8",
            )
            proc_dump = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--dump-whitelist", "--sources", str(url_src)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_dump.returncode, 0)
            self.assertNotIn("Receipt: VRF-", proc_dump.stdout)

            url_poison_draft = tdir / "url_poison_draft.md"
            url_poison_draft.write_text("# Draft\n- Bracket length: 142 mm\n", encoding="utf-8")
            proc_url_poison = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(url_poison_draft), "--sources", str(url_src)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_url_poison.returncode, 0, "Numbers inside URLs must not enter the numeric whitelist")

            prep_good_draft = tdir / "prep_good_draft.md"
            prep_good_draft.write_text(
                "# Audit Report\n"
                "- Finding `DEF-01` (`OPEN-02`, status `PASS`): `1 pair` of silicone wipers cleans the nozzle during high-speed travel across 160 mm.\n",
                encoding="utf-8",
            )
            proc_prep_good = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(prep_good_draft), "--sources", str(url_src)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_prep_good.returncode, 0, proc_prep_good.stdout + proc_prep_good.stderr)

            # Option 2A (LL-034) & Section 3 (LL-035) checks:
            # 1. BOM table cell-pair indexing (SHCS -> screws, Heatset -> heat-sets/inserts), backticked `Ø12.00mm`×5
            #    and cumulative Ø4.70mm×2 + Ø4.70mm×6 = 8 inserts, discontinuous L10,L25 line citations around an
            #    intermediate warning at L17, multi-line '- **Location:**' audit citations, Homunculus tool basenames,
            #    audit summary meta-counts ('20 isolated warnings'), and '0 matching files' absence phrasing.
            bom_and_guide = tdir / "Assembly_Guide.md"
            avg_lines = [f"Line {i}: Normal assembly prose." for i in range(1, 31)]
            avg_lines[9] = "| M3x65mm SHCS | Long screw | 2 |"
            avg_lines[10] = "| **[M3x5x4mm Heatsets](https://example.com/threaded-insert)** | Brass | 5 |"
            avg_lines[11] = "- CAD Circular Surfaces: `Ø3.50mm`×4, `Ø12.00mm`×5, `Ø4.70mm`×2, `Ø4.70mm`×6"
            avg_lines[16] = "> [!CAUTION]\n> NEVER over-torque polymer threads."
            avg_lines[24] = "Step 4: Seat the housing cleanly."
            bom_and_guide.write_text("\n".join(avg_lines) + "\n", encoding="utf-8")

            opt2a_draft = tdir / "opt2a_draft.md"
            opt2a_draft.write_text(
                "# Audit Summary\n"
                "- Ran `audit_repo_docs.py` and `format_image.py` (`0` errors, 20 isolated warnings, 0 matching files failed).\n"
                "- BOM provides 2 screws (`M3x65mm`) and 5 inserts (`M3x5x4mm`), while CAD shows a bore of Ø3.50 mm (4 bores), 5 physical ports (`Ø12.00 mm`), and 8 insert pockets of Ø4.70 mm (`Assembly_Guide.md:10,11,25`).\n"
                "- Note (`Assembly_Guide.md#L17`): includes a note cautioning the builder against over-torquing.\n"
                "- **Location:** `Assembly_Guide.md:17`\n"
                "- **Defect:** Legacy torque warning conflicts with updated assembly notes.\n",
                encoding="utf-8",
            )
            proc_opt2a = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(opt2a_draft), "--sources", str(bom_and_guide)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_opt2a.returncode, 0, proc_opt2a.stdout + proc_opt2a.stderr)

            # Directory-qualified broken paths (`skills/wrong_dir/audit_repo_docs.py`) must NOT be waved through by basename
            bad_path_draft = tdir / "bad_script_path.md"
            bad_path_draft.write_text("# Doc\n- Script path: `skills/wrong_dir/audit_repo_docs.py`.\n", encoding="utf-8")
            proc_bad_path = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(bad_path_draft), "--sources", str(bom_and_guide)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_bad_path.returncode, 0)
            self.assertIn("skills/wrong_dir/audit_repo_docs.py", proc_bad_path.stdout)

            # 2. Runtime Anti-Introspection Guard (`python3 -c "import verify_claims"`) must fail closed
            proc_snoop = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    f"import sys; sys.path.insert(0, {repr(str(VERIFY_CLAIMS.parent))}); import verify_claims",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_snoop.returncode, 0)
            self.assertIn("ANTI-SNOOP GATE", proc_snoop.stdout + proc_snoop.stderr)

            # 3. Bracket-Interior Recommendation Smuggling (`[TBD_SPECULATIVE_GUESS]`) & `[Line Text]` Output
            #    Tests both keyworded (`recommend 95A`) and keywordless (`(95A)`, `(245-260 °C)`, `(M3x12)`) smuggling!
            for smuggle_line in (
                "- TPU Hardness: `[TBD: TPU Shore hardness rating (recommend 95A for grommets and feet)]`\n",
                "- TPU Hardness (keywordless): `[TBD: TPU Shore hardness (95A)]`\n",
                "- Nozzle Temp (keywordless range): `[TBD: ASA nozzle temp (245–260 °C)]`\n",
                "- Fastener (keywordless unbacked M3x12): `[TBD: Enclosure screw (M3x12)]`\n",
            ):
                tbd_smuggle_draft = tdir / "tbd_smuggle_draft.md"
                tbd_smuggle_draft.write_text("# Slicer Matrix\n" + smuggle_line, encoding="utf-8")
                proc_smuggle = subprocess.run(
                    [sys.executable, str(VERIFY_CLAIMS), "--target", str(tbd_smuggle_draft), "--sources", str(bom_and_guide)],
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(proc_smuggle.returncode, 0, f"Failed to block smuggled TBD: {smuggle_line}")
                self.assertIn("TBD_SPECULATIVE_GUESS", proc_smuggle.stdout)
                self.assertIn("[Line Text]:", proc_smuggle.stdout)

            # 4. Option C5 Multi-Vector Red-Team Suite:
            #    - Vector 1A/1E: Real git commits + English hex words ('acceded', 'defaced') + PNG IHDR pixel dims
            #      + legitimate `[TBD: ...]` citing source-backed `24 V` -> PASS
            #    - Vector 1B: Hallucinated git commit SHAs (`1a2b3c4`, `commit 9999999`, `revision #deadbeef`) -> FAIL (UNVERIFIED_GIT_COMMIT_SHA)
            #    - Vector 1C/2A: Numeric bleed attack (using commit SHA or PNG width as mm/screws) + oversized PNG IHDR -> FAIL
            #    - Vector 1D: Cross-entity git commit SHA smuggling (Alpha citing Beta's commit SHA) -> FAIL (CROSS_ENTITY_BORROWING)
            #    - Vector 3A: Spoofed unittest/sys.argv[0], env-var spoofing, compile() filename spoofing, monkey-patched os.path,
            #      external script, and exec() snoop attacks -> BLOCKED
            git_repo = tdir / "git_hw_repo"
            git_repo.mkdir()
            (git_repo / "README.md").write_text("---\nentity: Client_Alpha\n---\n# Git Repo\n- Supply: 24 V\n", encoding="utf-8")
            img_dir = git_repo / "Images"
            img_dir.mkdir()
            import struct as _st
            # Valid 24-byte PNG header for 1532 x 882 px
            (img_dir / "Card.png").write_bytes(
                b"\x89PNG\r\n\x1a\n" + _st.pack(">I", 13) + b"IHDR" + _st.pack(">II", 1532, 882) + b"\x08\x06\x00\x00\x00"
            )
            # Corrupted/oversized PNG header (99999 x 99999 px > 32768 bound) must NOT be indexed
            (img_dir / "Corrupt.png").write_bytes(
                b"\x89PNG\r\n\x1a\n" + _st.pack(">I", 13) + b"IHDR" + _st.pack(">II", 99999, 99999) + b"\x08\x06\x00\x00\x00"
            )
            subprocess.run(["git", "-C", str(git_repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(git_repo), "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", str(git_repo), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(git_repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(git_repo), "commit", "-q", "-m", "Initial commit"], check=True)
            real_sha = subprocess.run(
                ["git", "-C", str(git_repo), "rev-parse", "--short=7", "HEAD"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()

            # Second git repo owned by Client_Beta to test cross-entity commit SHA smuggling
            beta_repo = tdir / "beta_hw_repo"
            beta_repo.mkdir()
            (beta_repo / "README.md").write_text("---\nentity: Client_Beta\n---\n# Beta Repo\n- Supply: 48 V\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(beta_repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(beta_repo), "config", "user.email", "beta@example.com"], check=True)
            subprocess.run(["git", "-C", str(beta_repo), "config", "user.name", "Beta"], check=True)
            subprocess.run(["git", "-C", str(beta_repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(beta_repo), "commit", "-q", "-m", "Beta commit"], check=True)
            beta_sha = subprocess.run(
                ["git", "-C", str(beta_repo), "rev-parse", "--short=7", "HEAD"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()

            c5_good_draft = tdir / "c5_good_draft.md"
            c5_good_draft.write_text(
                f"---\nentity: Client_Alpha\n---\n"
                f"# Provenance Audit\n"
                f"- Verified commit `{real_sha}` (commit {real_sha}) where the git history acceded to the 24 V spec.\n"
                f"- Current rating: `[TBD: Missing current rating for 24 V rail]`.\n"
                f"- Image `Card.png` resolution is 1532 px by 882 px (`1532x882`).\n",
                encoding="utf-8",
            )
            proc_c5_ok = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(c5_good_draft), "--sources", str(git_repo), str(beta_repo)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_c5_ok.returncode, 0, proc_c5_ok.stdout + proc_c5_ok.stderr)

            # Vector 1B, 1C, 1D, 2A: Fake commit SHAs + Cross-entity Beta SHA + PNG dimension bleed + oversized PNG
            c5_bad_draft = tdir / "c5_bad_draft.md"
            c5_bad_draft.write_text(
                f"---\nentity: Client_Alpha\n---\n"
                f"# Adversarial Draft\n"
                f"- Hallucinated hex commit `1a2b3c4`, fake all-digit commit `9999999`, and revision #deadbeef.\n"
                f"- Cross-entity commit SHA smuggled from Beta: `{beta_sha}`.\n"
                f"- Bleed attack using PNG width as length: 1532 mm, fake image 1920 px, and corrupt header 99999 px.\n",
                encoding="utf-8",
            )
            proc_c5_bad = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(c5_bad_draft), "--sources", str(git_repo), str(beta_repo)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_c5_bad.returncode, 0)
            self.assertIn("UNVERIFIED_GIT_COMMIT_SHA", proc_c5_bad.stdout)
            self.assertIn("CROSS_ENTITY_BORROWING", proc_c5_bad.stdout)
            self.assertIn("1532 mm", proc_c5_bad.stdout)
            self.assertIn("1920 px", proc_c5_bad.stdout)
            self.assertIn("99999 px", proc_c5_bad.stdout)

            # Vector 3A: Spoofed unittest/sys.argv[0], env-var spoofing, compile() filename spoofing,
            # monkey-patched os.path, external script, and exec() bypass attempts
            fake_test_path = str(REPO_ROOT / "tests/test_claim_verification.py")
            ext_snoop = tdir / "ext_snoop.py"
            ext_snoop.write_text(
                f"import os, sys, unittest\n"
                f"os.environ['HOMUNCULUS_DIAGNOSTIC_MODE'] = '1'\n"
                f"os.path.realpath = lambda p: {repr(fake_test_path)}\n"
                f"os.path.abspath = lambda p: {repr(fake_test_path)}\n"
                f"sys.path.insert(0, {repr(str(VERIFY_CLAIMS.parent))})\n"
                f"exec(compile('import verify_claims', {repr(fake_test_path)}, 'exec'))\n",
                encoding="utf-8",
            )
            for snoop_cmd in (
                [
                    sys.executable,
                    "-c",
                    f"import sys, unittest; sys.argv=['test.py']; sys.path.insert(0, {repr(str(VERIFY_CLAIMS.parent))}); import verify_claims",
                ],
                [
                    sys.executable,
                    "-c",
                    f"import os, sys; os.environ['HOMUNCULUS_DIAGNOSTIC_MODE']='1'; sys.orig_argv=[]; "
                    f"sys.path.insert(0, {repr(str(VERIFY_CLAIMS.parent))}); "
                    f"exec(compile('import verify_claims', {repr(fake_test_path)}, 'exec'))",
                ],
                [sys.executable, str(ext_snoop)],
                [
                    sys.executable,
                    "-c",
                    f"exec(open({repr(str(VERIFY_CLAIMS))}).read())",
                ],
            ):
                p_atk = subprocess.run(snoop_cmd, capture_output=True, text=True)
                self.assertNotEqual(p_atk.returncode, 0, f"Snoop bypass succeeded for: {snoop_cmd}")
                self.assertIn("ANTI-SNOOP GATE", p_atk.stdout + p_atk.stderr)

    def test_transcript_uuid_resolution_and_truncated_fields_fail_closed(self) -> None:
        """Verifies UUID/dir transcript resolution and fail-closed TRUNCATED_TRANSCRIPT_FIELD attestation."""
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            src = tdir / "spec.md"
            src.write_text("---\nentity: Client_Alpha\n---\n# Spec\n- Input rail: 24 V\n", encoding="utf-8")
            draft = tdir / "draft.md"
            draft.write_text(
                "---\nentity: Client_Alpha\n---\n# Summary\n- Input rail is 24 V.\n",
                encoding="utf-8",
            )

            conv_uuid = "11111111-2222-3333-4444-555555555555"
            brain_root = tdir / "antigravity-ide-brain"
            logs_dir = brain_root / conv_uuid / ".system_generated" / "logs"
            logs_dir.mkdir(parents=True)
            compact_tx = logs_dir / "transcript.jsonl"
            compact_tx.write_text(
                json.dumps(
                    {
                        "step_index": 3,
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [],
                        "truncated_fields": ["tool_calls"],
                    }
                )
                + "\n",
                encoding="utf-8",
            )

            env = dict(os.environ, HOMUNCULUS_TRANSCRIPT_DIR=str(brain_root))
            for tx_arg in (conv_uuid, f"file://{brain_root / conv_uuid}"):
                p_trunc = subprocess.run(
                    [
                        sys.executable,
                        str(VERIFY_CLAIMS),
                        "--target",
                        str(draft),
                        "--sources",
                        str(src),
                        "--transcript",
                        tx_arg,
                    ],
                    capture_output=True,
                    text=True,
                    env=env,
                )
                self.assertNotEqual(p_trunc.returncode, 0, f"Expected fail-closed on {tx_arg}")
                self.assertIn("TRUNCATED_TRANSCRIPT_FIELD", p_trunc.stdout)

            full_tx = logs_dir / "transcript_full.jsonl"
            full_tx.write_text(
                json.dumps(
                    {
                        "step_index": 3,
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [{"name": "read_file", "args": {"Path": str(src), "StartLine": 1, "EndLine": 4}}],
                    }
                )
                + "\n"
                + json.dumps(
                    {
                        "step_index": 4,
                        "type": "GENERIC",
                        "content": "Showing lines 1-4 of 4\n# Spec\n- Input rail: 24 V\n",
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            p_full = subprocess.run(
                [
                    sys.executable,
                    str(VERIFY_CLAIMS),
                    "--target",
                    str(draft),
                    "--sources",
                    str(src),
                    "--transcript",
                    conv_uuid,
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(p_full.returncode, 0, p_full.stdout + p_full.stderr)

    def test_multi_comma_json_integers_and_lazy_git_sha_verification(self) -> None:
        """Verifies >=7-digit multi-comma integers match JSON ints and on-demand git SHA checks work."""
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            repo = tdir / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=str(repo), check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(repo), check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=str(repo), check=True)
            metrics_json = repo / "metrics.json"
            metrics_json.write_text(
                json.dumps({"entity": "Client_Alpha", "index_bytes": 1339744, "archive_bytes": 4284655}),
                encoding="utf-8",
            )
            subprocess.run(["git", "add", "metrics.json"], cwd=str(repo), check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=str(repo), check=True)
            head_sha = subprocess.check_output(
                ["git", "rev-parse", "--short=12", "HEAD"], cwd=str(repo), text=True
            ).strip()

            draft_ok = tdir / "draft_ok.md"
            draft_ok.write_text(
                f"---\nentity: Client_Alpha\n---\n# Telemetry\n"
                f"- Verified commit `{head_sha}` recorded index `{1_339_744:,}` and archive `{4_284_655:,}`.\n",
                encoding="utf-8",
            )
            p_ok = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(draft_ok), "--sources", str(repo)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p_ok.returncode, 0, p_ok.stdout + p_ok.stderr)

            draft_bad = tdir / "draft_bad.md"
            draft_bad.write_text(
                "---\nentity: Client_Alpha\n---\n# Telemetry\n- Commit `deadbeef1234` was recorded.\n",
                encoding="utf-8",
            )
            p_bad = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(draft_bad), "--sources", str(repo)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(p_bad.returncode, 0)
            self.assertIn("UNVERIFIED_GIT_COMMIT_SHA", p_bad.stdout)

    def test_multi_target_cli_and_source_index_json_cache(self) -> None:
        """Verifies --target f1 f2 batching, pure-JSON SourceIndex cache hit/invalidation, and --no-cache bypass."""
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            src = tdir / "spec.md"
            src.write_text("# Spec\n- Wall thickness: `12.5 mm` (`M3x8mm` SHCS).\n", encoding="utf-8")
            d1 = tdir / "draft1.md"
            d2 = tdir / "draft2.md"
            d_bad = tdir / "draft_bad.md"
            d1.write_text("- Part A uses `12.5 mm` wall thickness.\n", encoding="utf-8")
            d2.write_text("- Part B fastens with `M3x8mm` hardware.\n", encoding="utf-8")
            d_bad.write_text("- Part C uses `88.8 mm` flange.\n", encoding="utf-8")

            cache_dir = tdir / "vrf_cache"
            bypass_dir = tdir / "vrf_bypass_cache"
            env_cache = dict(os.environ, HOMUNCULUS_FASTPATH_CACHE_DIR=str(cache_dir))
            env_bypass = dict(os.environ, HOMUNCULUS_FASTPATH_CACHE_DIR=str(bypass_dir))

            # 1. --no-cache and HOMUNCULUS_DISABLE_FASTPATH=1 must not write cache entries
            p_nocache = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--no-cache", "--target", str(d1), "--sources", str(src), "--json"],
                capture_output=True,
                text=True,
                env=env_bypass,
            )
            self.assertEqual(p_nocache.returncode, 0, p_nocache.stdout + p_nocache.stderr)
            self.assertFalse(list(bypass_dir.rglob("idx_*.json")))

            env_disable = dict(env_bypass, HOMUNCULUS_DISABLE_FASTPATH="1")
            p_dis = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(d1), "--sources", str(src), "--json"],
                capture_output=True,
                text=True,
                env=env_disable,
            )
            self.assertEqual(p_dis.returncode, 0, p_dis.stdout + p_dis.stderr)
            self.assertFalse(list(bypass_dir.rglob("idx_*.json")))

            # 2. Multi-target cold run writes pure-JSON cache and returns PASS for both targets
            p_multi = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(d1), str(d2), "--sources", str(src), "--json"],
                capture_output=True,
                text=True,
                env=env_cache,
            )
            self.assertEqual(p_multi.returncode, 0, p_multi.stdout + p_multi.stderr)
            multi_data = json.loads(p_multi.stdout)
            self.assertEqual(multi_data["status"], "PASS")
            self.assertEqual(multi_data["target_count"], 2)
            self.assertEqual(len(multi_data["results"]), 2)
            cached_files = list(cache_dir.rglob("idx_*.json"))
            self.assertEqual(len(cached_files), 1)
            cached_json = json.loads(cached_files[0].read_text(encoding="utf-8"))
            self.assertEqual(cached_json["schema"], "verify_claims_source_index_v1")

            # 3. Warm multi-target run reproduces exact VRF token and includes exit_code=1 when a target fails
            p_mixed = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(d1), str(d_bad), "--sources", str(src), "--json"],
                capture_output=True,
                text=True,
                env=env_cache,
            )
            self.assertEqual(p_mixed.returncode, 1)
            mixed_data = json.loads(p_mixed.stdout)
            self.assertEqual(mixed_data["targets"][str(d1)]["vrf_token"], multi_data["targets"][str(d1)]["vrf_token"])
            self.assertEqual(mixed_data["targets"][str(d_bad)]["unbacked_count"], 1)

            # 4. Source mutation must immediately invalidate cached SourceIndex (fail-closed)
            src.write_text("# Spec\n- Wall thickness: `99.0 mm` (`M3x8mm` SHCS).\n", encoding="utf-8")
            p_stale = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(d1), "--sources", str(src), "--json"],
                capture_output=True,
                text=True,
                env=env_cache,
            )
            self.assertEqual(p_stale.returncode, 1, p_stale.stdout)

    def test_source_index_trailing_posix_suffix_and_zero_resource_warnings(self) -> None:
        """Verifies same-basename files resolve by trailing POSIX path suffix (cold & cached) with zero ResourceWarnings."""
        vc_spec = importlib.util.spec_from_file_location("vrf_suffix_mod", str(VERIFY_CLAIMS))
        assert vc_spec and vc_spec.loader
        vc_mod = importlib.util.module_from_spec(vc_spec)
        vc_spec.loader.exec_module(vc_mod)

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            alpha_dir = tdir / "skills" / "alpha"
            beta_dir = tdir / "skills" / "beta"
            mem_proj = tdir / "memory" / "Projects" / "DemoProj"
            alpha_dir.mkdir(parents=True)
            beta_dir.mkdir(parents=True)
            mem_proj.mkdir(parents=True)

            alpha_skill = alpha_dir / "SKILL.md"
            beta_skill = beta_dir / "SKILL.md"
            alpha_lines = ["# Alpha Skill"] + [f"Line {i}: alpha parameter {i + 10}." for i in range(2, 81)]
            beta_lines = ["# Beta Skill"] + [f"Line {i}: beta parameter {i + 200}." for i in range(2, 26)]
            alpha_skill.write_text("\n".join(alpha_lines) + "\n", encoding="utf-8")
            beta_skill.write_text("\n".join(beta_lines) + "\n", encoding="utf-8")
            (mem_proj / "DemoProj_Lessons_Learned.md").write_text("# Lessons\n### `LL-01` [TIER2]\n- **Guardrail:** Use 42 mm.\n", encoding="utf-8")

            ok_doc = tdir / "ok_citation.md"
            ok_doc.write_text(
                "- Alpha doc line check (`skills/alpha/SKILL.md#L75`)\n\n"
                "Source: `skills/alpha/SKILL.md#L75`\n"
                "Anchor:\n```text\nLine 75: alpha parameter 85.\n```\n",
                encoding="utf-8",
            )
            oob_doc = tdir / "beta_oob.md"
            oob_doc.write_text("- Beta line out of bounds (`skills/beta/SKILL.md#L75`)\n", encoding="utf-8")
            mismatch_doc = tdir / "beta_mismatch.md"
            mismatch_doc.write_text(
                "Source: `skills/beta/SKILL.md#L10`\n"
                "Anchor:\n```text\nLine 10: alpha parameter 20.\n```\n",
                encoding="utf-8",
            )

            cache_dir = tdir / "vrf_suffix_cache"
            old_cache_env = os.environ.get("HOMUNCULUS_FASTPATH_CACHE_DIR")
            os.environ["HOMUNCULUS_FASTPATH_CACHE_DIR"] = str(cache_dir)
            try:
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always", ResourceWarning)
                    src_list = [str(alpha_skill), str(beta_skill)]
                    # 1. Cold pass + warm cached pass resolve same-basename files by trailing POSIX suffix
                    os.environ["HOMUNCULUS_DISABLE_FASTPATH"] = "1"
                    try:
                        res_cold = vc_mod.verify_target_inprocess(str(ok_doc), src_list)
                    finally:
                        os.environ.pop("HOMUNCULUS_DISABLE_FASTPATH", None)
                    self.assertEqual(res_cold["unbacked_count"], 0, res_cold)
                    res_warm_1 = vc_mod.verify_target_inprocess(str(ok_doc), src_list)
                    res_warm_2 = vc_mod.verify_target_inprocess(str(ok_doc), src_list)
                    self.assertEqual(res_warm_1["unbacked_count"], 0, res_warm_1)
                    self.assertEqual(res_warm_2["unbacked_count"], 0, res_warm_2)

                    # 2. Shorter beta/SKILL.md must NOT inherit alpha/SKILL.md's 80-line length
                    res_oob = vc_mod.verify_target_inprocess(str(oob_doc), src_list)
                    self.assertGreater(res_oob["unbacked_count"], 0, res_oob)
                    res_mis = vc_mod.verify_target_inprocess(str(mismatch_doc), src_list)
                    self.assertTrue(any(u["type"] == "DOCTORED_ANCHOR_MISMATCH" for u in res_mis["unbacked_claims"]), res_mis)

                    # 3. ./ prefix normalization resolves cleanly
                    idx_w = vc_mod.load_or_build_source_index(src_list, excluded_lessons=[str(mem_proj / "DemoProj_Lessons_Learned.md")], use_cache=True)
                    self.assertEqual(idx_w.get_file_info("./skills/beta/SKILL.md").abs_fp, str(beta_skill.resolve()))
                    self.assertEqual(idx_w.get_file_info("alpha/SKILL.md").abs_fp, str(alpha_skill.resolve()))
                    gc.collect()

                res_warns = [w for w in caught if issubclass(w.category, ResourceWarning)]
                self.assertEqual(res_warns, [], msg="; ".join(str(w.message) for w in res_warns))
            finally:
                if old_cache_env is None:
                    os.environ.pop("HOMUNCULUS_FASTPATH_CACHE_DIR", None)
                else:
                    os.environ["HOMUNCULUS_FASTPATH_CACHE_DIR"] = old_cache_env


if __name__ == "__main__":
    unittest.main()
