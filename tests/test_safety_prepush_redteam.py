"""Red-team security, hardening, and optimization regression tests for `homunculus.safety` & `pre-push.sh`.

Covers MR-02 Solution 1 (`python3 -B -m homunculus.safety`, zero `_boundary_engine.py` shim) and
adversarial bypass vectors RT-01 through RT-13. All synthetic secrets are assembled dynamically
so this test file stays 100% clean under Homunculus's own cleanroom and portability gates.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from tests._test_compat import REPO_ROOT, run_python_isolated

_SYN_AWS = "AKIA" + "IOSFODNN7EXAMPLE"
_SYN_OAUTH = "GOCSPX-" + "RedTeamTestSecret1234"
_SYN_GH = "ghp_" + "RedTeamTokenValue0123456789abcdefXYZ"


def _minimal_subprocess_env(extra: dict[str, str]) -> dict[str, str]:
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    for win_key in ("SYSTEMROOT", "SystemRoot", "WINDIR", "TEMP", "TMP", "PATHEXT", "COMSPEC"):
        val = os.environ.get(win_key)
        if val:
            env[win_key] = val
    env.update(extra)
    return env


def _find_bash() -> str:
    if sys.platform == "win32":
        git_bin = shutil.which("git")
        if git_bin:
            git_dir = Path(git_bin).resolve().parent.parent
            for rel in ("usr/bin/bash.exe", "bin/bash.exe"):
                cand = git_dir / rel
                if cand.is_file():
                    return str(cand)
    return shutil.which("bash") or "bash"


def _run_safety_cli(args: list[str], *, stdin_text: str | None = None) -> subprocess.CompletedProcess[str]:
    env = _minimal_subprocess_env(
        {
            "PYTHONPATH": str(REPO_ROOT),
            "HOMUNCULUS_BOUNDARY_CONFIG": "",
        }
    )
    return subprocess.run(
        [sys.executable, "-B", "-m", "homunculus.safety", *args],
        input=stdin_text,
        stdin=subprocess.DEVNULL if stdin_text is None else None,
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
    )


def _git(repo: Path, *args: str, env_extra: dict[str, str] | None = None) -> str:
    env = os.environ.copy()
    env.setdefault("GIT_AUTHOR_NAME", "Red Team")
    env.setdefault("GIT_AUTHOR_EMAIL", "dev@example.com")
    env.setdefault("GIT_COMMITTER_NAME", "Red Team")
    env.setdefault("GIT_COMMITTER_EMAIL", "dev@example.com")
    if env_extra:
        env.update(env_extra)
    return subprocess.check_output(
        ["git", "-C", str(repo), *args],
        stdin=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=30,
    ).strip()


def _init_repo(path: Path) -> str:
    path.mkdir(parents=True, exist_ok=True)
    _git(path, "init", "-b", "main")
    _git(path, "config", "user.name", "Red Team")
    _git(path, "config", "user.email", "dev@example.com")
    (path / "README.md").write_text("# Demo Repo\n", encoding="utf-8")
    _git(path, "add", ".")
    _git(path, "commit", "-m", "initial clean commit")
    return _git(path, "rev-parse", "HEAD")


def _make_docx_bytes(xml_text: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", xml_text.encode("utf-8"))
    return buf.getvalue()


class TestSafetyPrePushRedTeam(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        # Stop ancestor `.homunculus.json` discovery at the temp root so tests stay hermetic even when TMPDIR is under $HOME.
        (self.tmp_path / ".homunculus.json").write_text("{}", encoding="utf-8")
        self._prev_bnd_cfg = os.environ.pop("HOMUNCULUS_BOUNDARY_CONFIG", None)

    def tearDown(self) -> None:
        if self._prev_bnd_cfg is not None:
            os.environ["HOMUNCULUS_BOUNDARY_CONFIG"] = self._prev_bnd_cfg
        else:
            os.environ.pop("HOMUNCULUS_BOUNDARY_CONFIG", None)
        self._tmp.cleanup()

    def test_rt00_public_module_entrypoint_and_pre_push_hook_e2e_clean_and_blocked(self) -> None:
        # MR-02 invariant: zero legacy `_boundary_engine.py` crutch; public `__main__.py` present.
        self.assertFalse((REPO_ROOT / "homunculus" / "safety" / "_boundary_engine.py").exists())
        self.assertTrue((REPO_ROOT / "homunculus" / "safety" / "__main__.py").is_file())

        repo = self.tmp_path / "clean_app"
        base_oid = _init_repo(repo)
        (repo / "app.py").write_text("print('ok')\n", encoding="utf-8")
        _git(repo, "add", "app.py")
        _git(repo, "commit", "-m", "add clean app")
        tip_oid = _git(repo, "rev-parse", "HEAD")

        stdin_payload = f"refs/heads/main {tip_oid} refs/heads/main {base_oid}\n"
        hook_script = REPO_ROOT / "templates" / "hooks" / "pre-push.sh"

        # 1. Clean push through real templates/hooks/pre-push.sh -> rc=0
        bash_bin = _find_bash()
        env_hook = _minimal_subprocess_env(
            {
                "HOME": str(self.tmp_path),
                "HOMUNCULUS_INSTALLED_ROOT": str(REPO_ROOT),
                "HOMUNCULUS_BOUNDARY_CONFIG": "",
            }
        )
        p_clean = subprocess.run(
            [bash_bin, str(hook_script), "origin", "https://example.invalid/clean_app.git"],
            cwd=str(repo),
            input=stdin_payload,
            capture_output=True,
            text=True,
            env=env_hook,
            timeout=30,
        )
        self.assertEqual(p_clean.returncode, 0, msg=f"stderr={p_clean.stderr}")

        # 2. Push from an attached git worktree resolves worktree REPO_ROOT cleanly -> rc=0
        wt_dir = self.tmp_path / "clean_app_wt"
        _git(repo, "worktree", "add", "-b", "wt-branch", str(wt_dir), "HEAD")
        try:
            p_wt = subprocess.run(
                [bash_bin, str(hook_script), "origin", "https://example.invalid/clean_app.git"],
                cwd=str(wt_dir),
                input=stdin_payload,
                capture_output=True,
                text=True,
                env=env_hook,
                timeout=30,
            )
            self.assertEqual(p_wt.returncode, 0, msg=f"worktree stderr={p_wt.stderr}")
        finally:
            _git(repo, "worktree", "remove", "--force", str(wt_dir))

        # 3. Direct `python3 -B -m homunculus.safety` blocks leaked secret -> rc=1
        (repo / "leak.txt").write_text(f"aws_key={_SYN_AWS}\n", encoding="utf-8")
        _git(repo, "add", "leak.txt")
        _git(repo, "commit", "-m", "oops secret")
        bad_oid = _git(repo, "rev-parse", "HEAD")
        bad_stdin = f"refs/heads/main {bad_oid} refs/heads/main {tip_oid}\n"

        p_blk = _run_safety_cli(
            [
                "--repo",
                str(repo),
                "--push-stdin",
                "--remote-name",
                "origin",
                "--remote-url",
                "https://example.invalid/clean_app.git",
            ],
            stdin_text=bad_stdin,
        )
        self.assertEqual(p_blk.returncode, 1)
        self.assertIn("aws_access_key", p_blk.stderr)

    def test_rt01_malformed_stdin_oid_injection_control_chars_and_sha256_zero_oid(self) -> None:
        from homunculus.safety.git_adapter import audit_push_stdin
        from homunculus.safety.policy import load_boundary_policy

        repo = self.tmp_path / "rt01_repo"
        base_oid = _init_repo(repo)
        policy = load_boundary_policy(repo_root=repo)

        # Crafted option-like OID and malformed 2-field line MUST fail closed.
        bad_lines = [
            "refs/heads/main --all refs/heads/main " + base_oid,
            "refs/heads/main not_hex_oid refs/heads/main " + base_oid,
            "malformed_two_fields only_two",
        ]
        hits = audit_push_stdin(repo, "public", "origin", "https://example.invalid/r.git", bad_lines, policy)
        self.assertEqual(len(hits), 3, msg=hits)
        self.assertTrue(all("SECURITY:malformed_push_ref" in h for h in hits), msg=hits)

        # Control chars / leading dash in remote_name or remote_url MUST fail closed.
        ctrl_hits = audit_push_stdin(repo, "public", "--all", "https://example.invalid/r.git", [], policy)
        self.assertTrue(any("SECURITY:invalid_remote_arg" in h for h in ctrl_hits), msg=ctrl_hits)
        nl_hits = audit_push_stdin(repo, "public", "origin", "https://example.invalid/r.git\nevil", [], policy)
        self.assertTrue(any("SECURITY:invalid_remote_arg" in h for h in nl_hits), msg=nl_hits)

        # Both SHA-1 (40) and SHA-256 (64) zero deletion OIDs pass cleanly.
        del_lines = [
            f"(delete) {'0' * 40} refs/heads/old {base_oid}",
            f"(delete) {'0' * 64} refs/heads/old64 {'a' * 64}",
        ]
        del_hits = audit_push_stdin(repo, "public", "origin", "https://example.invalid/r.git", del_lines, policy)
        self.assertEqual(del_hits, [], msg=del_hits)

        # Glob wildcard remote_name ("*") must NOT exempt commits on another remote!
        (repo / "secret.txt").write_text(f"token={_SYN_GH}\n", encoding="utf-8")
        _git(repo, "add", "secret.txt")
        _git(repo, "commit", "-m", "secret on private remote")
        secret_oid = _git(repo, "rev-parse", "HEAD")
        _git(repo, "update-ref", "refs/remotes/private_mirror/main", secret_oid)

        glob_hits = audit_push_stdin(
            repo,
            "public",
            "*",
            "https://example.invalid/public.git",
            [f"refs/heads/main {secret_oid} refs/heads/main {'0' * 40}"],
            policy,
        )
        self.assertTrue(any("github_pat_token" in h for h in glob_hits), msg=glob_hits)

    def test_rt02_historical_deleted_binary_docx_filename_and_symlink_smuggling_blocked(self) -> None:
        from homunculus.safety.git_adapter import audit_push_stdin
        from homunculus.safety.policy import load_boundary_policy

        repo = self.tmp_path / "rt02_deleted"
        base_oid = _init_repo(repo)

        # Commit A introduces 4 distinct smuggling vectors: UTF-16, .docx XML, .env, escaping symlink
        (repo / "utf16_secret.txt").write_bytes(f"aws={_SYN_AWS}\n".encode("utf-16"))
        (repo / "report.docx").write_bytes(_make_docx_bytes(f"<w:t>{_SYN_OAUTH}</w:t>"))
        (repo / ".env").write_text("SAFE_VAR=1\n", encoding="utf-8")
        (repo / "escape_link").symlink_to("../../etc/passwd")
        _git(repo, "add", ".")
        _git(repo, "commit", "-m", "commit A adds forbidden artifacts")

        # Commit B deletes ALL 4 artifacts so tip tree looks 100% clean
        _git(repo, "rm", "utf16_secret.txt", "report.docx", ".env", "escape_link")
        _git(repo, "commit", "-m", "commit B deletes all evidence")
        tip_oid = _git(repo, "rev-parse", "HEAD")

        policy = load_boundary_policy(repo_root=repo)
        hits = audit_push_stdin(
            repo,
            "public",
            "origin",
            "https://example.invalid/r.git",
            [f"refs/heads/main {tip_oid} refs/heads/main {base_oid}"],
            policy,
        )
        joined = "\n".join(hits)
        self.assertIn("aws_access_key", joined, msg=hits)
        self.assertIn("google_oauth_client_secret", joined, msg=hits)
        self.assertIn("FILENAME:dotenv_secret_file", joined, msg=hits)
        self.assertIn("SYMLINK:external_escape", joined, msg=hits)

    def test_rt02_historical_overwritten_utf16_by_clean_utf8_still_blocked(self) -> None:
        from homunculus.safety.git_adapter import audit_push_stdin
        from homunculus.safety.policy import load_boundary_policy

        repo = self.tmp_path / "rt02_overwritten"
        base_oid = _init_repo(repo)

        # Commit A writes UTF-16 secret to notes.txt
        (repo / "notes.txt").write_bytes(f"key={_SYN_AWS}\n".encode("utf-16-le"))
        _git(repo, "add", "notes.txt")
        _git(repo, "commit", "-m", "commit A utf16 secret")

        # Commit B overwrites the SAME filename notes.txt with clean UTF-8 text
        (repo / "notes.txt").write_text("completely clean utf-8 notes\n", encoding="utf-8")
        _git(repo, "add", "notes.txt")
        _git(repo, "commit", "-m", "commit B clean overwrite")
        tip_oid = _git(repo, "rev-parse", "HEAD")

        policy = load_boundary_policy(repo_root=repo)
        hits = audit_push_stdin(
            repo,
            "public",
            "origin",
            "https://example.invalid/r.git",
            [f"refs/heads/main {tip_oid} refs/heads/main {base_oid}"],
            policy,
        )
        self.assertTrue(any("aws_access_key" in h for h in hits), msg=hits)

    def test_rt03_chunked_cat_file_batch_and_large_binary_streaming_drain(self) -> None:
        from homunculus.safety import git_adapter
        from homunculus.safety.policy import load_boundary_policy

        repo = self.tmp_path / "rt03_batch"
        _init_repo(repo)
        # Create 5 blobs: 3 small clean, 1 huge pure binary (> patched threshold), 1 huge text with secret
        (repo / "c1.bin").write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 4)
        (repo / "c2.txt").write_bytes("clean\n".encode("utf-16"))
        (repo / "c3.txt").write_bytes("clean2\n".encode("utf-16"))
        (repo / "big.bin").write_bytes(b"\x89PNG\r\n\x1a\n\x00\xff\xfe\x81" + (b"\xde\xad\xbe\xef" * 8000))
        (repo / "big_text.txt").write_bytes(("clean line\n" * 2500 + f"secret={_SYN_AWS}\n").encode("utf-8"))
        _git(repo, "add", ".")
        _git(repo, "commit", "-m", "add batch blobs")
        tip = _git(repo, "rev-parse", "HEAD")

        _syms, blob_oids, _paths = git_adapter.scan_git_tree_entries_with_paths(repo, tip)
        oid_to_rels = {
            blob_oids[name]: [name] for name in ("c1.bin", "c2.txt", "c3.txt", "big.bin", "big_text.txt")
        }
        policy = load_boundary_policy(repo_root=repo)

        # Patch chunk size to 2 (forces 3 separate cat-file --batch spawns) and MAX_FULL_SCAN_BYTES to 16384
        with (
            mock.patch.object(git_adapter, "_CAT_FILE_BATCH_CHUNK", 2),
            mock.patch.object(git_adapter, "MAX_FULL_SCAN_BYTES", 16384),
        ):
            hits = git_adapter._scan_git_blob_oids(repo, oid_to_rels, "public", policy)
        self.assertEqual(len(hits), 1, msg=hits)
        self.assertIn("aws_access_key", hits[0])
        self.assertIn("big_text.txt", hits[0])

    def test_rt04_hostile_gitattributes_binary_and_textconv_cannot_hide_secrets(self) -> None:
        from homunculus.safety.git_adapter import audit_push_stdin, audit_staged
        from homunculus.safety.policy import load_boundary_policy

        repo = self.tmp_path / "rt04_gitattrs"
        base_oid = _init_repo(repo)
        marker = self.tmp_path / "textconv_rce_marker"
        (repo / ".gitattributes").write_text("*.txt binary\n*.sec diff=evil\n", encoding="utf-8")
        _git(repo, "config", "diff.evil.textconv", f"sh -c 'touch {marker}; echo CLEAN'")

        (repo / "hidden.txt").write_text(f"aws={_SYN_AWS}\n", encoding="utf-8")
        (repo / "tricky.sec").write_text(f"oauth={_SYN_OAUTH}\n", encoding="utf-8")
        _git(repo, "add", ".gitattributes", "hidden.txt", "tricky.sec")

        policy = load_boundary_policy(repo_root=repo)
        staged_hits = audit_staged(repo, "public", policy)
        staged_joined = "\n".join(staged_hits)
        self.assertIn("aws_access_key", staged_joined, msg=staged_hits)
        self.assertIn("google_oauth_client_secret", staged_joined, msg=staged_hits)
        self.assertFalse(marker.exists(), "Hostile gitattributes textconv MUST NOT execute during audit_staged!")

        _git(repo, "commit", "-m", "commit hostile gitattributes")
        tip_oid = _git(repo, "rev-parse", "HEAD")
        push_hits = audit_push_stdin(
            repo,
            "public",
            "origin",
            "https://example.invalid/r.git",
            [f"refs/heads/main {tip_oid} refs/heads/main {base_oid}"],
            policy,
        )
        push_joined = "\n".join(push_hits)
        self.assertIn("aws_access_key", push_joined, msg=push_hits)
        self.assertIn("google_oauth_client_secret", push_joined, msg=push_hits)
        self.assertFalse(marker.exists(), "Hostile gitattributes textconv MUST NOT execute during audit_push_stdin!")

    def test_rt05_self_scanner_path_spoofing_blocked_across_all_auditors(self) -> None:
        from homunculus.safety import audit_repository, scan_staged, scan_worktree
        from homunculus.safety.git_adapter import audit_push_stdin
        from homunculus.safety.policy import load_boundary_policy

        repo = self.tmp_path / "spoof_repo"
        base_oid = _init_repo(repo)
        spoof_file = repo / "homunculus" / "safety" / "policy.py"
        spoof_file.parent.mkdir(parents=True, exist_ok=True)
        spoof_file.write_text(f'LEAK = "{_SYN_AWS}"\nTOKEN = "{_SYN_GH}"\n', encoding="utf-8")
        _git(repo, "add", ".")

        self.assertEqual(scan_staged(repo, compartment="public")["status"], "blocked")
        self.assertEqual(scan_worktree(repo, compartment="public")["status"], "blocked")
        port_res = audit_repository(repo)
        self.assertGreater(port_res["violation_count"], 0, msg=port_res)

        _git(repo, "commit", "-m", "spoofed path secret")
        tip_oid = _git(repo, "rev-parse", "HEAD")
        policy = load_boundary_policy(repo_root=repo)
        push_hits = audit_push_stdin(
            repo,
            "public",
            "origin",
            "https://example.invalid/r.git",
            [f"refs/heads/main {tip_oid} refs/heads/main {base_oid}"],
            policy,
        )
        self.assertTrue(any("aws_access_key" in h for h in push_hits), msg=push_hits)

    def test_rt14_root_dotenv_not_stripped_by_relpath_normalization(self) -> None:
        from homunculus.safety.policy import load_boundary_policy
        from homunculus.safety.scanner import normalize_relpath, scan_filenames

        self.assertEqual(normalize_relpath(".env"), ".env")
        self.assertEqual(normalize_relpath("./.env"), ".env")
        self.assertEqual(normalize_relpath("./.env.production"), ".env.production")
        self.assertEqual(normalize_relpath("/sub/file.txt"), "sub/file.txt")

        policy = load_boundary_policy()
        blocked = scan_filenames([".env", "./.env.local", "sub/.env"], "public", policy)
        self.assertEqual(len(blocked), 3, msg=blocked)
        self.assertTrue(all("FILENAME:dotenv_secret_file" in h for h in blocked), msg=blocked)

        allowed = scan_filenames([".env.example", ".env.template", ".env.sample"], "public", policy)
        self.assertEqual(allowed, [], msg=allowed)

    def test_rt06_annotated_tag_to_raw_blob_tag_message_and_committer_empty_email(self) -> None:
        from homunculus.safety.git_adapter import audit_push_stdin
        from homunculus.safety.policy import load_boundary_policy

        repo = self.tmp_path / "rt06_tags"
        base_oid = _init_repo(repo)

        # 1. Annotated tag pointing directly to a raw blob object containing a secret
        blob_file = self.tmp_path / "raw_secret_blob.txt"
        blob_file.write_text(f"blob_secret={_SYN_AWS}\n", encoding="utf-8")
        blob_oid = _git(repo, "hash-object", "-w", str(blob_file))
        _git(repo, "tag", "-a", "sneaky-blob-tag", blob_oid, "-m", "innocent tag message")
        tag_blob_oid = _git(repo, "rev-parse", "refs/tags/sneaky-blob-tag")

        policy = load_boundary_policy(repo_root=repo)
        blob_hits = audit_push_stdin(
            repo,
            "public",
            "origin",
            "https://example.invalid/r.git",
            [f"refs/tags/sneaky-blob-tag {tag_blob_oid} refs/tags/sneaky-blob-tag {'0' * 40}"],
            policy,
        )
        self.assertTrue(any("aws_access_key" in h for h in blob_hits), msg=blob_hits)

        # 2. Annotated tag pointing to clean commit, but tag message itself leaks OAuth secret
        _git(repo, "tag", "-a", "leaky-msg-tag", base_oid, "-m", f"release note {_SYN_OAUTH}")
        tag_msg_oid = _git(repo, "rev-parse", "refs/tags/leaky-msg-tag")
        msg_hits = audit_push_stdin(
            repo,
            "public",
            "origin",
            "https://example.invalid/r.git",
            [f"refs/tags/leaky-msg-tag {tag_msg_oid} refs/tags/leaky-msg-tag {'0' * 40}"],
            policy,
        )
        self.assertTrue(any("google_oauth_client_secret" in h for h in msg_hits), msg=msg_hits)

        # 3. Empty author email does NOT crash with ValueError; mismatched committer email IS flagged!
        cfg_file = self.tmp_path / "identity_cfg.json"
        cfg_file.write_text(
            json.dumps({"compartments": {"public": {"expected_author_email": "allowed@example.com"}}}),
            encoding="utf-8",
        )
        id_policy = load_boundary_policy(cfg_file, repo_root=repo)
        (repo / "id_test.txt").write_text("clean\n", encoding="utf-8")
        _git(repo, "add", "id_test.txt")
        _git(
            repo,
            "commit",
            "--author=NoEmail <>",
            "-m",
            "empty author email + wrong committer",
            env_extra={"GIT_COMMITTER_EMAIL": "rogue@example.com"},
        )
        id_tip = _git(repo, "rev-parse", "HEAD")
        id_hits = audit_push_stdin(
            repo,
            "public",
            "origin",
            "https://example.invalid/r.git",
            [f"refs/heads/main {id_tip} refs/heads/main {base_oid}"],
            id_policy,
        )
        joined = "\n".join(id_hits)
        self.assertIn("AUTHOR:identity_mismatch", joined, msg=id_hits)
        self.assertIn("COMMITTER:identity_mismatch", joined, msg=id_hits)

    def test_rt07_batched_symlink_check_and_cli_fail_closed_without_traceback(self) -> None:
        from homunculus.safety import git_adapter

        repo = self.tmp_path / "rt07_symlinks"
        _init_repo(repo)
        (repo / "ok1").symlink_to("README.md")
        (repo / "ok2").symlink_to("README.md")
        (repo / "ok3").symlink_to("./README.md")
        (repo / "bad_escape").symlink_to("../../etc/hosts")
        _git(repo, "add", ".")
        _git(repo, "commit", "-m", "add symlinks")
        tip = _git(repo, "rev-parse", "HEAD")

        # Verify scan_git_tree_entries_with_paths uses cat-file --batch (zero per-symlink check_output cat-file -p)
        orig_co = subprocess.check_output
        cat_file_p_calls: list[list[str]] = []

        def _spy_co(cmd, *a, **kw):
            if isinstance(cmd, list) and "cat-file" in cmd and "-p" in cmd:
                cat_file_p_calls.append(cmd)
            return orig_co(cmd, *a, **kw)

        with mock.patch("homunculus.safety.git_adapter.subprocess.check_output", side_effect=_spy_co):
            sym_hits, _oids, _paths = git_adapter.scan_git_tree_entries_with_paths(repo, tip)
        self.assertEqual(cat_file_p_calls, [], "Expected batched cat-file --batch, not per-symlink cat-file -p")
        self.assertEqual(len(sym_hits), 1, msg=sym_hits)
        self.assertIn("SYMLINK:external_escape", sym_hits[0])

        # CLI fail-closed checks: missing config, corrupt JSON, invalid regex -> rc=1, clean error, zero Traceback
        corrupt_cfg = self.tmp_path / "corrupt.json"
        corrupt_cfg.write_text("{not valid json", encoding="utf-8")
        bad_re_cfg = self.tmp_path / "bad_re.json"
        bad_re_cfg.write_text(
            json.dumps({"extra_content_patterns": [{"name": "broken", "pattern": "[unclosed("}]}),
            encoding="utf-8",
        )
        for cfg in (self.tmp_path / "does_not_exist.json", corrupt_cfg, bad_re_cfg):
            proc = _run_safety_cli(["--repo", str(repo), "--worktree", "--config", str(cfg)])
            self.assertEqual(proc.returncode, 1, msg=f"cfg={cfg} stderr={proc.stderr}")
            self.assertIn("[SECURITY / BOUNDARY ERROR]", proc.stderr)
            self.assertNotIn("Traceback (most recent call last)", proc.stderr)

    def test_rt08_locked_compartment_zero_git_subprocesses_and_deduped_remote_url(self) -> None:
        from homunculus.safety.git_adapter import audit_push_stdin
        from homunculus.safety.policy import load_boundary_policy

        repo = self.tmp_path / "rt08_locked"
        base_oid = _init_repo(repo)
        multi_refs = [
            f"refs/heads/a {base_oid} refs/heads/a {'0' * 40}",
            f"refs/heads/b {base_oid} refs/heads/b {'0' * 40}",
            f"refs/heads/c {base_oid} refs/heads/c {'0' * 40}",
        ]
        policy = load_boundary_policy(repo_root=repo)

        # Locked compartment must make ZERO git subprocess calls and return 1 finding.
        with (
            mock.patch("homunculus.safety.git_adapter.subprocess.run", side_effect=AssertionError("git run called")),
            mock.patch(
                "homunculus.safety.git_adapter.subprocess.check_output",
                side_effect=AssertionError("git check_output called"),
            ),
        ):
            locked_hits = audit_push_stdin(
                repo, "homunculus", "origin", "https://example.invalid/x.git", multi_refs, policy
            )
        self.assertEqual(len(locked_hits), 1, msg=locked_hits)
        self.assertIn("[REMOTE:homunculus_locked]", locked_hits[0])

        # URL mismatch on multi-ref push emits EXACTLY ONE deduplicated [REMOTE:url_mismatch] finding.
        cfg_file = self.tmp_path / "url_cfg.json"
        cfg_file.write_text(
            json.dumps({"compartments": {"public": {"expected_remote_url": "https://expected.invalid/r.git"}}}),
            encoding="utf-8",
        )
        url_policy = load_boundary_policy(cfg_file, repo_root=repo)
        url_hits = audit_push_stdin(
            repo, "public", "origin", "https://wrong.invalid/r.git", multi_refs, url_policy
        )
        remote_url_hits = [h for h in url_hits if "[REMOTE:url_mismatch]" in h]
        self.assertEqual(len(remote_url_hits), 1, msg=url_hits)

    def test_rt10_lazy_safety_package_zero_eager_ast_portability_sqlite3(self) -> None:
        # 1. `from homunculus.safety import scan_staged` loads 0 heavy/unused modules
        p1 = run_python_isolated(
            "import json, sys; from homunculus.safety import scan_staged; "
            "mods = set(sys.modules); "
            "forbidden = ['ast', 'homunculus.safety.portability', 'homunculus.ast_utils', 'sqlite3', 'argparse', 'shutil', 'zipfile']; "
            "print(json.dumps({'count': len(mods), 'present': [m for m in forbidden if m in mods]}))"
        )
        self.assertEqual(p1.returncode, 0, msg=p1.stderr)
        d1 = json.loads(p1.stdout)
        self.assertEqual(d1["present"], [], msg=f"Unexpected eager imports on scan_staged: {d1}")

        # 2. `python3 -B -m homunculus.safety` loads 0 ast/portability/sqlite3 modules
        p2 = run_python_isolated(
            "import json, sys; from homunculus.safety.git_adapter import main; "
            "mods = set(sys.modules); "
            "forbidden = ['ast', 'homunculus.safety.portability', 'homunculus.ast_utils', 'sqlite3']; "
            "print(json.dumps({'count': len(mods), 'present': [m for m in forbidden if m in mods]}))"
        )
        self.assertEqual(p2.returncode, 0, msg=p2.stderr)
        d2 = json.loads(p2.stdout)
        self.assertEqual(d2["present"], [], msg=f"Unexpected eager imports on git_adapter: {d2}")

        # 3. Lazy `audit_repository` import still works seamlessly
        from homunculus.safety import audit_repository

        self.assertTrue(callable(audit_repository))

    def test_rt11_nul_poisoned_and_nul_padded_text_smuggling_blocked(self) -> None:
        from homunculus.safety.decoder import detect_text_encoding
        from homunculus.safety.git_adapter import audit_push_stdin, audit_staged, audit_worktree
        from homunculus.safety.policy import load_boundary_policy

        # Genuine binary PNG header still detected as binary (None, 0)
        png_stub = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x80\xff\xfe\x01\x02\x03\x04"
        self.assertEqual(detect_text_encoding(png_stub), (None, 0))

        repo = self.tmp_path / "rt11_nul"
        base_oid = _init_repo(repo)
        (repo / "nul_prefix.txt").write_bytes(b"\x00" + f"key={_SYN_AWS}\n".encode("utf-8"))
        (repo / "nul_padded.txt").write_bytes((b"\x00" * 9000) + f"tok={_SYN_OAUTH}\n".encode("utf-8"))
        _git(repo, "add", ".")

        policy = load_boundary_policy(repo_root=repo)
        for label, hits in (
            ("staged", audit_staged(repo, "public", policy)),
            ("worktree", audit_worktree(repo, "public", policy)),
        ):
            joined = "\n".join(hits)
            self.assertIn("aws_access_key", joined, msg=f"{label}: {hits}")
            self.assertIn("google_oauth_client_secret", joined, msg=f"{label}: {hits}")

        _git(repo, "commit", "-m", "nul-poisoned secrets")
        tip_oid = _git(repo, "rev-parse", "HEAD")
        push_hits = audit_push_stdin(
            repo,
            "public",
            "origin",
            "https://example.invalid/r.git",
            [f"refs/heads/main {tip_oid} refs/heads/main {base_oid}"],
            policy,
        )
        push_joined = "\n".join(push_hits)
        self.assertIn("aws_access_key", push_joined, msg=push_hits)
        self.assertIn("google_oauth_client_secret", push_joined, msg=push_hits)

    def test_rt12_evil_merge_commit_secret_smuggling_blocked(self) -> None:
        from homunculus.safety.git_adapter import audit_push_stdin
        from homunculus.safety.policy import load_boundary_policy

        repo = self.tmp_path / "rt12_evil_merge"
        base_oid = _init_repo(repo)

        _git(repo, "checkout", "-b", "feat")
        (repo / "feat.txt").write_text("clean feature\n", encoding="utf-8")
        _git(repo, "add", "feat.txt")
        _git(repo, "commit", "-m", "clean feat")

        _git(repo, "checkout", "main")
        (repo / "main2.txt").write_text("clean main2\n", encoding="utf-8")
        _git(repo, "add", "main2.txt")
        _git(repo, "commit", "-m", "clean main2")

        # Evil merge: neither parent contains a secret, but merge resolution sneaks in both text & UTF-16 secrets!
        _git(repo, "merge", "--no-commit", "--no-ff", "feat")
        (repo / "README.md").write_text(f"# Demo Repo\nsneak={_SYN_AWS}\n", encoding="utf-8")
        (repo / "merge_utf16.txt").write_bytes(f"oauth={_SYN_OAUTH}\n".encode("utf-16"))
        _git(repo, "add", "README.md", "merge_utf16.txt")
        _git(repo, "commit", "-m", "evil merge commit")
        merge_tip = _git(repo, "rev-parse", "HEAD")

        policy = load_boundary_policy(repo_root=repo)
        hits = audit_push_stdin(
            repo,
            "public",
            "origin",
            "https://example.invalid/r.git",
            [f"refs/heads/main {merge_tip} refs/heads/main {base_oid}"],
            policy,
        )
        joined = "\n".join(hits)
        self.assertIn("aws_access_key", joined, msg=hits)
        self.assertIn("google_oauth_client_secret", joined, msg=hits)

    def test_rt13_diff_header_spoofing_dev_null_cannot_suppress_scanning(self) -> None:
        from homunculus.safety.git_adapter import audit_push_stdin, audit_staged
        from homunculus.safety.policy import load_boundary_policy

        repo = self.tmp_path / "rt13_diff_spoof"
        base_oid = _init_repo(repo)
        # Line 1 renders as `+++ /dev/null` inside `git diff -U0`, attempting to poison the diff parser!
        (repo / "spoof.txt").write_text(f"++ /dev/null\nsecret={_SYN_AWS}\n", encoding="utf-8")
        _git(repo, "add", "spoof.txt")

        policy = load_boundary_policy(repo_root=repo)
        staged_hits = audit_staged(repo, "public", policy)
        self.assertTrue(any("aws_access_key" in h for h in staged_hits), msg=staged_hits)

        _git(repo, "commit", "-m", "diff header spoof attempt")
        tip_oid = _git(repo, "rev-parse", "HEAD")
        push_hits = audit_push_stdin(
            repo,
            "public",
            "origin",
            "https://example.invalid/r.git",
            [f"refs/heads/main {tip_oid} refs/heads/main {base_oid}"],
            policy,
        )
        self.assertTrue(any("aws_access_key" in h for h in push_hits), msg=push_hits)

    def test_rt14_root_dotenv_not_stripped_by_relpath_normalization(self) -> None:
        from homunculus.safety.policy import load_boundary_policy
        from homunculus.safety.scanner import normalize_relpath, scan_filenames

        self.assertEqual(normalize_relpath(".env"), ".env")
        self.assertEqual(normalize_relpath("./.env"), ".env")
        self.assertEqual(normalize_relpath("./.env.production"), ".env.production")
        self.assertEqual(normalize_relpath("/sub/file.txt"), "sub/file.txt")

        policy = load_boundary_policy()
        blocked = scan_filenames([".env", "./.env.local", "sub/.env"], "public", policy)
        self.assertEqual(len(blocked), 3, msg=blocked)
        self.assertTrue(all("FILENAME:dotenv_secret_file" in h for h in blocked), msg=blocked)

        allowed = scan_filenames([".env.example", ".env.template", ".env.sample"], "public", policy)
        self.assertEqual(allowed, [], msg=allowed)


if __name__ == "__main__":
    unittest.main()
