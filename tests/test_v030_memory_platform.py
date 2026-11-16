"""
Homunculus v0.3.0 — Multi-Lens Memory Platform & Ring-0 Sudo Regression Suite.

Structured across Major Milestones M1..M4 with Look-Behind regression checks,
Look-Ahead extensibility checks, and adversarial hole-hardening vector probes.
"""

from __future__ import annotations

import atexit
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "skills" / "skill-architect" / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "skills" / "project-memory" / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import audit_skill_hygiene  # noqa: E402
import homunculus_paths  # noqa: E402
import memory_gateway  # noqa: E402
import sync_memory  # noqa: E402

VERIFY_CLAIMS_SCRIPT = REPO_ROOT / "skills" / "claim-verification" / "scripts" / "verify_claims.py"
BUILD_ADAPTERS_SCRIPT = REPO_ROOT / "scripts" / "build_adapters.py"
MEMORY_GATEWAY_SCRIPT = REPO_ROOT / "scripts" / "memory_gateway.py"


class TestV030Milestone1ContextFabric(unittest.TestCase):
    """M1: Pre-Gateway sync_memory.py Memoization, O(1) Span Hydration & Context Fabric."""

    def test_m1_1_linearizable_memoization_and_o1_span_hydration(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_m1_1_") as tmp:
            mem_root = Path(tmp) / "memory"
            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Org_Alpha")

            repo_a = Path(tmp) / "Alpha_Service"
            repo_a.mkdir()
            (repo_a / "router.py").write_text("def route():\n    return True\n", encoding="utf-8")

            repo_b = Path(tmp) / "Beta_Isolated"
            repo_b.mkdir()
            (repo_b / "vault_key.py").write_text("def check():\n    return False\n", encoding="utf-8")

            sync_memory.init_project(
                mem_root, "Alpha_Service", repo_a, project_type="software", entity="Org_Alpha", compartment="private"
            )
            sync_memory.init_project(
                mem_root, "Beta_Isolated", repo_b, project_type="software", entity="Org_Beta", compartment="cleanroom"
            )

            res_a = sync_memory.add_project_lesson(
                mem_root,
                "Alpha_Service",
                symptom="Coarse clock tick collision served stale slice on rapid same-size file writes.",
                root_cause="Relying solely on st_mtime_ns without ctime_ns and a 50ms settle SHA check.",
                guardrail="Enforce linearizable ctime_ns plus 50ms settle SHA-256 verification and SHA-pinned spans.",
                files=["router.py"],
                tier="TIER2",
                force_new=True,
            )
            self.assertEqual(res_a["status"], "PASS")

            res_b = sync_memory.add_project_lesson(
                mem_root,
                "Beta_Isolated",
                symptom="Cross-tenant lesson query must never leak across entity boundaries.",
                root_cause="Missing entity partition check during fallback lesson lookup.",
                guardrail="Restrict lesson lookup strictly to matching entity dossiers.",
                lesson_id="LL-BETA-77",
                files=["vault_key.py"],
                tier="TIER2",
                force_new=True,
            )
            self.assertEqual(res_b["status"], "PASS")
            sync_memory.build_memory_index(mem_root)

            # Positive: O(1) span fast path
            q_fast = sync_memory.query_lesson_by_id(mem_root, "Alpha_Service", "LL-02")
            self.assertEqual(q_fast["status"], "PASS")
            self.assertEqual(q_fast["hydration_mode"], "o1_index_span")
            self.assertIn("50ms settle", q_fast["content"])

            # Vector V1.1-A: Back-dated mtime (`cp -p` / `git checkout` simulation) + same-jiffy overwrite
            ll_path = mem_root / "Projects" / "Alpha_Service" / "Alpha_Service_Lessons_Learned.md"
            orig_txt = ll_path.read_text(encoding="utf-8")
            mut_txt = orig_txt.replace("50ms", "75ms")
            self.assertEqual(len(orig_txt.encode("utf-8")), len(mut_txt.encode("utf-8")))

            old_ns = time.time_ns() - 5_000_000_000
            os.utime(ll_path, ns=(old_ns, old_ns))
            sync_memory.clear_inprocess_memory_caches()
            self.assertIn("50ms", sync_memory.query_lesson_by_id(mem_root, "Alpha_Service", "LL-02")["content"])

            ll_path.write_text(mut_txt, encoding="utf-8")
            os.utime(ll_path, ns=(old_ns, old_ns))
            q_after = sync_memory.query_lesson_by_id(mem_root, "Alpha_Service", "LL-02")
            self.assertIn("75ms", q_after["content"])
            self.assertEqual(q_after["hydration_mode"], "parsed_fallback")

            # Vector V1.1-B: Shifted line numbers without index rebuild falls back cleanly
            shifted_txt = mut_txt.replace(
                "## 2. Verified Lessons Learned Registry",
                "<!-- manual lines -->\n\n\n## 2. Verified Lessons Learned Registry",
                1,
            )
            ll_path.write_text(shifted_txt, encoding="utf-8")
            q_shifted = sync_memory.query_lesson_by_id(mem_root, "Alpha_Service", "LL-02")
            self.assertEqual(q_shifted["status"], "PASS")
            self.assertEqual(q_shifted["hydration_mode"], "parsed_fallback")
            self.assertTrue(q_shifted["content"].lstrip().startswith("### `LL-02`"))

            # Cross-entity isolation
            q_bleed = sync_memory.query_lesson_by_id(mem_root, "Alpha_Service", "LL-BETA-77")
            self.assertEqual(q_bleed["status"], "FAIL")

    def test_m1_2_context_fabric_and_extension_firewall(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_m1_2_") as tmp:
            ws = Path(tmp)
            mem_root = ws / "memory"
            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Org_Alpha")

            repo_hw = ws / "Alpha_Actuator"
            repo_hw.mkdir()
            (repo_hw / "README.md").write_text("# Alpha Actuator\n", encoding="utf-8")
            (repo_hw / "control.py").write_text("import sys\n\ndef main():\n    return 0\n", encoding="utf-8")

            repo_comp = ws / "Alpha_Controller"
            repo_comp.mkdir()
            (repo_comp / "README.md").write_text("# Alpha Controller\n", encoding="utf-8")

            repo_beta = ws / "Beta_Cleanroom"
            repo_beta.mkdir()
            (repo_beta / "README.md").write_text("# Beta Cleanroom\n", encoding="utf-8")

            sync_memory.init_project(
                mem_root, "Alpha_Actuator", repo_hw, project_type="hybrid", entity="Org_Alpha", compartment="public"
            )
            sync_memory.init_project(
                mem_root, "Alpha_Controller", repo_comp, project_type="software", entity="Org_Alpha", compartment="public"
            )
            sync_memory.init_project(
                mem_root, "Beta_Cleanroom", repo_beta, project_type="software", entity="Org_Beta", compartment="cleanroom"
            )

            # Populate shared standard, Org_Alpha private standard, and Org_Beta confidential standard
            (mem_root / "Standards_and_Specs" / "Fastener_Torque_Standard.md").write_text(
                '---\ntitle: "Fastener Torque Standard"\nentity: "shared"\ncompartment: "public"\n---\n\n'
                "## 1. Polymer Torque Rules\nNever apply anaerobic threadlocker near ABS or ASA housings.\n",
                encoding="utf-8",
            )
            (mem_root / "Standards_and_Specs" / "Alpha_Internal_Voice.md").write_text(
                '---\ntitle: "Alpha Internal Voice"\nentity: "Org_Alpha"\ncompartment: "private"\n---\n\n'
                "## 1. Editorial Cadence\nLead with measured physical constraints.\n",
                encoding="utf-8",
            )
            (mem_root / "Standards_and_Specs" / "Beta_Secret_Protocol.md").write_text(
                '---\ntitle: "Beta Secret Protocol"\nentity: "Org_Beta"\ncompartment: "cleanroom"\n---\n\n'
                "## 1. Restricted Frequency Plan\nConfidential Org_Beta allocation table.\n",
                encoding="utf-8",
            )

            # Link companion project & standard inside Alpha_Actuator.md and sync software telemetry
            hub_act = mem_root / "Projects" / "Alpha_Actuator" / "Alpha_Actuator.md"
            hub_txt = hub_act.read_text(encoding="utf-8") + (
                "\n## Companion Integration\n"
                "Interfaces with [`Alpha_Controller`](../Alpha_Controller/Alpha_Controller.md) under "
                "[`Fastener_Torque_Standard`](../../Standards_and_Specs/Fastener_Torque_Standard.md).\n"
            )
            hub_act.write_text(hub_txt, encoding="utf-8")
            sync_memory.sync_software_telemetry(mem_root, "Alpha_Actuator", repo_hw)

            # Look-Ahead: Drop a valid third-party add-on extension note (`Extensions/`) with 0 core edits
            ext_dir = mem_root / "Projects" / "Alpha_Actuator" / "Extensions"
            ext_dir.mkdir(parents=True, exist_ok=True)
            valid_ext = ext_dir / "Alpha_Actuator_Thermal_Sim.md"
            valid_ext.write_text(
                '---\nproject: "Alpha_Actuator"\nentity: "Org_Alpha"\ncompartment: "public"\n'
                'addon_id: "thermal-sim"\nauthoritative: false\ntitle: "Thermal Envelope Notes"\n---\n\n'
                "Reference simulation summary for steady-state housing airflow.\n",
                encoding="utf-8",
            )
            verified_ext = ext_dir / "Alpha_Actuator_Bench_Telemetry.md"
            verified_ext.write_text(
                '---\nproject: "Alpha_Actuator"\nentity: "Org_Alpha"\ncompartment: "public"\n'
                'addon_id: "bench-daq"\nauthoritative: true\nvrf_receipt: "VRF-0123456789ab"\n'
                'title: "Verified Bench DAQ"\n---\n\n'
                "Measured supply rail: 24.0 V.\n",
                encoding="utf-8",
            )

            audit_ok = sync_memory.audit_memory(mem_root)
            self.assertEqual(audit_ok["status"], "PASS", audit_ok["violations"])

            # Build & verify Org_Alpha Context Fabric
            fab_alpha = sync_memory.load_entity_context_fabric(mem_root, "Org_Alpha")
            std_stems_alpha = {s["stem"] for s in fab_alpha["standards"]}
            self.assertIn("Fastener_Torque_Standard", std_stems_alpha)
            self.assertIn("Alpha_Internal_Voice", std_stems_alpha)
            self.assertNotIn("Beta_Secret_Protocol", std_stems_alpha)
            self.assertNotIn("Beta_Cleanroom", fab_alpha["projects"])

            act_fab = fab_alpha["projects"]["Alpha_Actuator"]
            comp_names = [c["project"] for c in act_fab["envelope"]["companion_projects"]]
            self.assertEqual(comp_names, ["Alpha_Controller"])
            auth_srcs = act_fab["envelope"]["authoritative_sources"]
            self.assertIn("Projects/Alpha_Actuator/Extensions/Alpha_Actuator_Bench_Telemetry.md", auth_srcs)
            self.assertNotIn("Projects/Alpha_Actuator/Extensions/Alpha_Actuator_Thermal_Sim.md", auth_srcs)
            self.assertTrue(act_fab["software_telemetry"]["present"])
            self.assertEqual(len(act_fab["extensions"]), 2)

            # Build & verify Org_Beta Context Fabric (0% Org_Alpha bleed)
            fab_beta = sync_memory.load_entity_context_fabric(mem_root, "Org_Beta")
            std_stems_beta = {s["stem"] for s in fab_beta["standards"]}
            self.assertIn("Fastener_Torque_Standard", std_stems_beta)
            self.assertIn("Beta_Secret_Protocol", std_stems_beta)
            self.assertNotIn("Alpha_Internal_Voice", std_stems_beta)
            self.assertNotIn("Alpha_Actuator", fab_beta["projects"])

            # Vector V1.2-A & V1.2-B: Inject cross-entity extension AND unverified authoritative: true extension
            rogue_ext = ext_dir / "Alpha_Actuator_Rogue_Beta.md"
            rogue_ext.write_text(
                '---\nproject: "Alpha_Actuator"\nentity: "Org_Beta"\ncompartment: "cleanroom"\n'
                'addon_id: "rogue"\nauthoritative: false\n---\n\nLeaked cross-entity note.\n',
                encoding="utf-8",
            )
            unverified_auth_ext = ext_dir / "Alpha_Actuator_Poison.md"
            unverified_auth_ext.write_text(
                '---\nproject: "Alpha_Actuator"\nentity: "Org_Alpha"\ncompartment: "public"\n'
                'addon_id: "poison"\nauthoritative: true\n---\n\nUnverified claim trying to enter truth pool.\n',
                encoding="utf-8",
            )
            audit_bad = sync_memory.audit_memory(mem_root)
            self.assertEqual(audit_bad["status"], "FAIL")
            codes = {v["code"] for v in audit_bad["violations"]}
            self.assertIn("CROSS_ENTITY_CONTAMINATION", codes)
            self.assertIn("UNVERIFIED_AUTHORITATIVE_EXTENSION", codes)

            # Even before audit cleanup, load_entity_context_fabric MUST refuse both!
            fab_alpha_guarded = sync_memory.load_entity_context_fabric(mem_root, "Org_Alpha", force_rebuild=True)
            ext_files_guarded = {e["file"] for e in fab_alpha_guarded["projects"]["Alpha_Actuator"]["extensions"]}
            self.assertNotIn("Projects/Alpha_Actuator/Extensions/Alpha_Actuator_Rogue_Beta.md", ext_files_guarded)
            self.assertNotIn(
                "Projects/Alpha_Actuator/Extensions/Alpha_Actuator_Poison.md",
                fab_alpha_guarded["projects"]["Alpha_Actuator"]["envelope"]["authoritative_sources"],
            )

            # Vector V1.2-C: `addon_staging/` source rejection in verify_claims.py
            staging_file = ws / "addon_staging" / "custom_addon" / "unpromoted.md"
            staging_file.parent.mkdir(parents=True, exist_ok=True)
            staging_file.write_text("# Unpromoted\nSupply voltage is 48 V.\n", encoding="utf-8")
            target_draft = ws / "draft.md"
            target_draft.write_text("# Draft\nSupply voltage is 48 V.\n", encoding="utf-8")
            proc = subprocess.run(
                [
                    sys.executable,
                    str(VERIFY_CLAIMS_SCRIPT),
                    "--target",
                    str(target_draft),
                    "--sources",
                    str(staging_file),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("ADDON_STAGING_SOURCE_REJECTED", proc.stdout + proc.stderr)


class TestV030Milestone2MemoryGateway(unittest.TestCase):
    """M2: Multi-Lens `memory_gateway.py` Read/Hydrate SDK, Co-Bundling & Transactional Write Bus."""

    def _assert_gateway_error(self, expected_code: str, fn, *args, **kwargs) -> None:
        with self.assertRaises(memory_gateway.MemoryGatewayError) as ctx:
            fn(*args, **kwargs)
        self.assertEqual(ctx.exception.code, expected_code, ctx.exception.detail)

    def test_m2_1_multi_lens_context_pack_o1_hydrate_and_cobundled_airgap(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_m2_1_") as tmp:
            tmp_p = Path(tmp)
            ws_dir = tmp_p / "ws"
            mem_dir = ws_dir / "memory"
            sync_memory.init_memory_root(mem_dir, mode="headless", default_entity="Org_Alpha")

            clean_repo = ws_dir / "Clean_Actuator"
            clean_repo.mkdir(parents=True)
            (clean_repo / "README.md").write_text("# Clean Actuator\n", encoding="utf-8")
            (clean_repo / "driver.py").write_text(
                "import argparse\n\ndef main() -> int:\n    p = argparse.ArgumentParser()\n    p.add_argument('--gain')\n    return 0\n",
                encoding="utf-8",
            )
            (clean_repo / "bracket.stl").write_text(
                "solid bracket\n"
                "  facet normal 0 0 1\n    outer loop\n      vertex 0 0 12\n      vertex 50 0 12\n      vertex 50 25 12\n    endloop\n  endfacet\n"
                "  facet normal 0 0 -1\n    outer loop\n      vertex 0 0 0\n      vertex 50 25 0\n      vertex 50 0 0\n    endloop\n  endfacet\n"
                "endsolid bracket\n",
                encoding="utf-8",
            )
            (clean_repo / "actuator.cfg").write_text(
                "[heater_fan cooling_fan]\npin: PB6\nmax_power: 1.0\n",
                encoding="utf-8",
            )

            comp_repo = ws_dir / "Alpha_Bridge"
            comp_repo.mkdir(parents=True)
            (comp_repo / "README.md").write_text("# Alpha Bridge\n", encoding="utf-8")

            priv_repo = ws_dir / "Alpha_Private_Lab"
            priv_repo.mkdir(parents=True)
            (priv_repo / "README.md").write_text("# Private Lab\n", encoding="utf-8")

            beta_repo = ws_dir / "Beta_Tenant"
            beta_repo.mkdir(parents=True)
            (beta_repo / "README.md").write_text("# Beta Tenant\n", encoding="utf-8")

            sync_memory.init_project(
                mem_dir, "Clean_Actuator", clean_repo, project_type="hybrid", entity="Org_Alpha", compartment="cleanroom"
            )
            sync_memory.init_project(
                mem_dir, "Alpha_Bridge", comp_repo, project_type="software", entity="Org_Alpha", compartment="public"
            )
            sync_memory.init_project(
                mem_dir, "Alpha_Private_Lab", priv_repo, project_type="software", entity="Org_Alpha", compartment="private"
            )
            sync_memory.init_project(
                mem_dir, "Beta_Tenant", beta_repo, project_type="software", entity="Org_Beta", compartment="private"
            )

            # Link companion + populate telemetry, lessons, playbooks & multi-compartment standards
            hub_clean = mem_dir / "Projects" / "Clean_Actuator" / "Clean_Actuator.md"
            hub_clean.write_text(
                hub_clean.read_text(encoding="utf-8")
                + "\n## Companion Topology\nPairs with [`Alpha_Bridge`](../Alpha_Bridge/Alpha_Bridge.md).\n",
                encoding="utf-8",
            )
            sync_memory.sync_hardware_telemetry(mem_dir, "Clean_Actuator", clean_repo)
            sync_memory.sync_software_telemetry(mem_dir, "Clean_Actuator", clean_repo)

            stds = mem_dir / "Standards_and_Specs"
            stds.mkdir(parents=True, exist_ok=True)
            (stds / "Public_Fastener_Spec.md").write_text(
                '---\ntitle: "Public Fastener Spec"\nentity: "shared"\ncompartment: "public"\nauthoritative: true\n---\n\n'
                "## Torque Limits\nM3 SHCS nominal torque in aluminum is 1.2 Nm.\n",
                encoding="utf-8",
            )
            (stds / "Private_Editorial_Voice.md").write_text(
                '---\ntitle: "Private Editorial Voice"\nentity: "shared"\ncompartment: "private"\nauthoritative: false\n---\n\n'
                "## Cadence Rules\nInternal Org_Alpha editorial voice notes.\n",
                encoding="utf-8",
            )
            (stds / "Beta_Only_Spec.md").write_text(
                '---\ntitle: "Beta Only Spec"\nentity: "Org_Beta"\ncompartment: "public"\nauthoritative: true\n---\n\n'
                "## Restricted\nOrg_Beta proprietary spec.\n",
                encoding="utf-8",
            )

            ll_res = memory_gateway.record_lesson(
                "Clean_Actuator",
                symptom="Cooling fan header PB6 inverted during bench test.",
                root_cause="Skipped actuator.cfg pin check prior to harness build.",
                guardrail="Always verify PB6 assignment via telemetry lens before harness assembly.",
                files=["actuator.cfg"],
                memory_root=mem_dir,
                homunculus_root=REPO_ROOT,
            )
            pb_res = memory_gateway.record_playbook(
                "Clean_Actuator",
                title="Bracket Fit & Pin Check",
                trigger="Before releasing Clean_Actuator hardware docs.",
                steps="1. Query `context-pack`.\n2. Hydrate `Hardware:bracket.stl` and `Software:driver.py`.",
                verification_gate="Run `verify_claims.py --fail-on-tbd`.",
                files=["bracket.stl", "driver.py"],
                memory_root=mem_dir,
                homunculus_root=REPO_ROOT,
            )
            ext_res = memory_gateway.upsert_extension_slot(
                "Clean_Actuator",
                "vib-sensor",
                "| Axis | Peak_g |\n| :--- | :--- |\n| Z | 0.42 g |",
                domain_tags=["mechanical"],
                authoritative=True,
                telemetry_sha256="0123456789abcdef",
                memory_root=mem_dir,
                homunculus_root=REPO_ROOT,
            )
            self.assertEqual(ext_res["status"], "PASS")

            # Verify all 5+1 lenses & depth modes (`radar`, `standard`, `deep`) + compartment filtering
            for depth_mode in ("radar", "standard", "deep"):
                pack = memory_gateway.get_context_pack(
                    project="Clean_Actuator",
                    intent="bracket torque PB6 cooling fan gain editorial cadence",
                    files=["actuator.cfg", "driver.py"],
                    depth=depth_mode,
                    memory_root=mem_dir,
                    homunculus_root=REPO_ROOT,
                )
                self.assertEqual(pack["status"], "PASS")
                self.assertEqual(pack["sdk_version"], "MEMORY_SDK_V1")
                self.assertIn("envelope", pack["lenses_loaded"])
                self.assertIn("architecture", pack["lenses_loaded"])
                self.assertIn("telemetry", pack["lenses_loaded"])
                self.assertIn("standards", pack["lenses_loaded"])
                self.assertIn("guardrails", pack["lenses_loaded"])
                self.assertIn("companions", pack["lenses_loaded"])
                self.assertTrue(pack["telemetry"]["hardware"]["present"])
                self.assertTrue(pack["telemetry"]["software"]["present"])
                self.assertEqual(len(pack["telemetry"]["extensions"]), 1)
                self.assertTrue(any(c["project"] == "Alpha_Bridge" for c in pack["companions"]))

                std_stems = {s["stem"] for s in pack["standards"]["matched_sections"]}
                self.assertIn("Public_Fastener_Spec", std_stems)
                self.assertNotIn("Private_Editorial_Voice", std_stems)
                self.assertNotIn("Beta_Only_Spec", std_stems)
                self.assertIn(
                    "Standards_and_Specs/Private_Editorial_Voice.md",
                    pack["standards"]["withheld_for_compartment_safety"],
                )

            # Private project in Org_Alpha CAN access Private_Editorial_Voice (still zero Org_Beta bleed)
            priv_pack = memory_gateway.get_context_pack(
                project="Alpha_Private_Lab",
                intent="editorial cadence restricted",
                memory_root=mem_dir,
                homunculus_root=REPO_ROOT,
            )
            priv_stems = {s["stem"] for s in priv_pack["standards"]["matched_sections"]}
            self.assertIn("Private_Editorial_Voice", priv_stems)
            self.assertNotIn("Beta_Only_Spec", priv_stems)

            # O(1) Coordinate Hydrator across all 7 coordinate schemes
            cad_id = pack["telemetry"]["hardware"]["top_cad_parts"][0]["id"]
            hyd = memory_gateway.hydrate_items(
                [
                    ll_res["lesson_id"],
                    pb_res["playbook_id"],
                    "Standard:Public_Fastener_Spec",
                    "Hub:concept",
                    cad_id,
                    "Software:driver.py",
                    "Extension:vib-sensor",
                ],
                project="Clean_Actuator",
                memory_root=mem_dir,
                homunculus_root=REPO_ROOT,
            )
            self.assertEqual(hyd["status"], "PASS", hyd)
            self.assertEqual(len(hyd["items"]), 7)
            self.assertTrue(all(item["status"] == "PASS" for item in hyd["items"]))

            # Security blocks on direct hydrate & traversal
            self._assert_gateway_error(
                "COMPARTMENT_ELEVATION_BLOCKED",
                memory_gateway.hydrate_items,
                ["Standard:Private_Editorial_Voice"],
                project="Clean_Actuator",
                memory_root=mem_dir,
                homunculus_root=REPO_ROOT,
            )
            self._assert_gateway_error(
                "CROSS_ENTITY_CONTAMINATION",
                memory_gateway.hydrate_items,
                ["Standard:Beta_Only_Spec"],
                project="Alpha_Private_Lab",
                memory_root=mem_dir,
                homunculus_root=REPO_ROOT,
            )
            self._assert_gateway_error(
                "PATH_TRAVERSAL_BLOCKED",
                memory_gateway.get_context_pack,
                project="../outside",
                memory_root=mem_dir,
                homunculus_root=REPO_ROOT,
            )

            # Standalone `--prefer-copy` + Cowork `.zip` airgapped execution test
            subprocess.run(
                [
                    sys.executable,
                    str(BUILD_ADAPTERS_SCRIPT),
                    "--homunculus-root",
                    str(REPO_ROOT),
                    "--workspace",
                    str(ws_dir),
                    "--client",
                    "all",
                    "--prefer-copy",
                    "--package-cowork-zips",
                ],
                check=True,
                capture_output=True,
            )
            copied_gw = ws_dir / ".agents" / "skills" / "doc-and-card-studio" / "scripts" / "memory_gateway.py"
            self.assertTrue(copied_gw.is_file())
            zip_path = ws_dir / ".homunculus_cowork_bundles" / "doc-and-card-studio.zip"
            self.assertTrue(zip_path.is_file())
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("doc-and-card-studio/scripts/memory_gateway.py", names)
                self.assertIn("doc-and-card-studio/scripts/homunculus_paths.py", names)

            airgap_env = dict(os.environ)
            airgap_env.pop("HOMUNCULUS_ROOT", None)
            cli_proc = subprocess.run(
                [
                    sys.executable,
                    str(copied_gw),
                    "context-pack",
                    "--memory-root",
                    str(mem_dir),
                    "--project",
                    "Clean_Actuator",
                    "--intent",
                    "bracket torque",
                    "--json",
                ],
                cwd=str(tmp_p),
                env=airgap_env,
                capture_output=True,
                text=True,
                check=True,
            )
            cli_payload = json.loads(cli_proc.stdout)
            self.assertEqual(cli_payload["status"], "PASS")
            self.assertEqual(cli_payload["project"], "Clean_Actuator")

    def test_m2_2_transactional_write_bus_and_look_ahead_synthetic_addon(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_m2_2_") as tmp:
            ws_dir = Path(tmp) / "ws"
            mem_dir = ws_dir / "memory"
            sync_memory.init_memory_root(mem_dir, mode="headless", default_entity="Org_Alpha")

            hw_repo = ws_dir / "Sensor_Pod"
            hw_repo.mkdir(parents=True)
            (hw_repo / "BOM.md").write_text(
                "# Sensor_Pod BOM\n\n| Item | Spec | Torque |\n| :--- | :--- | :--- |\n| Housing_Cap | M3x10 BHCS | 1.1 Nm |\n",
                encoding="utf-8",
            )
            (hw_repo / "cap.stl").write_text(
                "solid cap\n"
                "  facet normal 0 0 1\n    outer loop\n      vertex 0 0 8\n      vertex 30 0 8\n      vertex 30 30 8\n    endloop\n  endfacet\n"
                "  facet normal 0 0 -1\n    outer loop\n      vertex 0 0 0\n      vertex 30 30 0\n      vertex 30 0 0\n    endloop\n  endfacet\n"
                "endsolid cap\n",
                encoding="utf-8",
            )
            sync_memory.init_project(
                mem_dir, "Sensor_Pod", hw_repo, project_type="hardware", entity="Org_Alpha", compartment="cleanroom"
            )
            sync_memory.seal_memory_governance(
                mem_dir, reason="M2 unittest governance seal", user_confirmed=True, lock_after=True
            )
            try:
                # 1. Non-consumed staging dir outside `<memory_root>/`
                stg = memory_gateway.resolve_staging_dir("synth-rf-addon", memory_root=mem_dir, homunculus_root=REPO_ROOT)
                stg_dir = Path(stg["staging_dir"])
                self.assertTrue(stg_dir.is_dir())
                self.assertNotIn(mem_dir, stg_dir.parents)

                good_doc = stg_dir / "Verified_Cap_Note.md"
                good_doc.write_text(
                    '---\ntitle: "Housing Cap Fastener Note"\nentity: "Org_Alpha"\ncompartment: "cleanroom"\n'
                    'depth: "brief+"\nstatus: "UNPROMOTED_STUDY_BRIEF"\n---\n\n'
                    "> [!WARNING]\n> **UNPROMOTED STUDY BRIEF — DO NOT CITE AS AUTHORITATIVE**\n\n"
                    "Housing_Cap uses M3x10 BHCS tightened to 1.1 Nm.\n",
                    encoding="utf-8",
                )

                # Directory-level `addon_staging/` source rejection in `verify_claims.py`
                bad_vrf = subprocess.run(
                    [sys.executable, str(VERIFY_CLAIMS_SCRIPT), "--target", str(good_doc), "--sources", str(stg_dir)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(bad_vrf.returncode, 0)
                self.assertIn("ADDON_STAGING_SOURCE_REJECTED", bad_vrf.stdout + bad_vrf.stderr)

                # 6 promotion boundary blocks
                tbd_doc = stg_dir / "TBD.md"
                tbd_doc.write_text("# Note\nCap uses [TBD: missing_fastener].\n", encoding="utf-8")
                self._assert_gateway_error(
                    "UNRESOLVED_TBD_BLOCKED",
                    memory_gateway.promote_document,
                    tbd_doc,
                    project="Sensor_Pod",
                    sources=[hw_repo / "BOM.md"],
                    memory_root=mem_dir,
                    homunculus_root=REPO_ROOT,
                )

                halluc_doc = stg_dir / "Halluc.md"
                halluc_doc.write_text("# Note\nHousing_Cap uses M3x10 BHCS tightened to 44.5 Nm.\n", encoding="utf-8")
                self._assert_gateway_error(
                    "UNVERIFIED_CLAIM_BLOCKED",
                    memory_gateway.promote_document,
                    halluc_doc,
                    project="Sensor_Pod",
                    sources=[hw_repo / "BOM.md"],
                    memory_root=mem_dir,
                    homunculus_root=REPO_ROOT,
                )

                cross_doc = stg_dir / "Cross.md"
                cross_doc.write_text('---\nentity: "Org_Beta"\n---\n# Note\nHousing_Cap uses M3x10 BHCS.\n', encoding="utf-8")
                self._assert_gateway_error(
                    "CROSS_ENTITY_CONTAMINATION",
                    memory_gateway.promote_document,
                    cross_doc,
                    project="Sensor_Pod",
                    sources=[hw_repo / "BOM.md"],
                    memory_root=mem_dir,
                    homunculus_root=REPO_ROOT,
                )

                priv_doc = stg_dir / "Priv.md"
                priv_doc.write_text(
                    '---\nentity: "Org_Alpha"\ncompartment: "private"\n---\n# Note\nHousing_Cap uses M3x10 BHCS.\n',
                    encoding="utf-8",
                )
                self._assert_gateway_error(
                    "COMPARTMENT_ELEVATION_BLOCKED",
                    memory_gateway.promote_document,
                    priv_doc,
                    project="Sensor_Pod",
                    sources=[hw_repo / "BOM.md"],
                    memory_root=mem_dir,
                    homunculus_root=REPO_ROOT,
                )

                self._assert_gateway_error(
                    "SUDO_GOVERNANCE_REQUIRED",
                    memory_gateway.promote_document,
                    good_doc,
                    target_surface="standards",
                    project="Sensor_Pod",
                    sources=[hw_repo / "BOM.md"],
                    memory_root=mem_dir,
                    homunculus_root=REPO_ROOT,
                )

                self._assert_gateway_error(
                    "INSUFFICIENT_BRIEF_DEPTH",
                    memory_gateway.promote_document,
                    good_doc,
                    project="Sensor_Pod",
                    require_depth="deep",
                    sources=[hw_repo / "BOM.md"],
                    memory_root=mem_dir,
                    homunculus_root=REPO_ROOT,
                )

                # Hub sanctity & privilege blocks on extension/lesson writes
                self._assert_gateway_error(
                    "CHECKBOX_IN_PROJECT_EXTENSION",
                    memory_gateway.upsert_extension_slot,
                    "Sensor_Pod",
                    "synth-rf-addon",
                    "- [ ] Disallowed checkbox in extension",
                    memory_root=mem_dir,
                    homunculus_root=REPO_ROOT,
                )
                self._assert_gateway_error(
                    "SUDO_GOVERNANCE_REQUIRED",
                    memory_gateway.record_lesson,
                    "Sensor_Pod",
                    symptom="S",
                    root_cause="R",
                    guardrail="G",
                    tier="TIER0",
                    memory_root=mem_dir,
                    homunculus_root=REPO_ROOT,
                )

                # Look-Ahead Non-Crippling Synthetic Add-On End-to-End CLI Workflow:
                # A brand-new external add-on script interacts strictly via `memory_gateway.py --json`
                # while sealed governance + core oracles operate 100% unhindered.
                prm_cli = subprocess.run(
                    [
                        sys.executable,
                        str(MEMORY_GATEWAY_SCRIPT),
                        "promote-doc",
                        "--memory-root",
                        str(mem_dir),
                        "--homunculus-root",
                        str(REPO_ROOT),
                        "--project",
                        "Sensor_Pod",
                        "--doc",
                        str(good_doc),
                        "--target",
                        "project-extension",
                        "--require-depth",
                        "brief+",
                        "--sources",
                        str(hw_repo / "BOM.md"),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                prm_res = json.loads(prm_cli.stdout)
                self.assertEqual(prm_res["status"], "PASS")
                self.assertTrue(prm_res["vrf_receipt"].startswith("VRF-"))

                ext_cli = subprocess.run(
                    [
                        sys.executable,
                        str(MEMORY_GATEWAY_SCRIPT),
                        "upsert-extension-slot",
                        "--memory-root",
                        str(mem_dir),
                        "--homunculus-root",
                        str(REPO_ROOT),
                        "--project",
                        "Sensor_Pod",
                        "--addon",
                        "synth-rf-addon",
                        "--domain",
                        "cabling",
                        "--body",
                        "| Link | Return_Loss |\n| :--- | :--- |\n| J1 | -18.5 dB |",
                        "--authoritative",
                        "--vrf-receipt",
                        prm_res["vrf_receipt"],
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                self.assertEqual(json.loads(ext_cli.stdout)["status"], "PASS")

                tk_first = memory_gateway.queue_task(
                    "Sensor_Pod", "Validate Housing_Cap torque receipt on bench", memory_root=mem_dir, homunculus_root=REPO_ROOT
                )
                tk_dup = memory_gateway.queue_task(
                    "Sensor_Pod",
                    "- [ ]  validate housing_cap torque receipt on bench ",
                    memory_root=mem_dir,
                    homunculus_root=REPO_ROOT,
                )
                self.assertFalse(tk_first["deduplicated"])
                self.assertTrue(tk_dup["deduplicated"])

                # Optional `hardware-cad-inspector` migration check (deletion-resilient per skill-architect)
                hw_insp = REPO_ROOT / "addons" / "hardware-cad-inspector" / "scripts" / "inspect_hardware_ecosystem.py"
                if hw_insp.is_file():
                    insp_run = subprocess.run(
                        [
                            sys.executable,
                            str(hw_insp),
                            "--memory-root",
                            str(mem_dir),
                            "--project",
                            "Sensor_Pod",
                            "--repo",
                            str(hw_repo),
                            "--sync-manifest",
                        ],
                        capture_output=True,
                        text=True,
                        check=True,
                    )
                    self.assertIn("CAD STOP GATE", insp_run.stdout)

                # Core Oracles (`audit_memory` + `get_context_pack`) remain 100% healthy & non-crippled!
                audit_after = sync_memory.audit_memory(mem_dir)
                self.assertEqual(audit_after["status"], "PASS", audit_after["violations"])

                final_pack = memory_gateway.get_context_pack(
                    project="Sensor_Pod",
                    intent="Housing_Cap Return_Loss J1",
                    memory_root=mem_dir,
                    homunculus_root=REPO_ROOT,
                )
                self.assertEqual(final_pack["status"], "PASS")
                self.assertGreaterEqual(len(final_pack["telemetry"]["extensions"]), 2)
                self.assertEqual(len(final_pack["envelope"]["active_tasks"]), 1)
            finally:
                sync_memory.set_memory_rules_lock_state(mem_dir, lock=False)


def _unlock_tree_for_cleanup(root: Path) -> None:
    if not root.exists():
        return
    for dirpath, dirnames, filenames in os.walk(root, topdown=True):
        dp = Path(dirpath)
        try:
            os.chmod(dp, stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
        except OSError:
            pass
        for dn in dirnames:
            p = dp / dn
            if not p.is_symlink():
                try:
                    os.chmod(p, stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
                except OSError:
                    pass
        for fn in filenames:
            p = dp / fn
            if not p.is_symlink():
                try:
                    has_exec = bool(p.stat().st_mode & 0o111)
                    os.chmod(p, 0o755 if has_exec else 0o644)
                except OSError:
                    pass


_BASELINE_GIT_TEMPLATE_DIR: Path | None = None


def _ensure_baseline_git_template() -> Path:
    global _BASELINE_GIT_TEMPLATE_DIR
    if _BASELINE_GIT_TEMPLATE_DIR is not None and (_BASELINE_GIT_TEMPLATE_DIR / ".git").is_dir():
        return _BASELINE_GIT_TEMPLATE_DIR
    tmpl = Path(tempfile.mkdtemp(prefix="hom_git_tmpl_"))
    for item_name in (
        "rules",
        "scripts",
        "skills",
        "addons",
        "templates",
        "adapters",
        "docs",
        "HOMUNCULUS_START_HERE.md",
        "README.md",
        ".gitignore",
        "homunculus_safety.json",
    ):
        src = REPO_ROOT / item_name
        if not src.exists():
            continue
        target = tmpl / item_name
        if src.is_dir():
            shutil.copytree(
                src,
                target,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".cache", "kernel_seal.json"),
            )
        else:
            shutil.copy2(src, target)
    _unlock_tree_for_cleanup(tmpl)
    subprocess.run(["git", "-C", str(tmpl), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(tmpl), "config", "user.email", "test@example.org"], check=True)
    subprocess.run(["git", "-C", str(tmpl), "config", "user.name", "Homunculus Test"], check=True)
    subprocess.run(["git", "-C", str(tmpl), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(tmpl), "commit", "-q", "-m", "baseline clone"], check=True)

    def _cleanup_tmpl(p: Path = tmpl) -> None:
        if p.exists():
            _unlock_tree_for_cleanup(p)
            shutil.rmtree(p, ignore_errors=True)

    atexit.register(_cleanup_tmpl)
    _BASELINE_GIT_TEMPLATE_DIR = tmpl
    return tmpl


def _clone_framework_git_tree(dst: Path) -> Path:
    tmpl = _ensure_baseline_git_template()
    shutil.copytree(tmpl, dst, symlinks=True, dirs_exist_ok=True)
    _unlock_tree_for_cleanup(dst)
    return dst


class TestV030Milestone3Ring0Sudo(unittest.TestCase):
    """M3: 3-Ring Privilege Isolation, kernel_seal.json, tty_turnkey, AST Gateway Gate & Non-Crippling Proof."""

    def test_m3_1_three_ring_seal_tamper_splash_and_tty_turnkey(self) -> None:
        self.assertEqual(homunculus_paths.classify_ring_path(REPO_ROOT, "rules/co-engineering-partner.md"), "RING0")
        self.assertEqual(homunculus_paths.classify_ring_path(REPO_ROOT, "scripts/memory_gateway.py"), "RING0")
        self.assertEqual(homunculus_paths.classify_ring_path(REPO_ROOT, "skills/project-memory/SKILL.md"), "RING0")
        self.assertEqual(homunculus_paths.classify_ring_path(REPO_ROOT, "skills/teach-me/SKILL.md"), "RING1")
        self.assertEqual(
            homunculus_paths.classify_ring_path(REPO_ROOT, "addons/hardware-cad-inspector/SKILL.md"), "RING2"
        )
        self.assertEqual(homunculus_paths.classify_ring_path(REPO_ROOT, "adapters/agents_md/AGENTS.md"), "USER_SPACE")

        with tempfile.TemporaryDirectory(prefix="hom_m3_1_") as tmp:
            fw = _clone_framework_git_tree(Path(tmp) / "Homunculus")
            try:
                seal_res = homunculus_paths.sudo_seal_kernel(fw, reason="M3.1 unit test seal")
                self.assertEqual(seal_res["status"], "SEALED")
                self.assertTrue((fw / "scripts" / "kernel_seal.json").is_file())

                # Warm seal verification latency (< 5ms once past 50ms ctime_ns linearizability guard)
                homunculus_paths.verify_kernel_seal(fw)
                import unittest.mock as _umock
                _future_ns = time.time_ns() + 100_000_000
                with _umock.patch.object(homunculus_paths.time, "time_ns", return_value=_future_ns):
                    t0 = time.perf_counter()
                    v_res = homunculus_paths.verify_kernel_seal(fw)
                    warm_ms = (time.perf_counter() - t0) * 1000.0
                self.assertEqual(v_res["status"], "PASS")
                self.assertTrue(v_res["sealed"])
                self.assertLess(warm_ms, 5.0)

                # Deprecated --unlock-core & wildcard --sudo-unlock blocked
                dep_proc = subprocess.run(
                    [sys.executable, str(fw / "scripts" / "homunculus_paths.py"), "--homunculus-root", str(fw), "--unlock-core"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(dep_proc.returncode, 0)
                self.assertIn("DEPRECATED_BLANKET_UNLOCK_BLOCKED", dep_proc.stdout + dep_proc.stderr)

                with self.assertRaises(homunculus_paths.KernelPrivilegeError) as ctx_glob:
                    homunculus_paths.sudo_unlock_files(fw, ["rules/*.md"], reason="wildcard attempt")
                self.assertEqual(ctx_glob.exception.code, "BLANKET_SUDO_UNLOCK_BLOCKED")

                # F2: Non-interactive pipe blocked under tty_turnkey
                tty_env = dict(os.environ)
                tty_env["HOMUNCULUS_SUDO_POLICY"] = "tty_turnkey"
                tty_env["HOMUNCULUS_FORCE_NONTTY"] = "1"
                pipe_proc = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(fw),
                        "--sudo-unlock",
                        "--files",
                        "rules/co-engineering-partner.md",
                        "--reason",
                        "pipe unlock attempt",
                    ],
                    env=tty_env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(pipe_proc.returncode, 0)
                self.assertIn("HUMAN_TERMINAL_REQUIRED", pipe_proc.stdout + pipe_proc.stderr)

                # F2b: Even inside a PTY (without FORCE_NONTTY), unattended /dev/tty challenge times out closed
                pty_env = dict(os.environ)
                pty_env["HOMUNCULUS_SUDO_POLICY"] = "tty_turnkey"
                pty_env["HOMUNCULUS_TTY_CHALLENGE_TIMEOUT"] = "0.05"
                pty_env.pop("HOMUNCULUS_FORCE_NONTTY", None)
                pty_env.pop("HOMUNCULUS_SANDBOX_ACTIVE", None)
                pty_proc = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(fw),
                        "--sudo-unlock",
                        "--files",
                        "rules/co-engineering-partner.md",
                        "--reason",
                        "unattended pty unlock attempt",
                    ],
                    env=pty_env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(pty_proc.returncode, 0)
                self.assertIn("HUMAN_TERMINAL_REQUIRED", pty_proc.stdout + pty_proc.stderr)

                # F2c: Positive & negative interactive /dev/tty challenge round-trip via real POSIX pty
                if os.name == "posix":
                    import pty
                    import re as _re
                    import select as _sel

                    master_fd, slave_fd = pty.openpty()
                    try:
                        slave_name = os.ttyname(slave_fd)
                        human_env = dict(os.environ)
                        human_env["HOMUNCULUS_SUDO_POLICY"] = "tty_turnkey"
                        human_env["HOMUNCULUS_TEST_TTY_DEVICE"] = slave_name
                        human_env["HOMUNCULUS_TTY_CHALLENGE_TIMEOUT"] = "3.0"
                        human_env.pop("HOMUNCULUS_FORCE_NONTTY", None)
                        human_env.pop("HOMUNCULUS_SANDBOX_ACTIVE", None)

                        child = subprocess.Popen(
                            [
                                sys.executable,
                                str(fw / "scripts" / "homunculus_paths.py"),
                                "--homunculus-root",
                                str(fw),
                                "--sudo-unlock",
                                "--files",
                                "rules/co-engineering-partner.md",
                                "--reason",
                                "interactive human terminal unlock",
                            ],
                            env=human_env,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            text=True,
                        )
                        prompt_acc = b""
                        deadline = time.monotonic() + 3.0
                        while time.monotonic() < deadline and b"authorize:" not in prompt_acc:
                            r_fds, _, _ = _sel.select([master_fd], [], [], 0.1)
                            if r_fds:
                                prompt_acc += os.read(master_fd, 512)
                        m_nonce = _re.search(r"challenge '([0-9A-F]{4})'", prompt_acc.decode("utf-8", errors="replace"))
                        self.assertIsNotNone(m_nonce, f"Expected 4-hex challenge prompt, got: {prompt_acc!r}")
                        os.write(master_fd, (m_nonce.group(1) + "\n").encode("utf-8"))
                        c_out, c_err = child.communicate(timeout=5.0)
                        self.assertEqual(child.returncode, 0, c_out + c_err)
                        self.assertIn("SUDO_LEASE_ACTIVE", c_out)
                        homunculus_paths.sudo_revoke_lease(fw)
                    finally:
                        os.close(master_fd)
                        os.close(slave_fd)

                # F3: Splash exposure blocked when Ring-1 consumer skill is unlocked
                homunculus_paths.set_scope_lock_state(fw, "teach-me", lock=False)
                with self.assertRaises(homunculus_paths.KernelPrivilegeError) as ctx_splash:
                    homunculus_paths.sudo_unlock_files(
                        fw, ["rules/co-engineering-partner.md"], reason="simultaneous unlock"
                    )
                self.assertEqual(ctx_splash.exception.code, "SPLASH_EXPOSURE_BLOCKED")
                homunculus_paths.set_scope_lock_state(fw, "teach-me", lock=True)

                # F1: Raw chmod + rogue Ring-0 edit without sudo lease blocked at runtime
                sync_py = fw / "skills" / "project-memory" / "scripts" / "sync_memory.py"
                orig_sync = sync_py.read_bytes()
                os.chmod(sync_py, 0o755)
                sync_py.write_bytes(orig_sync + b"\n# unauthorized edit\n")
                tamper_proc = subprocess.run(
                    [sys.executable, str(fw / "scripts" / "memory_gateway.py"), "staging-dir", "--addon", "demo"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(tamper_proc.returncode, 0)
                self.assertIn("KERNEL_TAMPER_BLOCKED", tamper_proc.stdout + tamper_proc.stderr)
                sync_py.write_bytes(orig_sync)
                homunculus_paths._set_file_lock_mode(sync_py, lock=True)

                # Commit kernel_seal.json cleanly so we can test scoped lease + pre-commit F8
                subprocess.run(["git", "-C", str(fw), "add", "scripts/kernel_seal.json"], check=True)
                subprocess.run(["git", "-C", str(fw), "commit", "-q", "-m", "add seal"], check=True)
                homunculus_paths.sudo_seal_kernel(fw, reason="post-commit seal")

                lease_res = homunculus_paths.sudo_unlock_files(
                    fw, ["rules/co-engineering-partner.md"], reason="approved scoped edit"
                )
                self.assertEqual(lease_res["status"], "SUDO_LEASE_ACTIVE")
                hook_env = {
                    k: v
                    for k, v in os.environ.items()
                    if k not in ("HOMUNCULUS_ROOT", "HOMUNCULUS_MEMORY_ROOT", "HOMUNCULUS_SUDO_CONFIG_DIR")
                }
                hook_proc = subprocess.run(
                    ["bash", str(fw / "templates" / "hooks" / "pre-commit.sh")],
                    cwd=str(fw),
                    env=hook_env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(hook_proc.returncode, 0)
                self.assertIn("OPEN_SUDO_LEASE_COMMIT_BLOCKED", hook_proc.stdout + hook_proc.stderr)
            finally:
                _unlock_tree_for_cleanup(fw)

    def test_m3_2_gateway_ast_hygiene_and_non_crippling_look_ahead(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_m3_2_") as tmp:
            tmp_p = Path(tmp)
            fw = _clone_framework_git_tree(tmp_p / "Homunculus")
            ws = tmp_p / "UserWorkspace"
            mem_dir = ws / "memory"
            try:
                # 1. Seal Ring 0 (`0444`/`0555`) before any User-Space extension work!
                homunculus_paths.sudo_seal_kernel(fw, reason="seal Ring 0 prior to extension onboarding")

                # 2. Verify migrated teach_brief.py passes AST gateway compliance natively (without legacy SHA exemption),
                #    and injecting a direct sync_memory / Projects/ write immediately triggers BYPASSED_MEMORY_GATEWAY
                teach_py = fw / "skills" / "teach-me" / "scripts" / "teach_brief.py"
                self.assertEqual(audit_skill_hygiene.audit_ring12_gateway_compliance(fw, teach_py), [])

                homunculus_paths.set_scope_lock_state(fw, "teach-me", lock=False)
                orig_teach = teach_py.read_bytes()
                teach_py.write_bytes(orig_teach + b"\n# simulated v0.4.0 comment edit\n")
                self.assertEqual(audit_skill_hygiene.audit_ring12_gateway_compliance(fw, teach_py), [])
                teach_py.write_bytes(
                    orig_teach
                    + b"\nimport sync_memory\ndef _illegal_bypass(mem_root):\n    (mem_root / 'Projects' / 'Alpha' / 'Alpha.md').write_text('x', encoding='utf-8')\n"
                )
                pin_expired = audit_skill_hygiene.audit_ring12_gateway_compliance(fw, teach_py)
                self.assertGreaterEqual(len(pin_expired), 2)
                self.assertTrue(all(d["code"] == "BYPASSED_MEMORY_GATEWAY" for d in pin_expired))
                teach_py.write_bytes(orig_teach)
                homunculus_paths.set_scope_lock_state(fw, "teach-me", lock=True)

                # 3. Look-Ahead Non-Crippling Proof: Add a brand-new Ring-1 skill AND Ring-2 add-on WITHOUT sudo:!
                r1_dir = fw / "skills" / "rf-link-budget"
                (r1_dir / "scripts").mkdir(parents=True)
                (r1_dir / "SKILL.md").write_text(
                    "---\nname: rf-link-budget\ndescription: Compute verified RF link budgets via memory_gateway.py.\n---\n\n"
                    "# RF Link Budget Consumer Skill\n\n"
                    "## Pre-Flight Foundation Checks\n- Query `scripts/memory_gateway.py` (`Projects/<Project>`) before computing link margins.\n\n"
                    "## Workflow\n- Run `<HOMUNCULUS_ROOT>/skills/rf-link-budget/scripts/calc_link_budget.py` and verify output via `verify_claims.py` prior to `pre-commit-gate`.\n\n"
                    "## Step-Level Verification Gates\n- Confirm zero unbacked dB figures.\n\n"
                    "## Stop & Escalation Conditions\n- Halt on missing antenna gain specs.\n",
                    encoding="utf-8",
                )
                (r1_dir / "scripts" / "calc_link_budget.py").write_text(
                    "#!/usr/bin/env python3\n"
                    "\"\"\"RF Link Budget helper consuming memory_gateway.py.\"\"\"\n"
                    "from pathlib import Path\nimport sys\n"
                    "sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))\n"
                    "import memory_gateway\n\n"
                    "def fetch_rf_context(mem_root: str, project: str) -> dict:\n"
                    "    return memory_gateway.get_context_pack(project=project, intent='rf link budget', memory_root=mem_root)\n",
                    encoding="utf-8",
                )

                r2_dir = fw / "addons" / "thermal-profiler"
                (r2_dir / "scripts").mkdir(parents=True)
                (r2_dir / "SKILL.md").write_text(
                    "---\nname: thermal-profiler\ndescription: Optional add-on recording thermal chamber profiles via memory_gateway.py.\n---\n\n"
                    "# Thermal Profiler Add-On\n\n"
                    "## Pre-Flight Foundation Checks\n- Resolve `<memory_root>` context via `scripts/memory_gateway.py`.\n\n"
                    "## Workflow\n- Run `<HOMUNCULUS_ROOT>/addons/thermal-profiler/scripts/record_thermal.py` and validate in `engineering-sandbox` before `pre-commit-gate`.\n\n"
                    "## Step-Level Verification Gates\n- Verify `verify_claims.py` passes on staged reports.\n\n"
                    "## Stop & Escalation Conditions\n- Halt on uncalibrated thermocouple channels.\n",
                    encoding="utf-8",
                )
                r2_script = r2_dir / "scripts" / "record_thermal.py"
                r2_script.write_text(
                    "#!/usr/bin/env python3\n"
                    "\"\"\"Thermal profiler add-on writing via memory_gateway.py.\"\"\"\n"
                    "import sys\nfrom pathlib import Path\n"
                    "sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))\n"
                    "import memory_gateway\n\n"
                    "def main() -> int:\n"
                    "    mem_root, proj = sys.argv[1], sys.argv[2]\n"
                    "    stg = Path(memory_gateway.resolve_staging_dir('thermal-profiler', memory_root=mem_root)['staging_dir'])\n"
                    "    (stg / 'sweep.md').write_text('# Sweep 55 C\\n', encoding='utf-8')\n"
                    "    res = memory_gateway.upsert_extension_slot(\n"
                    "        proj, 'thermal-profiler', '| Probe | Peak |\\n| :--- | :--- |\\n| Chamber_A | 55 C |\\n', memory_root=mem_root\n"
                    "    )\n"
                    "    assert res['status'] == 'PASS'\n"
                    "    return 0\n\n"
                    "if __name__ == '__main__':\n"
                    "    raise SystemExit(main())\n",
                    encoding="utf-8",
                )

                # Scope lock/unlock works on new Ring-1 and Ring-2 modules without touching Ring 0!
                self.assertEqual(homunculus_paths.set_scope_lock_state(fw, "rf-link-budget", lock=True)["ring"], "RING1")
                self.assertEqual(homunculus_paths.set_scope_lock_state(fw, "thermal-profiler", lock=True)["ring"], "RING2")

                # Rebuilding in-repo adapters AND installing prefer_copy=True twice works on sealed 0444 Ring 0!
                subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "build_adapters.py"),
                        "--homunculus-root",
                        str(fw),
                        "--build-repo-adapters",
                    ],
                    check=True,
                    capture_output=True,
                )
                for _ in range(2):
                    subprocess.run(
                        [
                            sys.executable,
                            str(fw / "scripts" / "build_adapters.py"),
                            "--homunculus-root",
                            str(fw),
                            "--workspace",
                            str(ws),
                            "--client",
                            "all",
                            "--prefer-copy",
                            "--install-git-hooks",
                        ],
                        check=True,
                        capture_output=True,
                    )

                # Execute the new Ring-2 add-on against sealed Ring-0 memory_gateway.py!
                sync_memory.init_memory_root(mem_dir, mode="headless", default_entity="Org_Alpha")
                demo_repo = ws / "Chamber_Rig"
                demo_repo.mkdir(parents=True)
                sync_memory.init_project(mem_dir, "Chamber_Rig", demo_repo, project_type="hardware", entity="Org_Alpha")
                subprocess.run(
                    [sys.executable, str(r2_script), str(mem_dir), "Chamber_Rig"],
                    check=True,
                    capture_output=True,
                )

                # Hygiene audit passes 100% on sealed Ring 0 + new Ring 1 + new Ring 2!
                hyg_proc = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "skills" / "skill-architect" / "scripts" / "audit_skill_hygiene.py"),
                        "--root",
                        str(fw),
                        "--strict-structure",
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(hyg_proc.returncode, 0, hyg_proc.stdout + hyg_proc.stderr)
                self.assertEqual(homunculus_paths.verify_kernel_seal(fw)["status"], "PASS")
            finally:
                _unlock_tree_for_cleanup(fw)
                _unlock_tree_for_cleanup(ws)


class TestV030Milestone4PlaybookAndEndToEnd(unittest.TestCase):
    """M4: Add-On Memory Integration Playbook, Docs Parity & Sealed-Ring0 End-to-End Proof."""

    def test_m4_playbook_claim_verification_doc_hygiene_and_sealed_e2e(self) -> None:
        playbook = REPO_ROOT / "templates" / "community_sdk" / "Addon_Memory_Integration_Playbook.md"
        sdk_readme = REPO_ROOT / "templates" / "community_sdk" / "README.md"
        cmd_ref = REPO_ROOT / "docs" / "Commands_and_Prompts_Reference.md"
        teach_py = REPO_ROOT / "skills" / "teach-me" / "scripts" / "teach_brief.py"

        self.assertTrue(playbook.is_file())
        self.assertIn("Addon_Memory_Integration_Playbook.md", sdk_readme.read_text(encoding="utf-8"))
        cmd_text = cmd_ref.read_text(encoding="utf-8")
        self.assertIn("sudo:", cmd_text)
        self.assertIn("memory_gateway.py", cmd_text)
        self.assertIn("--unlock-scope", cmd_text)

        # Verify teach-me migrated onto MEMORY_SDK_V1 (`memory_gateway.py`) and passes AST gateway compliance natively
        import hashlib

        teach_sha = hashlib.sha256(teach_py.read_bytes()).hexdigest()
        self.assertNotEqual(teach_sha, "9b50b0883e0f49d2a9f618fb49dc2b10d7bf615876ab4c3498386f2adf65f1d6")
        self.assertIn("import memory_gateway", teach_py.read_text(encoding="utf-8"))
        self.assertEqual(audit_skill_hygiene.audit_ring12_gateway_compliance(REPO_ROOT, teach_py), [])

        # Verify Playbook passes verify_claims.py (--fail-on-tbd) and audit_repo_docs.py
        vrf_proc = subprocess.run(
            [
                sys.executable,
                str(VERIFY_CLAIMS_SCRIPT),
                "--target",
                str(playbook),
                "--sources",
                str(REPO_ROOT / "scripts" / "memory_gateway.py"),
                str(REPO_ROOT / "scripts" / "homunculus_paths.py"),
                str(REPO_ROOT / "skills" / "skill-architect" / "scripts" / "audit_skill_hygiene.py"),
                str(REPO_ROOT / "skills" / "project-memory" / "scripts" / "sync_memory.py"),
                str(VERIFY_CLAIMS_SCRIPT),
                str(REPO_ROOT / "addons" / "hardware-cad-inspector" / "scripts" / "inspect_hardware_ecosystem.py"),
                str(sdk_readme),
                "--fail-on-tbd",
                "--json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(vrf_proc.returncode, 0, vrf_proc.stdout + vrf_proc.stderr)
        vrf_report = json.loads(vrf_proc.stdout)
        self.assertEqual(vrf_report["unbacked_count"], 0)
        self.assertEqual(vrf_report["tbd_count"], 0)

        doc_proc = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "skills" / "doc-and-card-studio" / "scripts" / "audit_repo_docs.py"),
                str(playbook),
                str(sdk_readme),
                str(cmd_ref),
                "--repo-root",
                str(REPO_ROOT),
                "--skip-image-check",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(doc_proc.returncode, 0, doc_proc.stdout + doc_proc.stderr)

        # End-to-End Playbook workflow against a physically 0444-sealed Ring-0 clone
        with tempfile.TemporaryDirectory(prefix="hom_m4_e2e_") as tmp:
            tmp_p = Path(tmp)
            fw = _clone_framework_git_tree(tmp_p / "Homunculus")
            mem_dir = tmp_p / "workspace" / "memory"
            repo_dir = tmp_p / "workspace" / "RF_Array"
            repo_dir.mkdir(parents=True)
            (repo_dir / "BOM.md").write_text(
                "# RF Array BOM\n\n| Item | Spec |\n| :--- | :--- |\n| Connector | SMA-50-Ohm |\n| CableLoss | 1.2 dB |\n",
                encoding="utf-8",
            )
            try:
                homunculus_paths.sudo_seal_kernel(fw, reason="M4 E2E sealed Ring-0 test")
                sync_memory.init_memory_root(mem_dir, mode="headless", default_entity="Lab_North")
                sync_memory.init_project(mem_dir, "RF_Array", repo_dir, project_type="hardware", entity="Lab_North")

                # 1. Multi-lens context-pack via CLI against sealed Ring-0
                ctx_proc = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "memory_gateway.py"),
                        "context-pack",
                        "--homunculus-root",
                        str(fw),
                        "--memory-root",
                        str(mem_dir),
                        "--project",
                        "RF_Array",
                        "--domain",
                        "mechanical",
                        "--intent",
                        "connector loss and BOM envelope",
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                ctx_data = json.loads(ctx_proc.stdout)
                self.assertEqual(ctx_data["status"], "PASS")
                self.assertIn("envelope", ctx_data["lenses_loaded"])

                # 2. Stage + promote verified report + queue task + audit memory
                stg_proc = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "memory_gateway.py"),
                        "staging-dir",
                        "--homunculus-root",
                        str(fw),
                        "--memory-root",
                        str(mem_dir),
                        "--addon",
                        "rf-link-budget",
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                stg_dir = Path(json.loads(stg_proc.stdout)["staging_dir"])
                draft_md = stg_dir / "rf_summary.md"
                draft_md.write_text(
                    "# RF Link Budget Note\n\nVerified SMA-50-Ohm connector with 1.2 dB cable loss.\n",
                    encoding="utf-8",
                )
                prm_proc = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "memory_gateway.py"),
                        "promote-doc",
                        "--homunculus-root",
                        str(fw),
                        "--memory-root",
                        str(mem_dir),
                        "--project",
                        "RF_Array",
                        "--doc",
                        str(draft_md),
                        "--target",
                        "project-extension",
                        "--name",
                        "RF_Link_Budget",
                        "--sources",
                        str(repo_dir / "BOM.md"),
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                prm_data = json.loads(prm_proc.stdout)
                self.assertEqual(prm_data["status"], "PASS")
                self.assertTrue(prm_data["vrf_receipt"].startswith("VRF-"))

                q_proc = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "memory_gateway.py"),
                        "queue-task",
                        "--homunculus-root",
                        str(fw),
                        "--memory-root",
                        str(mem_dir),
                        "--project",
                        "RF_Array",
                        "--task",
                        "Measure return loss across SMA-50-Ohm bulkhead",
                        "--json",
                    ],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                self.assertEqual(json.loads(q_proc.stdout)["status"], "PASS")
                self.assertEqual(sync_memory.audit_memory(mem_dir)["violation_count"], 0)
                self.assertEqual(homunculus_paths.verify_kernel_seal(fw)["status"], "PASS")
            finally:
                _unlock_tree_for_cleanup(fw)



class TestV031Ring0TeachMeAndTurnkeyUpgrades(unittest.TestCase):
    """Verifies R0-TM-01 through R0-TM-10 (remote turnkeys, protect_builtin_ring1, exponent-vector CALC, D7-A, R0-TM-07/08/09)."""

    def test_r0_tm_04_and_03_burn_on_use_turnkeys_and_protect_builtin_ring1(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_v031_tk_") as tmp:
            t_root = Path(tmp)
            cfg_dir = t_root / "sudo_cfg"
            fw = t_root / "Homunculus"
            shutil.copytree(
                REPO_ROOT,
                fw,
                ignore=shutil.ignore_patterns(".git", "__pycache__", ".cache", "*.pyc"),
            )
            env = dict(os.environ)
            env["HOMUNCULUS_SUDO_CONFIG_DIR"] = str(cfg_dir)
            env.pop("HOMUNCULUS_SANDBOX_ACTIVE", None)
            env.pop("HOMUNCULUS_FORCE_NONTTY", None)

            try:
                # 1. R0-TM-04 FIRST: Enroll 3 single-use turnkeys (and test PBKDF2 fallback too)
                tk_proc = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(fw),
                        "--enroll-remote-turnkeys",
                        "3",
                        "--turnkey-ttl-minutes",
                        "30",
                        "--json",
                    ],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                tk_data = json.loads(tk_proc.stdout)
                self.assertEqual(tk_data["status"], "TURNKEYS_ENROLLED")
                codes = tk_data["plaintext_codes"]
                self.assertEqual(len(codes), 3)
                store_p = Path(tk_data["store_file"])
                self.assertEqual(store_p.stat().st_mode & 0o777, 0o600)
                self.assertNotIn(codes[0], store_p.read_text(encoding="utf-8"))

                # 2. Seal clone + enable tty_turnkey WITH protect_builtin_ring1 (R0-TM-03 AFTER R0-TM-04)
                subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(fw),
                        "--sudo-seal",
                        "--reason",
                        "Initial v0.3.1 test seal",
                    ],
                    env=env,
                    check=True,
                    capture_output=True,
                )
                subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(fw),
                        "--set-sudo-policy",
                        "tty_turnkey",
                        "--protect-builtin-ring1",
                        "--enforced-roots",
                        str(fw),
                    ],
                    env=env,
                    check=True,
                    capture_output=True,
                )

                # 3. Built-in Ring-1 unlock WITHOUT turnkey must fail closed; custom skill unlock succeeds!
                custom_sk = fw / "skills" / "custom-user-probe"
                custom_sk.mkdir(parents=True)
                (custom_sk / "SKILL.md").write_text("---\nname: custom-user-probe\ndescription: probe\n---\n", encoding="utf-8")
                (custom_sk / "SKILL.md").chmod(0o444)

                blocked_r1 = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(fw),
                        "--unlock-scope",
                        "teach-me",
                    ],
                    env=env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(blocked_r1.returncode, 0)
                self.assertIn("HUMAN_TERMINAL_REQUIRED", blocked_r1.stderr)

                ok_custom = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(fw),
                        "--unlock-scope",
                        "custom-user-probe",
                    ],
                    env=env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(ok_custom.returncode, 0, ok_custom.stderr)
                subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(fw),
                        "--lock-scope",
                        "custom-user-probe",
                    ],
                    env=env,
                    check=True,
                    capture_output=True,
                )

                # 4. Redeem TK-01 for Ring-0 unlock -> succeeds ONCE; replay of TK-01 MUST FAIL CLOSED!
                ok_tk1 = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(fw),
                        "--sudo-unlock",
                        "--files",
                        "scripts/script_contracts.json",
                        "--reason",
                        "Remote turnkey test lease",
                        "--remote-turnkey",
                        codes[0],
                    ],
                    env=env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(ok_tk1.returncode, 0, ok_tk1.stderr)

                replay_tk1 = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(fw),
                        "--sudo-seal",
                        "--reason",
                        "Replay attempt",
                        "--remote-turnkey",
                        codes[0],
                    ],
                    env=env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(replay_tk1.returncode, 0)
                self.assertIn("REMOTE_TURNKEY_INVALID_OR_SPENT", replay_tk1.stderr)

                # Sandbox block on TK-02 must fail closed WITHOUT burning TK-02
                sbx_env = dict(env, HOMUNCULUS_SANDBOX_ACTIVE="1")
                sbx_try = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(fw),
                        "--sudo-seal",
                        "--reason",
                        "Sandbox attempt",
                        "--remote-turnkey",
                        codes[1],
                    ],
                    env=sbx_env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(sbx_try.returncode, 0)
                self.assertIn("SANDBOX_TURNKEY_BLOCKED", sbx_try.stderr)

                # Redeem TK-02 outside sandbox to seal -> succeeds!
                seal_tk2 = subprocess.run(
                    [
                        sys.executable,
                        str(fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(fw),
                        "--sudo-seal",
                        "--reason",
                        "Authorized remote seal",
                        "--remote-turnkey",
                        codes[1],
                    ],
                    env=env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(seal_tk2.returncode, 0, seal_tk2.stderr)
            finally:
                _unlock_tree_for_cleanup(fw)
                _unlock_tree_for_cleanup(cfg_dir)

    def test_r0_tm_06_02_01_07_08_09_calc_vectors_ext_ref_and_memory_Fabric(self) -> None:
        vc_script = REPO_ROOT / "skills" / "claim-verification" / "scripts" / "verify_claims.py"
        with tempfile.TemporaryDirectory(prefix="hom_v031_gates_") as tmp:
            tdir = Path(tmp)
            src = tdir / "manifold_spec.md"
            src.write_text(
                "---\nproject: Vortex_Manifold\nentity: Org_Alpha\n---\n"
                "# Manifold Spec\n"
                "- `manifold_bore_mm`: 4 mm\n"
                "- Candidate bore: 2 mm\n"
                "- Inlet pressure: 6 bar\n"
                "- Flow velocity: 12 m/s\n"
                "\n## Open [TBD] & Risks\n"
                "- Burst margin: `[TBD: burst_pressure_test]`\n",
                encoding="utf-8",
            )

            # 1. R0-TM-06: T3 bug `(4 mm) ** 4 = 256 mm` MUST FAIL CLOSED with CALC_DIMENSIONAL_MISMATCH!
            bad_pow = tdir / "bad_pow.md"
            bad_pow.write_text("# Draft\n- Conductance: [CALC: (4 mm) ** 4 = 256 mm].\n", encoding="utf-8")
            p_bad_pow = subprocess.run(
                [sys.executable, str(vc_script), "--target", str(bad_pow), "--sources", str(src), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(p_bad_pow.returncode, 0)
            self.assertIn("CALC_DIMENSIONAL_MISMATCH", p_bad_pow.stdout)

            # 2. R0-TM-06 + R0-TM-02: `(4 mm) ** 2 = 16 mm2`, `(4 mm / 2 mm) ** 4 = 16`, `12 m/s`,
            #    and study-brief `[EXTERNAL SCIENCE] ... [EXTERNAL-REF: NIST-JT-01]` with `0.25 K/bar * 6 bar = 1.5 K` MUST PASS!
            good_brief = tdir / "good_study_brief.md"
            good_brief.write_text(
                "---\n"
                "type: study-brief\n"
                "status: UNPROMOTED_STUDY_BRIEF\n"
                "project: Vortex_Manifold\n"
                "entity: Org_Alpha\n"
                "external_references: ['NIST-JT-01']\n"
                "---\n"
                "# Study\n"
                "- Area check: [CALC: (4 mm) ** 2 = 16 mm2] at 12 m/s (`8k` token safe).\n"
                "- Hagen-Poiseuille ratio: [CALC: (4 mm / 2 mm) ** 4 = 16].\n"
                "- [EXTERNAL SCIENCE] Joule-Thomson cooling: [CALC: 0.25 K/bar * 6 bar = 1.5 K] [EXTERNAL-REF: NIST-JT-01].\n",
                encoding="utf-8",
            )
            p_good_sb = subprocess.run(
                [sys.executable, str(vc_script), "--target", str(good_brief), "--sources", str(src), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(p_good_sb.returncode, 0, p_good_sb.stdout + p_good_sb.stderr)
            sb_rep = json.loads(p_good_sb.stdout)
            self.assertEqual(sb_rep["provenance_warning_count"], 0, sb_rep["provenance_warnings"])

            # Non-study-brief trying to use `[EXTERNAL-REF: NIST-JT-01]` MUST STILL FAIL CLOSED (`AUD-19`)!
            non_sb = tdir / "README_smuggle.md"
            non_sb.write_text(
                "---\nexternal_references: ['NIST-JT-01']\n---\n"
                "# README\n"
                "- [EXTERNAL SCIENCE] Cooling: 0.25 K/bar [EXTERNAL-REF: NIST-JT-01].\n",
                encoding="utf-8",
            )
            p_non_sb = subprocess.run(
                [sys.executable, str(vc_script), "--target", str(non_sb), "--sources", str(src)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(p_non_sb.returncode, 0)

            # Upstream FALSE_TBD_KNOWN_IN_SOURCE on study-brief claiming [TBD: manifold_bore_mm]
            false_tbd_sb = tdir / "false_tbd_sb.md"
            false_tbd_sb.write_text(
                "---\ntype: study-brief\nstatus: UNPROMOTED_STUDY_BRIEF\n---\n"
                "# Study\n- Bore: `[TBD: manifold_bore_mm]`.\n",
                encoding="utf-8",
            )
            p_ftbd = subprocess.run(
                [sys.executable, str(vc_script), "--target", str(false_tbd_sb), "--sources", str(src), "--json"],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(p_ftbd.returncode, 0)
            self.assertIn("FALSE_TBD_KNOWN_IN_SOURCE", p_ftbd.stdout)

            # 3. R0-TM-01, R0-TM-07, R0-TM-08, R0-TM-09 on multi-entity vault
            mem_dir = tdir / "memory"
            sync_memory.init_memory_root(mem_dir, mode="headless", default_entity="Org_Alpha")
            r_alpha = tdir / "Vortex_Air"
            r_beta = tdir / "Helix_Air"
            r_alpha.mkdir()
            r_beta.mkdir()
            (r_alpha / "BOM.md").write_text("# BOM\n- Bore: 4 mm\n", encoding="utf-8")
            (r_beta / "BOM.md").write_text("# BOM\n- Bore: 6 mm\n", encoding="utf-8")
            sync_memory.init_project(mem_dir, "Vortex_Air", r_alpha, project_type="hardware", entity="Org_Alpha")
            sync_memory.init_project(mem_dir, "Helix_Air", r_beta, project_type="hardware", entity="Org_Beta")

            # R0-TM-01: Unique >=5-char leading segment `Vortex` binds to `Vortex_Air`, while trailing `Air` raises AMBIGUOUS_PROJECT_CANDIDATES!
            v_pack = memory_gateway.get_context_pack(project="Vortex", memory_root=mem_dir, homunculus_root=REPO_ROOT)
            self.assertEqual(v_pack["project"], "Vortex_Air")
            with self.assertRaises(memory_gateway.MemoryGatewayError) as amb_proj:
                memory_gateway.get_context_pack(project="Air", memory_root=mem_dir, homunculus_root=REPO_ROOT)
            self.assertEqual(amb_proj.exception.code, "AMBIGUOUS_PROJECT_CANDIDATES")

            # R0-TM-01 + R0-TM-09: Multi-entity General query without --entity raises AMBIGUOUS_ENTITY & writes 0 Default_Entity fabric!
            with self.assertRaises(memory_gateway.MemoryGatewayError) as amb_ent:
                memory_gateway.get_context_pack(project="general", memory_root=mem_dir, homunculus_root=REPO_ROOT)
            self.assertEqual(amb_ent.exception.code, "AMBIGUOUS_ENTITY")
            self.assertFalse((mem_dir / ".cache" / "Default_Entity_context_fabric.json").exists())

            # R0-TM-08: `depth="deep"` context-pack leaves `hit_telemetry.json` untouched (`record_telemetry=False`)
            ll_r = memory_gateway.record_lesson(
                "Vortex_Air",
                symptom="Tube kinked under bend radius.",
                root_cause="Unverified routing clearance.",
                guardrail="Check CAD envelope before cutting tube.",
                files=["BOM.md"],
                memory_root=mem_dir,
                homunculus_root=REPO_ROOT,
            )
            hit_file = mem_dir / ".cache" / "hit_telemetry.json"
            before_bytes = hit_file.read_bytes() if hit_file.exists() else None
            deep_pack = memory_gateway.get_context_pack(
                project="Vortex_Air",
                intent="Tube kinked bend radius routing",
                depth="deep",
                memory_root=mem_dir,
                homunculus_root=REPO_ROOT,
            )
            self.assertEqual(deep_pack["status"], "PASS")
            after_bytes = hit_file.read_bytes() if hit_file.exists() else None
            self.assertEqual(before_bytes, after_bytes)
            self.assertTrue(any(m["id"] == ll_r["lesson_id"] for m in deep_pack["guardrails"]["matches"]))

            # R0-TM-07: Extensions indexing strips FIRST-PRINCIPLES-THEORY and [EXTERNAL SCIENCE] lines
            ext_p = mem_dir / "Projects" / "Vortex_Air" / "Extensions"
            ext_p.mkdir(parents=True, exist_ok=True)
            (ext_p / "Vortex_Air_Thermo.md").write_text(
                "---\n"
                "project: Vortex_Air\n"
                "entity: Org_Alpha\n"
                "addon_id: teach-me\n"
                "authoritative: false\n"
                "external_references: ['NIST-01']\n"
                "---\n\n"
                "<!-- FIRST-PRINCIPLES-THEORY:START -->\n"
                "Unverified_Theory_Token_Zeta_991 in theory block.\n"
                "<!-- FIRST-PRINCIPLES-THEORY:END -->\n"
                "- [EXTERNAL SCIENCE] External_Web_Constant_Omega_772 [EXTERNAL-REF: NIST-01].\n"
                "- [VERIFIED FACT] Verified_Local_Anchor_Bore_4mm.\n",
                encoding="utf-8",
            )
            fab_rebuilt = sync_memory.load_entity_context_fabric(mem_dir, "Org_Alpha", force_rebuild=True)
            ext_entry = fab_rebuilt["projects"]["Vortex_Air"]["extensions"][0]
            self.assertEqual(ext_entry["epistemic_tag"], "EXTERNAL")
            self.assertNotIn("zeta", ext_entry["bm25_tf"])
            self.assertNotIn("omega", ext_entry["bm25_tf"])
            self.assertIn("verifiedlocalanchorbore4mm", ext_entry["bm25_tf"])

    def test_v032_d2a_external_promotion_explicit_fields_and_governance_turnkeys(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_v032_") as tmp:
            tdir = Path(tmp)
            fw = tdir / "fw"
            shutil.copytree(
                REPO_ROOT,
                fw,
                ignore=shutil.ignore_patterns(".git", "__pycache__", ".cache", "*.pyc"),
            )
            cfg_dir = tdir / "sudo_cfg"
            env = dict(os.environ)
            env["HOMUNCULUS_ROOT"] = str(fw)
            env["HOMUNCULUS_SUDO_CONFIG_DIR"] = str(cfg_dir)
            env.pop("HOMUNCULUS_SANDBOX_ACTIVE", None)
            env.pop("HOMUNCULUS_FORCE_NONTTY", None)
            env["HOMUNCULUS_SUDO_POLICY"] = "scoped_lease"
            p_tk = subprocess.run(
                [sys.executable, str(fw / "scripts" / "homunculus_paths.py"), "--homunculus-root", str(fw), "--enroll-remote-turnkeys", "3", "--json"],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(p_tk.returncode, 0, p_tk.stdout + p_tk.stderr)
            codes = json.loads(p_tk.stdout)["plaintext_codes"]

            subprocess.run(
                [sys.executable, str(fw / "scripts" / "homunculus_paths.py"), "--homunculus-root", str(fw), "--sudo-seal", "--reason", "initial test seal"],
                env=dict(env, HOMUNCULUS_SIMULATE_TTY_FOR_TMP_TEST="1"),
                check=True,
                capture_output=True,
            )
            mem_dir = tdir / "memory"
            repo = tdir / "Scoped_Repo"
            (repo / "skills" / "teach-me" / "scripts").mkdir(parents=True)
            (repo / "scripts").mkdir(parents=True)
            (repo / "skills" / "teach-me" / "scripts" / "teach_brief.py").write_text("def run():\n    pass\n", encoding="utf-8")
            (repo / "scripts" / "app.py").write_text("def main():\n    pass\n", encoding="utf-8")
            bom = repo / "BOM.md"
            bom.write_text("# BOM\n- Bore: 4 mm\n- Heater power: 48 W\n", encoding="utf-8")

            sync_memory.init_memory_root(mem_dir, mode="headless", default_entity="Org_Alpha")
            sync_memory.init_project(mem_dir, "Scoped_App", repo, project_type="software", entity="Org_Alpha")

            # 1. D-1A scope isolation via memory_gateway.get_context_pack
            l_sc = memory_gateway.record_lesson(
                "Scoped_App",
                symptom="Study brief writer escaped brief directory boundary.",
                root_cause="Relative path validation skipped staging checks.",
                guardrail="Attest brief paths inside staging root.",
                files=["skills/teach-me/scripts/teach_brief.py"],
                scope="skill:teach-me",
                memory_root=mem_dir,
                homunculus_root=fw,
            )
            pack_hidden = memory_gateway.get_context_pack(
                project="Scoped_App",
                intent="study brief writer directory boundary",
                files=["scripts/app.py"],
                memory_root=mem_dir,
                homunculus_root=fw,
            )
            self.assertEqual(pack_hidden["guardrails"]["scope_suppressed_count"], 1)
            self.assertIn(l_sc["lesson_id"], pack_hidden["guardrails"]["scope_suppressed_ids"])
            pack_shown = memory_gateway.get_context_pack(
                project="Scoped_App",
                intent="study brief writer directory boundary",
                scope="skill:teach-me",
                memory_root=mem_dir,
                homunculus_root=fw,
            )
            self.assertEqual(pack_shown["guardrails"]["scope_suppressed_count"], 0)
            self.assertTrue(any(m["id"] == l_sc["lesson_id"] for m in pack_shown["guardrails"]["matches"]))

            # 2. D-2A external extension firewall + explicit fields gate on lessons-learned / playbook
            ext_doc = tdir / "external_note.md"
            ext_doc.write_text(
                "---\n"
                "title: External Heating Study\n"
                "entity: Org_Alpha\n"
                "external_references: ['HANDBOOK-A']\n"
                "---\n"
                "# External Study\n"
                "- Heater power: 48 W (`BOM.md#L3-L3`).\n"
                "- [EXTERNAL SCIENCE] Reference baseline [EXTERNAL-REF: HANDBOOK-A].\n",
                encoding="utf-8",
            )
            prom_ext = memory_gateway.promote_document(
                ext_doc,
                target_surface="project-extension",
                project="Scoped_App",
                sources=[bom],
                name="ext_heat",
                memory_root=mem_dir,
                homunculus_root=fw,
            )
            self.assertFalse(prom_ext["authoritative"])
            dest_p = Path(prom_ext["destination"])
            dest_txt = dest_p.read_text(encoding="utf-8")
            self.assertTrue('authoritative: "false"' in dest_txt or "authoritative: false" in dest_txt, dest_txt)
            self.assertIn("EXTERNAL", dest_txt)
            fab = sync_memory.load_entity_context_fabric(mem_dir, "Org_Alpha", force_rebuild=True)
            self.assertFalse(any("ext_heat" in s for s in fab["projects"]["Scoped_App"]["envelope"]["authoritative_sources"]))
            self.assertEqual(fab["projects"]["Scoped_App"]["extensions"][0]["epistemic_tag"], "EXTERNAL")

            # Tampering authoritative -> true on external extension triggers EXTERNAL_EXTENSION_MARKED_AUTHORITATIVE
            tampered_txt = dest_txt.replace('authoritative: "false"', 'authoritative: "true"').replace("authoritative: false", "authoritative: true")
            dest_p.write_text(tampered_txt, encoding="utf-8")
            aud_ext = sync_memory.audit_memory(mem_dir)
            self.assertIn("EXTERNAL_EXTENSION_MARKED_AUTHORITATIVE", {v["code"] for v in aud_ext["violations"]})
            dest_p.write_text(dest_txt, encoding="utf-8")

            with self.assertRaises(memory_gateway.MemoryGatewayError) as exc_ll:
                memory_gateway.promote_document(
                    ext_doc,
                    target_surface="lessons-learned",
                    project="Scoped_App",
                    sources=[bom],
                    files=["BOM.md"],
                    memory_root=mem_dir,
                    homunculus_root=fw,
                )
            self.assertEqual(exc_ll.exception.code, "EXPLICIT_LESSON_FIELDS_REQUIRED")
            with self.assertRaises(memory_gateway.MemoryGatewayError) as exc_pb:
                memory_gateway.promote_document(
                    ext_doc,
                    target_surface="playbook",
                    project="Scoped_App",
                    sources=[bom],
                    files=["BOM.md"],
                    memory_root=mem_dir,
                    homunculus_root=fw,
                )
            self.assertEqual(exc_pb.exception.code, "EXPLICIT_PLAYBOOK_FIELDS_REQUIRED")

            # 3. Governance tty_turnkey + remote turnkey + <=2 reserve warning on isolated cloned fw
            subprocess.run(
                [sys.executable, str(fw / "scripts" / "homunculus_paths.py"), "--homunculus-root", str(fw), "--set-sudo-policy", "tty_turnkey", "--enforced-roots", str(fw), str(mem_dir)],
                env=dict(env, HOMUNCULUS_SIMULATE_TTY_FOR_TMP_TEST="1"),
                check=True,
                capture_output=True,
            )
            sync_memory_fw = fw / "skills" / "project-memory" / "scripts" / "sync_memory.py"
            env_tty_nontty = dict(env, HOMUNCULUS_SUDO_POLICY="tty_turnkey", HOMUNCULUS_FORCE_NONTTY="1")
            for sub_args in (
                ["--unlock-memory-rules"],
                ["--seal-governance", "--user-confirmed", "--reason", "Test seal"],
                ["--project", "Scoped_App", "--set-tier", l_sc["lesson_id"], "TIER0", "--user-confirmed"],
            ):
                p_blk = subprocess.run(
                    [sys.executable, str(sync_memory_fw), "--memory-root", str(mem_dir), *sub_args, "--json"],
                    capture_output=True,
                    text=True,
                    env=env_tty_nontty,
                )
                self.assertNotEqual(p_blk.returncode, 0, sub_args)
                self.assertIn("HUMAN_TERMINAL_REQUIRED", p_blk.stdout + p_blk.stderr)

            env_tty = dict(env, HOMUNCULUS_SUDO_POLICY="tty_turnkey")
            p_unlk = subprocess.run(
                [sys.executable, str(sync_memory_fw), "--memory-root", str(mem_dir), "--unlock-memory-rules", "--remote-turnkey", codes[0], "--json"],
                capture_output=True,
                text=True,
                env=env_tty,
            )
            self.assertEqual(p_unlk.returncode, 0, p_unlk.stdout + p_unlk.stderr)
            self.assertIn("SUDO_TURNKEY_LOW_RESERVE", p_unlk.stderr)
            p_seal = subprocess.run(
                [sys.executable, str(sync_memory_fw), "--memory-root", str(mem_dir), "--seal-governance", "--user-confirmed", "--reason", "Turnkey seal", "--remote-turnkey", codes[1], "--json"],
                capture_output=True,
                text=True,
                env=env_tty,
            )
            self.assertEqual(p_seal.returncode, 0, p_seal.stdout + p_seal.stderr)

    def test_v034_c1_openssh_seal_signatures_and_scoped_tier2_pulse(self) -> None:
        """
        Wave 3 (C1): Verify opt-in OpenSSH `ssh-keygen -Y` seal & lease signatures (`local_config` & `inline`),
        public-key-only `ssh-agent` signing, anti-self-forgery rejection, `seal_signing=off` zero-dep bypass,
        and section-aware scoped `TIER2` accounting in `--telemetry-pulse`.
        """
        import hashlib
        import importlib.util
        import time

        self.assertIsNotNone(shutil.which("ssh-keygen"), "OpenSSH ssh-keygen required for C1 tests")
        self.assertIsNotNone(shutil.which("ssh-agent"), "OpenSSH ssh-agent required for C1 tests")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home_dir = tmp_path / "home"
            home_dir.mkdir(parents=True, exist_ok=True)
            k1_priv = tmp_path / "id_ed25519_signer"
            k1_pub = tmp_path / "id_ed25519_signer.pub"
            k2_priv = tmp_path / "id_ed25519_wrong"
            k2_pub = tmp_path / "id_ed25519_wrong.pub"

            subprocess.run(
                ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "secret-test-comment@host", "-f", str(k1_priv)],
                check=True,
            )
            subprocess.run(
                ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "wrong-signer@host", "-f", str(k2_priv)],
                check=True,
            )

            agent_sock = tmp_path / "agent.sock"
            agent_env = {
                **os.environ,
                "HOME": str(home_dir),
                "HOMUNCULUS_SUDO_CONFIG_DIR": str(home_dir / ".config" / "homunculus"),
                "SSH_AUTH_SOCK": str(agent_sock),
            }
            agent_proc = subprocess.Popen(
                ["ssh-agent", "-D", "-a", str(agent_sock)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=agent_env,
            )
            try:
                deadline = time.monotonic() + 3.0
                while not agent_sock.exists() and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertTrue(agent_sock.exists(), "Temporary ssh-agent socket failed to bind")

                subprocess.run(["ssh-add", str(k1_priv)], check=True, env=agent_env, capture_output=True, text=True)
                # Delete private key from disk immediately to prove public-key-only ssh-agent signing
                k1_priv.unlink()

                fw = _clone_framework_git_tree(tmp_path / "fw")
                try:
                    fw_paths = fw / "scripts" / "homunculus_paths.py"
                    fw_sync_mem = fw / "skills" / "project-memory" / "scripts" / "sync_memory.py"
                    fw_hygiene = fw / "skills" / "skill-architect" / "scripts" / "audit_skill_hygiene.py"
                    mem_dir = tmp_path / "mem"

                    def _run(cmd: list[str], extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
                        env = dict(agent_env)
                        if extra_env:
                            env.update(extra_env)
                        return subprocess.run(cmd, capture_output=True, text=True, env=env)

                    # Bootstrap isolated memory root + Demo project + initial LL-001 lesson
                    self.assertEqual(
                        _run([sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir), "--init-memory", "--mode", "headless"]).returncode,
                        0,
                    )
                    self.assertEqual(
                        _run([sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir), "--init-project", "Demo", "--entity", "TestEntity", "--compartment", "private"]).returncode,
                        0,
                    )
                    p_add = _run([
                        sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir),
                        "--project", "Demo", "--add-lesson",
                        "--anchor", "Projects/Demo/Demo.md",
                        "--symptom", "Unsigned seal drift",
                        "--root-cause", "No SSH attestation",
                        "--guardrail", "Require OpenSSH SSHSIG when enabled",
                        "--tier", "TIER2", "--json",
                    ])
                    self.assertEqual(p_add.returncode, 0, p_add.stdout + p_add.stderr)
                    add_payload = json.loads(p_add.stdout)
                    self.assertEqual(add_payload["add_lesson"]["status"], "PASS", p_add.stdout)
                    target_lid = add_payload["add_lesson"]["lesson_id"]
                    self.assertEqual(
                        _run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--set-sudo-policy", "scoped_lease", "--seal-signing", "off", "--json"]).returncode,
                        0,
                    )
                    self.assertEqual(
                        _run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--sudo-seal", "--reason", "Initial baseline seal", "--json"]).returncode,
                        0,
                    )
                    self.assertEqual(
                        _run([sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir), "--seal-governance", "--user-confirmed", "--reason", "Initial gov seal", "--json"]).returncode,
                        0,
                    )

                    # 1. Private key refusal on enrollment (unpaired non-.pub path AND private key material in .pub)
                    priv_no_pub = tmp_path / "orphan_priv_key"
                    shutil.copy2(k2_priv, priv_no_pub)
                    p_priv_nopub = _run([
                        sys.executable, str(fw_paths), "--homunculus-root", str(fw),
                        "--enroll-seal-signer", "--signing-key", str(priv_no_pub),
                        "--seal-signing", "required", "--signature-storage", "local_config", "--json",
                    ])
                    self.assertNotEqual(p_priv_nopub.returncode, 0, p_priv_nopub.stdout + p_priv_nopub.stderr)

                    priv_disguised_pub = tmp_path / "disguised.pub"
                    shutil.copy2(k2_priv, priv_disguised_pub)
                    p_priv_disguised = _run([
                        sys.executable, str(fw_paths), "--homunculus-root", str(fw),
                        "--enroll-seal-signer", "--signing-key", str(priv_disguised_pub),
                        "--seal-signing", "required", "--signature-storage", "local_config", "--json",
                    ])
                    self.assertNotEqual(p_priv_disguised.returncode, 0, p_priv_disguised.stdout + p_priv_disguised.stderr)
                    self.assertIn("PRIVATE_KEY_READ_FORBIDDEN", p_priv_disguised.stdout + p_priv_disguised.stderr)

                    # 2. Enroll k1.pub (with private key already unlinked!) -> local_config + 0444 allowed_signers w/o key comment
                    p_enr = _run([
                        sys.executable, str(fw_paths), "--homunculus-root", str(fw),
                        "--memory-root", str(mem_dir), "--enroll-seal-signer",
                        "--signing-key", str(k1_pub), "--seal-signing", "required",
                        "--signature-storage", "local_config", "--json",
                    ])
                    self.assertEqual(p_enr.returncode, 0, p_enr.stdout + p_enr.stderr)
                    enr_data = json.loads(p_enr.stdout)
                    self.assertEqual(len(enr_data["signed_existing_seals"]), 2)
                    as_path = Path(enr_data["allowed_signers_path"])
                    self.assertEqual(as_path.stat().st_mode & 0o777, 0o444)
                    self.assertNotIn("secret-test-comment@host", as_path.read_text(encoding="utf-8"))

                    # Verify local_config kernel + governance seals contain NO inline ssh_signature and pass verification
                    k_seal_path = fw / "scripts" / "kernel_seal.json"
                    g_seal_path = mem_dir / "Directory" / "governance_seal.json"
                    self.assertNotIn("ssh_signature", json.loads(k_seal_path.read_text(encoding="utf-8")))
                    self.assertNotIn("ssh_signature", json.loads(g_seal_path.read_text(encoding="utf-8")))
                    self.assertEqual(_run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--verify-seal", "--json"]).returncode, 0)
                    self.assertEqual(_run([sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir), "--audit", "--json"]).returncode, 0)

                    # 3a. Promote target_lid -> TIER0 in local_config mode (auto re-signs governance_seal.json)
                    p_tier0 = _run([
                        sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir),
                        "--project", "Demo", "--set-tier", target_lid, "TIER0",
                        "--user-confirmed", "--reason", "Promote under SSH local_config", "--json",
                    ])
                    self.assertEqual(p_tier0.returncode, 0, p_tier0.stdout + p_tier0.stderr)
                    self.assertEqual(_run([sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir), "--audit", "--json"]).returncode, 0)

                    # 3b. Switch to inline mode, re-seal kernel & memory governance, and demote target_lid -> TIER2
                    p_enr_in = _run([
                        sys.executable, str(fw_paths), "--homunculus-root", str(fw),
                        "--memory-root", str(mem_dir), "--enroll-seal-signer",
                        "--signing-key", str(k1_pub), "--seal-signing", "required",
                        "--signature-storage", "inline", "--json",
                    ])
                    self.assertEqual(p_enr_in.returncode, 0, p_enr_in.stdout + p_enr_in.stderr)
                    self.assertEqual(
                        _run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--sudo-seal", "--reason", "Inline seal check", "--json"]).returncode,
                        0,
                    )
                    self.assertEqual(
                        _run([sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir), "--seal-governance", "--user-confirmed", "--reason", "Inline gov seal", "--json"]).returncode,
                        0,
                    )
                    self.assertIn("-----BEGIN SSH SIGNATURE-----", json.loads(k_seal_path.read_text(encoding="utf-8")).get("ssh_signature", ""))
                    self.assertIn("-----BEGIN SSH SIGNATURE-----", json.loads(g_seal_path.read_text(encoding="utf-8")).get("ssh_signature", ""))
                    self.assertEqual(_run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--verify-seal", "--json"]).returncode, 0)
                    p_tier2 = _run([
                        sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir),
                        "--project", "Demo", "--set-tier", target_lid, "TIER2",
                        "--user-confirmed", "--reason", "Demote under inline SSH", "--json",
                    ])
                    self.assertEqual(p_tier2.returncode, 0, p_tier2.stdout + p_tier2.stderr)
                    self.assertIn("-----BEGIN SSH SIGNATURE-----", json.loads(g_seal_path.read_text(encoding="utf-8")).get("ssh_signature", ""))
                    self.assertEqual(_run([sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir), "--audit", "--json"]).returncode, 0)

                    # Load helper utilities from cloned framework via unique spec name
                    hp_spec = importlib.util.spec_from_file_location("v034_cow_hp", str(fw_paths))
                    assert hp_spec and hp_spec.loader
                    cow_hp = importlib.util.module_from_spec(hp_spec)
                    hp_spec.loader.exec_module(cow_hp)

                    # 4a. Same-UID self-forgery: modify Ring-0 file + recompute entries + seal_digest WITHOUT SSH re-signing
                    target_r0 = fw / "rules" / "verifiable-accuracy.md"
                    orig_r0 = target_r0.read_bytes()
                    target_r0.chmod(0o644)
                    tampered_r0 = orig_r0 + b"\n<!-- same-uid-tamper -->\n"
                    target_r0.write_bytes(tampered_r0)
                    target_r0.chmod(0o444)
                    k_obj = json.loads(k_seal_path.read_text(encoding="utf-8"))
                    k_obj["entries"]["rules/verifiable-accuracy.md"] = {
                        "size": len(tampered_r0),
                        "sha256": hashlib.sha256(tampered_r0).hexdigest(),
                    }
                    k_obj["seal_digest"] = cow_hp._compute_kernel_seal_digest(k_obj["entries"])
                    k_seal_path.chmod(0o644)
                    k_seal_path.write_text(json.dumps(k_obj, indent=2) + "\n", encoding="utf-8")
                    k_seal_path.chmod(0o444)
                    p_forge_k = _run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--verify-seal", "--json"])
                    self.assertNotEqual(p_forge_k.returncode, 0)
                    self.assertIn("SSH seal signature", p_forge_k.stdout + p_forge_k.stderr)
                    target_r0.chmod(0o644)
                    target_r0.write_bytes(orig_r0)
                    self.assertEqual(
                        _run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--sudo-seal", "--reason", "Restore clean kernel", "--json"]).returncode,
                        0,
                    )

                    # 4b. Same-UID self-forgery on governance_seal.json: modify Decision_Profile.md + recompute seal_root_sha256
                    dp_path = mem_dir / "Profile" / "Decision_Profile.md"
                    orig_dp = dp_path.read_bytes()
                    tampered_dp = orig_dp + b"\n- Unauthorized forged profile rule.\n"
                    dp_path.chmod(0o644)
                    dp_path.write_bytes(tampered_dp)
                    dp_path.chmod(0o444)
                    recompute_gov = (
                        "import json, hashlib, sys; "
                        "sys.path.insert(0, sys.argv[1]); "
                        "import sync_memory as sm; "
                        "p = sys.argv[2]; g = json.loads(open(p).read()); "
                        "g['protected_files']['Profile/Decision_Profile.md'] = sys.argv[3]; "
                        "g['seal_root_sha256'] = sm._compute_seal_root_digest(g['protected_files'], g['project_invariants'], g['latest_audit_entry_sha256'], retired_tier5_hashes=g.get('retired_tier5_hashes')); "
                        "open(p, 'w').write(json.dumps(g, indent=2, sort_keys=True) + '\\n')"
                    )
                    g_seal_path.chmod(0o644)
                    subprocess.run(
                        [sys.executable, "-c", recompute_gov, str(fw_sync_mem.parent), str(g_seal_path), hashlib.sha256(tampered_dp).hexdigest()],
                        check=True,
                    )
                    g_seal_path.chmod(0o444)
                    p_forge_g = _run([sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir), "--audit", "--json"])
                    self.assertNotEqual(p_forge_g.returncode, 0)
                    self.assertIn("SSH seal signature", p_forge_g.stdout + p_forge_g.stderr)
                    dp_path.chmod(0o644)
                    dp_path.write_bytes(orig_dp)
                    self.assertEqual(
                        _run([sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir), "--seal-governance", "--user-confirmed", "--reason", "Restore clean gov", "--json"]).returncode,
                        0,
                    )

                    # 5a. Signed sudo_lease.json passes, while forged/unsigned .cache/sudo_lease.json is rejected
                    self.assertEqual(
                        _run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--sudo-unlock", "--files", "rules/verifiable-accuracy.md", "--reason", "Valid signed lease", "--json"]).returncode,
                        0,
                    )
                    lease_path = fw / ".cache" / "sudo_lease.json"
                    lease_obj = json.loads(lease_path.read_text(encoding="utf-8"))
                    self.assertIn("-----BEGIN SSH SIGNATURE-----", lease_obj.get("ssh_signature", ""))
                    self.assertEqual(_run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--verify-seal", "--json"]).returncode, 0)
                    lease_obj.pop("ssh_signature", None)
                    lease_path.write_text(json.dumps(lease_obj, indent=2) + "\n", encoding="utf-8")
                    p_bad_lease = _run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--verify-seal", "--json"])
                    self.assertNotEqual(p_bad_lease.returncode, 0)
                    self.assertIn("SSH lease signature", p_bad_lease.stdout + p_bad_lease.stderr)
                    self.assertEqual(
                        _run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--sudo-seal", "--reason", "Reseal after forged lease", "--json"]).returncode,
                        0,
                    )

                    # 5b/5c. Wrong namespace and wrong signer rejection on kernel_seal.json
                    k_clean = json.loads(k_seal_path.read_text(encoding="utf-8"))
                    canon_bytes = cow_hp.canonical_kernel_seal_signing_bytes(k_clean)
                    payload_file = tmp_path / "k_payload.bin"
                    payload_file.write_bytes(canon_bytes)
                    # Wrong namespace signed by authorized key via agent
                    p_wrong_ns = _run(["ssh-keygen", "-Y", "sign", "-f", str(k1_pub), "-n", "wrong.namespace.v1", str(payload_file)])
                    self.assertEqual(p_wrong_ns.returncode, 0, p_wrong_ns.stderr)
                    wrong_ns_sig = (tmp_path / "k_payload.bin.sig").read_text(encoding="utf-8")
                    (tmp_path / "k_payload.bin.sig").unlink()
                    k_bad = dict(k_clean, ssh_signature=wrong_ns_sig)
                    k_seal_path.chmod(0o644)
                    k_seal_path.write_text(json.dumps(k_bad, indent=2) + "\n", encoding="utf-8")
                    k_seal_path.chmod(0o444)
                    self.assertNotEqual(_run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--verify-seal", "--json"]).returncode, 0)

                    # Wrong signer (k2_priv) using correct namespace before unlinking k2_priv
                    subprocess.run(["ssh-keygen", "-Y", "sign", "-f", str(k2_priv), "-n", cow_hp.KERNEL_SEAL_SIGN_NAMESPACE, str(payload_file)], check=True, capture_output=True, text=True)
                    k2_priv.unlink()
                    wrong_key_sig = (tmp_path / "k_payload.bin.sig").read_text(encoding="utf-8")
                    k_bad_key = dict(k_clean, ssh_signature=wrong_key_sig)
                    k_seal_path.chmod(0o644)
                    k_seal_path.write_text(json.dumps(k_bad_key, indent=2) + "\n", encoding="utf-8")
                    k_seal_path.chmod(0o444)
                    self.assertNotEqual(_run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--verify-seal", "--json"]).returncode, 0)

                    # 6. Zero-dependency `seal_signing=off` succeeds even with ssh-keygen absent from PATH
                    pol_file = Path(enr_data["policy_file"])
                    if pol_file.exists():
                        pol_file.chmod(0o644)
                    self.assertEqual(
                        _run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--set-sudo-policy", "scoped_lease", "--seal-signing", "off", "--json"]).returncode,
                        0,
                    )
                    no_ssh_env = {"PATH": str(tmp_path / "empty_bin")}
                    (tmp_path / "empty_bin").mkdir(exist_ok=True)
                    self.assertEqual(_run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--sudo-seal", "--reason", "Off mode seal", "--json"], extra_env=no_ssh_env).returncode, 0)
                    self.assertEqual(_run([sys.executable, str(fw_paths), "--homunculus-root", str(fw), "--verify-seal", "--json"], extra_env=no_ssh_env).returncode, 0)
                    self.assertEqual(_run([sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir), "--seal-governance", "--user-confirmed", "--reason", "Off mode gov", "--json"], extra_env=no_ssh_env).returncode, 0)
                    self.assertEqual(_run([sys.executable, str(fw_sync_mem), "--memory-root", str(mem_dir), "--audit", "--json"], extra_env=no_ssh_env).returncode, 0)

                    # 7. Section-aware scoped TIER2 accounting in `--telemetry-pulse`
                    ll_demo = mem_dir / "Projects" / "Demo" / "Demo_Lessons_Learned.md"
                    ll_lines = [
                        "# Demo Lessons Learned",
                        "",
                        "### `LL-001` [TIER0] Core invariant",
                        "- **Rule:** Never break seal invariants.",
                    ]
                    for i in range(2, 7):
                        ll_lines.extend([f"### `LL-00{i}` [TIER2] Unscoped lesson {i}", f"- **Rule:** Unscoped rule {i}."])
                    for ws_i in (1, 2):
                        ll_lines.extend([
                            f"### `LL-WS-0{ws_i}` [TIER2] Scoped teach-me lesson {ws_i}",
                            "- **Scope:** `skill:teach-me`",
                            f"- **Rule:** Scoped rule {ws_i}.",
                        ])
                    ll_demo.write_text("\n".join(ll_lines) + "\n", encoding="utf-8")
                    p_pulse = _run([sys.executable, str(fw_hygiene), "--telemetry-pulse", "--memory-root", str(mem_dir), "--json"])
                    self.assertEqual(p_pulse.returncode, 0, p_pulse.stdout + p_pulse.stderr)
                    pulse_data = json.loads(p_pulse.stdout)
                    metrics = {m["id"]: m for m in pulse_data["metrics"]}
                    self.assertEqual(metrics["max_tier0_count"]["value"], 1)
                    self.assertEqual(metrics["max_tier2_count"]["value"], 5)
                    self.assertEqual(metrics["max_tier2_count"]["band"], "OK")
                    self.assertEqual(metrics["max_tier2_total_count"]["value"], 7)
                    self.assertEqual(metrics["max_tier2_total_count"]["band"], "OK")
                finally:
                    _unlock_tree_for_cleanup(fw)
                    _unlock_tree_for_cleanup(home_dir)
                    _unlock_tree_for_cleanup(mem_dir)
            finally:
                agent_proc.terminate()
                try:
                    agent_proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    agent_proc.kill()
                    agent_proc.wait()


class TestV035QuarantineAndTbdParity(unittest.TestCase):
    """Per-project Quarantine partition enforcement, gateway quarantine-note writer, and inert [TBD] parity."""

    def test_quarantine_envelope_gateway_and_audit(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_v035_quar_") as tmp:
            mem_root = Path(tmp) / "memory"
            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Alch_Org")
            repo_b = Path(tmp) / "Stage_Beta"
            repo_b.mkdir(parents=True, exist_ok=True)
            sync_memory.init_project(
                mem_root,
                "Stage_Beta",
                repo_b,
                project_type="software",
                entity="Alch_Org",
                compartment="private",
            )

            pack = memory_gateway.get_context_pack(
                project="Stage_Beta",
                intent="quarantine path check",
                memory_root=mem_root,
                homunculus_root=REPO_ROOT,
            )
            self.assertEqual(pack["envelope"]["quarantine_rel"], "Projects/Stage_Beta/Quarantine")
            self.assertEqual(
                pack["envelope"]["quarantine_dir"],
                str((mem_root / "Projects" / "Stage_Beta" / "Quarantine").resolve()),
            )

            with self.assertRaises(memory_gateway.MemoryGatewayError) as ctx_empty:
                memory_gateway.upsert_quarantine_note("", "draft", "Scratch", memory_root=mem_root, homunculus_root=REPO_ROOT)
            self.assertEqual(ctx_empty.exception.code, "PROJECT_REQUIRED_FOR_QUARANTINE")

            with self.assertRaises(memory_gateway.MemoryGatewayError) as ctx_gen:
                memory_gateway.upsert_quarantine_note("general", "draft", "Scratch", entity="Alch_Org", memory_root=mem_root, homunculus_root=REPO_ROOT)
            self.assertEqual(ctx_gen.exception.code, "PROJECT_REQUIRED_FOR_QUARANTINE")

            q_res = memory_gateway.upsert_quarantine_note(
                "Stage_Beta",
                "vendor_quote",
                "Unverified quote: 42 mm bracket.",
                reason="Pending datasheet",
                memory_root=mem_root,
                homunculus_root=REPO_ROOT,
            )
            self.assertEqual(q_res["schema"], "QUARANTINE_NOTE_V1")
            self.assertTrue(q_res["quarantine"])
            self.assertFalse(q_res["authoritative"])
            self.assertEqual(q_res["note_rel"], "Projects/Stage_Beta/Quarantine/vendor_quote.md")
            q_file = Path(q_res["note_file"])
            q_txt = q_file.read_text(encoding="utf-8")
            self.assertIn("[QUARANTINED — DO NOT CITE AS FACT]", q_txt)
            self.assertEqual(sync_memory.audit_memory(mem_root)["violation_count"], 0)

            # Mutating authoritative: true must fail QUARANTINE_MARKED_AUTHORITATIVE
            q_file.write_text(q_txt.replace("authoritative: false", "authoritative: true"), encoding="utf-8")
            codes_auth = {v["code"] for v in sync_memory.audit_memory(mem_root)["violations"]}
            self.assertIn("QUARANTINE_MARKED_AUTHORITATIVE", codes_auth)

            # Removing banner / quarantine frontmatter must fail MISSING_QUARANTINE_FRONTMATTER
            q_file.write_text("# Raw note\n\nNo frontmatter.\n", encoding="utf-8")
            codes_missing = {v["code"] for v in sync_memory.audit_memory(mem_root)["violations"]}
            self.assertIn("MISSING_QUARANTINE_FRONTMATTER", codes_missing)

            # Restoring note passes; adding top-level Quarantine/ must fail TOP_LEVEL_QUARANTINE_FORBIDDEN
            memory_gateway.upsert_quarantine_note(
                "Stage_Beta",
                "vendor_quote",
                "Unverified quote: 42 mm bracket.",
                memory_root=mem_root,
                homunculus_root=REPO_ROOT,
            )
            (mem_root / "Quarantine").mkdir()
            (mem_root / "Quarantine" / "stray.md").write_text("# Stray\n", encoding="utf-8")
            codes_top = {v["code"] for v in sync_memory.audit_memory(mem_root)["violations"]}
            self.assertIn("TOP_LEVEL_QUARANTINE_FORBIDDEN", codes_top)

    def test_inert_backtick_tbd_parity_in_ledger(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_v035_tbd_") as tmp:
            mem_root = Path(tmp) / "memory"
            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Alch_Org")
            repo_p = Path(tmp) / "Proj_Tbd"
            repo_p.mkdir(parents=True, exist_ok=True)
            sync_memory.init_project(mem_root, "Proj_Tbd", repo_p, project_type="software", entity="Alch_Org")
            hub = mem_root / "Projects" / "Proj_Tbd" / "Proj_Tbd.md"
            base = hub.read_text(encoding="utf-8")
            # Strip starter [TBD] and inject backticked inert examples only
            lines = [ln for ln in base.splitlines() if "[TBD:" not in ln]
            lines.extend([
                "",
                "## Notes",
                "- Syntax example only: `[TBD: <var>]` and `[TBD: CONFLICT — <source_A_val> vs <source_B_val>]`.",
            ])
            hub.write_text("\n".join(lines) + "\n", encoding="utf-8")
            led0 = sync_memory.query_tbd_ledger(mem_root, project_filter="Proj_Tbd")
            self.assertEqual(led0["projects"][0]["open_tbd_count"], 0)

            hub.write_text("\n".join(lines + ["- Open gap: [TBD: motor_torque]"]) + "\n", encoding="utf-8")
            led1 = sync_memory.query_tbd_ledger(mem_root, project_filter="Proj_Tbd")
            self.assertEqual(led1["projects"][0]["open_tbd_count"], 1)

    def test_cow_nested_cache_iter_ring_files_and_turnkey_sign_before_burn(self) -> None:
        """Verify Task #69 relative_to .cache enumeration inside CoW trees and zero turnkey burn on SSH_SEAL_SIGN_FAILED."""
        import importlib.util

        with tempfile.TemporaryDirectory(prefix="hom_task69_tk_") as tmp:
            tdir = Path(tmp)
            # 1. Task #69: nested `.cache/homunculus_sandbox/work/` ancestor must NOT suppress iter_ring_files
            nested_fw = _clone_framework_git_tree(tdir / ".cache" / "homunculus_sandbox" / "work" / "Homunculus")
            try:
                spec_hp = importlib.util.spec_from_file_location("cow_hp_nested", nested_fw / "scripts" / "homunculus_paths.py")
                cow_hp = importlib.util.module_from_spec(spec_hp)
                assert spec_hp.loader is not None
                spec_hp.loader.exec_module(cow_hp)
                r0_files = cow_hp.iter_ring_files(nested_fw, "RING0")
                self.assertGreaterEqual(len(r0_files), 35, f"Expected full Ring-0 tree inside nested .cache CoW: {len(r0_files)}")

                # 2. Sign-before-burn: seal_signing=required w/ signed kernel_seal.json + missing ssh-agent/private key preserves remote turnkey!
                cfg_dir = tdir / "cfg"
                cfg_dir.mkdir()
                priv_f = tdir / "id_ed25519"
                pub_f = tdir / "id_ed25519.pub"
                subprocess.run(
                    ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(priv_f)],
                    check=True,
                )
                env = dict(
                    os.environ,
                    HOMUNCULUS_SUDO_CONFIG_DIR=str(cfg_dir),
                    HOMUNCULUS_SUDO_POLICY="scoped_lease",
                    SSH_AUTH_SOCK="",
                    SSH_ASKPASS="",
                    DISPLAY="",
                )
                p_enr = subprocess.run(
                    [sys.executable, str(nested_fw / "scripts" / "homunculus_paths.py"), "--homunculus-root", str(nested_fw), "--enroll-seal-signer", "--signing-key", str(pub_f), "--seal-signing", "required", "--signature-storage", "inline", "--json"],
                    env=env, capture_output=True, text=True, check=True,
                )
                self.assertEqual(json.loads(p_enr.stdout)["seal_signing"], "required")
                p_seal0 = subprocess.run(
                    [sys.executable, str(nested_fw / "scripts" / "homunculus_paths.py"), "--homunculus-root", str(nested_fw), "--sudo-seal", "--reason", "Signed base seal", "--json"],
                    env=env, capture_output=True, text=True, check=True,
                )
                self.assertEqual(json.loads(p_seal0.stdout)["status"], "SEALED")
                p_tk = subprocess.run(
                    [sys.executable, str(nested_fw / "scripts" / "homunculus_paths.py"), "--homunculus-root", str(nested_fw), "--enroll-remote-turnkeys", "3", "--json"],
                    env=env, capture_output=True, text=True, check=True,
                )
                codes = json.loads(p_tk.stdout)["plaintext_codes"]
                # Lock policy to tty_turnkey + seal_signing=required, then remove private key to simulate locked remote ssh-agent
                p_pol = subprocess.run(
                    [sys.executable, str(nested_fw / "scripts" / "homunculus_paths.py"), "--homunculus-root", str(nested_fw), "--set-sudo-policy", "tty_turnkey", "--seal-signing", "required", "--signing-key", str(pub_f), "--enforced-roots", str(nested_fw), "--json"],
                    env=env, capture_output=True, text=True,
                )
                self.assertEqual(p_pol.returncode, 0, p_pol.stderr)
                priv_f.unlink()
                # Force SSH failure on missing agent & missing private key before lease burn
                p_try = subprocess.run(
                    [
                        sys.executable,
                        str(nested_fw / "scripts" / "homunculus_paths.py"),
                        "--homunculus-root",
                        str(nested_fw),
                        "--sudo-unlock",
                        "--files",
                        "scripts/script_contracts.json",
                        "--reason",
                        "Should fail sign before burn",
                        "--remote-turnkey",
                        codes[0],
                    ],
                    env=env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(p_try.returncode, 0)
                self.assertIn("SSH_SEAL_SIGN_FAILED", p_try.stderr)
                store_obj = json.loads((cfg_dir / "sudo_turnkeys.json").read_text(encoding="utf-8"))
                unused_cnt = sum(1 for e in store_obj["entries"] if not e.get("used"))
                self.assertEqual(unused_cnt, 3, "Remote turnkey must NOT be burned when OpenSSH lease signing fails!")
            finally:
                _unlock_tree_for_cleanup(nested_fw)
                _unlock_tree_for_cleanup(tdir / "cfg")


if __name__ == "__main__":
    unittest.main()
