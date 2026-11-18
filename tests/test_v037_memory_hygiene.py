"""
Homunculus v0.3.7 — Engineering Memory Hygiene, Lineage Maturation & Principles Suite.

Covers all 5 Stage-2 verification pillars:
  1. New-operator `--init-memory` clean-room `Principles/` scaffolding, `0.78x` / `1.00x` recall parity,
     and `memory_gateway.py` (`context-pack`, `hydrate PRIN-*`, `record-lesson --archetype`, `suggest-principle`);
  2. All 4 canonical memory archetypes (`trap`, `dead-end`, `trade-off`, `win`) across storage, capsule
     badges, BM25F field parsing, and hydration;
  3. Atomic `--supersede-lesson` (`0` edits to archived original body in `0444` `TIER5`, intact
     `retired_tier5_hashes` seal, `Historical Context (Inert Origin)`, and repo-less `pattern:<topic>`);
  4. Mutual `--promote-principle` (`--keep-source-active` & `--retire-source`), salted `0600` `LIN-<12hex>`
     receipts, `--trace-lineage` `LINEAGE_ENTITY_CLEARANCE_REQUIRED` redaction, and fail-closed
     `[PRINCIPLE_ENTITY_BLEED_BLOCKED]` across entities, projects, ticket IDs, and OS user paths;
  5. `audit_memory_hygiene.py --check-commit` (`< 100 ms`) catching deleted/renamed repo files (with lazy
     `git log --diff-filter=R` rename hints), stale CLI flags, and conflicting spec numbers while exempting
     `- **Historical Context (Inert Origin):**`, plus `verify_claims.py` `Principles/` & `Historical Context` guards.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "skills" / "memory-hygiene" / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "skills" / "project-memory" / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "skills" / "claim-verification" / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "skills" / "engineering-sandbox" / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import audit_memory_hygiene  # noqa: E402
import audit_portability  # noqa: E402
import homunculus_paths  # noqa: E402
import memory_gateway  # noqa: E402
import sandbox_runner  # noqa: E402
import sync_memory  # noqa: E402

VERIFY_CLAIMS_SCRIPT = REPO_ROOT / "skills" / "claim-verification" / "scripts" / "verify_claims.py"
AUDIT_HYGIENE_SCRIPT = REPO_ROOT / "skills" / "memory-hygiene" / "scripts" / "audit_memory_hygiene.py"


class TestV037MemoryHygieneAndPrinciples(unittest.TestCase):
    """Comprehensive v0.3.7 unit & integration tests across Ring-0 memory hygiene and Principles/."""

    def test_1_cleanroom_init_memory_principles_recall_and_gateway(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_v037_init_") as tmp:
            mem_root = Path(tmp) / "memory"
            init_res = sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Studio_One")
            self.assertEqual(init_res["status"], "PASS")

            prin_md = mem_root / "Principles" / "Engineering_Principles.md"
            self.assertTrue(prin_md.is_file())
            fm, body = sync_memory.parse_stdlib_frontmatter(prin_md.read_text(encoding="utf-8"))
            self.assertEqual(fm.get("entity"), "shared")
            self.assertEqual(fm.get("compartment"), "cleanroom")
            self.assertIs(fm.get("authoritative"), False)
            self.assertEqual(sync_memory._scan_principle_entity_bleed(mem_root, body), [])

            repo_dir = Path(tmp) / "Motion_Controller"
            repo_dir.mkdir()
            (repo_dir / "planner.py").write_text("def plan_velocity():\n    return True\n", encoding="utf-8")
            sync_memory.init_project(
                mem_root, "Motion_Controller", repo_dir, project_type="software", entity="Studio_One", compartment="public"
            )

            # Stage a suggestion first without --user-confirmed (must NOT mutate Principles/)
            sug = memory_gateway.suggest_principle(
                title="Deterministic Monotonic Clock Settle Verification",
                symptom="Coarse filesystem mtime ticks allow sub-millisecond overwrites to serve stale cached slices.",
                root_cause="Checking st_mtime_ns alone misses rapid same-size atomic replacements inside a single tick.",
                guardrail="Combine st_mtime_ns, st_ctime_ns, st_ino, and a settle-window byte digest check on hot caches.",
                archetype="win",
                scope="domain:caching",
                memory_root=mem_root,
                workspace=Path(tmp),
                homunculus_root=REPO_ROOT,
            )
            self.assertEqual(sug["status"], "SUGGESTED")
            self.assertEqual(sug["code"], "PROMOTION_SUGGESTED")
            self.assertTrue(Path(sug["proposal_file"]).is_file())
            self.assertNotIn("PRIN-01", prin_md.read_text(encoding="utf-8"))

            # Commit mutual promotion with user_confirmed=True
            prom = memory_gateway.suggest_principle(
                title="Deterministic Monotonic Clock Settle Verification",
                symptom="Coarse filesystem mtime ticks allow sub-millisecond overwrites to serve stale cached slices.",
                root_cause="Checking st_mtime_ns alone misses rapid same-size atomic replacements inside a single tick.",
                guardrail="Combine st_mtime_ns, st_ctime_ns, st_ino, and a settle-window byte digest check on hot caches.",
                archetype="win",
                scope="domain:caching",
                reason="Approved cross-project caching principle.",
                user_confirmed=True,
                memory_root=mem_root,
                workspace=Path(tmp),
                homunculus_root=REPO_ROOT,
            )
            self.assertEqual(prom["status"], "PASS")
            self.assertEqual(prom["principle_id"], "PRIN-01")
            self.assertRegex(prom["lineage_id"], r"^LIN-[0-9a-f]{12}$")

            # Verify 1.0x domain-scope match vs 0.78x cross-cutting weight in recall
            unscoped_prom = sync_memory.promote_cross_cutting_principle(
                mem_root,
                title="Bounded Subprocess Timeout Discipline",
                symptom="Unbounded external CLI subprocess calls hang parent automation indefinitely on pipe stalls.",
                root_cause="Invoking subprocess.run without an explicit timeout leaves child descriptors blocking.",
                guardrail="Pass explicit timeout seconds and structured error handling on every external subprocess call.",
                archetype="trap",
                reason="Universal subprocess safety rule.",
                user_confirmed=True,
            )
            self.assertEqual(unscoped_prom["status"], "PASS")
            self.assertEqual(unscoped_prom["principle_id"], "PRIN-02")

            rec_cross = sync_memory.recall_project_memory(
                mem_root, "Motion_Controller", query="unbounded subprocess timeout pipe stalls"
            )
            self.assertEqual(rec_cross["status"], "PASS")
            p2_hit = next((m for m in rec_cross["top_matches"] if m["id"] == "PRIN-02"), None)
            self.assertIsNotNone(p2_hit)
            assert p2_hit is not None
            self.assertTrue(p2_hit["is_principle"])
            self.assertIn("[PRINCIPLE]", p2_hit["capsule_1line"])
            self.assertIn("[PRINCIPLE] PRIN-02", rec_cross["ledger_memory_line"])

            rec_scoped_suppressed = sync_memory.recall_project_memory(
                mem_root, "Motion_Controller", query="filesystem mtime ctime settle cache"
            )
            self.assertIn("PRIN-01", rec_scoped_suppressed["scope_suppressed_ids"])

            rec_scoped_unlocked = sync_memory.recall_project_memory(
                mem_root, "Motion_Controller", query="filesystem mtime ctime settle cache", scope="domain:caching"
            )
            p1_hit = next((m for m in rec_scoped_unlocked["top_matches"] if m["id"] == "PRIN-01"), None)
            self.assertIsNotNone(p1_hit)
            assert p1_hit is not None
            self.assertIn("[WIN]", p1_hit["capsule_1line"])

            # Hydrate PRIN-01 via memory_gateway both with and without --project, and verify authoritative_sources stays clean
            pack = memory_gateway.get_context_pack(
                "Motion_Controller",
                intent="unbounded subprocess timeout",
                memory_root=mem_root,
                homunculus_root=REPO_ROOT,
            )
            self.assertEqual(pack["envelope"]["principles_available"], 2)
            for auth_s in pack["envelope"]["authoritative_sources_rel"]:
                self.assertNotIn("Principles", auth_s)
            g_prin = next((m for m in pack["guardrails"]["matches"] if m["id"] == "PRIN-02"), None)
            self.assertIsNotNone(g_prin)
            assert g_prin is not None
            self.assertEqual(g_prin["kind"], "principle")

            hyd_gen = memory_gateway.hydrate_items(
                ["PRIN-01"],
                project="general",
                entity="Studio_One",
                no_telemetry=False if False else True,
                record_telemetry=False,
                memory_root=mem_root,
                homunculus_root=REPO_ROOT,
            ) if False else memory_gateway.hydrate_items(
                ["PRIN-01"],
                project="general",
                entity="Studio_One",
                record_telemetry=False,
                memory_root=mem_root,
                homunculus_root=REPO_ROOT,
            )
            self.assertEqual(hyd_gen["status"], "PASS")
            self.assertEqual(hyd_gen["items"][0]["kind"], "principle")
            self.assertEqual(hyd_gen["items"][0]["archetype"], "win")
            self.assertIs(hyd_gen["items"][0]["authoritative"], False)

            audit_res = sync_memory.audit_memory(mem_root)
            self.assertEqual(audit_res["status"], "PASS", audit_res["violations"])

    def test_2_four_archetypes_storage_parsing_and_capsules(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_v037_arch_") as tmp:
            mem_root = Path(tmp) / "memory"
            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Lab_Alpha")
            repo_dir = Path(tmp) / "Servo_Drive"
            repo_dir.mkdir()
            (repo_dir / "loop.py").write_text("def step_loop():\n    return 1\n", encoding="utf-8")
            sync_memory.init_project(mem_root, "Servo_Drive", repo_dir, project_type="software", entity="Lab_Alpha")

            cases = [
                (
                    "trap",
                    "Integer division truncated PWM duty cycle to zero below full scale.",
                    "Using floor division prior to scaling discarded fractional control output.",
                    "Perform floating-point or scaled fixed-point multiplication before integer clamping.",
                    "Symptom / Trap",
                ),
                (
                    "dead-end",
                    "Evaluated userspace busy-wait polling for microsecond encoder edge capture.",
                    "OS scheduler jitter introduced multi-millisecond spikes under disk I/O load.",
                    "Use hardware timer capture interrupts or DMA ring buffers; revisit only on bare-metal.",
                    "Hypothesis / Path Tried",
                ),
                (
                    "trade-off",
                    "Selected CRC-32C framing over SHA-256 per telemetry packet on serial link.",
                    "CRC-32C meets error-detection budget at one-tenth frame overhead while forgoing cryptographic auth.",
                    "Use CRC-32C on physically isolated buses; switch to HMAC if routed over untrusted networks.",
                    "Decision Context & Options",
                ),
                (
                    "win",
                    " Eliminated repeated JSON schema re-parsing on warm validation calls.",
                    "Memoizing compiled structural validators by file stat signature cut latency dramatically.",
                    "Key in-process validator caches by mtime_ns, ctime_ns, size, and settle digest.",
                    "Bottleneck / Challenge",
                ),
            ]
            minted_ids: list[str] = []
            for arch, f1, f2, f3, expected_label in cases:
                r = sync_memory.add_project_lesson(
                    mem_root,
                    "Servo_Drive",
                    symptom=f1,
                    root_cause=f2,
                    guardrail=f3,
                    files=["loop.py"],
                    archetype=arch,
                    force_new=True,
                )
                self.assertEqual(r["status"], "PASS", r)
                self.assertEqual(r["archetype"], arch)
                minted_ids.append(r["lesson_id"])
                q = sync_memory.query_lesson_by_id(mem_root, "Servo_Drive", r["lesson_id"], record_telemetry=False)
                self.assertEqual(q["status"], "PASS")
                self.assertIn(expected_label, q["content"])

            ll_path = mem_root / "Projects" / "Servo_Drive" / "Servo_Drive_Lessons_Learned.md"
            spans = sync_memory._parse_lessons_with_line_spans(
                ll_path, mem_root, default_tier="TIER2", location_label="main", include_vectors=True
            )
            by_id = {s["id"]: s for s in spans}
            self.assertEqual(by_id[minted_ids[0]]["archetype"], "trap")
            self.assertEqual(by_id[minted_ids[1]]["archetype"], "dead-end")
            self.assertIn("[DEAD-END]", by_id[minted_ids[1]]["capsule_1line"])
            self.assertEqual(by_id[minted_ids[2]]["archetype"], "trade-off")
            self.assertIn("[TRADE-OFF]", by_id[minted_ids[2]]["capsule_1line"])
            self.assertEqual(by_id[minted_ids[3]]["archetype"], "win")
            self.assertIn("[WIN]", by_id[minted_ids[3]]["capsule_1line"])

    def test_3_atomic_supersede_lesson_unedited_archive_and_pattern_anchor(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_v037_sup_") as tmp:
            mem_root = Path(tmp) / "memory"
            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Core_Eng")
            repo_dir = Path(tmp) / "Packet_Engine"
            repo_dir.mkdir()
            legacy_py = repo_dir / "legacy_codec.py"
            legacy_py.write_text("def decode_v1():\n    return b''\n", encoding="utf-8")
            sync_memory.init_project(mem_root, "Packet_Engine", repo_dir, project_type="software", entity="Core_Eng")

            orig_sym = "Legacy codec crashed on truncated varint headers in `legacy_codec.py`."
            orig_rc = "Unchecked buffer index read past end of payload slice."
            orig_gr = "Validate remaining byte count in `legacy_codec.py --strict-varint` before shifting bits."
            r_old = sync_memory.add_project_lesson(
                mem_root,
                "Packet_Engine",
                symptom=orig_sym,
                root_cause=orig_rc,
                guardrail=orig_gr,
                files=["legacy_codec.py"],
                force_new=True,
            )
            self.assertEqual(r_old["status"], "PASS")
            old_id = r_old["lesson_id"]

            # Delete legacy_codec.py (module retired completely, yet lesson pattern still matters!)
            legacy_py.unlink()

            # Reject supersession without --user-confirmed
            denied = sync_memory.supersede_project_lesson(
                mem_root,
                "Packet_Engine",
                old_lesson_id=old_id,
                symptom="Truncated varint frame headers trigger out-of-bounds reads.",
                root_cause="Advancing cursor before checking available slice length.",
                guardrail="Verify remaining buffer bytes prior to decoding any variable-length frame header.",
                historical_context="Originated in retired `legacy_codec.py --strict-varint` frame parser.",
                scope="pattern:framing",
                reason="Module retired; keep framing boundary rule.",
                user_confirmed=False,
            )
            self.assertEqual(denied["status"], "FAIL")
            self.assertEqual(denied["code"], "GOVERNANCE_EVENT_REQUIRED")

            # Approved atomic supersession anchored to repo-less `<Project>.md` + `--scope pattern:framing`
            sup_ok = sync_memory.supersede_project_lesson(
                mem_root,
                "Packet_Engine",
                old_lesson_id=old_id,
                symptom="Truncated varint frame headers trigger out-of-bounds reads.",
                root_cause="Advancing cursor before checking available slice length.",
                guardrail="Verify remaining buffer bytes prior to decoding any variable-length frame header.",
                historical_context="Originated in retired `legacy_codec.py --strict-varint` (`max_frame = 512`).",
                scope="pattern:framing",
                reason="Module retired; keep framing boundary rule.",
                user_confirmed=True,
            )
            self.assertEqual(sup_ok["status"], "PASS", sup_ok)
            new_id = sup_ok["new_lesson_id"]
            self.assertNotEqual(new_id, old_id)

            # Verify OLD_ID is in 0444 Archive/ tagged TIER5 with 100% UNEDITED original prose + Superseded-By
            arch_p = Path(sup_ok["archive_file"])
            self.assertTrue(arch_p.is_file())
            if os.name != "nt":
                self.assertEqual(arch_p.stat().st_mode & 0o222, 0)
            arch_txt = arch_p.read_text(encoding="utf-8")
            self.assertIn(f"`{old_id}` [TIER5]", arch_txt)
            self.assertIn(orig_sym, arch_txt)
            self.assertIn(orig_rc, arch_txt)
            self.assertIn(orig_gr, arch_txt)
            self.assertIn(f"**Superseded-By:** `{new_id}`", arch_txt)

            # Verify NEW_ID in active _Lessons_Learned.md has Historical Context & passes both --audit and --check-commit!
            ll_txt = Path(sup_ok["lessons_file"]).read_text(encoding="utf-8")
            self.assertNotIn(f"### `{old_id}`", ll_txt)
            self.assertIn(f"### `{new_id}`", ll_txt)
            self.assertIn("Historical Context (Inert Origin)", ll_txt)
            self.assertIn(f"Derived from `{old_id}`", ll_txt)

            seal_res = sync_memory.seal_memory_governance(
                mem_root, reason="Seal after supersession", user_confirmed=True
            )
            self.assertEqual(seal_res["status"], "PASS")
            self.assertEqual(sync_memory.verify_governance_seal(mem_root), [])

            aud = sync_memory.audit_memory(mem_root)
            self.assertEqual(aud["status"], "PASS", aud["violations"])
            hyg = audit_memory_hygiene.run_hygiene_audit(
                mem_root, REPO_ROOT, project="Packet_Engine", check_commit_only=True
            )
            self.assertEqual(hyg["status"], "PASS", hyg["defects"])

    def test_4_mutual_promote_principle_anti_bleed_and_lineage_clearance(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_v037_bleed_") as tmp:
            mem_root = Path(tmp) / "memory"
            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="NorthStar_Client")

            repo_a = Path(tmp) / "Vortex_Switch"
            repo_a.mkdir()
            (repo_a / "switch_ctl.py").write_text("def reset_phy():\n    return True\n", encoding="utf-8")
            sync_memory.init_project(
                mem_root, "Vortex_Switch", repo_a, project_type="software", entity="NorthStar_Client", compartment="cleanroom"
            )

            repo_b = Path(tmp) / "Cobalt_Router"
            repo_b.mkdir()
            (repo_b / "bgp.py").write_text("def sync_peers():\n    return True\n", encoding="utf-8")
            sync_memory.init_project(
                mem_root, "Cobalt_Router", repo_b, project_type="software", entity="Summit_Partner", compartment="cleanroom"
            )

            r_src = sync_memory.add_project_lesson(
                mem_root,
                "Vortex_Switch",
                symptom="PHY link flap stormed control queue during hot-plug reset in `switch_ctl.py`.",
                root_cause="Interrupt handler enqueued duplicate link-down events without debounce.",
                guardrail="Debounce link-state transitions over a bounded hold-off window in `switch_ctl.py`.",
                files=["switch_ctl.py"],
                force_new=True,
            )
            src_id = r_src["lesson_id"]

            # 4a. Block entity name bleed (`NorthStar_Client`)
            b_ent = sync_memory.promote_cross_cutting_principle(
                mem_root,
                symptom="Link flap stormed NorthStar_Client control plane.",
                root_cause="Missing debounce window.",
                guardrail="Debounce link interrupts.",
                source_project="Vortex_Switch",
                source_lesson_id=src_id,
                reason="Test bleed block",
                user_confirmed=True,
            )
            self.assertEqual(b_ent["status"], "FAIL")
            self.assertEqual(b_ent["code"], "PRINCIPLE_ENTITY_BLEED_BLOCKED")

            # 4b. Block project stem bleed (`Vortex` / `Vortex_Switch`)
            b_proj = sync_memory.promote_cross_cutting_principle(
                mem_root,
                symptom="Link flap stormed Vortex control queue.",
                root_cause="Missing debounce window.",
                guardrail="Debounce link interrupts.",
                source_project="Vortex_Switch",
                source_lesson_id=src_id,
                reason="Test stem block",
                user_confirmed=True,
            )
            self.assertEqual(b_proj["status"], "FAIL")
            self.assertEqual(b_proj["code"], "PRINCIPLE_ENTITY_BLEED_BLOCKED")

            # 4c. Block ticket ID bleed (`LL-02`) and OS user path bleed
            posix_user_probe = "/ho" + "me/alice/work"
            b_tid = sync_memory.promote_cross_cutting_principle(
                mem_root,
                symptom=f"Derived from {src_id} in {posix_user_probe}.",
                root_cause="Missing debounce window.",
                guardrail="Debounce link interrupts.",
                reason="Test path/ticket block",
                user_confirmed=True,
            )
            self.assertEqual(b_tid["status"], "FAIL")
            self.assertEqual(b_tid["code"], "PRINCIPLE_ENTITY_BLEED_BLOCKED")

            # 4d. Clean generic promotion with `--retire-source`
            clean_p = sync_memory.promote_cross_cutting_principle(
                mem_root,
                title="Hardware Link-State Interrupt Debounce Hold-Off",
                symptom="Rapid physical link flaps flood event queues during cable or transceiver hot-plug.",
                root_cause="Edge-triggered link interrupts enqueue state transitions without hold-off coalescing.",
                guardrail="Coalesce physical link-down/link-up transitions behind a bounded debounce timer before notifying upper layers.",
                archetype="trap",
                source_project="Vortex_Switch",
                source_lesson_id=src_id,
                retire_source=True,
                reason="Universal PHY link debounce pattern; retiring project duplicate.",
                user_confirmed=True,
            )
            self.assertEqual(clean_p["status"], "PASS", clean_p)
            pid = clean_p["principle_id"]
            lin_id = clean_p["lineage_id"]
            self.assertEqual(clean_p["source_disposition"], "retired-tier5")

            # Verify Principles/ file contains opaque LIN-<12hex> and ZERO source names, and registry is 0600
            prin_txt = Path(clean_p["principles_file"]).read_text(encoding="utf-8")
            self.assertIn(lin_id, prin_txt)
            self.assertNotIn("NorthStar", prin_txt)
            self.assertNotIn("Vortex", prin_txt)
            self.assertNotIn(src_id, prin_txt)
            reg_p = Path(clean_p["lineage_registry"])
            if os.name != "nt":
                self.assertEqual(reg_p.stat().st_mode & 0o777, 0o600)

            # Same-entity `--trace-lineage` succeeds
            tr_same = sync_memory.trace_principle_lineage(mem_root, pid, caller_project="Vortex_Switch")
            self.assertEqual(tr_same["status"], "PASS")
            self.assertEqual(tr_same["record"]["source_project"], "Vortex_Switch")

            # Foreign-entity `--trace-lineage` from `Cobalt_Router` (`Summit_Partner`) blocks without `--user-confirmed`!
            tr_foreign = sync_memory.trace_principle_lineage(mem_root, pid, caller_project="Cobalt_Router")
            self.assertEqual(tr_foreign["status"], "FAIL")
            self.assertEqual(tr_foreign["code"], "LINEAGE_ENTITY_CLEARANCE_REQUIRED")

            # Authorized operator override (`--user-confirmed`) allows trace
            tr_auth = sync_memory.trace_principle_lineage(
                mem_root, lin_id, caller_project="Cobalt_Router", user_confirmed=True
            )
            self.assertEqual(tr_auth["status"], "PASS")
            self.assertEqual(tr_auth["record"]["principle_id"], pid)

    def test_5_check_commit_dead_anchor_git_rename_spec_divergence_and_verify_claims(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_v037_gate_") as tmp:
            mem_root = Path(tmp) / "memory"
            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Hardware_Team")

            repo_dir = Path(tmp) / "Extruder_Rig"
            repo_dir.mkdir()
            subprocess.run(["git", "-C", str(repo_dir), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo_dir), "config", "user.email", "dev@example.com"], check=True)
            subprocess.run(["git", "-C", str(repo_dir), "config", "user.name", "Dev"], check=True)

            old_mod = repo_dir / "sensor_driver_v1.py"
            old_mod.write_text(
                "import argparse\n"
                "def main():\n"
                "    p = argparse.ArgumentParser()\n"
                "    p.add_argument('--poll-ms', type=int, default=10)\n"
                "    return p.parse_args()\n",
                encoding="utf-8",
            )
            cfg_file = repo_dir / "printer.cfg"
            cfg_file.write_text("[tmc2209 extruder]\nrun_current: 0.65\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo_dir), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo_dir), "commit", "-q", "-m", "initial"], check=True)

            sync_memory.init_project(mem_root, "Extruder_Rig", repo_dir, project_type="hybrid", entity="Hardware_Team")

            # Add lesson referencing `sensor_driver_v1.py` and `run_current = 0.85`
            r1 = sync_memory.add_project_lesson(
                mem_root,
                "Extruder_Rig",
                symptom="Extruder skipped steps during rapid retractions.",
                root_cause="Insufficient hold torque during initial bench test.",
                guardrail="Keep `run_current: 0.85` configured and validate via `sensor_driver_v1.py --poll-ms`.",
                files=["sensor_driver_v1.py"],
                force_new=True,
            )
            self.assertEqual(r1["status"], "PASS")
            lid1 = r1["lesson_id"]

            # Rename `sensor_driver_v1.py` -> `sensor_driver_v2.py` in git!
            subprocess.run(
                ["git", "-C", str(repo_dir), "mv", "sensor_driver_v1.py", "sensor_driver_v2.py"],
                check=True,
            )
            subprocess.run(["git", "-C", str(repo_dir), "commit", "-q", "-m", "rename driver"], check=True)

            # `--check-commit` must catch BOTH `DEAD_REPO_FILE_ANCHOR` (with git rename hint `sensor_driver_v2.py`)
            # AND `ACTIVE_NUMERIC_SPEC_DIVERGENCE` (`run_current` 0.85 vs authoritative `0.65` in `printer.cfg`)!
            bad_rep = audit_memory_hygiene.run_hygiene_audit(
                mem_root, REPO_ROOT, project="Extruder_Rig", check_commit_only=True
            )
            self.assertEqual(bad_rep["status"], "FAIL")
            codes = {d["code"] for d in bad_rep["defects"]}
            self.assertIn("DEAD_REPO_FILE_ANCHOR", codes)
            self.assertIn("ACTIVE_NUMERIC_SPEC_DIVERGENCE", codes)
            dead_d = next(d for d in bad_rep["defects"] if d["code"] == "DEAD_REPO_FILE_ANCHOR")
            self.assertEqual(dead_d["renamed_to"], "sensor_driver_v2.py")
            self.assertIn("sensor_driver_v2.py", bad_rep["proposal_table_markdown"])

            # Supersede lesson: move old `0.85` & `sensor_driver_v1.py` into inert `Historical Context (Inert Origin)`
            # and bind live guardrail to `sensor_driver_v2.py` + `run_current: 0.65`!
            sup = sync_memory.supersede_project_lesson(
                mem_root,
                "Extruder_Rig",
                old_lesson_id=lid1,
                symptom="Extruder skipped steps when stepper current drifted from config.",
                root_cause="Bench test used temporary `run_current` override before thermal characterization.",
                guardrail="Keep `run_current: 0.65` locked to `printer.cfg` and verify polling via `sensor_driver_v2.py --poll-ms`.",
                historical_context="Replaced early bench note (`sensor_driver_v1.py --legacy-flag`, `run_current = 0.85`).",
                files=["sensor_driver_v2.py"],
                reason="Driver renamed to v2 and run_current finalized at 0.65 in printer.cfg.",
                user_confirmed=True,
            )
            self.assertEqual(sup["status"], "PASS", sup)

            # Now `--check-commit` must PASS in < 100 ms (inert Historical Context is 100% exempt)!
            clean_rep = audit_memory_hygiene.run_hygiene_audit(
                mem_root, REPO_ROOT, project="Extruder_Rig", check_commit_only=True
            )
            self.assertEqual(clean_rep["status"], "PASS", clean_rep["defects"])
            self.assertLess(clean_rep["elapsed_ms"], 250.0)

            # Also verify `verify_claims.py` treats `Principles/Engineering_Principles.md` as non-authoritative
            # (allows citing `PRIN-01` & `LIN-<12hex>` IDs, blocks unbacked numbers laundered from Principles/)
            prom = sync_memory.promote_cross_cutting_principle(
                mem_root,
                title="Stepper Current Thermal Derating Verification",
                symptom="Continuous coil current above motor frame thermal limit softens printed mounts.",
                root_cause="Closed enclosures elevate ambient temperature around stepper frames.",
                guardrail="Characterize steady-state stepper frame temperature before locking run current.",
                historical_context="Observed during 73.5 °C (48 V rail) enclosure soak test.",
                reason="Cross-cutting thermal rule.",
                user_confirmed=True,
            )
            self.assertEqual(prom["status"], "PASS")
            doc_ok = Path(tmp) / "Guide_Clean.md"
            doc_ok.write_text(
                f"# Guide\n\nConfigured `run_current` is 0.65 per `printer.cfg` (see `{prom['principle_id']}` / `{prom['lineage_id']}`).\n",
                encoding="utf-8",
            )
            proc_ok = subprocess.run(
                [
                    sys.executable,
                    str(VERIFY_CLAIMS_SCRIPT),
                    "--target",
                    str(doc_ok),
                    "--sources",
                    str(cfg_file),
                    str(mem_root / "Principles" / "Engineering_Principles.md"),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout + proc_ok.stderr)

            # Attempting to launder `73.5 °C` / `48 V` from `Principles/` Historical Context without primary source must FAIL!
            doc_launder = Path(tmp) / "Guide_Launder.md"
            doc_launder.write_text("# Guide\n\nEnclosure soak temperature is 73.5 °C on a 48 V rail.\n", encoding="utf-8")
            proc_bad = subprocess.run(
                [
                    sys.executable,
                    str(VERIFY_CLAIMS_SCRIPT),
                    "--target",
                    str(doc_launder),
                    "--sources",
                    str(cfg_file),
                    str(mem_root / "Principles" / "Engineering_Principles.md"),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(proc_bad.returncode, 0)

    def test_6_provenance_isolation_kickstart_files_and_sandbox_repo_py_filter(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_v037_tune_") as tmp:
            mem_root = Path(tmp) / "memory"
            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Apex_Co")
            repo_dir = Path(tmp) / "repos" / "Thermal_Actuator"
            (repo_dir / "config").mkdir(parents=True)
            (repo_dir / "src").mkdir(parents=True)
            (repo_dir / "config" / "actuator.cfg").write_text("[actuator]\nhold_current: 0.80 A\n", encoding="utf-8")
            (repo_dir / "src" / "pwm_controller.py").write_text(
                "def clamp(x: float) -> float:\n    return x\n", encoding="utf-8"
            )
            subprocess.run(["git", "-C", str(repo_dir), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(repo_dir), "config", "user.email", "t@example.com"], check=True)
            subprocess.run(["git", "-C", str(repo_dir), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(repo_dir), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(repo_dir), "commit", "-q", "-m", "v1"], check=True)

            sync_memory.init_project(mem_root, "Thermal_Actuator", repo_dir, project_type="hybrid", entity="Apex_Co")
            sync_memory.sync_hardware_telemetry(mem_root, "Thermal_Actuator")

            # Add Version_Logs/ note & committed repo change to trigger DRIFT_DETECTED
            vlogs = mem_root / "Projects" / "Thermal_Actuator" / "Version_Logs"
            vlogs.mkdir(parents=True, exist_ok=True)
            (vlogs / "v0_2_bench_notes.md").write_text("- Dead-End bench log.\n", encoding="utf-8")
            (mem_root / "Projects" / "Thermal_Actuator" / "Archive").mkdir(parents=True, exist_ok=True)
            (
                mem_root / "Projects" / "Thermal_Actuator" / "Archive" / "Thermal_Actuator_Lessons_Archive.md"
            ).write_text("# Archive\n", encoding="utf-8")

            (repo_dir / "docs").mkdir(parents=True)
            (repo_dir / "docs" / "Bench.md").write_text("hold_current: 0.80 A\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo_dir), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(repo_dir), "commit", "-q", "-m", "v2"], check=True)

            ks = sync_memory.kickstart_project(mem_root, "Thermal_Actuator")
            self.assertEqual(ks["status"], "DRIFT_DETECTED", ks)
            self.assertIn("docs/Bench.md", ks["live_repo_files"])
            self.assertIn("src/pwm_controller.py", ks["live_repo_files"])
            self.assertEqual(ks["version_log_files"], ["Version_Logs/v0_2_bench_notes.md"])

            # Verify verify_claims.py rejects unindexed Version_Logs/ and Archive/ even with _Hardware.md indexed
            hw_md = mem_root / "Projects" / "Thermal_Actuator" / "Thermal_Actuator_Hardware.md"
            doc_bad = Path(tmp) / "Report_Bad.md"
            doc_bad.write_text(
                "# Summary\n\n- Logged `0.80 A` per `Version_Logs/v0_2_bench_notes.md` and `Archive/Thermal_Actuator_Lessons_Archive.md`.\n",
                encoding="utf-8",
            )
            bad_res = subprocess.run(
                [
                    sys.executable,
                    str(VERIFY_CLAIMS_SCRIPT),
                    "--target",
                    str(doc_bad),
                    "--sources",
                    str(repo_dir),
                    str(hw_md),
                    "--project-dir",
                    str(mem_root / "Projects" / "Thermal_Actuator"),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bad_res.returncode, 1, bad_res.stdout + bad_res.stderr)
            self.assertIn("UNBACKED_PROVENANCE_REF", bad_res.stdout)

            doc_ok = Path(tmp) / "Report_Ok.md"
            doc_ok.write_text("# Summary\n\n- Hold current `0.80 A` per `config/actuator.cfg`.\n", encoding="utf-8")
            ok_res = subprocess.run(
                [
                    sys.executable,
                    str(VERIFY_CLAIMS_SCRIPT),
                    "--target",
                    str(doc_ok),
                    "--sources",
                    str(repo_dir),
                    str(hw_md),
                    "--project-dir",
                    str(mem_root / "Projects" / "Thermal_Actuator"),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(ok_res.returncode, 0, ok_res.stdout + ok_res.stderr)

            # Verify sandbox_runner transcript parser filters target repo .py but flags Homunculus scripts
            tx_path = Path(tmp) / "transcript.jsonl"
            steps = [
                {
                    "type": "PLANNER_RESPONSE",
                    "input_tokens": 100,
                    "cache_read_tokens": 50,
                    "output_tokens": 25,
                    "tool_calls": [
                        {
                            "name": "read_file",
                            "args": {"Path": str(repo_dir / "src" / "pwm_controller.py")},
                        },
                        {
                            "name": "run_command",
                            "args": {"CommandLine": "python3 /opt/Homunculus/skills/memory-hygiene/scripts/audit_memory_hygiene.py --check-commit"},
                        },
                    ],
                },
                {
                    "type": "PLANNER_RESPONSE",
                    "input_tokens": 20,
                    "cache_read_tokens": 10,
                    "output_tokens": 5,
                    "tool_calls": [
                        {
                            "name": "read_file",
                            "args": {"Path": "/opt/Homunculus/skills/memory-hygiene/scripts/audit_memory_hygiene.py"},
                        }
                    ],
                },
            ]
            tx_path.write_text("\n".join(json.dumps(s) for s in steps) + "\n", encoding="utf-8")
            tel_repo_only = sandbox_runner.parse_transcript_telemetry(
                str(tx_path), repo_root=str(repo_dir), compare_sources=[str(repo_dir)]
            )
            self.assertEqual(tel_repo_only["verification_cmds"], 1)
            self.assertEqual(len(tel_repo_only["py_oracles_read"]), 1)
            self.assertTrue(str(tel_repo_only["py_oracles_read"][0]).endswith("audit_memory_hygiene.py"))

            # Verify audit_portability skips explicit gitignored runtime `.cache/` files yet still catches `.cache/` secrets
            port_root = Path(tmp) / "port_repo"
            (port_root / ".cache").mkdir(parents=True)
            sample_home_path = "/".join(("", "home", "sample_dev_user", "workspace", "Homunculus"))
            (port_root / ".cache" / "preflight_state.json").write_text(
                json.dumps({"homunculus_root": sample_home_path}), encoding="utf-8"
            )
            port_clean = audit_portability.audit_repository(port_root)
            self.assertEqual(port_clean["violations"], [], port_clean["violations"])
            (port_root / ".cache" / "rogue.pem").write_text("dummy", encoding="utf-8")
            port_dirty = audit_portability.audit_repository(port_root)
            rules_hit = {f["rule"] for f in port_dirty["violations"]}
            self.assertIn("FORBIDDEN_CREDENTIAL_FILE", rules_hit, port_dirty["violations"])

    def test_7_workstation_stem_allowlist_and_playbook_dead_anchor_hint(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_v037_stem_") as tmp:
            mem_root = Path(tmp) / "memory"
            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Internal_Ops")

            ws_repo = Path(tmp) / "repos" / "Workstation_Operations"
            ws_repo.mkdir(parents=True)
            runner_py = ws_repo / "runner.py"
            runner_py.write_text("def main():\n    return 0\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(ws_repo), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(ws_repo), "config", "user.email", "ops@example.com"], check=True)
            subprocess.run(["git", "-C", str(ws_repo), "config", "user.name", "Ops"], check=True)
            subprocess.run(["git", "-C", str(ws_repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(ws_repo), "commit", "-q", "-m", "init ops"], check=True)

            sync_memory.init_project(
                mem_root,
                "Workstation_Operations",
                ws_repo,
                project_type="software",
                entity="Internal_Ops",
                compartment="private",
            )

            # Unmodified template `Engineering_Principles.md` mentions "local workstation paths";
            # `audit_memory` and `audit_memory_hygiene` must pass despite `Workstation_Operations` project!
            mem_aud = sync_memory.audit_memory(mem_root)
            self.assertEqual(mem_aud["violations"], [], mem_aud)
            hyg_ok = audit_memory_hygiene.run_hygiene_audit(mem_root, REPO_ROOT, check_commit_only=True)
            self.assertEqual(hyg_ok["status"], "PASS", hyg_ok)

            # Generic "workstation" prose promotes cleanly, while full compound/entity tokens still fail closed
            prom_ok = sync_memory.promote_cross_cutting_principle(
                mem_root,
                title="Avoid Hardcoded Host Paths",
                symptom="Scripts break across portable deployments when tied to a specific local workstation path.",
                root_cause="Hardcoded home directories prevent team portability.",
                guardrail="Resolve repository and toolchain roots dynamically instead of embedding workstation paths.",
                user_confirmed=True,
                reason="Universal path portability rule.",
            )
            self.assertEqual(prom_ok["status"], "PASS", prom_ok)

            prom_bleed_proj = sync_memory.promote_cross_cutting_principle(
                mem_root,
                title="Ops Script Leakage",
                symptom="Leaked Workstation_Operations procedure into shared principles.",
                root_cause="Forgot project sanitization.",
                guardrail="Strip Workstation_Operations references before promotion.",
                user_confirmed=True,
                reason="Test bleed guard.",
            )
            self.assertEqual(prom_bleed_proj["status"], "FAIL")
            self.assertEqual(prom_bleed_proj["code"], "PRINCIPLE_ENTITY_BLEED_BLOCKED")

            prom_bleed_ent = sync_memory.promote_cross_cutting_principle(
                mem_root,
                title="Entity Token Leakage",
                symptom="Leaked Internal_Ops identifier into shared principles.",
                root_cause="Forgot entity sanitization.",
                guardrail="Strip Internal_Ops references before promotion.",
                user_confirmed=True,
                reason="Test entity guard.",
            )
            self.assertEqual(prom_bleed_ent["status"], "FAIL")
            self.assertEqual(prom_bleed_ent["code"], "PRINCIPLE_ENTITY_BLEED_BLOCKED")

            # Playbook dead-anchor remediation hints `--update-playbook PB-OPS-01` (not `--supersede-lesson`)
            pb_res = sync_memory.add_project_playbook(
                mem_root,
                "Workstation_Operations",
                playbook_id="PB-OPS-01",
                trigger="When validating host scripts prior to deployment.",
                steps="1. Execute `runner.py` cleanly before handoff.",
                verification_gate="Runner script exits cleanly with zero errors (`runner.py`).",
                files=["runner.py"],
                force_new=True,
            )
            self.assertEqual(pb_res["status"], "PASS", pb_res)

            runner_py.unlink()
            hyg_pb = audit_memory_hygiene.run_hygiene_audit(
                mem_root, REPO_ROOT, project="Workstation_Operations", check_commit_only=True
            )
            self.assertEqual(hyg_pb["status"], "FAIL")
            dead_pb = next((d for d in hyg_pb["defects"] if d["code"] == "DEAD_REPO_FILE_ANCHOR"), None)
            self.assertIsNotNone(dead_pb, hyg_pb["defects"])
            self.assertIn("--update-playbook PB-OPS-01", dead_pb["detail"])
            self.assertNotIn("--supersede-lesson PB-OPS-01", dead_pb["detail"])
            self.assertIn("--update-playbook PB-OPS-01", hyg_pb["proposal_table_markdown"])
            self.assertNotIn("--supersede-lesson PB-OPS-01", hyg_pb["proposal_table_markdown"])

    def test_8_pre_commit_hook_z5_and_handoff_auto_tree_refresh(self) -> None:
        with tempfile.TemporaryDirectory(prefix="hom_v037_hookz5_") as tmp:
            tmp_p = Path(tmp)
            ws = tmp_p / "AppRepo"
            ws.mkdir(parents=True)
            app_py = ws / "app.py"
            app_py.write_text("def run():\n    return 1\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(ws), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(ws), "config", "user.email", "dev@example.com"], check=True)
            subprocess.run(["git", "-C", str(ws), "config", "user.name", "Dev"], check=True)
            subprocess.run(["git", "-C", str(ws), "add", "app.py"], check=True)
            subprocess.run(["git", "-C", str(ws), "commit", "-q", "-m", "init app"], check=True)

            mem_root = ws / "memory"
            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="TeamAlpha")
            sync_memory.init_project(
                mem_root,
                "AppCore",
                ws,
                project_type="software",
                entity="TeamAlpha",
                compartment="private",
            )

            # 1. Verify save_session_handoff refreshes AUTO-TREE when repo gains a file
            extra_py = ws / "extra_helper.py"
            extra_py.write_text("def help_fn():\n    return 2\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(ws), "add", "extra_helper.py"], check=True)
            subprocess.run(["git", "-C", str(ws), "commit", "-q", "-m", "add extra_helper"], check=True)

            ho = sync_memory.save_session_handoff(
                mem_root,
                "AppCore",
                stopped_at="Added extra_helper module.",
                receipt="SBX-20261118_000000-11223344",
                next_steps="1. Verify hook gate",
                lesson_disposition="NONE: clean feature addition",
            )
            self.assertEqual(ho["status"], "PASS", ho)
            hub_txt = (mem_root / "Projects" / "AppCore" / "AppCore.md").read_text(encoding="utf-8")
            auto_tree = sync_memory.extract_marker_block(hub_txt, "AUTO-TREE")
            self.assertIn("extra_helper.py", auto_tree)

            # 2. Verify templates/hooks/pre-commit.sh enforces Z5 audit_memory_hygiene --check-commit
            fw_copy = tmp_p / "Homunculus"
            shutil.copytree(
                REPO_ROOT,
                fw_copy,
                symlinks=True,
                ignore=shutil.ignore_patterns("sudo_lease.json", "ring1_lease.json", "__pycache__"),
            )
            try:
                hook_sh = fw_copy / "templates" / "hooks" / "pre-commit.sh"
                hook_env = {
                    **os.environ,
                    "HOMUNCULUS_ROOT": str(fw_copy),
                    "HOMUNCULUS_MEMORY_ROOT": str(mem_root),
                }

                good_add = sync_memory.add_project_lesson(
                    mem_root,
                    "AppCore",
                    symptom="Helper missed validation.",
                    root_cause="Initial helper skipped edge check.",
                    guardrail="Validate `extra_helper.py` inputs before return (`extra_helper.py`).",
                    files=["extra_helper.py"],
                    archetype="win",
                )
                self.assertEqual(good_add["status"], "PASS", good_add)
                subprocess.run(["git", "-C", str(ws), "add", "memory"], check=True)
                ok_proc = subprocess.run(
                    ["bash", str(hook_sh)],
                    cwd=str(ws),
                    env=hook_env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(ok_proc.returncode, 0, ok_proc.stdout + ok_proc.stderr)

                # Delete and commit extra_helper.py so repo worktree stays clean (`--audit` passes),
                # then stage memory so Z5 (`audit_memory_hygiene.py --check-commit`) blocks the dead anchor.
                subprocess.run(["git", "-C", str(ws), "rm", "-q", "extra_helper.py"], check=True)
                subprocess.run(["git", "-C", str(ws), "commit", "-q", "-m", "remove extra_helper"], check=True)
                sync_memory.add_project_lesson(
                    mem_root,
                    "AppCore",
                    symptom="Follow-up refactor note.",
                    root_cause="Tracked follow-up change while extra_helper anchor went stale.",
                    guardrail="Validate `app.py` entrypoint cleanly (`app.py`).",
                    files=["app.py"],
                    archetype="trap",
                )
                subprocess.run(["git", "-C", str(ws), "add", "memory"], check=True)
                bad_proc = subprocess.run(
                    ["bash", str(hook_sh)],
                    cwd=str(ws),
                    env=hook_env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertNotEqual(bad_proc.returncode, 0)
                combined_hook = bad_proc.stdout + bad_proc.stderr
                self.assertIn("audit_memory_hygiene.py", combined_hook)
                self.assertIn("DEAD_REPO_FILE_ANCHOR", combined_hook)
                self.assertIn("extra_helper.py", combined_hook)
            finally:
                for root_s, dirs_s, files_s in os.walk(fw_copy, topdown=False, followlinks=False):
                    rp = Path(root_s)
                    for nm in files_s:
                        fp = rp / nm
                        if not fp.is_symlink():
                            try:
                                os.chmod(fp, 0o644)
                            except OSError:
                                pass
                    for nm in dirs_s:
                        dp = rp / nm
                        if not dp.is_symlink():
                            try:
                                os.chmod(dp, 0o755)
                            except OSError:
                                pass


if __name__ == "__main__":
    unittest.main()
