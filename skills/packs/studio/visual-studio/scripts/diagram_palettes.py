"""Color palette & diagram blueprint discovery for Homunculus Visual Studio."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from homunculus.config import resolve_workspace_config
from homunculus.text_utils import parse_frontmatter_full

_SCRIPT_DIR = Path(__file__).resolve().parent
HOM_ROOT = next(
    (p for p in _SCRIPT_DIR.parents if (p / "homunculus" / "__init__.py").is_file()),
    _SCRIPT_DIR.parents[2],
)


VAULT_TEMPLATES_DIR = HOM_ROOT / "templates" / "diagrams"

DIAGRAM_PALETTES_JSON = VAULT_TEMPLATES_DIR / "Diagram_Palettes.json"

BLUEPRINTS_DIR = VAULT_TEMPLATES_DIR / "Diagram_Blueprints"

def resolve_active_memory_root(explicit_memory_root: Optional[str] = None) -> Optional[Path]:
    """Resolve optional active <memory_root> so <memory_root>/Templates/ palettes & blueprints are discovered."""
    if explicit_memory_root:
        cand = Path(explicit_memory_root).expanduser().resolve()
        return cand if cand.is_dir() else None
    env_mem = os.environ.get("HOMUNCULUS_MEMORY_ROOT", "").strip()
    if env_mem:
        cand = Path(env_mem).expanduser().resolve()
        if cand.is_dir():
            return cand
    # Check installed runtime config / manifest (`runtime-config.json` / `.homunculus-manifest.json`)
    rt_candidates: List[Path] = []
    inst_env = os.environ.get("HOMUNCULUS_INSTALLED_ROOT", "").strip()
    if inst_env:
        inst_p = Path(inst_env).expanduser()
        rt_candidates.extend([inst_p / "runtime-config.json", inst_p / ".homunculus-manifest.json"])
    rt_candidates.extend([HOM_ROOT / "runtime-config.json", HOM_ROOT / ".homunculus-manifest.json"])
    for cfg_file in rt_candidates:
        if not cfg_file.is_file():
            continue
        try:
            data = json.loads(cfg_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            raw_root = data.get("memory_root")
            if isinstance(raw_root, str) and raw_root.strip():
                cand = Path(raw_root).expanduser().resolve()
                if cand.is_dir():
                    return cand
    try:
        ws = resolve_workspace_config(homunculus_root=HOM_ROOT)
        cfg = ws.get("config") if isinstance(ws, dict) else {}
        raw_cfg = None
        if isinstance(cfg, dict):
            mem_sec = cfg.get("memory")
            if isinstance(mem_sec, dict) and isinstance(mem_sec.get("root"), str):
                raw_cfg = mem_sec["root"].strip()
            elif isinstance(cfg.get("memory_root"), str):
                raw_cfg = cfg["memory_root"].strip()
        if raw_cfg:
            cand = Path(raw_cfg).expanduser()
            if not cand.is_absolute() and ws.get("workspace_root"):
                cand = Path(str(ws["workspace_root"])) / cand
            cand = cand.resolve()
            if cand.is_dir():
                return cand
    except Exception:
        pass
    # Also check sibling ../memory-v2 or ../memory relative to HOM_ROOT if running inside a workstation layout
    for sibling_name in ("memory-v2", "memory"):
        sibling_mem = (HOM_ROOT.parent / sibling_name).resolve()
        if sibling_mem.is_dir():
            return sibling_mem
    return None

PALETTE_BLOCK_RE = re.compile(
    r"```json\s+palette_tokens\s*\n(.*?)\n```", re.DOTALL
)

SPEC_BLOCK_RE = re.compile(
    r"```json\s+diagram_spec\s*\n(.*?)\n```", re.DOTALL
)

DEFAULT_DARK_TOKENS: Dict[str, Any] = {
    "mode": "dark",
    "font_stack": "'Inter', 'Segoe UI', Ubuntu, Arial, sans-serif",
    "mono_stack": "'JetBrains Mono', 'Fira Code', Consolas, monospace",
    "canvas_bg": "#0F141C",
    "container_bg": "#151C28",
    "container_bg_alt": "#18202E",
    "card_bg_primary": "#1D2636",
    "card_bg_secondary": "#232E42",
    "card_bg_recessed": "#111722",
    "banner_grad_start": "#111722",
    "banner_grad_mid": "#1D2636",
    "banner_grad_end": "#0284C7",
    "banner_text": "#F8FAFC",
    "banner_subtext": "#38BDF8",
    "primary_accent": "#38BDF8",
    "secondary_accent": "#A78BFA",
    "tertiary_accent": "#94A3B8",
    "structural_border": "#33435E",
    "text_bright": "#F8FAFC",
    "text_primary": "#E2E8F0",
    "text_muted": "#94A3B8",
    "text_on_accent": "#F8FAFC",
    "status_pass": "#34D399",
    "status_pass_bg": "#192B22",
    "status_warn": "#FBBF24",
    "status_warn_bg": "#2B2414",
    "status_alert": "#F87171",
    "status_alert_bg": "#2D1622",
    "pill_bg": "#111722",
    "pill_border": "#38BDF8",
    "pill_text": "#E2E8F0",
}

DEFAULT_LIGHT_TOKENS: Dict[str, Any] = {
    "mode": "light",
    "font_stack": "'Inter', 'Segoe UI', Ubuntu, Arial, sans-serif",
    "mono_stack": "'JetBrains Mono', 'Fira Code', Consolas, monospace",
    "canvas_bg": "#F8FAFC",
    "container_bg": "#F1F5F9",
    "container_bg_alt": "#E2E8F0",
    "card_bg_primary": "#FFFFFF",
    "card_bg_secondary": "#E2E8F0",
    "card_bg_recessed": "#F8FAFC",
    "banner_grad_start": "#0F172A",
    "banner_grad_mid": "#1E293B",
    "banner_grad_end": "#0284C7",
    "banner_text": "#FFFFFF",
    "banner_subtext": "#38BDF8",
    "primary_accent": "#0284C7",
    "secondary_accent": "#7C3AED",
    "tertiary_accent": "#475569",
    "structural_border": "#CBD5E1",
    "text_bright": "#0F172A",
    "text_primary": "#1E293B",
    "text_muted": "#64748B",
    "text_on_accent": "#FFFFFF",
    "status_pass": "#059669",
    "status_pass_bg": "#EAFAF1",
    "status_warn": "#D97706",
    "status_warn_bg": "#FEF9E7",
    "status_alert": "#DC2626",
    "status_alert_bg": "#FDEDEC",
    "pill_bg": "#FFFFFF",
    "pill_border": "#0284C7",
    "pill_text": "#0F172A",
}

def extract_frontmatter_aliases(md_text: str) -> List[str]:
    aliases: List[str] = []
    fields, _body, _start = parse_frontmatter_full(md_text)
    for k, val_raw in fields.items():
        if k.strip().lower() in ("aliases", "alias", "palette_id", "blueprint_id"):
            val = str(val_raw).strip()
            if val.startswith("[") and val.endswith("]"):
                for item in val[1:-1].split(","):
                    clean = item.strip().strip("\"'")
                    if clean:
                        aliases.append(clean)
            elif val:
                aliases.append(val.strip("\"'"))
    return aliases

def apply_palette_defaults(raw_tokens: Dict[str, Any]) -> Dict[str, Any]:
    mode = str(raw_tokens.get("mode", "dark")).lower()
    if "light" in str(raw_tokens.get("palette_id", "")).lower():
        mode = "light"
    base = dict(DEFAULT_LIGHT_TOKENS if mode == "light" else DEFAULT_DARK_TOKENS)
    base.update(raw_tokens)
    for src_k, dst_k in (
        ("pass_accent", "status_pass"),
        ("warn_accent", "status_warn"),
        ("alert_accent", "status_alert"),
    ):
        if src_k in raw_tokens and dst_k not in raw_tokens:
            base[dst_k] = raw_tokens[src_k]
    return base

def normalize_key(k: str) -> str:
    return k.strip().lower().replace("-", "_")

def discover_palettes(
    palettes_dir: Optional[Path] = None,
    memory_root: Optional[Path] = None,
) -> Dict[str, Dict[str, Any]]:
    default_dark = dict(DEFAULT_DARK_TOKENS)
    default_dark["palette_id"] = "default_dark"
    default_dark["_source_file"] = "<builtin:DEFAULT_DARK_TOKENS>"
    default_light = dict(DEFAULT_LIGHT_TOKENS)
    default_light["palette_id"] = "default_light"
    default_light["_source_file"] = "<builtin:DEFAULT_LIGHT_TOKENS>"
    palettes: Dict[str, Dict[str, Any]] = {
        "default_dark": default_dark,
        "dark": default_dark,
        "default_light": default_light,
        "light": default_light,
    }
    json_palettes_file = (
        palettes_dir.parent / "Diagram_Palettes.json"
        if palettes_dir is not None
        else DIAGRAM_PALETTES_JSON
    )
    if json_palettes_file.is_file():
        try:
            raw_json = json.loads(json_palettes_file.read_text(encoding="utf-8"))
            for p_key, p_tokens in (raw_json.get("palettes") or {}).items():
                if isinstance(p_tokens, dict):
                    merged = apply_palette_defaults(p_tokens)
                    pid = normalize_key(merged.get("palette_id") or p_key)
                    merged["palette_id"] = pid
                    merged["_source_file"] = str(json_palettes_file)
                    palettes[pid] = merged
                    palettes[normalize_key(p_key)] = merged
                    if pid == "default_dark":
                        palettes["dark"] = merged
                    elif pid == "default_light":
                        palettes["light"] = merged
                    elif pid == "gruvbox_dark":
                        palettes["gruvbox"] = merged
                        palettes["gruvbox_local"] = merged
        except json.JSONDecodeError as exc:
            print(f"[WARNING] Invalid JSON in {json_palettes_file}: {exc}", file=sys.stderr)

    search_dirs: List[Path] = [palettes_dir] if palettes_dir is not None else []
    active_mem = (
        resolve_active_memory_root()
        if (memory_root is None and palettes_dir is None)
        else memory_root
    )
    if active_mem is not None and active_mem.is_dir():
        for cand_dir in (
            active_mem / "Templates" / "Color_Palettes",
            active_mem / "Templates",
            active_mem / "templates" / "color_palettes",
            active_mem / "templates",
        ):
            if cand_dir.is_dir() and cand_dir not in search_dirs:
                search_dirs.append(cand_dir)

    for sdir in search_dirs:
        if not sdir.exists():
            continue
        for md_path in sorted(sdir.glob("*.md")):
            content = md_path.read_text(encoding="utf-8")
            match = PALETTE_BLOCK_RE.search(content)
            if match:
                try:
                    raw_data = json.loads(match.group(1))
                    data = apply_palette_defaults(raw_data)
                    pid = normalize_key(data.get("palette_id") or md_path.stem)
                    data["palette_id"] = pid
                    data["_source_file"] = str(md_path)
                    palettes[pid] = data
                    palettes[normalize_key(md_path.stem)] = data
                    for al in extract_frontmatter_aliases(content):
                        palettes[normalize_key(al)] = data
                except json.JSONDecodeError as exc:
                    print(f"[WARNING] Invalid JSON in {md_path}: {exc}", file=sys.stderr)
    return palettes

def discover_blueprints(
    blueprints_dir: Path = BLUEPRINTS_DIR,
    memory_root: Optional[Path] = None,
) -> Dict[str, Dict[str, Any]]:
    blueprints: Dict[str, Dict[str, Any]] = {}
    search_dirs: List[Path] = [blueprints_dir]
    active_mem = (
        resolve_active_memory_root()
        if (memory_root is None and blueprints_dir == BLUEPRINTS_DIR)
        else memory_root
    )
    if active_mem is not None and active_mem.is_dir():
        for cand_dir in (
            active_mem / "Templates" / "Diagram_Blueprints",
            active_mem / "Templates",
            active_mem / "templates" / "diagram_blueprints",
            active_mem / "templates",
        ):
            if cand_dir.is_dir() and cand_dir not in search_dirs:
                search_dirs.append(cand_dir)

    for sdir in search_dirs:
        if not sdir.exists():
            continue
        for md_path in sorted(sdir.glob("*.md")):
            content = md_path.read_text(encoding="utf-8")
            match = SPEC_BLOCK_RE.search(content)
            if match:
                try:
                    data = json.loads(match.group(1))
                    arch = normalize_key(data.get("archetype") or md_path.stem)
                    data["_source_file"] = str(md_path)
                    blueprints[arch] = data
                    blueprints[normalize_key(md_path.stem)] = data
                    for al in extract_frontmatter_aliases(content):
                        blueprints[normalize_key(al)] = data
                except json.JSONDecodeError as exc:
                    print(f"[WARNING] Invalid JSON in {md_path}: {exc}", file=sys.stderr)
    return blueprints

def load_spec(spec_path: Path) -> Dict[str, Any]:
    raw = spec_path.read_text(encoding="utf-8")
    if spec_path.suffix.lower() in (".md", ".markdown"):
        match = SPEC_BLOCK_RE.search(raw)
        if not match:
            raise ValueError(
                f"No ```json diagram_spec block found inside Markdown file: {spec_path}"
            )
        return json.loads(match.group(1))
    return json.loads(raw)
