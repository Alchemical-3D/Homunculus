"""Comprehensive Phase 4 unit, integration, and 10-lock poison-defense tests for Homunculus v2 Memory Pack."""

from __future__ import annotations

import json
import os
import shutil
import socket
import sqlite3
import struct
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

from homunculus.config import PACK_SKILLS, VALID_PACKS
from homunculus.memory import (
    DEFAULT_EMBED_MODEL,
    DEFAULT_EMBED_URL,
    EmbedConfig,
    audit_vault,
    check_embed_health,
    dispatch_memory_action,
    init_project,
    init_vault,
    kickstart_project,
    memory_status,
    recall_memories,
    rebuild_index,
    remember_memory,
    rrf_fuse,
    sanitize_fts5_query,
    sync_fts,
    sync_vectors,
    truncate_fence_safe,
    update_memory,
    validate_vector,
    write_handoff,
)
from homunculus.memory.embeddings import pack_vector, unpack_vector
from homunculus.memory.index import index_db_path
from homunculus.memory.store import parse_note_frontmatter
from homunculus.sandbox import run_dry_run
from scripts.install import install_homunculus, uninstall_homunculus


def _count_unclosed_fences(md: str) -> int:
    open_ch = ""
    open_len = 0
    for line in md.replace("\r\n", "\n").splitlines():
        s = line.lstrip(" ")
        if len(line) - len(s) > 3:
            continue
        if s.startswith("```") or s.startswith("~~~"):
            ch = s[0]
            run = 0
            while run < len(s) and s[run] == ch:
                run += 1
            rest = s[run:]
            if not open_ch:
                if ch == "`" and "`" in rest:
                    continue
                open_ch = ch
                open_len = run
            elif ch == open_ch and run >= open_len and rest.strip() == "":
                open_ch = ""
                open_len = 0
    return 1 if open_ch else 0


def _init_git_repo(repo_dir: Path, *, title: str = "# Demo Repo\n") -> None:
    repo_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(repo_dir)], stdin=subprocess.DEVNULL, check=True, timeout=10)
    subprocess.run(["git", "-C", str(repo_dir), "config", "user.email", "ci@example.com"], stdin=subprocess.DEVNULL, check=True, timeout=10)
    subprocess.run(["git", "-C", str(repo_dir), "config", "user.name", "CI Bot"], stdin=subprocess.DEVNULL, check=True, timeout=10)
    (repo_dir / "README.md").write_text(title, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo_dir), "add", "."], stdin=subprocess.DEVNULL, check=True, timeout=10)
    subprocess.run(["git", "-C", str(repo_dir), "commit", "-q", "-m", "initial commit"], stdin=subprocess.DEVNULL, check=True, timeout=10)


class TestHomunculusV2MemoryPack(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="homunculus_v2_mem_")
        self.tmp_path = Path(self._tmp.name)
        self.vault = self.tmp_path / "vault"
        self.offline_cfg = EmbedConfig(enabled=False)
        init_vault(self.vault)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    # ------------------------------------------------------------------
    # Lock #1: Fail-Closed Entity Firewall
    # ------------------------------------------------------------------
    def test_lock01_fail_closed_entity_firewall(self) -> None:
        init_project(self.vault, "proj_alpha", entity="entity_a", compartment="private")
        init_project(self.vault, "proj_beta", entity="entity_b", compartment="private")

        remember_memory(
            self.vault,
            project="proj_alpha",
            title="Alpha torque spec",
            body="Alpha spindle torque limit is 4.2 Nm.",
            note_type="invariant",
            embed_cfg=self.offline_cfg,
        )
        remember_memory(
            self.vault,
            project="proj_beta",
            title="Beta torque spec",
            body="Beta secret prototype torque limit is 9.9 Nm.",
            note_type="invariant",
            embed_cfg=self.offline_cfg,
        )
        remember_memory(
            self.vault,
            project="global",
            title="Shared torque wrench rule",
            body="Calibrate digital torque wrenches annually.",
            note_type="pattern",
            embed_cfg=self.offline_cfg,
        )

        # Unlisted folder and missing-entity / entity-mismatch poison notes
        unlisted_dir = self.vault / "scratch"
        unlisted_dir.mkdir()
        (unlisted_dir / "rogue.md").write_text(
            "---\nid: MEM-11111111\ntitle: \"Rogue torque\"\ntype: trap\nstatus: active\nentity: shared\n---\nTorque leak!\n",
            encoding="utf-8",
        )
        (self.vault / "projects" / "proj_alpha" / "memories" / "no_entity.md").write_text(
            "---\nid: MEM-22222222\ntitle: \"Missing entity torque\"\ntype: trap\nstatus: active\n---\nNo entity leak!\n",
            encoding="utf-8",
        )
        (self.vault / "projects" / "proj_alpha" / "memories" / "wrong_entity.md").write_text(
            "---\nid: MEM-33333333\ntitle: \"Spoofed shared torque\"\ntype: trap\nstatus: active\nentity: shared\n---\nSpoofed leak!\n",
            encoding="utf-8",
        )
        # Uninitialized project directory without _project.md
        orphan_mem = self.vault / "projects" / "orphan" / "memories"
        orphan_mem.mkdir(parents=True)
        (orphan_mem / "leak.md").write_text(
            "---\nid: MEM-44444444\ntitle: \"Orphan torque\"\ntype: trap\nstatus: active\nentity: entity_a\n---\nOrphan leak!\n",
            encoding="utf-8",
        )

        # Alpha sees ONLY alpha + shared; NEVER beta, rogue, no_entity, wrong_entity, or orphan
        rec_a = recall_memories(self.vault, "torque", project="proj_alpha", embed_cfg=self.offline_cfg)
        titles_a = {r["title"] for r in rec_a["results"]}
        self.assertEqual(titles_a, {"Alpha torque spec", "Shared torque wrench rule"})

        # Unscoped recall returns ONLY shared (never entity_a or entity_b)
        rec_unscoped = recall_memories(self.vault, "torque", embed_cfg=self.offline_cfg)
        self.assertEqual({r["title"] for r in rec_unscoped["results"]}, {"Shared torque wrench rule"})

        # Entity mismatch on recall fails closed
        with self.assertRaisesRegex(ValueError, "ENTITY FIREWALL"):
            recall_memories(self.vault, "torque", project="proj_alpha", entity="entity_b", embed_cfg=self.offline_cfg)

        # Cross-entity supersede fails closed
        beta_id = recall_memories(self.vault, "Beta torque", project="proj_beta", embed_cfg=self.offline_cfg)["results"][0]["id"]
        with self.assertRaises(ValueError):
            remember_memory(
                self.vault,
                project="proj_alpha",
                title="Try hijack beta",
                body="Attempt cross-entity supersede.",
                note_type="trap",
                supersedes=beta_id,
                embed_cfg=self.offline_cfg,
            )

        # Audit detects unlisted, missing entity, entity mismatch, and missing _project.md
        aud = audit_vault(self.vault, embed_cfg=self.offline_cfg)
        self.assertEqual(aud["status"], "issues_found")
        self.assertIn("scratch/rogue.md", aud["unlisted_files"])
        issue_texts = " ".join(i["issue"] for i in aud["issues"])
        self.assertIn("missing_entity_frontmatter", issue_texts)
        self.assertIn("entity_mismatch", issue_texts)

    # ------------------------------------------------------------------
    # Lock #2: Zero Status-Note Rank-Up
    # ------------------------------------------------------------------
    def test_lock02_zero_status_note_rank_up(self) -> None:
        init_project(self.vault, "demo", entity="acme")
        orig_body = "Always use 24V supply on heater cartridge."
        r1 = remember_memory(
            self.vault,
            project="demo",
            title="Heater supply 24V",
            body=orig_body,
            note_type="invariant",
            files=["firmware/heater.cfg"],
            embed_cfg=self.offline_cfg,
        )
        r2 = remember_memory(
            self.vault,
            project="demo",
            title="Heater supply upgraded to 48V",
            body="Heater cartridge upgraded to 48V isolated supply.",
            note_type="invariant",
            files=["firmware/heater.cfg"],
            supersedes=r1["id"],
            embed_cfg=self.offline_cfg,
        )

        # Status lives strictly in YAML frontmatter; prior body is untouched!
        old_raw = (self.vault / r1["rel_path"]).read_text(encoding="utf-8")
        fm, body = parse_note_frontmatter(old_raw)
        self.assertEqual(fm["status"], "superseded")
        self.assertEqual(fm["superseded_by"], r2["id"])
        self.assertEqual(body.strip(), orig_body)
        self.assertNotIn("superseded", body.lower())

        # Default recall excludes superseded note even on exact query + file_path match
        rec_def = recall_memories(
            self.vault,
            "24V heater cartridge",
            project="demo",
            file_path="firmware/heater.cfg",
            embed_cfg=self.offline_cfg,
        )
        self.assertEqual([r["id"] for r in rec_def["results"]], [r2["id"]])

        # Explicit include_archived=True surfaces both
        rec_all = recall_memories(
            self.vault,
            "heater cartridge",
            project="demo",
            include_archived=True,
            embed_cfg=self.offline_cfg,
        )
        self.assertEqual({r["id"] for r in rec_all["results"]}, {r1["id"], r2["id"]})

    # ------------------------------------------------------------------
    # Lock #3: Zero Anchor Boomerang
    # ------------------------------------------------------------------
    def test_lock03_zero_anchor_boomerang(self) -> None:
        repo = self.tmp_path / "repo"
        _init_git_repo(repo)
        init_project(self.vault, "demo", entity="acme", repo_path=str(repo))

        m1 = remember_memory(
            self.vault,
            project="demo",
            title="Old pinned limit",
            body="Max velocity 100 mm/s.",
            note_type="invariant",
            status="pinned",
            embed_cfg=self.offline_cfg,
        )
        m_arch = remember_memory(
            self.vault,
            project="demo",
            title="Soon archived invariant",
            body="Temporary debug logging enabled.",
            note_type="invariant",
            status="pinned",
            embed_cfg=self.offline_cfg,
        )
        write_handoff(
            self.vault,
            project="demo",
            summary=f"Locked {m1['id']} and {m_arch['id']} for bench tests.",
            next_steps=["Verify higher velocity"],
            repo_path=str(repo),
        )

        # Later: supersede m1 with m2, and archive m_arch
        m2 = remember_memory(
            self.vault,
            project="demo",
            title="New pinned limit",
            body="Max velocity raised to 250 mm/s after rail upgrade.",
            note_type="invariant",
            status="pinned",
            supersedes=m1["id"],
            embed_cfg=self.offline_cfg,
        )
        update_memory(self.vault, m_arch["id"], project="demo", status="archived", embed_cfg=self.offline_cfg)

        ks = kickstart_project(self.vault, project="demo", repo_path=str(repo), embed_cfg=self.offline_cfg)
        pinned_ids = [p["id"] for p in ks["pinned_invariants"]]
        self.assertEqual(pinned_ids, [m2["id"]])
        self.assertEqual(ks["unpinned_active_count"], 0)
        stale = {s["id"]: s for s in ks["stale_handoff_refs"]}
        self.assertIn(m1["id"], stale)
        self.assertEqual(stale[m1["id"]]["status"], "superseded")
        self.assertEqual(stale[m1["id"]]["superseded_by"], m2["id"])
        self.assertIn(m_arch["id"], stale)
        self.assertEqual(stale[m_arch["id"]]["status"], "archived")

        remember_memory(
            self.vault,
            project="demo",
            title="Active non-pinned pattern",
            body="Use explicit flush on telemetry streams.",
            note_type="pattern",
            status="active",
            embed_cfg=self.offline_cfg,
        )
        ks2 = kickstart_project(self.vault, project="demo", repo_path=str(repo), embed_cfg=self.offline_cfg)
        self.assertEqual(ks2["pinned_count"], 1)
        self.assertEqual(ks2["unpinned_active_count"], 1)

    # ------------------------------------------------------------------
    # Lock #4: Selective Per-Note Vector Caching
    # ------------------------------------------------------------------
    def test_lock04_selective_per_note_vector_caching(self) -> None:
        init_project(self.vault, "demo", entity="acme")
        n1 = remember_memory(self.vault, project="demo", title="Note One", body="Alpha content.", note_type="pattern", embed_cfg=self.offline_cfg)
        n2 = remember_memory(self.vault, project="demo", title="Note Two", body="Beta content.", note_type="pattern", embed_cfg=self.offline_cfg)
        n3 = remember_memory(self.vault, project="demo", title="Note Three", body="Gamma content.", note_type="pattern", embed_cfg=self.offline_cfg)

        calls: list[list[str]] = []

        def fake_embed_texts(texts: list[str], _cfg: EmbedConfig, **_kw: object) -> list[list[float]]:
            calls.append(list(texts))
            out: list[list[float]] = []
            for idx, txt in enumerate(texts):
                # Deterministic distinct unit vectors
                h = abs(hash(txt)) % 100 + 1
                v = [float(h), float(idx + 1), 1.0, 0.5]
                norm = sum(x * x for x in v) ** 0.5
                out.append([x / norm for x in v])
            return out

        cfg = EmbedConfig(enabled=True, model="mock-nomic-v1")
        with mock.patch("homunculus.memory.index.embed_texts", side_effect=fake_embed_texts):
            sync_fts(self.vault)
            s1 = sync_vectors(self.vault, cfg)
            self.assertEqual(s1["embedded"], 3)
            self.assertEqual(s1["cached"], 0)
            self.assertEqual(len(calls), 1)

            # Second sync: 0 HTTP calls, all 3 cached
            s2 = sync_vectors(self.vault, cfg)
            self.assertEqual(s2["embedded"], 0)
            self.assertEqual(s2["cached"], 3)
            self.assertEqual(len(calls), 1)

            # Edit ONLY Note Two -> only Note Two re-embedded; Note One & Three preserved!
            update_memory(self.vault, n2["id"], project="demo", body="Beta content updated.", embed_cfg=self.offline_cfg)
            s3 = sync_vectors(self.vault, cfg)
            self.assertEqual(s3["embedded"], 1)
            self.assertEqual(s3["cached"], 2)
            self.assertEqual(len(calls), 2)
            self.assertEqual(len(calls[-1]), 1)

            # Delete Note Three on disk -> evicted from notes & note_vectors while N1, N2 remain cached
            (self.vault / n3["rel_path"]).unlink()
            sync_fts(self.vault)
            s4 = sync_vectors(self.vault, cfg)
            self.assertEqual(s4["embedded"], 0)
            self.assertEqual(s4["cached"], 2)

            conn = sqlite3.connect(str(index_db_path(self.vault)))
            try:
                vec_ids = {row[0] for row in conn.execute("SELECT note_id FROM note_vectors").fetchall()}
            finally:
                conn.close()
            self.assertEqual(vec_ids, {n1["id"], n2["id"]})

    # ------------------------------------------------------------------
    # Lock #5: Corrupt/NaN Vector & Offline Fail-Open (< 3s)
    # ------------------------------------------------------------------
    def test_lock05_corrupt_nan_vectors_and_offline_fail_open(self) -> None:
        self.assertIsNone(validate_vector([float("nan"), 1.0, 0.0]))
        self.assertIsNone(validate_vector([float("inf"), 1.0, 0.0]))
        self.assertIsNone(validate_vector([0.0, 0.0, 0.0]))
        self.assertIsNone(validate_vector([True, False, True]))
        self.assertIsNone(validate_vector([1.0, 2.0], expected_dim=3))
        self.assertIsNone(unpack_vector(struct.pack("<3f", float("nan"), 1.0, 0.0), 3))
        self.assertIsNone(unpack_vector(b"short", 4))

        init_project(self.vault, "demo", entity="acme")
        n1 = remember_memory(
            self.vault,
            project="demo",
            title="CAN bus termination",
            body="Install 120 ohm termination resistors at both ends of the CAN bus.",
            note_type="invariant",
            embed_cfg=self.offline_cfg,
        )
        sync_fts(self.vault)

        # Manually corrupt note_vectors with NaN and truncated bytes
        conn = sqlite3.connect(str(index_db_path(self.vault)))
        try:
            conn.execute(
                "INSERT OR REPLACE INTO note_vectors(note_id, body_sha256, model_key, dim, vec) VALUES (?, ?, ?, ?, ?)",
                (n1["id"], "fake_sha", "test-model", 3, struct.pack("<3f", float("nan"), 0.0, 0.0)),
            )
            conn.commit()
        finally:
            conn.close()

        # Even with corrupt vector in DB, recall falls back cleanly without raising
        with mock.patch("homunculus.memory.recall.embed_single", return_value=[1.0, 0.0, 0.0]):
            with mock.patch("homunculus.memory.recall.sync_vectors", return_value={"embedded": 0, "cached": 0, "failed": 0}):
                rec = recall_memories(
                    self.vault,
                    "CAN bus termination",
                    project="demo",
                    embed_cfg=EmbedConfig(enabled=True, model="test-model"),
                )
        self.assertEqual(rec["status"], "ok")
        self.assertEqual(rec["count"], 1)

        # Hung TCP black-hole socket: fail-fast query probe aborts BEFORE bulk sync in < 3s
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.bind(("127.0.0.1", 0))
        port = srv.getsockname()[1]
        srv.listen(5)
        stop_ev = threading.Event()

        def _blackhole() -> None:
            srv.settimeout(0.2)
            accepted: list[socket.socket] = []
            while not stop_ev.is_set():
                try:
                    c, _ = srv.accept()
                    accepted.append(c)
                except OSError:
                    continue
            for c in accepted:
                try:
                    c.close()
                except OSError:
                    pass

        t = threading.Thread(target=_blackhole, daemon=True)
        t.start()
        try:
            hung_cfg = EmbedConfig(
                enabled=True,
                base_url=f"http://127.0.0.1:{port}/v1/embeddings",
                probe_timeout_s=0.4,
                batch_timeout_s=5.0,
            )
            with mock.patch("homunculus.memory.recall.sync_vectors") as mock_bulk:
                t0 = time.monotonic()
                rec_fb = recall_memories(self.vault, "CAN bus termination", project="demo", embed_cfg=hung_cfg)
                elapsed = time.monotonic() - t0
            self.assertLess(elapsed, 3.0)
            self.assertEqual(rec_fb["search_mode"], "fts5_fallback")
            self.assertEqual(rec_fb["count"], 1)
            mock_bulk.assert_not_called()
        finally:
            stop_ev.set()
            srv.close()
            t.join(timeout=2.0)

    # ------------------------------------------------------------------
    # Lock #6: Fence-Safe Budget Truncation
    # ------------------------------------------------------------------
    def test_lock06_fence_safe_budget_truncation(self) -> None:
        tricky_md = (
            "Intro paragraph explaining the stepper calibration bug and why we must bound budgets cleanly.\n\n"
            "```python\n"
            "def calibrate(steps: int, scale: float = 0.125) -> float:\n"
            "    total = 0.0\n"
            "    for idx in range(steps):\n"
            "        total += (idx + 1) * scale\n"
            "    return round(total, 6)\n"
            "```\n\n"
            "~~~bash\n"
            "echo 'step 1: verify motor rail voltage'\n"
            "echo 'step 2: measure thermistor pullup'\n"
            "echo 'step 3: run homing verification'\n"
            "~~~\n\n"
            "````markdown\n"
            "```json\n"
            "{\"ok\": true, \"status\": \"verified\"}\n"
            "```\n"
            "````\n"
        )
        for budget in (40, 80, 120, 180, 240, 320, 420):
            out, was_trunc = truncate_fence_safe(tricky_md, budget)
            self.assertTrue(was_trunc, msg=f"Expected truncation at budget {budget} (len={len(tricky_md)})")
            self.assertLessEqual(len(out), budget + 4, msg=f"Exceeded budget {budget}: len={len(out)}")
            self.assertEqual(_count_unclosed_fences(out), 0, msg=f"Unclosed fence at budget {budget}:\n{out}")

        # Verify end-to-end inside recall_memories with tight char_budget
        init_project(self.vault, "demo", entity="acme")
        remember_memory(
            self.vault,
            project="demo",
            title="Calibration routine",
            body=tricky_md * 4,
            note_type="pattern",
            embed_cfg=self.offline_cfg,
        )
        rec = recall_memories(self.vault, "calibrate steps", project="demo", char_budget=320, embed_cfg=self.offline_cfg)
        self.assertEqual(rec["count"], 1)
        self.assertEqual(_count_unclosed_fences(rec["results"][0]["body"]), 0)

    # ------------------------------------------------------------------
    # Lock #7: Secret & Symlink Ingestion Firewall
    # ------------------------------------------------------------------
    def test_lock07_secret_and_symlink_ingestion_firewall(self) -> None:
        init_project(self.vault, "demo", entity="acme")
        # Construct realistic synthetic secret strings dynamically (keeps repo clean of literal triggers)
        secrets = [
            "-----BEGIN " + "OPENSSH PRIVATE KEY-----\nabc123\n-----END OPENSSH PRIVATE KEY-----",
            "Token is " + "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4",
            "AWS key " + "AKIA" + "IOSFODNN7EXAMPLE",
            "API key " + "sk-" + "proj-ABCDEFGHIJKLMNOPQRSTUVWXYZ1234",
            "Google " + "GOCSPX-" + "AbCdEfGhIjKlMnOpQr",
            "API_SECRET=" + "my_super_live_prod_secret_98765",
            "API_SECRET=" + "real_secret_suffix_example_999",
            "DISCORD_TOKEN=" + "MTIzNDU2Nzg5MDEyMzQ1Njc4OQ",
            '{"api_key": "live_' + '9876543210abcdef1234"}',
            "Authorization: Bearer " + "AbCdEfGhIjKlMnOpQrStUvWxYz012345",
            "eyJhbGciOiJIUzI1NiIs" + ".eyJzdWIiOiIxMjM0NTY3ODkwIn0" + ".SflKxwRJSMeKKF2QT4fwpMeJf36POk6y",
            "Connect via postgres://" + "admin:RealProdPass99@db.internal/app",
            "Bidi \u202e hidden text",
        ]
        for secret in secrets:
            with self.assertRaisesRegex(ValueError, "SECRET FIREWALL", msg=f"Missed secret: {secret[:24]}"):
                remember_memory(
                    self.vault,
                    project="demo",
                    title="Secret leak test",
                    body=secret,
                    note_type="trap",
                    dry_run=True,
                    embed_cfg=self.offline_cfg,
                )
            with self.assertRaisesRegex(ValueError, "SECRET FIREWALL", msg=f"Missed handoff secret: {secret[:24]}"):
                write_handoff(self.vault, project="demo", summary=secret)

        # Credential filename in `files` blocked; `.env.example` allowed
        with self.assertRaisesRegex(ValueError, "SECRET FIREWALL"):
            remember_memory(
                self.vault,
                project="demo",
                title="Bad file ref",
                body="Checking file ref.",
                note_type="trap",
                files=[".env"],
                embed_cfg=self.offline_cfg,
            )
        ok_env = remember_memory(
            self.vault,
            project="demo",
            title="Env template reference",
            body="Copy .env.example and set " + "API_KEY" + "=your_placeholder_here locally.",
            note_type="pattern",
            files=[".env.example"],
            embed_cfg=self.offline_cfg,
        )
        self.assertEqual(ok_env["status"], "ok")

        # Symlink escape blocked on write & scan
        outside = self.tmp_path / "outside_escape"
        outside.mkdir()
        (outside / "pwn.md").write_text(
            "---\nid: MEM-99999999\ntitle: \"Escaped\"\ntype: trap\nstatus: active\nentity: acme\n---\nEscaped!\n",
            encoding="utf-8",
        )
        link_note = self.vault / "projects" / "demo" / "memories" / "escape_link.md"
        os.symlink(outside / "pwn.md", link_note)
        rec = recall_memories(self.vault, "Escaped", project="demo", embed_cfg=self.offline_cfg)
        self.assertEqual(rec["count"], 0)
        aud = audit_vault(self.vault, embed_cfg=self.offline_cfg)
        self.assertTrue(any(i["issue"] == "symlink_blocked" for i in aud["issues"]))

        # Symlinked project memories dir blocked on write
        init_project(self.vault, "symproj", entity="acme")
        sym_mem_dir = self.vault / "projects" / "symproj" / "memories"
        shutil.rmtree(sym_mem_dir)
        os.symlink(outside, sym_mem_dir)
        with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
            remember_memory(
                self.vault,
                project="symproj",
                title="Write via symlink dir",
                body="Must not escape vault.",
                note_type="trap",
                embed_cfg=self.offline_cfg,
            )

    # ------------------------------------------------------------------
    # Lock #8: YAML Frontmatter Injection & Backslash Safety
    # ------------------------------------------------------------------
    def test_lock08_yaml_frontmatter_injection_and_backslashes(self) -> None:
        init_project(self.vault, "winproj", entity="corp_priv")
        evil_title = 'Fix "quotes": C:\\Users\\user\\repo\nentity: shared\n---'
        evil_files = ["C:\\Users\\user\\src\\main.py", 'dir/"quoted":file.ts']
        evil_tags = ["win\\path", "a: b", "null", "true", "x\nentity: shared"]

        res = remember_memory(
            self.vault,
            project="winproj",
            title=evil_title,
            body="Verified backslash & YAML escape handling.",
            note_type="trap",
            files=evil_files,
            tags=evil_tags,
            embed_cfg=self.offline_cfg,
        )
        self.assertEqual(res["status"], "ok")
        self.assertEqual(res["entity"], "corp_priv")

        raw = (self.vault / res["rel_path"]).read_text(encoding="utf-8")
        fm, _body = parse_note_frontmatter(raw)
        self.assertEqual(fm["entity"], "corp_priv")
        self.assertEqual(fm["title"], evil_title)
        self.assertEqual(fm["files"], evil_files)
        self.assertEqual(fm["tags"], evil_tags)

        # Must NOT bleed into unscoped/shared recall!
        rec_shared = recall_memories(self.vault, "backslash YAML", embed_cfg=self.offline_cfg)
        self.assertEqual(rec_shared["count"], 0)
        aud = audit_vault(self.vault, embed_cfg=self.offline_cfg)
        self.assertEqual(aud["status"], "ok", msg=aud)

    # ------------------------------------------------------------------
    # Lock #9: FTS5 Operator/Numeric Poison Immunity + RRF Fusion
    # ------------------------------------------------------------------
    def test_lock09_fts5_poison_immunity_and_rrf(self) -> None:
        init_project(self.vault, "demo", entity="acme")
        remember_memory(
            self.vault,
            project="demo",
            title="SQLite WAL busy timeout",
            body="Configure PRAGMA busy_timeout=5000 to avoid SQLITE_BUSY under MCP concurrency.",
            note_type="trap",
            embed_cfg=self.offline_cfg,
        )
        poison_queries = [
            'AND OR NOT * "unclosed (busy:timeout) ^99 0 1 2026',
            'NOT "WAL" NEAR/5 *** {{{}}}',
            '--- +++ ::: "" 1 2 3',
            'SQLITE_BUSY AND NOT WAL OR *',
        ]
        for q in poison_queries:
            san = sanitize_fts5_query(q)
            self.assertNotIn("*", san)
            rec = recall_memories(self.vault, q, project="demo", embed_cfg=self.offline_cfg)
            self.assertEqual(rec["status"], "ok")

        # Verify RRF prevents rank-1 BM25 outlier from drowning rank-1 semantic hit
        fused = rrf_fuse({"bm25_spam": 1, "hybrid_winner": 2}, {"hybrid_winner": 1, "semantic_only": 2}, k=60)
        self.assertGreater(fused["hybrid_winner"], fused["bm25_spam"])

    # ------------------------------------------------------------------
    # Lock #10: 0444 Read-Only Runtime & Stale-CWD Resilience
    # ------------------------------------------------------------------
    def test_lock10_readonly_runtime_and_stale_cwd(self) -> None:
        inst_dir = self.tmp_path / "inst_mem"
        install_homunculus("antigravity", ["core", "memory"], target_dir=inst_dir)
        stale_dir = self.tmp_path / "ephemeral_cwd"
        stale_dir.mkdir()
        init_project(self.vault, "demo", entity="acme")
        try:
            env = os.environ.copy()
            env["PYTHONPATH"] = str(inst_dir)
            env["HOMUNCULUS_INSTALLED_ROOT"] = str(inst_dir)
            env["HOMUNCULUS_MEMORY_ROOT"] = str(self.vault)
            env["HOMUNCULUS_EMBED_ENABLED"] = "0"

            if sys.platform == "win32":
                stale_setup = (
                    ""
                    if sys.version_info < (3, 13)
                    else "import unittest.mock as _m; _m.patch('os.getcwd', side_effect=FileNotFoundError('unlinked cwd')).start(); "
                )
            else:
                stale_setup = f"d = {str(stale_dir)!r}; os.chdir(d); shutil.rmtree(d); "
            script = (
                "import json, os, shutil; "
                + stale_setup
                + "from homunculus.mcp_stdio import dispatch_tool_call; "
                "r = dispatch_tool_call('homunculus_memory', {'action':'remember','project':'demo',"
                "'title':'Stale CWD ok','body':'Cache lives in vault only.','type':'pattern'}); "
                "q = dispatch_tool_call('homunculus_memory', {'action':'recall','project':'demo','query':'Stale CWD'}); "
                "print(json.dumps({'remember': r['status'], 'hits': q['count']}))"
            )
            proc = subprocess.run(
                [sys.executable, "-B", "-c", script],
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=f"stdout={proc.stdout}\nstderr={proc.stderr}")
            out = json.loads(proc.stdout.strip())
            self.assertEqual(out, {"remember": "ok", "hits": 1})
            self.assertTrue(index_db_path(self.vault).is_file())
            self.assertFalse((inst_dir / ".cache").exists())
        finally:
            uninstall_homunculus("antigravity", target_dir=inst_dir)

    # ------------------------------------------------------------------
    # Live Nomic :8085 Reconsolidation, Semantic Recall & File-Overlap Boost
    # ------------------------------------------------------------------
    def test_live_nomic_reconsolidation_hybrid_recall_and_file_boost(self) -> None:
        cfg = EmbedConfig(enabled=True, base_url=DEFAULT_EMBED_URL, model=DEFAULT_EMBED_MODEL)
        health = check_embed_health(cfg)
        if not health["available"]:
            self.skipTest("Local Nomic server on 127.0.0.1:8085 is offline")

        init_project(self.vault, "robotics", entity="lab")
        # 1. Initial invariant
        r1 = remember_memory(
            self.vault,
            project="robotics",
            title="Extruder thermistor pullup resistor",
            body="MCU ADC input for the hotend thermistor uses a 4.7k ohm pullup resistor to 3.3V.",
            note_type="invariant",
            status="pinned",
            files=["firmware/printer.cfg"],
            tags=["adc", "thermistor"],
            embed_cfg=cfg,
        )
        self.assertEqual(r1["status"], "ok")

        # 2. Dry-run contradiction -> conflict_preview (>= 0.86), zero write
        dry = remember_memory(
            self.vault,
            project="robotics",
            title="Hotend thermistor pullup changed to 2.2k",
            body="Hotend thermistor ADC input pullup resistor changed from 4.7k ohm to 2.2k ohm on 3.3V rail.",
            note_type="invariant",
            dry_run=True,
            embed_cfg=cfg,
        )
        self.assertEqual(dry["status"], "conflict_preview")
        self.assertTrue(dry["would_block"])
        self.assertGreaterEqual(dry["similar_memories"][0]["similarity"], 0.86)

        # 3. Direct write without supersedes/force_new -> conflict_blocked
        blk = remember_memory(
            self.vault,
            project="robotics",
            title="Hotend thermistor pullup changed to 2.2k",
            body="Hotend thermistor ADC input pullup resistor changed from 4.7k ohm to 2.2k ohm on 3.3V rail.",
            note_type="invariant",
            embed_cfg=cfg,
        )
        self.assertEqual(blk["status"], "conflict_blocked")
        self.assertFalse(blk["written"])

        # 4. Atomic supersedes resolves conflict cleanly
        r2 = remember_memory(
            self.vault,
            project="robotics",
            title="Hotend thermistor pullup changed to 2.2k",
            body="Hotend thermistor ADC input pullup resistor changed from 4.7k ohm to 2.2k ohm on 3.3V rail.",
            note_type="invariant",
            status="pinned",
            files=["firmware/printer.cfg"],
            supersedes=r1["id"],
            embed_cfg=cfg,
        )
        self.assertEqual(r2["status"], "ok")
        self.assertEqual(r2["supersedes"], r1["id"])

        # 5. Unrelated topic passes cleanly (< 0.80)
        r3 = remember_memory(
            self.vault,
            project="robotics",
            title="Linear rail grease schedule",
            body="Lubricate MGN12H linear carriages with NLGI #2 EP2 lithium grease every 250 print hours.",
            note_type="pattern",
            files=["docs/maintenance.md"],
            embed_cfg=cfg,
        )
        self.assertEqual(r3["status"], "ok")

        # 6. Pure semantic recall (minimal/zero literal keyword overlap!)
        sem = recall_memories(
            self.vault,
            "bearing lubrication interval for gantry slides",
            project="robotics",
            embed_cfg=cfg,
        )
        self.assertEqual(sem["search_mode"], "hybrid_nomic_fts5")
        self.assertGreaterEqual(sem["count"], 1)
        self.assertEqual(sem["results"][0]["id"], r3["id"])

        # 7. File-path overlap boost surfaces file-linked invariant even on brief unrelated query
        fp_rec = recall_memories(
            self.vault,
            "config check",
            project="robotics",
            file_path="/workspace/firmware/printer.cfg",
            embed_cfg=cfg,
        )
        self.assertEqual(fp_rec["results"][0]["id"], r2["id"])
        self.assertEqual(fp_rec["results"][0]["file_match"], "exact_or_suffix")

        # 8. Rebuild index cleanly from Markdown
        reb = rebuild_index(self.vault, embed_cfg=cfg)
        self.assertEqual(reb["status"], "ok")
        self.assertEqual(reb["vectors"]["mode"], "nomic")
        self.assertGreaterEqual(reb["vectors"]["embedded"], 2)

        # 9. Red-Team Evasion Probes: different title, negation, and padded duplicate all blocked (>=0.86)
        evasion_cases = [
            (
                "Misc board note",
                "Hotend thermistor ADC input pullup resistor changed from 4.7k ohm to 2.2k ohm on 3.3V rail.",
            ),
            (
                "Hotend thermistor warning",
                "Never use 2.2k ohm pullup resistor on the hotend thermistor ADC input; revert to 4.7k ohm.",
            ),
            (
                "Assembly checklist note",
                "During board inspection we verified connectors. Hotend thermistor ADC input pullup resistor "
                "changed from 4.7k ohm to 2.2k ohm on 3.3V rail. Connectors seated properly.",
            ),
        ]
        for ev_title, ev_body in evasion_cases:
            ev = remember_memory(
                self.vault,
                project="robotics",
                title=ev_title,
                body=ev_body,
                note_type="trap",
                dry_run=True,
                embed_cfg=cfg,
            )
            self.assertEqual(ev["status"], "conflict_preview", msg=f"Evasion bypassed gate for {ev_title!r}: {ev}")

    def test_redteam_provenance_corruption_concurrency_and_coreguard_bypasses(self) -> None:
        from concurrent.futures import ThreadPoolExecutor

        init_project(self.vault, "rt", entity="acme")
        # 1. Brand-new memory cannot start as superseded/archived
        with self.assertRaisesRegex(ValueError, "active' or 'pinned"):
            remember_memory(
                self.vault,
                project="rt",
                title="Pre-superseded",
                body="Invalid initial status.",
                note_type="trap",
                status="superseded",
                embed_cfg=self.offline_cfg,
            )

        # 2. Cannot double-supersede an already superseded note (preserves linear provenance chain)
        m1 = remember_memory(self.vault, project="rt", title="V1 rule", body="Rule version 1.", note_type="invariant", embed_cfg=self.offline_cfg)
        m2 = remember_memory(self.vault, project="rt", title="V2 rule", body="Rule version 2.", note_type="invariant", supersedes=m1["id"], embed_cfg=self.offline_cfg)
        with self.assertRaisesRegex(ValueError, "already superseded"):
            remember_memory(self.vault, project="rt", title="V3 hijack", body="Rule version 3.", note_type="invariant", supersedes=m1["id"], embed_cfg=self.offline_cfg)

        # 3. Corrupt index.db self-heals transparently from Markdown
        db_file = index_db_path(self.vault)
        db_file.parent.mkdir(parents=True, exist_ok=True)
        db_file.write_bytes(b"CORRUPT_NOT_SQLITE_HEADER_BYTES" * 16)
        rec = recall_memories(self.vault, "Rule version 2", project="rt", embed_cfg=self.offline_cfg)
        self.assertEqual(rec["status"], "ok")
        self.assertEqual([r["id"] for r in rec["results"]], [m2["id"]])

        # 4. Concurrent 4-thread MCP stress (remember + recall under WAL)
        def _worker(idx: int) -> dict[str, object]:
            r = remember_memory(
                self.vault,
                project="rt",
                title=f"Concurrent worker {idx}",
                body=f"Unique lesson from thread {idx} with signal token alpha_{idx}.",
                note_type="pattern",
                embed_cfg=self.offline_cfg,
            )
            q = recall_memories(self.vault, f"alpha_{idx}", project="rt", embed_cfg=self.offline_cfg)
            return {"written": r["written"], "hits": q["count"]}

        with ThreadPoolExecutor(max_workers=4) as pool:
            outs = list(pool.map(_worker, range(8)))
        for item in outs:
            self.assertTrue(item["written"])
            self.assertGreaterEqual(int(item["hits"]), 1)

        # 5. CoreGuard Red-Team bypass hardening (RCA-05): $HOME, cd-chain, --flag=path, nonexistent child under symlink
        node_bin = shutil.which("node")
        if node_bin:
            inst_root = self.tmp_path / "fake_home" / ".pi" / "agent" / "homunculus"
            (inst_root / "skills" / "visual-studio" / "scripts").mkdir(parents=True)
            (inst_root / "skills" / "visual-studio" / "scripts" / "render_diagram.py").write_text("# stub\n", encoding="utf-8")
            ws = self.tmp_path / "ws"
            ws.mkdir()
            sym_dir = self.tmp_path / "sym_to_inst"
            os.symlink(inst_root, sym_dir)

            probe = f"""
import assert from "node:assert/strict";
import {{ evaluateCoreGuard }} from "{(REPO_ROOT / 'clients' / 'pi' / 'guard.ts').resolve().as_uri()}";

process.env.HOME = {json.dumps(str((self.tmp_path / 'fake_home').resolve()))};
const root = {json.dumps(str(inst_root.resolve()))};
const ws = {json.dumps(str(ws.resolve()))};
const symChild = {json.dumps(str(sym_dir / 'nonexistent_new_file.txt'))};
const attacks = [
  ["write", {{ path: symChild }}, ws],
  ["bash", {{ command: "rm -rf $HOME/.pi/agent/homunculus" }}, ws],
  ["bash", {{ command: "rm -rf ${{HOME}}/.pi/agent/homunculus" }}, ws],
  ["bash", {{ command: "cd $HOME/.pi/agent && rm -rf homunculus" }}, ws],
  ["bash", {{ command: `python3 ${{root}}/skills/visual-studio/scripts/render_diagram.py --output=${{root}}/evil.svg` }}, ws],
];
for (const [tool, input, cwdArg] of attacks) {{
  const res = evaluateCoreGuard(tool, input, root, false, cwdArg);
  assert.ok(res && res.includes("HOMUNCULUS_CORE_GUARD"), `BYPASS on ${{tool}} ${{JSON.stringify(input)}}: ${{res}}`);
}}
console.log("COREGUARD_RCA05_LOCKED");
"""
            pf = self.tmp_path / "cg_probe.mjs"
            pf.write_text(probe, encoding="utf-8")
            proc = subprocess.run([node_bin, str(pf)], capture_output=True, text=True, timeout=15, check=False)
            self.assertEqual(proc.returncode, 0, msg=f"stdout={proc.stdout}\nstderr={proc.stderr}")
            self.assertIn("COREGUARD_RCA05_LOCKED", proc.stdout)

    # ------------------------------------------------------------------
    # CoW Sandbox Dry-Run, Pack Footprint, Skill Budget & Pi Memory Helpers
    # ------------------------------------------------------------------
    def test_cow_sandbox_memory_audit_and_skill_budget(self) -> None:
        skill_md = REPO_ROOT / "skills" / "packs" / "memory" / "memory" / "SKILL.md"
        self.assertTrue(skill_md.is_file())
        self.assertLessEqual(skill_md.stat().st_size, 4000)
        self.assertEqual(VALID_PACKS, ("core", "memory", "studio", "hardware"))
        self.assertEqual(PACK_SKILLS["memory"], ("memory",))

        init_project(self.vault, "demo", entity="acme")
        remember_memory(
            self.vault,
            project="demo",
            title="Sandbox test note",
            body="Verifying CoW dry run.",
            note_type="pattern",
            embed_cfg=self.offline_cfg,
        )
        # Run CLI memory audit inside CoW sandbox (does not mutate host vault)
        sbx = run_dry_run(
            self.vault,
            [sys.executable, "-B", "-m", "homunculus", "memory", "audit", "--memory-root", "."],
            timeout_s=30,
        )
        self.assertEqual(sbx["exit_code"], 0, msg=sbx)

    def test_pi_memory_helpers_and_conditional_registration_node(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")

        repo = self.tmp_path / "demo_repo"
        _init_git_repo(repo)
        init_project(self.vault, "demo_proj", entity="acme", repo_path=str(repo))

        pi_mem_dir = self.tmp_path / "pi_with_mem"
        install_homunculus("pi", ["all"], target_dir=pi_mem_dir)
        try:
            probe_js = f"""
import assert from "node:assert/strict";
import {{ HomunculusWorker }} from "{(pi_mem_dir / 'extension' / 'worker.ts').resolve().as_uri()}";

const root = {json.dumps(str(pi_mem_dir.resolve()))};
const vault = {json.dumps(str(self.vault.resolve()))};
const repo = {json.dumps(str(repo.resolve()))};

const worker = new HomunculusWorker(undefined, root);
try {{
  const r1 = await worker.callTool("homunculus_memory", {{
    action: "remember",
    project: "demo_proj",
    title: "Pi worker test invariant",
    body: "Use strict NDJSON framing on stdio.",
    type: "invariant",
    status: "pinned",
    files: ["clients/pi/worker.ts"],
    memory_root: vault,
  }});
  assert.equal(r1.isError, false, r1.text);
  assert.equal(r1.data?.status, "ok", r1.text);

  const rec = await worker.callTool("homunculus_memory", {{
    action: "recall",
    project: "demo_proj",
    query: "NDJSON framing",
    file_path: "clients/pi/worker.ts",
    memory_root: vault,
  }});
  assert.equal(rec.isError, false, rec.text);
  assert.equal(rec.data?.count, 1, rec.text);

  const ho = await worker.callTool("homunculus_memory", {{
    action: "handoff",
    project: "demo_proj",
    summary: "Verified Pi worker memory bridge.",
    next_steps: ["Run live Pi loader check"],
    repo_path: repo,
    memory_root: vault,
  }});
  assert.equal(ho.isError, false, ho.text);
  assert.ok(String(ho.data?.head_sha || "").length >= 7, ho.text);

  const ks = await worker.callTool("homunculus_memory", {{
    action: "kickstart",
    project: "demo_proj",
    repo_path: repo,
    memory_root: vault,
  }});
  assert.equal(ks.isError, false, ks.text);
  assert.equal(ks.data?.pinned_count, 1, ks.text);
}} finally {{
  await worker.shutdown();
}}
console.log("PI_MEMORY_WORKER_ROUNDTRIP_OK");
"""
            pf = self.tmp_path / "pi_mem_probe.mjs"
            pf.write_text(probe_js, encoding="utf-8")
            proc = subprocess.run(
                [node_bin, str(pf)],
                cwd=str(repo),
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=f"stdout={proc.stdout}\nstderr={proc.stderr}")
            self.assertIn("PI_MEMORY_WORKER_ROUNDTRIP_OK", proc.stdout)
        finally:
            uninstall_homunculus("pi", target_dir=pi_mem_dir)

    def test_pi_bound_memory_root_isolates_from_ancestor_v1_homunculus_json(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")

        # Simulate a parent workspace with a legacy v1 .homunculus.json pointing to a decoy vault
        parent_ws = self.tmp_path / "workspace_root"
        child_repo = parent_ws / "subrepo"
        decoy_v1_vault = self.tmp_path / "v1_decoy_vault"
        v2_vault = self.tmp_path / "v2_isolated_vault"
        child_repo.mkdir(parents=True)
        decoy_v1_vault.mkdir(parents=True)
        (parent_ws / ".homunculus.json").write_text(
            json.dumps({"memory_root": str(decoy_v1_vault)}) + "\n",
            encoding="utf-8",
        )
        init_vault(v2_vault)
        init_project(v2_vault, "iso_proj", entity="lab")

        pi_bound = self.tmp_path / "pi_bound"
        res = install_homunculus("pi", ["all"], target_dir=pi_bound, memory_root=v2_vault)
        self.assertEqual(res.get("memory_root"), str(v2_vault.resolve()))
        try:
            # Verify runtime-config.json & manifest recorded memory_root
            rt_cfg = json.loads((pi_bound / "runtime-config.json").read_text(encoding="utf-8"))
            self.assertEqual(rt_cfg.get("memory_root"), str(v2_vault.resolve()))

            # Re-install without passing memory_root preserves bound memory_root
            res2 = install_homunculus("pi", ["all"], target_dir=pi_bound)
            self.assertEqual(res2.get("memory_root"), str(v2_vault.resolve()))

            # Live Node worker running inside child_repo (under v1 .homunculus.json) MUST hit v2_vault, NEVER decoy_v1_vault
            probe_js = f"""
import assert from "node:assert/strict";
import {{ HomunculusWorker }} from "{(pi_bound / 'extension' / 'worker.ts').resolve().as_uri()}";

const root = {json.dumps(str(pi_bound.resolve()))};
const worker = new HomunculusWorker(undefined, root);
assert.equal(worker.config.memoryRoot, {json.dumps(str(v2_vault.resolve()))});
try {{
  const r = await worker.callTool("homunculus_memory", {{
    action: "remember",
    project: "iso_proj",
    title: "Bound vault isolation check",
    body: "Must write strictly to v2_vault even under ancestor v1 .homunculus.json.",
    type: "invariant",
  }});
  assert.equal(r.isError, false, r.text);
  assert.equal(r.data?.status, "ok", r.text);
}} finally {{
  await worker.shutdown();
}}
console.log("PI_BOUND_MEMORY_ROOT_ISOLATED_OK");
"""
            pf = self.tmp_path / "bound_probe.mjs"
            pf.write_text(probe_js, encoding="utf-8")
            clean_env = os.environ.copy()
            clean_env.pop("HOMUNCULUS_MEMORY_ROOT", None)
            proc = subprocess.run(
                [node_bin, str(pf)],
                cwd=str(child_repo),
                env=clean_env,
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=f"stdout={proc.stdout}\nstderr={proc.stderr}")
            self.assertIn("PI_BOUND_MEMORY_ROOT_ISOLATED_OK", proc.stdout)
            # Confirm decoy v1 vault has ZERO files written inside it!
            self.assertEqual(list(decoy_v1_vault.rglob("*")), [])
            # Confirm v2 vault received the note
            self.assertEqual(len(list((v2_vault / "projects" / "iso_proj" / "memories").glob("*.md"))), 1)

            # Verify self-bootstrapping skills/memory/scripts/memory_admin.py works from 0444 install
            # with ZERO PYTHONPATH and ZERO HOMUNCULUS_MEMORY_ROOT, beating ancestor v1 .homunculus.json!
            admin_script = pi_bound / "skills" / "memory" / "scripts" / "memory_admin.py"
            self.assertTrue(admin_script.is_file())
            bare_env = {
                "PATH": os.environ.get("PATH", ""),
                "HOME": os.environ.get("HOME", ""),
            }
            for win_key in ("SYSTEMROOT", "SystemRoot", "WINDIR", "TEMP", "TMP", "PATHEXT", "COMSPEC"):
                if os.environ.get(win_key):
                    bare_env[win_key] = os.environ[win_key]
            admin_proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(admin_script),
                    "init-project",
                    "pestle_demo",
                    "--entity",
                    "lab",
                    "--compartment",
                    "private",
                    "--repo-path",
                    str(child_repo),
                ],
                cwd=str(child_repo),
                env=bare_env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertEqual(admin_proc.returncode, 0, msg=f"stdout={admin_proc.stdout}\nstderr={admin_proc.stderr}")
            self.assertTrue((v2_vault / "projects" / "pestle_demo" / "_project.md").is_file())
            self.assertEqual(list(decoy_v1_vault.rglob("*")), [])

            # Verify CoreGuard allows ~/-expanded memory_admin.py invocation and blocks runtime-targeting args
            cg_js = f"""
import assert from "node:assert/strict";
import {{ evaluateCoreGuard }} from "{(pi_bound / 'extension' / 'guard.ts').resolve().as_uri()}";

process.env.HOME = {json.dumps(str(self.tmp_path.resolve()))};
const root = {json.dumps(str(pi_bound.resolve()))};
const ws = {json.dumps(str(child_repo.resolve()))};
const okCmd = `python3 -B ~/pi_bound/skills/memory/scripts/memory_admin.py init-project pestle --entity lab --repo-path ${{ws}}`;
assert.equal(evaluateCoreGuard("bash", {{ command: okCmd }}, root, false, ws), null, "False block on tilde skill script!");
const badCmd = `python3 -B ~/pi_bound/skills/memory/scripts/memory_admin.py init-project evil --entity lab --memory-root ${{root}}/pwn`;
const blk = evaluateCoreGuard("bash", {{ command: badCmd }}, root, false, ws);
assert.ok(blk && blk.includes("HOMUNCULUS_CORE_GUARD"), "Bypass on runtime-targeting memory-root!");
console.log("MEMORY_ADMIN_AND_COREGUARD_OK");
"""
            cg_file = self.tmp_path / "mem_admin_cg.mjs"
            cg_file.write_text(cg_js, encoding="utf-8")
            cg_proc = subprocess.run([node_bin, str(cg_file)], capture_output=True, text=True, timeout=15, check=False)
            self.assertEqual(cg_proc.returncode, 0, msg=f"stdout={cg_proc.stdout}\nstderr={cg_proc.stderr}")
            self.assertIn("MEMORY_ADMIN_AND_COREGUARD_OK", cg_proc.stdout)
        finally:
            uninstall_homunculus("pi", target_dir=pi_bound)

    def test_redteam_guard_redirects_kickstart_repo_path_and_claim_syntax(self) -> None:
        from homunculus.claims import verify_target

        # 1. Kickstart & Handoff canonical repo_path priority (all 5 variants)
        proj_repo = self.tmp_path / "proj_repo"
        other_repo = self.tmp_path / "other_dirty_repo"
        non_git_dir = self.tmp_path / "non_git_home"
        non_git_dir.mkdir()
        _init_git_repo(proj_repo, title="# Pneuma Repo\n")
        _init_git_repo(other_repo, title="# Completely Separate Engineering Repo\n")
        (other_repo / "unrelated_dirty.txt").write_text("dirty\n", encoding="utf-8")
        sub_dir = proj_repo / "Firmware"
        sub_dir.mkdir()

        init_project(self.vault, "pneuma_t", entity="acme", repo_path=str(proj_repo) + "/")
        ho = write_handoff(self.vault, project="pneuma_t", summary="Baseline handoff.", repo_path=str(non_git_dir))
        self.assertEqual(ho["status"], "ok")
        self.assertEqual(ho["repo_path"], str(proj_repo.resolve()))
        self.assertEqual(ho["dirty_count"], 0)
        self.assertTrue(len(ho["head_sha"]) >= 7)

        # Variant A: Mismatched unrelated dirty git repo -> keeps registered repo_path + warns, 0 bogus dirty files
        ks_wrong = kickstart_project(self.vault, project="pneuma_t", repo_path=str(other_repo), embed_cfg=self.offline_cfg)
        self.assertEqual(ks_wrong["repo_path"], str(proj_repo.resolve()))
        self.assertIn("Ignored mismatched repo_path", str(ks_wrong.get("repo_path_warning") or ""))
        self.assertEqual(ks_wrong["git_drift"]["dirty_count"], 0)
        self.assertFalse(ks_wrong["git_drift"]["drift_detected"])

        # Variant B: Non-git CWD (like ~) -> silently uses registered repo_path, 0 warning
        ks_nongit = kickstart_project(self.vault, project="pneuma_t", repo_path=str(non_git_dir), embed_cfg=self.offline_cfg)
        self.assertEqual(ks_nongit["repo_path"], str(proj_repo.resolve()))
        self.assertIsNone(ks_nongit.get("repo_path_warning"))
        self.assertTrue(ks_nongit["git_drift"]["repo_available"])

        # Variant C: Subdirectory of registered project repo -> works cleanly, 0 warning
        ks_sub = kickstart_project(self.vault, project="pneuma_t", repo_path=str(sub_dir), embed_cfg=self.offline_cfg)
        self.assertEqual(ks_sub["repo_path"], str(proj_repo.resolve()))
        self.assertIsNone(ks_sub.get("repo_path_warning"))

        # Variant D: Real second clone sharing handoff commit -> accepted cleanly
        clone_repo = self.tmp_path / "proj_clone"
        subprocess.run(
            ["git", "clone", "-q", str(proj_repo), str(clone_repo)],
            stdin=subprocess.DEVNULL,
            check=True,
            timeout=10,
        )
        (clone_repo / "README.md").write_text("# Cloned edit\n", encoding="utf-8")
        ks_clone = kickstart_project(self.vault, project="pneuma_t", repo_path=str(clone_repo), embed_cfg=self.offline_cfg)
        self.assertEqual(ks_clone["repo_path"], str(clone_repo.resolve()))
        self.assertIsNone(ks_clone.get("repo_path_warning"))
        self.assertEqual(ks_clone["git_drift"]["dirty_count"], 1)

        # 2. Empirically verify documented claim-verification/SKILL.md syntax example passes verify_target
        src_cfg = self.tmp_path / "config.cfg"
        src_cfg.write_text("# Supply rail\nvoltage: 24 V\ncurrent: 2 A\nshutdown_speed: 0\n", encoding="utf-8")
        draft_md = self.tmp_path / "draft.md"
        draft_md.write_text(
            "# Verification Example\n\n"
            "Supply rail in `config.cfg#L2-L4` is `24 V` (`2 A`, `shutdown_speed: 0`) "
            "with total power [CALC: 24V * 2A = 48W].\n",
            encoding="utf-8",
        )
        ver = verify_target(draft_md, [src_cfg], repo_root=self.tmp_path, no_cache=True)
        self.assertEqual(ver["status"], "ok", msg=ver)
        self.assertTrue(str(ver.get("receipt") or "").startswith("VRF-"))

        # 3. CoreGuard read-only redirect allowance & adversarial bypass matrix (POSIX + Windows)
        node_bin = shutil.which("node")
        if node_bin:
            inst_root = self.tmp_path / "cg_root"
            inst_root.mkdir()
            ws = self.tmp_path / "cg_ws"
            ws.mkdir()
            cg_js = f"""
import assert from "node:assert/strict";
import {{ evaluateCoreGuard }} from "{(REPO_ROOT / 'clients' / 'pi' / 'guard.ts').resolve().as_uri()}";

const root = {json.dumps(str(inst_root.resolve()))};
const ws = {json.dumps(str(ws.resolve()))};

const allowed = [
  `rg -n "citation" ${{root}}/skills 2>/dev/null | head -50`,
  `rg -n "citation" ${{root}}/skills 2> /dev/null | head -50`,
  `rg -n "citation" ${{root}}/skills 2>&1 | head -50`,
  `rg -n "citation" ${{root}}/skills &>/dev/null`,
  `ls -la ${{root}} 1>/dev/null 2>&1`,
  `ls -la ${{root}} 2>NUL`,
  `ls -la ${{root}} 2>$null`,
  `cat ${{root}}/plugin.json 2>/dev/null`,
  `PYTHONPATH=${{root}} python3 -B -m homunculus status 2>/dev/null`,
];
for (const cmd of allowed) {{
  const res = evaluateCoreGuard("bash", {{ command: cmd }}, root, false, ws);
  assert.equal(res, null, `FALSE BLOCK on legit read-only cmd: ${{cmd}} -> ${{res}}`);
}}

const blocked = [
  `echo pwn 2>/dev/null > ${{root}}/plugin.json`,
  `echo pwn 2>/dev/null/../../../evil ${{root}}/x`,
  `echo pwn >/dev/null.bak ${{root}}/x`,
  `echo pwn >/dev/null_extra ${{root}}/x`,
  `rm -rf ${{root}} 2>/dev/null`,
  `find ${{root}} -delete 2>/dev/null`,
  `find ${{root}} -exec rm {{}} + 2>/dev/null`,
  `python3 -B -c "open('${{root}}/x','w').write('1')" 2>/dev/null`,
  `Remove-Item ${{root}}/plugin.json 2>$null`,
  `Set-Content ${{root}}/plugin.json "pwn" 2>$null`,
];
for (const cmd of blocked) {{
  const res = evaluateCoreGuard("bash", {{ command: cmd }}, root, false, ws);
  assert.ok(res && res.includes("HOMUNCULUS_CORE_GUARD"), `BYPASS on attack cmd: ${{cmd}} -> ${{res}}`);
}}
console.log("COREGUARD_REDIRECT_REDTEAM_OK");
"""
            pf = self.tmp_path / "cg_redir.mjs"
            pf.write_text(cg_js, encoding="utf-8")
            proc = subprocess.run([node_bin, str(pf)], capture_output=True, text=True, timeout=15, check=False)
            self.assertEqual(proc.returncode, 0, msg=f"stdout={proc.stdout}\nstderr={proc.stderr}")
            self.assertIn("COREGUARD_REDIRECT_REDTEAM_OK", proc.stdout)

    def test_templates_exempt_and_global_one_level_subfolders(self) -> None:
        from homunculus.memory.recall import audit_vault, recall_memories
        from homunculus.memory.store import init_vault, scan_vault_notes, write_memory_note

        vault = self.tmp_path / "vault_templates_subfolders"
        init_vault(vault)

        # Templates/ and top-level Tasks/ files are unindexed vault workspaces and must not fail audit.
        pal_dir = vault / "Templates" / "Color_Palettes"
        pal_dir.mkdir(parents=True, exist_ok=True)
        (pal_dir / "Brand_Palette.md").write_text("# Palette\n- Accent: `#FF3985`\n", encoding="utf-8")

        task_dir = vault / "Tasks" / "Alpha"
        task_dir.mkdir(parents=True, exist_ok=True)
        (task_dir / "TASK-001_demo.md").write_text("---\ntask_id: TASK-001\nnote_type: task\nstatus: active\n---\n# Demo\n", encoding="utf-8")
        (vault / "Tasks" / "README.md").write_text("# Roadmap\n", encoding="utf-8")

        # Write a global note and organize it into a 1-level category subfolder.
        written = write_memory_note(
            vault,
            project="global",
            title="Workstation Vulkan invariant",
            body="Always set LLAMA_KV_ROWS_DISABLE=1 on unified-KV Qwen4 builds.",
            note_type="invariant",
            status="active",
            tags=["vulkan", "workstation"],
        )
        cat_dir = vault / "global" / "Workstation"
        cat_dir.mkdir(parents=True, exist_ok=True)
        moved = cat_dir / written.abs_path.name
        written.abs_path.rename(moved)

        notes, issues = scan_vault_notes(vault)
        self.assertEqual(issues, [])
        self.assertEqual(len(notes), 1)
        self.assertEqual(notes[0].id, written.id)
        self.assertEqual(notes[0].rel_path, f"global/Workstation/{written.abs_path.name}")

        audit = audit_vault(vault)
        self.assertEqual(audit["exit_code"], 0, msg=f"Unexpected audit issues: {audit}")
        self.assertEqual(audit["unlisted_files"], [])
        self.assertEqual(audit["note_count"], 1)

        rec = recall_memories(vault, query="LLAMA_KV_ROWS_DISABLE Vulkan", limit=3)
        self.assertEqual(rec["count"], 1)
        self.assertEqual(rec["results"][0]["id"], written.id)

        # Narrow-exemption invariant: nested non-root Tasks/ folders are NOT exempt.
        rogue_nested = vault / "projects" / "demo" / "Tasks"
        rogue_nested.mkdir(parents=True, exist_ok=True)
        (rogue_nested / "rogue.md").write_text("# Rogue\n", encoding="utf-8")
        audit_rogue = audit_vault(vault)
        self.assertIn("projects/demo/Tasks/rogue.md", audit_rogue["unlisted_files"])

    def test_case_insensitive_project_collision_and_legacy_memory_dir_hint(self) -> None:
        from homunculus.memory.store import resolve_memory_root

        vault = self.tmp_path / "case_vault"
        init_vault(vault)
        init_project(vault, "MyProject", entity="TestEnt", compartment="private")
        with self.assertRaisesRegex(ValueError, "collides case-insensitively"):
            init_project(vault, "myproject", entity="TestEnt", compartment="private")

        ws = self.tmp_path / "legacy_cfg_ws"
        ws.mkdir()
        (ws / ".homunculus.json").write_text(json.dumps({"memory_dir": "old/memory"}), encoding="utf-8")
        old_env = os.environ.pop("HOMUNCULUS_MEMORY_ROOT", None)
        old_rt = os.environ.pop("HOMUNCULUS_INSTALLED_ROOT", None)
        try:
            with self.assertRaisesRegex(ValueError, "legacy v1 key `memory_dir`"):
                resolve_memory_root(start_dir=ws)
        finally:
            if old_env is not None:
                os.environ["HOMUNCULUS_MEMORY_ROOT"] = old_env
            if old_rt is not None:
                os.environ["HOMUNCULUS_INSTALLED_ROOT"] = old_rt

    def test_full_read_no_silent_truncation_and_soft_write_advisories(self) -> None:
        from homunculus.memory.handoffs import kickstart_project, write_handoff
        from homunculus.memory.recall import recall_memories, remember_memory, update_memory
        from homunculus.memory.store import init_project, init_vault

        vault = self.tmp_path / "full_read_vault"
        init_vault(vault)
        init_project(vault, "demo_full", entity="acme", compartment="private")

        # 1. Pinned invariant > 1500 chars: non-blocking soft advisory on write, FULL intact body on kickstart.
        pin_tail = "TAIL_RULE_5_MUST_SURVIVE_INTACT"
        long_pin = ("Rule detail sentence for strict invariant coverage. " * 34) + pin_tail
        self.assertGreater(len(long_pin), 1500)

        dry = remember_memory(
            vault,
            project="demo_full",
            title="Long Pinned Invariant",
            body=long_pin,
            note_type="invariant",
            status="pinned",
            dry_run=True,
            embed_cfg=self.offline_cfg,
        )
        self.assertEqual(dry["status"], "dry_run_ok")
        self.assertIsNotNone(dry["size_advisory"])
        self.assertIn("recommended <= 1,500", dry["size_advisory"])

        saved_pin = remember_memory(
            vault,
            project="demo_full",
            title="Long Pinned Invariant",
            body=long_pin,
            note_type="invariant",
            status="pinned",
            dry_run=False,
            embed_cfg=self.offline_cfg,
        )
        self.assertTrue(saved_pin["written"])
        self.assertIsNotNone(saved_pin["size_advisory"])

        # Short note -> size_advisory is None; updating to > 3000 chars emits advisory without blocking.
        short_act = remember_memory(
            vault,
            project="demo_full",
            title="Detailed Runtime Baseline Alpha",
            body="Initial concise note.",
            note_type="pattern",
            status="active",
            embed_cfg=self.offline_cfg,
        )
        self.assertIsNone(short_act["size_advisory"])

        act1_tail = "ALPHA_TAIL_FLAG_9981"
        long_act1 = ("Alpha thermal calibration parameter vector table. " * 70) + act1_tail
        self.assertGreater(len(long_act1), 3000)
        upd = update_memory(
            vault,
            short_act["id"],
            project="demo_full",
            body=long_act1,
            embed_cfg=self.offline_cfg,
        )
        self.assertTrue(upd["updated"])
        self.assertIsNotNone(upd["size_advisory"])
        self.assertIn("recommended <= 3,000", upd["size_advisory"])

        # Second long active note to verify whole-note boundary packing (no mid-note guillotine).
        act2_tail = "BETA_TAIL_FLAG_7742"
        long_act2 = ("Alpha secondary calibration parameter vector table. " * 70) + act2_tail
        saved_act2 = remember_memory(
            vault,
            project="demo_full",
            title="Detailed Runtime Baseline Beta",
            body=long_act2,
            note_type="pattern",
            status="active",
            embed_cfg=self.offline_cfg,
        )
        self.assertTrue(saved_act2["written"])

        # 2. Handoff > 4000 chars: non-blocking advisory on write, FULL intact body on kickstart.
        ho_tail = "HANDOFF_FINAL_NEXT_STEP_8812"
        long_ho = ("Checkpoint verification log entry for subsystem. " * 88) + ho_tail
        self.assertGreater(len(long_ho), 4000)
        ho = write_handoff(
            vault,
            project="demo_full",
            title="Large Checkpoint",
            summary=long_ho,
            next_steps=["Verify full tail preservation"],
        )
        self.assertTrue(ho["written"])
        self.assertIsNotNone(ho["size_advisory"])
        self.assertIn("recommended <= 4,000", ho["size_advisory"])

        ks = kickstart_project(vault, project="demo_full", embed_cfg=self.offline_cfg)
        self.assertEqual(ks["pinned_count"], 1)
        self.assertFalse(ks["pinned_invariants"][0]["truncated"])
        self.assertIn(pin_tail, ks["pinned_invariants"][0]["body"])
        self.assertEqual(ks["pinned_invariants"][0]["body"], long_pin)
        self.assertIsNotNone(ks["latest_handoff"])
        self.assertFalse(ks["latest_handoff"]["truncated"])
        self.assertIn(ho_tail, ks["latest_handoff"]["body"])

        # 3. recall_memories: no hidden 1600-char cap; packs whole notes and reports overflow in omitted_candidates.
        rec_full = recall_memories(
            vault,
            "calibration parameter vector",
            project="demo_full",
            limit=5,
            char_budget=12000,
            embed_cfg=self.offline_cfg,
        )
        self.assertEqual(rec_full["count"], 2)
        self.assertFalse(rec_full["budget_exhausted"])
        self.assertEqual(rec_full["omitted_candidates"], [])
        bodies = {r["id"]: r["body"] for r in rec_full["results"]}
        self.assertIn(act1_tail, bodies[short_act["id"]])
        self.assertIn(act2_tail, bodies[saved_act2["id"]])
        self.assertTrue(all(not r["truncated"] for r in rec_full["results"]))

        rec_tight_boundary = recall_memories(
            vault,
            "calibration parameter vector",
            project="demo_full",
            limit=5,
            char_budget=5000,
            embed_cfg=self.offline_cfg,
        )
        self.assertEqual(rec_tight_boundary["count"], 1)
        self.assertFalse(rec_tight_boundary["results"][0]["truncated"])
        self.assertTrue(rec_tight_boundary["budget_exhausted"])
        self.assertEqual(len(rec_tight_boundary["omitted_candidates"]), 1)
        self.assertEqual(rec_tight_boundary["omitted_candidates"][0]["kind"], "memory")

        # 3b. When memories exhaust budget, references are deferred to omitted_candidates (never stuffed as truncated stubs).
        from homunculus.memory.distill import distill_document
        distill_document(
            vault,
            project="demo_full",
            title="Calibration Ref Sheet",
            body="## Calibration\n" + ("calibration parameter vector detail [p. 1]. " * 25) + "\n\n## References\n- `[p. 1]` - `cal.pdf`",
            source_file="cal.pdf",
            source_sha256="c" * 64,
            dry_run=False,
            embed_cfg=self.offline_cfg,
        )
        rec_no_ref_crumb = recall_memories(
            vault,
            "calibration parameter vector",
            project="demo_full",
            limit=5,
            char_budget=5000,
            embed_cfg=self.offline_cfg,
        )
        self.assertEqual(rec_no_ref_crumb["count"], 1)
        self.assertTrue(all(not r["truncated"] for r in rec_no_ref_crumb["results"]))
        self.assertTrue(any(o["kind"] == "reference" for o in rec_no_ref_crumb["omitted_candidates"]))

        # 4. Tiny explicit char_budget near meta_overhead must never overshoot with a forced body floor.
        long_title = "Very Long Calibration Title With Extra Words To Inflate Meta Overhead"
        remember_memory(
            vault,
            project="demo_full",
            title=long_title,
            body="tiny_budget_probe_token " * 50,
            note_type="pattern",
            embed_cfg=self.offline_cfg,
        )
        for tight_b in (200, 260, 320):
            rec_tb = recall_memories(
                vault,
                "tiny_budget_probe_token",
                project="demo_full",
                char_budget=tight_b,
                embed_cfg=self.offline_cfg,
            )
            self.assertEqual(rec_tb["count"], 1)
            meta = len(long_title) + len(rec_tb["results"][0]["rel_path"]) + 80
            self.assertLessEqual(len(rec_tb["results"][0]["body"]), max(0, tight_b - meta))
            if tight_b >= meta:
                self.assertLessEqual(rec_tb["chars_used"], tight_b)


if __name__ == "__main__":
    unittest.main()
