"""Phase 2 unit tests: Markdown-first FTS5 memory engine, opt-in embeddings, hygiene, and migration."""

from __future__ import annotations

import http.server
import json
import os
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from homunculus.mcp_stdio import dispatch_tool_call
from homunculus.memory import (
    MemoryIndex,
    add_lesson,
    audit_vault,
    init_memory,
    init_project,
    kickstart,
    list_handoffs,
    migrate_vault,
    preflight,
    promote_principle,
    recall,
    save_handoff,
    set_lesson_status,
    sync_directory_indexes,
    sync_project_tree,
)
from homunculus.memory.fts_index import strip_numeric_noise


class _MockEmbedHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        inputs = body.get("input", [])
        data = []
        for idx, text in enumerate(inputs):
            low = str(text).lower()
            # Simple deterministic 4D semantic basis so semantic similarity works without keyword overlap.
            v0 = 1.0 if ("thermal" in low or "overheat" in low or "cooling" in low) else 0.05
            v1 = 1.0 if ("oauth" in low or "secret" in low or "credential" in low) else 0.05
            v2 = 1.0 if ("sqlite" in low or "fts5" in low or "index" in low) else 0.05
            v3 = 0.2
            data.append({"index": idx, "embedding": [v0, v1, v2, v3]})
        resp = json.dumps({"data": data}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(resp)))
        self.end_headers()
        self.wfile.write(resp)


class TestHomunculusV2Phase2Memory(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="homunculus_v2_p2_")
        self.tmp_path = Path(self._tmp.name)
        self.vault = self.tmp_path / "memory"
        init_memory(self.vault, mode="headless")
        init_project(self.vault, "Alpha_App", entity="Entity_Alpha", compartment="private")
        init_project(self.vault, "Beta_Client", entity="Entity_Beta", compartment="cleanroom")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_n1_numeric_filter(self) -> None:
        cleaned = strip_numeric_noise("Use 5mm OD x 3mm ID aluminum tube at 70 kPa with 4096 bytes for LL-037 PRIN-09 LL-HOST-03")
        self.assertNotIn("5mm", cleaned)
        self.assertNotIn("4096", cleaned)
        self.assertIn("aluminum", cleaned)
        self.assertIn("tube", cleaned)
        self.assertIn("LL-037", cleaned)
        self.assertIn("PRIN-09", cleaned)
        self.assertIn("LL-HOST-03", cleaned)

    def test_dynamic_edit_archive_and_entity_isolation(self) -> None:
        add_lesson(
            self.vault,
            "Alpha_App",
            "SQLite WAL lock contention under parallel workers",
            symptom="Concurrent writers failed with database is locked",
            root_cause="Missing busy timeout on worker connections",
            guardrail="Configure timeout=5.0 and WAL mode on sqlite3 connections",
            status="active",
            archetype="TRAP",
            files=["homunculus/memory/fts_index.py"],
        )
        add_lesson(
            self.vault,
            "Beta_Client",
            "Proprietary Beta secret widget calibration",
            symptom="Beta widget drifted during startup",
            root_cause="Unaligned Beta sensor offset",
            guardrail="Recalibrate Beta sensor before launch",
            status="active",
            archetype="TRAP",
        )

        # Entity Alpha recall finds Alpha lesson and NEVER leaks Beta_Client.
        rec_a = recall(self.vault, "sqlite lock timeout worker", project="Alpha_App")
        self.assertGreaterEqual(rec_a["count"], 1)
        self.assertTrue(all(r["entity"] in ("Entity_Alpha", "shared") for r in rec_a["results"]))

        rec_cross = recall(self.vault, "Proprietary Beta secret widget", project="Alpha_App")
        self.assertEqual(rec_cross["count"], 0)

        # Archiving a poisoning lesson removes it from default recall immediately (zero locks!).
        set_lesson_status(self.vault, "Alpha_App", "LL-001", "archived", reason="Superseded by new design")
        rec_after = recall(self.vault, "sqlite lock timeout worker", project="Alpha_App")
        self.assertFalse(any("LL-001" in r["title"] for r in rec_after["results"]))
        rec_inc = recall(self.vault, "sqlite lock timeout worker", project="Alpha_App", include_archived=True)
        self.assertTrue(any("LL-001" in r["title"] for r in rec_inc["results"]))

        # Manual Markdown edit auto-reindexes transparently without errors.
        lessons_md = self.vault / "Projects" / "Alpha_App" / "Alpha_App_Lessons_Learned.md"
        with lessons_md.open("a", encoding="utf-8") as fh:
            fh.write(
                "\n### `LL-002` [ACTIVE] [WIN] — Hand-Edited Obsidian Discovery\n"
                "- **Guardrail:** Always flush buffers before atomic rename.\n"
            )
        rec_hand = recall(self.vault, "flush buffers atomic rename", project="Alpha_App")
        self.assertTrue(any("LL-002" in r["title"] for r in rec_hand["results"]))

    def test_quarantine_exclusion_and_preflight_kickstart(self) -> None:
        q_note = self.vault / "Projects" / "Alpha_App" / "Quarantine" / "unverified.md"
        q_note.write_text(
            "### `LL-999` [ACTIVE] [TRAP] — Quarantined Speculation\n"
            "- **Guardrail:** Unverified zebra_quantum_flux_capacitor rule.\n",
            encoding="utf-8",
        )
        rec_q = recall(self.vault, "zebra_quantum_flux_capacitor", project="Alpha_App")
        self.assertEqual(rec_q["count"], 0)

        # Add a SUBSYSTEM-INVARIANTS row and verify preflight & kickstart surface it.
        lessons_md = self.vault / "Projects" / "Alpha_App" / "Alpha_App_Lessons_Learned.md"
        text = lessons_md.read_text(encoding="utf-8").replace(
            "<!-- SUBSYSTEM-INVARIANTS:END -->",
            "| **`fts_index.py`** | Preserve SQL entity isolation | Never re-add 0444 locks | `LL-001` |\n<!-- SUBSYSTEM-INVARIANTS:END -->",
        )
        lessons_md.write_text(text, encoding="utf-8")

        pf = preflight(self.vault, "Alpha_App", "homunculus/memory/fts_index.py")
        self.assertGreaterEqual(len(pf["pinned_invariants"]), 1)
        self.assertIn("fts_index.py", pf["pinned_invariants"][0]["title"])

        save_handoff(self.vault, "Alpha_App", "Completed FTS5 core", next_steps=["Run benchmarks"])
        ks = kickstart(self.vault, "Alpha_App", query="entity isolation")
        self.assertTrue(ks["hub"]["exists"])
        self.assertIn("Completed FTS5 core", ks["hub"]["handoff"])

    def test_opt_in_embeddings_rrf_and_offline_fallback(self) -> None:
        add_lesson(
            self.vault,
            "Alpha_App",
            "Thermal runaway under sustained load",
            symptom="Heatsink overheated during burn-in",
            root_cause="Undersized airflow shroud",
            guardrail="Verify cooling duct clearance before enclosure test",
            status="active",
        )

        # 1. Start local mock /v1/embeddings server.
        server = http.server.HTTPServer(("127.0.0.1", 0), _MockEmbedHandler)
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            res = recall(
                self.vault,
                "overheat",
                project="Alpha_App",
                embeddings_override={
                    "enabled": True,
                    "endpoint": f"http://127.0.0.1:{port}/v1/embeddings",
                    "model": "mock-nomic",
                    "timeout_s": 2.0,
                },
            )
            self.assertEqual(res["retrieval_mode"], "fts5+embeddings_rrf")
            self.assertGreaterEqual(res["count"], 1)
            with MemoryIndex(self.vault) as idx:
                self.assertGreaterEqual(idx.stats()["vectors_cached"], 1)
        finally:
            server.shutdown()
            server.server_close()

        # 2. Offline endpoint falls back cleanly to pure FTS5 without crashing.
        res_fb = recall(
            self.vault,
            "thermal cooling",
            project="Alpha_App",
            embeddings_override={
                "enabled": True,
                "endpoint": "http://127.0.0.1:1/v1/embeddings",
                "model": "mock-nomic",
                "timeout_s": 0.3,
            },
        )
        self.assertEqual(res_fb["retrieval_mode"], "fts5_fallback")
        self.assertGreaterEqual(res_fb["count"], 1)

    def test_nomic_prefix_and_adaptive_cosine_filter(self) -> None:
        from homunculus.memory.embeddings import _cache_model_key, _format_embed_text

        self.assertEqual(
            _format_embed_text("gpu stall", model="text-embedding-nomic-embed-text-v1.5", is_query=True),
            "search_query: gpu stall",
        )
        self.assertEqual(
            _format_embed_text("doc body", model="text-embedding-nomic-embed-text-v1.5", is_query=False),
            "search_document: doc body",
        )
        self.assertEqual(
            _format_embed_text("doc body", model="bge-small-en", is_query=False),
            "doc body",
        )
        self.assertTrue(_cache_model_key("text-embedding-nomic-embed-text-v1.5").endswith("#nomic-v1"))

        # Seed 5 unrelated pinned chunks + 1 relevant active chunk; verify dense-cone tail noise
        # (cos ~0.50 on all unrelated docs vs ~0.95 on the true hit) does not drown out the #1 answer.
        for i in range(5):
            add_lesson(
                self.vault,
                "Alpha_App",
                f"Unrelated pinned law {i}",
                symptom=f"Unrelated topic {i}",
                root_cause="Unrelated cause",
                guardrail="Unrelated guardrail",
                status="pinned",
            )
        add_lesson(
            self.vault,
            "Alpha_App",
            "Vulkan driver spillover to host RAM",
            symptom="GPU layers spilled into system memory after auto upgrade",
            root_cause="Backend 2.84 regression",
            guardrail="Pin Vulkan backend to 2.83.0",
            status="active",
        )

        class _AnisotropicEmbedHandler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                return

            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                inputs = body.get("input", [])
                data = []
                for idx, txt in enumerate(inputs):
                    low = str(txt).lower()
                    # Shared base component [0.7, ...] puts unrelated docs around cos=0.50.
                    if "vulkan" in low or "spilling gpu" in low:
                        vec = [0.7, 0.7, 0.0, 0.0]
                    else:
                        vec = [0.7, 0.0, 0.7, 0.0]
                    data.append({"index": idx, "embedding": vec})
                payload = json.dumps({"data": data}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Connection", "close")
                self.end_headers()
                try:
                    self.wfile.write(payload)
                except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
                    return

        class _QuietHTTPServer(http.server.HTTPServer):
            def handle_error(self, request: object, client_address: object) -> None:
                exc = sys.exc_info()[1]
                if isinstance(exc, (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
                    return
                super().handle_error(request, client_address)

        server = _QuietHTTPServer(("127.0.0.1", 0), _AnisotropicEmbedHandler)
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            res = recall(
                self.vault,
                "spilling gpu layers into ram",
                project="Alpha_App",
                embeddings_override={
                    "enabled": True,
                    "endpoint": f"http://127.0.0.1:{port}/v1/embeddings",
                    "model": "text-embedding-nomic-embed-text-v1.5",
                    "timeout_s": 2.0,
                },
            )
            self.assertEqual(res["retrieval_mode"], "fts5+embeddings_rrf")
            self.assertGreaterEqual(res["count"], 1)
            self.assertIn("Vulkan driver spillover", res["results"][0]["title"])
        finally:
            server.shutdown()
            server.server_close()

    def test_embeddings_red_team_nan_corrupt_blob_hung_and_empty_query(self) -> None:
        import time

        add_lesson(
            self.vault,
            "Alpha_App",
            "Vulkan backend spillover",
            symptom="GPU weights spilled to RAM",
            root_cause="Backend regression",
            guardrail="Pin Vulkan backend",
            status="active",
        )
        mode_box = {"mode": "nan"}

        class _HostileHandler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                return

            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(length).decode("utf-8"))
                n = len(body.get("input", []))
                m = mode_box["mode"]
                if m == "nan":
                    items = ",".join(f'{{"index":{i},"embedding":[NaN, 1.0, 0.0]}}' for i in range(n))
                    payload = f'{{"data":[{items}]}}'.encode()
                elif m == "inf":
                    items = ",".join(f'{{"index":{i},"embedding":[Infinity, 1.0, 0.0]}}' for i in range(n))
                    payload = f'{{"data":[{items}]}}'.encode()
                elif m == "zero":
                    payload = json.dumps({"data": [{"index": i, "embedding": [0.0, 0.0, 0.0]} for i in range(n)]}).encode()
                elif m == "hang":
                    time.sleep(1.5)
                    payload = json.dumps({"data": [{"index": i, "embedding": [1.0, 0.0, 0.0]} for i in range(n)]}).encode()
                else:
                    payload = json.dumps({"data": [{"index": i, "embedding": [1.0, 0.0, 0.0]} for i in range(n)]}).encode()
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                except BrokenPipeError:
                    return

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _HostileHandler)
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            ep = f"http://127.0.0.1:{port}/v1/embeddings"
            # 1. NaN / Inf / all-zero vectors are rejected and NEVER cached.
            for bad in ("nan", "inf", "zero"):
                mode_box["mode"] = bad
                r = recall(self.vault, "Vulkan spillover", project="Alpha_App", embeddings_override={"enabled": True, "endpoint": ep, "model": "hostile", "timeout_s": 1.0})
                self.assertEqual(r["retrieval_mode"], "fts5_fallback")
                with MemoryIndex(self.vault) as idx:
                    self.assertEqual(idx.stats()["vectors_cached"], 0)

            # 2. Hung server fails fast within query timeout_s (never amplified by 15s bulk sync timeout).
            mode_box["mode"] = "hang"
            t0 = time.perf_counter()
            r_hang = recall(self.vault, "Vulkan spillover", project="Alpha_App", embeddings_override={"enabled": True, "endpoint": ep, "model": "hostile", "timeout_s": 0.3})
            elapsed = time.perf_counter() - t0
            self.assertEqual(r_hang["retrieval_mode"], "fts5_fallback")
            self.assertLess(elapsed, 0.9)

            # 3. Corrupted SQLite vec_blob never crashes recall().
            mode_box["mode"] = "ok"
            recall(self.vault, "Vulkan", project="Alpha_App", embeddings_override={"enabled": True, "endpoint": ep, "model": "hostile", "timeout_s": 1.0})
            with MemoryIndex(self.vault) as idx:
                idx.conn.execute("UPDATE chunks_vec SET vec_blob = X'deadbeef', dims = 768")
                idx.conn.commit()
            r_corrupt = recall(self.vault, "Vulkan", project="Alpha_App", embeddings_override={"enabled": True, "endpoint": ep, "model": "hostile", "timeout_s": 1.0})
            self.assertEqual(r_corrupt["status"], "ok")
            self.assertGreaterEqual(r_corrupt["count"], 1)

            # 4. Empty / whitespace queries short-circuit cleanly with 0 results and 0 HTTP calls.
            for empty_q in ("", "   "):
                r_empty = recall(self.vault, empty_q, project="Alpha_App", embeddings_override={"enabled": True, "endpoint": ep, "model": "hostile", "timeout_s": 1.0})
                self.assertEqual(r_empty["count"], 0)
                self.assertEqual(r_empty["retrieval_mode"], "fts5")
        finally:
            server.shutdown()
            server.server_close()

    def test_hygiene_principle_bleed_and_tree_sync(self) -> None:
        with self.assertRaises(ValueError):
            promote_principle(
                self.vault,
                "Leaky rule for Alpha_App",
                context="Found while debugging Alpha_App",
                rule="Never leak project names",
            )
        ok = promote_principle(
            self.vault,
            "Separate Engine Code From Mutable User State",
            context="Locking mutable state inside read-only runtime seals blocks emergency curation.",
            rule="Keep runtime binaries read-only and user data writable with Git rollback.",
        )
        self.assertEqual(ok["principle_id"], "PRIN-01")

        # Sync directory indexes and a temp repo tree.
        fake_repo = self.tmp_path / "repo"
        fake_repo.mkdir()
        (fake_repo / "README.md").write_text("# Demo\n", encoding="utf-8")
        tr = sync_project_tree(self.vault, "Alpha_App", repo_path=fake_repo)
        self.assertEqual(tr["status"], "ok")
        di = sync_directory_indexes(self.vault)
        self.assertEqual(di["project_count"], 2)

        aud = audit_vault(self.vault)
        self.assertEqual(aud["error_count"], 0)
        self.assertEqual(aud["warning_count"], 0)

    def test_migrate_v038_vault_dry_run_and_live(self) -> None:
        # Simulate v0.3.8 read-only locks & governance_seal.json.
        seal = self.vault / "Directory" / "governance_seal.json"
        seal.write_text('{"locked": true}\n', encoding="utf-8")
        agents = self.vault / "AGENTS.md"
        os.chmod(seal, 0o444)
        os.chmod(agents, 0o444)

        dry = migrate_vault(self.vault, dry_run=True)
        self.assertTrue(dry["dry_run"])
        self.assertEqual(dry["readonly_files_found"], 2)
        self.assertEqual(dry["unlocked_count"], 0)
        self.assertTrue(seal.exists())
        self.assertFalse(bool(agents.stat().st_mode & stat.S_IWUSR))

        live = migrate_vault(self.vault, dry_run=False)
        self.assertFalse(live["dry_run"])
        self.assertEqual(live["unlocked_count"], 2)
        self.assertFalse(seal.exists())
        self.assertTrue(bool(agents.stat().st_mode & stat.S_IWUSR))

        aud = audit_vault(self.vault)
        self.assertEqual(aud["error_count"], 0)
        self.assertEqual(aud["warning_count"], 0)

    def test_dated_handoffs_verbatim_backslash_safety_and_forking(self) -> None:
        # 1. Verify backslashes, Windows paths, and regex backreferences never crash or corrupt.
        tricky_body = (
            "# Alpha_App — Backslash & Rich Markdown Handoff\n\n"
            r"- Fixed Windows path `D:\Unpacked\1_build\app.py` and regex `\1`, `\g<0>`, `\d+`." + "\n"
            "- Embedded memory anchor: `LL-001`.\n"
            "- Referenced file: `src/app.py#L10-L25`.\n"
        )
        res1 = save_handoff(
            self.vault,
            "Alpha_App",
            summary=r"Fixed D:\Unpacked\1_build\app.py and \1 regex",
            next_steps=["- Already dashed step", "* Star step", "Plain step"],
            repo_head_sha="1111aaaa",
            body=tricky_body,
            title="Windows Regex Fix",
            vrf_receipt="VRF-1234567890ab",
        )
        self.assertEqual(res1["status"], "ok")
        p1 = Path(res1["handoff_file"])
        self.assertTrue(p1.is_file())
        self.assertEqual(p1.parent, self.vault / "Handoffs" / "Alpha_App")
        self.assertIn("LL-001", res1["memory_anchors"])
        self.assertIn("src/app.py", res1["referenced_files"])
        p1_text = p1.read_text(encoding="utf-8")
        self.assertIn(r"D:\Unpacked\1_build\app.py", p1_text)
        self.assertIn(r"\1", p1_text)
        self.assertNotIn("- - Already dashed step", p1_text)
        self.assertIn("- Already dashed step", p1_text)

        # 2. Verify Handoffs/ files & hub SESSION-HANDOFF pointer are excluded from FTS5 recall (zero recall pollution).
        rec_pollution = recall(self.vault, "Backslash Rich Markdown Unpacked", project="Alpha_App")
        self.assertEqual(rec_pollution["count"], 0)

        # 3. Create a second dated handoff and verify newest-default + explicit forking.
        res2 = save_handoff(
            self.vault,
            "Alpha_App",
            summary="Phase 2 continuation",
            body="# Alpha_App — Phase 2 Continuation\n\nSecond checkpoint body.\n",
            title="Phase 2 Continuation",
            repo_head_sha="2222bbbb",
        )
        listed = list_handoffs(self.vault, "Alpha_App")
        self.assertEqual(len(listed), 2)
        self.assertEqual(listed[0]["file"], Path(res2["handoff_file"]).name)

        ks_latest = kickstart(self.vault, "Alpha_App")
        self.assertEqual(ks_latest["handoff"]["source"], "dated_file")
        self.assertIn("Second checkpoint body", ks_latest["handoff"]["content"])

        ks_fork = kickstart(self.vault, "Alpha_App", handoff_file="windows-regex-fix")
        self.assertEqual(ks_fork["handoff"]["file"], p1.name)
        self.assertIn(r"\g<0>", ks_fork["handoff"]["content"])

        with self.assertRaises(ValueError):
            kickstart(self.vault, "Alpha_App", handoff_file="../escape.md")

        # 4. Verify earlier code-fence example markers in hub are never clobbered.
        hub = self.vault / "Projects" / "Alpha_App" / "Alpha_App.md"
        hub.write_text(
            '---\nproject: "Alpha_App"\nentity: "OrgA"\ncompartment: "private"\n'
            'repo_head_sha: "old0000"\nlast_synced: "2026-01-01"\n---\n\n'
            "# Alpha_App\n\n```markdown\n<!-- SESSION-HANDOFF:START -->\nExample\n<!-- SESSION-HANDOFF:END -->\n```\n\n"
            "## Session Handoff\n<!-- SESSION-HANDOFF:START -->\nReal\n<!-- SESSION-HANDOFF:END -->\n",
            encoding="utf-8",
        )
        save_handoff(self.vault, "Alpha_App", summary="Preserve example fence", repo_head_sha="3333cccc")
        hub_after = hub.read_text(encoding="utf-8")
        self.assertIn("Example", hub_after)
        self.assertIn('repo_head_sha: "3333cccc"', hub_after)

    def test_kickstart_interim_drift_anchors_git_and_pinned_manifest(self) -> None:
        # Build a tiny real git repo with two commits to verify Git drift + modified referenced files.
        repo = self.tmp_path / "alpha_repo"
        repo.mkdir()
        (repo / "src").mkdir()
        (repo / "src" / "core.py").write_text("x = 1\n", encoding="utf-8")
        git_env = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "t@example.com"}
        subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True, env=git_env)
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True, env=git_env)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "initial"], check=True, env=git_env)
        sha1 = subprocess.run(["git", "-C", str(repo), "rev-parse", "--short=12", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()

        # Bind Alpha_App hub to repo and add lessons/invariants.
        hub = self.vault / "Projects" / "Alpha_App" / "Alpha_App.md"
        hub.write_text(
            hub.read_text(encoding="utf-8").replace('local_path: ""', f'local_path: "{repo.as_posix()}"'),
            encoding="utf-8",
        )
        add_lesson(
            self.vault,
            "Alpha_App",
            "Anchor lesson that will be archived",
            symptom="S1",
            root_cause="R1",
            guardrail="G1",
            status="active",
        )
        res_ho = save_handoff(
            self.vault,
            "Alpha_App",
            body="# Handoff\n\nAnchored `LL-001` and missing `LL-999` touching `src/core.py#L1-L1`.\n",
            title="Baseline Checkpoint",
            repo_head_sha=sha1,
        )
        # Backdate handoff created date to 2020-01-01 so new lessons register as newer.
        hfile = Path(res_ho["handoff_file"])
        hfile.write_text(
            hfile.read_text(encoding="utf-8").replace('created: "20', 'created: "2020-01-01T00:00:00" # orig "20', 1),
            encoding="utf-8",
        )
        # Make an interim commit modifying src/core.py, archive LL-001, and add LL-002 + many pinned invariants.
        (repo / "src" / "core.py").write_text("x = 2\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True, env=git_env)
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "second commit"], check=True, env=git_env)
        set_lesson_status(self.vault, "Alpha_App", "LL-001", "archived", reason="superseded")
        add_lesson(
            self.vault,
            "Alpha_App",
            "New lesson added while stale",
            symptom="S2",
            root_cause="R2",
            guardrail="G2",
            status="pinned",
        )
        lessons_md = self.vault / "Projects" / "Alpha_App" / "Alpha_App_Lessons_Learned.md"
        extra_rows = "\n".join(
            f"| **`mod_{i}.py`** | Keep invariant {i} {'details ' * 40} | Never regress {i} | `LL-002` |"
            for i in range(1, 9)
        )
        lessons_md.write_text(
            lessons_md.read_text(encoding="utf-8").replace(
                "<!-- SUBSYSTEM-INVARIANTS:END -->",
                f"{extra_rows}\n<!-- SUBSYSTEM-INVARIANTS:END -->",
            ),
            encoding="utf-8",
        )

        # Run kickstart with a small budget to verify pinned_index exposes ALL pinned items with zero silent drops.
        ks = kickstart(self.vault, "Alpha_App", query="core", char_budget=2400)
        ic = ks["interim_changes"]
        self.assertIsNotNone(ic)
        self.assertEqual(ic["git"]["status"], "DRIFT_DETECTED")
        self.assertEqual(ic["git"]["commits_since_handoff"], 1)
        self.assertIn("src/core.py", ic["modified_referenced_files"])
        flags = {c["anchor"]: c["flag"] for c in ic["changed_or_missing_anchors"]}
        self.assertEqual(flags.get("LL-001"), "ARCHIVED_SINCE_HANDOFF")
        self.assertEqual(flags.get("LL-999"), "MISSING_OR_RENAMED")
        self.assertTrue(any("LL-002" in nm["title"] for nm in ic["new_memories_since_handoff"]))
        # Active project new memories must sort ahead of shared Principles/Host_Runtime memories.
        self.assertEqual(ic["new_memories_since_handoff"][0]["project"], "Alpha_App")
        self.assertGreater(ks["pinned_omitted"], 0)
        self.assertEqual(len(ks["pinned_index"]), ks["pinned_total"])
        self.assertTrue(any(not item["included_full"] for item in ks["pinned_index"]))

    def test_handoff_cross_entity_audit_and_mcp_parity(self) -> None:
        # Cross-entity link inside Handoffs/ must be caught by audit_vault().
        res = dispatch_tool_call(
            "homunculus_memory",
            {
                "action": "handoff",
                "memory_root": str(self.vault),
                "project": "Alpha_App",
                "title": "MCP Rich Handoff",
                "body": "# Handoff\n\nSee [bad link](../../Projects/Beta_Client/Beta_Client.md)\n",
            },
        )
        self.assertEqual(res["status"], "ok")
        listed = dispatch_tool_call(
            "homunculus_memory",
            {"action": "list_handoffs", "memory_root": str(self.vault), "project": "Alpha_App"},
        )
        self.assertEqual(listed["count"], 1)
        aud = audit_vault(self.vault)
        self.assertTrue(any(f["code"] == "CROSS_ENTITY_LINK" and "Handoffs/Alpha_App" in f["file"] for f in aud["findings"]))

    def test_archive_lesson_id_allocation_and_status_priority(self) -> None:
        # Pre-seed an Archive/ ledger with LL-001..LL-005 so live ledger has no LL-001 yet.
        arch_dir = self.vault / "Projects" / "Alpha_App" / "Archive"
        arch_dir.mkdir(parents=True, exist_ok=True)
        arch_file = arch_dir / "Alpha_App_Lessons_Archive.md"
        arch_file.write_text(
            "### `LL-001` [TIER5] — Old archived rule\n- **Guardrail:** Historical.\n\n"
            "### `LL-005` [TIER5] — Fifth archived rule\n- **Guardrail:** Historical 5.\n",
            encoding="utf-8",
        )
        # 1. add_lesson must allocate LL-006 (never collide with archived LL-001..LL-005).
        added = add_lesson(
            self.vault,
            "Alpha_App",
            "Live lesson after archive",
            symptom="S",
            root_cause="R",
            guardrail="UniqueArchiveCollisionCanary881",
            status="active",
        )
        self.assertEqual(added["lesson_id"], "LL-006")

        # 2. Even if an explicit duplicate ID (LL-001) exists in BOTH live & Archive/,
        #    set_lesson_status must update the LIVE file first so recall suppression works.
        add_lesson(
            self.vault,
            "Alpha_App",
            "Live duplicate LL-001 canary",
            symptom="S2",
            root_cause="R2",
            guardrail="LiveDupCanary992",
            status="active",
            lesson_id="LL-001",
        )
        self.assertGreaterEqual(recall(self.vault, "LiveDupCanary992", project="Alpha_App")["count"], 1)
        st = set_lesson_status(self.vault, "Alpha_App", "LL-001", "archived", reason="superseded")
        self.assertTrue(st["file"].endswith("Alpha_App_Lessons_Learned.md"))
        self.assertEqual(recall(self.vault, "LiveDupCanary992", project="Alpha_App", include_archived=False)["count"], 0)
        self.assertGreaterEqual(recall(self.vault, "LiveDupCanary992", project="Alpha_App", include_archived=True)["count"], 1)

    def test_ledger_memory_line_for_recall_preflight_and_kickstart(self) -> None:
        add_lesson(
            self.vault,
            "Alpha_App",
            "LedgerLineCanary for parser.py",
            symptom="Parser dropped token",
            root_cause="Regex missed escape",
            guardrail="Always validate parser.py escape handling",
            files=["src/parser.py"],
            status="pinned",
        )
        rec_empty = recall(self.vault, "   ", project="Alpha_App")
        self.assertEqual(rec_empty["ledger_memory_line"], "Alpha_App (recall, fts5): 0 hits")

        rec = recall(self.vault, "LedgerLineCanary", project="Alpha_App")
        self.assertIn("Alpha_App (recall, fts5):", rec["ledger_memory_line"])
        self.assertIn("hits [", rec["ledger_memory_line"])

        pf = preflight(self.vault, "Alpha_App", "src/parser.py")
        self.assertIn("Alpha_App (preflight: parser.py,", pf["ledger_memory_line"])
        self.assertIn("pinned,", pf["ledger_memory_line"])

        ks = kickstart(self.vault, "Alpha_App", query="LedgerLineCanary")
        self.assertIn("Alpha_App (kickstart,", ks["ledger_memory_line"])
        self.assertIn("pinned | recall:", ks["ledger_memory_line"])


if __name__ == "__main__":
    unittest.main()
