"""Wave 2.2 regression & red-team tests in Homunculus:
- W2.2b: MCP homunculus_memory(action='handoff', body_file=...) parity + fail-closed guards (missing, >512KB, credential files)
- W2.2c: homunculus_verify PEP 515 underscore numeric literals (80_000 == 80,000), forbid/disallow WARNING_ACK_RE,
         and red-team hallucination check confirming fail-closed integrity.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from homunculus.claims import verify_target
from homunculus.mcp_stdio import dispatch_tool_call as _dispatch_tool
from homunculus.memory import init_memory, init_project


class TestWave22HandoffAndVerify(unittest.TestCase):
    def setUp(self) -> None:
        self._td = tempfile.TemporaryDirectory(prefix="hom_w22_")
        self.root = Path(self._td.name)

    def tearDown(self) -> None:
        self._td.cleanup()

    def test_w22b_mcp_handoff_body_file_ingestion_and_guards(self) -> None:
        mem_root = self.root / "memory"
        init_memory(mem_root, mode="headless")
        init_project(mem_root, project="DemoProj", entity="DemoEnt", compartment="cleanroom")

        draft = self.root / "handoff_draft.md"
        draft.write_text("# Session Handoff\n\n- Active Goal: Verify Wave 2.2 body_file ingestion.\n", encoding="utf-8")

        res = _dispatch_tool(
            "homunculus_memory",
            {
                "action": "handoff",
                "memory_root": str(mem_root),
                "project": "DemoProj",
                "title": "Wave 2.2 Handoff",
                "summary": "Ingested from disk via body_file",
                "body_file": str(draft),
                "head_sha": "abcdef123456",
            },
        )
        self.assertEqual(res.get("status"), "ok")
        saved_path = Path(res["handoff_file"])
        self.assertTrue(saved_path.is_file())
        saved_txt = saved_path.read_text(encoding="utf-8")
        self.assertIn("Verify Wave 2.2 body_file ingestion.", saved_txt)

        # Red-team 1: credential filename (.env / prod.env) MUST fail closed
        env_file = self.root / "prod.env"
        env_file.write_text("SECRET=abc123\n", encoding="utf-8")
        with self.assertRaises(ValueError) as cm_env:
            _dispatch_tool(
                "homunculus_memory",
                {"action": "handoff", "memory_root": str(mem_root), "project": "DemoProj", "body_file": str(env_file)},
            )
        self.assertIn("blocked credential", str(cm_env.exception))

        # Red-team 2: missing body_file MUST fail closed
        with self.assertRaises(ValueError) as cm_miss:
            _dispatch_tool(
                "homunculus_memory",
                {"action": "handoff", "memory_root": str(mem_root), "project": "DemoProj", "body_file": str(self.root / "missing.md")},
            )
        self.assertIn("does not exist", str(cm_miss.exception))

        # Red-team 3: oversized (> 512 KB) body_file MUST fail closed
        big = self.root / "huge.md"
        big.write_text("a" * (520 * 1024), encoding="utf-8")
        with self.assertRaises(ValueError) as cm_big:
            _dispatch_tool(
                "homunculus_memory",
                {"action": "handoff", "memory_root": str(mem_root), "project": "DemoProj", "body_file": str(big)},
            )
        self.assertIn("512 KB", str(cm_big.exception))

    def test_w22c_verify_pep515_underscores_warning_synonyms_and_hallucination_guard(self) -> None:
        repo = self.root / "repo"
        (repo / "src").mkdir(parents=True)
        (repo / "docs").mkdir(parents=True)
        src_py = repo / "src" / "guard.py"
        src_py.write_text(
            "# NEVER allow arbitrary shell commands here.\n"
            "SYNC_LIMIT_BYTES = 80_000\n"
            "MAX_CHUNK_BYTES = 20_480\n",
            encoding="utf-8",
        )

        # Valid doc using comma-grouped numbers (80,000 / 20,480) and 'forbidden' synonym -> PASS
        good_md = repo / "docs" / "good.md"
        good_md.write_text(
            "# Guard Spec\n\n"
            "- Arbitrary shell commands are strictly forbidden (`src/guard.py#L1`).\n"
            "- Sync cap is `80,000` bytes and chunk floor is `20,480` bytes (`src/guard.py#L2-L3`).\n",
            encoding="utf-8",
        )
        res_good = verify_target(good_md, [src_py], repo_root=repo, no_cache=True)
        self.assertEqual(res_good["exit_code"], 0, f"Unexpected failures: {res_good}")
        self.assertEqual(res_good["unbacked_count"], 0)
        self.assertTrue(str(res_good.get("receipt", "")).startswith("VRF-"))

        # Red-team hallucinated number (99,999) MUST still fail closed!
        bad_md = repo / "docs" / "bad.md"
        bad_md.write_text(
            "# Guard Spec\n\n- Sync cap is `99,999` bytes (`src/guard.py#L2`).\n",
            encoding="utf-8",
        )
        res_bad = verify_target(bad_md, [src_py], repo_root=repo, no_cache=True)
        self.assertNotEqual(res_bad["exit_code"], 0)
        self.assertGreaterEqual(res_bad["unbacked_count"], 1)

    def test_w23b_audit_bundle_spill_caps_large_findings_and_preserves_small_audits(self) -> None:
        import json
        import os
        from unittest import mock
        from homunculus.mcp_stdio import _maybe_spill_audit_bundle

        # Small audit (<= 20 findings) -> untouched, no bundle_path
        small = {"status": "ok", "finding_count": 2, "findings": [{"severity": "LOW", "file": "a.py"}, {"severity": "HIGH", "file": "b.py"}]}
        out_small = _maybe_spill_audit_bundle("boundary_worktree", small)
        self.assertEqual(out_small, small)
        self.assertNotIn("truncated_inline", out_small)

        # Large audit (>4 KB, 60 findings) -> spills full 60 to disk, surfaces CRITICAL/HIGH first in top 20!
        big = {
            "status": "FAILED",
            "finding_count": 60,
            "findings": (
                [{"severity": "LOW", "rule": "HINT", "file": f"logs/run_{i}.txt", "detail": "x" * 60} for i in range(58)]
                + [
                    {"severity": "HIGH", "rule": "BOUNDARY", "file": "docs/notes.md", "detail": "Cross-entity"},
                    {"severity": "CRITICAL", "rule": "SECRET", "file": "scripts/deploy.py", "detail": "Token leak"},
                ]
            ),
        }
        cache_dir = self.root / "audit_cache"
        with mock.patch.dict(os.environ, {"HOMUNCULUS_AUDIT_CACHE_DIR": str(cache_dir)}):
            out_big = _maybe_spill_audit_bundle("boundary_worktree", big)
        self.assertTrue(out_big.get("truncated_inline"))
        self.assertEqual(out_big.get("inline_count"), 20)
        self.assertEqual(out_big.get("total_count"), 60)
        self.assertEqual(len(out_big["findings"]), 20)
        self.assertEqual(out_big["findings"][0]["severity"], "CRITICAL")
        self.assertEqual(out_big["findings"][1]["severity"], "HIGH")
        bp = Path(out_big["bundle_path"])
        self.assertTrue(bp.is_file())
        full_saved = json.loads(bp.read_text(encoding="utf-8"))
        self.assertEqual(len(full_saved["findings"]), 60)


if __name__ == "__main__":
    unittest.main()
