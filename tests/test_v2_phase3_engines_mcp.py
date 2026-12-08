"""Phase 3 unit & live stdio MCP round-trip tests: claims, safety, sandbox, and installed plugin."""

from __future__ import annotations

import ast
import errno
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from homunculus.claims import verify_target
from homunculus.config import discover_config_path, resolve_memory_root
from homunculus.mcp_stdio import dispatch_tool_call
from homunculus.memory import add_lesson, init_memory, init_project
from homunculus.packs import run_repo_docs_audit
from homunculus.safety import audit_repository, scan_paths
from homunculus.sandbox import sandbox_status
from scripts.install import install_homunculus, uninstall_homunculus


class TestHomunculusV2Phase3(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="homunculus_v2_p3_")
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_verify_target_pass_and_fail_closed(self) -> None:
        src = self.tmp_path / "spec.md"
        src.write_text("# Spec\n- Tube outer diameter: `5mm`\n- Fasteners: `4 × M3x12mm SHCS`\n", encoding="utf-8")

        good = self.tmp_path / "good_doc.md"
        good.write_text("# Summary\nUse `5mm` tubing with `4 × M3x12mm SHCS`.\n", encoding="utf-8")
        res_ok = verify_target(good, [src], no_cache=True)
        self.assertEqual(res_ok["status"], "ok", msg=res_ok)
        self.assertTrue(res_ok["receipt"].startswith("VRF-"))

        bad = self.tmp_path / "bad_doc.md"
        bad.write_text("# Summary\nUse `999mm` titanium rod with `42 × M8 bolts`.\n", encoding="utf-8")
        res_bad = verify_target(bad, [src], no_cache=True)
        self.assertEqual(res_bad["status"], "failed")
        self.assertNotEqual(res_bad["exit_code"], 0)

    def test_safety_boundary_and_portability(self) -> None:
        clean_repo = self.tmp_path / "clean_repo"
        clean_repo.mkdir()
        clean_py = clean_repo / "demo.py"
        clean_py.write_text("import json\nprint(json.dumps({'ok': True}))\n", encoding="utf-8")

        res_clean = scan_paths([clean_py])
        self.assertEqual(res_clean["status"], "ok", msg=res_clean)

        secret_file = self.tmp_path / "leak.txt"
        secret_file.write_text("-----BEGIN " + "OPENSSH PRIVATE KEY-----\nfake_body\n", encoding="utf-8")
        res_leak = scan_paths([secret_file])
        self.assertEqual(res_leak["status"], "blocked")

        port_ok = audit_repository(clean_repo)
        self.assertEqual(port_ok.get("violations", []), [])

        leaky_repo = self.tmp_path / "leaky_repo"
        leaky_repo.mkdir()
        (leaky_repo / "bad.py").write_text('PATH = "/ho' + 'me/realperson/secret"\n', encoding="utf-8")
        port_bad = audit_repository(leaky_repo)
        self.assertGreater(len(port_bad.get("violations", [])), 0)

    def test_sandbox_status(self) -> None:
        st = sandbox_status()
        self.assertEqual(st["status"], "ok")
        self.assertIn(st["backend"], ("bwrap+cow", "apfs_cow", "isolated_copy"))

    def test_warm_mcp_stdio_roundtrip_from_installed_readonly_plugin(self) -> None:
        install_dir = self.tmp_path / "plugins" / "homunculus"
        vault = self.tmp_path / "memory"
        init_memory(vault)
        init_project(vault, "DemoProj", entity="DemoEntity")
        add_lesson(
            vault,
            "DemoProj",
            "Keep cache disposable",
            symptom="Stale shadow cache drifted",
            root_cause="Tightly coupled shadow JSON",
            guardrail="Rebuild SQLite FTS5 cache cleanly from Markdown",
        )
        src = self.tmp_path / "src.md"
        src.write_text("Voltage rating: `24V`.\n", encoding="utf-8")
        doc = self.tmp_path / "doc.md"
        doc.write_text("Supply rail operates at `24V`.\n", encoding="utf-8")
        clean_repo = self.tmp_path / "clean_repo"
        clean_repo.mkdir()
        (clean_repo / "README.md").write_text("# Clean Repo\nAll values verified.\n", encoding="utf-8")
        subprocess.run(
            ["git", "init", "-q", str(clean_repo)],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=False,
        )

        install_homunculus("antigravity", ["core"], target_dir=install_dir)
        proc: subprocess.Popen[str] | None = None
        try:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(install_dir)
            env["HOMUNCULUS_INSTALLED_ROOT"] = str(install_dir)
            env["HOMUNCULUS_MEMORY_ROOT"] = str(vault)

            proc = subprocess.Popen(
                [sys.executable, "-B", "-m", "homunculus", "mcp"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=env,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            assert proc.stdin is not None and proc.stdout is not None

            def send_recv(req: dict) -> dict:
                proc.stdin.write(json.dumps(req) + "\n")
                proc.stdin.flush()
                line = proc.stdout.readline()
                if not line:
                    err = proc.stderr.read() if proc.stderr else ""
                    self.fail(f"No reply from MCP server; stderr={err}")
                return json.loads(line)

            # 1. initialize
            init_r = send_recv({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
            self.assertEqual(init_r["result"]["serverInfo"]["name"], "homunculus")
            instr = str(init_r["result"].get("instructions") or "")
            self.assertIn("### ▪ Project State Ledger", instr)
            self.assertIn("ledger_memory_line", instr)

            # 2. tools/list
            list_r = send_recv({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
            names = [t["name"] for t in list_r["result"]["tools"]]
            self.assertEqual(names, ["homunculus_memory", "homunculus_verify", "homunculus_audit", "homunculus_sandbox"])

            # 3. homunculus_memory recall
            mem_r = send_recv(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "homunculus_memory",
                        "arguments": {"action": "recall", "query": "disposable FTS5 cache", "project": "DemoProj"},
                    },
                }
            )
            self.assertFalse(mem_r["result"]["isError"])
            mem_payload = json.loads(mem_r["result"]["content"][0]["text"])
            self.assertGreaterEqual(mem_payload["count"], 1)
            self.assertIn("DemoProj (recall,", mem_payload.get("ledger_memory_line", ""))

            # 4. homunculus_verify
            ver_r = send_recv(
                {
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "homunculus_verify",
                        "arguments": {"target": str(doc), "sources": [str(src)], "no_cache": True},
                    },
                }
            )
            self.assertFalse(ver_r["result"]["isError"])
            ver_payload = json.loads(ver_r["result"]["content"][0]["text"])
            self.assertEqual(ver_payload["status"], "ok")
            self.assertTrue(ver_payload["receipt"].startswith("VRF-"))

            # 5. homunculus_audit (memory_hygiene)
            aud_r = send_recv(
                {
                    "jsonrpc": "2.0",
                    "id": 5,
                    "method": "tools/call",
                    "params": {"name": "homunculus_audit", "arguments": {"mode": "memory_hygiene"}},
                }
            )
            aud_payload = json.loads(aud_r["result"]["content"][0]["text"])
            self.assertEqual(aud_payload["error_count"], 0)

            # 6. homunculus_audit (boundary_worktree — exercises git subprocess while stdin pipe remains open!)
            bw_r = send_recv(
                {
                    "jsonrpc": "2.0",
                    "id": 6,
                    "method": "tools/call",
                    "params": {"name": "homunculus_audit", "arguments": {"mode": "boundary_worktree", "repo": str(clean_repo)}},
                }
            )
            self.assertFalse(bw_r["result"]["isError"])
            bw_payload = json.loads(bw_r["result"]["content"][0]["text"])
            self.assertEqual(bw_payload["status"], "ok", msg=bw_payload)

            # 7. homunculus_sandbox (status)
            sbx_r = send_recv(
                {
                    "jsonrpc": "2.0",
                    "id": 7,
                    "method": "tools/call",
                    "params": {"name": "homunculus_sandbox", "arguments": {"mode": "status"}},
                }
            )
            sbx_payload = json.loads(sbx_r["result"]["content"][0]["text"])
            self.assertEqual(sbx_payload["status"], "ok")

            proc.stdin.close()
            proc.wait(timeout=5)
            proc.stdout.close()
            if proc.stderr is not None:
                proc.stderr.close()
            self.assertEqual(proc.returncode, 0)
        finally:
            if proc is not None and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
            if proc is not None:
                for st in (proc.stdin, proc.stdout, proc.stderr):
                    if st is not None and not st.closed:
                        st.close()
            uninstall_homunculus("antigravity", target_dir=install_dir)

    def test_repo_docs_audit_wrapper_and_pack_main_argv_parity(self) -> None:
        # 1B: run_repo_docs_audit and MCP homunculus_audit(mode='repo_docs') succeed via isolated subprocess
        clean_repo = self.tmp_path / "docs_ok_repo"
        clean_repo.mkdir()
        (clean_repo / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")
        (clean_repo / "README.md").write_text("# Demo\n\nAll links valid.\n", encoding="utf-8")
        (clean_repo / "LICENSE.md").write_text("MIT\n", encoding="utf-8")

        res_ok = run_repo_docs_audit(clean_repo)
        self.assertEqual(res_ok["status"], "ok", msg=res_ok)
        self.assertEqual(res_ok["exit_code"], 0, msg=res_ok)
        self.assertIn("[PASS]", res_ok["output"])

        mcp_ok = dispatch_tool_call("homunculus_audit", {"mode": "repo_docs", "repo": str(clean_repo)})
        self.assertEqual(mcp_ok["status"], "ok", msg=mcp_ok)

        bad_repo = self.tmp_path / "docs_bad_repo"
        bad_repo.mkdir()
        (bad_repo / "pyproject.toml").write_text("[project]\nname='bad'\n", encoding="utf-8")
        (bad_repo / "README.md").write_text("# Bad\n\nSee [missing](does_not_exist.md).\n", encoding="utf-8")
        res_bad = run_repo_docs_audit(bad_repo)
        self.assertEqual(res_bad["status"], "issues_found", msg=res_bad)
        self.assertNotEqual(res_bad["exit_code"], 0)

        # All shipped pack scripts define main(argv=None)
        pack_scripts = [
            REPO_ROOT / "skills" / "packs" / "studio" / "doc-and-card-studio" / "scripts" / "audit_repo_docs.py",
            REPO_ROOT / "skills" / "packs" / "studio" / "doc-and-card-studio" / "scripts" / "format_image.py",
            REPO_ROOT / "skills" / "packs" / "studio" / "visual-studio" / "scripts" / "render_diagram.py",
            REPO_ROOT / "skills" / "packs" / "hardware" / "hardware-cad-inspector" / "scripts" / "inspect_hardware_ecosystem.py",
            REPO_ROOT / "skills" / "packs" / "learning" / "teach-me" / "scripts" / "teach_brief.py",
            REPO_ROOT / "skills" / "packs" / "voice" / "author-voice-cadence" / "scripts" / "extract_voice_cadence.py",
        ]
        for script_path in pack_scripts:
            tree = ast.parse(script_path.read_text(encoding="utf-8"), filename=str(script_path))
            mains = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main"]
            self.assertEqual(len(mains), 1, msg=f"Missing main() in {script_path}")
            self.assertGreaterEqual(len(mains[0].args.args), 1, msg=f"main() must accept argv in {script_path}")

    def test_stale_unlinked_cwd_resilience_across_verify_memory_and_repo_docs(self) -> None:
        # 2B: Unlinked/missing process CWD must never crash verify, config discovery, memory hint lookup, or repo_docs
        ws = self.tmp_path / "ws"
        vault = ws / "memory"
        repo = ws / "subproj"
        repo.mkdir(parents=True)
        init_memory(vault)
        (ws / ".homunculus.json").write_text(json.dumps({"memory_dir": "memory"}), encoding="utf-8")
        (repo / "pyproject.toml").write_text("[project]\nname='sub'\n", encoding="utf-8")
        (repo / "LICENSE.md").write_text("MIT\n", encoding="utf-8")
        src = repo / "spec.md"
        src.write_text("# Spec\n- Supply: `24V`\n", encoding="utf-8")
        doc = repo / "README.md"
        doc.write_text("# Sub\nOperates at `24V`.\n", encoding="utf-8")

        enoent = FileNotFoundError(errno.ENOENT, "No such file or directory")
        with mock.patch("os.getcwd", side_effect=enoent), mock.patch.object(Path, "cwd", side_effect=enoent):
            # Absolute and repo_root-relative claim verification both succeed
            v_abs = verify_target(doc, [src], repo_root=repo, no_cache=True)
            self.assertEqual(v_abs["status"], "ok", msg=v_abs)
            self.assertTrue(v_abs["receipt"].startswith("VRF-"))

            v_rel = verify_target("README.md", ["spec.md"], repo_root=repo, no_cache=True)
            self.assertEqual(v_rel["status"], "ok", msg=v_rel)

            # Without hints or env vars, config/memory discovery returns None instead of raising ENOENT
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("HOMUNCULUS_CONFIG", None)
                os.environ.pop("HOMUNCULUS_MEMORY_ROOT", None)
                self.assertIsNone(discover_config_path())
                self.assertIsNone(resolve_memory_root())

                # With repo_path hint, MCP homunculus_memory discovers .homunculus.json upward cleanly
                mem_res = dispatch_tool_call("homunculus_memory", {"action": "audit", "repo_path": str(repo)})
                self.assertEqual(mem_res["status"], "ok", msg=mem_res)
                self.assertEqual(Path(mem_res["memory_root"]).resolve(), vault.resolve())

            # Isolated subprocess repo_docs sets cwd=target_repo and succeeds even with dead parent CWD
            rd_res = run_repo_docs_audit(repo)
            self.assertEqual(rd_res["status"], "ok", msg=rd_res)

    def test_mcp_thread_safety_verify_no_cache_and_concurrent_boundary_configs(self) -> None:
        # 3A: verify_target(no_cache=True) must not mutate os.environ, and concurrent boundary scans must not race POLICY
        src = self.tmp_path / "src.md"
        src.write_text("Torque: `12Nm`.\n", encoding="utf-8")
        doc = self.tmp_path / "doc.md"
        doc.write_text("Target torque is `12Nm`.\n", encoding="utf-8")

        had_env = "HOMUNCULUS_DISABLE_FASTPATH" in os.environ
        prev_env = os.environ.get("HOMUNCULUS_DISABLE_FASTPATH")
        if had_env:
            os.environ.pop("HOMUNCULUS_DISABLE_FASTPATH", None)
        try:
            res_v = verify_target(doc, [src], no_cache=True)
            self.assertEqual(res_v["status"], "ok", msg=res_v)
            self.assertNotIn("HOMUNCULUS_DISABLE_FASTPATH", os.environ)
        finally:
            if had_env and prev_env is not None:
                os.environ["HOMUNCULUS_DISABLE_FASTPATH"] = prev_env

        # Concurrent scan_paths with two distinct safety configs (one forbids token_alpha, one allows it)
        cfg_block = self.tmp_path / "cfg_block.json"
        cfg_block.write_text(
            json.dumps({"compartments": {"public": {"forbidden_tokens": ["secret_alpha_marker"]}}}),
            encoding="utf-8",
        )
        cfg_allow = self.tmp_path / "cfg_allow.json"
        cfg_allow.write_text(
            json.dumps({"compartments": {"public": {"forbidden_tokens": ["other_beta_marker"]}}}),
            encoding="utf-8",
        )
        probe_file = self.tmp_path / "probe.txt"
        probe_file.write_text("contains secret_alpha_marker value\n", encoding="utf-8")

        def _worker(idx: int) -> tuple[bool, str]:
            expect_blocked = (idx % 2) == 0
            cfg = cfg_block if expect_blocked else cfg_allow
            res = scan_paths([probe_file], safety_config=cfg, compartment="public")
            return expect_blocked, str(res["status"])

        with ThreadPoolExecutor(max_workers=4) as pool:
            outcomes = list(pool.map(_worker, range(16)))
        for expect_blocked, status in outcomes:
            self.assertEqual(status, "blocked" if expect_blocked else "ok")


if __name__ == "__main__":
    unittest.main()
