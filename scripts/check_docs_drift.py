#!/usr/bin/env python3
"""Verify Homunculus README, docs, and SVG diagrams stay synced with canonical release metadata."""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PLUGIN_JSON = REPO / "plugin" / "plugin.json"
INIT_PY = REPO / "homunculus" / "__init__.py"

TARGETS = [
    REPO / "README.md",
    REPO / "ARCHITECTURE.md",
    REPO / "HOMUNCULUS_UPDATE.md",
    REPO / "docs" / "FAQ.md",
    REPO / "docs" / "Quick_Start_and_Setup_Guide.md",
    REPO / "docs" / "Memory_and_Obsidian_Guide.md",
    REPO / "docs" / "Workflows_and_Skill_Packs_Guide.md",
    REPO / "docs" / "Commands_and_Reference_Guide.md",
    REPO / "docs" / "images" / "homunculus_hero_card.svg",
    REPO / "docs" / "images" / "diagram_how_homunculus_works.svg",
    REPO / "docs" / "images" / "diagram_kickstart_handoff_loop.svg",
    REPO / "docs" / "images" / "diagram_memory_fts5_vs_nomic.svg",
    REPO / "docs" / "images" / "diagram_memory_reconsolidation.svg",
    REPO / "docs" / "images" / "diagram_obsidian_neural_graph.svg",
    REPO / "docs" / "images" / "diagram_workflows_and_packs.svg",
]

REMOVED_MONOLITH_TOKENS = (
    "homunculus/claims/_engine.py",
    "homunculus/sandbox/_runner_engine.py",
    "homunculus/safety/_portability_engine.py",
    "homunculus/safety/_boundary_engine.py",
    "homunculus/_compat_paths.py",
    "homunculus/memory/_compat_gateway.py",
    "docs/images/homunculus_hero_card.png",
)

OLD_PRIORITY_TOKENS = (
    "2. Efficiency > 3. Data Safety",
    "2. Efficiency -> 3. Data Safety",
    "Truth > Efficiency > Data Safety",
)

SKILL_RETIRED_TOKENS = (
    "[SANDBOX-PENDING]",
    "FAULT_ESCAPED",
    "[HOST MUTATION DETECTED — CRITICAL FAIL]",
    "Tasks/<Entity>_Tasks.md",
    "<Project>_Software.md",
    "Fasteners_and_Inserts.md",
    "DEAD-END",
    "ask_question",
)

SUPERSEDED_TOKENS = [
    "r2.1.2",
    "v2.1.2",
    "129/129 Tests",
    "128/128 Tests",
    "r2.1.1",
    "v2.1.1",
    "r2.1.0",
    "v2.1.0",
    "`126` unit tests",
    "126/126 Tests",
    "r2.0.0",
    "v2.0.0",
    "`125` unit tests",
    "125/125 Tests",
    "`124` unit tests",
    "124/124 Tests",
    "`5` Core workflows",
    "`5` core skills",
    "r1.1.2",
    "v1.1.2",
    "r1.1.1",
    "v1.1.1",
    "r1.1.0",
    "v1.1.0",
    "r1.0.1",
    "r1.0.0",
    "v1.0.1",
    "v1.0.0",
    "HOMUNCULUS_START_HERE.md",
    "memory_fts.db",
    "`133` unit tests",
    "6 Core workflows",
    "6 always-ready Core",
    "7 Core workflows",
    "7 always-ready Core",
    "7 CORE + 4 PACKS",
    "7 Core + 4 Packs",
    "53/53 Tests",
    "63/63 Tests",
    "65/65 Tests",
    "`40` unit tests",
    "`47` unit tests",
    "`50` unit tests",
    "`53` unit tests",
    "`63` unit tests",
    "`65` unit tests",
    "plugin/rules/homunculus.md",
    "2,948 B",
    "~2.9 KB",
    "3,400 B",
    "3,437 B",
    "7 SKILLS",
    "Seven Core Workflows",
    "verifiable-accuracy.md",
    "3.3 KB",
    "AUTO-TREE",
    "pinned_index",
    "DEAD-END",
    "LL-07",
    "PB-02",
    "fts_index",
    "core,voice",
]


def main() -> int:
    plugin_ver = json.loads(PLUGIN_JSON.read_text(encoding="utf-8"))["version"]
    init_txt = INIT_PY.read_text(encoding="utf-8")
    m = re.search(r'__version__\s*=\s*"([^"]+)"', init_txt)
    init_ver = m.group(1) if m else ""

    hits: list[str] = []
    if plugin_ver != init_ver:
        hits.append(f"VERSION MISMATCH: plugin/plugin.json={plugin_ver!r} vs homunculus/__init__.py={init_ver!r}")

    server_json = REPO / "server.json"
    if server_json.exists():
        s_data = json.loads(server_json.read_text(encoding="utf-8"))
        def _ver_ok(v: str) -> bool:
            return v == plugin_ver or v.startswith(f"{plugin_ver}.post")
        s_ver = str(s_data.get("version") or "").strip()
        if not _ver_ok(s_ver):
            hits.append(f"VERSION DRIFT: server.json version={s_ver!r} != plugin.json {plugin_ver!r}")
        s_desc = str(s_data.get("description") or "")
        if len(s_desc) > 100:
            hits.append(f"SCHEMA LIMIT: server.json description length={len(s_desc)} > 100")
        for idx, pkg in enumerate(s_data.get("packages") or []):
            pv = str(pkg.get("version") or "").strip()
            if not _ver_ok(pv):
                hits.append(
                    f"VERSION DRIFT: server.json packages[{idx}].version={pv!r} != plugin.json {plugin_ver!r}"
                )
        s_name = str(s_data.get("name") or "").strip()
        if s_name and f"mcp-name: {s_name}" not in (REPO / "README.md").read_text(encoding="utf-8"):
            hits.append(f"MISSING MCP REGISTRY OWNERSHIP MARKER 'mcp-name: {s_name}' in README.md")

    pyproject = REPO / "pyproject.toml"
    if pyproject.exists():
        m_py = re.search(r'^version\s*=\s*"([^"]+)"', pyproject.read_text(encoding="utf-8"), re.M)
        if m_py and not (m_py.group(1) == plugin_ver or m_py.group(1).startswith(f"{plugin_ver}.post")):
            hits.append(f"VERSION DRIFT: pyproject.toml version={m_py.group(1)!r} != plugin.json {plugin_ver!r}")

    if not (REPO / "LICENSE").exists():
        hits.append("MISSING: canonical plain LICENSE file (required for GitHub Apache-2.0 detection)")

    release_tag = f"r{plugin_ver}"
    for must_have in (REPO / "README.md", REPO / "docs" / "images" / "homunculus_hero_card.svg"):
        if release_tag not in must_have.read_text(encoding="utf-8"):
            hits.append(f"MISSING {release_tag!r} in {must_have.relative_to(REPO)}")

    pinned_clone_flag = f"--branch {release_tag}"
    for clone_doc in (REPO / "README.md", REPO / "docs" / "Quick_Start_and_Setup_Guide.md"):
        if pinned_clone_flag not in clone_doc.read_text(encoding="utf-8"):
            hits.append(f"MISSING pinned release clone {pinned_clone_flag!r} in {clone_doc.relative_to(REPO)}")

    for path in TARGETS:
        if not path.exists():
            hits.append(f"MISSING: {path.relative_to(REPO)}")
            continue
        text = path.read_text(encoding="utf-8")
        for tok in SUPERSEDED_TOKENS:
            if tok in text:
                hits.append(f"STALE {tok!r} in {path.relative_to(REPO)}")
        for dead_tok in REMOVED_MONOLITH_TOKENS:
            if dead_tok in text:
                hits.append(f"REMOVED MODULE/ASSET REF {dead_tok!r} in {path.relative_to(REPO)}")
        for prio_tok in OLD_PRIORITY_TOKENS:
            if prio_tok in text:
                hits.append(f"STALE PRIORITY ORDER {prio_tok!r} in {path.relative_to(REPO)}")
        if re.search(r"\bapprentice\b", text, re.IGNORECASE):
            hits.append(f"STANDALONE ISOLATION VIOLATION: {path.relative_to(REPO)} references 'Apprentice'")

    # Always-on rule contract: plugin/rules/AGENTS.md (<= 3,500 B, zero frontmatter, zero sibling-plugin refs)
    agents_md = REPO / "plugin" / "rules" / "AGENTS.md"
    if not agents_md.is_file():
        hits.append("MISSING: plugin/rules/AGENTS.md")
    else:
        agents_raw = agents_md.read_bytes()
        if len(agents_raw) > 3500:
            hits.append(f"RULE BUDGET EXCEEDED: plugin/rules/AGENTS.md is {len(agents_raw)} B > 3500 B")
        agents_txt = agents_raw.decode("utf-8", errors="replace")
        if agents_txt.lstrip().startswith("---"):
            hits.append("RULE FRONTMATTER FORBIDDEN: plugin/rules/AGENTS.md must have zero YAML frontmatter")
        if re.search(r"\bapprentice\b", agents_txt, re.IGNORECASE):
            hits.append("STANDALONE ISOLATION VIOLATION: plugin/rules/AGENTS.md references 'Apprentice'")

    # Rule & skill drift lock: scan plugin/rules/AGENTS.md and all skills/**/*.md
    skill_rule_md = [agents_md] if agents_md.is_file() else []
    skills_dir = REPO / "skills"
    if skills_dir.is_dir():
        skill_rule_md.extend(sorted(p for p in skills_dir.rglob("*.md") if "__pycache__" not in p.parts))
    for md_path in skill_rule_md:
        md_txt = md_path.read_text(encoding="utf-8")
        rel = md_path.relative_to(REPO)
        for dead_tok in REMOVED_MONOLITH_TOKENS:
            if dead_tok in md_txt:
                hits.append(f"REMOVED MODULE/ASSET REF {dead_tok!r} in {rel}")
        for prio_tok in OLD_PRIORITY_TOKENS:
            if prio_tok in md_txt:
                hits.append(f"STALE PRIORITY ORDER {prio_tok!r} in {rel}")
        for retired_tok in SKILL_RETIRED_TOKENS:
            if retired_tok in md_txt:
                hits.append(f"RETIRED SKILL TOKEN {retired_tok!r} in {rel}")
        if re.search(r"\bapprentice\b", md_txt, re.IGNORECASE):
            hits.append(f"STANDALONE ISOLATION VIOLATION: {rel} references 'Apprentice'")

    # Ensure stale CI pack flags never return and supported --client allowlist stays locked
    for guard_file in (
        REPO / "install.sh",
        REPO / "install.ps1",
        REPO / "pyproject.toml",
        REPO / "scripts" / "install.py",
        REPO / ".github" / "workflows" / "ci.yml",
    ):
        if guard_file.is_file():
            gtxt = guard_file.read_text(encoding="utf-8")
            if "core,voice" in gtxt:
                hits.append(f"STALE PACK FLAG 'core,voice' in {guard_file.relative_to(REPO)}")

    # Unreferenced legacy PNG asset must remain removed
    if (REPO / "docs" / "images" / "homunculus_hero_card.png").exists():
        hits.append("ORPHAN ASSET: docs/images/homunculus_hero_card.png must remain removed (SVG is canonical)")

    # Installer wrapper parity: install.ps1 and CHANGELOG.md presence & version sync
    install_ps1 = REPO / "install.ps1"
    if install_ps1.is_file():
        ps1_txt = install_ps1.read_text(encoding="utf-8")
        for old_v in ("r1.1.2", "r1.1.1", "r1.1.0", "r1.0.1", "r1.0.0"):
            if old_v in ps1_txt:
                hits.append(f"STALE VERSION {old_v!r} in install.ps1")
    changelog = REPO / "CHANGELOG.md"
    if changelog.is_file():
        cl_txt = changelog.read_text(encoding="utf-8")
        if f"## `{release_tag}`" not in cl_txt:
            hits.append(f"MISSING release heading '## `{release_tag}`' in CHANGELOG.md")
        if re.search(r"\bapprentice\b", cl_txt, re.IGNORECASE):
            hits.append("STANDALONE ISOLATION VIOLATION: CHANGELOG.md references 'Apprentice'")

    # Live unittest discovery count parity in README.md (when README states an explicit count)
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    readme_txt = (REPO / "README.md").read_text(encoding="utf-8")
    m_cnt = re.search(r"\(`(\d+)`\s+unit tests", readme_txt)
    if m_cnt:
        claimed_tests = int(m_cnt.group(1))
        loader = unittest.TestLoader()
        suite = loader.discover(str(REPO / "tests"))
        if loader.errors:
            hits.append(f"TEST DISCOVERY IMPORT ERRORS: {loader.errors}")
        actual_tests = suite.countTestCases()
        if claimed_tests != actual_tests:
            hits.append(
                f"TEST COUNT DRIFT: README.md claims `{claimed_tests}` unit tests, but unittest discovers {actual_tests}"
            )

    # Live command / MCP action / pack-script parity check for docs/Commands_and_Reference_Guide.md
    cmd_guide = REPO / "docs" / "Commands_and_Reference_Guide.md"
    if cmd_guide.exists():
        guide_txt = cmd_guide.read_text(encoding="utf-8")
        try:
            from homunculus.__main__ import build_parser as build_cli_parser
            from homunculus.mcp_stdio import get_tool_definitions
            from homunculus.packs import PACK_SCRIPTS
            from scripts.install import build_parser as build_install_parser
        except Exception as exc:  # pragma: no cover - defensive import guard
            hits.append(f"COMMAND PARITY IMPORT ERROR: {exc}")
        else:
            for tool_def in get_tool_definitions(include_memory=True):
                tname = str(tool_def.get("name") or "")
                if tname and tname not in guide_txt:
                    hits.append(f"UNDOCUMENTED MCP TOOL {tname!r} in docs/Commands_and_Reference_Guide.md")
                props = (tool_def.get("inputSchema") or {}).get("properties") or {}
                for enum_key in ("action", "mode"):
                    for val in (props.get(enum_key) or {}).get("enum") or []:
                        if str(val) not in guide_txt:
                            hits.append(
                                f"UNDOCUMENTED MCP {tname}.{enum_key}={val!r} in docs/Commands_and_Reference_Guide.md"
                            )
            cli_parser = build_cli_parser()
            for action in cli_parser._actions:
                if getattr(action, "choices", None) and isinstance(action.choices, dict):
                    for sub_name, sub_p in action.choices.items():
                        if str(sub_name) not in guide_txt:
                            hits.append(f"UNDOCUMENTED CLI SUBCOMMAND {sub_name!r} in docs/Commands_and_Reference_Guide.md")
                        if sub_name == "memory":
                            for m_act in sub_p._actions:
                                if getattr(m_act, "choices", None) and isinstance(m_act.choices, dict):
                                    for m_name in m_act.choices:
                                        if str(m_name) not in guide_txt:
                                            hits.append(
                                                f"UNDOCUMENTED CLI 'memory {m_name}' in docs/Commands_and_Reference_Guide.md"
                                            )
            for opt_act in build_install_parser()._actions:
                if "--client" in opt_act.option_strings:
                    expected_clients = ("pi", "antigravity", "cursor", "generic")
                    if tuple(opt_act.choices or ()) != expected_clients:
                        hits.append(
                            f"CLIENT ALLOWLIST DRIFT: scripts/install.py --client choices={opt_act.choices!r} != {expected_clients!r}"
                        )
                    if opt_act.default != "pi":
                        hits.append(f"CLIENT DEFAULT DRIFT: scripts/install.py --client default={opt_act.default!r} != 'pi'")
                for opt in opt_act.option_strings:
                    if opt.startswith("--") and opt != "--help" and opt not in guide_txt:
                        hits.append(f"UNDOCUMENTED INSTALLER FLAG {opt!r} in docs/Commands_and_Reference_Guide.md")
            for _key, (_pack, _skill, rel_script) in PACK_SCRIPTS.items():
                script_name = Path(rel_script).name
                if script_name not in guide_txt:
                    hits.append(f"UNDOCUMENTED PACK SCRIPT {script_name!r} in docs/Commands_and_Reference_Guide.md")

    if hits:
        print("HOMUNCULUS DOCS DRIFT DETECTED:")
        for h in hits:
            print(f"  - {h}")
        return 1

    print(f"OK: {len(TARGETS)} published files synced to {release_tag} and free of {len(SUPERSEDED_TOKENS)} superseded tokens.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
