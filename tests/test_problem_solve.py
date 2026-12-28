"""Unit and adversarial fault tests for Homunculus core skill `problem-solve`."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "skills" / "core" / "problem-solve" / "scripts" / "problem_solve.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("homunculus_problem_solve_cli", SCRIPT_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PS = _load_module()


class TestProblemSolveSkill(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="homunculus_test_ps_")
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        for p in self.tmp.rglob("*"):
            try:
                p.chmod(0o700 if p.is_dir() else 0o600)
            except OSError:
                pass
        self._tmp.cleanup()

    def test_context_seed_extracts_invariants_and_quarantines(self) -> None:
        mem_root = self.tmp / "memory"
        proj_dir = mem_root / "Projects" / "Demo"
        proj_dir.mkdir(parents=True)
        (proj_dir / "Demo.md").write_text(
            "---\nproject: Demo\nentity: TestEntity\ncompartment: cleanroom\n---\n# Demo\n",
            encoding="utf-8",
        )
        (proj_dir / "Demo_Lessons_Learned.md").write_text(
            "# Demo Lessons\n\n"
            "<!-- SUBSYSTEM-INVARIANTS:START -->\n"
            "| Subsystem / Module | Must-Keep Invariants | Retired Anti-Patterns | Ref |\n"
            "| :--- | :--- | :--- | :--- |\n"
            "| `core.py` | Pure stdlib only | Never add pip deps | `core.py` |\n"
            "<!-- SUBSYSTEM-INVARIANTS:END -->\n",
            encoding="utf-8",
        )

        res = PS.context_seed(
            project="Demo",
            problem="Deadlock in worker pool",
            memory_root=mem_root,
            serial=False,
        )
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["execution_mode"], "parallel")
        self.assertEqual(res["entity"], "TestEntity")
        self.assertEqual(res["compartment"], "cleanroom")
        self.assertEqual(res["invariants_count"], 1)
        self.assertEqual(res["invariants"][0]["subsystem"], "`core.py`")

        run_dir = Path(res["run_dir"])
        self.assertTrue(run_dir.is_dir())
        # Must live adjacent to memory/, NEVER inside memory/
        self.assertNotIn(mem_root, run_dir.parents)
        self.assertEqual(run_dir.parent.parent.name, "problem_solve")
        self.assertTrue((run_dir / "run_state.json").is_file())
        self.assertTrue((run_dir / "ledger.md").is_file())
        self.assertTrue((run_dir.parent.parent / "README.md").is_file())

    def test_audit_diff_catches_masking_and_allows_declared_shim(self) -> None:
        bad_diff = "\n".join(
            [
                "+++ b/app/worker.py",
                "+x = bad_call()  # noqa: F401",
                "+except Exception: pass",
                "+time.sleep(0.25)",
                "+@unittest.skip('flaky')",
            ]
        )
        rep = PS.audit_diff_text(bad_diff)
        self.assertEqual(rep["status"], "MASKING_DETECTED")
        self.assertEqual(rep["exit_code"], 1)
        cats = {h["category"] for h in rep["masking_hits"]}
        self.assertEqual(cats, {"suppression", "swallowing", "timing_hack", "test_erosion"})

        shim_diff = "\n".join(
            [
                "+++ b/app/worker.py",
                "+val = upstream_call()  # SHIM(2026-12-07_upstream): remove when lib v2.1 ships",
                "+return val + 1",
            ]
        )
        rep_clean = PS.audit_diff_text(shim_diff)
        self.assertEqual(rep_clean["status"], "clean")
        self.assertEqual(rep_clean["exit_code"], 0)
        self.assertEqual(rep_clean["declared_shims_count"], 1)

    def _init_mini_repo(self) -> Path:
        repo = self.tmp / "mini_repo"
        repo.mkdir()
        (repo / "calc.py").write_text("def add(a: int, b: int) -> int:\n    return a - b\n", encoding="utf-8")
        (repo / "test_calc.py").write_text(
            "import unittest\n"
            "from calc import add\n\n"
            "class TestCalc(unittest.TestCase):\n"
            "    def test_add(self):\n"
            "        self.assertEqual(add(2, 3), 5)\n\n"
            "if __name__ == '__main__':\n"
            "    unittest.main()\n",
            encoding="utf-8",
        )
        subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "init"], check=True)
        return repo

    def test_sandbox_eval_parallel_zero_host_mutations_and_masking_block(self) -> None:
        repo = self._init_mini_repo()
        patches_dir = self.tmp / "patches"
        patches_dir.mkdir()

        # Candidate A: genuine root-site fix
        (patches_dir / "a_fix.patch").write_text(
            "diff --git a/calc.py b/calc.py\n"
            "--- a/calc.py\n"
            "+++ b/calc.py\n"
            "@@ -1,2 +1,2 @@\n"
            " def add(a: int, b: int) -> int:\n"
            "-    return a - b\n"
            "+    return a + b\n",
            encoding="utf-8",
        )
        # Candidate B: masking via @unittest.skip (must fail closed!)
        (patches_dir / "b_mask.patch").write_text(
            "diff --git a/test_calc.py b/test_calc.py\n"
            "--- a/test_calc.py\n"
            "+++ b/test_calc.py\n"
            "@@ -4,3 +4,4 @@ from calc import add\n"
            " class TestCalc(unittest.TestCase):\n"
            "+    @unittest.skip('hide bug')\n"
            "     def test_add(self):\n"
            "         self.assertEqual(add(2, 3), 5)\n",
            encoding="utf-8",
        )
        # Candidate C: wrong fix (fails test)
        (patches_dir / "c_wrong.patch").write_text(
            "diff --git a/calc.py b/calc.py\n"
            "--- a/calc.py\n"
            "+++ b/calc.py\n"
            "@@ -1,2 +1,2 @@\n"
            " def add(a: int, b: int) -> int:\n"
            "-    return a - b\n"
            "+    return a * b\n",
            encoding="utf-8",
        )

        run_dir = self.tmp / "run_out"
        run_dir.mkdir()
        res = PS.sandbox_eval(
            repo_dir=repo,
            candidates=[
                ("A", str(patches_dir / "a_fix.patch")),
                ("B", str(patches_dir / "b_mask.patch")),
                ("C", str(patches_dir / "c_wrong.patch")),
            ],
            command=[sys.executable, "-B", "-m", "unittest", "test_calc.py"],
            run_dir=run_dir,
            serial=False,
            timeout_s=60,
        )
        self.assertEqual(res["execution_mode"], "parallel")
        self.assertEqual(res["live_host_mutations"], 0)
        # Host repo must remain completely unmodified
        self.assertIn("return a - b", (repo / "calc.py").read_text(encoding="utf-8"))

        by_label = {c["label"]: c for c in res["candidates"]}
        self.assertEqual(by_label["A"]["status"], "pass")
        self.assertFalse(by_label["A"]["regression_alert"])
        self.assertTrue(by_label["A"]["receipt"].startswith("SBX-"))
        self.assertEqual(by_label["B"]["status"], "masking_blocked")
        self.assertEqual(by_label["C"]["status"], "failed")
        self.assertTrue(by_label["C"]["regression_alert"])
        self.assertTrue(res["any_regression_alert"])
        self.assertTrue((run_dir / "sandbox_matrix.json").is_file())

    def test_problem_solve_dir_rejected_as_verify_source(self) -> None:
        from homunculus.claims.verify import verify_target

        ps_file = self.tmp / "problem_solve" / "Demo" / "draft.md"
        ps_file.parent.mkdir(parents=True)
        ps_file.write_text("# Draft\n- Value: `42 mm`\n", encoding="utf-8")

        target = self.tmp / "report.md"
        target.write_text("# Report\n- Value: `42 mm`\n", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "PROBLEM_SOLVE_SOURCE_REJECTED"):
            verify_target(target, [ps_file])

    def test_verify_stamps_vrf_and_phase_resume(self) -> None:
        src = self.tmp / "spec.md"
        src.write_text("# Spec\n- Timeout: `30 s`\n", encoding="utf-8")

        run_dir = self.tmp / "problem_solve" / "Demo" / "2026-12-07_timeout"
        run_dir.mkdir(parents=True)
        (run_dir / "run_state.json").write_text(
            json.dumps({"phase": "harden", "vrf_receipt": ""}),
            encoding="utf-8",
        )
        decision = run_dir / "decision_record.md"
        decision.write_text(
            "---\n"
            'title: "Timeout Fix"\n'
            'vrf_receipt: "UNVERIFIED"\n'
            "---\n"
            "# Decision\n"
            "- Verified timeout is `30 s`.\n",
            encoding="utf-8",
        )

        rep = PS.verify_decision_record(decision, [str(src)], run_dir=run_dir)
        self.assertEqual(rep["status"], "ok")
        self.assertTrue(rep["receipt"].startswith("VRF-"))
        self.assertIn(rep["receipt"], decision.read_text(encoding="utf-8"))

        # Post-stamp VRF registry hash must match stamped bytes (0 STALE_TARGET),
        # while subsequent tampering must still fail closed with STALE_TARGET.
        from homunculus.claims.registry import audit_receipt_staleness

        old_cache = os.environ.get("HOMUNCULUS_RECEIPT_CACHE_DIR")
        os.environ["HOMUNCULUS_RECEIPT_CACHE_DIR"] = str(self.tmp / "vrf_cache")
        try:
            vrf_repo = self.tmp / "vrf_repo"
            vrf_repo.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=str(vrf_repo), stdin=subprocess.DEVNULL, timeout=10, check=True)
            r_src = vrf_repo / "spec.md"
            r_src.write_text("# Spec\n- Timeout: `30 s`\n", encoding="utf-8")
            r_dec = vrf_repo / "decision_record.md"
            r_dec.write_text(
                '---\ntitle: "Timeout Fix"\nvrf_receipt: "UNVERIFIED"\n---\n# Decision\n- Timeout is `30 s`.\n',
                encoding="utf-8",
            )
            r_rep = PS.verify_decision_record(r_dec, [str(r_src)], repo_root=vrf_repo)
            self.assertEqual(r_rep["status"], "ok")
            self.assertIn(r_rep["receipt"], r_dec.read_text(encoding="utf-8"))
            st_fresh = audit_receipt_staleness(vrf_repo)
            self.assertTrue(st_fresh["passed"], msg=st_fresh)
            self.assertEqual(st_fresh["stale_count"], 0)
            r_dec.write_text(r_dec.read_text(encoding="utf-8") + "\nTampered: `999 s`.\n", encoding="utf-8")
            st_tampered = audit_receipt_staleness(vrf_repo)
            self.assertFalse(st_tampered["passed"])
            self.assertEqual(st_tampered["findings"][0]["state"], "STALE_TARGET")
        finally:
            if old_cache is None:
                os.environ.pop("HOMUNCULUS_RECEIPT_CACHE_DIR", None)
            else:
                os.environ["HOMUNCULUS_RECEIPT_CACHE_DIR"] = old_cache

        rc = PS.main(["--set-phase", "complete", "--run-dir", str(run_dir)])
        self.assertEqual(rc, 0)
        state = json.loads((run_dir / "run_state.json").read_text(encoding="utf-8"))
        self.assertEqual(state["phase"], "complete")
        self.assertEqual(state["vrf_receipt"], rep["receipt"])

    def test_publish_to_memory_graduates_verified_decision(self) -> None:
        mem_root = self.tmp / "memory"
        proj_dir = mem_root / "Projects" / "Demo"
        proj_dir.mkdir(parents=True)
        (proj_dir / "Demo.md").write_text(
            "---\nproject: Demo\nentity: TestEntity\ncompartment: cleanroom\n---\n# Demo\n",
            encoding="utf-8",
        )
        src = self.tmp / "spec.md"
        src.write_text("# Spec\n- Queue Timeout: `64 ms`\n", encoding="utf-8")

        run_dir = self.tmp / "problem_solve" / "Demo" / "2026-12-07_queue_limit"
        run_dir.mkdir(parents=True)
        (run_dir / "run_state.json").write_text(json.dumps({"phase": "harden"}), encoding="utf-8")

        # 1. Unverified claim must fail closed and publish NOTHING to memory/
        bad_decision = run_dir / "bad_decision.md"
        bad_decision.write_text(
            "---\nproject: Demo\nentity: TestEntity\nvrf_receipt: \"UNVERIFIED\"\n---\n"
            "# Queue Decision\n- Fabricated timeout is `999 ms`.\n",
            encoding="utf-8",
        )
        bad_rep = PS.verify_decision_record(
            bad_decision,
            [str(src)],
            run_dir=run_dir,
            publish_memory_root=mem_root,
            project="Demo",
            slug="queue_limit_bad",
        )
        self.assertEqual(bad_rep["status"], "failed")
        self.assertNotIn("published_path", bad_rep)
        self.assertFalse((proj_dir / "Decisions").exists())

        # 2. Verified claim graduates into memory/Projects/Demo/Decisions/ and is searchable via FTS5
        good_decision = run_dir / "decision_record.md"
        good_decision.write_text(
            "---\n"
            'title: "Queue Limit Hardening"\n'
            'project: "Demo"\n'
            'entity: "TestEntity"\n'
            'compartment: "cleanroom"\n'
            'vrf_receipt: "UNVERIFIED"\n'
            "---\n"
            "# Queue Limit Hardening Decision\n\n"
            "### `PS-20261207` [active] [TRADE-OFF] — Queue Limit Hardening\n"
            "- Chosen S1 preserves the verified `64 ms` queue timeout with zero regressions.\n",
            encoding="utf-8",
        )
        good_rep = PS.verify_decision_record(
            good_decision,
            [str(src)],
            run_dir=run_dir,
            publish_memory_root=mem_root,
            project="Demo",
            slug="queue_limit_hardening",
        )
        self.assertEqual(good_rep["status"], "ok")
        pub_path = Path(good_rep["published_path"])
        self.assertTrue(pub_path.is_file())
        self.assertEqual(pub_path.parent.resolve(), (proj_dir / "Decisions").resolve())
        self.assertIn(good_rep["receipt"], pub_path.read_text(encoding="utf-8"))

    def test_redteam_masking_evasion_vectors_and_clean_controls(self) -> None:
        # 1. Multi-line except/pass swallowing
        r1 = PS.audit_diff_text("+++ b/app/core.py\n+try:\n+    risky()\n+except Exception:\n+    pass\n")
        self.assertEqual(r1["status"], "MASKING_DETECTED")
        self.assertEqual(r1["masking_hits"][0]["category"], "swallowing")

        # 2. Inline self.skipTest
        r2 = PS.audit_diff_text("+++ b/tests/test_app.py\n+    self.skipTest('broken')\n")
        self.assertEqual(r2["status"], "MASKING_DETECTED")
        self.assertEqual(r2["masking_hits"][0]["category"], "test_erosion")

        # 3. SHIM(...) must NEVER excuse test_erosion
        r3 = PS.audit_diff_text("+++ b/tests/test_app.py\n+@unittest.skip('broken')  # SHIM(fake-1): later\n")
        self.assertEqual(r3["status"], "MASKING_DETECTED")
        self.assertEqual(r3["masking_hits"][0]["category"], "test_erosion")

        # 4. Net assertion deletion in test file
        r4 = PS.audit_diff_text("+++ b/tests/test_app.py\n-    self.assertEqual(x, 1)\n+    _ = x\n")
        self.assertEqual(r4["status"], "MASKING_DETECTED")
        self.assertEqual(r4["masking_hits"][0]["category"], "test_erosion_deletion")

        # 5. Shell swallowing via 2>/dev/null || :
        r5 = PS.audit_diff_text("+++ b/scripts/run.sh\n+python3 check.py 2>/dev/null || :\n")
        self.assertEqual(r5["status"], "MASKING_DETECTED")

        # 6. Clean control: refactored test with equal assertions + genuine error handling must PASS
        clean_diff = (
            "+++ b/tests/test_app.py\n"
            "-    self.assertEqual(x, 1)\n"
            "+    self.assertEqual(x, 2)\n"
            "+++ b/app/core.py\n"
            "+try:\n"
            "+    risky()\n"
            "+except ValueError as exc:\n"
            "+    raise RuntimeError('context') from exc\n"
        )
        rc = PS.audit_diff_text(clean_diff)
        self.assertEqual(rc["status"], "clean")

    def test_redteam_path_traversal_cross_entity_fts5_zero_chunks_and_base_warning(self) -> None:
        mem_root = self.tmp / "vault" / "memory"
        proj_dir = mem_root / "Projects" / "Demo"
        proj_dir.mkdir(parents=True)
        (proj_dir / "Demo.md").write_text(
            "---\nproject: Demo\nentity: TestEntity\ncompartment: cleanroom\n---\n# Demo\n",
            encoding="utf-8",
        )
        src = self.tmp / "spec.md"
        src.write_text("# Spec\n- Latency: `12 ms`\n", encoding="utf-8")

        # 1. Path traversal blocked
        with self.assertRaisesRegex(ValueError, "INVALID_PROJECT_NAME"):
            PS.context_seed(project="../../escaped", problem="x", memory_root=mem_root)

        # 2. Cross-entity graduation blocked
        cross = self.tmp / "cross.md"
        cross.write_text(
            "---\nproject: Demo\nentity: OtherEntity\nvrf_receipt: \"UNVERIFIED\"\n---\n"
            "### `PS-20261207` [active] [TRADE-OFF] — Cross\n- Latency is `12 ms`.\n",
            encoding="utf-8",
        )
        r_cross = PS.verify_decision_record(
            cross, [str(src)], entity="OtherEntity", publish_memory_root=mem_root, project="Demo", slug="cross"
        )
        self.assertEqual(r_cross["status"], "CROSS_ENTITY_GRADUATION_BLOCKED")
        self.assertEqual(r_cross["exit_code"], 1)

        # 4. BASE already passing emits base_already_passed_warning
        repo = self._init_mini_repo()
        (repo / "calc.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-am", "fix"], check=True)
        noop = self.tmp / "noop.patch"
        noop.write_text(
            "diff --git a/calc.py b/calc.py\n--- a/calc.py\n+++ b/calc.py\n@@ -1,2 +1,3 @@\n"
            " def add(a: int, b: int) -> int:\n+    # comment\n     return a + b\n",
            encoding="utf-8",
        )
        r_base = PS.sandbox_eval(
            repo_dir=repo,
            candidates=[("BASE", "BASE"), ("A", str(noop))],
            command=[sys.executable, "-B", "-m", "unittest", "test_calc.py"],
            serial=False,
        )
        self.assertTrue(r_base["base_already_passed_warning"])
        self.assertFalse(r_base["repro_verified"])

    def test_redteam_round2_day_to_day_vectors(self) -> None:
        # 1. Context-line ` except Exception:` followed by `+        pass`
        r_ctx = PS.audit_diff_text(
            "+++ b/app/worker.py\n"
            "@@ -10,4 +10,4 @@ def run():\n"
            "     try:\n"
            "         work()\n"
            "     except Exception:\n"
            "-        handle_error()\n"
            "+        pass\n"
        )
        self.assertEqual(r_ctx["status"], "MASKING_DETECTED")
        self.assertEqual(r_ctx["masking_hits"][0]["category"], "swallowing")

        # 2. Tautological assertion weakening
        r_taut = PS.audit_diff_text(
            "+++ b/tests/test_worker.py\n"
            "-        self.assertEqual(resp['status'], 'ok')\n"
            "+        self.assertTrue(True)\n"
        )
        self.assertEqual(r_taut["status"], "MASKING_DETECTED")
        self.assertEqual(r_taut["masking_hits"][0]["category"], "test_erosion")

        # 3. Secret leak in candidate patch (never echoed raw; synthetic token built at runtime)
        fake_pat = "ghp_" + ("1234567890abcdef" * 2) + "1234"
        r_sec = PS.audit_diff_text(
            f"+++ b/app/cfg.py\n+TOKEN = '{fake_pat}'\n"
        )
        self.assertEqual(r_sec["status"], "MASKING_DETECTED")
        self.assertEqual(r_sec["masking_hits"][0]["category"], "secret_leak")
        self.assertEqual(r_sec["masking_hits"][0]["text"], "<REDACTED_SECRET_MATCH>")

        # 4. Same-day Decision Record non-clobbering (_2 suffix)
        mem_root = self.tmp / "vault2" / "memory"
        proj_dir = mem_root / "Projects" / "Demo"
        proj_dir.mkdir(parents=True)
        (proj_dir / "Demo.md").write_text(
            "---\nproject: Demo\nentity: TestEntity\ncompartment: cleanroom\n---\n# Demo\n",
            encoding="utf-8",
        )
        src = self.tmp / "spec2.md"
        src.write_text("# Spec\n- Limit: `10 ms`\n- Limit2: `20 ms`\n", encoding="utf-8")
        d1 = self.tmp / "d1.md"
        d1.write_text(
            "---\nproject: Demo\nentity: TestEntity\nvrf_receipt: \"UNVERIFIED\"\n---\n"
            "### `PS-20261207` [active] [TRADE-OFF] — First\n- Limit is `10 ms`.\n",
            encoding="utf-8",
        )
        d2 = self.tmp / "d2.md"
        d2.write_text(
            "---\nproject: Demo\nentity: TestEntity\nvrf_receipt: \"UNVERIFIED\"\n---\n"
            "### `PS-20261207` [active] [TRADE-OFF] — Second\n- Limit2 is `20 ms`.\n",
            encoding="utf-8",
        )
        p1 = PS.verify_decision_record(d1, [str(src)], publish_memory_root=mem_root, project="Demo", slug="same")
        p2 = PS.verify_decision_record(d2, [str(src)], publish_memory_root=mem_root, project="Demo", slug="same")
        self.assertEqual(p1["status"], "ok")
        self.assertEqual(p2["status"], "ok")
        self.assertNotEqual(p1["published_path"], p2["published_path"])
        self.assertTrue(p2["published_path"].endswith("_2.md"))

        # 5. BASE failing + real winner -> status=='ok', exit_code==0, repro_verified==True;
        #    plus duplicate label rejection and test-only patch warning
        repo = self._init_mini_repo()
        real_fix = self.tmp / "real_fix.patch"
        real_fix.write_text(
            "diff --git a/calc.py b/calc.py\n"
            "--- a/calc.py\n"
            "+++ b/calc.py\n"
            "@@ -1,2 +1,2 @@\n"
            " def add(a: int, b: int) -> int:\n"
            "-    return a - b\n"
            "+    return a + b\n",
            encoding="utf-8",
        )
        test_only = self.tmp / "test_only.patch"
        test_only.write_text(
            "diff --git a/test_calc.py b/test_calc.py\n"
            "--- a/test_calc.py\n"
            "+++ b/test_calc.py\n"
            "@@ -4,3 +4,3 @@ class TestCalc(unittest.TestCase):\n"
            "     def test_add(self):\n"
            "-        self.assertEqual(add(2, 3), 5)\n"
            "+        self.assertEqual(add(2, 3), -1)\n",
            encoding="utf-8",
        )
        r_win = PS.sandbox_eval(
            repo_dir=repo,
            candidates=[("BASE", "BASE"), ("A_real", str(real_fix))],
            command=[sys.executable, "-B", "-m", "unittest", "test_calc.py"],
            serial=False,
        )
        self.assertEqual(r_win["status"], "ok")
        self.assertEqual(r_win["exit_code"], 0)
        self.assertTrue(r_win["repro_verified"])
        self.assertEqual(r_win["winning_candidates"], ["A_real"])

        r_to = PS.sandbox_eval(
            repo_dir=repo,
            candidates=[("BASE", "BASE"), ("B_test_only", str(test_only))],
            command=[sys.executable, "-B", "-m", "unittest", "test_calc.py"],
            serial=False,
        )
        by_lbl = {c["label"]: c for c in r_to["candidates"]}
        self.assertTrue(by_lbl["B_test_only"]["test_only_patch_warning"])
        self.assertEqual(r_to["winning_candidates"], [])

        r_dup = PS.sandbox_eval(
            repo_dir=repo,
            candidates=[("A", str(real_fix)), ("a", str(test_only))],
            command=[sys.executable, "-B", "-m", "unittest", "test_calc.py"],
            serial=False,
        )
        self.assertEqual(r_dup["status"], "error")
        self.assertEqual(r_dup["exit_code"], 2)

    def test_host_state_digest_detects_tracked_and_untracked_mutations(self) -> None:
        repo = self._init_mini_repo()
        d0 = PS._host_state_digest(repo)
        self.assertEqual(d0, PS._host_state_digest(repo))

        # Tracked modification must change digest
        (repo / "calc.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
        d1 = PS._host_state_digest(repo)
        self.assertNotEqual(d0, d1)

        # Untracked file addition must change digest
        (repo / "stray.txt").write_text("oops\n", encoding="utf-8")
        d2 = PS._host_state_digest(repo)
        self.assertNotEqual(d1, d2)

        # Non-git fallback must also detect mutations
        nongit = self.tmp / "nongit_dir"
        nongit.mkdir()
        (nongit / "a.txt").write_text("v1\n", encoding="utf-8")
        nd0 = PS._host_state_digest(nongit)
        (nongit / "a.txt").write_text("v2\n", encoding="utf-8")
        self.assertNotEqual(nd0, PS._host_state_digest(nongit))

    def test_problem_solve_end_to_end_from_readonly_installed_plugin(self) -> None:
        from scripts.install import install_homunculus

        inst_dir = self.tmp / "installed_homunculus"
        res_inst = install_homunculus("antigravity", ["core"], target_dir=inst_dir, dev_mode=False)
        self.assertIn("problem-solve", res_inst["skills"])

        installed_cli = inst_dir / "skills" / "problem-solve" / "scripts" / "problem_solve.py"
        installed_skill = inst_dir / "skills" / "problem-solve" / "SKILL.md"
        self.assertTrue(installed_cli.is_file())
        self.assertTrue(installed_skill.is_file())
        skill_text = installed_skill.read_text(encoding="utf-8")
        self.assertIn("skills/problem-solve/scripts/problem_solve.py", skill_text)
        self.assertNotIn("skills/core/problem-solve/scripts/problem_solve.py", skill_text)

        mem_root = self.tmp / "ro_vault" / "memory"
        proj_dir = mem_root / "Projects" / "RoDemo"
        proj_dir.mkdir(parents=True)
        (proj_dir / "RoDemo.md").write_text(
            "---\nproject: RoDemo\nentity: RoEnt\ncompartment: cleanroom\n---\n# RoDemo\n",
            encoding="utf-8",
        )
        repo = self._init_mini_repo()

        # 1. --context-seed from read-only installed plugin
        p_seed = subprocess.run(
            [
                sys.executable,
                "-B",
                str(installed_cli),
                "--context-seed",
                "--project",
                "RoDemo",
                "--problem",
                "wrong sum",
                "--repo",
                str(repo),
                "--memory-root",
                str(mem_root),
                "--json",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=True,
        )
        d_seed = json.loads(p_seed.stdout)
        self.assertEqual(d_seed["status"], "ok")
        run_dir = Path(d_seed["run_dir"])

        # 2. --sandbox-eval from read-only installed plugin (BASE fails, A_fix passes)
        a_patch = self.tmp / "ro_a.patch"
        a_patch.write_text(
            "diff --git a/calc.py b/calc.py\n"
            "--- a/calc.py\n"
            "+++ b/calc.py\n"
            "@@ -1,2 +1,2 @@\n"
            " def add(a: int, b: int) -> int:\n"
            "-    return a - b\n"
            "+    return a + b\n",
            encoding="utf-8",
        )
        p_sbx = subprocess.run(
            [
                sys.executable,
                "-B",
                str(installed_cli),
                "--sandbox-eval",
                "--repo",
                str(repo),
                "--run-dir",
                str(run_dir),
                "--candidate",
                "BASE=BASE",
                "--candidate",
                f"A={a_patch}",
                "--cmd",
                sys.executable,
                "-B",
                "-m",
                "unittest",
                "test_calc.py",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=True,
        )
        d_sbx = json.loads(p_sbx.stdout)
        self.assertEqual(d_sbx["status"], "ok")
        self.assertTrue(d_sbx["repro_verified"])
        self.assertEqual(d_sbx["winning_candidates"], ["A"])
        self.assertEqual(d_sbx["live_host_mutations"], 0)

        # 3. --verify --publish-to-memory from read-only installed plugin
        src = self.tmp / "ro_spec.md"
        src.write_text("# Spec\n- Latency: `15 ms`\n", encoding="utf-8")
        dec = run_dir / "decision_record.md"
        dec.write_text(
            "---\nproject: RoDemo\nentity: RoEnt\ncompartment: cleanroom\nvrf_receipt: \"UNVERIFIED\"\n---\n"
            "### `PS-20261208` [active] [TRADE-OFF] — Calc Sum Fix\n"
            "- Chosen A preserves `15 ms` budget with 0 regressions.\n",
            encoding="utf-8",
        )
        p_vrf = subprocess.run(
            [
                sys.executable,
                "-B",
                str(installed_cli),
                "--verify",
                str(dec),
                "--publish-to-memory",
                "--project",
                "RoDemo",
                "--memory-root",
                str(mem_root),
                "--run-dir",
                str(run_dir),
                "--sources",
                str(src),
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=True,
        )
        d_vrf = json.loads(p_vrf.stdout)
        self.assertEqual(d_vrf["status"], "ok")
        self.assertTrue(d_vrf["receipt"].startswith("VRF-"))
        self.assertTrue(Path(d_vrf["published_path"]).is_file())

    def test_v2_vault_context_seed_invariants_and_decision_graduation(self) -> None:
        from homunculus.memory.recall import audit_vault
        from homunculus.memory.store import init_project, init_vault, write_memory_note

        v2_vault = self.tmp / "memory-v2"
        repo_dir = self.tmp / "v2_demo_repo"
        repo_dir.mkdir(parents=True)
        init_vault(v2_vault)
        init_project(v2_vault, "V2Demo", entity="Alchemical3D", compartment="public", repo_path=str(repo_dir))

        inv_note = write_memory_note(
            v2_vault,
            project="V2Demo",
            title="Stdlib only runtime",
            body="Core runtime must stay 100% Python stdlib with zero pip dependencies.",
            note_type="invariant",
            status="pinned",
            files=["homunculus/config.py"],
        )
        trap_note = write_memory_note(
            v2_vault,
            project="V2Demo",
            title="Symlink escape guard",
            body="Never follow symlinks outside vault root.",
            note_type="trap",
            status="pinned",
            files=["homunculus/memory/store.py"],
        )
        write_memory_note(
            v2_vault,
            project="V2Demo",
            title="Unpinned active note",
            body="Not pinned, so context_seed invariants must not include it.",
            note_type="decision",
            status="active",
        )

        seeded = PS.context_seed(
            project="V2Demo",
            problem="Timeout in worker pool",
            memory_root=v2_vault,
            serial=True,
        )
        self.assertEqual(seeded["status"], "ok")
        self.assertEqual(seeded["entity"], "Alchemical3D")
        self.assertEqual(seeded["compartment"], "public")
        self.assertEqual(seeded["invariants_count"], 2)
        # Invariants precede traps; active notes are excluded
        self.assertEqual(seeded["invariants"][0]["id"], inv_note.id)
        self.assertEqual(seeded["invariants"][1]["id"], trap_note.id)
        self.assertIn("`homunculus/config.py`", seeded["invariants"][0]["subsystem"])

        run_dir = Path(seeded["run_dir"])
        state = json.loads((run_dir / "run_state.json").read_text(encoding="utf-8"))
        self.assertEqual(Path(state["repo_dir"]).resolve(), repo_dir.resolve())
        q_readme = (run_dir.parent.parent / "README.md").read_text(encoding="utf-8")
        self.assertIn('homunculus_memory(action="remember")', q_readme)
        self.assertNotIn('homunculus_memory(action="add")', q_readme)

        # Cross-entity graduation into v2 vault MUST fail closed against `_project.md`
        src = self.tmp / "v2_spec.md"
        src.write_text("# Spec\n- Budget: `12 ms`\n", encoding="utf-8")
        bad_dec = run_dir / "bad_entity_decision.md"
        bad_dec.write_text(
            '---\nproject: V2Demo\nentity: ForeignCorp\ncompartment: public\nvrf_receipt: "UNVERIFIED"\n---\n'
            "### Foreign Decision\n- Keeps latency under `12 ms`.\n",
            encoding="utf-8",
        )
        rep_blk = PS.verify_decision_record(
            bad_dec,
            [str(src)],
            publish_memory_root=v2_vault,
            project="V2Demo",
        )
        self.assertEqual(rep_blk["status"], "CROSS_ENTITY_GRADUATION_BLOCKED", msg=rep_blk)

        # Valid graduation writes a schema-valid v2 atomic memory note passing `audit_vault()` with 0 problems
        good_dec = run_dir / "decision_record.md"
        good_dec.write_text(
            '---\nproject: V2Demo\nentity: Alchemical3D\ncompartment: public\nvrf_receipt: "UNVERIFIED"\n---\n'
            "### Worker Pool Timeout Fix\n- Keeps latency under `12 ms`.\n",
            encoding="utf-8",
        )
        rep_ok = PS.verify_decision_record(
            good_dec,
            [str(src)],
            run_dir=run_dir,
            publish_memory_root=v2_vault,
            project="V2Demo",
            slug="worker_pool_timeout",
        )
        self.assertEqual(rep_ok["status"], "ok", msg=rep_ok)
        pub_path = Path(rep_ok["published_path"])
        self.assertTrue(pub_path.is_file())
        self.assertEqual(pub_path.parent.resolve(), (v2_vault / "projects" / "V2Demo" / "memories").resolve())
        pub_txt = pub_path.read_text(encoding="utf-8")
        self.assertIn(rep_ok["receipt"], pub_txt)
        self.assertIn("type: decision", pub_txt)

        aud = audit_vault(v2_vault)
        self.assertEqual(aud["problem_count"], 0, msg=aud)
        self.assertEqual(aud["unlisted_files"], [], msg=aud)
        self.assertEqual(aud["note_count"], 4)

        # Edge cases: UTF-8 BOM pinned note is read, symlinked memory file is skipped, and same-title distinct decisions get distinct IDs
        bom_note = v2_vault / "projects" / "V2Demo" / "memories" / "2026-12-23_bom-inv.md"
        bom_note.write_bytes(
            b"\xef\xbb\xbf---\nid: MEM-11223344\ntitle: \"BOM invariant\"\ntype: invariant\nstatus: pinned\n"
            b"entity: Alchemical3D\ncompartment: public\nfiles:\n  - \"homunculus/claims/index.py\"\n---\n\n"
            b"BOM notes must parse cleanly.\n"
        )
        outside = self.tmp / "outside_secret.md"
        outside.write_text(
            "---\nid: MEM-99999999\ntitle: \"Escaped\"\ntype: invariant\nstatus: pinned\n---\nSecret.\n",
            encoding="utf-8",
        )
        sym_note = v2_vault / "projects" / "V2Demo" / "memories" / "2026-12-23_sym.md"
        os.symlink(outside, sym_note)
        try:
            inv_after = PS._extract_subsystem_invariants(v2_vault, "V2Demo")
            inv_ids = [r.get("id") for r in inv_after]
            self.assertIn("MEM-11223344", inv_ids)
            self.assertNotIn("MEM-99999999", inv_ids)
        finally:
            sym_note.unlink()

        # Distinct body with identical title + source receipt must NOT trigger duplicate_id in audit_vault
        good_dec2 = run_dir / "decision_record_v2.md"
        good_dec2.write_text(
            '---\nproject: V2Demo\nentity: Alchemical3D\ncompartment: public\nvrf_receipt: "UNVERIFIED"\n---\n'
            "### Worker Pool Timeout Fix\n- Keeps latency under `12 ms` via bounded queue drain.\n",
            encoding="utf-8",
        )
        rep_ok2 = PS.verify_decision_record(
            good_dec2,
            [str(src)],
            run_dir=run_dir,
            publish_memory_root=v2_vault,
            project="V2Demo",
            slug="worker_pool_timeout",
        )
        self.assertEqual(rep_ok2["status"], "ok", msg=rep_ok2)
        self.assertNotEqual(rep_ok2["published_path"], rep_ok["published_path"])
        aud2 = audit_vault(v2_vault)
        self.assertEqual(aud2["problem_count"], 0, msg=aud2)
        self.assertEqual(aud2["note_count"], 6)

        # CLI --context-seed without --memory-root auto-resolves HOMUNCULUS_MEMORY_ROOT (M3)
        cli_script = REPO_ROOT / "skills" / "core" / "problem-solve" / "scripts" / "problem_solve.py"
        cli_env = dict(os.environ)
        cli_env["HOMUNCULUS_MEMORY_ROOT"] = str(v2_vault)
        p_auto = subprocess.run(
            [
                sys.executable,
                "-B",
                str(cli_script),
                "--context-seed",
                "--project",
                "V2Demo",
                "--problem",
                "Auto vault resolution check",
                "--json",
            ],
            cwd=str(repo_dir),
            env=cli_env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=True,
        )
        d_auto = json.loads(p_auto.stdout)
        self.assertEqual(d_auto["entity"], "Alchemical3D")
        self.assertGreaterEqual(d_auto["invariants_count"], 3)
        self.assertFalse((repo_dir / ".problem_solve_quarantine").exists())
        self.assertEqual(Path(d_auto["run_dir"]).resolve().parent.parent, (v2_vault.parent / "problem_solve").resolve())


if __name__ == "__main__":
    unittest.main()
