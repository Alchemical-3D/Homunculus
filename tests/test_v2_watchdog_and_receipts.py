"""Unit and adversarial tests for the Handoff-Staleness Watchdog and VRF Receipt-Staleness Registry."""

from __future__ import annotations

import concurrent.futures
import datetime as dt
import hashlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from homunculus.__main__ import main as cli_main
from homunculus.claims import audit_receipt_staleness, verify_target
from homunculus.hook import handle_hook_payload
from homunculus.mcp_stdio import dispatch_tool_call
from homunculus.memory import audit_vault, check_handoff_staleness, init_memory, init_project, save_handoff
from homunculus.safety import audit_repository


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _init_git(repo: Path) -> str:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test Engineer")
    (repo / "src").mkdir()
    (repo / "docs").mkdir()
    (repo / "src" / "config.py").write_text("MAX_RETRIES = 7\nTIMEOUT_MS = 250  # 250 ms\n", encoding="utf-8")
    (repo / "src" / "bom.csv").write_text("part,qty\nM3x8,4\n", encoding="utf-8")
    (repo / "docs" / "Spec.md").write_text(
        "# System Spec\n\nRetries: `7`, timeout: `250 ms`, fastener: `M3x8`.\n",
        encoding="utf-8",
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "init")
    return _git(repo, "rev-parse", "--short=12", "HEAD")


def _commit_n(repo: Path, n: int, prefix: str) -> str:
    for i in range(n):
        (repo / f"{prefix}_{i}.txt").write_text(f"v={i}\n", encoding="utf-8")
        _git(repo, "add", ".")
        _git(repo, "commit", "-m", f"{prefix} {i}")
    return _git(repo, "rev-parse", "--short=12", "HEAD")


def _set_inline_handoff(mem: Path, project: str, sha: str, updated: str) -> None:
    import re

    hub = mem / "Projects" / project / f"{project}.md"
    txt = hub.read_text(encoding="utf-8")
    block = (
        "<!-- SESSION-HANDOFF:START -->\n"
        f"- **Updated:** `{updated}`\n"
        f"- **HEAD SHA:** `{sha}`\n"
        "- **Summary:** Checkpoint.\n"
        "<!-- SESSION-HANDOFF:END -->"
    )
    if "<!-- SESSION-HANDOFF:START -->" in txt:
        txt = re.sub(r"<!-- SESSION-HANDOFF:START -->.*?<!-- SESSION-HANDOFF:END -->", block, txt, flags=re.DOTALL)
    else:
        txt += "\n" + block + "\n"
    hub.write_text(txt, encoding="utf-8")


class TestHandoffWatchdogAndReceiptRegistry(unittest.TestCase):
    def test_handoff_staleness_watchdog_hooks_and_audit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            mem = base / "memory"
            state_dir = base / "hook_state"
            init_memory(mem)
            for i in range(6):
                init_project(mem, f"Dummy_{i:02d}", "TestEnt", repo_path=str(base / f"dummy_{i:02d}"))

            repo = base / "ActiveProj"
            sha0 = _init_git(repo)
            init_project(mem, "ActiveProj", "TestEnt", repo_path=str(repo))
            today = dt.date.today().isoformat()
            _set_inline_handoff(mem, "ActiveProj", sha0, today)

            old_mem = os.environ.get("HOMUNCULUS_MEMORY_ROOT")
            old_st = os.environ.get("HOMUNCULUS_HOOK_STATE_DIR")
            os.environ["HOMUNCULUS_MEMORY_ROOT"] = str(mem)
            os.environ["HOMUNCULUS_HOOK_STATE_DIR"] = str(state_dir)
            try:
                def turn1(cwd_p: Path, cid: str) -> str:
                    rc, out = handle_hook_payload(
                        {
                            "hook_event_name": "PreInvocation",
                            "conversationId": cid,
                            "cwd": str(cwd_p),
                            "invocationNum": 1,
                        }
                    )
                    self.assertEqual(rc, 0)
                    steps = (out or {}).get("injectSteps", []) if isinstance(out, dict) else []
                    return str(steps[0]["systemMessage"]["systemMessage"]) if steps else ""

                # Fresh + pruned Handoffs/ -> silent
                self.assertNotIn("HANDOFF", turn1(repo, "c1"))
                (mem / "Handoffs" / "ActiveProj").mkdir(parents=True, exist_ok=True)
                self.assertNotIn("HANDOFF", turn1(repo, "c2"))

                # 1 commit ahead -> caught on Turn 1, silent on Turn 2 same chat, still warned on new fresh chat
                sha1 = _commit_n(repo, 1, "one")
                m1 = turn1(repo, "c3")
                self.assertIn("HANDOFF STALE", m1)
                self.assertIn("1 commit ahead", m1)
                self.assertIn("(main)", m1)

                rc2, out2 = handle_hook_payload(
                    {
                        "hook_event_name": "PreInvocation",
                        "conversationId": "c3",
                        "cwd": str(repo),
                        "invocationNum": 2,
                    }
                )
                self.assertEqual(rc2, 0)
                self.assertEqual(out2, {})
                self.assertIn("HANDOFF STALE", turn1(repo, "c4"))

                # Claude Code SessionStart parity
                rc_cc, out_cc = handle_hook_payload({"hook_event_name": "SessionStart", "cwd": str(repo)})
                self.assertEqual(rc_cc, 0)
                self.assertIn("HANDOFF STALE", str(out_cc))

                # Dated handoff clears staleness
                save_handoff(mem, "ActiveProj", summary="Saved", repo_head_sha=sha1)
                self.assertNotIn("HANDOFF", turn1(repo, "c5"))

                # Dirty WIP: fresh -> silent; 5 days old -> caught
                (repo / "wip.txt").write_text("wip\n", encoding="utf-8")
                self.assertNotIn("HANDOFF", turn1(repo, "c6"))
                for hf in (mem / "Handoffs" / "ActiveProj").glob("*.md"):
                    hf.unlink()
                old_d = (dt.date.today() - dt.timedelta(days=5)).isoformat()
                _set_inline_handoff(mem, "ActiveProj", sha1, old_d)
                self.assertIn("uncommitted file", turn1(repo, "c7"))
                (repo / "wip.txt").unlink()

                # Diverged branch switch -> caught with branch name
                _git(repo, "checkout", "-b", "feat/alt", sha0)
                _commit_n(repo, 1, "br")
                m_div = turn1(repo, "c8")
                self.assertIn("diverged", m_div)
                self.assertIn("feat/alt", m_div)
                self.assertEqual(check_handoff_staleness(mem, repo)["status"], "diverged")

                # Non-hook client parity via audit_vault
                aud = audit_vault(mem)
                self.assertTrue(
                    any(
                        item["project"] == "ActiveProj" and item["status"] == "diverged"
                        for item in aud["handoff_staleness"]
                    )
                )

                # Unregistered cwd & read-only hook_state dir (EROFS) -> fail-open
                scratch = base / "scratch"
                scratch.mkdir()
                self.assertNotIn("HANDOFF", turn1(scratch, "c9"))
                ro = base / "ro_state"
                ro.mkdir()
                os.chmod(ro, 0o555)
                os.environ["HOMUNCULUS_HOOK_STATE_DIR"] = str(ro)
                try:
                    self.assertIn("HANDOFF STALE", turn1(repo, "c10"))
                finally:
                    os.chmod(ro, 0o755)
            finally:
                if old_mem is None:
                    os.environ.pop("HOMUNCULUS_MEMORY_ROOT", None)
                else:
                    os.environ["HOMUNCULUS_MEMORY_ROOT"] = old_mem
                if old_st is None:
                    os.environ.pop("HOMUNCULUS_HOOK_STATE_DIR", None)
                else:
                    os.environ["HOMUNCULUS_HOOK_STATE_DIR"] = old_st

    def test_vrf_receipt_staleness_registry_and_mcp_cli_parity(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "demo_repo"
            cache_dir = base / "receipt_cache"
            _init_git(repo)
            old_rc = os.environ.get("HOMUNCULUS_RECEIPT_CACHE_DIR")
            os.environ["HOMUNCULUS_RECEIPT_CACHE_DIR"] = str(cache_dir)
            try:
                doc = repo / "docs" / "Spec.md"
                s1 = repo / "src" / "config.py"
                s2 = repo / "src" / "bom.csv"

                # 1. Default verify: zero git churn, local cache tracks clean doc without footer
                v1 = verify_target(doc, [s1, s2], repo_root=repo)
                self.assertEqual(v1["status"], "ok")
                self.assertEqual(_git(repo, "status", "--short"), "")
                a1 = dispatch_tool_call("homunculus_audit", {"mode": "vrf_staleness", "repo": str(repo)})
                self.assertEqual(a1["status"], "ok")
                self.assertEqual(a1["fresh_count"], 1)

                # 2. STALE_SOURCE via CLI parity
                s1.write_text("MAX_RETRIES = 9\nTIMEOUT_MS = 250  # 250 ms\n", encoding="utf-8")
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc_cli = cli_main(["audit", "vrf-staleness", "--repo", str(repo)])
                self.assertEqual(rc_cli, 1)
                cli_out = json.loads(buf.getvalue())
                self.assertTrue(any(f["state"] == "STALE_SOURCE" for f in cli_out["findings"]))
                s1.write_text("MAX_RETRIES = 7\nTIMEOUT_MS = 250  # 250 ms\n", encoding="utf-8")

                # 3. STALE_TARGET
                doc.write_text(
                    "# System Spec\n\nRetries: `7`, timeout: `250 ms`, fastener: `M3x8`.\nExtra: 99 mm.\n",
                    encoding="utf-8",
                )
                a3 = audit_receipt_staleness(repo)
                self.assertTrue(any(f["state"] == "STALE_TARGET" for f in a3["findings"]))
                doc.write_text("# System Spec\n\nRetries: `7`, timeout: `250 ms`, fastener: `M3x8`.\n", encoding="utf-8")

                # 4. ORPHANED_SOURCE
                s2.unlink()
                a4 = audit_receipt_staleness(repo)
                self.assertTrue(any(f["state"] == "ORPHANED_SOURCE" for f in a4["findings"]))
                s2.write_text("part,qty\nM3x8,4\n", encoding="utf-8")

                # 5. >8 sources (12 sources; mutate #11)
                many_srcs = []
                for i in range(12):
                    sf = repo / "src" / f"mod_{i:02d}.py"
                    sf.write_text(f"VAL_{i} = {100 + i}\n", encoding="utf-8")
                    many_srcs.append(sf)
                doc_many = repo / "docs" / "Many.md"
                doc_many.write_text("# Many\n\nValue 11 is `111`.\n", encoding="utf-8")
                self.assertEqual(verify_target(doc_many, many_srcs, repo_root=repo)["status"], "ok")
                many_srcs[11].write_text("VAL_11 = 999\n", encoding="utf-8")
                am = audit_receipt_staleness(repo)
                self.assertTrue(any(f["state"] == "STALE_SOURCE" and "Many.md" in f["target"] for f in am["findings"]))

                # 6. MCP & CLI parity: fail_on_tbd returns exit_code=2 and audit flags UNRESOLVED_TBD
                doc_tbd = repo / "docs" / "WithTBD.md"
                doc_tbd.write_text("# Draft\n\nRetries: `7`. Torque: [TBD: confirm Nm].\n", encoding="utf-8")
                vt_strict = dispatch_tool_call(
                    "homunculus_verify",
                    {"target": str(doc_tbd), "sources": [str(s1)], "repo_root": str(repo), "fail_on_tbd": True},
                )
                self.assertEqual(vt_strict["exit_code"], 2)
                self.assertEqual(vt_strict["status"], "failed")
                at = audit_receipt_staleness(repo)
                self.assertTrue(any(f["state"] == "UNRESOLVED_TBD" and "WithTBD.md" in f["target"] for f in at["findings"]))

                # 7. Opt-in cleanroom repo manifest: CI clone works & zero external/private path leak
                priv_dir = base / "PrivateClient_SecretVault"
                priv_dir.mkdir()
                priv_src = priv_dir / "client_specs.md"
                priv_src.write_text("Secret spec: 42 mm\n", encoding="utf-8")
                doc_ext = repo / "docs" / "ExtRef.md"
                doc_ext.write_text("# Ext\n\nRetries: `7`. Width: `42 mm`.\n", encoding="utf-8")
                v_man = verify_target(doc_ext, [s1, priv_src], repo_root=repo, write_repo_manifest=True)
                self.assertEqual(v_man["status"], "ok")
                self.assertTrue(v_man["registry"]["manifest_recorded"])
                self.assertEqual(v_man["registry"]["external_sources_omitted_in_manifest"], 1)
                manifest_txt = (repo / ".homunculus" / "receipts.json").read_text(encoding="utf-8")
                self.assertNotIn("PrivateClient_SecretVault", manifest_txt)
                self.assertEqual(audit_repository(repo)["violation_count"], 0)

                clone_repo = base / "ci_clone"
                shutil.copytree(repo, clone_repo)
                os.environ["HOMUNCULUS_RECEIPT_CACHE_DIR"] = str(base / "empty_ci_cache")
                (clone_repo / "src" / "config.py").write_text("MAX_RETRIES = 88\nTIMEOUT_MS = 250  # 250 ms\n", encoding="utf-8")
                aci = audit_receipt_staleness(clone_repo)
                self.assertTrue(any(f["state"] == "STALE_SOURCE" and "ExtRef.md" in f["target"] for f in aci["findings"]))
                os.environ["HOMUNCULUS_RECEIPT_CACHE_DIR"] = str(cache_dir)

                # 8. Adversarial inline FORGED_RECEIPT detection
                forged_doc = repo / "docs" / "Forged.md"
                s1_h = hashlib.sha256(s1.read_bytes()).hexdigest()[:10]
                forged_doc.write_text(
                    f"# Forged\n\nReceipt: VRF-DEADBEEF0000\nSource Hashes: src/config.py({s1_h})\n",
                    encoding="utf-8",
                )
                af = audit_receipt_staleness(repo)
                self.assertTrue(any(f["state"] == "FORGED_RECEIPT" and "Forged.md" in f["target"] for f in af["findings"]))

                # 9. Corrupt cache JSON self-heals on next verify_target
                cpath = Path(v1["registry"]["cache_info"])
                cpath.write_text("{corrupt truncated json...", encoding="utf-8")
                a_corrupt = audit_receipt_staleness(repo)
                self.assertTrue(any(f["state"] == "CORRUPT_REGISTRY" for f in a_corrupt["findings"]))
                v_healed = verify_target(doc, [s1, s2], repo_root=repo)
                self.assertTrue(v_healed["registry"]["cache_recorded"])
                self.assertEqual(audit_receipt_staleness(repo)["status"], "issues_found")  # Forged.md still present
                self.assertFalse(any(f["state"] == "CORRUPT_REGISTRY" for f in audit_receipt_staleness(repo)["findings"]))

                # 10. 8-thread concurrency + EROFS survival
                conc_docs = []
                for i in range(8):
                    cd = repo / "docs" / f"Conc_{i}.md"
                    cd.write_text(f"# C{i}\n\nRetries: `7`.\n", encoding="utf-8")
                    conc_docs.append(cd)
                with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                    c_res = [f.result() for f in [pool.submit(verify_target, cd, [s1], repo_root=repo) for cd in conc_docs]]
                self.assertTrue(all(r["status"] == "ok" for r in c_res))

                ro_cache = base / "ro_cache"
                ro_cache.mkdir()
                os.chmod(ro_cache, 0o555)
                os.environ["HOMUNCULUS_RECEIPT_CACHE_DIR"] = str(ro_cache)
                try:
                    self.assertEqual(verify_target(doc, [s1, s2], repo_root=repo)["status"], "ok")
                finally:
                    os.chmod(ro_cache, 0o755)
            finally:
                if old_rc is None:
                    os.environ.pop("HOMUNCULUS_RECEIPT_CACHE_DIR", None)
                else:
                    os.environ["HOMUNCULUS_RECEIPT_CACHE_DIR"] = old_rc


if __name__ == "__main__":
    unittest.main()
