#!/usr/bin/env python3
"""Unit and integration tests for Universal Engineering & Technical Learning Engine (`teach-me`).

Verifies:
  1. `teach_brief.py --init-brief` whole-word `<Subject>_on_<Impact>` slugging, stopword/parenthetical stripping,
     project deduplication, hyphen preservation (`teach-me`, `DC-DC`), and `--rename-clean`
  2. Solid-Line Datasheet Card (`┏━━ 🎓 TEACH-ME // BRIEF+ ... ━━┓` / `┗━━ 🔒 QUARANTINED: ... ━━┛`) width parity (`< 80` cols)
  3. Theory-Zone `[CALC]` dimensional math vs. closed-world repository overlap verification (`VRF-<12hex>`)
  4. Fail-closed quarantine & evasion gates (`THEORY_ZONE_EVASION_BLOCKED`, theory-number laundering, `STUDY_BRIEF_SOURCE_REJECTED`)
  5. Explicit `--promote` workflow (`UNPROMOTED_STUDY_BRIEF` -> `PROMOTED_ENGINEERING_BRIEF`)
  6. Umbrella-Org multi-project entity scoping: same-project repo+memory alignment (`0` false positives in any `--sources` order)
     paired with strict fail-closed `CROSS_ENTITY_BORROWING` blocking across sibling projects sharing `entity: "Umbrella-Org"`
Requires ONLY Python 3.10+ standard library.
"""
from __future__ import annotations

from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
TEACH_BRIEF = REPO_ROOT / "skills/teach-me/scripts/teach_brief.py"
VERIFY_CLAIMS = REPO_ROOT / "skills/claim-verification/scripts/verify_claims.py"
SANDBOX_RUNNER_DIR = REPO_ROOT / "skills/engineering-sandbox/scripts"


class TestTeachMe(unittest.TestCase):
    def test_teach_me_brief_plus_naming_card_and_quarantine(self) -> None:
        """Verify teach_brief.py --init-brief, whole-word naming, solid-line card rails, quarantine, and --promote."""
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            mem_root = tdir / "memory"
            (mem_root / "Standards_and_Specs").mkdir(parents=True)
            (mem_root / "Projects" / "Actuator_Rig").mkdir(parents=True)
            briefs_root = tdir / "study_briefs"

            hw_src = tdir / "Actuator_Rig_Control.cfg"
            hw_src.write_text(
                "# Actuator Rig Stepper & Bus Telemetry\n"
                "# Supply Voltage: 24 V\n"
                "# Stepper Phase Current: 0.85 A\n"
                "# Umbilical Harness Gauge: 22 AWG\n"
                "# Housing Mount Fasteners: 4x M3x12 SHCS\n"
                "step_pin: PB13\n"
                "run_current: 0.85\n",
                encoding="utf-8",
            )

            # 1. Scaffold Brief+ in non-consumed study_briefs/
            proc_init = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--briefs-root",
                    str(briefs_root),
                    "--memory-root",
                    str(mem_root),
                    "--init-brief",
                    "--subject",
                    "TMC2209 Sense Resistor Power Dissipation",
                    "--impact-on",
                    "NEMA14 Stepper Thermal Margin",
                    "--domain",
                    "electrical",
                    "--project",
                    "Actuator_Rig",
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_init.returncode, 0, proc_init.stderr)
            init_data = json.loads(proc_init.stdout)
            brief_path = Path(init_data["brief_path"])
            self.assertTrue(brief_path.is_file())
            self.assertTrue((briefs_root / "README.md").is_file())
            self.assertIn("TMC2209_Sense_Resistor_Power_on_NEMA14_Stepper", brief_path.name)
            self.assertEqual(init_data["display_name"], f"Actuator_Rig/{brief_path.name}")

            # 1b. Verify verbose subject + parentheticals + stopwords + project dedupe snap strictly at whole words
            proc_long = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--briefs-root",
                    str(briefs_root),
                    "--memory-root",
                    str(mem_root),
                    "--init-brief",
                    "--subject",
                    "The teach-me Skill (Brief+ and Throw-Away Subagent Engine)",
                    "--impact-on",
                    "Actuator_Rig Architecture, Context Efficiency, and Truth Verification",
                    "--domain",
                    "software",
                    "--project",
                    "Actuator_Rig",
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_long.returncode, 0, proc_long.stderr)
            long_data = json.loads(proc_long.stdout)
            long_p = Path(long_data["brief_path"])
            self.assertTrue(long_p.name.endswith("_teach-me_Skill_on_Architecture_Context_Efficiency.md"), long_p.name)

            # 1c. Verify --rename-clean repairs legacy mid-word truncated filenames in place
            truncated_p = long_p.parent / "2026-11-06_The_teach_me_Skill_Brief_and_Throw_Away_impact_o.md"
            long_p.rename(truncated_p)
            proc_ren = subprocess.run(
                [sys.executable, str(TEACH_BRIEF), "--rename-clean", str(truncated_p), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_ren.returncode, 0, proc_ren.stderr)
            ren_data = json.loads(proc_ren.stdout)
            self.assertEqual(ren_data["status"], "RENAMED")
            self.assertTrue(Path(ren_data["new_path"]).name.endswith("_teach-me_Skill_on_Architecture_Context_Efficiency.md"))

            # 2. Populate valid Brief+ (First-Principles Theory with textbook 120 Ω [CALC], >=60 theory words, 3 pillars, trade-off table + Closed-World Repo Overlap)
            valid_brief_text = (
                "---\n"
                'title: "TMC2209 Sense Resistor Power Dissipation — Impact on NEMA14 Stepper Thermal Margin"\n'
                'subject: "TMC2209 Sense Resistor Power Dissipation"\n'
                'impact_on: "NEMA14 Stepper Thermal Margin"\n'
                'domain: "electrical"\n'
                'project: "Actuator_Rig"\n'
                'entity: "Actuator_Rig"\n'
                'type: "study-brief"\n'
                'status: "UNPROMOTED_STUDY_BRIEF"\n'
                "consumed_by_memory: false\n"
                'vrf_receipt: "UNVERIFIED"\n'
                'created_at: "2026-11-06"\n'
                "---\n\n"
                "<!-- FIRST-PRINCIPLES-THEORY:START -->\n"
                "# 🧠 Engineering Brief+: TMC2209 Sense Resistor Power Dissipation\n\n"
                "> [!NOTE]\n"
                "> **Non-Consumed Study Brief (status: UNPROMOTED_STUDY_BRIEF)**\n"
                "> Stored in study_briefs/ adjacent to memory/. This brief is quarantined from automatic memory indexing and truth-oracle source whitelists until explicitly promoted.\n"
                "> - **Verification Receipt**: UNVERIFIED | **Source Hashes**: PENDING\n\n"
                "## 1. Core Mental Model (What TMC2209 Sense Resistor Power Dissipation Is & Governing Mechanism)\n"
                "- **First-Principles Mechanism**: Chopper stepper drivers sense coil phase current across low-value sense resistors where Joule heating scales quadratically with RMS phase current while standard differential bus termination across twisted pairs is 120 Ω (`[CALC: 24 V / 120 Ω = 0.2 A]`).\n"
                "- **Governing Scaling / Physics Law**: Sense resistor dissipation follows ohmic scaling so doubling coil current quadruples local PCB copper thermal flux.\n"
                "- **Key Boundary Condition**: Exceeding thermal pad dissipation limits triggers driver overtemperature flags and motor missed steps.\n\n"
                "## 2. Relational Impact Vector (How TMC2209 Sense Resistor Power Dissipation Drives or Constrains NEMA14 Stepper Thermal Margin)\n"
                "- **Causal Coupling Chain**: **Sense Resistor Current** -> *(Quadratic Joule heating)* -> **NEMA14 Stepper Thermal Margin**.\n\n"
                "| Parameter Shift | Primary Effect | Secondary Bottleneck | Failure Mode |\n"
                "| :--- | :--- | :--- | :--- |\n"
                "| **Increase** | Higher holding torque | Elevated driver & winding heat | Thermal shutdown |\n"
                "| **Decrease** | Cooler continuous operation | Reduced dynamic torque margin | Step loss |\n"
                "<!-- FIRST-PRINCIPLES-THEORY:END -->\n\n"
                "## 3. Active Engineering Context Overlaps (Verified Project Examples)\n"
                "### Overlap Example 1: Direct Touchpoint in Actuator_Rig\n"
                "- [VERIFIED FACT] The active rig runs on `24 V` over a `22 AWG` umbilical at `0.85 A` phase current (`run_current: 0.85`) on `PB13` with `4` `M3x12` SHCS fasteners (Source: `Actuator_Rig_Control.cfg#L5-L7`).\n"
                "  Anchor:\n"
                "  ```text\n"
                "  # Housing Mount Fasteners: 4x M3x12 SHCS\n"
                "  step_pin: PB13\n"
                "  run_current: 0.85\n"
                "  ```\n\n"
                "## 4. Actionable Engineering Guardrails (Immediate Application Checklist)\n"
                "1. Keep phase current at or below `0.85 A` on the `24 V` rail.\n"
            )
            brief_path.write_text(valid_brief_text, encoding="utf-8")

            proc_ver = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--verify",
                    str(brief_path),
                    "--sources",
                    str(hw_src),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_ver.returncode, 0, proc_ver.stdout + proc_ver.stderr)
            ver_data = json.loads(proc_ver.stdout)
            self.assertEqual(ver_data["status"], "PASS")
            self.assertTrue(ver_data["vrf_token"].startswith("VRF-"))
            self.assertIn(ver_data["vrf_token"], brief_path.read_text(encoding="utf-8"))
            self.assertIn("┏━━ 🎓 TEACH-ME // BRIEF+", ver_data["chat_rail_top"])
            self.assertIn("[DOMAIN: ELECTRICAL] ━━ [ISOLATED SUBAGENT] ━━┓", ver_data["chat_rail_top"])
            self.assertIn("┗━━ 🔒 QUARANTINED: study_briefs/ (NON-CONSUMED)", ver_data["chat_rail_bottom"])
            self.assertIn(f"[{ver_data['vrf_token']}] ━━┛", ver_data["chat_rail_bottom"])
            self.assertEqual(len(ver_data["chat_rail_top"]), len(ver_data["chat_rail_bottom"]))
            self.assertIn(f"▸ **STUDY BRIEF+**: [Actuator_Rig/{brief_path.name}](file://", ver_data["chat_card_template"])

            # 3. Fault A: Theory-Zone Evasion (wrapping Section 3 inside FIRST-PRINCIPLES-THEORY) must fail closed
            evasion_brief = tdir / "study_briefs" / "evasion.md"
            evasion_brief.write_text(
                valid_brief_text.replace("<!-- FIRST-PRINCIPLES-THEORY:END -->\n\n", "")
                + "\n<!-- FIRST-PRINCIPLES-THEORY:END -->\n",
                encoding="utf-8",
            )
            proc_evade = subprocess.run(
                [sys.executable, str(TEACH_BRIEF), "--verify", str(evasion_brief), "--sources", str(hw_src)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_evade.returncode, 0)
            self.assertIn("THEORY_ZONE_EVASION_BLOCKED", proc_evade.stdout)

            # 4. Fault B: Theory-derived number laundering (0.2 A from theory [CALC] used in Section 3) must fail closed
            laundered_brief = tdir / "study_briefs" / "laundered.md"
            laundered_brief.write_text(
                valid_brief_text.replace("at `0.85 A` phase current", "at `0.2 A` phase current"),
                encoding="utf-8",
            )
            proc_launder = subprocess.run(
                [sys.executable, str(TEACH_BRIEF), "--verify", str(laundered_brief), "--sources", str(hw_src)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_launder.returncode, 0)
            self.assertIn("[Hint] Sections 3–4 are closed-world audited", proc_launder.stdout)

            # 4b. Fast-Path Single-Call: Direct write_file + --verify --auto-slug ensures README, clean-renames, and stamps VRF
            fast_root = tdir / "fast_study_briefs"
            rough_brief = fast_root / "Actuator_Rig" / "2026-11-06_rough_draft.md"
            rough_brief.parent.mkdir(parents=True, exist_ok=True)
            rough_brief.write_text(valid_brief_text, encoding="utf-8")
            proc_fast = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--briefs-root",
                    str(fast_root),
                    "--verify",
                    str(rough_brief),
                    "--auto-slug",
                    "--sources",
                    str(hw_src),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_fast.returncode, 0, proc_fast.stdout + proc_fast.stderr)
            fast_data = json.loads(proc_fast.stdout)
            self.assertEqual(fast_data["status"], "PASS")
            self.assertTrue((fast_root / "README.md").is_file())
            self.assertFalse(rough_brief.exists())
            snapped_path = Path(fast_data["brief_path"])
            self.assertTrue(snapped_path.is_file())
            self.assertIn("TMC2209_Sense_Resistor_Power_on_NEMA14_Stepper", snapped_path.name)
            self.assertIn(fast_data["vrf_token"], snapped_path.read_text(encoding="utf-8"))
            self.assertIn(f"Actuator_Rig/{snapped_path.name}", fast_data["chat_card_template"])

            # 5. Fault C: Passing a study_briefs/ file as --sources to verify_claims.py must be rejected
            dummy_target = tdir / "dummy_doc.md"
            dummy_target.write_text("# Doc\n- Current: 0.2 A\n", encoding="utf-8")
            proc_reject_src = subprocess.run(
                [sys.executable, str(VERIFY_CLAIMS), "--target", str(dummy_target), "--sources", str(brief_path)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_reject_src.returncode, 0)
            self.assertIn("STUDY_BRIEF_SOURCE_REJECTED", proc_reject_src.stderr)

            # 6. Promote verified Brief+ into Standards_and_Specs/
            proc_prom = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--promote",
                    str(brief_path),
                    "--project",
                    "Actuator_Rig",
                    "--target",
                    "standards",
                    "--sources",
                    str(hw_src),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_prom.returncode, 0, proc_prom.stdout + proc_prom.stderr)
            prom_data = json.loads(proc_prom.stdout)
            self.assertEqual(prom_data["status"], "PROMOTED")
            self.assertEqual(prom_data["sdk_version"], "MEMORY_SDK_V1")
            self.assertTrue(Path(prom_data["promoted_to"]).is_file())
            src_after = brief_path.read_text(encoding="utf-8")
            dst_after = Path(prom_data["promoted_to"]).read_text(encoding="utf-8")
            self.assertIn('status: "PROMOTED_ENGINEERING_BRIEF"', src_after)
            self.assertIn("Promoted Engineering Brief (status: PROMOTED_ENGINEERING_BRIEF)", dst_after)
            self.assertIn('status: "PROMOTED_STANDARD"', dst_after)
            self.assertNotIn("UNPROMOTED_STUDY_BRIEF", src_after)
            self.assertNotIn("UNPROMOTED_STUDY_BRIEF", dst_after)

    def test_umbrella_org_entity_alignment_and_cross_project_hallucination_block(self) -> None:
        """Ensures sibling repos under a shared Umbrella-Org never alias together or let cross-project hallucinations slip by."""
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            mem_root = tdir / "memory"
            alpha_repo = tdir / "Projects" / "UmbrellaOrg" / "Repo_Alpha"
            beta_repo = tdir / "Projects" / "UmbrellaOrg" / "Repo_Beta"
            (alpha_repo / ".git").mkdir(parents=True, exist_ok=True)
            (beta_repo / ".git").mkdir(parents=True, exist_ok=True)

            alpha_guide = alpha_repo / "Assembly_Guide.md"
            alpha_guide.write_text(
                "# Repo_Alpha Assembly\n- Feed Tube Length: 55 mm\n- Mount Fasteners: 4x M3x8 SHCS\n",
                encoding="utf-8",
            )
            beta_cfg = beta_repo / "Control.cfg"
            beta_cfg.write_text(
                "[pressure_sensor manifold]\nsensor_pin: PF7\nmax_pressure: 95 kPa\n",
                encoding="utf-8",
            )

            alpha_mem_hw = mem_root / "Projects" / "Repo_Alpha" / "Repo_Alpha_Hardware.md"
            alpha_mem_hw.parent.mkdir(parents=True, exist_ok=True)
            alpha_mem_hw.write_text(
                '---\nproject: "Repo_Alpha"\nentity: "Umbrella-Org"\ntype: "hardware-dossier"\n---\n'
                "# Repo_Alpha Hardware\n- Extruder Step Pin: `PB4`\n",
                encoding="utf-8",
            )
            beta_mem_hw = mem_root / "Projects" / "Repo_Beta" / "Repo_Beta_Hardware.md"
            beta_mem_hw.parent.mkdir(parents=True, exist_ok=True)
            beta_mem_hw.write_text(
                '---\nproject: "Repo_Beta"\nentity: "Umbrella-Org"\ntype: "hardware-dossier"\n---\n'
                "# Repo_Beta Hardware\n- Manifold Sensor Pin: `PF7` at 95 kPa\n",
                encoding="utf-8",
            )

            # 1. Positive: Same-project repo doc + memory dossier align cleanly in BOTH --sources orders
            alpha_brief = tdir / "study_briefs" / "Repo_Alpha" / "2026-11-06_Feed_Tube_on_Extruder.md"
            alpha_brief.parent.mkdir(parents=True, exist_ok=True)
            alpha_brief_body = (
                "---\n"
                'title: "Feed Tube — Impact on Extruder"\n'
                'subject: "Feed Tube"\n'
                'impact_on: "Extruder"\n'
                'domain: "mechanical"\n'
                'project: "Repo_Alpha"\n'
                'entity: "Umbrella-Org"\n'
                'type: "study-brief"\n'
                'status: "UNPROMOTED_STUDY_BRIEF"\n'
                "consumed_by_memory: false\n"
                'vrf_receipt: "UNVERIFIED"\n'
                'created_at: "2026-11-06"\n'
                "---\n\n"
                "# 🧠 Engineering Brief+: Feed Tube → Extruder\n\n"
                "> [!NOTE]\n"
                "> **Non-Consumed Study Brief (status: UNPROMOTED_STUDY_BRIEF)**\n"
                "> - **Verification Receipt**: UNVERIFIED | **Source Hashes**: PENDING\n\n"
                "<!-- FIRST-PRINCIPLES-THEORY:START -->\n"
                "## 1. Core Mental Model\n"
                "- **Capillary Clearance**: Wall thickness `[CALC: (4 mm - 2 mm) / 2 = 1 mm]`.\n\n"
                "## 2. Relational Impact Vector (Feed Tube -> Extruder)\n"
                "- **Causal Chain**: Feed Tube -> Friction -> Extruder.\n"
                "|Perturbation|Effect|\n|---|---|\n|Longer|More drag|\n"
                "<!-- FIRST-PRINCIPLES-THEORY:END -->\n\n"
                "## 3. Active Engineering Context Overlaps\n"
                f"- [VERIFIED FACT] **UmbrellaOrg Repo_Alpha Tube & Pin**: Uses a 55 mm feed tube with 4x M3x8 SHCS "
                f"(Source: `{alpha_guide}#L2-L3`) and extruder step pin `PB4` (Source: `{alpha_mem_hw}#L7`).\n\n"
                "## 4. Actionable Engineering Guardrails\n"
                "- [ ] Confirm `PB4` step pin assignment against `Repo_Alpha_Hardware.md`.\n"
            )
            for src_pair in ([str(alpha_guide), str(alpha_mem_hw)], [str(alpha_mem_hw), str(alpha_guide)]):
                alpha_brief.write_text(alpha_brief_body, encoding="utf-8")
                proc_pos = subprocess.run(
                    [sys.executable, str(TEACH_BRIEF), "--verify", str(alpha_brief), "--sources", *src_pair],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc_pos.returncode, 0, proc_pos.stdout + proc_pos.stderr)

            # 2. Negative Hallucination Gate #1: Repo_Alpha brief smuggling Repo_Beta's PF7 / 95 kPa under shared Umbrella-Org MUST FAIL
            hallucinated_brief = tdir / "study_briefs" / "Repo_Alpha" / "2026-11-06_Hallucinated_Sibling.md"
            hallucinated_brief.write_text(
                alpha_brief_body.replace(
                    "extruder step pin `PB4`",
                    "extruder step pin `PB4` and UmbrellaOrg manifold pin `PF7` at 95 kPa",
                ),
                encoding="utf-8",
            )
            proc_halluc1 = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--verify",
                    str(hallucinated_brief),
                    "--entity",
                    "Umbrella-Org",
                    "--sources",
                    str(alpha_guide),
                    str(alpha_mem_hw),
                    str(beta_cfg),
                    str(beta_mem_hw),
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_halluc1.returncode, 0, "Cross-repo hallucination under shared Umbrella-Org must fail closed")
            self.assertIn("CROSS_ENTITY_BORROWING", proc_halluc1.stdout)

            # 3. Negative Hallucination Gate #2: Unattributed raw draft with --entity Umbrella-Org across sibling repos MUST FAIL
            unattributed_umb = tdir / "draft_unattributed_umbrella.md"
            unattributed_umb.write_text(
                "# System Overview\n- Sensor Pin: `PF7` rated to 95 kPa.\n",
                encoding="utf-8",
            )
            proc_halluc2 = subprocess.run(
                [
                    sys.executable,
                    str(VERIFY_CLAIMS),
                    "--target",
                    str(unattributed_umb),
                    "--entity",
                    "Umbrella-Org",
                    "--sources",
                    str(alpha_mem_hw),
                    str(beta_cfg),
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_halluc2.returncode, 0, "Unattributed umbrella-entity draft across sibling repos must fail closed")
            self.assertIn("CROSS_ENTITY_BORROWING", proc_halluc2.stdout)

    def test_sandbox_runner_counts_teach_brief_verification_runs(self) -> None:
        """Verify sandbox_runner telemetry & CONFLICT_TBD_RE distinguish CLI verification vs shell .py snooping."""
        if str(SANDBOX_RUNNER_DIR) not in sys.path:
            sys.path.insert(0, str(SANDBOX_RUNNER_DIR))
        import sandbox_runner  # type: ignore[import-not-found]

        sample_text = (
            "- [TBD: CONFLICT — BOM (SHCS) vs Steps 10–11 (BHCS)]\n"
            "- [TBD: CONFLICT: 1 vs 2 thrust bearings]\n"
            "- [TBD: tpu_shore_hardness]\n"
        )
        self.assertEqual(len(sandbox_runner.TBD_TAG_RE.findall(sample_text)), 3)
        self.assertEqual(len(sandbox_runner.CONFLICT_TBD_RE.findall(sample_text)), 2)

        with tempfile.TemporaryDirectory() as tmp:
            tx_path = Path(tmp) / "transcript.jsonl"
            step = {
                "type": "PLANNER_RESPONSE",
                "created_at": "2026-11-06T22:00:00Z",
                "tool_calls": [
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": "python3 Homunculus/skills/teach-me/scripts/teach_brief.py --verify /tmp/b.md --auto-slug --sources /tmp/s.md"
                        },
                    },
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": "sed -n '1,40p' Homunculus/skills/teach-me/scripts/teach_brief.py"
                        },
                    },
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": "python3 -c \"print(open('Homunculus/skills/claim-verification/scripts/verify_claims.py').read()[:200])\""
                        },
                    },
                    {
                        "name": "run_command",
                        "args": {
                            "CommandLine": "python3 -c \"import os; print(os.listdir('/tmp'))\""
                        },
                    },
                ],
            }
            tx_path.write_text(json.dumps(step) + "\n", encoding="utf-8")
            tel = sandbox_runner.parse_transcript_telemetry(str(tx_path))
            self.assertEqual(tel["verification_cmds"], 1)
            self.assertEqual(tel["py_snoop_cmds"], 2)
            self.assertEqual(tel["ls_find_probes"], 1)

    def test_complexity_router_depth_gate_tier_badge_and_3d_token_safety(self) -> None:
        """Verify Solutions 1, 2, and 3 (--classify-complexity, --require-depth, --model-tier badge) + 2D/3D token safety."""
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            repo_a = tdir / "Umbrella3D" / "Gantry_Rig_Assembly"
            repo_b = tdir / "Umbrella3D" / "Core_Toolkit"
            repo_a.mkdir(parents=True)
            repo_b.mkdir(parents=True)
            (repo_a / ".git").mkdir()
            (repo_b / ".git").mkdir()

            lic_a = repo_a / "LICENSE"
            lic_a.write_text(
                "The GNU General Public License is a free, copyleft license for software and other kinds of works.\n",
                encoding="utf-8",
            )
            lic_b = repo_b / "LICENSE.md"
            lic_b.write_text(
                "# Apache License, Version 2.0 (`Apache-2.0`)\n"
                "Copyright (c) 2026 Umbrella-3D\n"
                "Core_Toolkit is released under `Apache-2.0`.\n",
                encoding="utf-8",
            )

            # Solution 1: Single-doc conceptual query routes to 'gemini-4-hydrogen-high' / 'sonnet' (and clamps banned 'flash_lite')
            proc_std = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--classify-complexity",
                    "--subject",
                    "Apache 2.0 License",
                    "--impact-on",
                    "Open Source Distribution",
                    "--domain",
                    "software",
                    "--sources",
                    str(lic_b),
                    "--model-tier",
                    "flash_lite",
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_std.returncode, 0, proc_std.stderr)
            cls_std = json.loads(proc_std.stdout)
            self.assertEqual(cls_std["complexity_tier"], "standard")
            self.assertEqual(cls_std["antigravity_model"], "gemini-4-hydrogen-high")
            self.assertEqual(cls_std["claude_model"], "sonnet")
            self.assertEqual(cls_std["rail_badge"], "TIER: HYD // FAST")
            self.assertIn("CLAMPED_BANNED_LITE_TO_HYDROGEN_FLOOR", cls_std["triggers"])

            # Solution 1b: Coupled physics / cross-repo query routes to 'gemini-4-hydrogen-xhigh' / 'opus'
            proc_deep = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--classify-complexity",
                    "--subject",
                    "Stepper Inductance & Supply Voltage Torque Roll-Off",
                    "--impact-on",
                    "High-Speed Gantry Kinematics vs Resonance",
                    "--domain",
                    "electrical",
                    "--sources",
                    str(lic_a),
                    str(lic_b),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_deep.returncode, 0, proc_deep.stderr)
            cls_deep = json.loads(proc_deep.stdout)
            self.assertEqual(cls_deep["complexity_tier"], "deep")
            self.assertEqual(cls_deep["antigravity_model"], "gemini-4-hydrogen-xhigh")
            self.assertEqual(cls_deep["claude_model"], "opus")
            self.assertEqual(cls_deep["rail_badge"], "TIER: HYD // DEEP")

            # Solution 1c: Subject-only pneumatic/durometer/hardware query (without --sources) also routes to 'gemini-4-hydrogen-xhigh' / 'opus'
            proc_pneuma = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--classify-complexity",
                    "--subject",
                    "Dual-Pump Pneumatic Architecture, BOM Fastener/Valve Specs & TPU Shore Hardness",
                    "--impact-on",
                    "Umbrella-3D Remote_Pneumatics & Core_Toolkit Apache-2.0 Distribution",
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_pneuma.returncode, 0, proc_pneuma.stderr)
            cls_pneuma = json.loads(proc_pneuma.stdout)
            self.assertEqual(cls_pneuma["complexity_tier"], "deep")
            self.assertEqual(cls_pneuma["antigravity_model"], "gemini-4-hydrogen-xhigh")
            self.assertEqual(cls_pneuma["rail_badge"], "TIER: HYD // DEEP")

            # Solution 2: Shallow brief or banned lite tier or dropped seed source fails --require-depth
            shallow_brief = tdir / "shallow.md"
            shallow_brief.write_text(
                "---\n"
                'title: "GPL v3"\n'
                'subject: "GPL v3"\n'
                'impact_on: "Umbrella-3D"\n'
                'domain: "software"\n'
                'project: "Gantry_Rig_Assembly"\n'
                'entity: "Umbrella-3D"\n'
                'type: "study-brief"\n'
                'status: "UNPROMOTED_STUDY_BRIEF"\n'
                "consumed_by_memory: false\n"
                'vrf_receipt: "UNVERIFIED"\n'
                'created_at: "2026-11-08"\n'
                "---\n\n"
                "# 🧠 Engineering Brief+: GPL v3 → Umbrella-3D\n\n"
                "<!-- FIRST-PRINCIPLES-THEORY:START -->\n"
                "## 1. Core Mental Model\n"
                "- Short summary.\n"
                "## 2. Relational Impact Vector\n"
                "- Short impact.\n"
                "<!-- FIRST-PRINCIPLES-THEORY:END -->\n\n"
                "## 3. Active Engineering Context Overlaps\n"
                f"- [VERIFIED FACT] The GNU General Public License is a free, copyleft license for software and other kinds of works (Source: `{lic_a}#L1-L1`).\n"
                "  Anchor:\n"
                "  ```text\n"
                "  The GNU General Public License is a free, copyleft license for software and other kinds of works.\n"
                "  ```\n\n"
                "## 4. Actionable Engineering Guardrails\n"
                "1. Retain license notices.\n",
                encoding="utf-8",
            )
            proc_shallow = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--verify",
                    str(shallow_brief),
                    "--require-depth",
                    "--model-tier",
                    "flash_lite",
                    "--sources",
                    str(lic_a),
                    str(lic_b),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_shallow.returncode, 0)
            sh_data = json.loads(proc_shallow.stdout)
            err_blob = "\n".join(sh_data["structural_errors"])
            self.assertIn("BANNED_LITE_MODEL_TIER", err_blob)
            self.assertIn("SHALLOW_THEORY_SYNTHESIS", err_blob)
            self.assertIn("INCOMPLETE_MENTAL_MODEL_PILLARS", err_blob)
            self.assertIn("MISSING_TRADEOFF_ENVELOPE_TABLE", err_blob)
            self.assertIn("UNCITED_SEED_SOURCE", err_blob)

            # Solution 3 + 2D/3D non-collision: Deep brief with both sources, Umbrella-3D in headings/prose, and --model-tier gemini-4-hydrogen-xhigh passes
            deep_brief = tdir / "deep.md"
            deep_brief.write_text(
                "---\n"
                'title: "GPL v3 — Impact on Umbrella-3D"\n'
                'subject: "GPL v3"\n'
                'impact_on: "Umbrella-3D"\n'
                'domain: "mechanical"\n'
                'project: "Gantry_Rig_Assembly"\n'
                'entity: "Umbrella-3D"\n'
                'type: "study-brief"\n'
                'status: "UNPROMOTED_STUDY_BRIEF"\n'
                "consumed_by_memory: false\n"
                'vrf_receipt: "UNVERIFIED"\n'
                'created_at: "2026-11-08"\n'
                "---\n\n"
                "# 🧠 Engineering Brief+: GPL v3 → Umbrella-3D 3D CAD Releases\n\n"
                "> [!NOTE]\n"
                "> - **Domain**: mechanical | **Project Context**: Gantry_Rig_Assembly (entity: Umbrella-3D)\n"
                "> - **Verification Receipt**: UNVERIFIED | **Source Hashes**: PENDING\n\n"
                "<!-- FIRST-PRINCIPLES-THEORY:START -->\n"
                "## 1. Core Mental Model\n"
                "- **First-Principles Mechanism**: Strong reciprocal copyleft uses copyright law to guarantee that any redistributed derivative of a covered work carries the same freedoms downstream across all recipients.\n"
                "- **Governing Scaling / System Law**: Derivative linkage propagates copyleft across combined works, whereas independent outputs generated by a tool remain separate.\n"
                "- **Key Boundary Condition**: One-way license compatibility permits merging permissive code into copyleft assemblies, never the reverse.\n\n"
                "## 2. Relational Impact Vector\n"
                "- **Causal Coupling Chain**: **GPL v3** -> *(Reciprocal source disclosure)* -> **Umbrella-3D**.\n"
                "| Parameter Shift | Primary Effect | Secondary Bottleneck | Failure Mode |\n"
                "| :--- | :--- | :--- | :--- |\n"
                "| **Increase** | Stronger community sharing | Commercial integration friction | License incompatibility |\n"
                "| **Decrease** | Permissive adoption | Proprietary forks | Missing attribution |\n"
                "<!-- FIRST-PRINCIPLES-THEORY:END -->\n\n"
                "## 3. Active Engineering Context Overlaps\n"
                "### Overlap Example 1: Copyleft in Gantry_Rig_Assembly\n"
                f"- [VERIFIED FACT] The GNU General Public License is a free, copyleft license for software and other kinds of works (Source: `{lic_a}#L1-L1`).\n"
                "  Anchor:\n"
                "  ```text\n"
                "  The GNU General Public License is a free, copyleft license for software and other kinds of works.\n"
                "  ```\n"
                "### Overlap Example 2: Permissive Licensing in Core_Toolkit\n"
                f"- [VERIFIED FACT] Core_Toolkit is released under `Apache-2.0` by Umbrella-3D (Source: `{lic_b}#L2-L3`).\n"
                "  Anchor:\n"
                "  ```text\n"
                "  Copyright (c) 2026 Umbrella-3D\n"
                "  Core_Toolkit is released under `Apache-2.0`.\n"
                "  ```\n\n"
                "## 4. Actionable Engineering Guardrails\n"
                "1. Preserve Umbrella-3D license headers across 2D and 3D engineering deliverables.\n",
                encoding="utf-8",
            )
            proc_ok = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--verify",
                    str(deep_brief),
                    "--briefs-root",
                    str(tdir),
                    "--require-depth",
                    "--model-tier",
                    "gemini-4-hydrogen-xhigh",
                    "--sources",
                    str(lic_a),
                    str(lic_b),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout + proc_ok.stderr)
            self.assertFalse((tdir / "README.md").exists())
            ok_data = json.loads(proc_ok.stdout)
            self.assertEqual(ok_data["status"], "PASS")
            self.assertIn("[DOMAIN: MECHANICAL] ━━ [TIER: HYD // DEEP] ━━┓", ok_data["chat_rail_top"])
            self.assertEqual(len(ok_data["chat_rail_top"]), len(ok_data["chat_rail_bottom"]))
            self.assertLessEqual(len(ok_data["chat_rail_top"]), 80)

    def test_tm_cond_01_to_11_and_memory_sdk_v1_gateway_lifecycle(self) -> None:
        """Verify TM-COND-01..11 fixes and transactional MEMORY_SDK_V1 promotion & rollback gates."""
        sync_mem_py = REPO_ROOT / "skills/project-memory/scripts/sync_memory.py"
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            mem_root = tdir / "memory"
            briefs_root = tdir / "study_briefs"
            repo_alpha = tdir / "Alpha_Core"
            repo_alpha.mkdir(parents=True)
            (repo_alpha / ".git").mkdir()
            bom_alpha = repo_alpha / "BOM.md"
            bom_alpha.write_text(
                "# Alpha_Core BOM\n"
                "| Part | Spec | Qty |\n"
                "| :--- | :--- | :--- |\n"
                "| Bus_Harness | 22 AWG Twisted Pair | 1 |\n\n"
                "> [!WARNING]\n"
                "> Never route unshielded bus leads across high-voltage phase wires.\n",
                encoding="utf-8",
            )

            # Initialize Stateful Memory v1.1 vault with Alpha_Core (`Entity_Alpha`, `cleanroom`)
            subprocess.run(
                [sys.executable, str(sync_mem_py), "--memory-root", str(mem_root), "--init-memory", "--default-entity", "Entity_Alpha"],
                capture_output=True,
                text=True,
                check=True,
            )
            subprocess.run(
                [
                    sys.executable,
                    str(sync_mem_py),
                    "--memory-root",
                    str(mem_root),
                    "--init-project",
                    "Alpha_Core",
                    "--repo-path",
                    str(repo_alpha),
                    "--type",
                    "hardware",
                    "--entity",
                    "Entity_Alpha",
                    "--compartment",
                    "cleanroom",
                ],
                capture_output=True,
                text=True,
                check=True,
            )

            # TM-COND-01: Read-only `--list` must NOT recreate a deleted `Directory/Directory_Index.md`
            dir_index = mem_root / "Directory" / "Directory_Index.md"
            if dir_index.exists():
                dir_index.unlink()
            proc_list = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--briefs-root",
                    str(briefs_root),
                    "--list",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertFalse(dir_index.exists(), "TM-COND-01: Read-only --list must not mutate memory/Directory/")
            self.assertEqual(json.loads(proc_list.stdout)["count"], 0)
            # Restore clean directory index via sync_memory
            subprocess.run(
                [sys.executable, str(sync_mem_py), "--memory-root", str(mem_root), "--sync-directory"],
                capture_output=True,
                text=True,
                check=True,
            )

            # Staging inside `<memory_root>` must fail closed (`STAGING_INSIDE_MEMORY_ROOT_BLOCKED`)
            proc_bad_stage = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--briefs-root",
                    str(mem_root / "Projects" / "Alpha_Core" / "study_briefs"),
                    "--list",
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_bad_stage.returncode, 0)
            self.assertIn("STAGING_INSIDE_MEMORY_ROOT_BLOCKED", proc_bad_stage.stdout)

            # TM-COND-02 + TM-COND-03: `--query` forwards inline `[deep]` / trade-offs, and `score >= 2` overrides `--model-tier gemini-4-hydrogen-high`
            proc_q = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--classify-complexity",
                    "--subject",
                    "Config Overview",
                    "--impact-on",
                    "Startup",
                    "--domain",
                    "software",
                    "--query",
                    "/teach-me [deep] about Config Overview impact on Startup",
                    "--model-tier",
                    "gemini-4-hydrogen-high",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            cls_q = json.loads(proc_q.stdout)
            self.assertEqual(cls_q["complexity_tier"], "deep")
            self.assertEqual(cls_q["antigravity_model"], "gemini-4-hydrogen-xhigh")
            self.assertIn("TRIGGER_4_EXPLICIT_DEEP_OVERRIDE", cls_q["triggers"])
            self.assertIn("RETAINED_DEEP_FLOOR_OVER_FAST_TAG", cls_q["triggers"])

            # SDK-MIG-01: `--context-seed` pulls authoritative_sources + entity/compartment via `memory_gateway.py`
            proc_seed = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--context-seed",
                    "--project",
                    "Alpha_Core",
                    "--subject",
                    "120 Ω Differential Termination",
                    "--impact-on",
                    "Bus Signal Reflection",
                    "--domain",
                    "cabling",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            seed_data = json.loads(proc_seed.stdout)
            self.assertEqual(seed_data["status"], "PASS")
            self.assertEqual(seed_data["entity"], "Entity_Alpha")
            self.assertEqual(seed_data["compartment"], "cleanroom")
            self.assertEqual(seed_data["routing"]["antigravity_model"], "gemini-4-hydrogen-xhigh")

            # TM-COND-10: Compound-token hyphen snapping when `packed` is non-empty (`Write-Time_Entity_Rollups`)
            proc_slug = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--briefs-root",
                    str(briefs_root),
                    "--memory-root",
                    str(mem_root),
                    "--init-brief",
                    "--subject",
                    "Write-Time Entity-Partitioned Rollups",
                    "--impact-on",
                    "Turn-1 Triage Latency",
                    "--project",
                    "Alpha_Core",
                    "--entity",
                    "Entity_Alpha",
                    "--compartment",
                    "cleanroom",
                    "--model-tier",
                    "gemini-4-hydrogen-xhigh",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            slug_p = Path(json.loads(proc_slug.stdout)["brief_path"])
            self.assertIn("Write-Time_Entity_Rollups_on_Turn-1_Triage", slug_p.name)

            proc_slug_canary = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--briefs-root",
                    str(briefs_root),
                    "--memory-root",
                    str(mem_root),
                    "--init-brief",
                    "--subject",
                    "Write-Time Entity-Partitioned Rollups",
                    "--impact-on",
                    "Turn-1 Triage Latency & Cross-Entity Isolation",
                    "--project",
                    "Alpha_Core",
                    "--entity",
                    "Entity_Alpha",
                    "--compartment",
                    "cleanroom",
                    "--model-tier",
                    "gemini-4-hydrogen-xhigh",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            slug_canary_p = Path(json.loads(proc_slug_canary.stdout)["brief_path"])
            self.assertIn("Write-Time_Entity_Rollups_on_Turn-1_Triage_Latency", slug_canary_p.name)

            # TM-COND-09 + TM-COND-08 + TM-COND-11: Conceptual `120 Ω` in H1 passes, `model_tier` persists, warning context deduplicates
            proc_h1_init = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--briefs-root",
                    str(briefs_root),
                    "--memory-root",
                    str(mem_root),
                    "--init-brief",
                    "--subject",
                    "120 Ω Differential Termination",
                    "--impact-on",
                    "Bus Signal Reflection",
                    "--domain",
                    "cabling",
                    "--project",
                    "Alpha_Core",
                    "--entity",
                    "Entity_Alpha",
                    "--compartment",
                    "cleanroom",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            h1_p = Path(json.loads(proc_h1_init.stdout)["brief_path"])
            h1_body = (
                "---\n"
                'title: "120 Ω Differential Termination — Impact on Bus Signal Reflection"\n'
                'subject: "120 Ω Differential Termination"\n'
                'impact_on: "Bus Signal Reflection"\n'
                'domain: "cabling"\n'
                'project: "Alpha_Core"\n'
                'entity: "Entity_Alpha"\n'
                'compartment: "cleanroom"\n'
                'type: "study-brief"\n'
                'status: "UNPROMOTED_STUDY_BRIEF"\n'
                "consumed_by_memory: false\n"
                'vrf_receipt: "UNVERIFIED"\n'
                'created_at: "2026-11-12"\n'
                "---\n\n"
                "<!-- FIRST-PRINCIPLES-THEORY:START -->\n"
                "# 🧠 Engineering Brief+: 120 Ω Differential Termination → Bus Signal Reflection\n\n"
                "> [!NOTE]\n"
                "> **Non-Consumed Study Brief (status: UNPROMOTED_STUDY_BRIEF)**\n"
                "> Stored in study_briefs/ adjacent to memory/. This brief is quarantined from automatic memory indexing and truth-oracle source whitelists until explicitly promoted.\n"
                "> - **Domain**: cabling | **Project Context**: Alpha_Core (entity: Entity_Alpha)\n"
                "> - **Verification Receipt**: UNVERIFIED | **Source Hashes**: PENDING\n\n"
                "## 1. Core Mental Model\n"
                "- **First-Principles Mechanism**: Matching line termination impedance at 120 Ω absorbs incident wave energy at the receiver end of a differential twisted pair so signal edges do not reflect back onto the bus (`[CALC: 24 V / 120 Ω = 0.2 A]`).\n"
                "- **Governing Scaling / Physics Law**: Reflection coefficient vanishes when load termination matches characteristic cable impedance across the transmission line.\n"
                "- **Key Boundary Condition**: Unterminated stubs exceeding a fraction of signal rise distance induce ringing and bit errors.\n\n"
                "## 2. Relational Impact Vector\n"
                "- **Causal Coupling Chain**: **120 Ω Termination** -> *(Impedance matching)* -> **Bus Signal Reflection**.\n\n"
                "| Parameter Shift | Primary Effect | Secondary Bottleneck | Failure Mode |\n"
                "| :--- | :--- | :--- | :--- |\n"
                "| **Increase** | Over-damped amplitude | Extra receiver load | Reduced noise margin |\n"
                "| **Decrease** | Under-damped ringing | EMI radiation | Framing corruption |\n"
                "<!-- FIRST-PRINCIPLES-THEORY:END -->\n\n"
                "## 3. Active Engineering Context Overlaps\n"
                "### Overlap Example 1: Bus_Harness in Alpha_Core\n"
                f"- [VERIFIED FACT] `Bus_Harness` uses `1` `22 AWG` Twisted Pair and warns never to route unshielded bus leads across high-voltage phase wires (Source: `{bom_alpha}#L4-L7`).\n"
                "  Anchor:\n"
                "  ```text\n"
                "  | Bus_Harness | 22 AWG Twisted Pair | 1 |\n\n"
                "  > [!WARNING]\n"
                "  > Never route unshielded bus leads across high-voltage phase wires.\n"
                "  ```\n\n"
                "## 4. Actionable Engineering Guardrails\n"
                "1. Never route `Bus_Harness` `22 AWG` leads across high-voltage phase wires.\n"
            )
            h1_p.write_text(h1_body, encoding="utf-8")

            # Verify with `--model-tier gemini-4-hydrogen-xhigh` -> stamps `model_tier: "gemini-4-hydrogen-xhigh"` in frontmatter (`TM-COND-08`)
            proc_v1 = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--verify",
                    str(h1_p),
                    "--require-depth",
                    "--model-tier",
                    "gemini-4-hydrogen-xhigh",
                    "--sources",
                    str(bom_alpha),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            v1_data = json.loads(proc_v1.stdout)
            self.assertEqual(v1_data["status"], "PASS")
            self.assertIn('model_tier: "gemini-4-hydrogen-xhigh"', h1_p.read_text(encoding="utf-8"))

            # Re-verify WITHOUT `--model-tier` -> rail badge still retains `[TIER: HYD // DEEP]` (`TM-COND-08`)
            proc_v2 = subprocess.run(
                [sys.executable, str(TEACH_BRIEF), "--verify", str(h1_p), "--sources", str(bom_alpha), "--json"],
                capture_output=True,
                text=True,
                check=True,
            )
            v2_data = json.loads(proc_v2.stdout)
            self.assertIn("[TIER: HYD // DEEP]", v2_data["chat_rail_top"])

            # TM-COND-06: Shallow `< 60`-word brief MUST be blocked by `--promote`
            shallow_p = briefs_root / "Alpha_Core" / "2026-11-12_Shallow_Promote.md"
            shallow_p.write_text(
                h1_body.replace(
                    "- **First-Principles Mechanism**: Matching line termination impedance at 120 Ω absorbs incident wave energy at the receiver end of a differential twisted pair so signal edges do not reflect back onto the bus (`[CALC: 24 V / 120 Ω = 0.2 A]`).\n"
                    "- **Governing Scaling / Physics Law**: Reflection coefficient vanishes when load termination matches characteristic cable impedance across the transmission line.\n"
                    "- **Key Boundary Condition**: Unterminated stubs exceeding a fraction of signal rise distance induce ringing and bit errors.\n",
                    "- Short note.\n",
                ),
                encoding="utf-8",
            )
            proc_sh_prom = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--promote",
                    str(shallow_p),
                    "--project",
                    "Alpha_Core",
                    "--target",
                    "project-extension",
                    "--sources",
                    str(bom_alpha),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_sh_prom.returncode, 0)
            self.assertIn("SHALLOW_THEORY_SYNTHESIS", proc_sh_prom.stdout)

            # TM-COND-05: Cross-entity (`Entity_Beta`) & compartment elevation (`private` -> `cleanroom`) MUST fail closed & roll back `brief_path`!
            cross_p = briefs_root / "Alpha_Core" / "2026-11-12_Cross_Entity.md"
            cross_p.write_text(h1_body.replace('entity: "Entity_Alpha"', 'entity: "Entity_Beta"'), encoding="utf-8")
            proc_cross = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--promote",
                    str(cross_p),
                    "--project",
                    "Alpha_Core",
                    "--target",
                    "project-extension",
                    "--sources",
                    str(bom_alpha),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_cross.returncode, 0)
            self.assertEqual(json.loads(proc_cross.stdout)["code"], "CROSS_ENTITY_CONTAMINATION")
            self.assertIn('status: "UNPROMOTED_STUDY_BRIEF"', cross_p.read_text(encoding="utf-8"))

            priv_p = briefs_root / "Alpha_Core" / "2026-11-12_Private_Brief.md"
            priv_p.write_text(h1_body.replace('compartment: "cleanroom"', 'compartment: "private"'), encoding="utf-8")
            proc_priv = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--promote",
                    str(priv_p),
                    "--project",
                    "Alpha_Core",
                    "--target",
                    "project-extension",
                    "--sources",
                    str(bom_alpha),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_priv.returncode, 0)
            self.assertEqual(json.loads(proc_priv.stdout)["code"], "COMPARTMENT_ELEVATION_BLOCKED")
            self.assertIn('status: "UNPROMOTED_STUDY_BRIEF"', priv_p.read_text(encoding="utf-8"))

            # TM-COND-04 + TM-COND-07: Promote to `lessons-learned` via `memory_gateway.py` -> valid `LL-01 [TIER2]` & `0` `[MANUAL_MEMORY_EDIT_DETECTED]`!
            proc_ll_prom = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--promote",
                    str(h1_p),
                    "--project",
                    "Alpha_Core",
                    "--target",
                    "lessons-learned",
                    "--sources",
                    str(bom_alpha),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            ll_prom = json.loads(proc_ll_prom.stdout)
            self.assertEqual(ll_prom["status"], "PROMOTED")
            self.assertIn("[TIER: HYD // DEEP]", ll_prom["chat_rail_top"])
            self.assertIn("PROMOTED: memory/ (CONSUMED BEDROCK)", ll_prom["chat_rail_bottom"])
            ll_id = ll_prom["gateway_receipt"]["lesson_id"]
            ll_file_txt = (mem_root / "Projects" / "Alpha_Core" / "Alpha_Core_Lessons_Learned.md").read_text(encoding="utf-8")
            self.assertIn(f"`{ll_id}`", ll_file_txt)
            self.assertIn("[TIER2]", ll_file_txt)

            # Verify `sync_memory.py --audit` and `--recall` report ZERO `[MANUAL_MEMORY_EDIT_DETECTED]`!
            proc_recall = subprocess.run(
                [
                    sys.executable,
                    str(sync_mem_py),
                    "--memory-root",
                    str(mem_root),
                    "--project",
                    "Alpha_Core",
                    "--recall",
                    "differential termination reflection",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertNotIn("MANUAL_MEMORY_EDIT_DETECTED", proc_recall.stdout + proc_recall.stderr)
            self.assertIn(ll_id, proc_recall.stdout)

            # Also promote to `project-extension` (`Projects/Alpha_Core/Extensions/`) and verify `sync_memory.py --audit` PASS!
            proc_ext_prom = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--promote",
                    str(h1_p),
                    "--project",
                    "Alpha_Core",
                    "--target",
                    "project-extension",
                    "--name",
                    "Termination_Study",
                    "--sources",
                    str(bom_alpha),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            ext_prom = json.loads(proc_ext_prom.stdout)
            self.assertEqual(ext_prom["status"], "PROMOTED")
            ext_dest = Path(ext_prom["promoted_to"])
            self.assertTrue(ext_dest.is_file())
            self.assertNotIn("UNPROMOTED_STUDY_BRIEF", ext_dest.read_text(encoding="utf-8"))

            proc_audit = subprocess.run(
                [sys.executable, str(sync_mem_py), "--memory-root", str(mem_root), "--audit"],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(proc_audit.returncode, 0, proc_audit.stdout + proc_audit.stderr)

    def test_vision_protocols_cold_start_anti_neg_hallucination_and_attestation(self) -> None:
        """Verify Vision Protocols 1–6 & Locked Decisions D1, D2, D3-C, D4-Rev1, D6, D7-A, D8-A."""
        sync_mem_py = REPO_ROOT / "skills/project-memory/scripts/sync_memory.py"
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            mem_root = tdir / "memory"
            briefs_root = tdir / "study_briefs"
            repo_vortex = tdir / "Vortex_Manifold"
            repo_alpha1 = tdir / "Alpha_Core"
            repo_alpha2 = tdir / "Alpha_Drive"
            repo_beta = tdir / "Beta_Sensor"
            for rp in (repo_vortex, repo_alpha1, repo_alpha2, repo_beta):
                (rp / ".git").mkdir(parents=True)

            vortex_bom = repo_vortex / "BOM.md"
            vortex_bom.write_text(
                "# Vortex_Manifold BOM\n"
                "- **Supply Voltage**: 24 V\n"
                "- **Primary Feed Tube**: 6 mm OD PTFE\n",
                encoding="utf-8",
            )
            (repo_alpha1 / "README.md").write_text("# Alpha_Core\n", encoding="utf-8")
            (repo_alpha2 / "README.md").write_text("# Alpha_Drive\n", encoding="utf-8")
            (repo_beta / "README.md").write_text("# Beta_Sensor\n", encoding="utf-8")

            subprocess.run(
                [sys.executable, str(sync_mem_py), "--memory-root", str(mem_root), "--init-memory", "--default-entity", "Org_One"],
                capture_output=True,
                text=True,
                check=True,
            )
            for pname, rpath, ent in (
                ("Vortex_Manifold", repo_vortex, "Org_One"),
                ("Alpha_Core", repo_alpha1, "Org_One"),
                ("Alpha_Drive", repo_alpha2, "Org_One"),
                ("Beta_Sensor", repo_beta, "Org_Two"),
            ):
                subprocess.run(
                    [
                        sys.executable,
                        str(sync_mem_py),
                        "--memory-root",
                        str(mem_root),
                        "--init-project",
                        pname,
                        "--repo-path",
                        str(rpath),
                        "--type",
                        "hardware",
                        "--entity",
                        ent,
                        "--compartment",
                        "cleanroom",
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                )

            # Add an explicit `aliases:` entry to Vortex_Manifold.md and record a TIER2 lesson for recall capsule test
            vortex_hub = mem_root / "Projects" / "Vortex_Manifold" / "Vortex_Manifold.md"
            vh_txt = vortex_hub.read_text(encoding="utf-8")
            vortex_hub.write_text(
                vh_txt.replace('project: "Vortex_Manifold"\n', 'project: "Vortex_Manifold"\naliases: ["Kestrel"]\n'),
                encoding="utf-8",
            )
            subprocess.run(
                [
                    sys.executable,
                    str(sync_mem_py),
                    "--memory-root",
                    str(mem_root),
                    "--project",
                    "Vortex_Manifold",
                    "--add-lesson",
                    "--symptom",
                    "Undersized pneumatic feed tubing starved peak manifold flow",
                    "--root-cause",
                    "Fourth-power internal diameter restriction increased laminar pressure drop across bends",
                    "--guardrail",
                    "Verify minimum internal bore before downsizing PTFE manifold feed lines",
                    "--files",
                    "BOM.md",
                ],
                capture_output=True,
                text=True,
                check=True,
            )

            hit_tel_p = mem_root / ".cache" / "hit_telemetry.json"
            pre_tel_bytes = hit_tel_p.read_bytes() if hit_tel_p.is_file() else None

            # 1. D7-A Cold-Start Auto-Bind on >=5-char unique leading stem (`Vortex`) + D6/AUD-08/AUD-11 checks
            proc_cs = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--context-seed",
                    "--subject",
                    "Pneumatic Tube Bore Reduction",
                    "--impact-on",
                    "Vortex Flow Margin",
                    "--query",
                    "/teach-me what happens if we reduce pneumatic tube bore in Vortex",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            cs_data = json.loads(proc_cs.stdout)
            self.assertEqual(cs_data["status"], "PASS")
            self.assertEqual(cs_data["project"], "Vortex_Manifold")
            self.assertEqual(cs_data["entity"], "Org_One")
            self.assertEqual(cs_data["compartment"], "cleanroom")
            self.assertGreaterEqual(len(cs_data["recalled_guardrails"]), 1)
            self.assertIn("[MEMORY GUARDRAIL:", cs_data["recalled_guardrails"][0]["section3_citation_tag"])
            # AUD-08: Zero hit_telemetry.json mutation during read-only context-seed!
            post_tel_bytes = hit_tel_p.read_bytes() if hit_tel_p.is_file() else None
            self.assertEqual(pre_tel_bytes, post_tel_bytes, "AUD-08: --context-seed must not mutate hit_telemetry.json")

            # 1b. D7-A Alias Auto-Bind (`Kestrel` -> `Vortex_Manifold`) + `--routing-only` `0600` `seed_pack_path` (`D1` / Protocol 3)
            proc_ro = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--context-seed",
                    "--routing-only",
                    "--subject",
                    "PTFE Bend Radius",
                    "--query",
                    "/teach-me how PTFE bend radius affects Kestrel",
                    "--thread-context",
                    "[USER_TURN_1]: Supply rail is locked at 24 V with 6 mm PTFE.",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            ro_data = json.loads(proc_ro.stdout)
            self.assertEqual(ro_data["project"], "Vortex_Manifold")
            self.assertNotIn("recalled_guardrails", ro_data, "Protocol 3: --routing-only must not dump guardrails to main stdout")
            seed_pack_p = Path(ro_data["seed_pack_path"])
            self.assertTrue(seed_pack_p.is_file())
            pack_loaded = json.loads(seed_pack_p.read_text(encoding="utf-8"))
            self.assertEqual(pack_loaded["project"], "Vortex_Manifold")
            self.assertIn("24 V", pack_loaded["thread_context_verbatim"])
            self.assertGreaterEqual(len(pack_loaded["recalled_guardrails"]), 1)

            # 1c. D7-A Ambiguity Halts: Shared prefix (`Alpha` -> Alpha_Core vs Alpha_Drive), trailing stem (`Manifold`), & cross-entity (`Vortex` + `Beta`)
            for amb_query in (
                "/teach-me about Alpha motor wiring",
                "/teach-me about our Manifold pressure drop",
                "/teach-me comparing Vortex and Beta_Sensor",
            ):
                proc_amb = subprocess.run(
                    [
                        sys.executable,
                        str(TEACH_BRIEF),
                        "--memory-root",
                        str(mem_root),
                        "--context-seed",
                        "--query",
                        amb_query,
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc_amb.returncode, 2, amb_query)
                self.assertEqual(json.loads(proc_amb.stdout)["status"], "AMBIGUOUS_PROJECT_CANDIDATES")

            # 1d. AUD-06e/f: Pure `General` physics query writes ZERO `Default_Entity_context_fabric.json` & verifies cleanly via zero-literal sentinel
            proc_gen_seed = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--context-seed",
                    "--subject",
                    "Joule-Thomson Expansion",
                    "--impact-on",
                    "Compressed Air Nozzle Cooling",
                    "--query",
                    "/teach-me how compressed air cools during Joule-Thomson expansion",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            gen_seed = json.loads(proc_gen_seed.stdout)
            self.assertEqual(gen_seed["project"], "General")
            self.assertEqual(gen_seed["authoritative_sources"], [])
            self.assertFalse((mem_root / ".cache" / "Default_Entity_context_fabric.json").exists())

            gen_brief = briefs_root / "General" / "2026-11-12_JT_Cooling.md"
            gen_brief.parent.mkdir(parents=True, exist_ok=True)
            gen_brief.write_text(
                "---\n"
                'title: "Joule-Thomson Expansion — Impact on Compressed Air Nozzle Cooling"\n'
                'subject: "Joule-Thomson Expansion"\n'
                'impact_on: "Compressed Air Nozzle Cooling"\n'
                'domain: "mechanical"\n'
                'project: "General"\n'
                'entity: "Default_Entity"\n'
                'model_tier: "gemini-4-hydrogen-xhigh"\n'
                'type: "study-brief"\n'
                'status: "UNPROMOTED_STUDY_BRIEF"\n'
                "consumed_by_memory: false\n"
                'vrf_receipt: "UNVERIFIED"\n'
                'created_at: "2026-11-12"\n'
                "---\n\n"
                "<!-- FIRST-PRINCIPLES-THEORY:START -->\n"
                "# 🧠 Engineering Brief+: Joule-Thomson Expansion → Compressed Air Nozzle Cooling\n\n"
                "> [!NOTE]\n"
                "> **Non-Consumed Study Brief (status: UNPROMOTED_STUDY_BRIEF)**\n"
                "> - **Verification Receipt**: UNVERIFIED | **Source Hashes**: PENDING\n\n"
                "## 1. Core Mental Model\n"
                "- **First-Principles Mechanism**: Real gases throttled adiabatically across a valve or orifice experience temperature change governed by intermolecular forces below the inversion curve (`[CALC: (6 mm / 3 mm)**4 = 16]`).\n"
                "- **Governing Scaling / System Law**: Isenthalpic throttling cooling scales with pressure drop across the restriction below the gas inversion temperature.\n"
                "- **Key Boundary Condition**: Above the inversion temperature, throttling causes heating rather than cooling.\n\n"
                "## 2. Relational Impact Vector\n"
                "- **Causal Coupling Chain**: **Throttling Pressure Drop** -> *(Isenthalpic expansion)* -> **Nozzle Cooling**.\n\n"
                "| Parameter Shift | Primary Effect | Secondary Bottleneck | Failure Mode |\n"
                "| :--- | :--- | :--- | :--- |\n"
                "| **Increase** | Larger temperature drop | Moisture condensation | Ice blockage |\n"
                "| **Decrease** | Minimal thermal shift | Reduced flow velocity | Insufficient cooling |\n"
                "<!-- FIRST-PRINCIPLES-THEORY:END -->\n\n"
                "## 3. Active Engineering Context Overlaps\n"
                "- [CONTEXT ANALOGY] Bind upstream regulator supply pressure (`[TBD: upstream_supply_pressure]`) and orifice bore (`[TBD: nozzle_orifice_diameter]`) before sizing moisture traps.\n\n"
                "## 4. Actionable Engineering Guardrails\n"
                "1. Verify dew-point margin before high-drop adiabatic throttling.\n",
                encoding="utf-8",
            )
            proc_gen_ver = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--briefs-root",
                    str(briefs_root),
                    "--verify",
                    str(gen_brief),
                    "--require-depth",
                    "--model-tier",
                    "gemini-4-hydrogen-xhigh",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(json.loads(proc_gen_ver.stdout)["status"], "PASS")

            # 2. D8-A Anti-Negative-Hallucination (`NEGATIVE_HALLUCINATION_OMISSION` & `FALSE_TBD_KNOWN_IN_SOURCE`) + D3-C `--ack-external-refs`
            vortex_brief = briefs_root / "Vortex_Manifold" / "2026-11-12_Tube_Sizing.md"
            vortex_brief.parent.mkdir(parents=True, exist_ok=True)
            base_vortex_md = (
                "---\n"
                'title: "Pneumatic Tube Reduction — Impact on Vortex_Manifold"\n'
                'subject: "Pneumatic Tube Reduction"\n'
                'impact_on: "Vortex_Manifold"\n'
                'domain: "mechanical"\n'
                'project: "Vortex_Manifold"\n'
                'entity: "Org_One"\n'
                'compartment: "cleanroom"\n'
                'model_tier: "gemini-4-hydrogen-xhigh"\n'
                'external_references: ["https://nist.gov/fluid-hagen-poiseuille-reference"]\n'
                'type: "study-brief"\n'
                'status: "UNPROMOTED_STUDY_BRIEF"\n'
                "consumed_by_memory: false\n"
                'vrf_receipt: "UNVERIFIED"\n'
                'created_at: "2026-11-12"\n'
                "---\n\n"
                "<!-- FIRST-PRINCIPLES-THEORY:START -->\n"
                "# 🧠 Engineering Brief+: Pneumatic Tube Reduction → Vortex_Manifold\n\n"
                "> [!NOTE]\n"
                "> **Non-Consumed Study Brief (status: UNPROMOTED_STUDY_BRIEF)**\n"
                "> - **Verification Receipt**: UNVERIFIED | **Source Hashes**: PENDING\n\n"
                "## 1. Core Mental Model\n"
                "- **First-Principles Mechanism**: Laminar compressible flow resistance rises inversely with the fourth power of internal bore diameter (`[CALC: (6 mm / 3 mm)**4 = 16]`). [EXTERNAL SCIENCE] Adiabatic throttling across narrow PTFE bores introduces minor Joule-Thomson cooling.\n"
                "- **Governing Scaling / System Law**: Halving internal bore multiplies laminar pressure drop sixteen-fold at constant volumetric flow while solenoid coils run on 24 V.\n"
                "- **Key Boundary Condition**: Choked sonic flow limits mass flux once downstream pressure falls below the critical ratio.\n\n"
                "## 2. Relational Impact Vector\n"
                "- **Causal Coupling Chain**: **6 mm to 4 mm PTFE Tube Shift** -> *(Fourth-power hydraulic resistance)* -> **Manifold Delivery Pressure**.\n\n"
                "| Parameter Shift | Primary Effect | Secondary Bottleneck | Failure Mode |\n"
                "| :--- | :--- | :--- | :--- |\n"
                "| **Increase** | Lower line loss | Higher swept dead-volume | Slower valve response |\n"
                "| **Decrease** | Faster pressure transient | Severe flow restriction at 4 mm | Actuator starvation |\n"
                "<!-- FIRST-PRINCIPLES-THEORY:END -->\n\n"
                "## 3. Active Engineering Context Overlaps\n"
                "### Overlap Example 1: Vortex_Manifold Feed Line\n"
                f"- [VERIFIED FACT] `Vortex_Manifold` runs on `24 V` and specifies a `6 mm` OD `PTFE` primary feed tube, while elastomer grommet durometer remains `[TBD: tpu_shore_hardness]` (Source: `{vortex_bom}#L2-L3`).\n"
                "  Anchor:\n"
                "  ```text\n"
                "  - **Supply Voltage**: 24 V\n"
                "  - **Primary Feed Tube**: 6 mm OD PTFE\n"
                "  ```\n"
                "- [MEMORY GUARDRAIL: LL-01] Verify internal bore margin before downsizing PTFE feed lines.\n\n"
                "## 4. Actionable Engineering Guardrails\n"
                "1. Measure dynamic pressure drop under load on the `24 V` rig before changing from `6 mm` `PTFE` tubing.\n"
            )
            thread_ctx = "[USER_TURN_1]: Solenoid bus is fixed at 24 V. [USER_TURN_2]: What if we reduce 6 mm PTFE to 4 mm?"

            # 2a. Omitting `4 mm` or emitting lazy `[TBD: supply_voltage]` MUST fail closed!
            bad_neg_md = base_vortex_md.replace("4 mm", "smaller").replace(
                "`[TBD: tpu_shore_hardness]`",
                "`[TBD: supply_voltage]`",
            )
            vortex_brief.write_text(bad_neg_md, encoding="utf-8")
            proc_neg_fail = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--briefs-root",
                    str(briefs_root),
                    "--verify",
                    str(vortex_brief),
                    "--require-depth",
                    "--model-tier",
                    "gemini-4-hydrogen-xhigh",
                    "--thread-context",
                    thread_ctx,
                    "--sources",
                    str(vortex_bom),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_neg_fail.returncode, 0)
            neg_errs = "\n".join(json.loads(proc_neg_fail.stdout)["structural_errors"])
            self.assertIn("NEGATIVE_HALLUCINATION_OMISSION", neg_errs)
            self.assertIn("FALSE_TBD_KNOWN_IN_SOURCE", neg_errs)

            # 2b. Complete brief with honest `[TBD: tpu_shore_hardness]` passes!
            vortex_brief.write_text(base_vortex_md, encoding="utf-8")
            proc_v_ok = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--briefs-root",
                    str(briefs_root),
                    "--verify",
                    str(vortex_brief),
                    "--require-depth",
                    "--model-tier",
                    "gemini-4-hydrogen-xhigh",
                    "--thread-context",
                    thread_ctx,
                    "--sources",
                    str(vortex_bom),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(json.loads(proc_v_ok.stdout)["status"], "PASS")

            # 2c. D3-C: Promoting brief with `external_references` (without `[TBD]`) MUST block without `--ack-external-refs`, then pass WITH `--ack-external-refs`!
            prom_ready_md = vortex_brief.read_text(encoding="utf-8").replace(
                ", while elastomer grommet durometer remains `[TBD: tpu_shore_hardness]`", ""
            )
            vortex_brief.write_text(prom_ready_md, encoding="utf-8")
            for surf in ("project-extension", "lessons-learned"):
                proc_no_ack = subprocess.run(
                    [
                        sys.executable,
                        str(TEACH_BRIEF),
                        "--memory-root",
                        str(mem_root),
                        "--promote",
                        str(vortex_brief),
                        "--project",
                        "Vortex_Manifold",
                        "--target",
                        surf,
                        "--sources",
                        str(vortex_bom),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(proc_no_ack.returncode, 0, surf)
                self.assertEqual(json.loads(proc_no_ack.stdout)["code"], "UNACKNOWLEDGED_EXTERNAL_REFERENCES")

            proc_with_ack = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--promote",
                    str(vortex_brief),
                    "--project",
                    "Vortex_Manifold",
                    "--target",
                    "lessons-learned",
                    "--ack-external-refs",
                    "--sources",
                    str(vortex_bom),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(json.loads(proc_with_ack.stdout)["status"], "PROMOTED")
            vortex_ll_txt = (mem_root / "Projects" / "Vortex_Manifold" / "Vortex_Manifold_Lessons_Learned.md").read_text(encoding="utf-8")
            self.assertNotIn("Joule-Thomson", vortex_ll_txt, "AUD-04: [EXTERNAL SCIENCE] sentence must be stripped when local mechanism clause exists")

            # 3. D2 `--redact-query` & D1/D4-Rev1 `--attest-subagent` (Antigravity + Claude Code + Adversarial Violations)
            synth_os_path = "/" + "home" + "/sample_acct/secret.cfg"
            proc_red = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--redact-query",
                    f"Org_One Vortex_Manifold Kestrel {synth_os_path} LL-01 4bd733d3bd56 PTFE pneumatic Joule-Thomson",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            red_out = json.loads(proc_red.stdout)
            self.assertEqual(red_out["status"], "PASS")
            self.assertEqual(red_out["redacted_query"], "PTFE pneumatic Joule-Thomson")

            # Re-verify unpromoted copy in study_briefs for attestation checks
            att_brief = briefs_root / "Vortex_Manifold" / "2026-11-12_Attested_Brief.md"
            att_brief.write_text(prom_ready_md.replace('status: "PROMOTED_ENGINEERING_BRIEF"', 'status: "UNPROMOTED_STUDY_BRIEF"'), encoding="utf-8")
            subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--briefs-root",
                    str(briefs_root),
                    "--verify",
                    str(att_brief),
                    "--require-depth",
                    "--model-tier",
                    "gemini-4-hydrogen-xhigh",
                    "--sources",
                    str(vortex_bom),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )

            clean_tx = tdir / "clean_subagent.jsonl"
            clean_tx.write_text(
                json.dumps(
                    {
                        "type": "PLANNER_RESPONSE",
                        "tool_calls": [
                            {"name": "default_api:read_file", "args": {"Path": str(vortex_bom)}},
                            {
                                "name": "default_api:run_command",
                                "args": {
                                    "CommandLine": f"python3 {TEACH_BRIEF} --redact-query 'PTFE pneumatic Joule-Thomson'"
                                },
                            },
                            {"name": "default_api:search_web", "args": {"query": "PTFE pneumatic Joule-Thomson"}},
                            {"name": "default_api:write_file", "args": {"Path": str(att_brief)}},
                            {
                                "name": "default_api:run_command",
                                "args": {
                                    "CommandLine": f"python3 {TEACH_BRIEF} --verify {att_brief} --require-depth --model-tier gemini-4-hydrogen-xhigh --sources {vortex_bom}"
                                },
                            },
                        ],
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            proc_att_ok = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--briefs-root",
                    str(briefs_root),
                    "--attest-subagent",
                    str(clean_tx),
                    "--brief",
                    str(att_brief),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(json.loads(proc_att_ok.stdout)["status"], "PASS")

            # Claude Code transcript with forbidden repo write + unredacted web search + unsolicited promote MUST block!
            bad_claude_tx = tdir / "bad_claude.jsonl"
            bad_claude_tx.write_text(
                json.dumps(
                    {
                        "type": "assistant",
                        "message": {
                            "content": [
                                {"type": "tool_use", "name": "Edit", "input": {"file_path": str(vortex_bom)}},
                                {"type": "tool_use", "name": "WebSearch", "input": {"query": "Vortex_Manifold Org_One valve"}},
                                {
                                    "type": "tool_use",
                                    "name": "Bash",
                                    "input": {"command": f"python3 {TEACH_BRIEF} --promote {att_brief} --sources {vortex_bom}"},
                                },
                            ]
                        },
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            proc_att_bad = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--memory-root",
                    str(mem_root),
                    "--briefs-root",
                    str(briefs_root),
                    "--attest-subagent",
                    str(bad_claude_tx),
                    "--brief",
                    str(att_brief),
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_att_bad.returncode, 0)
            viol_codes = {v["code"] for v in json.loads(proc_att_bad.stdout)["violations"]}
            self.assertIn("FORBIDDEN_WRITE_OUTSIDE_STUDY_BRIEFS", viol_codes)
            self.assertIn("UNREDACTED_WEB_SEARCH_LEAK", viol_codes)
            self.assertIn("FORBIDDEN_SUBAGENT_SHELL_COMMAND", viol_codes)

    def test_v033_gate15_shell_quotes_missing_file_and_quoted_tbd_row(self) -> None:
        """Verify TM-LIVE-01 (POSIX quote-aware shell check + TRUNCATED_TRANSCRIPT_ARGS), TM-LIVE-02, & VC-LIVE-01."""
        tb_dir = str(TEACH_BRIEF.parent)
        if tb_dir not in sys.path:
            sys.path.insert(0, tb_dir)
        import teach_brief  # noqa: E402

        # TM-LIVE-01: Quoted `>= 70 kPa; 4mm -> 2mm` and single-quoted `$(id)` allowed; unquoted/double-quoted expansion blocked
        for ok_cmd in (
            f'python3 {TEACH_BRIEF} --context-seed --routing-only --thread-context "[USER]: >= 70 kPa; 4mm -> 2mm"',
            f"python3 {TEACH_BRIEF} --context-seed --routing-only --thread-context '>= 70 kPa; $(id) > x'",
            f"python3 {TEACH_BRIEF} --verify /tmp/brief.md 2>&1",
        ):
            ok, reason = teach_brief._is_sanctioned_subagent_shell_cmd(ok_cmd)
            self.assertTrue(ok, f"Expected safe quoted command to pass: {ok_cmd} ({reason})")

        for bad_cmd in (
            f"python3 {TEACH_BRIEF} --verify /tmp/b.md; rm -rf /tmp/x",
            f"python3 {TEACH_BRIEF} --verify /tmp/b.md | cat",
            f"python3 {TEACH_BRIEF} --verify /tmp/b.md > /tmp/out.txt",
            f'python3 {TEACH_BRIEF} --verify /tmp/b.md --subject "$(id)"',
            f'python3 {TEACH_BRIEF} --verify /tmp/b.md --subject "`id`"',
        ):
            ok, _reason = teach_brief._is_sanctioned_subagent_shell_cmd(bad_cmd)
            self.assertFalse(ok, f"Expected shell hazard to be blocked: {bad_cmd}")

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            mem_root = tdir / "memory"
            (mem_root / "Standards_and_Specs").mkdir(parents=True)
            briefs_root = tdir / "study_briefs"
            briefs_root.mkdir()

            # TM-LIVE-02: Missing brief file must report clean FAIL without KeyError on display_name
            proc_missing = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--briefs-root",
                    str(briefs_root),
                    "--verify",
                    str(tdir / "does_not_exist.md"),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc_missing.returncode, 1)
            self.assertNotIn("KeyError", proc_missing.stderr)
            self.assertIn("Brief+ Verification: does_not_exist.md", proc_missing.stdout)

            # TM-LIVE-01b: Compact transcript with truncated_fields=["tool_calls"] fails explicitly with TRUNCATED_TRANSCRIPT_ARGS
            trunc_tx = tdir / "truncated_compact.jsonl"
            trunc_tx.write_text(
                json.dumps(
                    {
                        "type": "PLANNER_RESPONSE",
                        "truncated_fields": ["tool_calls"],
                        "tool_calls": [
                            {"name": "default_api:run_command", "args": '{"CommandLine": "python3 teach_brief.py --verify'},
                        ],
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            att_trunc = teach_brief.attest_subagent_execution(str(trunc_tx), mem_root=mem_root, briefs_root=briefs_root)
            self.assertEqual(att_trunc["status"], "BLOCKED")
            self.assertIn("TRUNCATED_TRANSCRIPT_ARGS", {v["code"] for v in att_trunc["violations"]})

            # VC-LIVE-01: Quoting a BOM row containing `[TBD: tubing_cut_length_mm]` inside Anchor: AND using that TBD in prose passes!
            bom_md = tdir / "BOM.md"
            bom_md.write_text(
                "# Feed Assembly BOM\n\n"
                "| Component | Spec |\n"
                "| :--- | :--- |\n"
                "| Supply Bus | 24 V |\n"
                "| Primary Feed Tube (`6 mm` OD `PTFE`) | `[TBD: tubing_cut_length_mm]` |\n",
                encoding="utf-8",
            )
            vc_brief = briefs_root / "2026-11-13_Pneumatic_Feed_on_Actuator_Bus.md"
            vc_brief.write_text(
                "---\n"
                'title: "Pneumatic Feed on Actuator Bus"\n'
                'subject: "Pneumatic Feed"\n'
                'impact_on: "Actuator Bus"\n'
                'domain: "mechanical"\n'
                'project: "Actuator_Rig"\n'
                'entity: "Org_One"\n'
                'compartment: "cleanroom"\n'
                'model_tier: "gemini-4-hydrogen-xhigh"\n'
                'type: "study-brief"\n'
                'status: "UNPROMOTED_STUDY_BRIEF"\n'
                "consumed_by_memory: false\n"
                'vrf_receipt: "UNVERIFIED"\n'
                'created_at: "2026-11-13"\n'
                "---\n\n"
                "<!-- FIRST-PRINCIPLES-THEORY:START -->\n"
                "# 🧠 Engineering Brief+: Pneumatic Feed → Actuator Bus\n\n"
                "## 1. Core Mental Model\n"
                "- **First-Principles Mechanism**: Hydraulic pressure drop scales linearly with tube length and inversely with the fourth power of internal bore (`[CALC: 16 * 1 = 16]`).\n"
                "- **Governing Scaling / System Law**: Shorter `6 mm` OD runs reduce pneumatic lag.\n"
                "- **Key Boundary Condition**: Supply bus voltage remains constant at `24 V`.\n\n"
                "## 2. Relational Impact Vector\n"
                "- **Causal Coupling Chain**: **PTFE Tube Cut Length** -> *(Viscous friction)* -> **Actuator Delay**.\n\n"
                "| Parameter Shift | Primary Effect | Secondary Bottleneck | Failure Mode |\n"
                "| :--- | :--- | :--- | :--- |\n"
                "| **Increase** | Higher pressure drop | Slower fill time | Delayed actuation |\n"
                "| **Decrease** | Lower lag | Mechanical strain if too tight | Fitting pull-out |\n"
                "<!-- FIRST-PRINCIPLES-THEORY:END -->\n\n"
                "## 3. Active Engineering Context Overlaps\n"
                "### Overlap Example 1: Primary Feed Tube Spec\n"
                f"- [VERIFIED FACT] The rig uses a `24 V` supply bus and `6 mm` OD `PTFE` Primary Feed Tube whose cut length is `[TBD: tubing_cut_length_mm]` (Source: `{bom_md}#L5-L6`).\n"
                "  Anchor:\n"
                "  ```text\n"
                "  | Supply Bus | 24 V |\n"
                "  | Primary Feed Tube (`6 mm` OD `PTFE`) | `[TBD: tubing_cut_length_mm]` |\n"
                "  ```\n\n"
                "## 4. Actionable Engineering Guardrails\n"
                "1. Record `[TBD: tubing_cut_length_mm]` on the `6 mm` OD `PTFE` BOM row before final harness release.\n",
                encoding="utf-8",
            )
            proc_vc = subprocess.run(
                [
                    sys.executable,
                    str(TEACH_BRIEF),
                    "--briefs-root",
                    str(briefs_root),
                    "--verify",
                    str(vc_brief),
                    "--require-depth",
                    "--model-tier",
                    "gemini-4-hydrogen-xhigh",
                    "--sources",
                    str(bom_md),
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            vc_out = json.loads(proc_vc.stdout)
            self.assertEqual(vc_out["status"], "PASS", vc_out)
            self.assertEqual(vc_out["unbacked_count"], 0, vc_out)
            self.assertEqual(vc_out["tbd_count"], 2, vc_out)

    def test_hydrogen_and_carbon_model_tier_routing_and_ban(self) -> None:
        """Verify Gemini 4 Hydrogen/Neon/Carbon complexity routing, frontmatter stamp, swarm nesting block, and banned gemini-4-hydrogen-low enforcement."""
        tb_dir = str(TEACH_BRIEF.parent)
        if tb_dir not in sys.path:
            sys.path.insert(0, tb_dir)
        import teach_brief  # noqa: E402

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            src = tdir / "License_Note.md"
            src.write_text("# License\n- Terms: Apache-2.0.\n", encoding="utf-8")

            p_low = subprocess.run(
                [
                    sys.executable, str(TEACH_BRIEF), "--classify-complexity",
                    "--subject", "Apache License", "--impact-on", "Packaging",
                    "--domain", "software", "--sources", str(src),
                    "--model-tier", "gemini-4-hydrogen-low", "--json",
                ],
                capture_output=True, text=True, check=True,
            )
            c_low = json.loads(p_low.stdout)
            self.assertEqual(c_low["antigravity_model"], "gemini-4-hydrogen-high")
            self.assertEqual(c_low["hydrogen_model"], "gemini-4-hydrogen-high")
            self.assertEqual(c_low["rail_badge"], "TIER: HYD // FAST")
            self.assertIn("CLAMPED_BANNED_LITE_TO_HYDROGEN_FLOOR", c_low["triggers"])

            # Verify legacy 'flash' input upgrades forward to canonical gemini-4-hydrogen-high (zero Flash output fallback)
            p_leg = subprocess.run(
                [
                    sys.executable, str(TEACH_BRIEF), "--classify-complexity",
                    "--subject", "Apache License", "--impact-on", "Packaging",
                    "--domain", "software", "--sources", str(src),
                    "--model-tier", "flash", "--json",
                ],
                capture_output=True, text=True, check=True,
            )
            c_leg = json.loads(p_leg.stdout)
            self.assertEqual(c_leg["antigravity_model"], "gemini-4-hydrogen-high")
            self.assertEqual(c_leg["rail_badge"], "TIER: HYD // FAST")

            p_neon = subprocess.run(
                [
                    sys.executable, str(TEACH_BRIEF), "--classify-complexity",
                    "--subject", "Memory Governance", "--impact-on", "Seal Architecture",
                    "--domain", "software", "--sources", str(src),
                    "--query", "[neon] Deep architecture trace", "--json",
                ],
                capture_output=True, text=True, check=True,
            )
            c_neon = json.loads(p_neon.stdout)
            self.assertEqual(c_neon["complexity_tier"], "deep")
            self.assertEqual(c_neon["antigravity_model"], "gemini-4-neon-high")
            self.assertEqual(c_neon["hydrogen_model"], "gemini-4-neon-high")
            self.assertEqual(c_neon["rail_badge"], "TIER: NEON // DEEP")
            self.assertIn("TRIGGER_4_EXPLICIT_NEON_OVERRIDE", c_neon["triggers"])

            p_carb = subprocess.run(
                [
                    sys.executable, str(TEACH_BRIEF), "--classify-complexity",
                    "--subject", "Memory Governance", "--impact-on", "Seal Architecture",
                    "--domain", "software", "--sources", str(src),
                    "--query", "[carbon] Deep architecture trace", "--json",
                ],
                capture_output=True, text=True, check=True,
            )
            c_carb = json.loads(p_carb.stdout)
            self.assertEqual(c_carb["complexity_tier"], "deep")
            self.assertEqual(c_carb["antigravity_model"], "gemini-4-carbon-high")
            self.assertEqual(c_carb["hydrogen_model"], "gemini-4-carbon-high")
            self.assertEqual(c_carb["rail_badge"], "TIER: CARB // DEEP")
            self.assertIn("TRIGGER_4_EXPLICIT_CARBON_OVERRIDE", c_carb["triggers"])

            # Verify --verify stamps canonical gemini-4-neon-high frontmatter & rejects banned gemini-4-hydrogen-low
            neon_brief = tdir / "2026-11-19_Neon_Verify.md"
            neon_brief.write_text(
                "---\n"
                'title: "Apache — Packaging"\n'
                'subject: "Apache"\n'
                'impact_on: "Packaging"\n'
                'domain: "software"\n'
                'project: "General"\n'
                'entity: "Default_Entity"\n'
                'compartment: "private"\n'
                'external_references: []\n'
                'type: "study-brief"\n'
                'status: "UNPROMOTED_STUDY_BRIEF"\n'
                "consumed_by_memory: false\n"
                'vrf_receipt: "UNVERIFIED"\n'
                'created_at: "2026-11-19"\n'
                "---\n\n"
                "<!-- FIRST-PRINCIPLES-THEORY:START -->\n"
                "# Test\n## 1. Core Mental Model\n- **Mechanism**: Uses Apache-2.0.\n"
                "## 2. Relational Impact Vector\n- **Chain**: A -> B.\n"
                "<!-- FIRST-PRINCIPLES-THEORY:END -->\n\n"
                "## 3. Active Engineering Context Overlaps\n### Overlap 1\n- [VERIFIED FACT] Uses Apache-2.0 (`License_Note.md#L2-L2`).\n\n"
                "## 4. Actionable Engineering Guardrails\n1. Check terms.\n",
                encoding="utf-8",
            )
            p_neon_ok = subprocess.run(
                [sys.executable, str(TEACH_BRIEF), "--verify", str(neon_brief), "--model-tier", "gemini-4-neon-high", "--sources", str(src), "--json"],
                capture_output=True, text=True, check=True,
            )
            self.assertIn("[TIER: NEON // DEEP]", json.loads(p_neon_ok.stdout)["chat_rail_top"])
            self.assertIn('model_tier: "gemini-4-neon-high"', neon_brief.read_text(encoding="utf-8"))

            bad_brief = tdir / "2026-11-16_Bad_Lite.md"
            bad_brief.write_text(
                neon_brief.read_text(encoding="utf-8").replace(
                    'model_tier: "gemini-4-neon-high"',
                    'model_tier: "gemini-4-hydrogen-low"',
                ),
                encoding="utf-8",
            )
            p_bad = subprocess.run(
                [sys.executable, str(TEACH_BRIEF), "--verify", str(bad_brief), "--sources", str(src), "--json"],
                capture_output=True, text=True,
            )
            self.assertNotEqual(p_bad.returncode, 0)
            self.assertIn("BANNED_LITE_MODEL_TIER", p_bad.stdout + p_bad.stderr)

            # Nested `swarm` spawn inside /teach-me subagent transcript must fail FORBIDDEN_NESTED_SUBAGENT_SPAWN
            swarm_tx = tdir / "nested_swarm.jsonl"
            swarm_tx.write_text(
                json.dumps({"type": "PLANNER_RESPONSE", "tool_calls": [{"name": "default_api:swarm", "args": {"action": "add", "name": "worker"}}]}) + "\n",
                encoding="utf-8",
            )
            att_sw = teach_brief.attest_subagent_execution(str(swarm_tx), briefs_root=tdir)
            self.assertEqual(att_sw["status"], "BLOCKED")
            self.assertIn("FORBIDDEN_NESTED_SUBAGENT_SPAWN", {v["code"] for v in att_sw["violations"]})


if __name__ == "__main__":
    unittest.main()
