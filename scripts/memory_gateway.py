#!/usr/bin/env python3
"""
Homunculus Ring-0 Memory Extension Gateway & Multi-Lens Context SDK (`memory_gateway.py`).

Governing Priority Law:
    1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed
Supported Operating Systems:
    Windows, macOS, and Linux (100% Python 3.10+ standard library; zero third-party pip packages).

Provides the official `MEMORY_SDK_V1` syscall boundary between User-Space skills/add-ons
(`Ring 1` & `Ring 2`) and the sealed `Ring 0` Project Memory engine (`sync_memory.py`):
  1. `context-pack` (`get_context_pack`) — Sub-5ms warm multi-lens context assembly across
     `envelope`, `architecture`, `telemetry` (CAD/CFG/BOM/SW/Extensions), `standards`
     (entity- & compartment-filtered), `guardrails` (`TIER0`–`TIER4` + Playbooks + `Principles/`), and `companions`.
  2. `hydrate` (`hydrate_items`) — O(1) coordinate drill-down across `LL-*`, `PB-*`, `ADR-*`, `PRIN-*`,
     `Standard:<stem>[#<slug>]`, `Hub:<section>`, `Hardware:<part_or_cfg>`, `Software:<script>`,
     and `Extension:<addon>`.
  3. Validated Transactional Write Bus — `staging-dir` (`resolve_staging_dir`), `promote-doc`
     (`promote_document` via subprocess `verify_claims.py`), `record-lesson` (`record_lesson` w/ `--archetype`),
     `suggest-principle` (`suggest_principle` mutual promotion gate w/ `[PRINCIPLE_ENTITY_BLEED_BLOCKED]`),
     `reinforce-lesson` (`reinforce_lesson`), `record-playbook` (`record_playbook`),
     `queue-task` (`queue_task`), `upsert-extension-slot` (`upsert_extension_slot`), and
     `upsert-hardware-manifest` (`upsert_hardware_manifest`).

=== DEVELOPER & AI NAVIGATION MAP ===
  Owning Module : Core Framework (`scripts/`)
  Callers       : Ring 1 consumer skills, Ring 2 side-loaded add-ons, `inspect_hardware_ecosystem.py`, `test_v030_memory_platform.py`
  Callees       : `homunculus_paths.py`, `sync_memory.py` (lazy Ring-0 loader), `verify_claims.py` (subprocess promotion gate)
  Contract      : `scripts/script_contracts.json` [`memory_gateway.py`]
  CLI Flags     : --intent, --domain, --files, --lenses, --depth, --scope, --record-telemetry, --items, --no-telemetry, --addon, --no-create, --doc, --target, --sources, --name, --require-depth, --symptom, --root-cause, --guardrail, --trigger, --steps, --verification-gate, --lesson-id, --anchor, --receipt, --subsystem, --must-keep, --retired-bloat, --tier, --archetype, --historical-context, --force-new, --title, --source-lesson-id, --principle-id, --keep-source-active, --retire-source, --reason, --user-confirmed, --playbook-id, --task, --slot, --body, --body-file, --authoritative, --vrf-receipt, --telemetry-sha256, --manifest-file, --allow-uninitialized, --workspace, --homunculus-root, --memory-root, --project, --entity, --json
  Symbol Index  (jump directly via read_file StartLine/EndLine):
    - class MemoryGatewayError (#L94-L100)           | def _validate_safe_identifier (#L103-L120)
    - def _enforce_gateway_kernel_seal (#L123-L142)  | def _load_sync_memory (#L145-L193)
    - def resolve_memory_root (#L196-L248)           | def _infer_active_domains (#L251-L293)
    - def _compartment_allows_source (#L296-L307)    | def _score_fabric_entry (#L310-L337)
    - def _parse_alias_list (#L340-L348)             | def _resolve_Fabric_project (#L351-L484)
    - def get_context_pack (#L487-L848)              | def hydrate_items (#L851-L1102)
    - def _format_context_pack_human (#L1105-L1142)  | def _locate_verify_claims_script (#L1155-L1176)
    - def resolve_staging_dir (#L1179-L1237)         | def _strip_unpromoted_banners (#L1240-L1248)
    - def promote_document (#L1251-L1582)            | def record_lesson (#L1585-L1644)
    - def suggest_principle (#L1647-L1769)           | def reinforce_lesson (#L1772-L1808)
    - def record_playbook (#L1811-L1859)             | def queue_task (#L1862-L1972)
    - def upsert_extension_slot (#L1975-L2098)       | def upsert_quarantine_note (#L2101-L2212)
    - def upsert_hardware_manifest (#L2215-L2283)    | def main (#L2286-L2695)
=== END NAVIGATION MAP ===
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

SCRIPT_DIR = Path(os.path.realpath(__file__)).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import homunculus_paths  # noqa: E402

MEMORY_SDK_VERSION = "MEMORY_SDK_V1"
VALID_DOMAINS = (
    "auto",
    "mechanical",
    "electrical",
    "firmware",
    "cabling",
    "software",
    "docs",
    "voice",
    "governance",
)
VALID_DEPTHS = ("radar", "standard", "deep")
ALL_LENSES = ("envelope", "architecture", "telemetry", "standards", "guardrails", "companions")
COMPARTMENT_RANK: dict[str, int] = {
    "private": 1,
    "engineering": 1,
    "public": 2,
    "org": 2,
    "cleanroom": 3,
    "client": 3,
}
_SYNC_MEMORY_MOD_CACHE: dict[str, Any] = {}
_UNSAFE_PATH_RE = re.compile(r"(?:^|[\\/])\.\.(?:[\\/]|$)|\x00")
_SAFE_IDENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class MemoryGatewayError(RuntimeError):
    """Structured fail-closed error raised or serialized by `memory_gateway.py`."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"[{code}] {detail}")
        self.code = code
        self.detail = detail


def _validate_safe_identifier(value: str, field_name: str, allow_empty: bool = False) -> str:
    """Block path traversal (`..`), NUL bytes, and slash injection in gateway identifiers."""
    cleaned = (value or "").strip()
    if not cleaned:
        if allow_empty:
            return ""
        raise MemoryGatewayError("INVALID_IDENTIFIER", f"`{field_name}` cannot be empty.")
    if _UNSAFE_PATH_RE.search(cleaned) or "/" in cleaned or "\\" in cleaned:
        raise MemoryGatewayError(
            "PATH_TRAVERSAL_BLOCKED",
            f"Unsafe path/traversal token rejected in `{field_name}`: `{cleaned}`.",
        )
    if not _SAFE_IDENT_RE.match(cleaned):
        raise MemoryGatewayError(
            "INVALID_IDENTIFIER",
            f"Invalid characters in `{field_name}`: `{cleaned}` (expected alphanumeric/`._-`).",
        )
    return cleaned


def _enforce_gateway_kernel_seal(homunculus_root: str | Path | None = None) -> None:
    """
    Enforce Ring-0 kernel seal across all gateway CLI subcommands and Python SDK calls
    (<0.1ms warm / <1ms cold; no-op on standalone `--prefer-copy` copies lacking `kernel_seal.json`).
    """
    if not hasattr(homunculus_paths, "enforce_kernel_seal"):
        return
    roots_to_check: list[Path] = []
    self_fw = Path(os.path.realpath(__file__)).resolve().parent.parent
    if (self_fw / "scripts" / "kernel_seal.json").is_file():
        roots_to_check.append(self_fw)
    if homunculus_root is not None:
        explicit_fw = Path(str(homunculus_root).replace("\\", "/")).expanduser().resolve()
        if explicit_fw not in roots_to_check and (explicit_fw / "scripts" / "kernel_seal.json").is_file():
            roots_to_check.append(explicit_fw)
    for cand_fw in roots_to_check:
        try:
            homunculus_paths.enforce_kernel_seal(cand_fw, raise_on_error=True)
        except homunculus_paths.KernelPrivilegeError as exc:
            raise MemoryGatewayError(exc.code, exc.detail) from exc


def _load_sync_memory(homunculus_root: Path | None = None) -> Any:
    """
    Locate and import `sync_memory.py` across both standard repository layouts and
    `--prefer-copy` standalone workspace `.agents/skills/*` installations (`0` ModuleNotFoundError).
    """
    _enforce_gateway_kernel_seal(homunculus_root)
    candidates: list[Path] = []
    if homunculus_root is not None:
        candidates.append(Path(homunculus_root).resolve() / "skills" / "project-memory" / "scripts" / "sync_memory.py")
    # Check co-bundled sibling skill layout: `<skills_dir>/<this_skill>/scripts/memory_gateway.py` -> `<skills_dir>/project-memory/scripts/sync_memory.py`
    raw_self = Path(__file__).resolve()
    candidates.extend([
        raw_self.parent.parent / "skills" / "project-memory" / "scripts" / "sync_memory.py",
        raw_self.parents[2] / "project-memory" / "scripts" / "sync_memory.py" if len(raw_self.parents) >= 3 else raw_self.parent / "sync_memory.py",
        raw_self.parent / "sync_memory.py",
    ])
    try:
        resolved_fw = homunculus_paths.resolve_homunculus_root(str(homunculus_root) if homunculus_root else None)
        candidates.append(resolved_fw / "skills" / "project-memory" / "scripts" / "sync_memory.py")
    except Exception:
        pass

    target_py: Path | None = None
    for cand in candidates:
        if cand.is_file():
            target_py = cand.resolve()
            break
    if target_py is None:
        raise MemoryGatewayError(
            "EXTRACTION_BLOCKED",
            "Could not locate `skills/project-memory/scripts/sync_memory.py` from `memory_gateway.py`.",
        )

    _enforce_gateway_kernel_seal(target_py.parents[3])

    cache_key = str(target_py)
    cached = _SYNC_MEMORY_MOD_CACHE.get(cache_key)
    if cached is not None:
        return cached

    if str(target_py.parent) not in sys.path:
        sys.path.insert(0, str(target_py.parent))
    spec = importlib.util.spec_from_file_location("homunculus_sync_memory_ring0", str(target_py))
    if spec is None or spec.loader is None:
        raise MemoryGatewayError("EXTRACTION_BLOCKED", f"Unable to load module spec for {target_py}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _SYNC_MEMORY_MOD_CACHE[cache_key] = mod
    return mod


def resolve_memory_root(
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> Path:
    """
    Resolve `<memory_root>` in strict precedence order:
      1. Explicit `memory_root` argument
      2. `HOMUNCULUS_MEMORY_ROOT` environment variable
      3. `.homunculus.json` (`memory_dir`) via `homunculus_paths.resolve_workspace_config()`
      4. `<workspace>/memory` or `<homunculus_root.parent>/memory`
    """
    _enforce_gateway_kernel_seal(homunculus_root)
    if memory_root:
        raw_m = str(memory_root).strip().replace("\\", "/")
        if _UNSAFE_PATH_RE.search(raw_m):
            raise MemoryGatewayError("PATH_TRAVERSAL_BLOCKED", f"Unsafe `--memory-root`: `{raw_m}`")
        cand = Path(raw_m).expanduser().resolve()
        if cand.is_dir():
            return cand
        raise MemoryGatewayError("MEMORY_ROOT_NOT_FOUND", f"Explicit memory root does not exist: {cand}")

    env_m = os.environ.get("HOMUNCULUS_MEMORY_ROOT", "").strip()
    if env_m:
        cand_e = Path(env_m.replace("\\", "/")).expanduser().resolve()
        if cand_e.is_dir():
            return cand_e

    ws_arg = str(workspace).replace("\\", "/") if workspace else None
    fw_arg = Path(str(homunculus_root).replace("\\", "/")).expanduser().resolve() if homunculus_root else None
    try:
        cfg = homunculus_paths.resolve_workspace_config(workspace_dir=ws_arg, homunculus_root=fw_arg)
        cfg_mem = str(cfg.get("memory_dir") or "").strip()
        if cfg_mem:
            cand_c = Path(cfg_mem).expanduser().resolve()
            if cand_c.is_dir():
                return cand_c
    except Exception:
        pass

    for fallback_base in (
        Path(ws_arg).expanduser().resolve() if ws_arg else Path.cwd().resolve(),
        homunculus_paths.resolve_homunculus_root(fw_arg).parent,
    ):
        for sub in ("memory", "vault"):
            cand_f = fallback_base / sub
            if (cand_f / "Projects").is_dir() or (cand_f / "Directory").is_dir():
                return cand_f.resolve()

    raise MemoryGatewayError(
        "MEMORY_ROOT_NOT_FOUND",
        "Could not locate an initialized `<memory_root>` (`Projects/` or `Directory/`).",
    )


def _infer_active_domains(
    domain: str,
    intent: str,
    files: list[str],
    project_type: str,
    sm_mod: Any,
) -> list[str]:
    """Infer active engineering domains from explicit `domain`, `intent`, `files`, and `project_type`."""
    dom_norm = (domain or "auto").strip().lower()
    if dom_norm not in VALID_DOMAINS:
        raise MemoryGatewayError("INVALID_DOMAIN", f"Unsupported domain `{domain}` (valid: {VALID_DOMAINS}).")
    domains: list[str] = []
    if dom_norm != "auto":
        domains.append(dom_norm)

    for raw_f in files:
        fl = raw_f.lower().strip()
        bname = os.path.basename(fl)
        if fl.endswith((".step", ".stp", ".stl", ".3mf", ".scad")) or bname == "bom.md":
            domains.append("mechanical")
        if fl.endswith(".cfg"):
            domains.append("firmware")
        if fl.endswith((".kicad_pcb", ".kicad_sch", ".sch")):
            domains.append("electrical")
        if fl.endswith((".py", ".sh", ".ps1", ".ts", ".js", ".rs", ".go", ".c", ".cpp", ".json")):
            domains.append("software")
        if fl.endswith((".md", ".svg", ".png")) or bname in ("readme.md", "assembly_guide.md"):
            domains.append("docs")

    inferred = sm_mod._infer_fabric_domain_tags(" ".join(files), intent or "")
    for tag in inferred:
        if tag != "general" and tag not in domains:
            domains.append(tag)

    ptype_low = (project_type or "").lower()
    if not domains:
        if ptype_low == "hardware":
            domains.extend(["mechanical", "firmware", "docs"])
        elif ptype_low == "hybrid":
            domains.extend(["mechanical", "software", "docs"])
        else:
            domains.extend(["software", "docs"])
    return list(dict.fromkeys(domains))


def _compartment_allows_source(target_compartment: str, source_compartment: str) -> bool:
    """
    Enforce Compartment Isolation (`Pillar #3 Data Safety`):
      - A `public` (`2`) or `cleanroom` (`3`) project must NEVER ingest `private` (`1`) standards/notes.
      - `private` (`1`) projects can read `private` (`1`) and `public` (`2`) standards, while `cleanroom` (`3`)
        reads `cleanroom` or `public` shared engineering standards (`Fasteners_and_Inserts`, etc.) but never `private`.
    """
    t_rank = COMPARTMENT_RANK.get((target_compartment or "private").strip().lower(), 1)
    s_rank = COMPARTMENT_RANK.get((source_compartment or "public").strip().lower(), 2)
    if t_rank >= 2 and s_rank == 1:
        return False
    return True


def _score_fabric_entry(
    q_tf: dict[str, int],
    file_stems_low: set[str],
    active_domains: set[str],
    entry_tf: dict[str, int],
    entry_ident: str = "",
    entry_domains: list[str] | None = None,
    pinned_boost: float = 0.0,
) -> float:
    """Fast deterministic relevance scorer for Context Fabric telemetry rows, hub sections, and standards."""
    score = pinned_boost
    ident_low = (entry_ident or "").lower()
    if ident_low and file_stems_low:
        for fs in file_stems_low:
            if fs and (fs == ident_low or fs in ident_low):
                score += 4.0
    if entry_domains and active_domains:
        overlap_d = active_domains.intersection(entry_domains)
        if overlap_d:
            score += 1.25 * len(overlap_d)
    if q_tf and entry_tf:
        dl = sum(entry_tf.values()) or 1
        norm = 1.0 + 0.35 * (dl / 40.0)
        for q_tok, q_cnt in q_tf.items():
            tf = entry_tf.get(q_tok, 0)
            if tf > 0:
                score += (1.8 * tf / (tf + norm)) * min(2, q_cnt)
    return round(score, 4)


def _parse_alias_list(raw_aliases: Any) -> list[str]:
    if isinstance(raw_aliases, list):
        return [str(x).strip() for x in raw_aliases if str(x).strip()]
    s = str(raw_aliases or "").strip()
    if not s:
        return []
    if s.startswith("[") and s.endswith("]"):
        s = s[1:-1]
    return [tok.strip().strip("'\"") for tok in s.split(",") if tok.strip().strip("'\"")]


def _resolve_Fabric_project(
    sm_mod: Any,
    mem_root: Path,
    project: str,
    entity_expect: str = "",
) -> tuple[str, str, dict[str, Any]]:
    """
    Resolve `(canonical_project, entity, fabric_dict)` using deterministic `D7-A` ranking
    (`exact stem` > `aliases:` > `unique >=5-char leading segment`), `AMBIGUOUS_PROJECT_CANDIDATES` /
    `AMBIGUOUS_ENTITY` fail-closed halts, and `CROSS_ENTITY_CONTAMINATION` isolation.
    """
    proj_clean = (project or "").strip()
    projects_dir = mem_root / "Projects"
    catalog: list[dict[str, Any]] = []
    known_entities: set[str] = set()
    if projects_dir.is_dir():
        for pdir in sorted(projects_dir.iterdir()):
            if not pdir.is_dir():
                continue
            hub_f = pdir / f"{pdir.name}.md"
            if not hub_f.is_file():
                continue
            _ht, _hl, hsha, hfm = sm_mod._get_cached_file_snapshot(hub_f)
            if not hsha:
                continue
            ent_c = str(hfm.get("entity", "Default_Entity")).strip() or "Default_Entity"
            known_entities.add(ent_c)
            catalog.append(
                {
                    "stem": pdir.name,
                    "hub": hub_f,
                    "fm": hfm,
                    "entity": ent_c,
                    "project_field": str(hfm.get("project", pdir.name)).strip(),
                    "aliases": _parse_alias_list(hfm.get("aliases", "")),
                }
            )

    if proj_clean and proj_clean.lower() != "general":
        if _UNSAFE_PATH_RE.search(proj_clean):
            raise MemoryGatewayError("PATH_TRAVERSAL_BLOCKED", f"Unsafe project reference: `{proj_clean}`")
        cand_repo_p = Path(proj_clean.replace("\\", "/")).expanduser()
        if "/" in proj_clean or "\\" in proj_clean:
            if not cand_repo_p.is_dir():
                raise MemoryGatewayError("PATH_TRAVERSAL_BLOCKED", f"Project identifier cannot contain path separators: `{proj_clean}`")
            hub_path, _rdir, fm = sm_mod._resolve_project_repo(mem_root, cand_repo_p.name, cand_repo_p.resolve())
            canonical_proj = hub_path.stem
            actual_ent = str(fm.get("entity", "Default_Entity")).strip() or "Default_Entity"
        else:
            _validate_safe_identifier(proj_clean, "project")
            q_low = proj_clean.lower()
            exact_hits = [
                c for c in catalog
                if c["stem"].lower() == q_low or c["project_field"].lower() == q_low
            ]
            alias_hits = [
                c for c in catalog
                if any(a.lower() == q_low for a in c["aliases"])
            ]
            lead_hits: list[dict[str, Any]] = []
            weak_hits: list[dict[str, Any]] = []
            for c in catalog:
                segs = [seg.lower() for seg in re.split(r"[_\s-]+", c["stem"]) if seg]
                if segs and segs[0] == q_low and len(q_low) >= 5:
                    lead_hits.append(c)
                elif q_low in segs or q_low in c["stem"].lower():
                    weak_hits.append(c)

            chosen_tier = exact_hits or alias_hits
            if not chosen_tier and lead_hits:
                lead_ents = {c["entity"].lower() for c in lead_hits}
                if len(lead_hits) == 1 and len(lead_ents) == 1:
                    chosen_tier = lead_hits
                else:
                    cands_str = ", ".join(f"{c['entity']}/{c['stem']}" for c in lead_hits)
                    raise MemoryGatewayError(
                        "AMBIGUOUS_PROJECT_CANDIDATES",
                        f"Leading token `{proj_clean}` matches multiple projects/entities ({cands_str}); clarify exact project stem.",
                    )

            if len(chosen_tier) > 1:
                cands_str = ", ".join(f"{c['entity']}/{c['stem']}" for c in chosen_tier)
                raise MemoryGatewayError(
                    "AMBIGUOUS_PROJECT_CANDIDATES",
                    f"Project identifier `{proj_clean}` is ambiguous across ({cands_str}); pass `--entity` and exact stem.",
                )
            if not chosen_tier:
                if weak_hits:
                    cands_str = ", ".join(f"{c['entity']}/{c['stem']}" for c in weak_hits)
                    raise MemoryGatewayError(
                        "AMBIGUOUS_PROJECT_CANDIDATES",
                        f"Partial/trailing token `{proj_clean}` cannot auto-bind under Ask-Before-Heuristics (`D7-A`); candidates: {cands_str}.",
                    )
                raise MemoryGatewayError("PROJECT_NOT_FOUND", f"Project hub dossier not found for `{proj_clean}` in `{mem_root}`.")

            canonical_proj = chosen_tier[0]["stem"]
            actual_ent = chosen_tier[0]["entity"]

        if entity_expect.strip() and entity_expect.strip().lower() != actual_ent.lower():
            raise MemoryGatewayError(
                "CROSS_ENTITY_CONTAMINATION",
                f"Caller requested entity `{entity_expect}` but project `{canonical_proj}` belongs to entity `{actual_ent}`.",
            )
        fabric = sm_mod.load_entity_context_fabric(mem_root, actual_ent)
        return canonical_proj, actual_ent, fabric

    # General (project-less) entity context query (R0-TM-01 + R0-TM-09)
    if entity_expect.strip():
        ent_use = _validate_safe_identifier(entity_expect, "entity")
        fabric = sm_mod.load_entity_context_fabric(mem_root, ent_use)
        return "", ent_use, fabric

    dir_root = mem_root / "Directory"
    if dir_root.is_dir():
        for idx_f in sorted(dir_root.glob("*_memory_index.json")):
            try:
                ent_idx = str(json.loads(idx_f.read_text(encoding="utf-8")).get("entity") or "").strip()
                if ent_idx:
                    known_entities.add(ent_idx)
            except Exception:
                pass

    if len(known_entities) > 1:
        raise MemoryGatewayError(
            "AMBIGUOUS_ENTITY",
            f"General query without `--entity` is ambiguous across multiple entities {sorted(known_entities)}; specify `--entity`.",
        )
    if len(known_entities) == 1:
        ent_only = next(iter(known_entities))
        fabric = sm_mod.load_entity_context_fabric(mem_root, ent_only)
        return "", ent_only, fabric

    fabric = sm_mod.load_entity_context_fabric(mem_root, "Default_Entity")
    return "", "Default_Entity", fabric


def get_context_pack(
    project: str = "",
    *,
    intent: str = "",
    domain: str = "auto",
    files: list[str] | None = None,
    lenses: str | list[str] = "auto",
    depth: str = "standard",
    scope: str = "",
    entity: str = "",
    record_telemetry: bool = False,
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """
    `MEMORY_SDK_V1` Multi-Lens Proactive Context Engine (`context-pack`):
    Speed-First Inside the Verified Boundary (`D6` / `R0-TM-10`): skips redundant read-time claim re-verification
    while enforcing mandatory `Quarantine/`, `SESSION-HANDOFF`, `authoritative: false`, `entity:`, and `compartment:`
    filters in `< 5 ms` warm in-process across:
      1. `envelope`     — Project identity, entity, compartment, repo HEAD/stage, active tasks, & `authoritative_sources`
      2. `architecture` — Verified Hub specs/concept/hazards + separated `[QUARANTINED]` `[TBD]`/handoff awareness
      3. `telemetry`    — Matched CAD envelopes/volumes, `.cfg` pinouts, clean BOM rows, CLI/symbol/schema rows, & `Extensions/`
      4. `standards`    — Entity- & compartment-filtered `Standards_and_Specs/*.md` sections + `Decision_Profile.md`
      5. `guardrails`   — `TIER0` laws, `SUBSYSTEM-INVARIANTS`, and `LL-*` / `PB-*` recall capsules/hydrations
      6. `companions`   — Same-entity companion projects linked from `<Project>.md`
    """
    depth_norm = (depth or "standard").strip().lower()
    if depth_norm not in VALID_DEPTHS:
        raise MemoryGatewayError("INVALID_DEPTH", f"Unsupported `--depth {depth}` (valid: {VALID_DEPTHS}).")

    mem_root = resolve_memory_root(memory_root=memory_root, workspace=workspace, homunculus_root=homunculus_root)
    fw_path = Path(homunculus_root).resolve() if homunculus_root else None
    sm = _load_sync_memory(fw_path)

    clean_files = [f.strip().replace("\\", "/") for f in (files or []) if f and f.strip()]
    for cf in clean_files:
        if "\x00" in cf:
            raise MemoryGatewayError("PATH_TRAVERSAL_BLOCKED", "NUL byte in `--files` entry.")

    canonical_proj, resolved_ent, fabric = _resolve_Fabric_project(sm, mem_root, project, entity_expect=entity)
    proj_fab = fabric.get("projects", {}).get(canonical_proj, {}) if canonical_proj else {}
    env_raw = dict(proj_fab.get("envelope", {}))
    target_comp = str(env_raw.get("compartment", "public" if not canonical_proj else "private"))
    proj_type = str(env_raw.get("project_type", "software"))

    active_domains = _infer_active_domains(domain, intent, clean_files, proj_type, sm)
    active_dom_set = set(active_domains)
    q_tf = sm._tokenize_for_bm25(f"{intent} {' '.join(os.path.basename(x) for x in clean_files)}")
    file_stems_low = {Path(os.path.basename(x)).stem.lower() for x in clean_files if x}
    file_stems_low |= {os.path.basename(x).lower() for x in clean_files if x}

    if isinstance(lenses, str):
        raw_lenses = [x.strip().lower() for x in lenses.split(",") if x.strip()]
    else:
        raw_lenses = [str(x).strip().lower() for x in lenses if str(x).strip()]
    if not raw_lenses or raw_lenses == ["auto"]:
        if canonical_proj:
            selected_lenses = list(ALL_LENSES)
        else:
            selected_lenses = ["envelope", "standards"]
    else:
        invalid_l = [x for x in raw_lenses if x not in ALL_LENSES]
        if invalid_l:
            raise MemoryGatewayError("INVALID_LENS", f"Unknown lens(es): {invalid_l} (valid: {ALL_LENSES} or 'auto').")
        selected_lenses = list(dict.fromkeys(["envelope", *raw_lenses]))

    row_cap = 3 if depth_norm == "radar" else (6 if depth_norm == "standard" else 12)
    std_cap = 3 if depth_norm == "radar" else (5 if depth_norm == "standard" else 9)

    # 1. Envelope Lens (Always Included)
    auth_rel_list = list(env_raw.get("authoritative_sources", []))
    if not canonical_proj:
        # In general entity mode, include authoritative compartment-safe standards
        for st_entry in fabric.get("standards", []):
            if st_entry.get("authoritative") and _compartment_allows_source(target_comp, str(st_entry.get("compartment", "public"))):
                if st_entry["file"] not in auth_rel_list:
                    auth_rel_list.append(st_entry["file"])
    mem_root_str = os.fspath(mem_root)
    auth_abs_list = [os.path.normpath(os.path.join(mem_root_str, rel_s)) for rel_s in auth_rel_list]
    quar_rel = f"Projects/{canonical_proj}/Quarantine" if canonical_proj else ""
    quar_abs = os.path.normpath(os.path.join(mem_root_str, quar_rel)) if quar_rel else ""

    pack: dict[str, Any] = {
        "status": "PASS",
        "sdk_version": MEMORY_SDK_VERSION,
        "memory_root": str(mem_root),
        "project": canonical_proj or "general",
        "entity": resolved_ent,
        "compartment": target_comp,
        "depth": depth_norm,
        "active_domains": active_domains,
        "lenses_loaded": selected_lenses,
        "fabric_digest": fabric.get("fabric_digest", ""),
        "envelope": {
            "project": canonical_proj or "general",
            "entity": resolved_ent,
            "compartment": target_comp,
            "project_type": proj_type if canonical_proj else "general",
            "mounted_repo": env_raw.get("mounted_repo", ""),
            "repo_stage": env_raw.get("repo_stage", "GENERAL"),
            "repo_head_sha": env_raw.get("repo_head_sha", "UNTRACKED"),
            "checkpoint_worktree": env_raw.get("checkpoint_worktree", "clean"),
            "active_tasks": list(proj_fab.get("active_tasks", []))[: (4 if depth_norm == "radar" else 10)],
            "standards_applied": list(env_raw.get("standards_applied", [])),
            "authoritative_sources_rel": auth_rel_list,
            "authoritative_sources": auth_abs_list,
            "quarantine_rel": quar_rel,
            "quarantine_dir": quar_abs,
            "principles_available": len(fabric.get("principles", [])),
        },
    }

    # 2. Architecture Lens (Verified Hub Sections vs. Separated Quarantined Awareness)
    if "architecture" in selected_lenses and canonical_proj:
        verified_secs: list[dict[str, Any]] = []
        quarantined_awareness: list[dict[str, Any]] = []
        for hsec in proj_fab.get("hub_sections", []):
            if hsec.get("section_key") == "navigation" and depth_norm == "radar":
                continue
            sc = _score_fabric_entry(
                q_tf,
                file_stems_low,
                active_dom_set,
                hsec.get("bm25_tf", {}),
                entry_ident=hsec.get("section_key", ""),
                pinned_boost=1.0 if hsec.get("section_key") in ("concept", "specs", "hazards") else 0.2,
            )
            entry_out = {
                "id": hsec["id"],
                "section_key": hsec["section_key"],
                "heading": hsec["heading"],
                "anchor": f"{hsec['file']}{hsec['line_range']}",
                "quarantined": bool(hsec.get("quarantined")),
                "relevance": sc,
                "summary": hsec["summary"] if depth_norm != "radar" else sm._truncate_markdown_safe(hsec["summary"], 220),
            }
            if depth_norm == "deep" and not hsec.get("quarantined"):
                _nt, h_lines, _hs, _hf = sm._get_cached_file_snapshot(mem_root / hsec["file"])
                raw_slice = "\n".join(h_lines[hsec["start_line"] - 1 : hsec["end_line"]])
                raw_slice = re.sub(r"<!-- AUTO-TREE:START -->[\s\S]*?<!-- AUTO-TREE:END -->", "[AUTO-TREE omitted]", raw_slice)
                entry_out["hydrated_markdown"] = sm._truncate_markdown_safe(raw_slice.strip(), 1400)
            if hsec.get("quarantined"):
                entry_out["epistemic_warning"] = "[QUARANTINED — DO NOT CITE AS FACT]"
                quarantined_awareness.append(entry_out)
            else:
                verified_secs.append(entry_out)
        verified_secs.sort(key=lambda x: x["relevance"], reverse=True)
        pack["architecture"] = {
            "verified_sections": verified_secs[:row_cap],
            "quarantined_awareness": quarantined_awareness,
        }

    # 3. Telemetry Lens (Hardware CAD/CFG/BOM + Software Modules/Schemas + Project Extensions)
    if "telemetry" in selected_lenses and canonical_proj:
        hw_fab = proj_fab.get("hardware_telemetry", {})
        sw_fab = proj_fab.get("software_telemetry", {})
        ext_fab = proj_fab.get("extensions", [])

        cad_scored: list[dict[str, Any]] = []
        cfg_scored: list[dict[str, Any]] = []
        bom_scored: list[dict[str, Any]] = []
        if hw_fab.get("present"):
            for r in hw_fab.get("cad_rows", []):
                sc = _score_fabric_entry(q_tf, file_stems_low, active_dom_set, r.get("bm25_tf", {}), r.get("part_file", ""), ["mechanical"])
                cad_scored.append({k: v for k, v in r.items() if k != "bm25_tf"} | {"relevance": sc})
            cad_scored.sort(key=lambda x: x["relevance"], reverse=True)

            for r in hw_fab.get("cfg_rows", []):
                sc = _score_fabric_entry(q_tf, file_stems_low, active_dom_set, r.get("bm25_tf", {}), r.get("config_file", ""), ["firmware", "electrical"])
                cfg_scored.append({k: v for k, v in r.items() if k != "bm25_tf"} | {"relevance": sc})
            cfg_scored.sort(key=lambda x: x["relevance"], reverse=True)

            for r in hw_fab.get("bom_rows", []):
                sc = _score_fabric_entry(q_tf, file_stems_low, active_dom_set, r.get("bm25_tf", {}), "", ["mechanical", "electrical"])
                bom_scored.append({k: v for k, v in r.items() if k != "bm25_tf"} | {"relevance": sc})
            bom_scored.sort(key=lambda x: x["relevance"], reverse=True)

        mod_scored: list[dict[str, Any]] = []
        sch_scored: list[dict[str, Any]] = []
        if sw_fab.get("present"):
            for r in sw_fab.get("module_rows", []):
                sc = _score_fabric_entry(q_tf, file_stems_low, active_dom_set, r.get("bm25_tf", {}), r.get("basename", ""), ["software"])
                mod_scored.append({k: v for k, v in r.items() if k != "bm25_tf"} | {"relevance": sc})
            mod_scored.sort(key=lambda x: x["relevance"], reverse=True)

            for r in sw_fab.get("schema_rows", []):
                sc = _score_fabric_entry(q_tf, file_stems_low, active_dom_set, r.get("bm25_tf", {}), r.get("schema_path", ""), ["software"])
                sch_scored.append({k: v for k, v in r.items() if k != "bm25_tf"} | {"relevance": sc})
            sch_scored.sort(key=lambda x: x["relevance"], reverse=True)

        ext_scored: list[dict[str, Any]] = []
        withheld_private_exts: list[str] = []
        for ex in ext_fab:
            if not _compartment_allows_source(target_comp, str(ex.get("compartment", target_comp))):
                withheld_private_exts.append(ex["file"])
                continue
            sc = _score_fabric_entry(
                q_tf,
                file_stems_low,
                active_dom_set,
                ex.get("bm25_tf", {}),
                ex.get("addon_id", ""),
                ex.get("domain_tags", []),
                pinned_boost=0.5,
            )
            ext_scored.append({k: v for k, v in ex.items() if k != "bm25_tf"} | {"relevance": sc})
        ext_scored.sort(key=lambda x: x["relevance"], reverse=True)

        pack["telemetry"] = {
            "hardware": {
                "present": bool(hw_fab.get("present")),
                "source_file": hw_fab.get("source_file", ""),
                "parity_status": hw_fab.get("parity_status", ""),
                "counts": {
                    "step": int(hw_fab.get("step_count", 0) or 0),
                    "stl": int(hw_fab.get("stl_count", 0) or 0),
                    "firmware": int(hw_fab.get("firmware_count", 0) or 0),
                    "bom_rows": len(bom_scored),
                },
                "top_cad_parts": cad_scored[:row_cap],
                "top_firmware_configs": cfg_scored[: max(2, row_cap // 2)],
                "top_bom_rows": bom_scored[:row_cap],
            },
            "software": {
                "present": bool(sw_fab.get("present")),
                "source_file": sw_fab.get("source_file", ""),
                "total_modules": len(mod_scored),
                "top_modules": mod_scored[:row_cap],
                "top_schemas": sch_scored[: max(2, row_cap // 2)],
            },
            "extensions": ext_scored[:row_cap],
            "withheld_private_extensions": withheld_private_exts,
        }

    # 4. Standards & Profile Lens (Entity- & Compartment-Filtered)
    if "standards" in selected_lenses:
        applied_set = set(env_raw.get("standards_applied", []))
        stds_scored: list[dict[str, Any]] = []
        withheld_private_stds: list[str] = []
        for st_item in fabric.get("standards", []):
            if not _compartment_allows_source(target_comp, str(st_item.get("compartment", "public"))):
                if st_item["file"] not in withheld_private_stds:
                    withheld_private_stds.append(st_item["file"])
                continue
            pin_b = 1.5 if st_item["file"] in applied_set else 0.0
            sc = _score_fabric_entry(
                q_tf,
                file_stems_low,
                active_dom_set,
                st_item.get("bm25_tf", {}),
                st_item.get("stem", ""),
                st_item.get("domain_tags", []),
                pinned_boost=pin_b,
            )
            st_out = {k: v for k, v in st_item.items() if k != "bm25_tf"} | {
                "anchor": f"{st_item['file']}{st_item['line_range']}",
                "relevance": sc,
            }
            stds_scored.append(st_out)
        stds_scored.sort(key=lambda x: x["relevance"], reverse=True)
        chosen_stds = stds_scored[:std_cap]
        if depth_norm == "deep":
            for cs in chosen_stds[:3]:
                _stx, s_lines, _ss, _sf = sm._get_cached_file_snapshot(mem_root / cs["file"])
                cs["hydrated_markdown"] = sm._truncate_markdown_safe(
                    "\n".join(s_lines[cs["start_line"] - 1 : cs["end_line"]]).strip(),
                    1400,
                )
        pack["standards"] = {
            "matched_sections": chosen_stds,
            "withheld_for_compartment_safety": withheld_private_stds,
        }

    # 5. Guardrails, Procedural Playbooks & Cross-Cutting Principles Lens (`TIER0`..`TIER4` + `PB-xxx` + `PRIN-xxx`)
    if "guardrails" in selected_lenses and canonical_proj:
        eff_query = (intent or "").strip() or f"{canonical_proj} {' '.join(active_domains)}"
        eff_topk = 3 if depth_norm == "radar" else (None if depth_norm == "standard" else 6)
        recall_res = sm.recall_project_memory(
            mem_root,
            canonical_proj,
            query=eff_query,
            target_files=clean_files or None,
            top_k=eff_topk,
            scope=scope,
        )
        top_matches_out: list[dict[str, Any]] = []
        for tm in recall_res.get("top_matches", []):
            tm_id_u = str(tm.get("id", "")).upper()
            is_pb = tm_id_u.startswith("PB-")
            is_prin = bool(tm.get("is_principle")) or tm_id_u.startswith("PRIN-")
            tm_entry: dict[str, Any] = {
                "id": tm["id"],
                "kind": "principle" if is_prin else ("playbook" if is_pb else "lesson"),
                "archetype": tm.get("archetype", "trap"),
                "tier": tm["tier"],
                "project": tm.get("project", canonical_proj),
                "is_sibling": bool(tm.get("is_sibling")),
                "is_principle": is_prin,
                "score": tm["score"],
                "r_base": tm["r_base"],
                "anchor": tm["location"],
                "capsule_1line": tm["capsule_1line"],
                "epistemic_tag": "[GUARDRAIL CONTEXT ONLY — verify quantitative specs in authoritative_sources]",
            }
            if depth_norm == "deep" and tm["tier"] != "TIER5":
                hyd_l = sm.query_lesson_by_id(mem_root, canonical_proj, tm["id"], record_telemetry=record_telemetry)
                if hyd_l.get("status") == "PASS":
                    tm_entry["hydrated_markdown"] = sm._truncate_markdown_safe(hyd_l["content"], 1350)
            top_matches_out.append(tm_entry)

        pack["guardrails"] = {
            "ledger_memory_line": recall_res.get("ledger_memory_line", ""),
            "principles_available": len(fabric.get("principles", [])),
            "tier0_pinned_active": recall_res.get("tier0_active_matches", []),
            "tier0_unmatched_ids": recall_res.get("tier0_unmatched_ids", []),
            "tier1_invariants": recall_res.get("matched_invariants", []),
            "matches": top_matches_out,
            "suppressed_tier5_ids": recall_res.get("suppressed_tier5_ids", []),
            "scope_suppressed_count": recall_res.get("scope_suppressed_count", 0),
            "scope_suppressed_ids": recall_res.get("scope_suppressed_ids", []),
            "decision_packet": recall_res.get("content", "") if depth_norm != "radar" else "",
        }
    elif "guardrails" in selected_lenses and not canonical_proj:
        prin_matches_gen: list[dict[str, Any]] = []
        for pe in fabric.get("principles", [])[: (3 if depth_norm == "radar" else 6)]:
            prin_matches_gen.append({
                "id": pe["id"],
                "kind": "principle",
                "archetype": pe.get("archetype", "trap"),
                "tier": pe["tier"],
                "project": "Principles",
                "is_sibling": False,
                "is_principle": True,
                "anchor": f"{pe['file']}{pe['line_range']}",
                "capsule_1line": f"[PRINCIPLE] {pe['capsule_1line']}",
                "epistemic_tag": "[GUARDRAIL CONTEXT ONLY — verify quantitative specs in authoritative_sources]",
            })
        pack["guardrails"] = {
            "principles_available": len(fabric.get("principles", [])),
            "matches": prin_matches_gen,
        }

    # 6. Companion Projects Lens (Same-Entity Ecosystem Topology)
    if "companions" in selected_lenses and canonical_proj:
        comp_out: list[dict[str, Any]] = []
        all_projs_fab = fabric.get("projects", {})
        for c_edge in env_raw.get("companion_projects", []):
            cp_name = c_edge["project"]
            cp_fab = all_projs_fab.get(cp_name, {})
            cp_env = cp_fab.get("envelope", {})
            if cp_env and cp_env.get("entity", "").lower() == resolved_ent.lower():
                comp_out.append({
                    "project": cp_name,
                    "hub": c_edge["hub"],
                    "project_type": cp_env.get("project_type", ""),
                    "compartment": cp_env.get("compartment", ""),
                    "repo_head_sha": cp_env.get("repo_head_sha", ""),
                })
        pack["companions"] = comp_out

    return pack


def hydrate_items(
    items: list[str],
    *,
    project: str = "",
    entity: str = "",
    record_telemetry: bool = True,
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """
    O(1) Coordinate Deep Hydrator (`hydrate`):
    Expands exact slices in `< 2 ms` across:
      - `LL-xxx` / `PB-xxx` / `ADR-xxx` (via `sync_memory.query_lesson_by_id` O(1) index spans)
      - `Standard:<stem>` or `Standard:<stem>#<slug>` (entity- & compartment-checked)
      - `Hub:<section_key>`
      - `Hardware:<part_or_cfg>`
      - `Software:<script_or_schema>`
      - `Extension:<addon_or_stem>`
    """
    if not items:
        raise MemoryGatewayError("EMPTY_HYDRATE_REQUEST", "Provide at least one item coordinate to `hydrate`.")

    mem_root = resolve_memory_root(memory_root=memory_root, workspace=workspace, homunculus_root=homunculus_root)
    fw_path = Path(homunculus_root).resolve() if homunculus_root else None
    sm = _load_sync_memory(fw_path)
    canonical_proj, resolved_ent, fabric = _resolve_Fabric_project(sm, mem_root, project, entity_expect=entity)
    proj_fab = fabric.get("projects", {}).get(canonical_proj, {}) if canonical_proj else {}
    target_comp = str(
        proj_fab.get("envelope", {}).get("compartment", "public" if not canonical_proj else "private")
    )

    results: list[dict[str, Any]] = []
    for raw_item in items:
        token = (raw_item or "").strip()
        if not token:
            continue
        if _UNSAFE_PATH_RE.search(token):
            raise MemoryGatewayError("PATH_TRAVERSAL_BLOCKED", f"Unsafe hydrate coordinate: `{token}`")

        low_tok = token.lower()
        # 1. Lesson / Playbook / ADR / Cross-Cutting Principle ID (`LL-*`, `PB-*`, `ADR-*`, `PRIN-*`)
        if re.match(r"^(?:ll|pb|adr|prin)-[a-z0-9_-]+$", low_tok):
            is_prin_tok = low_tok.startswith("prin-")
            if not canonical_proj and not is_prin_tok:
                results.append({"id": token, "status": "FAIL", "code": "PROJECT_REQUIRED", "detail": "Lesson/Playbook hydration requires `--project`."})
                continue
            l_res = sm.query_lesson_by_id(mem_root, canonical_proj or "Principles", token, record_telemetry=record_telemetry)
            if l_res.get("status") != "PASS":
                results.append({"id": token, "status": "FAIL", "code": "NOT_FOUND", "detail": l_res.get("header", "")})
            else:
                lid_u = l_res["lesson_id"].upper()
                kind_str = "principle" if lid_u.startswith("PRIN-") else ("playbook" if lid_u.startswith("PB-") else "lesson")
                results.append({
                    "id": l_res["lesson_id"],
                    "kind": kind_str,
                    "archetype": l_res.get("archetype", "trap"),
                    "status": "PASS",
                    "hydration_mode": l_res.get("hydration_mode", "o1_index_span"),
                    "anchor": l_res["source_anchor"],
                    "tier": l_res["tier"],
                    "authoritative": False,
                    "content": l_res["content"],
                })
            continue

        # 2. Standard:<stem>[#<slug>]
        if low_tok.startswith("standard:"):
            rest = token.split(":", 1)[1].strip()
            stem_q, slug_q = (rest.split("#", 1) + [""])[:2]
            stem_low = stem_q.strip().lower()
            slug_low = slug_q.strip().lower()

            # Check if blocked by private compartment or cross-entity standard on disk
            std_disk = mem_root / "Standards_and_Specs" / f"{stem_q.strip()}.md"
            if stem_low == "decision_profile":
                std_disk = mem_root / "Profile" / "Decision_Profile.md"
            if std_disk.is_file():
                _stx, _sln, _ssha, sfm_chk = sm._get_cached_file_snapshot(std_disk)
                s_ent_chk = str(sfm_chk.get("entity", "shared")).strip() or "shared"
                s_comp_chk = str(sfm_chk.get("compartment", "public")).strip() or "public"
                if s_ent_chk.lower() not in ("shared", resolved_ent.lower()):
                    raise MemoryGatewayError(
                        "CROSS_ENTITY_CONTAMINATION",
                        f"Standard `{stem_q}` belongs to entity `{s_ent_chk}` (active entity: `{resolved_ent}`).",
                    )
                if not _compartment_allows_source(target_comp, s_comp_chk):
                    raise MemoryGatewayError(
                        "COMPARTMENT_ELEVATION_BLOCKED",
                        f"Standard `{stem_q}` has compartment `{s_comp_chk}` and cannot be hydrated into `{target_comp}` context.",
                    )

            matched_stds = [
                s for s in fabric.get("standards", [])
                if s["stem"].lower() == stem_low
                and (not slug_low or s["id"].lower().endswith(f"#{slug_low}") or slug_low in s["section_heading"].lower())
            ]
            if not matched_stds:
                results.append({"id": token, "status": "FAIL", "code": "NOT_FOUND", "detail": f"No standard matching `{token}`."})
                continue
            slices: list[str] = []
            first_s = matched_stds[0]
            for ms in matched_stds:
                if not _compartment_allows_source(target_comp, str(ms.get("compartment", "public"))):
                    raise MemoryGatewayError(
                        "COMPARTMENT_ELEVATION_BLOCKED",
                        f"Standard `{ms['id']}` (`{ms.get('compartment')}`) blocked for `{target_comp}` context.",
                    )
                _nt, s_lines, _sh, _sf = sm._get_cached_file_snapshot(mem_root / ms["file"])
                slices.append("\n".join(s_lines[ms["start_line"] - 1 : ms["end_line"]]))
            results.append({
                "id": first_s["id"] if len(matched_stds) == 1 else f"Standard:{first_s['stem']}",
                "kind": "standard",
                "status": "PASS",
                "hydration_mode": "o1_fabric_span",
                "anchor": f"{first_s['file']}{first_s['line_range']}",
                "authoritative": bool(first_s.get("authoritative", True)),
                "content": "\n\n".join(slices),
            })
            continue

        # Remaining coordinates require an active project
        if not canonical_proj:
            results.append({"id": token, "status": "FAIL", "code": "PROJECT_REQUIRED", "detail": f"`{token}` requires `--project`."})
            continue

        # 3. Hub:<section_key>
        if low_tok.startswith("hub:"):
            sec_q = token.split(":", 1)[1].strip().lower()
            matched_h = [
                h for h in proj_fab.get("hub_sections", [])
                if h["section_key"].lower() == sec_q or sec_q in h["heading"].lower()
            ]
            if not matched_h:
                results.append({"id": token, "status": "FAIL", "code": "NOT_FOUND", "detail": f"No Hub section `{sec_q}` in `{canonical_proj}`."})
                continue
            hs = matched_h[0]
            _nt, h_lines, _hh, _hfm = sm._get_cached_file_snapshot(mem_root / hs["file"])
            body_h = "\n".join(h_lines[hs["start_line"] - 1 : hs["end_line"]])
            if hs.get("quarantined"):
                body_h = "[QUARANTINED — DO NOT CITE AS FACT]\n" + body_h
            results.append({
                "id": hs["id"],
                "kind": "hub_section",
                "status": "PASS",
                "hydration_mode": "o1_fabric_span",
                "anchor": f"{hs['file']}{hs['line_range']}",
                "authoritative": not bool(hs.get("quarantined")),
                "content": body_h,
            })
            continue

        # 4. Hardware:<part_or_cfg>
        if low_tok.startswith("hardware:"):
            hw_q = token.split(":", 1)[1].strip().lower()
            hw_fab = proj_fab.get("hardware_telemetry", {})
            if not hw_fab.get("present"):
                results.append({"id": token, "status": "FAIL", "code": "NOT_FOUND", "detail": f"`{canonical_proj}` has no `_Hardware.md`."})
                continue
            _nt, hw_lines, _hws, _hwf = sm._get_cached_file_snapshot(mem_root / hw_fab["source_file"])
            hits_hw: list[tuple[int, str]] = []
            for r in hw_fab.get("cad_rows", []) + hw_fab.get("cfg_rows", []):
                ident_r = str(r.get("part_file") or r.get("config_file") or "").lower()
                if hw_q == ident_r or hw_q == Path(ident_r).stem.lower() or hw_q in ident_r:
                    ln_n = int(r["line_number"])
                    hits_hw.append((ln_n, hw_lines[ln_n - 1] if 1 <= ln_n <= len(hw_lines) else json.dumps(r)))
            if not hits_hw:
                results.append({"id": token, "status": "FAIL", "code": "NOT_FOUND", "detail": f"No hardware row matching `{hw_q}`."})
                continue
            results.append({
                "id": token,
                "kind": "hardware_telemetry",
                "status": "PASS",
                "hydration_mode": "o1_fabric_span",
                "anchor": f"{hw_fab['source_file']}#L{hits_hw[0][0]}-L{hits_hw[-1][0]}",
                "authoritative": True,
                "content": "\n".join(x[1] for x in hits_hw),
            })
            continue

        # 5. Software:<script_or_schema>
        if low_tok.startswith("software:") or low_tok.startswith("schema:"):
            sw_q = token.split(":", 1)[1].strip().lower()
            sw_fab = proj_fab.get("software_telemetry", {})
            if not sw_fab.get("present"):
                results.append({"id": token, "status": "FAIL", "code": "NOT_FOUND", "detail": f"`{canonical_proj}` has no `_Software.md`."})
                continue
            _nt, sw_lines, _sws, _swf = sm._get_cached_file_snapshot(mem_root / sw_fab["source_file"])
            hits_sw: list[tuple[int, str]] = []
            for r in sw_fab.get("module_rows", []) + sw_fab.get("schema_rows", []):
                ident_s = str(r.get("script_path") or r.get("schema_path") or "").lower()
                if sw_q == os.path.basename(ident_s) or sw_q == ident_s or sw_q in ident_s:
                    ln_n = int(r["line_number"])
                    hits_sw.append((ln_n, sw_lines[ln_n - 1] if 1 <= ln_n <= len(sw_lines) else json.dumps(r)))
            if not hits_sw:
                results.append({"id": token, "status": "FAIL", "code": "NOT_FOUND", "detail": f"No software row matching `{sw_q}`."})
                continue
            results.append({
                "id": token,
                "kind": "software_telemetry",
                "status": "PASS",
                "hydration_mode": "o1_fabric_span",
                "anchor": f"{sw_fab['source_file']}#L{hits_sw[0][0]}-L{hits_sw[-1][0]}",
                "authoritative": True,
                "content": "\n".join(x[1] for x in hits_sw),
            })
            continue

        # 6. Extension:<addon_or_stem>
        if low_tok.startswith("extension:"):
            ex_q = token.split(":", 1)[1].strip().lower()
            matched_ex = [
                ex for ex in proj_fab.get("extensions", [])
                if ex_q in (ex["addon_id"].lower(), Path(ex["file"]).stem.lower(), ex["id"].lower().split(":", 1)[-1])
                or ex_q in ex["file"].lower()
            ]
            if not matched_ex:
                results.append({"id": token, "status": "FAIL", "code": "NOT_FOUND", "detail": f"No extension matching `{ex_q}` in `{canonical_proj}`."})
                continue
            ex0 = matched_ex[0]
            if not _compartment_allows_source(target_comp, str(ex0.get("compartment", target_comp))):
                raise MemoryGatewayError(
                    "COMPARTMENT_ELEVATION_BLOCKED",
                    f"Extension `{ex0['file']}` (`{ex0.get('compartment')}`) blocked for `{target_comp}` context.",
                )
            _nt, ex_lines, _exs, _exf = sm._get_cached_file_snapshot(mem_root / ex0["file"])
            results.append({
                "id": ex0["id"],
                "kind": "extension",
                "status": "PASS",
                "hydration_mode": "o1_fabric_span",
                "anchor": f"{ex0['file']}{ex0['line_range']}",
                "authoritative": bool(ex0.get("authoritative")),
                "content": "\n".join(ex_lines[ex0["start_line"] - 1 : ex0["end_line"]]),
            })
            continue

        results.append({
            "id": token,
            "status": "FAIL",
            "code": "UNKNOWN_COORDINATE_SCHEME",
            "detail": f"Unrecognized coordinate `{token}` (expected LL-*, PB-*, Standard:*, Hub:*, Hardware:*, Software:*, or Extension:*).",
        })

    all_ok = all(r.get("status") == "PASS" for r in results)
    return {
        "status": "PASS" if all_ok else "PARTIAL_OR_FAIL",
        "sdk_version": MEMORY_SDK_VERSION,
        "project": canonical_proj or "general",
        "entity": resolved_ent,
        "items": results,
    }


def _format_context_pack_human(pack: dict[str, Any]) -> str:
    """Compact, readable Markdown/CLI summary when `--json` is omitted."""
    env = pack["envelope"]
    lines = [
        f"=== 🌐 Memory Gateway Context Pack [{pack['project']} | entity={pack['entity']} | comp={pack['compartment']} | depth={pack['depth']}] ===",
        f"  Domains: {', '.join(pack['active_domains'])} | Lenses: {', '.join(pack['lenses_loaded'])} | HEAD: {env['repo_head_sha']} ({env['checkpoint_worktree']})",
        f"  Authoritative Sources ({len(env['authoritative_sources_rel'])}): {', '.join(env['authoritative_sources_rel']) or 'none'}",
    ]
    if "architecture" in pack:
        secs = pack["architecture"]["verified_sections"]
        lines.append(f"  [Architecture] {len(secs)} verified Hub sections:")
        for s in secs[:4]:
            lines.append(f"    • {s['id']} ({s['anchor']}): {s['summary'][:160]}")
    if "telemetry" in pack:
        tel = pack["telemetry"]
        hw = tel["hardware"]
        sw = tel["software"]
        if hw["present"]:
            lines.append(f"  [Hardware Telemetry] STEPs={hw['counts']['step']} | STLs={hw['counts']['stl']} | CFGs={hw['counts']['firmware']} | Parity={hw['parity_status']}")
            for cp in hw["top_cad_parts"][:3]:
                lines.append(f"    • {cp['id']}: {cp['envelope_mm']} ({cp['detail']})")
        if sw["present"]:
            lines.append(f"  [Software Telemetry] Indexed Modules={sw['total_modules']}")
            for smod in sw["top_modules"][:3]:
                lines.append(f"    • {smod['id']} ({smod['script_path']}): {smod['cli_flags_and_symbols'][:140]}")
        for ex in tel["extensions"][:3]:
            lines.append(f"  [Extension] {ex['id']} (auth={ex['authoritative']}): {ex['summary'][:140]}")
    if "standards" in pack:
        stds = pack["standards"]["matched_sections"]
        lines.append(f"  [Standards] {len(stds)} matched sections:")
        for st in stds[:4]:
            lines.append(f"    • {st['id']} ({st['anchor']}): {st['summary'][:140]}")
    if "guardrails" in pack:
        gr = pack["guardrails"]
        lines.append(f"  [Guardrails] {gr['ledger_memory_line']}")
        for m in gr["matches"][:4]:
            lines.append(f"    • [{m['id']}] ({m['tier']} | score={m['score']:.2f}): {m['capsule_1line'][:160]}")
    return "\n".join(lines)


# ==============================================================================
# Validated Transactional Write Bus (`MEMORY_SDK_V1` — Milestone M2.2)
# ==============================================================================

VALID_PROMOTE_TARGETS = ("project-extension", "project-doc", "lessons-learned", "playbook", "standards")
_VRF_TOKEN_RE = re.compile(r"^VRF-[0-9a-fA-F]{12}$")
_HEX12_PLUS_RE = re.compile(r"^[0-9a-fA-F]{12,64}$")
_MD_CHECKBOX_RE = re.compile(r"^\s*[-*]\s*\[[ xX]\]\s+", re.MULTILINE)


def _locate_verify_claims_script(homunculus_root: Path | None = None) -> Path:
    """Locate `verify_claims.py` across repository or standalone `--prefer-copy` sibling skill bundles."""
    candidates: list[Path] = []
    if homunculus_root is not None:
        candidates.append(Path(homunculus_root).resolve() / "skills" / "claim-verification" / "scripts" / "verify_claims.py")
    raw_self = Path(__file__).resolve()
    candidates.extend([
        raw_self.parent.parent / "skills" / "claim-verification" / "scripts" / "verify_claims.py",
        raw_self.parents[2] / "claim-verification" / "scripts" / "verify_claims.py" if len(raw_self.parents) >= 3 else raw_self.parent / "verify_claims.py",
    ])
    try:
        fw_res = homunculus_paths.resolve_homunculus_root(str(homunculus_root) if homunculus_root else None)
        candidates.append(fw_res / "skills" / "claim-verification" / "scripts" / "verify_claims.py")
    except Exception:
        pass
    for cand in candidates:
        if cand.is_file():
            return cand.resolve()
    raise MemoryGatewayError(
        "EXTRACTION_BLOCKED",
        "Could not locate `skills/claim-verification/scripts/verify_claims.py` for promotion verification.",
    )


def resolve_staging_dir(
    addon_id: str,
    *,
    create: bool = True,
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """
    Return an isolated, non-consumed staging directory adjacent to (strictly outside) `<memory_root>/`
    so unpromoted drafts/corpora never pollute `verify_claims.py` or BM25 recall indexes.
    """
    safe_addon = _validate_safe_identifier(addon_id, "addon")
    mem_root = resolve_memory_root(memory_root=memory_root, workspace=workspace, homunculus_root=homunculus_root)
    ws_arg = str(workspace).replace("\\", "/") if workspace else str(mem_root.parent)
    fw_arg = Path(str(homunculus_root).replace("\\", "/")).expanduser().resolve() if homunculus_root else None
    ws_cfg: dict[str, Any] = {}
    try:
        ws_cfg = homunculus_paths.resolve_workspace_config(workspace_dir=ws_arg, homunculus_root=fw_arg)
    except Exception:
        ws_cfg = {}

    low_addon = safe_addon.lower()
    if low_addon in ("teach-me", "teach_me"):
        cfg_sb = str(ws_cfg.get("study_briefs_root") or ws_cfg.get("study_briefs_dir") or "").strip()
        staging_p = Path(cfg_sb).expanduser().resolve() if cfg_sb else (mem_root.parent / "study_briefs").resolve()
    elif low_addon in ("author-voice-cadence", "author_voice_cadence"):
        cfg_ci = str(ws_cfg.get("corpus_inbox_dir") or "").strip()
        staging_p = Path(cfg_ci).expanduser().resolve() if cfg_ci else (mem_root.parent / "corpus_inbox").resolve()
    else:
        staging_p = (mem_root.parent / "addon_staging" / safe_addon).resolve()

    if staging_p == mem_root or mem_root in staging_p.parents:
        raise MemoryGatewayError(
            "STAGING_INSIDE_MEMORY_ROOT_BLOCKED",
            f"Resolved staging directory `{staging_p}` cannot reside inside `<memory_root>` (`{mem_root}`).",
        )

    if create:
        staging_p.mkdir(parents=True, exist_ok=True)
        if staging_p.parent.name == "addon_staging":
            readme_p = staging_p.parent / "README.md"
            if not readme_p.is_file():
                readme_p.write_text(
                    "# Non-Consumed Add-On Staging (`addon_staging/`)\n\n"
                    "> **[NON-CONSUMED STAGING ZONE]**: Drafts and scratch artifacts in this directory are excluded from "
                    "`verify_claims.py` authoritative source grounding and `sync_memory.py` BM25 recall until promoted via "
                    "`memory_gateway.py promote-doc`.\n",
                    encoding="utf-8",
                )

    return {
        "status": "PASS",
        "sdk_version": MEMORY_SDK_VERSION,
        "addon": safe_addon,
        "staging_dir": str(staging_p),
        "memory_root": str(mem_root),
        "non_consumed": True,
    }


def _strip_unpromoted_banners(markdown_text: str) -> str:
    """Strip non-authoritative `UNPROMOTED_STUDY_BRIEF` / staging banners during verified promotion."""
    cleaned = re.sub(
        r"^>\s*\[!(?:NOTE|WARNING|CAUTION|IMPORTANT)\]\n(?:>\s*.*(?:UNPROMOTED|NON-AUTHORITATIVE|DO NOT CITE).*?\n)+\n?",
        "",
        markdown_text,
        flags=re.IGNORECASE | re.MULTILINE,
    )
    return cleaned


def promote_document(
    doc_path: str | Path,
    *,
    target_surface: str = "project-extension",
    project: str = "",
    sources: list[str | Path] | None = None,
    name: str = "",
    require_depth: str = "",
    symptom: str = "",
    root_cause: str = "",
    guardrail: str = "",
    trigger: str = "",
    steps: str = "",
    verification_gate: str = "",
    files: list[str] | None = None,
    scope: str = "",
    entity: str = "",
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """
    Transactional Document Promotion Gate (`promote-doc`):
      1. Invokes `verify_claims.py --fail-on-tbd --json` strictly via `subprocess.run([sys.executable, ...])`
         (preserving full-stack `enforce_anti_snoop_gate` isolation).
      2. Rejects unbacked claims, open `[TBD]` markers, missing `VRF-<12hex>`, depth mismatches,
         cross-entity contamination, compartment elevation, and User-Space `standards` writes when
         `Directory/governance_seal.json` is locked (`SUDO_GOVERNANCE_REQUIRED`).
      3. Routes atomically into `Projects/<Project>/Extensions/<Name>.md` (`project-extension` / `project-doc`),
         `record_lesson` (`lessons-learned`), `record_playbook` (`playbook`), or unlocked `Standards_and_Specs/`.
    """
    surf = (target_surface or "project-extension").strip().lower()
    if surf not in VALID_PROMOTE_TARGETS:
        raise MemoryGatewayError(
            "INVALID_PROMOTE_TARGET",
            f"Unsupported `--target {target_surface}` (valid: {VALID_PROMOTE_TARGETS}).",
        )

    raw_doc = str(doc_path or "").strip()
    if not raw_doc or "\x00" in raw_doc:
        raise MemoryGatewayError("INVALID_DOC_PATH", "A valid `--doc` file path is required.")
    doc_p = Path(raw_doc.replace("\\", "/")).expanduser().resolve()
    if not doc_p.is_file():
        raise MemoryGatewayError("DOC_NOT_FOUND", f"Document to promote does not exist: {doc_p}")

    mem_root = resolve_memory_root(memory_root=memory_root, workspace=workspace, homunculus_root=homunculus_root)
    fw_path = Path(homunculus_root).resolve() if homunculus_root else None
    sm = _load_sync_memory(fw_path)

    if surf == "standards":
        seal_p = mem_root / "Directory" / "governance_seal.json"
        if seal_p.is_file():
            try:
                seal_obj = json.loads(seal_p.read_text(encoding="utf-8"))
            except Exception:
                seal_obj = {"locked": True}
            if bool(seal_obj.get("locked", True)):
                raise MemoryGatewayError(
                    "SUDO_GOVERNANCE_REQUIRED",
                    "Promoting into `Standards_and_Specs/` is blocked while `Directory/governance_seal.json` is locked; "
                    "use `--target project-extension` in User Space or escalate via `sudo:`.",
                )

    need_project = surf in ("project-extension", "project-doc", "lessons-learned", "playbook")
    if need_project and (not project.strip() or project.strip().lower() == "general"):
        raise MemoryGatewayError("PROJECT_REQUIRED", f"`--target {surf}` requires `--project <Project>`.")

    canonical_proj, resolved_ent, fabric = _resolve_Fabric_project(sm, mem_root, project, entity_expect=entity)
    proj_fab = fabric.get("projects", {}).get(canonical_proj, {}) if canonical_proj else {}
    env_raw = proj_fab.get("envelope", {})
    target_comp = str(env_raw.get("compartment", "public" if not canonical_proj else "private"))

    with homunculus_paths.acquire_file_lock(doc_p, shared=True, direct_target=True):
        pre_bytes = doc_p.read_bytes()
        pre_sha256 = hashlib.sha256(pre_bytes).hexdigest()
        doc_text = pre_bytes.decode("utf-8", errors="ignore")
        doc_fm, doc_body = sm.parse_stdlib_frontmatter(doc_text)

        doc_ent = str(doc_fm.get("entity", "")).strip()
        if doc_ent and doc_ent.lower() not in ("", "shared", resolved_ent.lower()):
            raise MemoryGatewayError(
                "CROSS_ENTITY_CONTAMINATION",
                f"Document `{doc_p.name}` declares `entity: {doc_ent}`, which conflicts with target entity `{resolved_ent}`.",
            )
        doc_comp = str(doc_fm.get("compartment", "")).strip()
        if doc_comp and not _compartment_allows_source(target_comp, doc_comp):
            raise MemoryGatewayError(
                "COMPARTMENT_ELEVATION_BLOCKED",
                f"Document `{doc_p.name}` (`compartment: {doc_comp}`) cannot be promoted into `{target_comp}` destination.",
            )
        if require_depth.strip():
            actual_depth = str(doc_fm.get("depth") or doc_fm.get("brief_depth") or "").strip()
            if actual_depth.lower() != require_depth.strip().lower():
                raise MemoryGatewayError(
                    "INSUFFICIENT_BRIEF_DEPTH",
                    f"Document `{doc_p.name}` has depth `{actual_depth or 'unset'}` (required: `{require_depth.strip()}`).",
                )

        # Resolve authoritative sources (excluding circular self-target, Quarantine/, and Lessons_*)
        src_paths: list[str] = []
        if sources:
            for s_in in sources:
                sp = Path(str(s_in).replace("\\", "/")).expanduser().resolve()
                if sp == doc_p:
                    continue
                if not sp.exists():
                    raise MemoryGatewayError("SOURCE_NOT_FOUND", f"Specified `--sources` path not found: {sp}")
                src_paths.append(str(sp))
        else:
            pack_env = get_context_pack(
                project=canonical_proj or "general",
                lenses="envelope",
                depth="radar",
                entity=resolved_ent,
                memory_root=mem_root,
                homunculus_root=fw_path,
            )["envelope"]
            for ap in pack_env.get("authoritative_sources", []):
                if Path(ap).resolve() != doc_p and Path(ap).exists():
                    src_paths.append(str(Path(ap).resolve()))
            mounted_r = str(env_raw.get("mounted_repo", "")).strip()
            if mounted_r and Path(mounted_r).is_dir():
                for r_cand in ("BOM.md", "README.md", "Assembly_Guide.md"):
                    rcp = Path(mounted_r) / r_cand
                    if rcp.is_file() and rcp.resolve() != doc_p:
                        src_paths.append(str(rcp.resolve()))

        if not src_paths:
            raise MemoryGatewayError(
                "MISSING_AUTHORITATIVE_SOURCES",
                "Promotion requires at least one authoritative `--sources` file (zero primary sources resolved).",
            )

        vc_script = _locate_verify_claims_script(fw_path)
        vc_cmd = [
            sys.executable,
            str(vc_script),
            "--target",
            str(doc_p),
            "--sources",
            *src_paths,
            "--fail-on-tbd",
            "--memory-root",
            str(mem_root),
            "--entity",
            resolved_ent,
            "--json",
        ]
        if canonical_proj:
            vc_cmd.extend(["--project-dir", str(mem_root / "Projects" / canonical_proj)])

        proc = subprocess.run(vc_cmd, capture_output=True, text=True, check=False)
        try:
            vc_report = json.loads(proc.stdout) if proc.stdout.strip() else {}
        except Exception:
            vc_report = {}

        post_sha256 = hashlib.sha256(doc_p.read_bytes()).hexdigest()
        vrf_target_sha = str(vc_report.get("target_sha256", "")).strip()
        if post_sha256 != pre_sha256 or (vrf_target_sha and vrf_target_sha != pre_sha256):
            raise MemoryGatewayError(
                "TOCTOU_MUTATION_BLOCKED",
                f"Document `{doc_p.name}` changed on disk during promotion verification (`{pre_sha256[:12]}`).",
            )

        tbd_cnt = int(vc_report.get("tbd_count", 0) or 0)
        unbacked_cnt = int(vc_report.get("unbacked_count", 0) or 0)
        vrf_token = str(vc_report.get("vrf_token", "")).strip()

        if tbd_cnt > 0 or proc.returncode == 2:
            raise MemoryGatewayError(
                "UNRESOLVED_TBD_BLOCKED",
                f"`verify_claims.py` blocked promotion of `{doc_p.name}`: `{tbd_cnt}` unresolved `[TBD]` marker(s) remain.",
            )
        if proc.returncode != 0 or unbacked_cnt > 0 or not _VRF_TOKEN_RE.match(vrf_token):
            detail_msg = (proc.stderr.strip() or f"unbacked_count={unbacked_cnt}, rc={proc.returncode}, vrf={vrf_token or 'none'}")
            raise MemoryGatewayError(
                "UNVERIFIED_CLAIM_BLOCKED",
                f"`verify_claims.py` rejected promotion of `{doc_p.name}` ({detail_msg[:260]}).",
            )
        if vrf_target_sha != pre_sha256:
            raise MemoryGatewayError(
                "TOCTOU_MUTATION_BLOCKED",
                f"`verify_claims.py` report omitted or mismatched `target_sha256` for `{doc_p.name}` (`{pre_sha256[:12]}`).",
            )

    eff_scope = (scope or str(doc_fm.get("scope", ""))).strip()
    if surf == "lessons-learned":
        eff_sym = symptom.strip()
        eff_rc = root_cause.strip()
        eff_gr = guardrail.strip()
        if not eff_sym or not eff_rc or not eff_gr:
            raise MemoryGatewayError(
                "EXPLICIT_LESSON_FIELDS_REQUIRED",
                "`promote-doc --target lessons-learned` requires explicit `--symptom`, `--root-cause`, and `--guardrail` flags.",
            )
        l_res = record_lesson(
            canonical_proj,
            symptom=eff_sym,
            root_cause=eff_rc,
            guardrail=eff_gr,
            files=files,
            receipt=vrf_token,
            scope=eff_scope,
            entity=resolved_ent,
            memory_root=mem_root,
            homunculus_root=fw_path,
        )
        return l_res | {"promoted_from": str(doc_p), "vrf_receipt": vrf_token, "target_surface": surf, "target_sha256": pre_sha256}

    if surf == "playbook":
        eff_trig = trigger.strip()
        eff_steps = steps.strip()
        eff_gate = verification_gate.strip()
        if not eff_trig or not eff_steps or not eff_gate:
            raise MemoryGatewayError(
                "EXPLICIT_PLAYBOOK_FIELDS_REQUIRED",
                "`promote-doc --target playbook` requires explicit `--trigger`, `--steps`, and `--verification-gate` flags.",
            )
        pb_res = record_playbook(
            canonical_proj,
            title=str(doc_fm.get("title") or doc_p.stem),
            trigger=eff_trig,
            steps=eff_steps,
            verification_gate=eff_gate,
            files=files,
            receipt=vrf_token,
            scope=eff_scope,
            entity=resolved_ent,
            memory_root=mem_root,
            homunculus_root=fw_path,
        )
        return pb_res | {"promoted_from": str(doc_p), "vrf_receipt": vrf_token, "target_surface": surf, "target_sha256": pre_sha256}

    raw_dest_stem = (name.strip() or doc_p.stem)
    if raw_dest_stem.lower().endswith(".md"):
        raw_dest_stem = raw_dest_stem[:-3]
    safe_stem = _validate_safe_identifier(raw_dest_stem, "name")

    cleaned_body = _strip_unpromoted_banners(doc_body).lstrip("\n")
    if _MD_CHECKBOX_RE.search(cleaned_body):
        raise MemoryGatewayError(
            "CHECKBOX_IN_PROJECT_EXTENSION",
            "Promoted extension/standard notes cannot contain `- [ ]` / `- [x]` checkboxes (use `queue-task` for tasks).",
        )

    raw_ext_refs = str(doc_fm.get("external_references", "")).strip()
    has_ext_refs = bool(raw_ext_refs and raw_ext_refs.lower() not in ("[]", "none", "null", "false", "0"))
    has_ext_marker = (
        has_ext_refs
        or ("[EXTERNAL SCIENCE]" in doc_text)
        or ("[EXTERNAL-REF:" in doc_text)
        or (str(doc_fm.get("epistemic_tag", "")).strip().upper() == "EXTERNAL")
        or (str(doc_fm.get("external", "")).strip().lower() == "true")
    )

    if surf == "standards":
        dest_dir = mem_root / "Standards_and_Specs"
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_p = dest_dir / f"{safe_stem}.md"
        out_fm_updates = {
            "title": str(doc_fm.get("title") or safe_stem.replace("_", " ")),
            "type": "standard",
            "entity": doc_ent if doc_ent else resolved_ent,
            "compartment": target_comp,
            "authoritative": "true",
            "status": "PROMOTED_STANDARD",
            "vrf_receipt": vrf_token,
            "last_synced": sm.today_iso(),
        }
    else:
        if not safe_stem.startswith(f"{canonical_proj}_"):
            safe_stem = f"{canonical_proj}_{safe_stem}"
        dest_dir = mem_root / "Projects" / canonical_proj / "Extensions"
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_p = dest_dir / f"{safe_stem}.md"
        is_non_auth_src = str(doc_fm.get("authoritative", "")).strip().lower() == "false"
        out_fm_updates = {
            "project": canonical_proj,
            "title": str(doc_fm.get("title") or safe_stem.replace("_", " ")),
            "type": "project-extension",
            "addon_id": str(doc_fm.get("addon_id") or "promoted-doc"),
            "entity": resolved_ent,
            "compartment": target_comp,
            "authoritative": "false" if (has_ext_marker or is_non_auth_src) else "true",
            "status": "PROMOTED_ENGINEERING_EXTENSION",
            "vrf_receipt": vrf_token,
            "last_synced": sm.today_iso(),
        }
        if has_ext_marker:
            out_fm_updates["epistemic_tag"] = "EXTERNAL"
            out_fm_updates["external"] = "true"

    if doc_text.startswith("---\n"):
        rebuilt = sm.update_frontmatter_fields(doc_text, out_fm_updates)
        fm_part = rebuilt.split("\n---\n", 1)[0] + "\n---\n\n"
        final_md = fm_part + cleaned_body.rstrip() + "\n"
    else:
        fm_lines = ["---"]
        for fk, fv in out_fm_updates.items():
            if fv in ("true", "false"):
                fm_lines.append(f"{fk}: {fv}")
            else:
                fm_lines.append(f'{fk}: "{fv}"')
        fm_lines.extend(["---", ""])
        final_md = "\n".join(fm_lines) + cleaned_body.rstrip() + "\n"

    sm.atomic_write_text(dest_p, final_md)
    if surf == "standards":
        std_idx = mem_root / "Standards_and_Specs" / "Standards_Index.md"
        if std_idx.is_file():
            idx_txt = std_idx.read_text(encoding="utf-8", errors="ignore")
            if dest_p.name not in idx_txt:
                row = f"- [`{safe_stem}`](./{dest_p.name}) — {out_fm_updates['title']} (`{vrf_token}`)\n"
                sm.atomic_write_text(std_idx, idx_txt.rstrip() + "\n" + row)
    sm.sync_directory_trees(mem_root, entity_filter=resolved_ent)
    sm.load_entity_context_fabric(mem_root, resolved_ent, force_rebuild=True)

    return {
        "status": "PASS",
        "sdk_version": MEMORY_SDK_VERSION,
        "target_surface": surf,
        "project": canonical_proj or "general",
        "entity": resolved_ent,
        "compartment": target_comp,
        "promoted_from": str(doc_p),
        "destination": str(dest_p),
        "destination_rel": dest_p.relative_to(mem_root).as_posix(),
        "vrf_receipt": vrf_token,
        "target_sha256": pre_sha256,
        "authoritative": out_fm_updates.get("authoritative", "true") == "true",
    }


def record_lesson(
    project: str,
    *,
    symptom: str,
    root_cause: str,
    guardrail: str,
    archetype: str = "trap",
    historical_context: str = "",
    lesson_id: str = "",
    anchor: str = "",
    files: list[str] | None = None,
    receipt: str = "",
    subsystem: str = "",
    must_keep: str = "",
    retired_bloat: str = "",
    tier: str = "TIER2",
    scope: str = "",
    force_new: bool = False,
    entity: str = "",
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """Transactionally record or consolidate a `TIER2`–`TIER4` lesson via `sync_memory.add_project_lesson`."""
    tier_u = (tier or "TIER2").strip().upper()
    if tier_u in ("TIER0", "TIER1", "TIER5"):
        raise MemoryGatewayError(
            "SUDO_GOVERNANCE_REQUIRED",
            f"User-Space gateway cannot directly author `{tier_u}` laws/retirements; use `TIER2`–`TIER4` or escalate via `sudo:`.",
        )
    mem_root = resolve_memory_root(memory_root=memory_root, workspace=workspace, homunculus_root=homunculus_root)
    fw_path = Path(homunculus_root).resolve() if homunculus_root else None
    sm = _load_sync_memory(fw_path)
    canonical_proj, resolved_ent, _fab = _resolve_Fabric_project(sm, mem_root, project, entity_expect=entity)
    if not canonical_proj:
        raise MemoryGatewayError("PROJECT_REQUIRED", "`record-lesson` requires `--project <Project>`.")

    res = sm.add_project_lesson(
        mem_root,
        canonical_proj,
        symptom=symptom,
        root_cause=root_cause,
        guardrail=guardrail,
        lesson_id=lesson_id,
        anchor=anchor,
        files=files,
        receipt=receipt,
        subsystem=subsystem,
        must_keep=must_keep,
        retired_bloat=retired_bloat,
        tier=tier_u,
        scope=scope,
        force_new=force_new,
        archetype=archetype,
        historical_context=historical_context,
    )
    if res.get("status") != "PASS":
        raise MemoryGatewayError(str(res.get("code", "LESSON_WRITE_REJECTED")), str(res.get("detail", res)))
    sm.load_entity_context_fabric(mem_root, resolved_ent, force_rebuild=True)
    return res | {"sdk_version": MEMORY_SDK_VERSION}


def suggest_principle(
    *,
    symptom: str,
    root_cause: str,
    guardrail: str,
    title: str = "",
    archetype: str = "trap",
    scope: str = "",
    historical_context: str = "",
    tier: str = "TIER2",
    source_project: str = "",
    source_lesson_id: str = "",
    keep_source_active: bool = False,
    retire_source: bool = False,
    reason: str = "",
    user_confirmed: bool = False,
    force_new: bool = False,
    principle_id: str = "",
    entity: str = "",
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """
    Mutual Engineer <-> AI Cross-Cutting Principle Staging & Promotion Gate (`suggest-principle`):
      - Always runs `sync_memory._scan_principle_entity_bleed()` fail-closed (`PRINCIPLE_ENTITY_BLEED_BLOCKED`).
      - Without `user_confirmed=True`, writes a non-consumed `[PROMOTION_SUGGESTED]` JSON proposal inside
        `addon_staging/memory-hygiene/` (`0` mutations to `<memory_root>/Principles/`).
      - With `user_confirmed=True` + `reason`, commits atomically via `sync_memory.promote_cross_cutting_principle()`.
    """
    tier_u = (tier or "TIER2").strip().upper()
    if tier_u == "TIER0":
        raise MemoryGatewayError(
            "SUDO_GOVERNANCE_REQUIRED",
            "User-Space gateway cannot directly author `TIER0` pinned laws; use `TIER2`–`TIER3` or run `sync_memory.py` under `sudo:`.",
        )
    if keep_source_active and retire_source:
        raise MemoryGatewayError(
            "CONFLICTING_DISPOSITION_FLAGS",
            "Pass either `--keep-source-active` or `--retire-source`, never both.",
        )
    mem_root = resolve_memory_root(memory_root=memory_root, workspace=workspace, homunculus_root=homunculus_root)
    fw_path = Path(homunculus_root).resolve() if homunculus_root else None
    sm = _load_sync_memory(fw_path)

    canonical_proj = ""
    resolved_ent = entity.strip()
    if source_project.strip() and source_project.strip().lower() != "general":
        canonical_proj, resolved_ent, _fab = _resolve_Fabric_project(sm, mem_root, source_project, entity_expect=entity)

    arch_norm, arch_err = sm._normalize_lesson_archetype(archetype)
    if arch_err:
        raise MemoryGatewayError("INVALID_LESSON_ARCHETYPE", arch_err)
    scope_norm, scope_err = sm._normalize_memory_scope(scope)
    if scope_err:
        raise MemoryGatewayError("INVALID_MEMORY_SCOPE", scope_err)

    combined_txt = "\n".join([title, symptom, root_cause, guardrail, historical_context, scope_norm])
    bleed_hits = sm._scan_principle_entity_bleed(mem_root, combined_txt)
    if bleed_hits:
        raise MemoryGatewayError(
            "PRINCIPLE_ENTITY_BLEED_BLOCKED",
            f"Candidate principle contains entity/project/path token(s) `{', '.join(bleed_hits)}`; rewrite in 100% generic domain terms.",
        )

    if not user_confirmed:
        stg = resolve_staging_dir(
            "memory-hygiene",
            create=True,
            memory_root=mem_root,
            workspace=workspace,
            homunculus_root=homunculus_root,
        )
        stg_dir = Path(stg["staging_dir"])
        slug_base = re.sub(r"[^a-z0-9]+", "-", (title or symptom).lower()).strip("-")[:40] or "principle"
        digest8 = hashlib.sha256(combined_txt.encode("utf-8")).hexdigest()[:8]
        prop_path = stg_dir / f"proposal_{slug_base}_{digest8}.json"
        proposal_obj = {
            "status": "SUGGESTED",
            "code": "PROMOTION_SUGGESTED",
            "sdk_version": MEMORY_SDK_VERSION,
            "created_on": sm.today_iso(),
            "title": (title or symptom).strip()[:110],
            "archetype": arch_norm,
            "tier": tier_u,
            "scope": scope_norm,
            "symptom": symptom.strip(),
            "root_cause": root_cause.strip(),
            "guardrail": guardrail.strip(),
            "historical_context": historical_context.strip(),
            "source_project": canonical_proj or None,
            "source_lesson_id": source_lesson_id.strip() or None,
            "proposed_disposition": "retired-tier5" if retire_source else "keep-active",
            "reason": reason.strip(),
            "requires_user_confirmed": True,
        }
        sm.atomic_write_text(prop_path, json.dumps(proposal_obj, indent=2, sort_keys=True) + "\n", mode=0o600)
        return proposal_obj | {"proposal_file": str(prop_path)}

    res = sm.promote_cross_cutting_principle(
        mem_root,
        symptom=symptom,
        root_cause=root_cause,
        guardrail=guardrail,
        title=title,
        archetype=arch_norm,
        scope=scope_norm,
        historical_context=historical_context,
        tier=tier_u,
        source_project=canonical_proj,
        source_lesson_id=source_lesson_id,
        keep_source_active=keep_source_active,
        retire_source=retire_source,
        reason=reason,
        user_confirmed=True,
        force_new=force_new,
        principle_id=principle_id,
    )
    if res.get("status") != "PASS":
        raise MemoryGatewayError(str(res.get("code", "PRINCIPLE_PROMOTION_REJECTED")), str(res.get("detail", res)))
    if resolved_ent:
        sm.load_entity_context_fabric(mem_root, resolved_ent, force_rebuild=True)
    return res | {"sdk_version": MEMORY_SDK_VERSION}


def reinforce_lesson(
    project: str,
    *,
    lesson_id: str,
    subsystem: str = "",
    must_keep: str = "",
    retired_bloat: str = "",
    files: list[str] | None = None,
    receipt: str = "",
    entity: str = "",
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """Transactionally reinforce an existing `TIER0`–`TIER4` lesson via `sync_memory.reinforce_project_lesson`."""
    safe_lid = _validate_safe_identifier(lesson_id, "lesson_id")
    mem_root = resolve_memory_root(memory_root=memory_root, workspace=workspace, homunculus_root=homunculus_root)
    fw_path = Path(homunculus_root).resolve() if homunculus_root else None
    sm = _load_sync_memory(fw_path)
    canonical_proj, resolved_ent, _fab = _resolve_Fabric_project(sm, mem_root, project, entity_expect=entity)
    if not canonical_proj:
        raise MemoryGatewayError("PROJECT_REQUIRED", "`reinforce-lesson` requires `--project <Project>`.")

    res = sm.reinforce_project_lesson(
        mem_root,
        canonical_proj,
        lesson_id=safe_lid,
        subsystem=subsystem,
        must_keep=must_keep,
        retired_bloat=retired_bloat,
        files=files,
        receipt=receipt,
    )
    if res.get("status") != "PASS":
        raise MemoryGatewayError(str(res.get("code", "REINFORCE_REJECTED")), str(res.get("detail", res)))
    sm.load_entity_context_fabric(mem_root, resolved_ent, force_rebuild=True)
    return res | {"sdk_version": MEMORY_SDK_VERSION}


def record_playbook(
    project: str,
    *,
    trigger: str,
    steps: str,
    verification_gate: str,
    playbook_id: str = "",
    title: str = "",
    anchor: str = "",
    files: list[str] | None = None,
    receipt: str = "",
    tier: str = "TIER2",
    scope: str = "",
    force_new: bool = False,
    entity: str = "",
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """Transactionally record a procedural playbook (`PB-*`) via `sync_memory.add_project_playbook`."""
    tier_u = (tier or "TIER2").strip().upper()
    if tier_u in ("TIER0", "TIER1", "TIER5"):
        raise MemoryGatewayError("SUDO_GOVERNANCE_REQUIRED", f"Playbooks must use `TIER2`–`TIER4` (got `{tier_u}`).")
    mem_root = resolve_memory_root(memory_root=memory_root, workspace=workspace, homunculus_root=homunculus_root)
    fw_path = Path(homunculus_root).resolve() if homunculus_root else None
    sm = _load_sync_memory(fw_path)
    canonical_proj, resolved_ent, _fab = _resolve_Fabric_project(sm, mem_root, project, entity_expect=entity)
    if not canonical_proj:
        raise MemoryGatewayError("PROJECT_REQUIRED", "`record-playbook` requires `--project <Project>`.")

    res = sm.add_project_playbook(
        mem_root,
        canonical_proj,
        trigger=trigger,
        steps=steps,
        verification_gate=verification_gate,
        playbook_id=playbook_id,
        title=title,
        anchor=anchor,
        files=files,
        receipt=receipt,
        tier=tier_u,
        scope=scope,
        force_new=force_new,
    )
    if res.get("status") != "PASS":
        raise MemoryGatewayError(str(res.get("code", "PLAYBOOK_WRITE_REJECTED")), str(res.get("detail", res)))
    sm.load_entity_context_fabric(mem_root, resolved_ent, force_rebuild=True)
    return res | {"sdk_version": MEMORY_SDK_VERSION}


def queue_task(
    project: str,
    task_text: str,
    *,
    entity: str = "",
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    r"""
    Deduplicated Task Queueing (`queue-task`):
    Appends an open `- [ ]` task strictly into `Tasks/<Entity_Safe>_Tasks.md` under the project's
    `### [\`<Project>\`](../Projects/<Project>/<Project>.md)` section (never polluting `<Project>.md`)
    and recalculates `AUTO-ROLLUP`.
    """
    mem_root = resolve_memory_root(memory_root=memory_root, workspace=workspace, homunculus_root=homunculus_root)
    fw_path = Path(homunculus_root).resolve() if homunculus_root else None
    sm = _load_sync_memory(fw_path)
    canonical_proj, resolved_ent, fabric = _resolve_Fabric_project(sm, mem_root, project, entity_expect=entity)
    if not canonical_proj:
        raise MemoryGatewayError("PROJECT_REQUIRED", "`queue-task` requires `--project <Project>`.")

    raw_t = (task_text or "").strip()
    if not raw_t or "\n" in raw_t or "\r" in raw_t:
        raise MemoryGatewayError("INVALID_TASK_TEXT", "`--task` must be a non-empty single-line string.")
    if re.match(r"^[-*]\s*\[[xX]\]", raw_t):
        raise MemoryGatewayError("INVALID_TASK_TEXT", "`queue-task` only queues open (`- [ ]`) tasks, not completed `[x]` items.")
    clean_t = re.sub(r"^[-*]\s*(?:\[\s*\]\s*)?", "", raw_t).strip()
    if not clean_t:
        raise MemoryGatewayError("INVALID_TASK_TEXT", "Task text is empty after stripping checkbox prefix.")

    ent_safe = sm.sanitize_entity_filename(resolved_ent)
    tasks_dir = mem_root / "Tasks"
    tasks_dir.mkdir(parents=True, exist_ok=True)
    task_file = tasks_dir / f"{ent_safe}_Tasks.md"
    target_comp = str(fabric.get("projects", {}).get(canonical_proj, {}).get("envelope", {}).get("compartment", "private"))

    if not task_file.is_file():
        t_ctx = {
            "ENTITY": resolved_ent,
            "COMPARTMENT": target_comp,
            "PROJECT": canonical_proj,
            "DATE": sm.today_iso(),
        }
        sm.atomic_write_text(task_file, sm.render_template("Umbrella_Tasks.md", t_ctx, mem_root))

    existing_txt = task_file.read_text(encoding="utf-8")
    t_fm, _ = sm.parse_stdlib_frontmatter(existing_txt)
    t_ent = str(t_fm.get("entity", resolved_ent)).strip() or resolved_ent
    if t_ent.lower() != resolved_ent.lower():
        raise MemoryGatewayError(
            "CROSS_ENTITY_CONTAMINATION",
            f"Task umbrella `{task_file.name}` belongs to entity `{t_ent}` (expected `{resolved_ent}`).",
        )

    norm_key = " ".join(clean_t.lower().split())
    lines = existing_txt.splitlines()
    proj_h_idx = -1
    proj_sec_end = len(lines)
    in_fence = False
    for idx_l, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if s.startswith("## ") or s.startswith("### "):
            h_clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s.lstrip("#").strip()).strip("` ")
            if proj_h_idx >= 0:
                proj_sec_end = idx_l
                break
            if h_clean.lower() == canonical_proj.lower():
                proj_h_idx = idx_l

    bullet_line = f"- [ ] {clean_t}"
    deduplicated = False
    if proj_h_idx >= 0:
        for sec_ln in lines[proj_h_idx + 1 : proj_sec_end]:
            m_cb = re.match(r"^\s*[-*]\s*\[\s*\]\s*(.+)$", sec_ln.strip())
            if m_cb and " ".join(m_cb.group(1).lower().split()) == norm_key:
                deduplicated = True
                break
        if not deduplicated:
            ins_at = proj_sec_end
            while ins_at > proj_h_idx + 1 and not lines[ins_at - 1].strip():
                ins_at -= 1
            lines.insert(ins_at, bullet_line)
    else:
        if lines and lines[-1].strip():
            lines.append("")
        lines.append(f"### [`{canonical_proj}`](../Projects/{canonical_proj}/{canonical_proj}.md)")
        lines.append("")
        lines.append(bullet_line)

    if not deduplicated:
        new_txt = sm.update_frontmatter_fields("\n".join(lines).rstrip() + "\n", {"last_synced": sm.today_iso()})
        sm.atomic_write_text(task_file, new_txt)
        sm.sync_task_rollups(mem_root, entity_filter=resolved_ent)
        sm.load_entity_context_fabric(mem_root, resolved_ent, force_rebuild=True)

    return {
        "status": "PASS",
        "sdk_version": MEMORY_SDK_VERSION,
        "project": canonical_proj,
        "entity": resolved_ent,
        "task_file": str(task_file),
        "task_file_rel": task_file.relative_to(mem_root).as_posix(),
        "queued_task": bullet_line,
        "deduplicated": deduplicated,
    }


def upsert_extension_slot(
    project: str,
    addon_id: str,
    markdown_body: str,
    *,
    slot_name: str = "",
    domain_tags: list[str] | None = None,
    authoritative: bool = False,
    vrf_receipt: str = "",
    telemetry_sha256: str = "",
    entity: str = "",
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """
    Atomic Extension Slot Writer (`upsert-extension-slot`):
    Writes or updates `<!-- AUTO-EXT:<addon_id>:START/END -->` strictly inside
    `Projects/<Project>/Extensions/<Project>_<Slot>.md` — structurally incapable of touching
    `<Project>.md`, `*_Lessons_Learned.md`, `*_Hardware.md`, or `*_Software.md`.
    """
    safe_addon = _validate_safe_identifier(addon_id, "addon")
    safe_slot = _validate_safe_identifier(slot_name, "slot", allow_empty=True) if slot_name else safe_addon
    mem_root = resolve_memory_root(memory_root=memory_root, workspace=workspace, homunculus_root=homunculus_root)
    fw_path = Path(homunculus_root).resolve() if homunculus_root else None
    sm = _load_sync_memory(fw_path)
    canonical_proj, resolved_ent, fabric = _resolve_Fabric_project(sm, mem_root, project, entity_expect=entity)
    if not canonical_proj:
        raise MemoryGatewayError("PROJECT_REQUIRED", "`upsert-extension-slot` requires `--project <Project>`.")

    body_clean = (markdown_body or "").strip()
    if not body_clean:
        raise MemoryGatewayError("EMPTY_EXTENSION_BODY", "`markdown_body` (`--body` / `--body-file`) cannot be empty.")
    if _MD_CHECKBOX_RE.search(body_clean):
        raise MemoryGatewayError(
            "CHECKBOX_IN_PROJECT_EXTENSION",
            "Extension slots cannot contain `- [ ]` / `- [x]` checkboxes (route tasks through `queue-task`).",
        )

    vrf_c = vrf_receipt.strip()
    sha_c = telemetry_sha256.strip()
    if authoritative:
        has_valid_vrf = bool(_VRF_TOKEN_RE.match(vrf_c))
        has_valid_sha = bool(_HEX12_PLUS_RE.match(sha_c))
        if not (has_valid_vrf or has_valid_sha):
            raise MemoryGatewayError(
                "UNVERIFIED_AUTHORITATIVE_EXTENSION",
                "`--authoritative` extension slots require a valid `--vrf-receipt VRF-<12hex>` or `--telemetry-sha256 <12+hex>`.",
            )

    target_comp = str(fabric.get("projects", {}).get(canonical_proj, {}).get("envelope", {}).get("compartment", "private"))
    ext_dir = mem_root / "Projects" / canonical_proj / "Extensions"
    ext_dir.mkdir(parents=True, exist_ok=True)
    ext_stem = safe_slot if safe_slot.startswith(f"{canonical_proj}_") else f"{canonical_proj}_{safe_slot.replace('-', '_')}"
    ext_path = ext_dir / f"{ext_stem}.md"
    created_new = not ext_path.is_file()

    marker_name = f"AUTO-EXT:{safe_addon}"
    start_tag = f"<!-- {marker_name}:START -->"
    end_tag = f"<!-- {marker_name}:END -->"
    dom_str = ",".join(d.strip().lower() for d in (domain_tags or []) if d.strip()) or "general"

    fm_fields: dict[str, str] = {
        "project": canonical_proj,
        "title": f"{canonical_proj} Extension — {safe_slot}",
        "type": "project-extension",
        "addon_id": safe_addon,
        "domain": dom_str,
        "entity": resolved_ent,
        "compartment": target_comp,
        "authoritative": "true" if authoritative else "false",
        "last_synced": sm.today_iso(),
    }
    if vrf_c:
        fm_fields["vrf_receipt"] = vrf_c
    if sha_c:
        fm_fields["telemetry_sha256"] = sha_c

    if ext_path.is_file():
        cur_txt = ext_path.read_text(encoding="utf-8")
        cur_fm, _ = sm.parse_stdlib_frontmatter(cur_txt)
        cur_ent = str(cur_fm.get("entity", resolved_ent)).strip() or resolved_ent
        if cur_ent.lower() != resolved_ent.lower():
            raise MemoryGatewayError("CROSS_ENTITY_CONTAMINATION", f"Extension `{ext_path.name}` entity mismatch (`{cur_ent}` vs `{resolved_ent}`).")
        if start_tag in cur_txt and end_tag in cur_txt:
            updated_txt = sm.replace_marker_block(cur_txt, marker_name, body_clean)
        else:
            updated_txt = cur_txt.rstrip() + f"\n\n## Extension Slot (`{safe_addon}`)\n\n{start_tag}\n{body_clean}\n{end_tag}\n"
        final_txt = sm.update_frontmatter_fields(updated_txt, fm_fields)
    else:
        fm_lines = ["---"]
        for fk, fv in fm_fields.items():
            if fv in ("true", "false"):
                fm_lines.append(f"{fk}: {fv}")
            else:
                fm_lines.append(f'{fk}: "{fv}"')
        fm_lines.extend([
            "---",
            "",
            f"# {canonical_proj} — `{safe_slot}` Extension Telemetry",
            "",
            start_tag,
            body_clean,
            end_tag,
            "",
        ])
        final_txt = "\n".join(fm_lines)

    sm.atomic_write_text(ext_path, final_txt)
    if created_new:
        sm.sync_directory_trees(mem_root, entity_filter=resolved_ent)
    sm.load_entity_context_fabric(mem_root, resolved_ent, force_rebuild=True)

    return {
        "status": "PASS",
        "sdk_version": MEMORY_SDK_VERSION,
        "project": canonical_proj,
        "entity": resolved_ent,
        "compartment": target_comp,
        "addon_id": safe_addon,
        "extension_file": str(ext_path),
        "extension_rel": ext_path.relative_to(mem_root).as_posix(),
        "authoritative": bool(authoritative),
    }


def upsert_quarantine_note(
    project: str,
    note_name: str,
    markdown_body: str,
    *,
    title: str = "",
    reason: str = "",
    entity: str = "",
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """
    Atomic Quarantine Note Writer (`quarantine-note`):
    Writes or updates `Projects/<Project>/Quarantine/<Note>.md` with canonical `QUARANTINE_NOTE_V1`
    frontmatter (`quarantine: true`, `authoritative: false`) and warning banner. Blocks un-scoped/general calls.
    """
    raw_proj = (project or "").strip()
    if not raw_proj or raw_proj.lower() == "general":
        raise MemoryGatewayError(
            "PROJECT_REQUIRED_FOR_QUARANTINE",
            "`quarantine-note` requires an initialized `--project <Project>`; top-level `<memory_root>/Quarantine/` is forbidden.",
        )

    safe_raw = _validate_safe_identifier(note_name, "name")
    safe_note = safe_raw[:-3] if safe_raw.lower().endswith(".md") else safe_raw
    if not safe_note or safe_note.startswith("."):
        raise MemoryGatewayError("INVALID_IDENTIFIER", f"Invalid quarantine note `--name`: `{note_name}`.")

    body_clean = (markdown_body or "").strip()
    if not body_clean:
        raise MemoryGatewayError("EMPTY_QUARANTINE_BODY", "`markdown_body` (`--body` / `--body-file`) cannot be empty.")

    mem_root = resolve_memory_root(memory_root=memory_root, workspace=workspace, homunculus_root=homunculus_root)
    fw_path = Path(homunculus_root).resolve() if homunculus_root else None
    sm = _load_sync_memory(fw_path)
    canonical_proj, resolved_ent, fabric = _resolve_Fabric_project(sm, mem_root, raw_proj, entity_expect=entity)
    if not canonical_proj:
        raise MemoryGatewayError(
            "PROJECT_REQUIRED_FOR_QUARANTINE",
            "`quarantine-note` requires an initialized `--project <Project>`; top-level `<memory_root>/Quarantine/` is forbidden.",
        )

    target_comp = str(fabric.get("projects", {}).get(canonical_proj, {}).get("envelope", {}).get("compartment", "private"))
    quar_dir = mem_root / "Projects" / canonical_proj / "Quarantine"
    quar_dir.mkdir(parents=True, exist_ok=True)
    quar_path = quar_dir / f"{safe_note}.md"
    created_new = not quar_path.is_file()

    if quar_path.is_file():
        cur_txt = quar_path.read_text(encoding="utf-8")
        cur_fm, _ = sm.parse_stdlib_frontmatter(cur_txt)
        cur_ent = str(cur_fm.get("entity", resolved_ent)).strip() or resolved_ent
        if cur_ent.lower() != resolved_ent.lower():
            raise MemoryGatewayError(
                "CROSS_ENTITY_CONTAMINATION",
                f"Quarantine note `{quar_path.name}` entity mismatch (`{cur_ent}` vs `{resolved_ent}`).",
            )

    clean_reason = " ".join((reason or "").split()).strip()
    note_title = (title or "").strip() or f"{canonical_proj} — Quarantine Note `{safe_note}`"
    fm_fields: dict[str, str] = {
        "project": canonical_proj,
        "entity": resolved_ent,
        "compartment": target_comp,
        "quarantine": "true",
        "authoritative": "false",
        "status": "unverified_quarantine",
        "last_synced": sm.today_iso(),
    }
    if clean_reason:
        fm_fields["reason"] = clean_reason.replace('"', "'")

    banner_lines = [
        f"# {note_title} (`[QUARANTINED — DO NOT CITE AS FACT]`)",
        "",
        "> [!CAUTION]",
        f"> **STRICT QUARANTINE GATE (`quarantine: true`, `authoritative: false`)**: Stored in `Projects/{canonical_proj}/Quarantine/`.",
    ]
    if clean_reason:
        banner_lines.append(f"> **Reason**: {clean_reason}")
    banner_lines.append("")
    rendered_body = body_clean if "[QUARANTINED — DO NOT CITE AS FACT]" in body_clean else ("\n".join(banner_lines) + "\n" + body_clean)
    # Strip any caller-injected YAML frontmatter so Ring-0 controls canonical QUARANTINE_NOTE_V1 frontmatter
    _, stripped_body = sm.parse_stdlib_frontmatter(rendered_body) if rendered_body.lstrip().startswith("---\n") else ({}, rendered_body)
    if "[QUARANTINED — DO NOT CITE AS FACT]" not in stripped_body:
        stripped_body = "\n".join(banner_lines) + "\n" + stripped_body.lstrip()

    fm_lines = ["---"]
    for fk, fv in fm_fields.items():
        if fv in ("true", "false"):
            fm_lines.append(f"{fk}: {fv}")
        else:
            fm_lines.append(f'{fk}: "{fv}"')
    fm_lines.extend(["---", "", stripped_body.strip(), ""])
    sm.atomic_write_text(quar_path, "\n".join(fm_lines))

    return {
        "status": "PASS",
        "sdk_version": MEMORY_SDK_VERSION,
        "schema": "QUARANTINE_NOTE_V1",
        "project": canonical_proj,
        "entity": resolved_ent,
        "compartment": target_comp,
        "quarantine": True,
        "authoritative": False,
        "quarantine_dir": str(quar_dir),
        "quarantine_rel": quar_dir.relative_to(mem_root).as_posix(),
        "note_file": str(quar_path),
        "note_rel": quar_path.relative_to(mem_root).as_posix(),
        "created": created_new,
    }


def upsert_hardware_manifest(
    project: str,
    markdown_content: str,
    *,
    allow_uninitialized_project: bool = False,
    entity: str = "",
    memory_root: str | Path | None = None,
    workspace: str | Path | None = None,
    homunculus_root: str | Path | None = None,
) -> dict[str, Any]:
    """
    Typed Ring-0 Hardware Manifest Syscall (`upsert-hardware-manifest`):
    Used by `addons/hardware-cad-inspector/scripts/inspect_hardware_ecosystem.py --sync-manifest`
    so Ring-2 hardware inspection never writes raw files directly into `<memory_root>/Projects/`.
    """
    safe_proj = _validate_safe_identifier(project, "project")
    if not (markdown_content or "").strip():
        raise MemoryGatewayError("EMPTY_MANIFEST", "`markdown_content` cannot be empty.")

    fw_path = Path(homunculus_root).resolve() if homunculus_root else None
    sm = _load_sync_memory(fw_path)

    raw_m = str(memory_root or "").strip().replace("\\", "/")
    if raw_m and _UNSAFE_PATH_RE.search(raw_m):
        raise MemoryGatewayError("PATH_TRAVERSAL_BLOCKED", f"Unsafe `--memory-root`: `{raw_m}`")

    if raw_m and allow_uninitialized_project:
        mem_root = Path(raw_m).expanduser().resolve()
        mem_root.mkdir(parents=True, exist_ok=True)
    else:
        mem_root = resolve_memory_root(memory_root=memory_root, workspace=workspace, homunculus_root=homunculus_root)

    hub_cand = mem_root / "Projects" / safe_proj / f"{safe_proj}.md"
    if hub_cand.is_file() or not allow_uninitialized_project:
        canonical_proj, resolved_ent, fabric = _resolve_Fabric_project(sm, mem_root, safe_proj, entity_expect=entity)
        target_comp = str(fabric.get("projects", {}).get(canonical_proj, {}).get("envelope", {}).get("compartment", "private"))
        hw_path = mem_root / "Projects" / canonical_proj / f"{canonical_proj}_Hardware.md"
        enforced_md = sm.update_frontmatter_fields(
            markdown_content,
            {"entity": resolved_ent, "compartment": target_comp},
        )
        sm.atomic_write_text(hw_path, enforced_md)
        sm.load_entity_context_fabric(mem_root, resolved_ent, force_rebuild=True)
        return {
            "status": "PASS",
            "sdk_version": MEMORY_SDK_VERSION,
            "project": canonical_proj,
            "entity": resolved_ent,
            "compartment": target_comp,
            "manifest_path": str(hw_path),
        }

    # Standalone uninitialized vault dir fallback (e.g., ad-hoc `--repo <dir> --vault <scratch_dir> --sync-manifest`)
    legacy_dir = mem_root / "Hardware_Manifests"
    if legacy_dir.is_dir() and not (mem_root / "Projects" / safe_proj).is_dir():
        hw_path = legacy_dir / f"{safe_proj}_Hardware.md"
    else:
        p_dir = mem_root / "Projects" / safe_proj
        p_dir.mkdir(parents=True, exist_ok=True)
        hw_path = p_dir / f"{safe_proj}_Hardware.md"
    sm.atomic_write_text(hw_path, markdown_content)
    return {
        "status": "PASS",
        "sdk_version": MEMORY_SDK_VERSION,
        "project": safe_proj,
        "entity": entity or "Default_Entity",
        "compartment": "private",
        "manifest_path": str(hw_path),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Homunculus Ring-0 Memory Extension Gateway & Multi-Lens Context SDK (MEMORY_SDK_V1)"
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    def _add_common(p: argparse.ArgumentParser) -> None:
        p.add_argument("--workspace", help="Workspace root directory.")
        p.add_argument("--homunculus-root", help="Explicit Homunculus framework root directory.")
        p.add_argument("--memory-root", help="Explicit `<memory_root>` directory.")
        p.add_argument("--project", default="", help="Target project name, alias, repo path, or 'general'.")
        p.add_argument("--entity", default="", help="Expected entity guard (or entity selector when `--project general`).")
        p.add_argument("--json", action="store_true", help="Emit structured JSON output.")

    p_ctx = sub.add_parser("context-pack", help="Assemble a multi-lens proactive memory context bundle.")
    _add_common(p_ctx)
    p_ctx.add_argument("--intent", default="", help="Natural-language task/topic intent for multi-lens ranking.")
    p_ctx.add_argument(
        "--domain",
        default="auto",
        type=lambda s: s.strip().lower().replace("-", "_"),
        choices=VALID_DOMAINS,
        help="Engineering domain hint (default: auto).",
    )
    p_ctx.add_argument("--files", default="", help="Comma-separated active file paths or basenames.")
    p_ctx.add_argument(
        "--lenses",
        default="auto",
        help="Comma-separated lenses (`auto` or subset of `envelope,architecture,telemetry,standards,guardrails,companions`).",
    )
    p_ctx.add_argument("--depth", default="standard", choices=VALID_DEPTHS, help="Context detail budget (`radar`, `standard`, `deep`).")
    p_ctx.add_argument("--scope", default="", help="Optional active scope filter (e.g. `skill:teach-me`, `workflow:release`).")
    p_ctx.add_argument("--record-telemetry", action="store_true", help="Opt-in to recording drill-down telemetry on deep packs.")

    p_hyd = sub.add_parser("hydrate", help="O(1) deep hydration for LL-*, PB-*, Standard:*, Hub:*, Hardware:*, Software:*, or Extension:*.")
    _add_common(p_hyd)
    p_hyd.add_argument("--items", required=True, help="Comma-separated coordinate IDs to hydrate.")
    p_hyd.add_argument("--no-telemetry", action="store_true", help="Read-only hydration (`0` writes to `.cache/hit_telemetry.json`).")

    p_stg = sub.add_parser("staging-dir", help="Resolve an isolated non-consumed add-on staging directory outside `<memory_root>/`.")
    _add_common(p_stg)
    p_stg.add_argument("--addon", required=True, help="Add-on or skill identifier (e.g., `teach-me`, `author-voice-cadence`, `my-addon`).")
    p_stg.add_argument("--no-create", action="store_true", help="Resolve path without creating the directory on disk.")

    p_prm = sub.add_parser("promote-doc", help="Verify via subprocess `verify_claims.py` and atomically promote a staged document.")
    _add_common(p_prm)
    p_prm.add_argument("--doc", required=True, help="Path to the staged Markdown document to promote.")
    p_prm.add_argument("--target", default="project-extension", choices=VALID_PROMOTE_TARGETS, help="Target memory surface.")
    p_prm.add_argument("--sources", nargs="*", default=None, help="Optional explicit authoritative source files.")
    p_prm.add_argument("--name", default="", help="Optional destination note stem.")
    p_prm.add_argument("--require-depth", default="", help="Optional frontmatter `depth` requirement (e.g., `brief+`, `deep`).")
    p_prm.add_argument("--symptom", default="", help="Optional symptom override when `--target lessons-learned`.")
    p_prm.add_argument("--root-cause", default="", help="Optional root-cause override when `--target lessons-learned`.")
    p_prm.add_argument("--guardrail", default="", help="Optional guardrail override when `--target lessons-learned`.")
    p_prm.add_argument("--trigger", default="", help="Optional trigger override when `--target playbook`.")
    p_prm.add_argument("--steps", default="", help="Optional steps override when `--target playbook`.")
    p_prm.add_argument("--verification-gate", default="", help="Optional verification gate override when `--target playbook`.")
    p_prm.add_argument("--files", default="", help="Optional comma-separated touched repo files.")
    p_prm.add_argument("--scope", default="", help="Optional lesson/playbook isolation scope (e.g. `skill:teach-me`).")

    p_rll = sub.add_parser("record-lesson", help="Transactionally record a TIER2-TIER4 root-cause lesson.")
    _add_common(p_rll)
    p_rll.add_argument("--symptom", required=True, help="Observed symptom/failure.")
    p_rll.add_argument("--root-cause", required=True, help="Verified root cause.")
    p_rll.add_argument("--guardrail", required=True, help="Permanent engineering guardrail.")
    p_rll.add_argument("--lesson-id", default="", help="Optional explicit LL-xxx ID.")
    p_rll.add_argument("--anchor", default="", help="Optional primary repo/doc anchor.")
    p_rll.add_argument("--files", default="", help="Comma-separated touched files.")
    p_rll.add_argument("--receipt", default="", help="Verification receipt (VRF-<12hex>, SBX-..., or git SHA).")
    p_rll.add_argument("--subsystem", default="", help="Optional SUBSYSTEM-INVARIANTS row name.")
    p_rll.add_argument("--must-keep", default="", help="Optional Must-Keep invariant clause.")
    p_rll.add_argument("--retired-bloat", default="", help="Optional Never-Re-Add clause.")
    p_rll.add_argument("--tier", default="TIER2", help="Lesson tier (`TIER2`–`TIER4`).")
    p_rll.add_argument("--scope", default="", help="Optional lesson isolation scope (e.g. `skill:teach-me`).")
    p_rll.add_argument("--archetype", default="trap", choices=("trap", "dead-end", "trade-off", "win"), help="Lesson archetype (`trap`, `dead-end`, `trade-off`, `win`).")
    p_rll.add_argument("--historical-context", default="", help="Optional 1-sentence inert historical origin context.")
    p_rll.add_argument("--force-new", action="store_true", help="Bypass near-duplicate consolidation.")

    p_spr = sub.add_parser("suggest-principle", help="Stage a `[PROMOTION_SUGGESTED]` cross-cutting principle proposal (or commit with `--user-confirmed`).")
    _add_common(p_spr)
    p_spr.add_argument("--symptom", required=True, help="Generic Field 1 (`Symptom / Trap`, `Hypothesis`, `Decision Context`, or `Bottleneck`).")
    p_spr.add_argument("--root-cause", required=True, help="Generic Field 2 (`Root Cause`, `Why It Failed`, `Why Chosen Path Won`, or `Mechanism`).")
    p_spr.add_argument("--guardrail", required=True, help="Generic Field 3 (`Guardrail`, `Transferable Lesson`, `Transferable Rule`, or `Reusable Pattern`).")
    p_spr.add_argument("--title", default="", help="Optional concise generic principle title.")
    p_spr.add_argument("--archetype", default="trap", choices=("trap", "dead-end", "trade-off", "win"), help="Principle archetype.")
    p_spr.add_argument("--scope", default="", help="Optional generic domain/pattern scope (e.g., `domain:firmware`, `pattern:concurrency`).")
    p_spr.add_argument("--historical-context", default="", help="Optional generic 1-sentence inert historical origin.")
    p_spr.add_argument("--tier", default="TIER2", help="Target principle tier (`TIER2` or `TIER3`).")
    p_spr.add_argument("--source-lesson-id", default="", help="Optional originating project lesson ID (recorded only in `0600` `lineage_registry.json`).")
    p_spr.add_argument("--principle-id", default="", help="Optional explicit `PRIN-xxx` ID.")
    p_spr.add_argument("--keep-source-active", action="store_true", help="Keep originating project lesson active.")
    p_spr.add_argument("--retire-source", action="store_true", help="Atomically retire originating project lesson to `0444` `TIER5` on confirmed promotion.")
    p_spr.add_argument("--reason", default="", help="Mutual approval rationale (required with `--user-confirmed`).")
    p_spr.add_argument("--user-confirmed", action="store_true", help="Commit approved promotion into `<memory_root>/Principles/Engineering_Principles.md`.")
    p_spr.add_argument("--force-new", action="store_true", help="Bypass near-duplicate principle consolidation.")

    p_rnf = sub.add_parser("reinforce-lesson", help="Transactionally reinforce an existing lesson.")
    _add_common(p_rnf)
    p_rnf.add_argument("--lesson-id", required=True, help="Existing LL-xxx ID to reinforce.")
    p_rnf.add_argument("--subsystem", default="", help="Subsystem label.")
    p_rnf.add_argument("--must-keep", default="", help="Must-Keep invariant addition.")
    p_rnf.add_argument("--retired-bloat", default="", help="Retired anti-pattern variant.")
    p_rnf.add_argument("--files", default="", help="Comma-separated touched files.")
    p_rnf.add_argument("--receipt", default="", help="Verification receipt.")

    p_rpb = sub.add_parser("record-playbook", help="Transactionally record a TIER2-TIER4 procedural playbook.")
    _add_common(p_rpb)
    p_rpb.add_argument("--trigger", required=True, help="When to activate this playbook.")
    p_rpb.add_argument("--steps", required=True, help="Ordered execution steps.")
    p_rpb.add_argument("--verification-gate", required=True, help="Deterministic exit gate.")
    p_rpb.add_argument("--playbook-id", default="", help="Optional explicit PB-xxx ID.")
    p_rpb.add_argument("--title", default="", help="Playbook title.")
    p_rpb.add_argument("--anchor", default="", help="Optional anchor.")
    p_rpb.add_argument("--files", default="", help="Comma-separated touched files.")
    p_rpb.add_argument("--receipt", default="", help="Verification receipt.")
    p_rpb.add_argument("--tier", default="TIER2", help="Playbook tier (`TIER2`–`TIER4`).")
    p_rpb.add_argument("--scope", default="", help="Optional playbook isolation scope (e.g. `skill:teach-me`).")
    p_rpb.add_argument("--force-new", action="store_true", help="Bypass near-duplicate check.")

    p_qtk = sub.add_parser("queue-task", help="Queue a deduplicated open `- [ ]` task in `Tasks/<Entity>_Tasks.md`.")
    _add_common(p_qtk)
    p_qtk.add_argument("--task", required=True, help="Single-line task description.")

    p_ext = sub.add_parser("upsert-extension-slot", help="Atomically upsert `AUTO-EXT:<addon>` inside `Projects/<P>/Extensions/`.")
    _add_common(p_ext)
    p_ext.add_argument("--addon", required=True, help="Add-on identifier owning the slot.")
    p_ext.add_argument("--slot", default="", help="Optional custom extension note suffix.")
    p_ext.add_argument("--body", default="", help="Inline Markdown payload.")
    p_ext.add_argument("--body-file", default="", help="Path to Markdown payload file.")
    p_ext.add_argument("--domain", default="", help="Comma-separated domain tags.")
    p_ext.add_argument("--authoritative", action="store_true", help="Mark authoritative (requires `--vrf-receipt` or `--telemetry-sha256`).")
    p_ext.add_argument("--vrf-receipt", default="", help="Verified VRF-<12hex> receipt.")
    p_ext.add_argument("--telemetry-sha256", default="", help="Deterministic telemetry SHA-256 hex digest (>=12 chars).")

    p_hwm = sub.add_parser("upsert-hardware-manifest", help="Atomically write `<Project>_Hardware.md` via Ring-0 gateway.")
    _add_common(p_hwm)
    p_hwm.add_argument("--manifest-file", required=True, help="Path to rendered hardware manifest Markdown.")
    p_hwm.add_argument("--allow-uninitialized", action="store_true", help="Allow writing into uninitialized scratch vault dirs.")

    p_qn = sub.add_parser("quarantine-note", help="Atomically write a `QUARANTINE_NOTE_V1` note inside `Projects/<P>/Quarantine/`.")
    _add_common(p_qn)
    p_qn.add_argument("--name", required=True, help="Quarantine note stem (e.g., `vendor_quote_draft`).")
    p_qn.add_argument("--body", default="", help="Inline Markdown payload.")
    p_qn.add_argument("--body-file", default="", help="Path to Markdown payload file.")
    p_qn.add_argument("--title", default="", help="Optional note heading title.")
    p_qn.add_argument("--reason", default="", help="Optional reason for quarantine.")

    args = parser.parse_args(argv)
    try:
        _enforce_gateway_kernel_seal(getattr(args, "homunculus_root", None) or None)
        if args.subcommand == "context-pack":
            f_list = [x.strip() for x in args.files.split(",") if x.strip()] if args.files else []
            res = get_context_pack(
                project=args.project,
                intent=args.intent,
                domain=args.domain,
                files=f_list,
                lenses=args.lenses,
                depth=args.depth,
                scope=args.scope,
                entity=args.entity,
                record_telemetry=bool(args.record_telemetry),
                memory_root=args.memory_root,
                workspace=args.workspace,
                homunculus_root=args.homunculus_root,
            )
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                print(_format_context_pack_human(res))
            return 0

        if args.subcommand == "hydrate":
            i_list = [x.strip() for x in args.items.split(",") if x.strip()]
            res = hydrate_items(
                i_list,
                project=args.project,
                entity=args.entity,
                record_telemetry=not bool(args.no_telemetry),
                memory_root=args.memory_root,
                workspace=args.workspace,
                homunculus_root=args.homunculus_root,
            )
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                for it in res["items"]:
                    if it.get("status") == "PASS":
                        print(f"=== [{it['id']}] ({it['anchor']} | mode={it['hydration_mode']}) ===\n{it['content']}")
                    else:
                        print(f"=== [FAIL] {it['id']}: {it.get('code')} — {it.get('detail')} ===", file=sys.stderr)
            return 0 if res["status"] == "PASS" else 1

        if args.subcommand == "staging-dir":
            res = resolve_staging_dir(
                args.addon,
                create=not args.no_create,
                memory_root=args.memory_root,
                workspace=args.workspace,
                homunculus_root=args.homunculus_root,
            )
            print(json.dumps(res, indent=2) if args.json else res["staging_dir"])
            return 0

        if args.subcommand == "promote-doc":
            f_list = [x.strip() for x in args.files.split(",") if x.strip()] if args.files else None
            res = promote_document(
                args.doc,
                target_surface=args.target,
                project=args.project,
                sources=args.sources,
                name=args.name,
                require_depth=args.require_depth,
                symptom=args.symptom,
                root_cause=args.root_cause,
                guardrail=args.guardrail,
                trigger=args.trigger,
                steps=args.steps,
                verification_gate=args.verification_gate,
                files=f_list,
                scope=args.scope,
                entity=args.entity,
                memory_root=args.memory_root,
                workspace=args.workspace,
                homunculus_root=args.homunculus_root,
            )
            print(json.dumps(res, indent=2) if args.json else f"[PASS] Promoted -> {res.get('destination') or res.get('lesson_id') or res.get('playbook_id')} ({res['vrf_receipt']})")
            return 0

        if args.subcommand == "record-lesson":
            f_list = [x.strip() for x in args.files.split(",") if x.strip()] if args.files else None
            res = record_lesson(
                args.project,
                symptom=args.symptom,
                root_cause=args.root_cause,
                guardrail=args.guardrail,
                lesson_id=args.lesson_id,
                anchor=args.anchor,
                files=f_list,
                receipt=args.receipt,
                subsystem=args.subsystem,
                must_keep=args.must_keep,
                retired_bloat=args.retired_bloat,
                tier=args.tier,
                scope=args.scope,
                archetype=args.archetype,
                historical_context=args.historical_context,
                force_new=args.force_new,
                entity=args.entity,
                memory_root=args.memory_root,
                workspace=args.workspace,
                homunculus_root=args.homunculus_root,
            )
            print(json.dumps(res, indent=2) if args.json else f"[PASS] Recorded lesson `{res.get('lesson_id')}` in `{res.get('project')}`.")
            return 0

        if args.subcommand == "suggest-principle":
            res = suggest_principle(
                symptom=args.symptom,
                root_cause=args.root_cause,
                guardrail=args.guardrail,
                title=args.title,
                archetype=args.archetype,
                scope=args.scope,
                historical_context=args.historical_context,
                tier=args.tier,
                source_project=args.project,
                source_lesson_id=args.source_lesson_id,
                keep_source_active=bool(args.keep_source_active),
                retire_source=bool(args.retire_source),
                reason=args.reason,
                user_confirmed=bool(args.user_confirmed),
                force_new=bool(args.force_new),
                principle_id=args.principle_id,
                entity=args.entity,
                memory_root=args.memory_root,
                workspace=args.workspace,
                homunculus_root=args.homunculus_root,
            )
            if args.json:
                print(json.dumps(res, indent=2))
            elif res.get("status") == "SUGGESTED":
                print(f"[PROMOTION_SUGGESTED] Staged proposal -> `{res['proposal_file']}` (awaiting `--user-confirmed`).")
            else:
                print(f"[PASS] Promoted `{res.get('principle_id')}` (`{res.get('lineage_id')}`) -> `{res.get('principles_file')}`.")
            return 0

        if args.subcommand == "reinforce-lesson":
            f_list = [x.strip() for x in args.files.split(",") if x.strip()] if args.files else None
            res = reinforce_lesson(
                args.project,
                lesson_id=args.lesson_id,
                subsystem=args.subsystem,
                must_keep=args.must_keep,
                retired_bloat=args.retired_bloat,
                files=f_list,
                receipt=args.receipt,
                entity=args.entity,
                memory_root=args.memory_root,
                workspace=args.workspace,
                homunculus_root=args.homunculus_root,
            )
            print(json.dumps(res, indent=2) if args.json else f"[PASS] Reinforced lesson `{res.get('lesson_id')}` in `{res.get('project')}`.")
            return 0

        if args.subcommand == "record-playbook":
            f_list = [x.strip() for x in args.files.split(",") if x.strip()] if args.files else None
            res = record_playbook(
                args.project,
                trigger=args.trigger,
                steps=args.steps,
                verification_gate=args.verification_gate,
                playbook_id=args.playbook_id,
                title=args.title,
                anchor=args.anchor,
                files=f_list,
                receipt=args.receipt,
                tier=args.tier,
                scope=args.scope,
                force_new=args.force_new,
                entity=args.entity,
                memory_root=args.memory_root,
                workspace=args.workspace,
                homunculus_root=args.homunculus_root,
            )
            print(json.dumps(res, indent=2) if args.json else f"[PASS] Recorded playbook `{res.get('playbook_id')}` in `{res.get('project')}`.")
            return 0

        if args.subcommand == "queue-task":
            res = queue_task(
                args.project,
                args.task,
                entity=args.entity,
                memory_root=args.memory_root,
                workspace=args.workspace,
                homunculus_root=args.homunculus_root,
            )
            print(json.dumps(res, indent=2) if args.json else f"[PASS] Queued task in `{res['task_file_rel']}` (deduplicated={res['deduplicated']}).")
            return 0

        if args.subcommand == "upsert-extension-slot":
            body_val = args.body
            if args.body_file:
                bp = Path(args.body_file.replace("\\", "/")).expanduser().resolve()
                if not bp.is_file():
                    raise MemoryGatewayError("BODY_FILE_NOT_FOUND", f"`--body-file` not found: {bp}")
                body_val = bp.read_text(encoding="utf-8")
            d_tags = [x.strip() for x in args.domain.split(",") if x.strip()] if args.domain else None
            res = upsert_extension_slot(
                args.project,
                args.addon,
                body_val,
                slot_name=args.slot,
                domain_tags=d_tags,
                authoritative=args.authoritative,
                vrf_receipt=args.vrf_receipt,
                telemetry_sha256=args.telemetry_sha256,
                entity=args.entity,
                memory_root=args.memory_root,
                workspace=args.workspace,
                homunculus_root=args.homunculus_root,
            )
            print(json.dumps(res, indent=2) if args.json else f"[PASS] Upserted `{res['addon_id']}` -> `{res['extension_rel']}`.")
            return 0

        if args.subcommand == "upsert-hardware-manifest":
            mp = Path(args.manifest_file.replace("\\", "/")).expanduser().resolve()
            if not mp.is_file():
                raise MemoryGatewayError("MANIFEST_FILE_NOT_FOUND", f"`--manifest-file` not found: {mp}")
            res = upsert_hardware_manifest(
                args.project,
                mp.read_text(encoding="utf-8"),
                allow_uninitialized_project=args.allow_uninitialized,
                entity=args.entity,
                memory_root=args.memory_root,
                workspace=args.workspace,
                homunculus_root=args.homunculus_root,
            )
            print(json.dumps(res, indent=2) if args.json else f"[PASS] Synced hardware manifest -> `{res['manifest_path']}`.")
            return 0

        if args.subcommand == "quarantine-note":
            q_body = args.body
            if args.body_file:
                bp = Path(args.body_file.replace("\\", "/")).expanduser().resolve()
                if not bp.is_file():
                    raise MemoryGatewayError("BODY_FILE_NOT_FOUND", f"`--body-file` not found: {bp}")
                q_body = bp.read_text(encoding="utf-8")
            res = upsert_quarantine_note(
                args.project,
                args.name,
                q_body,
                title=args.title,
                reason=args.reason,
                entity=args.entity,
                memory_root=args.memory_root,
                workspace=args.workspace,
                homunculus_root=args.homunculus_root,
            )
            print(json.dumps(res, indent=2) if args.json else f"[PASS] Quarantined note -> `{res['note_rel']}`.")
            return 0

    except MemoryGatewayError as exc:
        err_payload = {"status": "FAIL", "code": exc.code, "detail": exc.detail}
        if getattr(args, "json", False):
            print(json.dumps(err_payload, indent=2))
        else:
            print(f"[{exc.code}] {exc.detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
