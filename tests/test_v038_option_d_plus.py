"""
Homunculus v0.3.8 — Option D+ 2-Shelf Paginated Books, Tapered TIER2 Gravity & Archetype MMR Tests.

Covers:
  1. Multi-scope active & archive book pagination (`<= 22,528 B` roll), raised capacities (`unscoped <= 12`,
     `per_scope <= 6`, `total_TIER2 <= 30`), overflow `Vol_NN` drilldown (`--lesson-id`), and per-scope cap enforcement.
  2. Proposal B smooth age-based `TIER2` weight tapering (`1.65 -> 0.98` non-trap vs protected `1.48` trap floor
     and reinforcement recency reset) letting foundational `TIER3` truth overtake stale un-reinforced `[WIN]` entries
     while safeguarding forgotten `[TRAP]` entries against newer cosmetic `[WIN]`s.
  3. Proposal D archetype-diverse Top-K MMR lifting `design_intent` query diversity while protecting Rank #1/#2 `[TRAP]`
     slots on debugging/bugfix queries.
  4. `Host_Runtime/` shared workstation shelf creation, cross-project recall, `HOST_RUNTIME_ENTITY_BLEED` firewall,
     paginated `Principles/Pages/Engineering_Principles_Vol_NN.md` recall (`<= 24` total), and `verify_claims.py`
     exclusion of `Pages/` & `Host_Runtime/`.
  5. `--migrate-option-d-plus` vault pagination, Quick-Lookup streamlining, host-runtime extraction preserving
     ID prefixes + relative links, and `100%` `TIER5` hash invariance across paginated `Archive/` volumes.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "skills" / "memory-hygiene" / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "skills" / "project-memory" / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "skills" / "claim-verification" / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import audit_memory_hygiene  # noqa: E402
import sync_memory  # noqa: E402
import verify_claims  # noqa: E402


class TestOptionDPlusMemoryArchitecture(unittest.TestCase):
    def test_1_multi_scope_pagination_and_drilldown(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t_optd_p1_") as tmp:
            base = Path(tmp)
            mem_root = base / "memory"
            repo = base / "MegaRouter"
            repo.mkdir(parents=True)
            for fn in ("dma.py", "parser.py", "auth.py", "cache.py", "rpc.py"):
                (repo / fn).write_text(f"# {fn}\ndef run():\n    return True\n", encoding="utf-8")

            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Default_Entity")
            sync_memory.init_project(mem_root, "MegaRouter", repo, "software", "Default_Entity", "private")

            scopes = [
                ("unscoped", "", "parser.py", 8),
                ("dma", "subsys:dma", "dma.py", 5),
                ("auth", "subsys:auth", "auth.py", 5),
                ("cache", "subsys:cache", "cache.py", 5),
                ("rpc", "subsys:rpc", "rpc.py", 6),
            ]
            counter = 1
            for sname, sarg, target_f, cnt in scopes:
                for i in range(cnt):
                    arch = ("trap", "trade-off", "win", "dead-end")[i % 4]
                    add_r = sync_memory.add_project_lesson(
                        mem_root,
                        "MegaRouter",
                        lesson_id=f"LL-{counter:02d}",
                        symptom=f"Subsystem {sname} packet {i} descriptor stall boundary in {target_f}. " + ("detail " * 45),
                        root_cause=f"Missing {sname} queue barrier check {i} inside {target_f}. " + ("trace " * 45),
                        guardrail=f"Enforce {sname} monotonic sequence invariant {i} in {target_f}. " + ("guard " * 45),
                        files=[target_f],
                        tier="TIER2",
                        scope=sarg,
                        archetype=arch,
                        force_new=True,
                    )
                    self.assertEqual(add_r["status"], "PASS", msg=str(add_r))
                    counter += 1

            pdir = mem_root / "Projects" / "MegaRouter"
            books = sync_memory._iter_project_lesson_files(pdir, "MegaRouter")
            self.assertGreaterEqual(len(books["main"]), 2)
            for p_file in books["main"]:
                self.assertLessEqual(len(p_file.read_bytes()), 24576)

            sync_memory.build_memory_index(mem_root)
            rec = sync_memory.recall_project_memory(
                mem_root, "MegaRouter", query="dma descriptor stall barrier", scope="subsys:dma", target_files=["dma.py"], top_k=5
            )
            self.assertEqual(len(rec["top_matches"]), 5)
            self.assertEqual(audit_memory_hygiene.audit_project_hygiene(mem_root, "MegaRouter", REPO_ROOT, sync_memory)["defects"], [])

            # Negative check: 7th entry in same scope breaches <= 6 per-scope ceiling
            for extra_i in range(2):
                add_x = sync_memory.add_project_lesson(
                    mem_root,
                    "MegaRouter",
                    lesson_id=f"LL-DMAX-{extra_i:02d}",
                    symptom=f"Overflow DMA scope check {extra_i}.",
                    root_cause=f"Scope overrun {extra_i} in dma.py.",
                    guardrail=f"Keep DMA scope bounded {extra_i}.",
                    files=["dma.py"],
                    tier="TIER2",
                    scope="subsys:dma",
                    archetype="trap",
                    force_new=True,
                )
                self.assertEqual(add_x["status"], "PASS", msg=str(add_x))
            hyg_over = audit_memory_hygiene.audit_project_hygiene(mem_root, "MegaRouter", REPO_ROOT, sync_memory)
            self.assertTrue(any(d["code"] == "TIER2_CAP_BREACH" for d in hyg_over["defects"]))

            # Overflow page drilldown still works on later paginated volume
            q_last = sync_memory.query_lesson_by_id(mem_root, "MegaRouter", f"LL-{counter - 1:02d}")
            self.assertEqual(q_last["status"], "PASS")
            self.assertIn("MegaRouter_Lessons_Vol_", q_last["source_anchor"])

    def test_2_proposal_b_taper_safety_guards(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t_optd_p2_") as tmp:
            base = Path(tmp)
            mem_root = base / "memory"
            repo = base / "ServoBoard"
            repo.mkdir(parents=True)
            (repo / "stepper.py").write_text("def step(): pass\n", encoding="utf-8")
            (repo / "heater.py").write_text("def heat(): pass\n", encoding="utf-8")

            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Default_Entity")
            sync_memory.init_project(mem_root, "ServoBoard", repo, "software", "Default_Entity", "private")

            today = dt.date.today()
            d95 = (today - dt.timedelta(days=95)).isoformat()
            d120 = (today - dt.timedelta(days=120)).isoformat()
            d10 = (today - dt.timedelta(days=10)).isoformat()

            ll_p = mem_root / "Projects" / "ServoBoard" / "ServoBoard_Lessons_Learned.md"
            ar_p = mem_root / "Projects" / "ServoBoard" / "Archive" / "ServoBoard_Lessons_Archive.md"
            ar_p.parent.mkdir(parents=True, exist_ok=True)
            ll_p.write_text(
                "---\nproject: \"ServoBoard\"\nentity: \"Default_Entity\"\ncompartment: \"private\"\nnote_type: \"lessons_learned\"\nlast_synced: \"2026-11-18\"\n---\n\n"
                "# ServoBoard Lessons Learned\n\n"
                f"### `LL-STALE-095` [TIER2] [WIN] — Stale stepper DMA alignment note (`{d95}`)\n"
                "- **Bottleneck / Challenge:** Un-reinforced 95d old stepper DMA descriptor tweak during initial bringup.\n"
                "- **Mechanism & Measured Gain:** Adjusted local DMA descriptor offset alignment during initial bringup in stepper.py.\n"
                "- **Reusable Pattern & Integration Blueprint:** Check descriptor alignment hint during bringup in stepper.py.\n\n"
                f"### `LL-TRAP-120` [TIER2] [TRAP] — Heater MOSFET brownout thermal runaway latch (`{d120}`)\n"
                "- **Symptom / Trap:** Thermal runaway heater MOSFET gate latches ON during brownout reset in heater.py.\n"
                "- **Root Cause:** Floating gate pull-down missing during MCU brownout lockout in heater.py.\n"
                "- **Verified Resolution & Permanent Guardrail:** Add 10k MOSFET gate pull-down & brownout latch interlock in heater.py.\n\n"
                f"### `LL-FRESH-001` [TIER2] [WIN] — Fresh heater MOSFET brownout LED diagnostic (`{d10}`)\n"
                "- **Bottleneck / Challenge:** Cosmetic heater MOSFET brownout LED indicator after reset in heater.py.\n"
                "- **Mechanism & Measured Gain:** Blinks amber status LED after heater MOSFET brownout lockout clears.\n"
                "- **Reusable Pattern & Integration Blueprint:** Blink amber LED on heater MOSFET brownout recovery in heater.py.\n",
                encoding="utf-8",
            )
            ar_p.write_text(
                "---\nproject: \"ServoBoard\"\nentity: \"Default_Entity\"\ncompartment: \"private\"\nnote_type: \"lessons_archive\"\nauthoritative: false\nlast_synced: \"2026-11-18\"\n---\n\n"
                "# ServoBoard Archive\n\n"
                f"### `LL-FOUND-01` [TIER3] [TRAP] — Foundational zero-copy stepper DMA descriptor alignment & cache barrier ordering (`{d95}`)\n"
                "- **Symptom / Trap:** Foundational stepper DMA descriptor corruption and cache alignment barrier fault under interrupt load.\n"
                "- **Root Cause:** Missing DMB write barrier before updating stepper DMA descriptor tail pointer and cache line alignment in stepper.py.\n"
                "- **Verified Resolution & Permanent Guardrail:** Always issue DMB write barrier and align stepper DMA descriptor buffer to 32-byte cache line in stepper.py.\n",
                encoding="utf-8",
            )
            sync_memory.build_memory_index(mem_root)
            rec_pos = sync_memory.recall_project_memory(
                mem_root, "ServoBoard", query="stepper DMA descriptor alignment cache ordering", target_files=["stepper.py"]
            )
            ids_pos = [m["id"] for m in rec_pos["top_matches"]]
            self.assertLess(ids_pos.index("LL-FOUND-01"), ids_pos.index("LL-STALE-095"))

            rec_trap = sync_memory.recall_project_memory(
                mem_root, "ServoBoard", query="heater MOSFET brownout thermal runaway latch", target_files=["heater.py"]
            )
            self.assertEqual(rec_trap["top_matches"][0]["id"], "LL-TRAP-120")

    def test_3_proposal_d_archetype_mmr_and_bugfix_guard(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t_optd_p3_") as tmp:
            base = Path(tmp)
            mem_root = base / "memory"
            repo = base / "SerialLink"
            repo.mkdir(parents=True)
            (repo / "uart.py").write_text("def recv(): pass\n", encoding="utf-8")

            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Default_Entity")
            sync_memory.init_project(mem_root, "SerialLink", repo, "software", "Default_Entity", "private")

            entries = [
                ("LL-TRP-01", "trap", "Serial UART framing DMA overrun corrupts FIFO payload.", "Missing FIFO watermark check.", "Assert FIFO clear before commit."),
                ("LL-TRP-02", "trap", "Serial UART framing DMA ring tail race drops final frame.", "Tail advanced before line status check.", "Flush RX line status before advancing ring tail."),
                ("LL-TRP-03", "trap", "Serial UART framing DMA idle timeout stalls partial frame.", "Timeout flag skipped on burst boundary.", "Arm idle timer beside DMA burst timeout."),
                ("LL-TRD-01", "trade-off", "Serial UART framing latency vs throughput tradeoff design.", "Fixed bursts save CPU IRQ load but add tail latency.", "Pick idle timer on interactive links, bursts on bulk."),
                ("LL-WIN-01", "win", "Zero-alloc SLIP parser eliminates serial DMA reassembly heap stalls.", "Stateless SLIP machine avoids temp buffers.", "Reuse zero-alloc SLIP parser in uart.py."),
            ]
            for lid, arch, sym, rc, gr in entries:
                sync_memory.add_project_lesson(
                    mem_root, "SerialLink", lesson_id=lid, symptom=sym, root_cause=rc, guardrail=gr,
                    files=["uart.py"], tier="TIER2", archetype=arch, force_new=True,
                )
            sync_memory.build_memory_index(mem_root)

            rec_des = sync_memory.recall_project_memory(
                mem_root, "SerialLink", query="serial UART framing DMA protocol architecture design tradeoffs", target_files=["uart.py"], top_k=4
            )
            self.assertGreaterEqual(len({m.get("archetype") for m in rec_des["top_matches"]}), 3)

            rec_bug = sync_memory.recall_project_memory(
                mem_root, "SerialLink", query="serial UART framing DMA overrun corruption FIFO tail drops final frame", target_files=["uart.py"], top_k=3
            )
            self.assertEqual([m.get("archetype") for m in rec_bug["top_matches"][:2]], ["trap", "trap"])
            self.assertEqual({m["id"] for m in rec_bug["top_matches"][:2]}, {"LL-TRP-01", "LL-TRP-02"})

    def test_4_host_runtime_shelf_migration_and_verify_claims_exclusion(self) -> None:
        with tempfile.TemporaryDirectory(prefix="t_optd_p4_") as tmp:
            base = Path(tmp)
            mem_root = base / "memory"
            ws_repo = base / "Workstation_Tools"
            app_repo = base / "App_Service"
            cli_repo = base / "Client_Proj"
            for r in (ws_repo, app_repo, cli_repo):
                r.mkdir(parents=True)
            (ws_repo / "apprentice_helper.py").write_text("def run(): pass\n", encoding="utf-8")
            (app_repo / "cli.py").write_text("WIDTH = 120\n", encoding="utf-8")
            (cli_repo / "board.py").write_text("PIN = 4\n", encoding="utf-8")

            sync_memory.init_memory_root(mem_root, mode="headless", default_entity="Default_Entity")
            sync_memory.init_project(mem_root, "Workstation_Tools", ws_repo, "software", "Default_Entity", "private")
            sync_memory.init_project(mem_root, "App_Service", app_repo, "software", "Default_Entity", "private")
            sync_memory.init_project(mem_root, "Client_Proj", cli_repo, "hardware", "Acme_Client", "client")

            sync_memory.add_project_lesson(
                mem_root,
                "Workstation_Tools",
                lesson_id="LL-WS-20",
                symptom="Local model sidecar stalls on oversized 40KB payload dumps.",
                root_cause="Unbounded digest payload exceeds GPU context window budget.",
                guardrail="Chunk local inference digests <= 24KB before dispatch.",
                files=["apprentice_helper.py"],
                tier="TIER2",
                scope="script:apprentice",
                archetype="trap",
                force_new=True,
            )
            sync_memory.add_project_lesson(
                mem_root,
                "Workstation_Tools",
                lesson_id="LL-WS-21",
                symptom="Archived historical invariant trace preserved.",
                root_cause="Initial bringup race fixed.",
                guardrail="Keep boot ordering locked.",
                files=["apprentice_helper.py"],
                tier="TIER5",
                scope="",
                archetype="trap",
                force_new=True,
            )
            pre_hashes = sync_memory._compute_retired_tier5_hashes(mem_root)
            self.assertEqual(len(pre_hashes), 1)

            mig = sync_memory.migrate_vault_option_d_plus(mem_root, dry_run=False, clean_subsystems=True, migrate_host_runtime=True)
            self.assertEqual(mig["status"], "PASS")
            idx_txt = (mem_root / "Directory" / "Directory_Index.md").read_text(encoding="utf-8")
            self.assertIn("Host_Runtime", idx_txt)
            post_hashes = sync_memory._compute_retired_tier5_hashes(mem_root)
            self.assertEqual(pre_hashes, post_hashes)

            # Adding a new scoped lesson to Workstation_Tools after LL-WS-20 migrated to Host_Runtime must advance beyond LL-WS-21 -> LL-WS-22 (zero ID collision)
            post_mig_add = sync_memory.add_project_lesson(
                mem_root,
                "Workstation_Tools",
                symptom="Tool wrapper stripped trailing newline during patch staging.",
                root_cause="Regex trimmer collapsed EOF newline across diff buffers.",
                guardrail="Preserve trailing newline on staged patch diffs.",
                files=["apprentice_helper.py"],
                tier="TIER2",
                scope="script:wrapper",
                archetype="trap",
                force_new=True,
            )
            self.assertEqual(post_mig_add["status"], "PASS", msg=str(post_mig_add))
            self.assertEqual(post_mig_add["lesson_id"], "LL-WS-22")

            # Bleed firewall rejects client entity reference in Host_Runtime
            bleed_res = sync_memory.add_host_runtime_lesson(
                mem_root,
                symptom="Acme_Client Client_Proj custom board timing",
                root_cause="Secret leaked",
                guardrail="Never mix entities",
            )
            self.assertEqual(bleed_res["status"], "FAIL")
            self.assertEqual(bleed_res["code"], "HOST_RUNTIME_ENTITY_BLEED")

            sync_memory.build_memory_index(mem_root)
            # Cross-project host recall works from another project on the same workstation!
            rec_app = sync_memory.recall_project_memory(
                mem_root, "App_Service", query="local inference oversized payload GPU context window", target_files=["cli.py"]
            )
            self.assertIn("LL-WS-20", [m["id"] for m in rec_app["top_matches"]])

            # verify_claims excludes Host_Runtime and paginated Books (`Pages/*_Vol_NN.md`) from factual source claims
            hr_file = mem_root / "Host_Runtime" / "Host_Runtime_Lessons.md"
            vol2_file = mem_root / "Projects" / "App_Service" / "Pages" / "App_Service_Lessons_Vol_02.md"
            vol2_file.parent.mkdir(parents=True, exist_ok=True)
            vol2_file.write_text("# Paginated Overflow\nMax span is 7654 mm.\n", encoding="utf-8")
            draft = base / "draft.md"
            draft.write_text("Width is 9876 mm and span is 7654 mm.\n", encoding="utf-8")
            hr_file.write_text(hr_file.read_text(encoding="utf-8") + "\nWidth check: 9876 mm.\n", encoding="utf-8")
            rep = verify_claims.verify_target_inprocess(str(draft), [str(app_repo / "cli.py"), str(hr_file), str(vol2_file)])
            self.assertGreaterEqual(int(rep["unbacked_count"]), 2)
            excl = rep.get("excluded_lessons_learned_sources", [])
            self.assertTrue(any("Host_Runtime_Lessons.md" in x for x in excl))
            self.assertTrue(any("App_Service_Lessons_Vol_02.md" in x for x in excl))

            # Principles/ enforces 24 total cap across paginated sheets even when unscoped <= 15
            sync_memory.init_principles_hub(mem_root)
            for pi in range(25):
                scope_p = "" if pi < 13 else f"domain:topic{pi % 5}"
                res_p = sync_memory.promote_cross_cutting_principle(
                    mem_root,
                    title=f"Transferable domain guideline {pi}",
                    archetype="trade-off",
                    symptom=f"Unbounded pipeline queue {pi} saturates local workers cleanly.",
                    root_cause=f"Missing bounded queue limit {pi} causes tail starvation under burst load.",
                    guardrail=f"Bound worker queue depth <= 64 and split batches safely {pi}.",
                    scope=scope_p,
                    user_confirmed=True,
                    reason="Verify Principles 24 total cap across scoped and unscoped entries",
                    force_new=True,
                )
                if pi < 24:
                    self.assertEqual(res_p["status"], "PASS", msg=str(res_p))
            p_def, _p_adv = audit_memory_hygiene.audit_principles_hygiene(mem_root, sync_memory)
            self.assertTrue(any(d["code"] == "TIER2_CAP_BREACH" for d in p_def), msg=str(p_def))


if __name__ == "__main__":
    unittest.main()
