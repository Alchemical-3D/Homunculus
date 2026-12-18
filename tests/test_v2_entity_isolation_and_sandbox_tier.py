"""Red-team tests for fail-closed vault entity isolation and honest sandbox tier reporting."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from homunculus._compat_paths import load_engine_module
from homunculus.memory import MemoryIndex, audit_vault, init_memory, init_project, kickstart, recall
from homunculus.sandbox import run_dry_run, sandbox_status


class TestEntityFirewallAndSandboxTierHonesty(unittest.TestCase):
    def test_unlisted_top_level_folders_fail_closed_no_cross_entity_bleed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            vault = Path(td) / "memory"
            init_memory(vault)
            init_project(vault, "Alpha_App", entity="Client_Alpha")
            init_project(vault, "Beta_App", entity="Client_Beta")

            # RT-01: Unlisted Briefings/ lesson WITHOUT entity frontmatter -> MUST NOT bleed into Client_Alpha/Client_Beta
            briefings = vault / "Briefings"
            briefings.mkdir()
            (briefings / "Daily_Brief.md").write_text(
                "# Daily Brief\n\n"
                "### `LL-BRIEF-01` [ACTIVE] [TRAP] — Private workstation secret zebra991\n"
                "- **Symptom / Trap:** Sensitive private detail zebra991.\n"
                "- **Root Cause:** Local private op.\n"
                "- **Guardrail:** Keep private zebra991.\n",
                encoding="utf-8",
            )

            # RT-02: Unlisted Briefings/ pinned SUBSYSTEM-INVARIANTS without entity -> MUST NOT bleed into pinned recall
            (briefings / "Pinned_Brief.md").write_text(
                "<!-- SUBSYSTEM-INVARIANTS:START -->\n"
                "| Subsystem | Must-Keep Invariants | Retired Bloat | Refs |\n"
                "| :--- | :--- | :--- | :--- |\n"
                "| **PrivateHost** | Keep secret_pin_772 isolated | None | host.py |\n"
                "<!-- SUBSYSTEM-INVARIANTS:END -->\n",
                encoding="utf-8",
            )

            # RT-03: Root-level stray Markdown file without entity -> fail closed
            (vault / "stray_notes.md").write_text(
                "### `LL-STRAY-01` [ACTIVE] [NOTE] — Stray root secret cobalt441\n"
                "- **Guardrail:** Never leak cobalt441 across clients.\n",
                encoding="utf-8",
            )

            # RT-04: Explicit entity: "shared" in custom folder -> STILL honored across entities
            (briefings / "Explicit_Shared.md").write_text(
                "---\nentity: \"shared\"\n---\n"
                "### `LL-SH-01` [ACTIVE] [NOTE] — Deliberately shared guideline aurora555\n"
                "- **Guardrail:** Shared aurora555 everywhere.\n",
                encoding="utf-8",
            )

            # RT-05: Explicit entity: "Ops_Station" in Briefings/ -> visible ONLY to Ops_Station
            (briefings / "Workstation_Only.md").write_text(
                "---\nentity: \"Ops_Station\"\n---\n"
                "### `LL-WS-01` [ACTIVE] [NOTE] — Workstation ops quartz888\n"
                "- **Guardrail:** Only Ops_Station sees quartz888.\n",
                encoding="utf-8",
            )

            # RT-06: Canonical shared shelves (Principles/, Host_Runtime/, Standards_and_Specs/, Profile/) stay shared
            (vault / "Principles" / "Engineering_Principles.md").write_text(
                "### `PRIN-01` [ACTIVE] [TRAP] — Canonical principle beacon123\n"
                "- **Transferable Rule:** Always verify beacon123.\n",
                encoding="utf-8",
            )
            hr = vault / "Host_Runtime"
            hr.mkdir(exist_ok=True)
            (hr / "Host_Runtime_Lessons.md").write_text(
                "### `LL-HR-01` [ACTIVE] [TRAP] — Host runtime rule titan321\n"
                "- **Guardrail:** Shared host rule titan321.\n",
                encoding="utf-8",
            )

            # RT-07: Project subfile omitting entity STILL inherits from Project Hub
            (vault / "Projects" / "Alpha_App" / "Alpha_App_Lessons_Learned.md").write_text(
                "### `LL-AL-01` [ACTIVE] [TRAP] — Alpha inherited lesson falcon777\n"
                "- **Guardrail:** Client_Alpha only falcon777.\n",
                encoding="utf-8",
            )

            # Verify zero cross-entity leakage into Client_Alpha or Client_Beta
            for leaked_tok in ("zebra991", "secret_pin_772", "cobalt441", "quartz888"):
                rec_a = recall(vault, leaked_tok, project="Alpha_App", embeddings_override={"enabled": False})
                self.assertEqual(rec_a["count"], 0, msg=f"Leaked {leaked_tok} into Client_Alpha: {rec_a}")
                rec_b = recall(vault, leaked_tok, project="Beta_App", embeddings_override={"enabled": False})
                self.assertEqual(rec_b["count"], 0, msg=f"Leaked {leaked_tok} into Client_Beta: {rec_b}")

            # Verify pinned kickstart for Client_Alpha does NOT pull unlisted pinned invariant
            ks_a = kickstart(vault, "Alpha_App")
            pinned_titles = " ".join(p["title"] for p in ks_a["pinned_index"])
            self.assertNotIn("PrivateHost", pinned_titles)

            # Verify explicit shared & canonical shelves STILL surface for Client_Alpha
            for shared_tok in ("aurora555", "beacon123", "titan321"):
                rec_sh = recall(vault, shared_tok, project="Alpha_App", embeddings_override={"enabled": False})
                self.assertGreaterEqual(rec_sh["count"], 1, msg=f"Canonical/explicit shared {shared_tok} missing!")

            # Verify explicit entity: Ops_Station works for Ops_Station
            rec_ws = recall(vault, "quartz888", entity="Ops_Station", embeddings_override={"enabled": False})
            self.assertEqual(rec_ws["count"], 1)

            # Verify Project subfile inherited entity="Client_Alpha" (visible to Alpha_App, blocked from Beta_App)
            self.assertEqual(recall(vault, "falcon777", project="Alpha_App", embeddings_override={"enabled": False})["count"], 1)
            self.assertEqual(recall(vault, "falcon777", project="Beta_App", embeddings_override={"enabled": False})["count"], 0)

            # Audit stays clean
            aud = audit_vault(vault)
            self.assertEqual(aud["error_count"], 0)

    def test_sandbox_tier_reporting_honest_under_fallback_and_nested_container(self) -> None:
        # RT-09: HOMUNCULUS_FORCE_COW_FALLBACK=1 must report isolated_copy & bwrap_usable=False
        with mock.patch.dict(os.environ, {"HOMUNCULUS_FORCE_COW_FALLBACK": "1"}):
            st_fb = sandbox_status()
            self.assertEqual(st_fb["status"], "ok")
            self.assertFalse(st_fb["bwrap_usable"])
            if st_fb["platform"] != "darwin":
                self.assertEqual(st_fb["backend"], "isolated_copy")

        # RT-12: bwrap binary on PATH but userns blocked (nested container simulation)
        fake_fail = mock.Mock(returncode=1)
        with mock.patch("homunculus.sandbox.runner.platform.system", return_value="Linux"), \
             mock.patch("homunculus.sandbox.runner.shutil.which", return_value="/usr/bin/bwrap"), \
             mock.patch("homunculus.sandbox.runner.subprocess.run", return_value=fake_fail):
            st_nested = sandbox_status()
            self.assertTrue(st_nested["bwrap_available"])
            self.assertFalse(st_nested["bwrap_usable"])
            self.assertEqual(st_nested["backend"], "isolated_copy")

        # RT-13: _describe_isolation_tier for darwin & forced fallback
        eng_path = Path(__file__).resolve().parent.parent / "homunculus" / "sandbox" / "_runner_engine.py"
        eng = load_engine_module("homunculus._test_sbx_eng", eng_path)
        with mock.patch.object(eng, "_is_bwrap_usable", return_value=False), mock.patch.object(eng.sys, "platform", "darwin"):
            tier, label = eng._describe_isolation_tier()
            self.assertEqual(tier, "apfs_cow")
            self.assertIn("APFS CoW fallback", label)
            self.assertNotIn("bwrap", label)

        # RT-10: Live run_dry_run under HOMUNCULUS_FORCE_COW_FALLBACK=1 reports fallback honestly & 0 host mutations
        with tempfile.TemporaryDirectory() as td:
            tgt = Path(td) / "mini_repo"
            tgt.mkdir()
            (tgt / "hello.txt").write_text("hi\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"HOMUNCULUS_FORCE_COW_FALLBACK": "1"}):
                res_fb = run_dry_run(tgt, [sys.executable, "-c", "print(123)"])
            self.assertEqual(res_fb["status"], "ok", msg=res_fb)
            self.assertNotIn("bwrap RO-root", res_fb["output"])
            self.assertIn("no namespace cage", res_fb["output"])
            self.assertIn("Live Host Mutations: 0", res_fb["output"])
            if sys.platform != "darwin":
                self.assertEqual(res_fb["isolation_tier"], "isolated_copy")


if __name__ == "__main__":
    unittest.main()
