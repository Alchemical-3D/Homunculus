"""Red-team, receipt-integrity, and CoW sandbox verification tests for Homunculus v2 claim verification."""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from homunculus.claims import audit_receipt_staleness, verify_target
from homunculus.claims.auditor import print_human_report, verify_target_inprocess
from homunculus.sandbox import run_dry_run


class TestHomunculusV2ClaimsRedTeam(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="homunculus_v2_claims_rt_")
        self.tmp_path = Path(self._tmp.name)
        self.receipt_cache = self.tmp_path / "receipt_cache"
        self.receipt_cache.mkdir()
        self._env_patch = mock.patch.dict(
            os.environ,
            {"HOMUNCULUS_RECEIPT_CACHE_DIR": str(self.receipt_cache)},
        )
        self._env_patch.start()

    def tearDown(self) -> None:
        self._env_patch.stop()
        self._tmp.cleanup()

    def _make_clean_repo(self, name: str = "repo") -> tuple[Path, Path]:
        repo = self.tmp_path / name
        repo.mkdir(parents=True, exist_ok=True)
        src = repo / "spec.cfg"
        src.write_text(
            "# Authoritative hardware spec\n"
            "supply_rail: 24 V\n"
            "shutdown_speed: 0\n"
            "current_limit: 2 A\n",
            encoding="utf-8",
        )
        return repo, src

    def test_vrf01_failed_verification_never_emits_or_records_receipt(self) -> None:
        repo, src = self._make_clean_repo()
        good = repo / "good.md"
        good.write_text(
            "# Good Spec\n\n"
            "Supply rail in `spec.cfg#L2-L2` is `24 V` with `current_limit: 2 A` (`spec.cfg#L4-L4`) "
            "and power [CALC: 24V * 2A = 48W].\n",
            encoding="utf-8",
        )
        bad = repo / "bad.md"
        bad.write_text(
            "# Bad Spec\n\n"
            "Supply rail in `spec.cfg#L2-L2` is `48 V`.\n"
            "[TBD: supply tolerance]\n",
            encoding="utf-8",
        )

        res_ok = verify_target(good, [src], repo_root=repo, strict_provenance=True, fail_on_tbd=True, no_cache=True)
        self.assertEqual(res_ok["status"], "ok", msg=res_ok)
        self.assertEqual(res_ok["exit_code"], 0)
        self.assertRegex(res_ok["receipt"], r"^VRF-[0-9a-f]{12}$")
        self.assertTrue(res_ok["registry"]["recorded"])

        # Negative doc against identical source MUST emit empty receipt and recorded=False
        res_bad = verify_target(bad, [src], repo_root=repo, strict_provenance=True, fail_on_tbd=True, no_cache=True)
        self.assertEqual(res_bad["status"], "failed", msg=res_bad)
        self.assertEqual(res_bad["exit_code"], 1)
        self.assertEqual(res_bad["receipt"], "")
        self.assertFalse(res_bad["registry"]["recorded"])
        self.assertGreaterEqual(res_bad["unbacked_count"], 1)
        self.assertEqual(res_bad["tbd_count"], 1)

        # Good doc's registry entry remains intact and fresh
        stale_check = audit_receipt_staleness(repo)
        self.assertTrue(stale_check["passed"], msg=stale_check)
        self.assertEqual(stale_check["fresh_count"], 1)

    def test_vrf02_fail_on_tbd_blocks_receipt_and_registry(self) -> None:
        repo, src = self._make_clean_repo()
        tbd_doc = repo / "draft.md"
        tbd_doc.write_text(
            "# Draft\n\n"
            "Supply rail in `spec.cfg#L2-L2` is `24 V`.\n"
            "Fuse rating: [TBD: slow_blow_fuse_amps].\n",
            encoding="utf-8",
        )

        # fail_on_tbd=True -> exit_code 2, empty receipt, NOT recorded
        res_blk = verify_target(tbd_doc, [src], repo_root=repo, fail_on_tbd=True, no_cache=True)
        self.assertEqual(res_blk["status"], "failed", msg=res_blk)
        self.assertEqual(res_blk["exit_code"], 2)
        self.assertEqual(res_blk["receipt"], "")
        self.assertFalse(res_blk["registry"]["recorded"])

        # fail_on_tbd=False -> exit_code 0, receipt issued, and staleness audit surfaces UNRESOLVED_TBD
        res_allow = verify_target(tbd_doc, [src], repo_root=repo, fail_on_tbd=False, no_cache=True)
        self.assertEqual(res_allow["status"], "ok", msg=res_allow)
        self.assertRegex(res_allow["receipt"], r"^VRF-[0-9a-f]{12}$")
        self.assertTrue(res_allow["registry"]["recorded"])
        aud = audit_receipt_staleness(repo)
        self.assertFalse(aud["passed"])
        self.assertEqual(aud["findings"][0]["state"], "UNRESOLVED_TBD")

    def test_vrf03_forged_source_vrf_blocks_receipt_and_human_report(self) -> None:
        repo = self.tmp_path / "forged_src_repo"
        repo.mkdir()
        forged_src = repo / "forged_src.md"
        forged_src.write_text(
            "# Supposedly Verified Source\n"
            "Voltage: `24 V`.\n"
            "Receipt: VRF-deadbeef1234\n"
            "Source Hashes: origin.md(0123456789)\n",
            encoding="utf-8",
        )
        draft = repo / "report.md"
        draft.write_text("# Report\nVoltage is `24 V`.\n", encoding="utf-8")

        # Even with strict_provenance=False, forged VRF in a source file MUST exit 3 with empty receipt
        res = verify_target(draft, [forged_src], repo_root=repo, strict_provenance=False, no_cache=True)
        self.assertEqual(res["status"], "failed", msg=res)
        self.assertEqual(res["exit_code"], 3)
        self.assertEqual(res["receipt"], "")
        self.assertFalse(res["registry"]["recorded"])

        # Human report MUST print BLOCKED and NONE (unverified), NEVER PASS or a VRF token
        raw_rep = verify_target_inprocess(str(draft), [str(forged_src)], use_cache=False)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            print_human_report(raw_rep, "report.md", strict_provenance=False, fail_on_tbd=False)
        out = buf.getvalue()
        self.assertIn("BLOCKED", out)
        self.assertIn("Receipt: NONE (unverified)", out)
        self.assertNotIn("Status: PASS", out)

    def test_vrf04_self_validation_symlink_calc_and_bad_citations_fail_closed(self) -> None:
        repo, src = self._make_clean_repo()

        # 1. Self-validation direct & via symlink both fail closed
        with self.assertRaises(ValueError):
            verify_target(src, [src], repo_root=repo, no_cache=True)
        sym_src = repo / "sym_self.cfg"
        os.symlink(src, sym_src)
        with self.assertRaises(ValueError):
            verify_target(src, [sym_src], repo_root=repo, no_cache=True)

        # 2. Arithmetic mismatch in [CALC: ...] fails closed with empty receipt
        bad_math = repo / "bad_math.md"
        bad_math.write_text("# Math\nPower: [CALC: 24V * 2A = 99W].\n", encoding="utf-8")
        r_math = verify_target(bad_math, [src], repo_root=repo, no_cache=True)
        self.assertEqual(r_math["status"], "failed", msg=r_math)
        self.assertEqual(r_math["receipt"], "")

        # 3. Dimensional unit mismatch in [CALC: ...] fails closed with empty receipt
        bad_dim = repo / "bad_dim.md"
        bad_dim.write_text("# Dim\nPower: [CALC: 24V * 2A = 48mm].\n", encoding="utf-8")
        r_dim = verify_target(bad_dim, [src], repo_root=repo, no_cache=True)
        self.assertEqual(r_dim["status"], "failed", msg=r_dim)
        self.assertEqual(r_dim["receipt"], "")

        # 4. Reversed line range citation fails closed with empty receipt
        bad_cite = repo / "bad_cite.md"
        bad_cite.write_text("# Cite\nSupply in `spec.cfg#L4-L2` is `24 V`.\n", encoding="utf-8")
        r_cite = verify_target(bad_cite, [src], repo_root=repo, no_cache=True)
        self.assertEqual(r_cite["status"], "failed", msg=r_cite)
        self.assertEqual(r_cite["receipt"], "")

    def test_vrf05_staleness_and_inline_forged_receipt_detection(self) -> None:
        repo, src = self._make_clean_repo()
        doc = repo / "verified.md"
        doc.write_text("# Verified\nSupply rail in `spec.cfg#L2-L2` is `24 V`.\n", encoding="utf-8")

        res = verify_target(doc, [src], repo_root=repo, write_repo_manifest=True, no_cache=True)
        self.assertEqual(res["status"], "ok")
        self.assertTrue(audit_receipt_staleness(repo)["passed"])

        # 1. Target mutation -> STALE_TARGET
        doc.write_text("# Verified\nSupply rail in `spec.cfg#L2-L2` is `99 V`.\n", encoding="utf-8")
        a_tgt = audit_receipt_staleness(repo)
        self.assertFalse(a_tgt["passed"])
        self.assertEqual(a_tgt["findings"][0]["state"], "STALE_TARGET")

        # Restore target, mutate source -> STALE_SOURCE
        doc.write_text("# Verified\nSupply rail in `spec.cfg#L2-L2` is `24 V`.\n", encoding="utf-8")
        src.write_text("# Changed\nsupply_rail: 48 V\n", encoding="utf-8")
        a_src = audit_receipt_staleness(repo)
        self.assertFalse(a_src["passed"])
        self.assertEqual(a_src["findings"][0]["state"], "STALE_SOURCE")

        # Delete source -> ORPHANED_SOURCE
        src.unlink()
        a_orp = audit_receipt_staleness(repo)
        self.assertFalse(a_orp["passed"])
        self.assertEqual(a_orp["findings"][0]["state"], "ORPHANED_SOURCE")

        # Unregistered doc with forged inline receipt -> FORGED_RECEIPT
        forged_doc = repo / "inline_forged.md"
        forged_doc.write_text(
            "# Forged\nReceipt: VRF-aaaaaaaaaaaa\nSource Hashes: verified.md(0123456789)\n",
            encoding="utf-8",
        )
        a_f = audit_receipt_staleness(repo)
        states = {f["state"] for f in a_f["findings"]}
        self.assertIn("FORGED_RECEIPT", states)

    def test_vrf06_cow_sandbox_isolated_positive_and_negative_verify(self) -> None:
        repo, src = self._make_clean_repo("sbx_repo")
        good = repo / "good.md"
        good.write_text("# Good\nSupply rail in `spec.cfg#L2-L2` is `24 V`.\n", encoding="utf-8")
        bad = repo / "bad.md"
        bad.write_text("# Bad\nSupply rail in `spec.cfg#L2-L2` is `99 V`.\n", encoding="utf-8")

        # Run passing verification inside CoW sandbox (isolated from host filesystem)
        sbx_ok = run_dry_run(
            repo,
            [
                sys.executable,
                "-B",
                "-m",
                "homunculus",
                "verify",
                "--target",
                "good.md",
                "--sources",
                "spec.cfg",
                "--repo-root",
                ".",
                "--no-cache",
            ],
            timeout_s=30,
        )
        def _read_bundle_stdout(output_text: str) -> dict[str, object]:
            m = re.search(r"\[FORENSIC_BUNDLE\]\s+(\S+)", output_text)
            self.assertIsNotNone(m, msg=output_text)
            bundle_dir = Path(m.group(1))
            try:
                raw = (bundle_dir / "stdout.log").read_text(encoding="utf-8")
                json_start = raw.find("{")
                self.assertNotEqual(json_start, -1, msg=raw)
                return json.loads(raw[json_start:])
            finally:
                shutil.rmtree(bundle_dir, ignore_errors=True)

        self.assertEqual(sbx_ok["exit_code"], 0, msg=sbx_ok)
        self.assertTrue(str(sbx_ok.get("receipt") or "").startswith("SBX-"), msg=sbx_ok)
        self.assertIn("Live Host Mutations: 0", sbx_ok["output"])
        ok_payload = _read_bundle_stdout(sbx_ok["output"])
        self.assertEqual(ok_payload["status"], "ok")
        self.assertRegex(str(ok_payload["receipt"]), r"^VRF-[0-9a-f]{12}$")

        # Run failing verification inside CoW sandbox -> exit_code 1, empty receipt, recorded=False
        sbx_bad = run_dry_run(
            repo,
            [
                sys.executable,
                "-B",
                "-m",
                "homunculus",
                "verify",
                "--target",
                "bad.md",
                "--sources",
                "spec.cfg",
                "--repo-root",
                ".",
                "--no-cache",
            ],
            timeout_s=30,
        )
        self.assertEqual(sbx_bad["exit_code"], 1, msg=sbx_bad)
        self.assertIn("Live Host Mutations: 0", sbx_bad["output"])
        self.assertNotRegex(sbx_bad["output"], r"VRF-[0-9a-f]{12}")
        bad_payload = _read_bundle_stdout(sbx_bad["output"])
        self.assertEqual(bad_payload["status"], "failed")
        self.assertEqual(bad_payload["receipt"], "")
        self.assertFalse(bad_payload["registry"]["recorded"])

    def test_vrf07_json_key_suffix_units_and_entity_isolation(self) -> None:
        repo = self.tmp_path / "project_alpha"
        repo.mkdir(parents=True)
        metrics = repo / "metrics.json"
        metrics.write_text(
            json.dumps(
                {
                    "net_savings_pct": 93.7,
                    "wtok5x_billed_delta_pct": -31.6,
                    "median_standard_s": 0.01,
                    "elapsed_s": 1.25,
                    "elapsed_ms": 5.72,
                    "duration_mins": 5,
                    "delay_micros": 250,
                    "latencies_ms": [11.5, 24.0],
                    "wall_mm": 12.5,
                    "rail_vdc": 24,
                    "tokens_in": 500,
                    "tier_s": 3,
                    "stage_s": 4,
                    "option_s": 2,
                    "score_min": 80,
                    "rows_db": 50,
                    "users_us": 500,
                    "wavelength_nm": 450,
                    "power_factor_pf": 0.95,
                    "score_ml": 88,
                    "requests_lb": 20,
                    "enabled_pct": True,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        # Positive: explicit unit-bearing JSON key suffixes verify dimensioned claims cleanly
        good_doc = repo / "report.md"
        good_doc.write_text(
            "# Project Alpha Metrics\n\n"
            "- Net savings: `93.7%` (billed delta `-31.6%`, magnitude `31.6%`).\n"
            "- Median runtime: `0.01 s`, total elapsed `1.25 s`, duration `5 min`, delay `250 us`.\n"
            "- Stage latency `5.72 ms` (p95 `24.0 ms`); enclosure wall `12.5 mm` on `24 V` rail.\n",
            encoding="utf-8",
        )
        res_ok = verify_target(good_doc, [metrics], repo_root=repo, no_cache=True)
        self.assertEqual(res_ok["status"], "ok", msg=res_ok)
        self.assertRegex(res_ok["receipt"], r"^VRF-[0-9a-f]{12}$")

        # Negative 1: ambiguous suffixes (`_in`, `_min`, `_db`, `_us`, `_nm`, `_pf`, `_ml`, `_lb`, non-time `_s`, bool) MUST fail closed
        for label, bad_line in (
            ("tokens_in_inches", "Length is `500 inches`."),
            ("tier_s_seconds", "Duration is `3 s`."),
            ("stage_s_seconds", "Duration is `4 s`."),
            ("option_s_seconds", "Duration is `2 s`."),
            ("score_min_minutes", "Timeout is `80 min`."),
            ("rows_db_decibels", "Gain is `50 dB`."),
            ("users_us_micros", "Delay is `500 us`."),
            ("wavelength_nm_torque", "Torque is `450 Nm`."),
            ("power_factor_pf", "Capacitance is `0.95 pF`."),
            ("score_ml_volume", "Volume is `88 mL`."),
            ("requests_lb_mass", "Mass is `20 lb`."),
            ("bool_pct", "Enabled share is `1%`."),
        ):
            bad_doc = repo / f"bad_{label}.md"
            bad_doc.write_text(f"# Project Alpha\n\n{bad_line}\n", encoding="utf-8")
            res_bad = verify_target(bad_doc, [metrics], repo_root=repo, no_cache=True)
            self.assertEqual(res_bad["status"], "failed", msg=(label, res_bad))
            self.assertGreaterEqual(res_bad["unbacked_count"], 1, msg=(label, res_bad))
            self.assertEqual(res_bad["receipt"], "", msg=(label, res_bad))

        # Negative 2: cross-entity isolation MUST still block JSON key-suffix borrowing across distinct projects
        repo_b = self.tmp_path / "project_beta"
        repo_b.mkdir(parents=True)
        beta_metrics = repo_b / "beta_metrics.json"
        beta_metrics.write_text(json.dumps({"delta_pct": 42.5}), encoding="utf-8")
        cross_doc = repo / "cross.md"
        cross_doc.write_text(
            "# Project Alpha\n\n"
            "Project Alpha achieved `42.5%` reduction.\n",
            encoding="utf-8",
        )
        res_cross = verify_target(cross_doc, [metrics, beta_metrics], repo_root=repo, no_cache=True)
        self.assertEqual(res_cross["status"], "failed", msg=res_cross)
        self.assertEqual(res_cross["receipt"], "")
        types = [str(u.get("type", "")) for u in res_cross["unbacked_claims"]]
        self.assertTrue(any("CROSS_ENTITY_BORROWING" in t for t in types), msg=res_cross)

    def test_vrf08_v2_memory_vault_provenance_and_mem_id_indexing(self) -> None:
        vault = self.tmp_path / "memory_v2"
        proj_dir = vault / "projects" / "DemoProj"
        (proj_dir / "memories").mkdir(parents=True)
        (proj_dir / "handoffs").mkdir(parents=True)
        (vault / "global").mkdir(parents=True)
        (proj_dir / "_project.md").write_text(
            "---\nproject: DemoProj\nentity: DemoEnt\ncompartment: public\n---\n# DemoProj\n",
            encoding="utf-8",
        )
        (proj_dir / "_hardware.md").write_text(
            "---\ntype: hardware-manifest\nproject: DemoProj\nentity: DemoEnt\n---\n"
            "# Hardware Manifest\n- Supply rail: `24 V`\n",
            encoding="utf-8",
        )
        (proj_dir / "memories" / "2026-12-22_trap.md").write_text(
            "---\nid: MEM-dead1234\ntitle: \"Supply Trap\"\ntype: trap\nstatus: pinned\n"
            "entity: DemoEnt\ncompartment: public\n---\n"
            "Do not assume `48 V` rail without primary spec.\n",
            encoding="utf-8",
        )
        (proj_dir / "handoffs" / "2026-12-22_handoff.md").write_text(
            "---\nproject: DemoProj\nentity: DemoEnt\n---\n"
            "Unverified note mentioning `99 V`.\n",
            encoding="utf-8",
        )
        # Quoted `id: "MEM-..."` in global/ must also be quarantined as non-authoritative while indexing its ID
        (vault / "global" / "2026-12-22_global_trap.md").write_text(
            '---\nid: "MEM-beef5678"\ntitle: "Global Trap"\ntype: trap\nstatus: active\n'
            "entity: shared\ncompartment: private\n---\n"
            "Do not use `77 V` without a schematic.\n",
            encoding="utf-8",
        )

        # Authoritative `_hardware.md` + indexed `MEM-dead1234` and quoted `MEM-beef5678` IDs pass cleanly
        good_doc = self.tmp_path / "good_v2.md"
        good_doc.write_text(
            "# DemoProj Summary\n\n"
            "Primary supply rail is `24 V` (see `MEM-dead1234` and `MEM-beef5678`).\n",
            encoding="utf-8",
        )
        res_ok = verify_target(good_doc, [proj_dir, vault / "global"], repo_root=self.tmp_path, no_cache=True)
        self.assertEqual(res_ok["status"], "ok", msg=res_ok)
        self.assertRegex(res_ok["receipt"], r"^VRF-[0-9a-f]{12}$")

        # Non-authoritative v2 memory prose (`48 V`), handoff prose (`99 V`), and quoted global note (`77 V`) MUST fail closed
        for label, bad_val in (("memory_prose", "48 V"), ("handoff_prose", "99 V"), ("global_quoted", "77 V")):
            bad_doc = self.tmp_path / f"bad_{label}.md"
            bad_doc.write_text(f"# DemoProj\n\nRail is `{bad_val}`.\n", encoding="utf-8")
            res_bad = verify_target(bad_doc, [proj_dir, vault / "global"], repo_root=self.tmp_path, no_cache=True)
            self.assertEqual(res_bad["status"], "failed", msg=(label, res_bad))
            self.assertEqual(res_bad["receipt"], "")
            if label == "memory_prose":
                raw_rep = verify_target_inprocess(str(bad_doc), [str(proj_dir)], use_cache=False)
                hints = [str(u.get("nonauth_source", "")) for u in raw_rep.get("unbacked_claims", [])]
                self.assertTrue(any("MEM-dead1234" in h for h in hints), msg=raw_rep)


if __name__ == "__main__":
    unittest.main()
