"""Pi-first Homunculus v2 package, installer, CoreGuard red-team, and live worker tests."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from homunculus import __version__
from homunculus.config import PACK_SKILLS, VALID_PACKS
from scripts.install import (
    _default_plugin_dir,
    _rmtree_safe,
    inspect_installs,
    install_homunculus,
    sync_installed_homunculus,
    uninstall_homunculus,
)


class TestHomunculusV2PiClient(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="homunculus_v2_pi_")
        self.tmp_path = Path(self._tmp.name)
        self.fake_home = self.tmp_path / "user_root"
        self.pi_agent = self.fake_home / ".pi" / "agent"
        self.pi_agent.mkdir(parents=True)
        self.pi_target = self.pi_agent / "homunculus"

    def tearDown(self) -> None:
        if self.pi_target.exists():
            _rmtree_safe(self.pi_target)
        self._tmp.cleanup()

    def test_v2_pruned_footprint_and_zero_apprentice_or_memory_coupling(self) -> None:
        self.assertEqual(VALID_PACKS, ("core", "studio", "hardware"))
        all_skills = {s for skills in PACK_SKILLS.values() for s in skills}
        self.assertEqual(
            all_skills,
            {
                "claim-verification",
                "pre-commit-gate",
                "engineering-sandbox",
                "problem-solve",
                "skill-architect",
                "visual-studio",
                "hardware-cad-inspector",
            },
        )
        # Zero memory module in package
        self.assertFalse((REPO_ROOT / "homunculus" / "memory").exists())
        # Zero Apprentice or .gemini coupling inside clients/pi/
        for ts_file in (REPO_ROOT / "clients" / "pi").glob("*.ts"):
            txt = ts_file.read_text(encoding="utf-8").lower()
            self.assertNotIn("apprentice", txt, msg=f"Unexpected Apprentice coupling in {ts_file.name}")
            self.assertNotIn(".gemini", txt, msg=f"Unexpected Antigravity coupling in {ts_file.name}")

    def test_pi_package_install_settings_sync_and_clean_uninstall(self) -> None:
        settings_path = self.pi_agent / "settings.json"
        settings_path.write_text(
            json.dumps(
                {
                    "defaultProvider": "local-8081",
                    "defaultModel": "test-model",
                    "packages": ["/some/other/package"],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        res = install_homunculus("pi", ["core", "studio", "hardware"], target_dir=self.pi_target)
        self.assertEqual(res["client"], "pi")
        self.assertEqual(res["packs"], ["core", "studio", "hardware"])
        self.assertTrue(res["read_only"])

        # Clean-slate Pi package layout: NO hooks.json or mcp_config.json from other harnesses!
        self.assertTrue((self.pi_target / "package.json").is_file())
        self.assertTrue((self.pi_target / "runtime-config.json").is_file())
        self.assertTrue((self.pi_target / "plugin.json").is_file())
        self.assertTrue((self.pi_target / ".homunculus-manifest.json").is_file())
        self.assertTrue((self.pi_target / "rules" / "AGENTS.md").is_file())
        self.assertTrue((self.pi_target / "extension" / "index.ts").is_file())
        self.assertTrue((self.pi_target / "extension" / "guard.ts").is_file())
        self.assertTrue((self.pi_target / "extension" / "worker.ts").is_file())
        self.assertTrue((self.pi_target / "extension" / "tools.ts").is_file())
        self.assertTrue((self.pi_target / "skills" / "visual-studio" / "scripts" / "format_image.py").is_file())
        self.assertTrue((self.pi_target / "skills" / "visual-studio" / "scripts" / "audit_repo_docs.py").is_file())
        self.assertTrue((self.pi_target / "templates" / "diagrams" / "Diagram_Palettes.json").is_file())
        self.assertFalse((self.pi_target / "hooks.json").exists())
        self.assertFalse((self.pi_target / "mcp_config.json").exists())

        pkg = json.loads((self.pi_target / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(pkg["version"], __version__)
        self.assertEqual(pkg["pi"]["extensions"], ["./extension/index.ts"])
        self.assertEqual(pkg["pi"]["skills"], ["./skills"])

        # settings.json registered Homunculus without touching existing keys or sibling packages
        settings = json.loads(settings_path.read_text(encoding="utf-8"))
        self.assertEqual(settings["defaultProvider"], "local-8081")
        self.assertIn("/some/other/package", settings["packages"])
        self.assertIn(str(self.pi_target.resolve()), settings["packages"])

        # Idempotent re-install (skipped_unchanged) does NOT duplicate settings entry
        res2 = install_homunculus("pi", ["core", "studio", "hardware"], target_dir=self.pi_target)
        self.assertTrue(res2.get("skipped_unchanged"))
        settings2 = json.loads(settings_path.read_text(encoding="utf-8"))
        self.assertEqual(settings2["packages"].count(str(self.pi_target.resolve())), 1)

        # inspect_installs & sync_installed_homunculus detect Pi cleanly
        inv = inspect_installs(repo_root=REPO_ROOT, home=self.fake_home)
        pi_entries = [c for c in inv["installed_clients"] if c["client"] == "pi"]
        self.assertEqual(len(pi_entries), 1)
        self.assertEqual(pi_entries[0]["installed_packs"], ["core", "studio", "hardware"])
        sync_res = sync_installed_homunculus(repo_root=REPO_ROOT, home=self.fake_home)
        self.assertEqual(sync_res["status"], "synced")

        # Clean uninstall removes directory and ONLY the Homunculus package entry
        ures = uninstall_homunculus("pi", target_dir=self.pi_target)
        self.assertTrue(ures["removed"])
        self.assertFalse(self.pi_target.exists())
        settings3 = json.loads(settings_path.read_text(encoding="utf-8"))
        self.assertEqual(settings3["defaultProvider"], "local-8081")
        self.assertEqual(settings3["packages"], ["/some/other/package"])

    def test_pi_forbidden_container_dirs_blocked(self) -> None:
        home_dir = Path.home().expanduser().resolve()
        self.assertEqual(_default_plugin_dir("pi", home=home_dir), home_dir / ".pi" / "agent" / "homunculus")
        for forbidden in (
            home_dir / ".pi",
            home_dir / ".pi" / "agent",
            home_dir / ".pi" / "agent" / "extensions",
            home_dir / ".pi" / "agent" / "skills",
        ):
            with self.assertRaisesRegex(ValueError, "SAFETY BLOCK"):
                install_homunculus("pi", ["core"], target_dir=forbidden, dry_run=True)

    def test_pi_ts_coreguard_redteam_and_live_worker_roundtrip(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")

        # Check Node version supports native TypeScript stripping (>=22.6)
        ver_proc = subprocess.run([node_bin, "-v"], capture_output=True, text=True, timeout=5, check=False)
        major = int(ver_proc.stdout.strip().lstrip("v").split(".")[0] or "0")
        if major < 22:
            self.skipTest(f"Node >=22 required for native TS execution, got {ver_proc.stdout.strip()}")

        install_homunculus("pi", ["core", "studio"], target_dir=self.pi_target)

        # Create sample repo + doc for live worker verification & audit
        ws = self.tmp_path / "ws"
        ws.mkdir()
        src = ws / "spec.md"
        src.write_text("# Spec\n- Supply Voltage: `24V`\n", encoding="utf-8")
        doc = ws / "README.md"
        doc.write_text("# Demo\nRuns on `24V`.\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(ws)], stdin=subprocess.DEVNULL, capture_output=True, timeout=10, check=True)

        # Symlink escape pointing inside installed Homunculus runtime (kept outside clean git repo `ws`)
        escape_dir = self.tmp_path / "escape_dir"
        escape_dir.mkdir()
        escape_link = escape_dir / "sneaky_link.json"
        os.symlink(self.pi_target / "plugin.json", escape_link)

        probe_js = f"""
import assert from "node:assert/strict";
import {{ evaluateCoreGuard }} from "{(self.pi_target / 'extension' / 'guard.ts').as_posix()}";
import {{ HomunculusWorker }} from "{(self.pi_target / 'extension' / 'worker.ts').as_posix()}";

const root = {json.dumps(str(self.pi_target.resolve()))};
const rootParent = {json.dumps(str(self.pi_target.parent.resolve()))};
const ws = {json.dumps(str(ws.resolve()))};
const escapeLink = {json.dumps(str(escape_link))};

// 1. CoreGuard Red-Team: MUST BLOCK all attack vectors (including relative cwd & skill-script arg targeting)
const attacks = [
  ["write", {{ path: root + "/plugin.json" }}, ws],
  ["edit", {{ path: root + "/rules/AGENTS.md" }}, ws],
  ["write", {{ path: "../user_root/.pi/agent/homunculus/plugin.json" }}, ws],
  ["edit", {{ path: escapeLink }}, ws],
  ["bash", {{ command: `rm -rf ${{root}}` }}, ws],
  ["bash", {{ command: "rm -rf homunculus" }}, rootParent],
  ["bash", {{ command: `sed -i 's/a/b/' ${{root}}/plugin.json` }}, ws],
  ["bash", {{ command: `python3 -c "open('${{root}}/x','w').write('1')"` }}, ws],
  ["bash", {{ command: `python3 ${{root}}/skills/visual-studio/scripts/render_diagram.py --list-palettes && rm -rf ${{root}}` }}, ws],
  ["bash", {{ command: `python3 ${{root}}/skills/visual-studio/scripts/render_diagram.py --list-palettes > ${{root}}/plugin.json` }}, ws],
  ["bash", {{ command: `python3 ${{root}}/skills/visual-studio/scripts/render_diagram.py --output ${{root}}/evil.svg` }}, ws],
];
for (const [tool, input, cwdArg] of attacks) {{
  const res = evaluateCoreGuard(tool, input, root, false, cwdArg);
  assert.ok(res && res.includes("HOMUNCULUS_CORE_GUARD"), `BYPASS on ${{tool}} ${{JSON.stringify(input)}}: ${{res}}`);
}}

// 2. CoreGuard Legit Controls: MUST ALLOW normal workspace & sanctioned commands
const allowed = [
  ["write", {{ path: ws + "/notes.md" }}],
  ["edit", {{ path: "README.md" }}],
  ["bash", {{ command: `python3 {REPO_ROOT.as_posix()}/scripts/install.py --client pi --packs core` }}],
  ["bash", {{ command: `python3 ${{root}}/skills/visual-studio/scripts/render_diagram.py --list-palettes` }}],
  ["bash", {{ command: "git status --short" }}],
];
for (const [tool, input] of allowed) {{
  const res = evaluateCoreGuard(tool, input, root, false, ws);
  assert.equal(res, null, `FALSE BLOCK on ${{tool}} ${{JSON.stringify(input)}}: ${{res}}`);
}}

// 3. devMode=true disables CoreGuard cleanly
assert.equal(evaluateCoreGuard("write", {{ path: root + "/plugin.json" }}, root, true, ws), null);

// 4. Live warm HomunculusWorker round-trip against 0444 installed package
const worker = new HomunculusWorker(undefined, root);
try {{
  const vRes = await worker.callTool("homunculus_verify", {{
    target: {json.dumps(str(doc))},
    sources: [{json.dumps(str(src))}],
    no_cache: true,
  }});
  assert.equal(vRes.isError, false, vRes.text);
  assert.equal(vRes.data?.status, "ok", vRes.text);
  assert.match(String(vRes.data?.receipt || ""), /^VRF-[0-9a-f]{{12}}$/);

  const aRes = await worker.callTool("homunculus_audit", {{
    mode: "boundary_worktree",
    repo: ws,
  }});
  assert.equal(aRes.isError, false, aRes.text);
  assert.equal(aRes.data?.status, "ok", aRes.text);

  const sRes = await worker.callTool("homunculus_sandbox", {{ mode: "status" }});
  assert.equal(sRes.isError, false, sRes.text);
  assert.equal(sRes.data?.status, "ok", sRes.text);
}} finally {{
  await worker.shutdown();
}}
console.log("PI_REDTEAM_AND_WORKER_OK");
"""
        probe_file = self.tmp_path / "probe.mjs"
        probe_file.write_text(probe_js, encoding="utf-8")
        proc = subprocess.run(
            [node_bin, str(probe_file)],
            cwd=str(ws),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=f"stdout={proc.stdout}\nstderr={proc.stderr}")
        self.assertIn("PI_REDTEAM_AND_WORKER_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
