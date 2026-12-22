"""Red-team tests for fail-closed vault entity isolation and honest sandbox tier reporting."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from homunculus.sandbox import run_dry_run, sandbox_status


class TestSandboxTierHonesty(unittest.TestCase):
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

        # RT-13: describe_isolation_tier for darwin & forced fallback
        from homunculus.sandbox import cow as eng
        with mock.patch.object(eng, "is_bwrap_usable", return_value=False), mock.patch.object(eng.sys, "platform", "darwin"):
            tier, label = eng.describe_isolation_tier()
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
