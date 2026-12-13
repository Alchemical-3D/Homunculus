#!/usr/bin/env python3
"""Verify Homunculus README, docs, and SVG diagrams stay synced with canonical release metadata."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PLUGIN_JSON = REPO / "plugin" / "plugin.json"
INIT_PY = REPO / "homunculus" / "__init__.py"

TARGETS = [
    REPO / "README.md",
    REPO / "ARCHITECTURE.md",
    REPO / "HOMUNCULUS_START_HERE.md",
    REPO / "docs" / "FAQ.md",
    REPO / "docs" / "Quick_Start_and_Setup_Guide.md",
    REPO / "docs" / "Memory_and_Obsidian_Guide.md",
    REPO / "docs" / "Workflows_and_Skill_Packs_Guide.md",
    REPO / "docs" / "Commands_and_Reference_Guide.md",
    REPO / "docs" / "images" / "homunculus_hero_card.svg",
    REPO / "docs" / "images" / "diagram_how_homunculus_works.svg",
    REPO / "docs" / "images" / "diagram_kickstart_handoff_loop.svg",
    REPO / "docs" / "images" / "diagram_memory_fts5_vs_nomic.svg",
    REPO / "docs" / "images" / "diagram_obsidian_neural_graph.svg",
    REPO / "docs" / "images" / "diagram_workflows_and_packs.svg",
]

SUPERSEDED_TOKENS = [
    "r1.1.1",
    "v1.1.1",
    "r1.1.0",
    "v1.1.0",
    "r1.0.1",
    "r1.0.0",
    "v1.0.1",
    "v1.0.0",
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

    start_here = REPO / "HOMUNCULUS_START_HERE.md"
    if start_here.exists() and "Phase 0" not in start_here.read_text(encoding="utf-8"):
        hits.append("MISSING 'Phase 0' release-acquisition guard in HOMUNCULUS_START_HERE.md")

    for path in TARGETS:
        if not path.exists():
            hits.append(f"MISSING: {path.relative_to(REPO)}")
            continue
        text = path.read_text(encoding="utf-8")
        for tok in SUPERSEDED_TOKENS:
            if tok in text:
                hits.append(f"STALE {tok!r} in {path.relative_to(REPO)}")

    # Live command / MCP action / pack-script parity check for docs/Commands_and_Reference_Guide.md
    cmd_guide = REPO / "docs" / "Commands_and_Reference_Guide.md"
    if cmd_guide.exists():
        guide_txt = cmd_guide.read_text(encoding="utf-8")
        if str(REPO) not in sys.path:
            sys.path.insert(0, str(REPO))
        try:
            from homunculus.__main__ import build_parser as build_cli_parser
            from homunculus.mcp_stdio import get_tool_definitions
            from homunculus.packs import _PACK_SCRIPTS
            from scripts.install import build_parser as build_install_parser
        except Exception as exc:  # pragma: no cover - defensive import guard
            hits.append(f"COMMAND PARITY IMPORT ERROR: {exc}")
        else:
            for tool_def in get_tool_definitions():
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
                for opt in opt_act.option_strings:
                    if opt.startswith("--") and opt != "--help" and opt not in guide_txt:
                        hits.append(f"UNDOCUMENTED INSTALLER FLAG {opt!r} in docs/Commands_and_Reference_Guide.md")
            for _key, (_pack, _skill, rel_script) in _PACK_SCRIPTS.items():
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
