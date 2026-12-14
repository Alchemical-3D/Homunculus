"""Tests for Track A (recall progressive disclosure, shelf caps, handoff summary/limit, MCP home fallback)
and Track B (hook.py lean compaction re-sync & freshness-gated post-compact working_ledger recovery).
"""

from __future__ import annotations

import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from homunculus.__main__ import build_parser
from homunculus.hook import (
    _scan_transcript_compaction,
    handle_hook_payload,
)
from homunculus.mcp_stdio import dispatch_tool_call
from homunculus.memory import (
    ack_weekly_cleanup,
    add_lesson,
    audit_vault,
    check_weekly_cleanup,
    init_memory,
    init_project,
    kickstart,
    list_handoffs,
    preflight,
    recall,
    save_handoff,
    set_lesson_status,
)
from homunculus.memory.embeddings import pack_vector
from homunculus.memory.fts_index import MemoryIndex
from homunculus.memory.recall import DEFAULT_CHAR_BUDGET, _format_chunk_entry
from homunculus.memory.store import read_handoff_file, resolve_handoff_file


class TestContextEfficiencyAndHook(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="homunculus_ctx_eff_")
        self.tmp_path = Path(self._tmp.name)
        self.vault = self.tmp_path / "memory"
        init_memory(self.vault, mode="headless")
        init_project(self.vault, "Alpha_App", entity="Entity_Alpha", compartment="private")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_shelf_aware_body_cap_truncation_flag_and_fence_guard(self) -> None:
        long_lesson = "A" * 1050 + "\n- **Guardrail:** Keep exact guardrail intact."
        ch_proj = {
            "chunk_id": "LESSON:Alpha_App:LL-01:abc123",
            "title": "Long lesson",
            "status": "active",
            "archetype": "TRAP",
            "project": "Alpha_App",
            "entity": "Entity_Alpha",
            "shelf": "project",
            "scope": "global",
            "rel_path": "Projects/Alpha_App/Alpha_App_Lessons_Learned.md",
            "line_start": 10,
            "line_end": 20,
            "body": long_lesson,
        }
        entry_proj = _format_chunk_entry(ch_proj, 0.5)
        self.assertFalse(entry_proj["truncated"])
        self.assertIn("Keep exact guardrail intact.", entry_proj["body"])

        # Preview shelves stay capped at 900 chars and flag truncated=True.
        ch_hub = {**ch_proj, "chunk_id": "HUB:Alpha_App", "shelf": "hub"}
        entry_hub = _format_chunk_entry(ch_hub, 0.5)
        self.assertTrue(entry_hub["truncated"])
        self.assertLessEqual(len(entry_hub["body"]), 900)

        # Unclosed fenced code block gets closed cleanly strictly <= cap.
        fenced_body = "Intro line\n```python\n" + ("x = 1\n" * 260) + "```\n"
        ch_fence = {**ch_proj, "body": fenced_body}
        entry_fence = _format_chunk_entry(ch_fence, 0.5)
        self.assertTrue(entry_fence["truncated"])
        self.assertLessEqual(len(entry_fence["body"]), 1200)
        self.assertEqual(entry_fence["body"].count("```") % 2, 0)
        self.assertTrue(entry_fence["body"].endswith("```..."))

    def test_adversarial_markdown_truncation_boundaries(self) -> None:
        base = {
            "chunk_id": "LESSON:Alpha_App:LL-99:abc123",
            "title": "Adversarial",
            "status": "active",
            "archetype": "TRAP",
            "project": "Alpha_App",
            "entity": "Entity_Alpha",
            "shelf": "project",
            "scope": "global",
            "rel_path": "Projects/Alpha_App/Alpha_App_Lessons_Learned.md",
            "line_start": 1,
            "line_end": 10,
        }
        # 1. Tiny caps (0..5) must never exceed cap
        for c in (0, 1, 2, 3, 4, 5):
            e = _format_chunk_entry({**base, "body": "Hello world test"}, max_body_chars=c)
            self.assertTrue(e["truncated"])
            self.assertLessEqual(len(e["body"]), c, msg=f"cap={c}: {e['body']!r}")

        # 2. Inline prose ``` must NOT trigger a bogus fence close
        e_inline = _format_chunk_entry(
            {**base, "body": "Never leave raw ``` in prose " + ("word " * 40)},
            max_body_chars=60,
        )
        self.assertNotIn("\n```", e_inline["body"])
        self.assertLessEqual(len(e_inline["body"]), 60)

        # 3. 4-backtick carousel & tilde fences close with matching opener strictly <= cap
        e_quad = _format_chunk_entry(
            {**base, "body": "Intro\n````markdown\n```py\nx=1\n```\n" + ("Z" * 100) + "\n````"},
            max_body_chars=60,
        )
        self.assertTrue(e_quad["body"].endswith("\n````..."))
        self.assertLessEqual(len(e_quad["body"]), 60)

        e_tilde = _format_chunk_entry(
            {**base, "body": "Intro\n~~~python\n" + ("y = 2\n" * 30) + "~~~"},
            max_body_chars=60,
        )
        self.assertTrue(e_tilde["body"].endswith("\n~~~..."))
        self.assertLessEqual(len(e_tilde["body"]), 60)

        # 4. Partial trailing Markdown link, table row, inline backtick, and ⚠️ ZWJ emoji guard
        e_link = _format_chunk_entry(
            {**base, "body": "Keep this sentence clean.\nSee [`Very_Long_Doc_Name.md`](Projects/Alpha/Very_Long_Doc_Name.md) for more details."},
            max_body_chars=65,
        )
        self.assertFalse(e_link["body"].rfind("[") > e_link["body"].rfind("]"))
        self.assertLessEqual(len(e_link["body"]), 65)

        e_table = _format_chunk_entry(
            {**base, "body": "| A | B |\n|---|---|\n| row1 | val1 |\n| row2_very_long_cell | value_that_gets_chopped_mid_row |"},
            max_body_chars=62,
        )
        last_ln = e_table["body"][:-3].splitlines()[-1]
        self.assertTrue(last_ln.rstrip().endswith("|"), msg=e_table["body"])

        e_emoji = _format_chunk_entry(
            {**base, "body": ("A" * 46) + "\u26a0\ufe0f" + ("B" * 40)},
            max_body_chars=50,
        )
        self.assertNotIn("\u26a0...", e_emoji["body"])
        self.assertLessEqual(len(e_emoji["body"]), 50)

    def test_hook_progressive_tail_scan_survives_giant_tool_spill(self) -> None:
        tr = self.tmp_path / "giant_spill.jsonl"
        with tr.open("wb") as fh:
            filler = ('{"type":"USER_INPUT","text":"' + ("x" * 2000) + '"}\n').encode("utf-8")
            fh.write(filler * 1150)  # > 2 MB prefix triggers tail fallback
            fh.write((json.dumps({"type": "CHECKPOINT"}) + "\n").encode("utf-8"))
            fh.write((json.dumps({"type": "TOOL_RESULT", "output": "Z" * 350_000}) + "\n").encode("utf-8"))
        off, comp = _scan_transcript_compaction(str(tr), 0)
        self.assertTrue(comp)
        self.assertEqual(off, tr.stat().st_size)

        # Once a PLANNER_RESPONSE runs after CHECKPOINT, a fresh offset=0 scan must not re-fire compaction.
        with tr.open("ab") as fh:
            fh.write((json.dumps({"type": "PLANNER_RESPONSE", "input_tokens": 5_000}) + "\n").encode("utf-8"))
        off2, comp2 = _scan_transcript_compaction(str(tr), 0)
        self.assertFalse(comp2)
        self.assertEqual(off2, tr.stat().st_size)

    def test_recall_overflow_index_compact_mode_and_pipe_sanitization(self) -> None:
        for idx in range(1, 16):
            add_lesson(
                self.vault,
                "Alpha_App",
                f"PipeCanary {idx:02d} | branch\tcheck \u202e extra",
                symptom=f"PipeCanary failure mode {idx:02d} " + ("detail " * 80),
                root_cause=f"Root cause {idx:02d} in module_{idx:02d}.py",
                guardrail=f"Always guard PipeCanary {idx:02d}",
                archetype="TRAP" if idx <= 5 else "NOTE",
            )

        rec = recall(self.vault, "PipeCanary", project="Alpha_App", char_budget=3200, top_k=6)
        self.assertEqual(rec["status"], "ok")
        self.assertFalse(rec["compact"])
        self.assertGreater(rec["count"], 0)
        self.assertTrue(all("truncated" in item for item in rec["results"]))
        self.assertGreater(len(rec["overflow_index"]), 0)
        self.assertLessEqual(len(rec["overflow_index"]), 6)

        packed_short_ids = {r["chunk_id"].split(":")[2] for r in rec["results"] if r["chunk_id"].count(":") >= 3}
        for row in rec["overflow_index"]:
            parts = row.split("|", 5)
            self.assertEqual(len(parts), 6, msg=row)
            self.assertNotIn(parts[0], packed_short_ids)
            self.assertNotIn("\n", row)
            self.assertNotIn("\t", row)
            self.assertNotIn("\u202e", row)
            # Title pipes sanitized to slashes so split('|') never breaks.
            self.assertEqual(row.count("|"), 5)

        cmp_rec = recall(self.vault, "PipeCanary", project="Alpha_App", compact=True)
        self.assertTrue(cmp_rec["compact"])
        self.assertEqual(cmp_rec["results"], [])
        self.assertEqual(cmp_rec["overflow_index"], [])
        self.assertGreaterEqual(len(cmp_rec["index"]), 15)
        self.assertIn(", compact):", cmp_rec["ledger_memory_line"])

        cmp_limited = recall(self.vault, "PipeCanary", project="Alpha_App", compact=True, top_k=4)
        self.assertEqual(len(cmp_limited["index"]), 4)

        cmp_empty = recall(self.vault, "   ", project="Alpha_App", compact=True)
        self.assertEqual(cmp_empty["index"], [])
        self.assertEqual(cmp_empty["overflow_index"], [])

    def test_overflow_floor_survives_power_law_bm25_spike_on_top1(self) -> None:
        # Pinned TRAP with high multi-term density creates a large #1 BM25 spike;
        # valid overflow hits after packed[-1] must NOT be starved by #1's outlier score.
        add_lesson(
            self.vault,
            "Alpha_App",
            "SpikeCanary SpikeCanary exact multi-term SpikeCanary invariant",
            symptom="SpikeCanary SpikeCanary critical trap " + ("SpikeCanary " * 25),
            root_cause="SpikeCanary power-law BM25 spike",
            guardrail="Keep overflow floor anchored to packed[-1]",
            status="pinned",
            archetype="TRAP",
        )
        for idx in range(1, 10):
            add_lesson(
                self.vault,
                "Alpha_App",
                f"Secondary note {idx:02d} mentioning SpikeCanary",
                symptom=f"Secondary symptom {idx:02d} with SpikeCanary context " + ("details " * 90),
                root_cause=f"Cause {idx:02d}",
                guardrail=f"Guardrail {idx:02d}",
                status="active",
                archetype="NOTE",
            )
        rec = recall(self.vault, "SpikeCanary", project="Alpha_App", char_budget=3200, top_k=4)
        self.assertGreater(len(rec["results"]), 0)
        self.assertGreater(len(rec["overflow_index"]), 0)

    def test_default_budget_dry_parity(self) -> None:
        self.assertEqual(DEFAULT_CHAR_BUDGET, 8000)
        parser = build_parser()
        args_rec = parser.parse_args(["memory", "recall", "foo"])
        args_ks = parser.parse_args(["memory", "kickstart", "--project", "Alpha_App"])
        args_pf = parser.parse_args(["memory", "preflight", "--project", "Alpha_App", "--file", "a.py"])
        self.assertEqual(args_rec.budget, 8000)
        self.assertEqual(args_ks.budget, 8000)
        self.assertEqual(args_pf.budget, 8000)
        self.assertFalse(args_rec.compact)
        self.assertIsNone(args_rec.top_k)

    def test_mcp_memory_root_home_fallback_without_shadowing_project(self) -> None:
        fake_home = self.tmp_path / "fake_home"
        home_vault = fake_home / "home_memory"
        init_memory(home_vault)
        (fake_home / ".homunculus.json").write_text(json.dumps({"memory_dir": str(home_vault)}), encoding="utf-8")

        proj_ws = self.tmp_path / "proj_ws"
        proj_vault = proj_ws / "proj_memory"
        proj_repo = proj_ws / "repo"
        proj_repo.mkdir(parents=True)
        init_memory(proj_vault)
        (proj_ws / ".homunculus.json").write_text(json.dumps({"memory_dir": "proj_memory"}), encoding="utf-8")

        unrelated_cwd = self.tmp_path / "unrelated"
        unrelated_cwd.mkdir()

        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("HOMUNCULUS_CONFIG", None)
            os.environ.pop("HOMUNCULUS_MEMORY_ROOT", None)
            with mock.patch.object(Path, "home", return_value=fake_home), mock.patch.object(Path, "cwd", return_value=unrelated_cwd):
                # 1. Workspace-less call falls back cleanly to ~/.homunculus.json
                res_home = dispatch_tool_call("homunculus_memory", {"action": "audit"})
                self.assertEqual(res_home["status"], "ok", msg=res_home)
                self.assertEqual(Path(res_home["memory_root"]).resolve(), home_vault.resolve())

                # 2. Project repo_path hint strictly takes precedence (zero multi-vault shadowing)
                res_proj = dispatch_tool_call("homunculus_memory", {"action": "audit", "repo_path": str(proj_repo)})
                self.assertEqual(res_proj["status"], "ok", msg=res_proj)
                self.assertEqual(Path(res_proj["memory_root"]).resolve(), proj_vault.resolve())

    def test_handoff_summary_yaml_safety_and_list_limit_with_deep_rewind(self) -> None:
        hostile_sum = 'Fixed parser: "quoted"\n---\nentity: hacked\nvrf_receipt: VRF-ffffffffffff ' + ("Z" * 200)
        res = save_handoff(
            self.vault,
            "Alpha_App",
            summary=hostile_sum,
            title="Handoff 00",
            body="Body 00",
        )
        loaded = read_handoff_file(self.vault, Path(res["handoff_file"]))
        self.assertEqual(loaded["entity"], "Entity_Alpha")
        self.assertNotEqual(loaded["vrf_receipt"], "VRF-ffffffffffff")
        self.assertLessEqual(len(loaded["summary"]), 140)
        self.assertIn("Fixed parser:", loaded["summary"])
        self.assertNotIn("\n", loaded["summary"])

        # Add 24 more handoffs (25 total) to verify default limit=20 + unbounded deep rewind.
        oldest_name = Path(res["handoff_file"]).name
        for i in range(1, 25):
            save_handoff(
                self.vault,
                "Alpha_App",
                summary=f"Milestone {i:02d} summary line",
                title=f"Handoff {i:02d}",
                body=f"Body for milestone {i:02d}",
                update_hub_pointer=False,
            )

        mcp_default = dispatch_tool_call(
            "homunculus_memory",
            {"action": "list_handoffs", "memory_root": str(self.vault), "project": "Alpha_App"},
        )
        self.assertEqual(mcp_default["count"], 20)
        self.assertEqual(mcp_default["total_handoffs"], 25)
        self.assertTrue(mcp_default["truncated"])
        self.assertTrue(mcp_default["handoffs"][0]["summary"].startswith("Milestone "))

        mcp_all = dispatch_tool_call(
            "homunculus_memory",
            {"action": "list_handoffs", "memory_root": str(self.vault), "project": "Alpha_App", "limit": 0},
        )
        self.assertEqual(mcp_all["count"], 25)
        self.assertFalse(mcp_all["truncated"])

        # Deep rewind past limit=20 still resolves the oldest handoff (#25).
        resolved_old = resolve_handoff_file(self.vault, "Alpha_App", handoff_file=oldest_name)
        self.assertIsNotNone(resolved_old)
        self.assertEqual(resolved_old.name, oldest_name)

        ks = kickstart(self.vault, "Alpha_App", handoff_file=oldest_name)
        self.assertEqual(len(ks["available_handoffs"]), 10)
        self.assertEqual(ks["total_handoffs"], 25)
        self.assertEqual(ks["handoff"]["file"], oldest_name)

    def test_hook_lean_compaction_resync_and_fresh_ledger_gate(self) -> None:
        state_dir = self.tmp_path / "hook_state_root"
        art_dir = self.tmp_path / "brain_conv"
        (art_dir / "scratch").mkdir(parents=True)
        tr_file = self.tmp_path / "transcript.jsonl"
        tr_file.write_text("", encoding="utf-8")

        def _append_tr(obj: dict) -> None:
            with tr_file.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(obj) + "\n")

        base_payload = {
            "hookEventName": "PreInvocation",
            "conversationId": "conv-ctx-test-01",
            "transcriptPath": str(tr_file),
            "artifactDirectoryPath": str(art_dir),
            "modelName": "claude-sonnet-4",
            "invocationNum": 0,
            "cwd": str(self.tmp_path),
        }

        with mock.patch.dict(os.environ, {"HOMUNCULUS_HOOK_STATE_DIR": str(state_dir)}, clear=False):
            # Turn 1: emits normal status banner, never emits CONTEXT PRESSURE.
            rc1, out1 = handle_hook_payload(base_payload)
            self.assertEqual(rc1, 0)
            msg1 = out1["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("HOMUNCULUS=READY", msg1)
            self.assertNotIn("CONTEXT PRESSURE", msg1)

            # High-token turns stay completely silent (no automatic 140K/220K nag).
            for cache_tok in (80_000, 150_000, 350_000, 450_000):
                _append_tr({"type": "PLANNER_RESPONSE", "input_tokens": 10_000, "cache_read_tokens": cache_tok})
                rc_hi, out_hi = handle_hook_payload(base_payload)
                self.assertEqual(rc_hi, 0)
                self.assertEqual(out_hi, {})

            # Compaction #1 WITHOUT working_ledger.md -> re-emits HOMUNCULUS=READY (no POST-COMPACT, no WEEKLY CLEANUP).
            _append_tr({"type": "CHECKPOINT"})
            rc_c1, out_c1 = handle_hook_payload(base_payload)
            self.assertEqual(rc_c1, 0)
            msg_c1 = out_c1["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("HOMUNCULUS=READY", msg_c1)
            self.assertNotIn("[HOMUNCULUS POST-COMPACT]", msg_c1)
            self.assertNotIn("[HOMUNCULUS WEEKLY CLEANUP]", msg_c1)

            # Turn 2 after compaction is completely silent.
            _append_tr({"type": "PLANNER_RESPONSE", "input_tokens": 18_000, "cache_read_tokens": 0})
            rc_t2, out_t2 = handle_hook_payload(base_payload)
            self.assertEqual(rc_t2, 0)
            self.assertEqual(out_t2, {})

            # User deliberately writes scratch/working_ledger.md -> Compaction #2 emits READY + POST-COMPACT.
            ledger = art_dir / "scratch" / "working_ledger.md"
            ledger.write_text("### [W01] TRAP — Keep WAL busy_timeout=5000\n", encoding="utf-8")
            future_t1 = time.time() + 10.0
            os.utime(ledger, (future_t1, future_t1))
            _append_tr({"type": "CHECKPOINT"})
            rc_c2, out_c2 = handle_hook_payload(base_payload)
            self.assertEqual(rc_c2, 0)
            msg_c2 = out_c2["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("HOMUNCULUS=READY", msg_c2)
            self.assertIn("[HOMUNCULUS POST-COMPACT]", msg_c2)
            self.assertIn("working_ledger.md", msg_c2)

            # Compaction #3 WITHOUT updating working_ledger.md -> emits READY ONLY (no stale ledger boomerang).
            _append_tr({"type": "PLANNER_RESPONSE", "input_tokens": 20_000, "cache_read_tokens": 0})
            _append_tr({"type": "CHECKPOINT"})
            rc_c3, out_c3 = handle_hook_payload(base_payload)
            self.assertEqual(rc_c3, 0)
            msg_c3 = out_c3["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("HOMUNCULUS=READY", msg_c3)
            self.assertNotIn("[HOMUNCULUS POST-COMPACT]", msg_c3)

            # User updates working_ledger.md after Compaction #3 -> Compaction #4 surfaces it again.
            ledger.write_text("### [W02] WIN — Epoch 3 anchors\n", encoding="utf-8")
            future_t2 = future_t1 + 20.0
            os.utime(ledger, (future_t2, future_t2))
            _append_tr({"type": "PLANNER_RESPONSE", "input_tokens": 22_000, "cache_read_tokens": 0})
            _append_tr({"type": "CHECKPOINT"})
            rc_c4, out_c4 = handle_hook_payload(base_payload)
            self.assertEqual(rc_c4, 0)
            msg_c4 = out_c4["injectSteps"][0]["systemMessage"]["systemMessage"]
            self.assertIn("HOMUNCULUS=READY", msg_c4)
            self.assertIn("[HOMUNCULUS POST-COMPACT]", msg_c4)

            # Claude Code SessionStart source="compact" emits clean banner only (no dead artifactDirectoryPath lookup).
            rc_cc, out_cc = handle_hook_payload({
                "hook_event_name": "SessionStart",
                "source": "compact",
                "artifact_directory_path": str(art_dir),
                "cwd": str(self.tmp_path),
            })
            self.assertEqual(rc_cc, 0)
            self.assertIn("HOMUNCULUS=READY", str(out_cc))
            self.assertNotIn("[HOMUNCULUS POST-COMPACT]", str(out_cc))

    def test_scan_transcript_compaction_partial_line_and_planner_reset(self) -> None:
        tr = self.tmp_path / "cc_tr.jsonl"
        tr.write_text(
            json.dumps({
                "type": "assistant",
                "message": {"usage": {"input_tokens": 1200, "cache_read_input_tokens": 150000}},
            }) + "\n" + '{"type": "system", "subtype": "compact_',  # incomplete trailing line
            encoding="utf-8",
        )
        off1, comp1 = _scan_transcript_compaction(str(tr), 0)
        self.assertFalse(comp1)
        # Complete the partial compact_boundary line -> detected incrementally.
        with tr.open("a", encoding="utf-8") as fh:
            fh.write('boundary"}\n')
        off2, comp2 = _scan_transcript_compaction(str(tr), off1)
        self.assertGreater(off2, off1)
        self.assertTrue(comp2)
        # A subsequent PLANNER_RESPONSE in the same scan resets compaction status.
        with tr.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"type": "PLANNER_RESPONSE", "input_tokens": 1000}) + "\n")
        off3, comp3 = _scan_transcript_compaction(str(tr), off1)
        self.assertGreater(off3, off2)
        self.assertFalse(comp3)

    def test_status_note_zero_rank_drift_and_multiline_reason_sanitized(self) -> None:
        r_note = add_lesson(
            self.vault,
            "Alpha_App",
            title="Table Padding Reminder",
            symptom="Markdown columns had uneven spacing.",
            root_cause="Manual doc formatting.",
            guardrail="Align table pipes neatly.",
            archetype="NOTE",
            scope="docs",
        )
        lid = r_note["lesson_id"]
        add_lesson(
            self.vault,
            "Alpha_App",
            title="Hook Compaction Guard Invariant",
            symptom="Hook lost offset on large transcripts.",
            root_cause="Fixed tail window missed usage lines.",
            guardrail="Use progressive tail windows in hook.py.",
            archetype="TRAP",
            files=["src/hook.py"],
        )

        rec_before = [(r["chunk_id"], r["score"]) for r in recall(self.vault, "hook.py compaction guard", project="Alpha_App")["results"]]
        pf_before = [(r["chunk_id"], r["score"]) for r in preflight(self.vault, "Alpha_App", "src/hook.py")["related_lessons"]]

        # 10 cleanup cycles with hot keywords, filenames, and embedded newlines must cause zero rank/file drift.
        for cycle in range(1, 11):
            set_lesson_status(
                self.vault,
                "Alpha_App",
                lid,
                "active",
                reason=f"Cycle {cycle} hygiene check\nVerified against `src/hook.py` compaction guard SecretLineToken.",
            )

        rec_after = [(r["chunk_id"], r["score"]) for r in recall(self.vault, "hook.py compaction guard", project="Alpha_App")["results"]]
        pf_after = [(r["chunk_id"], r["score"]) for r in preflight(self.vault, "Alpha_App", "src/hook.py")["related_lessons"]]
        self.assertEqual(rec_before, rec_after)
        self.assertEqual(pf_before, pf_after)
        self.assertFalse(any(lid in cid for cid, _ in rec_after))
        self.assertFalse(any(lid in cid for cid, _ in pf_after))

        # Archiving preserves human-readable reason in display body while keeping reason text out of FTS5.
        set_lesson_status(self.vault, "Alpha_App", lid, "archived", reason="Superseded by ArchiveReasonMagicToken.")
        rec_arch = recall(self.vault, "Table Padding Reminder", project="Alpha_App", include_archived=True)
        self.assertTrue(any("ArchiveReasonMagicToken" in r["body"] for r in rec_arch["results"] if lid in r["chunk_id"]))
        rec_token = recall(self.vault, "ArchiveReasonMagicToken SecretLineToken", project="Alpha_App", include_archived=True)
        self.assertEqual(rec_token["count"], 0)

    def test_per_chunk_vector_preservation_and_selective_eviction(self) -> None:
        a1 = add_lesson(
            self.vault, "Alpha_App", title="First Vector Lesson",
            symptom="Symptom one.", root_cause="Cause one.", guardrail="Guardrail one.", archetype="TRAP",
        )
        a2 = add_lesson(
            self.vault, "Alpha_App", title="Second Vector Lesson",
            symptom="Symptom two.", root_cause="Cause two.", guardrail="Guardrail two.", archetype="WIN",
        )
        ll_path = self.vault / "Projects" / "Alpha_App" / "Alpha_App_Lessons_Learned.md"
        rel = "Projects/Alpha_App/Alpha_App_Lessons_Learned.md"

        with MemoryIndex(self.vault) as idx:
            idx.sync()
            rows = idx.conn.execute("SELECT chunk_id, body_sha256 FROM chunks WHERE rel_path = ?", (rel,)).fetchall()
            self.assertEqual(len(rows), 2)
            blob = pack_vector([0.25, 0.5, 0.75, 1.0])
            for r in rows:
                idx.conn.execute(
                    "INSERT INTO chunks_vec (chunk_id, body_sha256, model_id, dims, vec_blob) VALUES (?,?,?,?,?)",
                    (r["chunk_id"], r["body_sha256"], "test-embed", 4, blob),
                )
            idx.conn.commit()

        def _vec_ids() -> set[str]:
            with MemoryIndex(self.vault) as idx:
                idx.sync()
                return {r[0] for r in idx.conn.execute("SELECT v.chunk_id FROM chunks_vec v JOIN chunks c ON c.chunk_id=v.chunk_id WHERE c.rel_path=?", (rel,))}

        init_ids = _vec_ids()
        self.assertEqual(len(init_ids), 2)

        # 1. Frontmatter touch + blank line shift preserves 2/2 cached vectors.
        orig = ll_path.read_text(encoding="utf-8")
        ll_path.write_text(orig.replace("last_synced:", "last_synced:", 1) + "\n\n", encoding="utf-8")
        self.assertEqual(_vec_ids(), init_ids)

        # 2. Adding a Status Note preserves 2/2 cached vectors (single-source indexable_body hash).
        set_lesson_status(self.vault, "Alpha_App", a1["lesson_id"], "active", reason="Confirmed active.")
        self.assertEqual(_vec_ids(), init_ids)

        # 3. Editing lesson 1's actual body evicts ONLY lesson 1 while preserving lesson 2.
        ll_path.write_text(ll_path.read_text(encoding="utf-8").replace("Guardrail one.", "Guardrail one UPDATED."), encoding="utf-8")
        after_edit = _vec_ids()
        self.assertEqual(len(after_edit), 1)
        self.assertTrue(any(a2["lesson_id"] in cid for cid in after_edit))

        # 4. Archiving lesson 2 evicts lesson 2.
        set_lesson_status(self.vault, "Alpha_App", a2["lesson_id"], "archived", reason="Retired.")
        self.assertEqual(len(_vec_ids()), 0)

    def test_handoff_zero_boomerang_already_archived_and_quarantine_zone(self) -> None:
        r1 = add_lesson(
            self.vault, "Alpha_App", title="Retired Old Lesson",
            symptom="Old trap.", root_cause="Old tool.", guardrail="Old rule.", archetype="TRAP",
        )
        r2 = add_lesson(
            self.vault, "Alpha_App", title="Active Current Lesson",
            symptom="Live trap.", root_cause="Live cause.", guardrail="Keep active.", archetype="TRAP",
        )
        set_lesson_status(self.vault, "Alpha_App", r1["lesson_id"], "archived", reason="Retired before handoff.")

        ho = save_handoff(
            self.vault,
            "Alpha_App",
            title="Plain Handoff With Cleanup",
            summary="Retired old rule cleanly.",
            body=(
                "# Alpha_App Handoff\n\n"
                f"## Active Guardrails\n- `{r2['lesson_id']}` remains live.\n\n"
                f"## Cleanup\n- Archived `{r1['lesson_id']}` during wrap-up.\n\n"
                "<!-- QUARANTINE-ZONE:START -->\n"
                "- Speculative mention of `LL-999` and `future/unbuilt_mod.py`.\n"
                "<!-- QUARANTINE-ZONE:END -->\n"
            ),
            vrf_receipt="VRF-1234567890ab",
        )
        self.assertEqual(ho["memory_anchors"], [r2["lesson_id"]])
        self.assertEqual(ho["referenced_files"], [])

        # read_handoff_file & kickstart must trust saved snapshot (no boomerang on r1 or LL-999).
        loaded = read_handoff_file(self.vault, Path(ho["handoff_file"]))
        self.assertEqual(loaded["memory_anchors"], [r2["lesson_id"]])
        ks1 = kickstart(self.vault, "Alpha_App")
        self.assertEqual(ks1["interim_changes"]["changed_or_missing_anchors"], [])

        # Archiving r2 AFTER the handoff MUST still trigger ARCHIVED_SINCE_HANDOFF.
        set_lesson_status(self.vault, "Alpha_App", r2["lesson_id"], "archived", reason="Archived post-handoff.")
        ks2 = kickstart(self.vault, "Alpha_App")
        flagged = {c["anchor"]: c["flag"] for c in ks2["interim_changes"]["changed_or_missing_anchors"]}
        self.assertEqual(flagged.get(r2["lesson_id"]), "ARCHIVED_SINCE_HANDOFF")

    def test_cross_entity_audit_catches_relative_windows_wikilink_and_ignores_fences(self) -> None:
        init_project(self.vault, "Beta_Client", entity="Entity_Beta", compartment="private")
        alpha_hub = self.vault / "Projects" / "Alpha_App" / "Alpha_App.md"
        base_text = alpha_hub.read_text(encoding="utf-8")

        # 1. Fenced code block examples must NOT false-trigger.
        alpha_hub.write_text(
            base_text + "\n```markdown\n[example](../Beta_Client/Beta_Client.md)\n[[Beta_Client]]\n```\n",
            encoding="utf-8",
        )
        aud_clean = audit_vault(self.vault)
        self.assertEqual(aud_clean["error_count"], 0)

        # 2. Sibling relative `../Beta_Client/...` link MUST be caught.
        alpha_hub.write_text(base_text + "\nSee [bad](../Beta_Client/Beta_Client.md).\n", encoding="utf-8")
        aud_rel = audit_vault(self.vault)
        self.assertTrue(any(f["code"] == "CROSS_ENTITY_LINK" for f in aud_rel["findings"]))

        # 3. Windows backslash `..\Beta_Client\...` link MUST be caught on POSIX & Windows.
        alpha_hub.write_text(base_text + "\nSee [bad](..\\Beta_Client\\Beta_Client.md).\n", encoding="utf-8")
        aud_win = audit_vault(self.vault)
        self.assertTrue(any(f["code"] == "CROSS_ENTITY_LINK" for f in aud_win["findings"]))

        # 4. Obsidian `[[Beta_Client]]` wikilink MUST be caught.
        alpha_hub.write_text(base_text + "\nSee [[Beta_Client_Notes]].\n", encoding="utf-8")
        aud_wl = audit_vault(self.vault)
        self.assertTrue(any(f["code"] == "CROSS_ENTITY_LINK" for f in aud_wl["findings"]))

    def test_weekly_cleanup_sunday_to_monday_lifecycle_and_hook_isolation(self) -> None:
        import datetime as dt

        state_root = self.tmp_path / "hook_state_root"
        hook_state_dir = state_root / "hook_state"
        db_file = self.vault / ".cache" / "memory_fts.db"
        if db_file.exists():
            db_file.unlink()

        # 1. Sunday night first run initializes clean baseline silently (0 SQLite created, 0 Day-1 nag).
        sun_w50 = dt.datetime(2026, 12, 13, 23, 55, 0)
        r0 = check_weekly_cleanup(self.vault, state_dir=hook_state_dir, now=sun_w50)
        self.assertFalse(r0["pending"])
        self.assertIsNone(r0["notice"])
        self.assertFalse(db_file.exists())

        # 2. Quiet week rollover (Monday W51) with only a Handoff file added -> still silent!
        save_handoff(self.vault, "Alpha_App", summary="Quiet week bookmark", body="# Bookmark\n", update_hub_pointer=False)
        mon_w51 = dt.datetime(2026, 12, 14, 8, 30, 0)
        r_quiet = check_weekly_cleanup(self.vault, state_dir=hook_state_dir, now=mon_w51)
        self.assertFalse(r_quiet["pending"])
        self.assertIsNone(r_quiet["notice"])

        # 3. Real memory edit mid-week (Wed W51): stays silent until Monday W52!
        add_lesson(
            self.vault, "Alpha_App", title="Mid-Week Guardrail",
            symptom="Found real trap.", root_cause="Race.", guardrail="Lock properly.", archetype="TRAP",
        )
        wed_w51 = dt.datetime(2026, 12, 16, 14, 0, 0)
        r_mid = check_weekly_cleanup(self.vault, state_dir=hook_state_dir, now=wed_w51)
        self.assertFalse(r_mid["pending"])
        self.assertIsNone(r_mid["notice"])

        # 4. Next Monday morning (W52) flips pending=True with exact changed file & 0 SQLite created.
        mon_w52 = dt.datetime(2026, 12, 21, 9, 0, 0)
        r_due = check_weekly_cleanup(self.vault, state_dir=hook_state_dir, now=mon_w52)
        self.assertTrue(r_due["pending"])
        self.assertIn("[HOMUNCULUS WEEKLY CLEANUP]", str(r_due["notice"]))
        self.assertIn("Projects/Alpha_App/Alpha_App_Lessons_Learned.md", r_due["changed_files"])
        self.assertFalse(db_file.exists())

        # 5. Routine audit_vault() (e.g. pre-commit-gate) must NEVER silently clear weekly pending state.
        _ = audit_vault(self.vault)
        r_still = check_weekly_cleanup(self.vault, state_dir=hook_state_dir, now=mon_w52)
        self.assertTrue(r_still["pending"])

        # 6. Hook integration: Turn 1 reminds once; Turn 2 silent; fresh Chat #2 reminds again until ack;
        #    and a separate clean vault in the same state dir stays silent (multi-vault isolation).
        env = {"HOMUNCULUS_HOOK_STATE_DIR": str(state_root), "HOMUNCULUS_MEMORY_ROOT": str(self.vault)}
        with mock.patch.dict(os.environ, env, clear=False):
            with mock.patch("homunculus.memory.hygiene.dt.datetime") as m_dt:
                m_dt.now.return_value = mon_w52
                rc1, out1 = handle_hook_payload({
                    "hookEventName": "PreInvocation",
                    "conversationId": "wk-chat-1",
                    "cwd": str(self.tmp_path),
                })
                self.assertEqual(rc1, 0)
                msg1 = out1["injectSteps"][0]["systemMessage"]["systemMessage"]
                self.assertIn("HOMUNCULUS=READY", msg1)
                self.assertIn("[HOMUNCULUS WEEKLY CLEANUP]", msg1)

                # Turn 2 of same conversation: completely silent (never nags mid-chat).
                rc2, out2 = handle_hook_payload({
                    "hookEventName": "PreInvocation",
                    "conversationId": "wk-chat-1",
                    "cwd": str(self.tmp_path),
                })
                self.assertEqual(rc2, 0)
                self.assertEqual(out2, {})

                # Fresh Chat #2 Turn 1 while unaddressed: reminds once again.
                rc3, out3 = handle_hook_payload({
                    "hookEventName": "PreInvocation",
                    "conversationId": "wk-chat-2",
                    "cwd": str(self.tmp_path),
                })
                self.assertEqual(rc3, 0)
                self.assertIn("[HOMUNCULUS WEEKLY CLEANUP]", out3["injectSteps"][0]["systemMessage"]["systemMessage"])

                # Claude Code SessionStart (non-compact) surfaces reminder; compact does NOT.
                rc_cc, out_cc = handle_hook_payload({"hook_event_name": "SessionStart", "cwd": str(self.tmp_path)})
                self.assertEqual(rc_cc, 0)
                self.assertIn("[HOMUNCULUS WEEKLY CLEANUP]", str(out_cc))
                rc_ccc, out_ccc = handle_hook_payload({"hook_event_name": "SessionStart", "source": "compact", "cwd": str(self.tmp_path)})
                self.assertEqual(rc_ccc, 0)
                self.assertNotIn("[HOMUNCULUS WEEKLY CLEANUP]", str(out_ccc))

                # Explicit ack via MCP clears reminder and stamps fresh baseline.
                ack_res = dispatch_tool_call(
                    "homunculus_memory",
                    {"action": "weekly_cleanup", "memory_root": str(self.vault), "ack": True},
                )
                self.assertEqual(ack_res["status"], "ok")
                self.assertFalse(ack_res["pending"])

                # Fresh Chat #3 Turn 1 after ack: clean (no weekly reminder).
                rc4, out4 = handle_hook_payload({
                    "hookEventName": "PreInvocation",
                    "conversationId": "wk-chat-3",
                    "cwd": str(self.tmp_path),
                })
                self.assertEqual(rc4, 0)
                msg4 = out4["injectSteps"][0]["systemMessage"]["systemMessage"]
                self.assertIn("HOMUNCULUS=READY", msg4)
                self.assertNotIn("[HOMUNCULUS WEEKLY CLEANUP]", msg4)

        # Separate vault in same state dir never collides with first vault's state.
        vault2 = self.tmp_path / "memory_other"
        init_memory(vault2, mode="headless")
        r_other = check_weekly_cleanup(vault2, state_dir=hook_state_dir, now=mon_w52)
        self.assertFalse(r_other["pending"])

        # CLI parser parity check for `memory weekly-cleanup --ack`.
        parsed = build_parser().parse_args(["memory", "weekly-cleanup", "--ack"])
        self.assertEqual(parsed.mem_action, "weekly-cleanup")
        self.assertTrue(parsed.ack)

    def test_weekly_cleanup_plugin_data_cross_runner_parity_and_mtime_crlf_immunity(self) -> None:
        import datetime as dt

        fake_home = self.tmp_path / "fake_home"
        fake_home.mkdir(parents=True, exist_ok=True)
        fake_plugin_data = self.tmp_path / "agy_plugin_data"

        sun_w50 = dt.datetime(2026, 12, 13, 23, 55, 0)
        mon_w51 = dt.datetime(2026, 12, 14, 8, 30, 0)
        mon_w52 = dt.datetime(2026, 12, 21, 9, 0, 0)

        alpha_hub = self.vault / "Projects" / "Alpha_App" / "Alpha_App.md"
        alpha_ll = self.vault / "Projects" / "Alpha_App" / "Alpha_App_Lessons_Learned.md"

        # 1. Pure mtime touch AND CRLF<->LF line-ending conversion must NOT false-trigger Monday rollover.
        iso_state = self.tmp_path / "mtime_state"
        r_init = check_weekly_cleanup(self.vault, state_dir=iso_state, now=sun_w50)
        self.assertFalse(r_init["pending"])
        os.utime(alpha_hub, None)
        orig_ll_bytes = alpha_ll.read_bytes()
        alpha_ll.write_bytes(orig_ll_bytes.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        r_crlf = check_weekly_cleanup(self.vault, state_dir=iso_state, now=mon_w51)
        self.assertFalse(r_crlf["pending"])
        self.assertEqual(r_crlf["changed_total"], 0)
        self.assertIsNone(r_crlf["notice"])

        # Real prose edit after quiet week MUST trigger next Monday.
        alpha_hub.write_text(alpha_hub.read_text(encoding="utf-8") + "\n- Real weekly change.\n", encoding="utf-8")
        r_real = check_weekly_cleanup(self.vault, state_dir=iso_state, now=mon_w52)
        self.assertTrue(r_real["pending"])
        self.assertEqual(r_real["changed_total"], 1)
        self.assertIn("Projects/Alpha_App/Alpha_App.md", r_real["changed_files"])

        # 2. Cross-runner PLUGIN_DATA parity: hook runs with PLUGIN_DATA set while MCP/CLI ack runs without it.
        base_env = {k: v for k, v in os.environ.items() if k not in ("HOMUNCULUS_HOOK_STATE_DIR", "PLUGIN_DATA")}
        base_env["HOMUNCULUS_MEMORY_ROOT"] = str(self.vault)

        with mock.patch("homunculus.memory.hygiene.Path.home", return_value=fake_home):
            with mock.patch("homunculus.memory.hygiene.dt.datetime") as m_dt:
                # Hook initializes on Sunday with PLUGIN_DATA set.
                m_dt.now.return_value = sun_w50
                with mock.patch.dict(os.environ, {**base_env, "PLUGIN_DATA": str(fake_plugin_data)}, clear=True):
                    rc0, _ = handle_hook_payload({
                        "hookEventName": "PreInvocation",
                        "conversationId": "split-sun",
                        "cwd": str(self.tmp_path),
                    })
                    self.assertEqual(rc0, 0)

                # Edit a real file, then Monday arrives in Antigravity hook (PLUGIN_DATA set).
                alpha_hub.write_text(alpha_hub.read_text(encoding="utf-8") + "\n- Monday trigger.\n", encoding="utf-8")
                m_dt.now.return_value = mon_w51
                with mock.patch.dict(os.environ, {**base_env, "PLUGIN_DATA": str(fake_plugin_data)}, clear=True):
                    rc1, out1 = handle_hook_payload({
                        "hookEventName": "PreInvocation",
                        "conversationId": "split-mon-1",
                        "cwd": str(self.tmp_path),
                    })
                    self.assertEqual(rc1, 0)
                    msg1 = out1["injectSteps"][0]["systemMessage"]["systemMessage"]
                    self.assertIn("[HOMUNCULUS WEEKLY CLEANUP]", msg1)

                # CLI / MCP ack runs with PLUGIN_DATA UNSET.
                with mock.patch.dict(os.environ, base_env, clear=True):
                    ack_res = dispatch_tool_call(
                        "homunculus_memory",
                        {"action": "weekly_cleanup", "memory_root": str(self.vault), "ack": True},
                    )
                    self.assertEqual(ack_res["status"], "ok")
                    self.assertFalse(ack_res["pending"])

                # Next Antigravity fresh chat (PLUGIN_DATA set again) MUST see ack and stay silent!
                with mock.patch.dict(os.environ, {**base_env, "PLUGIN_DATA": str(fake_plugin_data)}, clear=True):
                    rc2, out2 = handle_hook_payload({
                        "hookEventName": "PreInvocation",
                        "conversationId": "split-mon-2",
                        "cwd": str(self.tmp_path),
                    })
                    self.assertEqual(rc2, 0)
                    msg2 = out2["injectSteps"][0]["systemMessage"]["systemMessage"]
                    self.assertIn("HOMUNCULUS=READY", msg2)
                    self.assertNotIn("[HOMUNCULUS WEEKLY CLEANUP]", msg2)

        # Weekly state lives strictly in canonical ~/.cache/homunculus/weekly (never under PLUGIN_DATA).
        self.assertTrue(any((fake_home / ".cache" / "homunculus" / "weekly").glob("cleanup_*.json")))
        self.assertFalse((fake_plugin_data / "hook_state" / "weekly").exists())

    def test_ack_weekly_cleanup_fails_closed_without_silent_tmp_fallback(self) -> None:
        # If the canonical state directory cannot be created or written (e.g., read-only sandbox),
        # ack_weekly_cleanup must raise OSError instead of silently writing a fake ack into /tmp.
        blocker = self.tmp_path / "not_a_dir_blocker"
        blocker.write_text("file-blocking-mkdir\n", encoding="utf-8")
        iso_tmp = self.tmp_path / "isolated_tmp"
        iso_tmp.mkdir()
        with mock.patch("homunculus.memory.hygiene.tempfile.gettempdir", return_value=str(iso_tmp)):
            with self.assertRaises(OSError) as ctx:
                ack_weekly_cleanup(self.vault, state_dir=blocker)
        self.assertIn("Cannot persist weekly cleanup acknowledgment", str(ctx.exception))
        self.assertFalse((iso_tmp / "homunculus_hook_state" / "weekly").exists())


if __name__ == "__main__":
    unittest.main()
