"""Phase 0 regression tests for verified bugs B1-B21 and Category-B hard-limit closures."""

from __future__ import annotations

import ast
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


class _BrokenPipeStream:
    """Minimal binary stream that raises BrokenPipeError on write."""

    def write(self, _data: bytes) -> int:
        raise BrokenPipeError("client disconnected")

    def flush(self) -> None:
        pass


class _BlockingEOFStream:
    """Binary stream yielding one frame and then EOF."""

    def __init__(self, payload: bytes) -> None:
        self._buf = io.BytesIO(payload)

    def readline(self, size: int = -1) -> bytes:
        return self._buf.readline(size)

    def read(self, size: int = -1) -> bytes:
        return self._buf.read(size)


class TestPhase0McpFramingAndSecurity(unittest.TestCase):
    """Covers B1, B2, B3, B4, B5, B6, B7."""

    def test_b1_ndjson_frame_over_limit_rejected(self) -> None:
        from homunculus import mcp_stdio

        oversized_line = b'{"jsonrpc":"2.0","id":1,"method":"ping","pad":"' + (b"x" * 2048) + b'"}\n'
        stdin = io.BytesIO(oversized_line)
        stdout = io.BytesIO()
        with mock.patch.object(mcp_stdio, "_MAX_FRAME_BYTES", 512):
            raw_body, _framed, fatal_eof = mcp_stdio._read_frame(io.BytesIO(oversized_line), False)
            self.assertIsNone(raw_body)
            self.assertTrue(fatal_eof)
            rc = mcp_stdio.serve_stdio(stdin=stdin, stdout=stdout)
        self.assertEqual(rc, 0)
        # Oversized NDJSON frame terminates cleanly without executing the request.
        self.assertEqual(stdout.getvalue(), b"")

    def test_b2_multi_header_content_length_and_header_eof(self) -> None:
        from homunculus import mcp_stdio

        body = json.dumps({"jsonrpc": "2.0", "id": 7, "method": "ping"}).encode("utf-8")
        frame = (
            b"Content-Type: application/vscode-jsonrpc; charset=utf-8\r\n"
            + f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
            + body
        )
        stdout = io.BytesIO()
        rc = mcp_stdio.serve_stdio(stdin=io.BytesIO(frame), stdout=stdout)
        self.assertEqual(rc, 0)
        raw_out = stdout.getvalue()
        self.assertIn(b"Content-Length:", raw_out)
        self.assertIn(b'"id":7', raw_out)

        # Premature EOF inside headers must terminate cleanly without hanging.
        stdout2 = io.BytesIO()
        rc2 = mcp_stdio.serve_stdio(stdin=io.BytesIO(b"Content-Type: text/plain\r\n"), stdout=stdout2)
        self.assertEqual(rc2, 0)
        self.assertEqual(stdout2.getvalue(), b"")

    def test_b3_truncated_content_length_body_stops_cleanly(self) -> None:
        from homunculus import mcp_stdio

        frame = b'Content-Length: 200\r\n\r\n{"jsonrpc":"2.0"'
        stdout = io.BytesIO()
        rc = mcp_stdio.serve_stdio(stdin=io.BytesIO(frame), stdout=stdout)
        self.assertEqual(rc, 0)
        self.assertEqual(stdout.getvalue(), b"")

    def test_b4_jsonrpc_notification_vs_null_id(self) -> None:
        from homunculus import mcp_stdio

        # Notification: no "id" key -> MUST emit NO response even for "ping".
        notif = b'{"jsonrpc":"2.0","method":"ping"}\n'
        # Request with explicit "id": null -> MUST emit response with "id": null.
        req_null = b'{"jsonrpc":"2.0","id":null,"method":"ping"}\n'
        stdout = io.BytesIO()
        rc = mcp_stdio.serve_stdio(stdin=io.BytesIO(notif + req_null), stdout=stdout)
        self.assertEqual(rc, 0)
        lines = [ln for ln in stdout.getvalue().decode("utf-8").splitlines() if ln.strip()]
        self.assertEqual(len(lines), 1, msg=f"Expected exactly 1 reply (only for id:null), got: {lines}")
        parsed = json.loads(lines[0])
        self.assertIsNone(parsed["id"])
        self.assertIn("result", parsed)

    def test_b5_write_reply_utf8_and_broken_pipe_safe(self) -> None:
        from homunculus import mcp_stdio

        # Non-ASCII UTF-8 preserved (ensure_ascii=False).
        buf = io.BytesIO()
        ok = mcp_stdio._write_reply(
            buf,
            {"jsonrpc": "2.0", "id": 1, "result": {"msg": "caf\u00e9 \u2192 ok"}},
            False,
            threading.Lock(),
        )
        self.assertTrue(ok)
        self.assertIn("caf\u00e9 \u2192 ok", buf.getvalue().decode("utf-8"))

        # BrokenPipeError swallowed cleanly and returns False without raising.
        ok_broken = mcp_stdio._write_reply(
            _BrokenPipeStream(),
            {"jsonrpc": "2.0", "id": 1, "result": {}},
            False,
            threading.Lock(),
        )
        self.assertFalse(ok_broken)

    def test_b6_serve_stdio_exits_promptly_on_eof_with_slow_worker(self) -> None:
        from homunculus import mcp_stdio

        started = threading.Event()
        release = threading.Event()

        def slow_handle(msg: dict) -> dict:
            started.set()
            release.wait(timeout=5.0)
            return {"jsonrpc": "2.0", "id": msg.get("id"), "result": {}}

        req = b'{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"homunculus_memory","arguments":{}}}\n'
        stdout = io.BytesIO()
        t0 = time.monotonic()
        with mock.patch.object(mcp_stdio, "handle_jsonrpc_message", side_effect=slow_handle):
            rc = mcp_stdio.serve_stdio(stdin=_BlockingEOFStream(req), stdout=stdout)
        elapsed = time.monotonic() - t0
        release.set()
        self.assertEqual(rc, 0)
        self.assertLess(elapsed, 2.0, msg=f"serve_stdio hung waiting on slow worker thread ({elapsed:.2f}s)")

    def test_b7_handoff_body_file_blocks_symlinks_credentials_and_size_on_mcp_and_cli(self) -> None:
        from homunculus import __main__ as cli_main
        from homunculus.mcp_stdio import read_handoff_body_file

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            secret_env = root / ".env"
            secret_env.write_text("API_KEY=secret123\n", encoding="utf-8")

            # Direct credential filenames blocked (including newly added patterns).
            for bad_name in (".env", "id_rsa", "id_ecdsa", "id_dsa", "client_secret_app.json", "token.json", ".netrc"):
                fp = root / bad_name
                fp.write_text("secret", encoding="utf-8")
                with self.assertRaises(ValueError, msg=f"Should block {bad_name}"):
                    read_handoff_body_file(fp)

            # Symlink disguised as benign.md pointing to .env MUST be blocked after resolve().
            link_md = root / "benign.md"
            try:
                os.symlink(secret_env, link_md)
            except OSError:
                self.skipTest("Symlinks not supported in this environment")
            with self.assertRaises(ValueError):
                read_handoff_body_file(link_md)

            # Oversized file (> 512 KiB) MUST be blocked.
            big_md = root / "big.md"
            big_md.write_bytes(b"a" * (512 * 1024 + 10))
            with self.assertRaises(ValueError):
                read_handoff_body_file(big_md)

            # CLI `memory --memory-root ... handoff --body-file` enforces the exact same guard.
            mem_root = root / "memory"
            mem_root.mkdir()
            with self.assertRaises(ValueError):
                cli_main.main(
                    [
                        "memory",
                        "--memory-root",
                        str(mem_root),
                        "handoff",
                        "--project",
                        "Demo",
                        "--body-file",
                        str(link_md),
                    ]
                )


class TestPhase0CliParityAndInstallers(unittest.TestCase):
    """Covers B8 and B9."""

    def test_b8_cli_audit_portability_returns_nonzero_on_violation_and_note_archetype_parity(self) -> None:
        from homunculus import __main__ as cli_main
        from homunculus.safety.portability import audit_repository

        with tempfile.TemporaryDirectory() as td:
            bad_repo = Path(td)
            (bad_repo / "bad.py").write_text("import requests\n", encoding="utf-8")
            rep = audit_repository(bad_repo)
            self.assertEqual(rep["status"], "FAIL")
            self.assertFalse(rep["passed"])
            self.assertEqual(rep["exit_code"], 1)

            with mock.patch("sys.stdout", new_callable=io.StringIO):
                rc = cli_main.main(["audit", "portability", "--repo", str(bad_repo)])
            self.assertEqual(rc, 1, msg="CLI audit portability returned 0 on a known portability violation!")

            # Parity check: promote-principle --archetype accepts NOTE (matching MCP schema).
            mem_root = bad_repo / "memory"
            mem_root.mkdir()
            with mock.patch("sys.stdout", new_callable=io.StringIO):
                rc_note = cli_main.main(
                    [
                        "memory",
                        "--memory-root",
                        str(mem_root),
                        "promote-principle",
                        "--title",
                        "Test Note Principle",
                        "--context",
                        "CLI parity verification",
                        "--rule",
                        "Verified CLI NOTE archetype parity.",
                        "--archetype",
                        "NOTE",
                    ]
                )
            self.assertEqual(rc_note, 0)

    def test_b9_install_wrappers_preserve_recorded_python_bin_and_no_stale_version(self) -> None:
        sh_text = (REPO_ROOT / "install.sh").read_text(encoding="utf-8")
        ps_text = (REPO_ROOT / "install.ps1").read_text(encoding="utf-8")

        self.assertIn("--sync-installed", sh_text)
        self.assertIn("PRESERVE_RECORDED_PYTHON", sh_text)
        self.assertNotIn("r1.1.1", ps_text, msg="Stale r1.1.1 header still present in install.ps1")
        self.assertIn("$PreserveRecorded = ($Inspect -or $SyncInstalled)", ps_text)
        if os.name != "nt":
            # Verify install.sh --inspect runs cleanly without forcing --python.
            with tempfile.TemporaryDirectory() as td:
                env = dict(os.environ)
                env["HOME"] = td
                env.pop("HOMUNCULUS_PYTHON", None)
                proc = subprocess.run(
                    ["bash", str(REPO_ROOT / "install.sh"), "--inspect", "--json"],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    env=env,
                    timeout=15,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, msg=f"install.sh --inspect failed: {proc.stderr}")
                parsed = json.loads(proc.stdout)
                self.assertEqual(parsed["installed_clients"], [])


class TestPhase0EnginesAndPackScripts(unittest.TestCase):
    """Covers B10, B11, B12, B13, B14, B15, B16, B20 (INC-01), B21 (INC-02), and stdlib lock."""

    def test_b10_claims_engine_importable_via_python_dash_c(self) -> None:
        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO_ROOT)
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                "from homunculus.claims.verify import verify_target_inprocess; print('OK', callable(verify_target_inprocess))",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=15,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=f"python3 -c blocked or failed: {proc.stderr}")
        self.assertIn("OK True", proc.stdout)

    def test_b11_sandbox_homunculus_root_and_timeout_handling(self) -> None:
        from homunculus.sandbox import runner
        from homunculus.sandbox.cow import HOMUNCULUS_ROOT

        self.assertTrue(
            (Path(HOMUNCULUS_ROOT) / "homunculus" / "__init__.py").is_file(),
            msg=f"HOMUNCULUS_ROOT points outside Homunculus repo: {HOMUNCULUS_ROOT}",
        )

        with mock.patch("homunculus.sandbox.runner.subprocess.run", side_effect=subprocess.TimeoutExpired(cmd=["x"], timeout=1)):
            res = runner.run_dry_run(REPO_ROOT, ["true"], timeout_s=1)
        self.assertEqual(res["status"], "failed")
        self.assertEqual(res["exit_code"], 124)
        self.assertIn("timed out", res["stderr"])

    def test_b12_fts_index_commits_mtime_update_on_unchanged_sha(self) -> None:
        from homunculus.memory.fts_index import MemoryIndex

        with tempfile.TemporaryDirectory() as td:
            mem_root = Path(td)
            proj = mem_root / "Projects" / "Demo"
            proj.mkdir(parents=True)
            note = proj / "Demo.md"
            note.write_text("# Demo\n\nSome content.\n", encoding="utf-8")

            idx1 = MemoryIndex(mem_root)
            idx1.sync()
            row1 = idx1.conn.execute("SELECT mtime_ns FROM files WHERE rel_path = ?", ("Projects/Demo/Demo.md",)).fetchone()
            idx1.close()
            self.assertIsNotNone(row1)
            old_mtime = int(row1[0])

            # Bump mtime without altering bytes.
            new_mtime = old_mtime + 5_000_000_000
            os.utime(note, ns=(new_mtime, new_mtime))

            idx2 = MemoryIndex(mem_root)
            stats2 = idx2.sync()
            idx2.close()
            self.assertEqual(stats2["updated"], 0)
            self.assertEqual(stats2["unchanged"], 1)

            # Re-open DB: updated mtime_ns MUST have been committed!
            idx3 = MemoryIndex(mem_root)
            row3 = idx3.conn.execute("SELECT mtime_ns FROM files WHERE rel_path = ?", ("Projects/Demo/Demo.md",)).fetchone()
            idx3.close()
            self.assertIsNotNone(row3)
            self.assertGreater(int(row3[0]), old_mtime)

    def test_b13_tree_git_head_sha_handles_timeout(self) -> None:
        from homunculus.memory import tree

        with mock.patch("homunculus.proc_utils.subprocess.run", side_effect=subprocess.TimeoutExpired(cmd=["git"], timeout=3)):
            sha = tree._git_head_sha(REPO_ROOT)
        self.assertEqual(sha, "untracked")

    def test_b14_boundary_check_symlink_escape_catches_windows_backslashes(self) -> None:
        from homunculus.safety.scanner import check_symlink_escape

        hit = check_symlink_escape("sub/link", r"..\..\secret.txt")
        self.assertIsNotNone(hit)
        self.assertIn("SYMLINK:external_escape", hit)

    def test_b15_all_production_subprocess_calls_have_explicit_timeout(self) -> None:
        missing: list[str] = []
        for sub in ("homunculus", "scripts", "skills"):
            for fp in sorted((REPO_ROOT / sub).rglob("*.py")):
                if "__pycache__" in fp.parts:
                    continue
                tree = ast.parse(fp.read_text(encoding="utf-8"), filename=str(fp))
                for node in ast.walk(tree):
                    if (
                        isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr in ("run", "check_output", "check_call")
                        and isinstance(node.func.value, ast.Name)
                        and node.func.value.id == "subprocess"
                    ):
                        kws = {k.arg for k in node.keywords}
                        if "timeout" not in kws:
                            rel = fp.relative_to(REPO_ROOT).as_posix()
                            missing.append(f"{rel}:{node.lineno} subprocess.{node.func.attr}() missing timeout=")
        self.assertEqual(missing, [], msg=f"Unbounded subprocess calls found: {missing}")

    def test_b16_visual_studio_render_diagram_no_mutation_zero_weight_and_overflow_warning(self) -> None:
        script_path = REPO_ROOT / "skills" / "packs" / "studio" / "visual-studio" / "scripts" / "render_diagram.py"
        spec_mod = importlib.util.spec_from_file_location("render_diagram_test_mod", script_path)
        assert spec_mod and spec_mod.loader
        rd = importlib.util.module_from_spec(spec_mod)
        spec_mod.loader.exec_module(rd)

        palettes = rd.discover_palettes(memory_root=None)
        palette = palettes["default_dark"]

        # 1. Zero-weight cards do not crash with ZeroDivisionError, and caller spec is not mutated.
        layered_spec = {
            "archetype": "layered_architecture",
            "title": "Zero Weight Test",
            "width": 1200,
            "layers": [
                {
                    "id": "L1",
                    "title": "Layer 1",
                    "cards": [
                        {"title": "Card 1", "weight": 0, "items": ["a"]},
                        {"title": "Card 2", "weight": 0, "items": ["b"]},
                    ],
                }
            ],
        }
        snapshot = json.dumps(layered_spec, sort_keys=True)
        db_layered = rd.render_layered_architecture(layered_spec, palette)
        self.assertIn("<svg", db_layered.to_svg())
        self.assertEqual(json.dumps(layered_spec, sort_keys=True), snapshot, msg="render_layered_architecture mutated caller spec!")

        # 2. column_dataflow overflow emits a layout warning instead of silently clipping.
        overflow_spec = {
            "archetype": "column_dataflow",
            "title": "Overflow Warning Test",
            "width": 600,
            "columns": [
                {"id": f"c{i}", "title": f"Col {i}", "width": 260, "nodes": [{"id": f"n{i}", "title": f"N{i}"}]}
                for i in range(4)
            ],
        }
        db_ov = rd.render_column_dataflow(overflow_spec, palette)
        self.assertIn("<svg", db_ov.to_svg())
        self.assertTrue(
            any("exceeds canvas width" in w for w in db_ov.warnings),
            msg=f"Expected canvas width overflow warning, got warnings={db_ov.warnings}",
        )

    def test_b20_inc01_python_legacy_comment_not_quarantined_but_markdown_heading_is(self) -> None:
        from homunculus.claims.verify import verify_target

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            py_src = root / "sample_module.py"
            py_src.write_text(
                "\n".join(
                    [
                        '"""Sample module."""',
                        "DEFAULT_LIMIT = 42",
                        "# Legacy compatibility fallback for old callers",
                        "ACTIVE_TIMEOUT_MS = 125",
                        "def compute() -> int:",
                        "    return ACTIVE_TIMEOUT_MS",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            md_src = root / "spec_doc.md"
            md_src.write_text(
                "\n".join(
                    [
                        "# Active Spec",
                        "Supported voltage: 24 V.",
                        "",
                        "## Legacy Deprecated Values",
                        "Old voltage: 99 V.",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            report_ok = root / "report_ok.md"
            report_ok.write_text(
                "# Report\n\n"
                "The active timeout in `sample_module.py#L4-L6` is `125` (`ACTIVE_TIMEOUT_MS`), "
                "and supported voltage in `spec_doc.md#L2` is `24 V`.\n",
                encoding="utf-8",
            )
            res_ok = verify_target(report_ok, sources=[py_src, md_src], no_cache=True)
            self.assertEqual(
                res_ok["unbacked_count"],
                0,
                msg=f"Python '# Legacy' comment falsely quarantined code lines: {res_ok['unbacked_claims']}",
            )

            # Meanwhile, citing inside a genuine Markdown `## Legacy Deprecated Values` heading MUST still fail!
            report_bad = root / "report_bad.md"
            report_bad.write_text(
                "# Bad Report\n\nOld voltage in `spec_doc.md#L5` is `99 V`.\n",
                encoding="utf-8",
            )
            res_bad = verify_target(report_bad, sources=[md_src], no_cache=True)
            self.assertGreater(res_bad["unbacked_count"], 0, msg="Markdown legacy heading quarantine regressed!")

    def test_b21_inc02_hook_state_dir_erofs_stateless_fail_open(self) -> None:
        from homunculus.hook_state import hook_state_dir, load_hook_state, save_hook_state

        with tempfile.TemporaryDirectory() as td:
            ro = Path(td) / "ro_state"
            ro.mkdir()
            os.chmod(ro, 0o555)
            old_env = os.environ.get("HOMUNCULUS_HOOK_STATE_DIR")
            os.environ["HOMUNCULUS_HOOK_STATE_DIR"] = str(ro)
            try:
                self.assertIsNone(hook_state_dir())
                self.assertEqual(load_hook_state("c10"), {})
                save_hook_state("c10", {"notified": True})
                self.assertEqual(load_hook_state("c10"), {})
            finally:
                os.chmod(ro, 0o755)
                if old_env is None:
                    os.environ.pop("HOMUNCULUS_HOOK_STATE_DIR", None)
                else:
                    os.environ["HOMUNCULUS_HOOK_STATE_DIR"] = old_env

    def test_category_b_recursive_pure_stdlib_lock(self) -> None:
        from homunculus.safety.portability import audit_repository

        for sub in ("homunculus", "scripts", "skills"):
            rep = audit_repository(REPO_ROOT / sub)
            self.assertTrue(rep["passed"], msg=f"Portability/stdlib violations in {sub}: {rep['violations']}")
            self.assertEqual(rep["exit_code"], 0)

    def test_inc04_portability_skips_git_worktree_pointer_file(self) -> None:
        """Git worktrees/submodules store `.git` as a regular file containing an absolute gitdir pointer; skip it."""
        from homunculus.safety.portability import audit_repository

        with tempfile.TemporaryDirectory() as td:
            wt = Path(td) / "worktree_repo"
            wt.mkdir()
            fake_gitdir = "/" + "home" + "/synthetic_dev_user/repo/.git/worktrees/wt"
            (wt / ".git").write_text(f"gitdir: {fake_gitdir}\n", encoding="utf-8")
            (wt / "README.md").write_text("# Clean Repo\n", encoding="utf-8")
            rep = audit_repository(wt)
            self.assertTrue(rep["passed"], msg=f"Git worktree .git pointer file falsely flagged: {rep['violations']}")
            self.assertEqual(rep["violation_count"], 0)
            self.assertEqual(rep["files_scanned"], 1)


if __name__ == "__main__":
    unittest.main()
