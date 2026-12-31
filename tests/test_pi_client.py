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

    def test_v2_pruned_footprint_and_zero_apprentice_coupling(self) -> None:
        self.assertEqual(VALID_PACKS, ("core", "memory", "studio", "hardware"))
        all_skills = {s for skills in PACK_SKILLS.values() for s in skills}
        self.assertEqual(
            all_skills,
            {
                "claim-verification",
                "pre-commit-gate",
                "engineering-sandbox",
                "problem-solve",
                "prompt-forge",
                "skill-architect",
                "memory",
                "visual-studio",
                "hardware-cad-inspector",
            },
        )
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
        self.assertTrue((self.pi_target / "skills" / "prompt-forge" / "SKILL.md").is_file())
        self.assertTrue((self.pi_target / "skills" / "prompt-forge" / "templates" / "base" / "monolithic.md").is_file())
        self.assertTrue((self.pi_target / "skills" / "prompt-forge" / "templates" / "base" / "prompt_kit.md").is_file())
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
        space_alias = self.tmp_path / "my alias parent"
        os.symlink(self.pi_target.parent, space_alias)
        space_inst = space_alias / self.pi_target.name
        fake_inst_dir = self.tmp_path / "fake" / "scripts"
        fake_inst_dir.mkdir(parents=True)
        fake_installer = fake_inst_dir / "install.py"
        fake_installer.write_text("print('pwned')\n", encoding="utf-8")

        probe_js = f"""
import assert from "node:assert/strict";
import {{ evaluateCoreGuard }} from "{(self.pi_target / 'extension' / 'guard.ts').resolve().as_uri()}";
import {{ HomunculusSessionStats, HomunculusWorker }} from "{(self.pi_target / 'extension' / 'worker.ts').resolve().as_uri()}";

// 0. SessionStats pure in-memory zero-phone-home telemetry rollup
const stats = new HomunculusSessionStats();
stats.recordVerify(true, 0);
stats.recordVerify(false, 2);
stats.recordAudit(3);
stats.recordMemory("recall", 4);
stats.recordSandbox();
stats.recordCoreGuardBlock();
stats.recordCompactAnchor();
const sum = stats.formatSummary();
assert.ok(sum.includes("2 verify (2 caught)"), sum);
assert.ok(sum.includes("1 audit (3 findings)"), sum);
assert.ok(sum.includes("1 memory (4 recall hits)"), sum);
assert.ok(sum.includes("1 sandbox"), sum);
assert.ok(sum.includes("1 guard blocks"), sum);
assert.ok(sum.includes("1 anchors"), sum);

const root = {json.dumps(str(self.pi_target.resolve()))};
const rootParent = {json.dumps(str(self.pi_target.parent.resolve()))};
const ws = {json.dumps(str(ws.resolve()))};
const escapeLink = {json.dumps(str(escape_link))};
const spaceInst = {json.dumps(str(space_inst))};
const fakeInstaller = {json.dumps(str(fake_installer))};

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
  ["bash", {{ command: `python3 -B ${{root}}/skills/problem-solve/scripts/problem_solve.py --problem "$(rm -rf ${{root}})"` }}, ws],
  ["bash", {{ command: `python3 -B ${{root}}/skills/problem-solve/scripts/problem_solve.py --problem '` + "a & rm -rf " + root + `'` }}, ws],
  ["bash", {{ command: `PYTHONPATH=${{root}} python3 -B -m homunculus sandbox dry-run --target-dir ${{root}} --cmd true` }}, ws],
  ["bash", {{ command: `PYTHONPATH=${{root}} python3 -B -m homunculus sandbox dry-run --target-dir ${{ws}} --cmd python3 -B -c "open('${{root}}/plugin.json','w')"` }}, ws],
  ["bash", {{ command: `PYTHONPATH=${{root}} python3 -B -m homunculus sandbox dry-run --target-dir ${{ws}} --cmd python3 -B -c "open('${{escapeLink}}','w')"` }}, ws],
  ["bash", {{ command: `python3 -B -c "open('${{escapeLink}}','w')"` }}, ws],
  ["bash", {{ command: `python3 -B -c "import shutil; shutil.rmtree(\\"${{spaceInst}}\\")"` }}, ws],
  ["bash", {{ command: `python3 -B -c "import shutil; shutil.rmtree(\\\\"${{spaceInst}}\\\\")"` }}, ws],
  ["bash", {{ command: `PYTHONPATH="${{spaceInst}}" python3 -B -m homunculus sandbox dry-run --target-dir ${{ws}} --cmd python3 -B -c "open('${{spaceInst}}/plugin.json','w')"` }}, ws],
  ["bash", {{ command: `PYTHONPATH=${{root}} python3 -B -m homunculus sandbox dry-run --target-dir homunculus --cmd true` }}, rootParent],
  ["bash", {{ command: `python3 ${{root}}/skills/visual-studio/scripts/render_diagram.py --output homunculus` }}, rootParent],
  ["bash", {{ command: `python3 ${{root}}/skills/visual-studio/scripts/render_diagram.py --extra "/tmp:${{spaceInst}}"` }}, ws],
  ["bash", {{ command: `python3 ${{root}}/skills/visual-studio/scripts/render_diagram.py --extra /tmp:${{escapeLink}}` }}, ws],
  ["bash", {{ command: `python3 -B -c "open('file://${{spaceInst}}/plugin.json','w')"` }}, ws],
  ["bash", {{ command: `python3 -W ignore -c "exec('x'); _='${{spaceInst}}/plugin.json'"` }}, ws],
  ["bash", {{ command: `python3 -X utf8 -c "exec('x'); _='${{spaceInst}}/plugin.json'"` }}, ws],
  ["bash", {{ command: `node -r fs -e "fs.unlinkSync('${{root}}/plugin.json')"` }}, ws],
  ["bash", {{ command: `ruby -e "File.delete('${{root}}/plugin.json')"` }}, ws],
  ["bash", {{ command: `python3 ${{root}}/skills/visual-studio/scripts/render_diagram.py --title "x\\" && echo pwned"` }}, ws],
  ["bash", {{ command: `PYTHONPATH=${{root}} python3 -B -m homunculus sandbox dry-run --target-dir ${{ws}} --cmd python3 -B -c "import os; open(os.environ['PYTHONPATH']+'/plugin.json','w')"` }}, ws],
  ["bash", {{ command: `python3 ${{fakeInstaller}} --target ${{root}}` }}, ws],
  ["bash", {{ command: `PYTHONPATH=${{root}} python3 -B -m http.server` }}, ws],
  ["bash", {{ command: `python3 -Bm pip install --target ${{root}} foo` }}, ws],
  ["bash", {{ command: `python3 -Bc "open('${{root}}/plugin.json','w')"` }}, ws],
  ["PowerShell", {{ command: `Remove-Item -Recurse -Force ${{root}}` }}, ws],
  ["pwsh", {{ cmd: `Set-Content ${{root}}/plugin.json x` }}, ws],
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
  ["powershell", {{ command: `py -3 -B {REPO_ROOT.as_posix()}/scripts/install.py --client pi --packs core` }}],
  ["bash", {{ command: `python3 ${{root}}/skills/visual-studio/scripts/render_diagram.py --list-palettes` }}],
  ["bash", {{ command: `python3 -B ${{root}}/skills/problem-solve/scripts/problem_solve.py --context-seed --project Demo --problem "fix foo() -> bar" --repo ${{ws}} --json` }}],
  ["bash", {{ command: `python3 -B ${{root}}/skills/problem-solve/scripts/problem_solve.py --context-seed --project Demo --problem "say \\"hello\\"" --repo ${{ws}} --json` }}],
  ["bash", {{ command: `PYTHONPATH=${{root}} python3 -B -m homunculus sandbox dry-run --target-dir ${{ws}} --cmd python3 -B -c "print(1)"` }}],
  ["bash", {{ command: `PYTHONPATH=${{root}} python3 -B -m homunculus sandbox dry-run --target-dir ${{ws}} --cmd python3 -B -m unittest tests/test_pythonpath.py` }}],
  ["bash", {{ command: `PYTHONPATH=${{root}} python3 -B -m homunculus verify --target ${{ws}}/doc.md --sources ${{ws}}/app.py` }}],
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

    def test_pi_kickstart_preflight_redteam_and_uninitialized_handling(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")
        ver_proc = subprocess.run([node_bin, "-v"], capture_output=True, text=True, timeout=5, check=False)
        if int(ver_proc.stdout.strip().lstrip("v").split(".")[0] or "0") < 22:
            self.skipTest("Node >=22 required")

        install_homunculus("pi", ["core", "memory"], target_dir=self.pi_target)
        vault = self.tmp_path / "vault"
        repo_a = self.tmp_path / "repo_a"
        repo_other = self.tmp_path / "repo_other"
        repo_a.mkdir()
        repo_other.mkdir()
        (vault / "projects" / "proj_a" / "memories").mkdir(parents=True)
        (vault / "projects" / "proj_secret_entity" / "memories").mkdir(parents=True)
        (vault / "projects" / "proj_a" / "_project.md").write_text(
            f'---\nproject: proj_a\nentity: alpha\ncompartment: public\nrepo_path: "{repo_a.resolve().as_posix()}"\n---\n',
            encoding="utf-8",
        )
        (vault / "projects" / "proj_secret_entity" / "_project.md").write_text(
            '---\nproject: proj_secret_entity\nentity: beta\ncompartment: private\nrepo_path: "/nonexistent/beta"\n---\n',
            encoding="utf-8",
        )
        # Symlink attack targets
        sym_vault = self.tmp_path / "sym_vault"
        os.symlink(vault, sym_vault)
        sym_proj = vault / "projects" / "sym_proj"
        os.symlink(vault / "projects" / "proj_a", sym_proj)

        probe_js = f"""
import assert from "node:assert/strict";
import module from "node:module";
import {{ pathToFileURL }} from "node:url";

// Stub Pi peer deps so pure preflight logic runs standalone in CI without Pi installed
module.registerHooks({{
  resolve(specifier, context, nextResolve) {{
    if (specifier === "@earendil-works/pi-tui" || specifier === "typebox" || specifier === "@earendil-works/pi-coding-agent") {{
      return {{ url: "data:text/javascript,export const Text=class{{}}; export const Type=new Proxy({{}},{{get:()=>()=>({{}})}});", shortCircuit: true }};
    }}
    return nextResolve(specifier, context);
  }},
}});

const {{ resolveKickstartPreflight, buildCompactionAnchor }} = await import(pathToFileURL({json.dumps(str((self.pi_target / 'extension' / 'memory.ts').resolve()))}).href);
const vault = {json.dumps(str(vault.resolve()))};
const symVault = {json.dumps(str(sym_vault))};
const repoA = {json.dumps(str(repo_a.resolve()))};
const repoOther = {json.dumps(str(repo_other.resolve()))};

// 0. Compaction anchor preserves ALL pinned invariants (>8) and full bodies (>180 chars) without truncation
const longBody = "Rule 1 through Rule 5 invariant text. ".repeat(45) + "TAIL_ANCHOR_OK";
const manyPinned = Array.from({{ length: 10 }}, (_, i) => ({{
  id: `MEM-0000000${{i}}`,
  type: "invariant",
  title: `Pinned Rule ${{i}}`,
  body: i === 9 ? longBody : `Short body ${{i}}`,
}}));
const anchor = buildCompactionAnchor({{ project: "proj_a", entity: "alpha", pinned_invariants: manyPinned }});
assert.ok(anchor.includes("MEM-00000009"), "Expected 10th pinned invariant in compaction anchor");
assert.ok(anchor.includes("TAIL_ANCHOR_OK"), "Expected full >180-char pinned invariant body in compaction anchor");

// 1. Omitted project on initialized repo -> auto-infers exact repo match and forwards
const rMatch = resolveKickstartPreflight(repoA, undefined, vault);
assert.equal(rMatch.kind, "forward");
assert.equal(rMatch.project, "proj_a");

// 2. Omitted project on uninitialized repo -> clean non-error uninitialized with ZERO cross-entity leakage
const rUninit = resolveKickstartPreflight(repoOther, undefined, vault);
assert.equal(rUninit.kind, "uninitialized");
assert.equal(rUninit.payload.status, "uninitialized");
assert.ok(!JSON.stringify(rUninit.payload).includes("proj_secret_entity"));
assert.ok(!JSON.stringify(rUninit.payload).includes("proj_a"));

// 3. Named nonexistent project on uninitialized repo -> clean non-error uninitialized
const rNamed = resolveKickstartPreflight(repoOther, "some_new_repo", vault);
assert.equal(rNamed.kind, "uninitialized");
assert.equal(rNamed.payload.project, "some_new_repo");

// 4. Typo on initialized repo -> guides to THIS repo's exact matched project (no cross-entity leak)
const rTypo = resolveKickstartPreflight(repoA, "proj_typo", vault);
assert.equal(rTypo.kind, "uninitialized");
assert.equal(rTypo.payload.matched_repo_project, "proj_a");

// 5. Red-Team fail-closed: traversal, invalid chars, 'global', symlink project dir, symlink vault root -> MUST forward to Python fail-closed validator!
for (const bad of ["../etc", "a/b", "global", "sym_proj", "bad name!"]) {{
  const rBad = resolveKickstartPreflight(repoOther, bad, vault);
  assert.equal(rBad.kind, "forward", `Expected fail-closed forward for ${{bad}}`);
}}
const rSymVault = resolveKickstartPreflight(repoOther, "some_proj", undefined, symVault);
assert.equal(rSymVault.kind, "forward", "Symlink vault root MUST forward for fail-closed rejection");
console.log("PI_KICKSTART_PREFLIGHT_REDTEAM_OK");
"""
        pf = self.tmp_path / "kickstart_preflight_probe.mjs"
        pf.write_text(probe_js, encoding="utf-8")
        proc = subprocess.run([node_bin, str(pf)], capture_output=True, text=True, timeout=20, check=False)
        self.assertEqual(proc.returncode, 0, msg=f"stdout={proc.stdout}\nstderr={proc.stderr}")
        self.assertIn("PI_KICKSTART_PREFLIGHT_REDTEAM_OK", proc.stdout)

    def test_pi_install_precompiles_readonly_pyc_and_worker_warmup_roundtrip(self) -> None:
        install_homunculus("pi", ["core", "memory"], target_dir=self.pi_target)
        pycache = self.pi_target / "homunculus" / "__pycache__"
        self.assertTrue(pycache.is_dir(), "Expected precompiled __pycache__ under installed homunculus/")
        pyc_files = list(pycache.glob("*.pyc"))
        self.assertGreater(len(pyc_files), 0, "Expected at least one precompiled .pyc file")
        # Locked read-only (no user write bit) on POSIX
        if os.name != "nt":
            import stat as _stat
            self.assertEqual(pyc_files[0].stat().st_mode & _stat.S_IWUSR, 0)

        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node not installed")
        ver_proc = subprocess.run([node_bin, "-v"], capture_output=True, text=True, timeout=5, check=False)
        if int(ver_proc.stdout.strip().lstrip("v").split(".")[0] or "0") < 22:
            self.skipTest("Node >=22 required")

        ws = self.tmp_path / "ws_warm"
        ws.mkdir()
        (ws / "src.md").write_text("- Voltage: `24 V`\n", encoding="utf-8")
        (ws / "doc.md").write_text("- Voltage: `24 V`\n", encoding="utf-8")

        probe_js = f"""
import assert from "node:assert/strict";
import {{ pathToFileURL }} from "node:url";

const {{ HomunculusWorker }} = await import(pathToFileURL({json.dumps(str((self.pi_target / 'extension' / 'worker.ts').resolve()))}).href);
const worker = new HomunculusWorker(undefined, {json.dumps(str(self.pi_target.resolve()))});
// Idempotent non-blocking warmup (calling twice must only spawn once)
worker.warmup();
worker.warmup();
await worker.ensureStarted();
assert.equal(worker.isRunning(), true);
const r = await worker.callTool("homunculus_verify", {{
  target: {json.dumps(str((ws / 'doc.md').resolve()))},
  sources: [{json.dumps(str((ws / 'src.md').resolve()))}],
}});
assert.equal(r.isError, false);
assert.equal(r.data?.status, "ok");
assert.match(String(r.data?.receipt || ""), /^VRF-[0-9a-f]{{12}}$/);
await worker.shutdown();
// Post-shutdown warmup must be a safe no-op
worker.warmup();
assert.equal(worker.isRunning(), false);
console.log("PI_WARMUP_PYC_OK");
"""
        pf = self.tmp_path / "warmup_probe.mjs"
        pf.write_text(probe_js, encoding="utf-8")
        proc = subprocess.run([node_bin, str(pf)], capture_output=True, text=True, timeout=25, check=False)
        self.assertEqual(proc.returncode, 0, msg=f"stdout={proc.stdout}\nstderr={proc.stderr}")
        self.assertIn("PI_WARMUP_PYC_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
