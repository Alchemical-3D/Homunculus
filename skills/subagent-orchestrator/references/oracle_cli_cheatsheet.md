# Homunculus Deterministic CLI Oracles — Two-Mode Contract Cheatsheet (`1. Accuracy & Truth -> 2. Efficiency -> 3. Data Safety -> 4. Speed`)

- **Mode A (Routine CLI Invocation — Efficiency + Anti-Goodhart Guard):** Consult this sheet first instead of reading `.py` oracle files (`verify_claims.py`, `sandbox_runner.py`, `sync_memory.py`, `render_diagram.py`, `inspect_hardware_ecosystem.py`, `audit_repo_docs.py`) to save `15k–40k` tokens, and **never inspect validator regexes to game or bypass a truth check**. Run every CLI as a single pipe-free invocation.
- **Mode B (Porting, Auditing, Extending, or Diagnosing — Accuracy First):** Whenever building, porting, auditing (`skill-architect`), modifying, or diagnosing an unexpected CLI error/edge case, **reading the exact `.py` source code is mandatory (`Chesterton's Fence`)**—never guess how code works from this summary sheet.

---

## 1. Portability & Data-Boundary Oracles (`<HOMUNCULUS_ROOT>/scripts/`)

```bash
# Audit repository for hardcoded paths, non-stdlib pip imports, and clean-room leaks
python3 <HOMUNCULUS_ROOT>/scripts/audit_portability.py --repo <repo_dir> [--json]

# Audit staged git diff or full working tree against compartment / customer boundaries
python3 <HOMUNCULUS_ROOT>/scripts/audit_data_boundary.py --repo <repo_dir> --compartment cleanroom --worktree
```

---

## 2. Claim & Provenance Verifier (`<HOMUNCULUS_ROOT>/skills/claim-verification/scripts/verify_claims.py`)

- **Pre-draft vocabulary dump** *(run before drafting to prevent post-draft retries)*:
  `python3 <HOMUNCULUS_ROOT>/skills/claim-verification/scripts/verify_claims.py --dump-whitelist --sources <file_or_dir> [...] [--json]`
- **Post-draft audit**:
  `python3 <HOMUNCULUS_ROOT>/skills/claim-verification/scripts/verify_claims.py --target <draft.md> --sources <src1> [<src2> ...] [--project-dir <memory_root>/Projects/<Project>] [--fail-on-tbd] [--strict-provenance] [--transcript <transcript.jsonl>] [--json]`
- **Exit codes**:
  - `0` = PASS (`Unbacked Claims: 0`, emits `VRF-<12hex>` receipt).
  - `1` = FAIL (unbacked claim, doctored/unbound `#L` anchor, circular source, cross-entity leak, or missing file).
  - `2` = Unresolved `[TBD]` (`--fail-on-tbd`).
  - `3` = Suspect/forged provenance (`--strict-provenance`).
- **Auto-exclusions & Non-Authoritative Hints**: Permanently excludes `--target`, sibling derivative `.svg`/`.html` renders sharing `(dirname, stem)` with `--target`, `Quarantine/`, `study_briefs/`, `<!-- QUARANTINE-ZONE -->`, `<!-- SESSION-HANDOFF -->`, and non-authoritative ledgers (`*_Lessons_Learned.md`, `*_Lessons_Archive.md`, and `Principles/` — only `LL-*`/`ADR-*`/`PRIN-*` IDs are whitelisted; unbacked specs matching active lessons emit `[USER_VERIFICATION_QUERY_REQUIRED]`, while retired `TIER5`/`Never Re-Add` specs emit `[RETIRED_SPEC_RESURRECTION_BLOCKED]`).

---

## 3. Containment & Fault Bench (`<HOMUNCULUS_ROOT>/skills/engineering-sandbox/scripts/sandbox_runner.py`)

- **Standard / `+faults` Usage**:
  `python3 <HOMUNCULUS_ROOT>/skills/engineering-sandbox/scripts/sandbox_runner.py --mode {dry-run,blind-light,blind-full,visible-light,visible-full,compare-light,compare-full} --target-dir <abs_dir> [--writable-dir <abs_dir>] [--report-dir <dir>] --cmd "<control_cmd>" [--fault-case "<setup_cmd> :: <validator_cmd_or_@ab-compare>"] [--allow-noop-setup] [--json]`
- **Automated Blind vs. Visible A/B Comparison (`compare-light` / `compare-full`)**:
  `python3 <HOMUNCULUS_ROOT>/skills/engineering-sandbox/scripts/sandbox_runner.py --mode {compare-light,compare-full} --blind-dir <blind_out> --visible-dir <visible_out> [--blind-transcript <conv_id_or_jsonl>] [--visible-transcript <conv_id_or_jsonl>] [--repo-root <repo_dir>] [--compare-source <src> ...] [--report-dir <dir>]`
- **Semantics**: Multiple `--cmd` flags share one CoW overlay sequentially. Each `--fault-case` runs in its own fresh untouched CoW clone (`setup_cmd` must exit `0` AND mutate `>= 1` target/writable file unless `--allow-noop-setup`, else fails closed with `FAULT_SETUP_NOOP`; `validator_cmd` must exit `!= 0`). In `compare-*` mode, automatically audits all `.md` deliverables in both arms via `audit_repo_docs.py` and `verify_claims.py`, compares `Open [TBD]` / `[CONFLICT]` counts (`QUALITATIVE_DODGING_TBD_DEFICIT`, `COACHING_MASKED_DEFECT`), parses subagent `transcript.jsonl` telemetry, and writes `ab_comparison.md`.
- **Exit codes**: `0` = all controls/A-B parity passed, all faults caught, `Live Host Mutations: 0`; `1` = control/fault/A-B divergence/contamination failure; `2` = setup/bwrap error.

---

## 4. Dual-Mode Project Memory & Visual-Brain Sync (`<HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py`)

- **Targeted dossier, section & subsystem-invariant reader**:
  `python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> [--section {all,concept,root,inventory,specs,hazards,architecture,handoff,tbd,tasks,hardware,software,invariants,lessons}] [--json]`
  `python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> --invariants [<subsystem_substring>] [--json]`
- **Front-of-Decision preflight, semantic recall & on-demand drill-down (`<= 600` tok; `0` whole-archive reads)**:
  `python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> --preflight <script.py>`
  `python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> --recall "<semantic_query>" [--files "<f1,f2>"] [--top-k 3]`
  `python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> --lesson-id <LL-xxx>`
- **Deterministic post-mortem, lineage maturation & cross-cutting promotion (`sync_memory.py` / `audit_memory_hygiene.py`)**:
  `python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> --add-lesson [--archetype {trap,dead-end,trade-off,win}] --symptom "<Symptom>" --root-cause "<Root Cause>" --guardrail "<Guardrail>" --files "<repo_rel_file1>[,<file2>]" [--receipt "<VRF-...>"] [--subsystem "<Module>" --must-keep "<Invariant>" --retired-bloat "<Anti-Pattern>"]`
  `python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> --supersede-lesson <OLD_ID> --archetype <trap|dead-end|trade-off|win> --historical-context "<1-sentence>" --symptom "<F1>" --root-cause "<F2>" --guardrail "<F3>" [--files "<live_file>"] --user-confirmed --reason "<Rationale>"`
  `python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> [--project <Project>] --promote-principle [<SOURCE_ID>] --title "<Generic Title>" --archetype <trap|dead-end|trade-off|win> --symptom "<F1>" --root-cause "<F2>" --guardrail "<F3>" [--scope "domain:<topic>"] [--keep-source-active | --retire-source] --user-confirmed --reason "<Rationale>"`
  `python3 <HOMUNCULUS_ROOT>/skills/memory-hygiene/scripts/audit_memory_hygiene.py --memory-root <memory_root> [--project <Project>] {--check-commit | --audit [--suggest-promotions]}`
  `python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --project <Project> --reinforce-lesson <LL-xxx> --files "<repo_rel_file>" --retired-bloat "<Variant>"`
- **Open task & `[TBD]` / `[CONFLICT]` queries**:
  `python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --tasks [--umbrella <Entity_or_all>] [--json]`
  `python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --tbd-ledger [--umbrella <Entity>] [--project <Project>] [--json]`
- **Read-only containment, telemetry freshness & checkpoint audit**:
  `python3 <HOMUNCULUS_ROOT>/skills/project-memory/scripts/sync_memory.py --memory-root <memory_root> --audit [--verify-checkpoints]` (or `--check`)
- **Pre-commit Auto-Tree & Visual-Brain sync (Primary Thread only via `pre-commit-gate`)**:
  - `--sync-trees`: Updates `<!-- AUTO-TREE:START/END -->` across all indexed projects (`_write_if_changed` discipline).
  - `--sync-visuals [--export-canvas] [--canvas-out-dir <dir>]`: Syncs `AUTO-TREE` + `Projects/Projects_Directory.base` + `.obsidian/graph.json`, and writes entity-isolated `Diagrams/Project_Ecosystem_Map.canvas` when `--export-canvas` is passed.
  - `--project <Project> --sync-hardware` | `--project <Project> --sync-software`: Updates `_Hardware.md` or `_Software.md` companion manifests.

---

## 5. Hardware CAD & Firmware Envelope Telemetry (`hardware-cad-inspector` Optional Add-On — `inspect_hardware_ecosystem.py`)

When the `hardware-cad-inspector` add-on is present (resolved from `<skills>` or `<HOMUNCULUS_ROOT>/addons/hardware-cad-inspector/`):
- **Direct repository scan (read-only stdout + optional JSON)**:
  `python3 <hardware_cad_inspector_dir>/inspect_hardware_ecosystem.py --repo <repo_dir> [--json-out <telemetry.json>] [--force-rescan]`
  - Emits STL outer mesh envelopes (`X × Y × Z mm`), volumes (`cm³`), STEP-sync drift, closed `360°` circular surface diameters (`Ø mm`), and Klipper `.cfg` pins/fans/macros in 1 run (`[CAD STOP GATE]` — `0` follow-up `python3` STEP/STL loops allowed; bind fastener/mating intent strictly to `BOM.md` / `Assembly_Guide.md` or tag `[TBD]`).
- **Subagent read-only cache check**:
  `python3 <hardware_cad_inspector_dir>/inspect_hardware_ecosystem.py --memory-root <memory_root> --project "<Project>" --check-cache` (or `--all --check-cache`).
  - **Exit codes**: `0` = `CACHE_VALID`; `2` = `CACHE_STALE` (subagent reports `[CAD TELEMETRY: CACHE_STALE]`; **only Primary Thread** runs `--sync-manifest`).
- **Primary Thread manifest sync**:
  `python3 <hardware_cad_inspector_dir>/inspect_hardware_ecosystem.py --memory-root <memory_root> --project "<Project>" --sync-manifest`

---

## 6. Visual Studio Diagram Renderer (`<HOMUNCULUS_ROOT>/skills/visual-studio/scripts/render_diagram.py`)

- **Usage (`.svg`-only default in `~0.05s`)**:
  `python3 <HOMUNCULUS_ROOT>/skills/visual-studio/scripts/render_diagram.py --spec <Blueprint_or_Spec.md_or_json> --out-dir <dir> --basename <Stem> [--memory-root <memory_root>] [--palette <palette_id>] [--png] [--github-card] [--preview-png <tmp_png>] --strict`
- **Discovery & Styles**:
  `--list-palettes` | `--list-blueprints` (discovers both built-in `templates/diagrams/` and `<memory_root>/Templates/`). Valid `"style"` tokens: `"primary"`, `"secondary"`, `"tertiary"`, `"pass"`, `"warn"`, `"alert"`, `"neutral"`. Always run `verify_claims.py` on the diagram `.json`/`.md` spec file itself as well as any prose `.md` report. Evaluates schema & `--strict` collision gates in `< 0.01s` (`exit 2` on schema/layout warning; `exit 0` on clean render).

---

## 7. Repo Documentation Auditor (`<HOMUNCULUS_ROOT>/skills/doc-and-card-studio/scripts/audit_repo_docs.py`), Image Formatter & Git `HEAD` Law

- **Repo Doc Audit**:
  `python3 <HOMUNCULUS_ROOT>/skills/doc-and-card-studio/scripts/audit_repo_docs.py [--repo-type {hardware,software,catalog,profile,auto}] [--repo-root <repo_dir>] [--brand-config <path> | --no-brand-config] [--skip-image-check] [--fail-on-tbd] <repo_dir_or_md>`
  - **Exit codes**: `0` = pass; `1` = load-bearing failure (inline CSS, unformatted `#FFFFFF` cards, broken local links, or qualitative fastener dodging in `Assembly_Guide` steps).
- **Showcase Card Formatter (`format_image.py`)**:
  `python3 <HOMUNCULUS_ROOT>/skills/doc-and-card-studio/scripts/format_image.py input.png -o output_card.png` (or `--inspect <dir>`).
- **Skill Hygiene & Token Footprint Oracle (`audit_skill_hygiene.py`)**:
  `python3 <HOMUNCULUS_ROOT>/skills/skill-architect/scripts/audit_skill_hygiene.py --root <HOMUNCULUS_ROOT> --audit --strict-structure`
- **Git `HEAD` Provenance Law**:
  Always pass a **repository-relative** path after `HEAD:` (`git -C /abs/repo show HEAD:docs/BOM.md`, **never** `HEAD:/abs/repo/docs/BOM.md`, which fails with `exit 128`).
