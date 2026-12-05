"""Phase 2 unit tests: Markdown-first FTS5 memory engine, opt-in embeddings, hygiene, and migration."""

from __future__ import annotations

import http.server
import json
import os
import stat
import sys
import tempfile
import threading
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from homunculus.memory import (
    MemoryIndex,
    add_lesson,
    audit_vault,
    init_memory,
    init_project,
    kickstart,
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


if __name__ == "__main__":
    unittest.main()
